"""FastAPI + SSE backend wrapping the LangGraph pipeline.

- A "run" drives one question through the graph. The graph pauses at the three
  interrupt gates (dev_gate, solution_review, test_review); each run/resume returns an
  SSE stream that emits a `node` event per pipeline step and ends with either a
  `gate_open` (awaiting a human decision) or `done` event.
- Gate decisions are POSTed to /runs/{run_id}/gate, which resumes and returns the next
  SSE segment.
- Completed question states are aggregated into the portal bundle + sheets via
  pipeline.project.aggregate_project (shared with the CLI).
"""

import json
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from config.settings import get_settings
from pipeline.graph import build_graph, build_configure_graph
from pipeline.usage import UsageCallback
from pipeline.project import (
    aggregate_project,
    list_projects,
    list_all_runs,
    list_run_records,
    load_project,
    load_run_record,
    new_project,
    save_project,
    save_run_record,
    update_question,
    _pick_use_case,
)

app = FastAPI(title="NxtWave Content Pipeline API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory registries (process lifetime). MemorySaver holds graph state per run, so the
# compiled graph must be kept alive across gate segments.
PROJECTS: dict[str, dict] = {}
RUNS: dict[str, dict] = {}
GATES = {"dev_gate", "solution_review", "test_review"}


# --------------------------------------------------------------------------- models

class CreateProject(BaseModel):
    name: str
    num_questions: int = 1


class StartRun(BaseModel):
    session_id: str
    session_number: int = 1
    py_path: str
    md_path: str
    toughness: str = "MEDIUM"
    mode: str = "generate"  # "generate" | "configure"


class GateDecision(BaseModel):
    gate: str
    action: str = "APPROVE"  # APPROVE | REGENERATE
    feedback: str = ""
    approved_use_case: dict | None = None


class Aggregate(BaseModel):
    resource_id: str
    zip_title: str = "questions"
    tests_download_url: str = ""


class Remap(BaseModel):
    response_test_cases: list[dict]
    local_test_cases: list[dict]


# --------------------------------------------------------------------------- event helpers

def _sse(event: str, payload: dict) -> dict:
    return {"event": event, "data": json.dumps(payload, default=str)}


_ENV_FAILURE_TYPES = {"MISSING_API_KEY", "IMPORT_ERROR"}


def _sandbox_ran(u: dict) -> str:
    """Honest sandbox status for the UI: ok | failed | env | disabled | not_run."""
    et = u.get("sandbox_error_type") or ""
    if et == "SANDBOX_DISABLED":
        return "disabled"
    if u.get("sandbox_ok"):
        return "ok"
    if et in _ENV_FAILURE_TYPES:
        return "env"
    if et:
        return "failed"
    return "not_run"


def _summarize(node: str, update: dict) -> dict:
    if not isinstance(update, dict):
        return {}
    u = update
    if node == "use_case_generator":
        return {"candidates": len(u.get("use_case_candidates", []) or []),
                "critic_rounds": u.get("use_case_critic_rounds"),
                "critic_scores": u.get("use_case_critic_scores")}
    if node == "solution_generator":
        return {"critic_scores": u.get("solution_critic_scores"),
                "critic_rounds": u.get("solution_critic_rounds"),
                "sandbox_ok": u.get("sandbox_ok"),
                "sandbox_ran": _sandbox_ran(u),
                "sandbox_error_type": u.get("sandbox_error_type"),
                "sandbox_stderr": (u.get("sandbox_stderr", "") or "")[:1500],
                "solution_lines": len((u.get("solution_code", "") or "").splitlines())}
    if node == "solution_runner":
        return {"sandbox_ok": u.get("sandbox_ok"),
                "sandbox_ran": _sandbox_ran(u),
                "sandbox_error_type": u.get("sandbox_error_type"),
                "sandbox_stdout": (u.get("sandbox_stdout", "") or "")[:1500],
                "sandbox_stderr": (u.get("sandbox_stderr", "") or "")[:1500]}
    if node == "scope_verifier":
        return {"scope_verdict": u.get("scope_verdict"), "scope_flags": u.get("scope_flags", [])}
    if node == "test_case_generator":
        return {"test_case_count": len(u.get("test_cases", []) or []),
                "critic_rounds": u.get("test_critic_rounds")}
    if node == "dual_verifier":
        return {"verification_verdict": u.get("verification_verdict"),
                "feedback": u.get("verification_feedback", ""),
                "static_check_result": u.get("static_check_result"),
                "llm_judge_result": u.get("llm_judge_result"),
                "evaluation_scores": u.get("evaluation_scores", [])}
    if node == "student_simulator":
        return {"student_sim_verdict": u.get("student_sim_verdict"),
                "weak_test": u.get("weak_test", False),
                "reference_run": u.get("student_reference_run", {}),
                "results": u.get("student_eval_results", [])}
    if node == "output_packager":
        return {"bundle_zip_path": u.get("bundle_zip_path")}
    return {}


def _gate_state(gate: str, values: dict) -> dict:
    if gate == "dev_gate":
        return {"use_case_candidates": values.get("use_case_candidates", [])}
    if gate == "solution_review":
        return {"solution_code": values.get("solution_code", ""),
                "sandbox_ok": values.get("sandbox_ok"),
                "sandbox_ran": _sandbox_ran(values),
                "sandbox_error_type": values.get("sandbox_error_type", ""),
                "sandbox_stdout": (values.get("sandbox_stdout", "") or "")[:4000],
                "sandbox_stderr": (values.get("sandbox_stderr", "") or "")[:4000],
                "solution_critic_scores": values.get("solution_critic_scores", {}),
                "scope_flags": values.get("scope_flags", [])}
    if gate == "test_review":
        return {"test_cases": values.get("test_cases", []),
                "weak_test": values.get("weak_test", False),
                "reference_run": values.get("student_reference_run", {}),
                "student_eval_results": values.get("student_eval_results", []),
                "student_variants": [
                    {"variant_type": v.get("variant_type"), "description": v.get("description")}
                    for v in values.get("student_variants", [])
                ]}
    return {}


def _store_final(ctx: dict, values: dict):
    pid, q = ctx["project_id"], ctx["q_index"]
    PROJECTS.setdefault(pid, {}).setdefault("states", {})[q] = dict(values)


def _mark_completed(project_id: str, q_index: int, use_case_title: str = ""):
    """Persist a question's completed status to output/<project_id>/project.json."""
    try:
        update_question(project_id, q_index, status="completed",
                        use_case_title=use_case_title)
        if project_id in PROJECTS:
            PROJECTS[project_id]["meta"] = load_project(project_id)
    except Exception:  # noqa: BLE001 — status persistence is best-effort
        pass


def _write_record(ctx: dict, status: str, values: dict | None = None, errors=None):
    """Persist a run record (selected use case + node progression + outcome) for history/replay."""
    from datetime import datetime, timezone

    values = values or {}
    record = {
        "run_id": ctx["config"]["configurable"]["thread_id"],
        "project_id": ctx["project_id"],
        "q_index": ctx["q_index"],
        "toughness": ctx.get("toughness", ""),
        "session_id": ctx.get("session_id", ""),
        "use_case_title": ctx.get("use_case_title", ""),
        "status": status,
        "node_sequence": ctx.get("trace", []),
        "gate_decisions": ctx.get("gate_decisions", []),
        "output_dir": f"output/{ctx['config']['configurable']['thread_id']}" if status == "completed" else "",
        "bundle_zip_path": values.get("bundle_zip_path", ""),
        "errors": errors if errors is not None else values.get("errors", []),
        "usage": ctx["usage_cb"].summary() if ctx.get("usage_cb") else {},
        "ended_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        save_run_record(ctx["project_id"], record["run_id"], record)
    except Exception:  # noqa: BLE001
        pass


async def _stream(run_id: str):
    ctx = RUNS.get(run_id)
    if not ctx:
        yield _sse("error", {"message": f"unknown run {run_id}"})
        return
    graph, config = ctx["graph"], ctx["config"]
    # Attach the per-run usage callback so token counts accrue across every LLM call in the run.
    run_config = {**config, "callbacks": [ctx["usage_cb"]]} if ctx.get("usage_cb") else config
    pending = ctx.pop("pending_input", None)  # initial dict on first segment, None on resume
    try:
        async for chunk in graph.astream(pending, run_config, stream_mode="updates"):
            for node, update in (chunk or {}).items():
                summary = _summarize(node, update)
                ctx.setdefault("trace", []).append({"node": node, "data": summary})
                yield _sse("node", {"run_id": run_id, "node": node, "data": summary})
    except Exception as e:  # noqa: BLE001
        ctx["finished"] = True
        _write_record(ctx, "error", errors=[str(e)])
        yield _sse("error", {"run_id": run_id, "message": str(e)})
        return

    state = graph.get_state(config)
    nxt = state.next
    values = state.values
    if nxt:
        gate = nxt[0]
        yield _sse("gate_open", {"run_id": run_id, "gate": gate, "state": _gate_state(gate, values)})
        return

    # Graph reached END — this run is over (whether success or exhausted-retries failure).
    ctx["finished"] = True
    # output_packager sets bundle_zip_path on real success; if it's absent the graph terminated at
    # error_terminal (retries exhausted) — report that as a failure.
    usage = ctx["usage_cb"].summary() if ctx.get("usage_cb") else {}
    if values.get("bundle_zip_path"):
        _store_final(ctx, values)
        _write_record(ctx, "completed", values=values)
        _mark_completed(ctx["project_id"], ctx["q_index"],
                        use_case_title=ctx.get("use_case_title", ""))
        yield _sse("done", {
            "run_id": run_id,
            "bundle_zip_path": values.get("bundle_zip_path", ""),
            "output_dir": f"output/{run_id}",
            "usage": usage,
        })
    else:
        errs = values.get("errors", []) or ["Pipeline terminated before producing output (retries exhausted)."]
        _write_record(ctx, "failed", values=values, errors=errs)
        update_question(ctx["project_id"], ctx["q_index"],
                        status="failed", last_run_id=run_id,
                        use_case_title=ctx.get("use_case_title", ""))
        yield _sse("failed", {"run_id": run_id, "errors": errs, "usage": usage})


# --------------------------------------------------------------------------- routes

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest")
async def ingest(
    session_id: str = Form(...),
    session_number: int = Form(1),
    py_file: UploadFile = File(...),
    md_file: UploadFile = File(...),
):
    """Upload a session's solution .py + reading .md, save under data/uploads/<session_id>/, and
    ingest into the local store — so users onboard a session from the browser (no CLI, no paths)."""
    from pathlib import Path
    from ingestion.loader import ingest_session

    safe = "".join(c for c in session_id if c.isalnum() or c in "-_") or "session"
    dest = Path("data/uploads") / safe  # mirrors existing data/uploads/<session_id> layout
    dest.mkdir(parents=True, exist_ok=True)
    py_path = dest / "session_code.py"
    md_path = dest / "reading_material.md"
    py_path.write_bytes(await py_file.read())
    md_path.write_bytes(await md_file.read())

    try:
        stats = ingest_session(safe, session_number, str(py_path), str(md_path))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"ingest failed: {e}")
    return {
        "session_id": safe,
        "py_path": str(py_path),
        "md_path": str(md_path),
        "chunks": stats,
    }


@app.post("/projects")
def create_project(body: CreateProject):
    project = new_project(body.name, body.num_questions)
    save_project(project)
    PROJECTS[project["id"]] = {"meta": project, "states": {}}
    return project


@app.get("/projects")
def get_projects():
    """List all projects from disk (survives backend restarts) — history."""
    return {"projects": list_projects()}


@app.get("/runs")
def get_all_runs():
    """Global run history across all projects (newest first)."""
    return {"runs": list_all_runs()}


@app.get("/usage")
def get_usage():
    """Cost/usage: aggregated pipeline token totals + OpenRouter account credit usage."""
    totals = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cost_usd": 0.0, "runs": 0}
    for s in list_all_runs(limit=100000):
        rec = load_run_record(s["project_id"], s["run_id"])
        u = (rec or {}).get("usage") or {}
        totals["prompt_tokens"] += u.get("prompt_tokens", 0)
        totals["completion_tokens"] += u.get("completion_tokens", 0)
        totals["total_tokens"] += u.get("total_tokens", 0)
        totals["cost_usd"] += u.get("cost_usd", 0.0)
        totals["runs"] += 1
    totals["cost_usd"] = round(totals["cost_usd"], 4)

    account = None
    try:
        import httpx

        s = get_settings()
        r = httpx.get(
            f"{s.llm_base_url.rstrip('/')}/auth/key",
            headers={"Authorization": f"Bearer {s.openrouter_api_key}"},
            timeout=8,
        )
        if r.status_code == 200:
            d = r.json().get("data", {})
            account = {
                "usage": d.get("usage"),
                "limit": d.get("limit"),
                "limit_remaining": d.get("limit_remaining"),
                "is_free_tier": d.get("is_free_tier"),
            }
        else:
            account = {"error": f"HTTP {r.status_code}"}
    except Exception as e:  # noqa: BLE001
        account = {"error": str(e)}

    return {"pipeline": totals, "account": account}


def _ensure_project(project_id: str) -> dict:
    """Return the in-memory project, hydrating from disk if needed. 404 if it doesn't exist."""
    if project_id not in PROJECTS:
        try:
            meta = load_project(project_id)
        except Exception:
            raise HTTPException(404, "project not found")
        PROJECTS[project_id] = {"meta": meta, "states": {}}
    return PROJECTS[project_id]


@app.get("/projects/{project_id}")
def get_project(project_id: str):
    p = _ensure_project(project_id)
    return {"meta": p["meta"], "completed_questions": sorted(p.get("states", {}).keys())}


@app.get("/projects/{project_id}/runs")
def get_runs(project_id: str):
    _ensure_project(project_id)
    return {"runs": list_run_records(project_id)}


@app.get("/projects/{project_id}/runs/{run_id}")
def get_run(project_id: str, run_id: str):
    rec = load_run_record(project_id, run_id)
    if not rec:
        raise HTTPException(404, "run record not found")
    return rec


def _attempts_used(project_id: str, q: int) -> int:
    """How many full runs a question has consumed = persisted run records (finished attempts)
    for this q_index + any in-flight runs not yet finished. Used to enforce the rerun cap."""
    records = sum(1 for r in list_run_records(project_id) if r.get("q_index") == q)
    in_flight = sum(
        1
        for c in RUNS.values()
        if c.get("project_id") == project_id and c.get("q_index") == q and not c.get("finished")
    )
    return records + in_flight


def _run_quota(project_id: str, q: int) -> dict:
    limit = get_settings().max_runs_per_question
    used = _attempts_used(project_id, q)
    unlimited = limit is None or limit <= 0
    return {
        "used": used,
        "limit": limit,
        "unlimited": unlimited,
        "remaining": None if unlimited else max(0, limit - used),
    }


@app.get("/projects/{project_id}/questions/{q}/quota")
def get_run_quota(project_id: str, q: int):
    """Rerun budget for a question so the UI can show remaining attempts / disable the run button."""
    _ensure_project(project_id)
    return _run_quota(project_id, q)


@app.post("/projects/{project_id}/questions/{q}/run")
def start_run(project_id: str, q: int, body: StartRun):
    _ensure_project(project_id)
    quota = _run_quota(project_id, q)
    if not quota["unlimited"] and quota["used"] >= quota["limit"]:
        raise HTTPException(
            429,
            f"Rerun limit reached for question {q + 1}: {quota['used']}/{quota['limit']} runs used. "
            f"Raise MAX_RUNS_PER_QUESTION in the backend .env to allow more (cost guard).",
        )
    run_id = "run_" + uuid.uuid4().hex[:10]
    configure = body.mode == "configure"
    graph, _ = (build_configure_graph if configure else build_graph)(with_interrupt=True)
    config = {"configurable": {"thread_id": run_id}}
    initial = {
        "session_id": body.session_id,
        "session_number": body.session_number,
        "session_py_path": body.py_path,
        "reading_material_path": body.md_path,
        "toughness": body.toughness,
        "run_id": run_id,
        "solution_generation_attempt": 0,
        "test_generation_attempt": 0,
        "errors": [],
    }
    if configure:
        # Inject the user-provided solution so scope_verifier + downstream use it directly.
        try:
            initial["solution_code"] = Path(body.py_path).read_text(encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            raise HTTPException(400, f"could not read solution file: {e}")
    RUNS[run_id] = {"graph": graph, "config": config, "project_id": project_id,
                    "q_index": q, "pending_input": initial,
                    "toughness": body.toughness, "session_id": body.session_id,
                    "trace": [], "gate_decisions": [], "use_case_title": "",
                    "usage_cb": UsageCallback()}
    return EventSourceResponse(_stream(run_id))


@app.post("/runs/{run_id}/gate")
def submit_gate(run_id: str, body: GateDecision):
    ctx = RUNS.get(run_id)
    if not ctx:
        raise HTTPException(404, "run not found")
    graph, config = ctx["graph"], ctx["config"]
    values = graph.get_state(config).values

    if body.gate == "dev_gate":
        uc = body.approved_use_case or _pick_use_case(values.get("use_case_candidates", []))
        ctx["use_case_title"] = (uc or {}).get("title", "")  # record the human's selection
        graph.update_state(config, {"approved_use_case": uc, "dev_gate_action": body.action})
    elif body.gate == "solution_review" and body.feedback:
        # Human rejection with feedback — recorded for the record; note the current graph
        # has no edge back from solution_review, so this is advisory in the MVP.
        graph.update_state(config, {"human_solution_feedback": body.feedback})
    else:
        graph.update_state(config, {})  # approve pass-through

    ctx.setdefault("gate_decisions", []).append({
        "gate": body.gate, "action": body.action,
        "use_case_title": ctx.get("use_case_title", "") if body.gate == "dev_gate" else "",
        "feedback": body.feedback,
    })
    ctx["pending_input"] = None
    return EventSourceResponse(_stream(run_id))


@app.post("/projects/{project_id}/aggregate")
def aggregate(project_id: str, body: Aggregate):
    p = PROJECTS.get(project_id)
    if not p:
        raise HTTPException(404, "project not found")
    states = [p["states"][k] for k in sorted(p.get("states", {}).keys())]
    if not states:
        raise HTTPException(400, "no completed questions to aggregate")
    from pipeline.project import project_dir

    result = aggregate_project(
        states, resource_id=body.resource_id, zip_title=body.zip_title,
        tests_download_url=body.tests_download_url, output_dir=str(project_dir(project_id)),
    )
    p["artifacts"] = result
    return result


@app.get("/projects/{project_id}/bundle.zip")
def download_bundle(project_id: str):
    p = PROJECTS.get(project_id)
    if not p or "artifacts" not in p:
        raise HTTPException(404, "no aggregated bundle; call /aggregate first")
    return FileResponse(p["artifacts"]["json_zip"], media_type="application/zip", filename="questions.zip")


@app.get("/projects/{project_id}/sheets.xlsx")
def download_sheets(project_id: str):
    p = PROJECTS.get(project_id)
    if not p or "artifacts" not in p:
        raise HTTPException(404, "no aggregated sheets; call /aggregate first")
    return FileResponse(
        p["artifacts"]["sheets"],
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="portal_sheets.xlsx",
    )


# --------------------------------------------------------------------------- response re-import (Part D)

@app.post("/response/parse")
async def response_parse(file: UploadFile = File(...)):
    from scripts.response_processor import parse_response_zip

    data = await file.read()
    try:
        return {"questions": parse_response_zip(data)}
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"could not parse response.zip: {e}")


@app.post("/response/remap")
def response_remap(body: Remap):
    from scripts.response_processor import format_escaped_test_cases, remap_test_cases

    remapped = remap_test_cases(body.response_test_cases, body.local_test_cases)
    return {"test_cases": remapped, "escaped": format_escaped_test_cases(remapped)}
