"""Multi-question projects: run N questions through the graph and aggregate the outputs.

The functions here are the reusable core shared by the CLI (`scripts/project_runner.py`) and
the FastAPI backend. `run_question_headless` auto-approves the three human gates; the API layer
instead streams the gates for human review (it reuses `aggregate_project`).
"""

import json
import uuid
from pathlib import Path

from config.settings import get_settings
from pipeline.graph import build_graph, build_configure_graph
from scripts.json_conversion import build_code_zip, build_ide_entry, build_json_bundle
from scripts.question_json_builder import build_question_json
from scripts.sheet_generator import generate_sheets


# --------------------------------------------------------------------------- project state

def new_project(name: str, num_questions: int, project_id: str = "") -> dict:
    project_id = project_id or ("proj_" + uuid.uuid4().hex[:8])
    return {
        "id": project_id,
        "name": name,
        "num_questions": num_questions,
        "questions": [{"index": i, "status": "not_started"} for i in range(num_questions)],
    }


def project_dir(project_id: str) -> Path:
    return Path(get_settings().output_dir) / project_id


def save_project(project: dict) -> Path:
    d = project_dir(project["id"])
    d.mkdir(parents=True, exist_ok=True)
    p = d / "project.json"
    p.write_text(json.dumps(project, indent=2), encoding="utf-8")
    return p


def load_project(project_id: str) -> dict:
    return json.loads((project_dir(project_id) / "project.json").read_text(encoding="utf-8"))


def list_projects() -> list[dict]:
    """Scan output/*/project.json → project summaries (survives backend restarts)."""
    root = Path(get_settings().output_dir)
    projects = []
    if not root.exists():
        return projects
    for pj in sorted(root.glob("*/project.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            data = json.loads(pj.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        questions = data.get("questions", [])
        projects.append({
            "id": data.get("id", pj.parent.name),
            "name": data.get("name", ""),
            "num_questions": data.get("num_questions", len(questions)),
            "completed": sum(1 for q in questions if q.get("status") == "completed"),
            "questions": questions,
        })
    return projects


def update_question(project_id: str, q_index: int, **fields) -> None:
    """Merge fields (status, last_run_id, use_case_title, ...) into a question in project.json."""
    try:
        project = load_project(project_id)
    except Exception:  # noqa: BLE001
        return
    for q in project.get("questions", []):
        if q.get("index") == q_index:
            q.update(fields)
    save_project(project)


# --------------------------------------------------------------------------- run records

def runs_dir(project_id: str) -> Path:
    d = project_dir(project_id) / "runs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_run_record(project_id: str, run_id: str, record: dict) -> Path:
    p = runs_dir(project_id) / f"{run_id}.json"
    p.write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
    return p


def list_run_records(project_id: str) -> list[dict]:
    d = project_dir(project_id) / "runs"
    if not d.exists():
        return []
    out = []
    for f in sorted(d.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except Exception:  # noqa: BLE001
            continue
    return out


def load_run_record(project_id: str, run_id: str) -> dict | None:
    p = project_dir(project_id) / "runs" / f"{run_id}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def list_all_runs(limit: int = 100) -> list[dict]:
    """Scan output/*/runs/*.json across all projects → newest-first run summaries (global history)."""
    root = Path(get_settings().output_dir)
    if not root.exists():
        return []
    files = sorted(root.glob("*/runs/*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    out = []
    for f in files[:limit]:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        out.append({
            "run_id": r.get("run_id", f.stem),
            "project_id": r.get("project_id", f.parent.parent.name),
            "q_index": r.get("q_index"),
            "use_case_title": r.get("use_case_title", ""),
            "toughness": r.get("toughness", ""),
            "status": r.get("status", ""),
            "ended_at": r.get("ended_at", ""),
        })
    return out


# --------------------------------------------------------------------------- headless run

def _pick_use_case(candidates: list[dict]):
    return next((c for c in candidates if c.get("recommendation") == "GOOD"),
                candidates[0] if candidates else None)


def run_question_headless(
    session_id: str,
    session_number: int,
    py_path: str,
    md_path: str,
    toughness: str,
    run_id: str = "",
    use_case_index: int | None = None,
    use_case_title: str | None = None,
) -> dict:
    """Drive one question through the full graph, auto-approving the 3 gates. Returns final state.

    By default the dev gate auto-picks the first GOOD candidate. Pass use_case_index or
    use_case_title to target a specific candidate (mirrors a human selection in the UI).
    """
    graph, _ = build_graph(with_interrupt=True)
    run_id = run_id or ("hl" + uuid.uuid4().hex[:6])
    config = {"configurable": {"thread_id": run_id}}

    initial = {
        "session_id": session_id,
        "session_number": session_number,
        "session_py_path": py_path,
        "reading_material_path": md_path,
        "toughness": toughness,
        "run_id": run_id,
        "solution_generation_attempt": 0,
        "test_generation_attempt": 0,
        "errors": [],
    }
    graph.invoke(initial, config)  # -> pauses before dev_gate

    cands = graph.get_state(config).values.get("use_case_candidates", [])
    chosen = None
    if use_case_title is not None:
        chosen = next((c for c in cands if c.get("title") == use_case_title), None)
    if chosen is None and use_case_index is not None and 0 <= use_case_index < len(cands):
        chosen = cands[use_case_index]
    if chosen is None:
        chosen = _pick_use_case(cands)
    graph.update_state(config, {"approved_use_case": chosen, "dev_gate_action": "APPROVE"})

    # Resume through remaining interrupts (solution_review, test_review), auto-approving.
    for _ in range(6):
        graph.invoke(None, config)
        if not graph.get_state(config).next:
            break
        graph.update_state(config, {})

    return dict(graph.get_state(config).values)


def run_configure_headless(
    session_id: str,
    session_number: int,
    py_path: str,
    md_path: str,
    toughness: str,
    run_id: str = "",
) -> dict:
    """Configure mode headless: validate a user-provided solution then run downstream (question →
    tests → package), auto-approving the 2 gates. Hard-stops if the solution fails scope."""
    graph, _ = build_configure_graph(with_interrupt=True)
    run_id = run_id or ("cfg" + uuid.uuid4().hex[:6])
    config = {"configurable": {"thread_id": run_id}}
    try:
        solution_code = Path(py_path).read_text(encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        return {"errors": [f"could not read solution file: {e}"], "run_id": run_id}

    initial = {
        "session_id": session_id,
        "session_number": session_number,
        "session_py_path": py_path,
        "reading_material_path": md_path,
        "toughness": toughness,
        "run_id": run_id,
        "solution_code": solution_code,
        "solution_generation_attempt": 0,
        "test_generation_attempt": 0,
        "errors": [],
    }
    graph.invoke(initial, config)  # runs until first gate (solution_review) or error_terminal
    for _ in range(6):
        if not graph.get_state(config).next:
            break
        graph.update_state(config, {})  # approve the pass-through gate
        graph.invoke(None, config)
    return dict(graph.get_state(config).values)


# --------------------------------------------------------------------------- aggregation

def aggregate_project(
    question_states: list[dict],
    resource_id: str,
    zip_title: str,
    tests_download_url: str = "",
    output_dir: str = "",
) -> dict:
    """Aggregate N completed question states into the combined portal artifacts.

    Produces (in output_dir): <zip_title>.zip (2-file JSON bundle for all questions),
    per-question PrefillCode_N.zip + Solution_N.zip, portal_sheets.xlsx, and input_questions.json.
    """
    output_dir = output_dir or str(Path(get_settings().output_dir) / ("proj_" + uuid.uuid4().hex[:8]))
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    ide_entries, set_entries, sheet_qs = [], [], []
    for i, state in enumerate(question_states):
        qj = build_question_json(
            question_text_md=state.get("question_text_md", ""),
            test_cases=state.get("test_cases", []),
            toughness=state.get("toughness", "EASY"),
        )
        ide, set_entry = build_ide_entry(qj, order=2 + i, question_set_id=resource_id)
        solution = state.get("solution_file") or state.get("solution_code", "")
        ide_entries.append(ide)
        set_entries.append(set_entry)
        sheet_qs.append({"ide_entry": ide, "solution_code": solution})
        build_code_zip(state.get("boilerplate_code", ""), "", "", f"PrefillCode_{i + 1}", output_dir)
        build_code_zip(solution, "", "", f"Solution_{i + 1}", output_dir)

    json_zip = build_json_bundle(ide_entries, set_entries, zip_title or "questions", output_dir)
    sheets = generate_sheets(sheet_qs, resource_id, tests_download_url, output_dir)
    (Path(output_dir) / "input_questions.json").write_text(
        json.dumps(ide_entries, indent=4, ensure_ascii=False), encoding="utf-8"
    )

    return {
        "output_dir": output_dir,
        "json_zip": str(json_zip),
        "sheets": str(sheets),
        "num_questions": len(ide_entries),
    }
