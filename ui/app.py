"""Coding Question Generator — Single-page agentic Streamlit UI.

Phases: input → running_1_2 → dev_gate → running_3_4 → solution_review
        → running_5_8 → test_review → running_9 → results

Launch: streamlit run ui/app.py
"""

import json
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)

st.set_page_config(page_title="Coding Question Generator", page_icon="🎯", layout="wide")

OUTPUT_DIR = PROJECT_ROOT / "output"
UPLOAD_DIR = PROJECT_ROOT / "data" / "uploads"


# ── Session state ─────────────────────────────────────────────────────────────
def _defaults():
    return {
        "phase": "input",
        "session_id": "", "session_number": 1, "toughness": "MEDIUM",
        "py_content": "", "md_content": "", "py_path": "", "md_path": "",
        "run_id": "",
        # Gate data stored so we can navigate back
        "gate_data": None,
        "solution_data": None,   # solution_code + scope info for review
        "test_data": None,       # test_cases + verification for review
        # Multi-use-case
        "approved_use_cases": [],
        "current_uc_index": 0,
        "all_results": [],       # list of run results for multi-use-case
        # Pipeline
        "pipeline_result": None, "pipeline_error": None, "log": [],
        # History viewing
        "viewing_history_run": None,
    }

for k, v in _defaults().items():
    if k not in st.session_state:
        st.session_state[k] = v

def _log(msg): st.session_state.log.append(msg)

def _get_graph_and_config():
    return st.session_state.get("_graph"), st.session_state.get("_config")


def _show_output_tabs(run_dir: Path):
    """Display output file tabs for a given run directory."""
    if not run_dir.exists():
        st.info("Output directory not found.")
        return

    tabs = st.tabs(["Question Text", "Solution", "Boilerplate", "Test Cases", "Question JSON", "Sheet Row"])
    files = [
        ("question_text.md", "markdown", True),
        ("solution.py", "python", False),
        ("boilerplate.py", "python", False),
        ("test_cases.json", "json", False),
        ("input_questions.json", "json", False),
        ("sheet_row.json", "json", False),
    ]
    for tab, (fname, lang, render_md) in zip(tabs, files):
        with tab:
            fp = run_dir / fname
            if fp.exists():
                content = fp.read_text(encoding="utf-8")
                if render_md:
                    view = st.radio("View:", ["Rendered", "Raw"], horizontal=True, key=f"v_{fname}_{run_dir.name}")
                    if view == "Rendered": st.markdown(content)
                    else: st.code(content, language=lang)
                elif lang == "json":
                    try: st.json(json.loads(content))
                    except Exception: st.code(content, language="json")
                else:
                    st.code(content, language=lang)
            else:
                st.info(f"`{fname}` not found")


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ Settings")

    env_path = PROJECT_ROOT / ".env"
    current_env = {}
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                current_env[k.strip()] = v.strip()

    with st.expander("API & Model Config", expanded=not env_path.exists()):
        api_key = st.text_input("OpenRouter API Key", value=current_env.get("OPENROUTER_API_KEY", ""), type="password")
        model = st.text_input("LLM Model", value=current_env.get("LLM_MODEL", "anthropic/claude-haiku-4-5"))
        base_url = st.text_input("Base URL", value=current_env.get("LLM_BASE_URL", "https://openrouter.ai/api/v1"))

        if st.button("Save & Apply", use_container_width=True):
            env_path.write_text(
                f"OPENROUTER_API_KEY={api_key}\nLLM_MODEL={model}\nLLM_BASE_URL={base_url}\nCHROMA_PERSIST_DIR=./chroma_data\n",
                encoding="utf-8",
            )
            from config.settings import clear_settings_cache
            from config.llm import clear_llm_cache
            clear_settings_cache()
            clear_llm_cache()
            st.success("Settings saved and applied!")

    st.divider()

    # History
    with st.expander("History", expanded=False):
        if OUTPUT_DIR.exists():
            runs = sorted(
                [d for d in OUTPUT_DIR.iterdir() if d.is_dir() and (d / "question_text.md").exists()],
                key=lambda d: d.stat().st_mtime, reverse=True,
            )
            if runs:
                for run_dir in runs[:20]:
                    rid = run_dir.name
                    mtime = datetime.fromtimestamp(run_dir.stat().st_mtime).strftime("%b %d %H:%M")
                    # Try to get session info
                    label = rid
                    sr = run_dir / "sheet_row.json"
                    if sr.exists():
                        try:
                            info = json.loads(sr.read_text(encoding="utf-8"))
                            label = f"{info.get('session_display_id', rid)}"
                        except Exception:
                            pass
                    if st.button(f"{label} — {mtime}", key=f"hist_{rid}", use_container_width=True):
                        st.session_state.viewing_history_run = rid
                        st.session_state.phase = "view_history"
                        st.rerun()
            else:
                st.caption("No past runs yet")
        else:
            st.caption("No output directory")

    st.divider()

    try:
        from db.curriculum import get_collection_count as cc
        from db.memory import get_collection_count as mc
        st.caption(f"Curriculum: {cc()} chunks | Memory: {mc()} records")
    except Exception:
        st.caption("DB not initialized")

    if st.session_state.run_id:
        st.caption(f"Run: `{st.session_state.run_id}`")

    if st.button("Load Eval Sets", use_container_width=True):
        try:
            from evals.loader import load_all
            total = load_all()
            st.success(f"Loaded {total} eval records")
        except Exception as e:
            st.error(str(e))

    if st.button("Load Reference Data", use_container_width=True, help="Load 14 reference questions + reading materials from completed course"):
        try:
            from ingestion.loader import ingest_reference_data
            stats = ingest_reference_data()
            if stats.get("skipped"):
                st.info("Reference data already loaded")
            else:
                st.success(f"Loaded {stats.get('questions', 0)} questions + {stats.get('reading_chunks', 0)} RM chunks")
        except Exception as e:
            st.error(str(e))

    st.divider()
    if st.button("Reset All", use_container_width=True):
        for k, v in _defaults().items():
            st.session_state[k] = v
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PHASES
# ══════════════════════════════════════════════════════════════════════════════

st.title("Coding Question Generator")
phase = st.session_state.phase

# ── INPUT ─────────────────────────────────────────────────────────────────────
if phase == "input":
    st.markdown("Upload session code & reading material, then click **Generate**.")

    c1, c2, c3 = st.columns(3)
    with c1: st.session_state.session_id = st.text_input("Session ID", value=st.session_state.session_id, placeholder="e.g. tool-calling-groq-v1")
    with c2: st.session_state.session_number = st.number_input("Session #", min_value=1, value=st.session_state.session_number)
    with c3: st.session_state.toughness = st.selectbox("Difficulty", ["EASY", "MEDIUM", "HARD"], index=["EASY", "MEDIUM", "HARD"].index(st.session_state.toughness))

    col_py, col_md = st.columns(2)
    with col_py:
        st.subheader("Session Code (.py)")
        t1, t2 = st.tabs(["Upload", "Paste"])
        with t1:
            f = st.file_uploader("Upload .py", type=["py"], key="py_up")
            if f: st.session_state.py_content = f.read().decode("utf-8")
        with t2:
            v = st.text_area("Paste code", value=st.session_state.py_content, height=300, key="py_paste")
            if v: st.session_state.py_content = v
        if st.session_state.py_content:
            with st.expander("Preview"): st.code(st.session_state.py_content, language="python")

    with col_md:
        st.subheader("Reading Material (.md)")
        t1, t2 = st.tabs(["Upload", "Paste"])
        with t1:
            f = st.file_uploader("Upload .md", type=["md", "txt"], key="md_up")
            if f: st.session_state.md_content = f.read().decode("utf-8")
        with t2:
            v = st.text_area("Paste content", value=st.session_state.md_content, height=300, key="md_paste")
            if v: st.session_state.md_content = v
        if st.session_state.md_content:
            with st.expander("Preview"): st.markdown(st.session_state.md_content[:2000])

    st.divider()
    ready = bool(st.session_state.session_id and st.session_state.py_content and st.session_state.md_content)
    if not ready:
        missing = [n for n, v in [("Session ID", st.session_state.session_id), ("Code", st.session_state.py_content), ("Material", st.session_state.md_content)] if not v]
        st.warning(f"Provide: {', '.join(missing)}")

    if st.button("Generate Question", type="primary", disabled=not ready, use_container_width=True):
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        sdir = UPLOAD_DIR / st.session_state.session_id
        sdir.mkdir(parents=True, exist_ok=True)
        py_p, md_p = sdir / "session_code.py", sdir / "reading_material.md"
        py_p.write_text(st.session_state.py_content, encoding="utf-8")
        md_p.write_text(st.session_state.md_content, encoding="utf-8")
        st.session_state.py_path = str(py_p)
        st.session_state.md_path = str(md_p)
        st.session_state.run_id = str(uuid.uuid4())[:8]
        st.session_state.log = []
        st.session_state.all_results = []
        st.session_state.current_uc_index = 0
        st.session_state.phase = "running_1_2"
        st.rerun()


# ── RUNNING STAGES 1-2 ───────────────────────────────────────────────────────
elif phase == "running_1_2":
    st.info("Running Stages 1-2 (Session Analysis + Use Case Generation)...")
    try:
        from ingestion.loader import ingest_session
        from pipeline.graph import build_graph

        stats = ingest_session(session_id=st.session_state.session_id, session_number=st.session_state.session_number, py_path=st.session_state.py_path, md_path=st.session_state.md_path)
        _log(f"Ingested {stats['total']} chunks")

        graph, ckpt = build_graph(with_interrupt=True)
        config = {"configurable": {"thread_id": st.session_state.run_id}}
        st.session_state["_graph"] = graph
        st.session_state["_config"] = config

        result = graph.invoke({
            "session_id": st.session_state.session_id, "session_number": st.session_state.session_number,
            "session_py_path": st.session_state.py_path, "reading_material_path": st.session_state.md_path,
            "toughness": st.session_state.toughness, "run_id": st.session_state.run_id,
            "solution_generation_attempt": 0, "test_generation_attempt": 0, "errors": [],
        }, config)

        _log("Stage 1 (Session Analyser) — done")
        _log("Stage 2 (Use Case Generator) — done")

        st.session_state.gate_data = {
            "session_id": st.session_state.session_id, "toughness": st.session_state.toughness,
            "run_id": st.session_state.run_id,
            "context_object": result.get("context_object", {}),
            "use_case_candidates": result.get("use_case_candidates", []),
        }
        st.session_state.phase = "dev_gate"
        st.rerun()
    except Exception as e:
        st.error(f"Pipeline error: {e}")
        _log(f"ERROR: {e}")


# ── DEV GATE (multi-select) ──────────────────────────────────────────────────
elif phase == "dev_gate":
    gate = st.session_state.gate_data
    if not gate:
        st.error("No gate data.")
        if st.button("Back to Input"): st.session_state.phase = "input"; st.rerun()
        st.stop()

    st.success("Stages 1-2 complete. Select use case(s) to generate questions for.")

    ctx = gate.get("context_object", {})
    with st.expander("Session Analysis"):
        st.markdown(f"**Summary:** {ctx.get('session_summary', 'N/A')}")
        st.markdown(f"**Libraries:** {', '.join(ctx.get('libraries', []))}")
        st.markdown(f"**Patterns:** {', '.join(ctx.get('api_patterns', []))}")

    st.divider()
    candidates = gate.get("use_case_candidates", [])
    if not candidates:
        st.warning("No candidates generated.")
        st.stop()

    st.subheader(f"Use Case Candidates ({len(candidates)})")

    # Multi-select via checkboxes
    selected = []
    for i, c in enumerate(candidates):
        rec = c.get("recommendation", "")
        icon = "✅" if rec == "GOOD" else "⚠️"
        checked = st.checkbox(f"{icon} {c.get('title', '?')}", key=f"uc_{i}")
        if checked:
            selected.append(i)
        with st.expander(f"{c.get('title', '?')}", expanded=False):
            st.markdown(f"**Scenario:** {c.get('scenario', '')}")
            st.markdown(f"**Target Concept:** {c.get('target_concept', '')}")
            st.markdown(f"**API:** {c.get('api_dependency', 'None')}")
            if rec == "GOOD": st.success(c.get("recommendation_reason", ""))
            else: st.warning(c.get("recommendation_reason", ""))

    st.divider()
    reason = st.text_input("Reason (optional):", key="gate_reason")

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Approve & Continue", type="primary", disabled=len(selected) == 0, use_container_width=True):
            approved = [candidates[i] for i in selected]
            st.session_state.approved_use_cases = approved
            st.session_state.current_uc_index = 0
            st.session_state._dev_response = {
                "approved_use_case": approved[0],
                "dev_gate_action": "APPROVE",
                "dev_decision_reason": reason or f"Approved: {', '.join(c['title'] for c in approved)}",
            }
            st.session_state.phase = "running_3_4"
            st.rerun()
    with c2:
        if st.button("Regenerate", use_container_width=True):
            st.session_state.phase = "running_1_2"
            st.rerun()
    with c3:
        if st.button("Back to Input", use_container_width=True):
            st.session_state.phase = "input"
            st.rerun()


# ── RUNNING STAGES 3-4 (Solution + Scope Verify) ─────────────────────────────
elif phase == "running_3_4":
    uc = st.session_state.approved_use_cases[st.session_state.current_uc_index]
    st.info(f"Generating solution for: **{uc.get('title', '?')}** ({st.session_state.current_uc_index + 1}/{len(st.session_state.approved_use_cases)})")

    graph, config = _get_graph_and_config()
    if not graph or not config:
        st.error("Pipeline state lost. Please re-run.")
        if st.button("Back to Input"): st.session_state.phase = "input"; st.rerun()
        st.stop()

    try:
        dev_response = st.session_state.get("_dev_response", {})
        graph.update_state(config, {
            "approved_use_case": dev_response.get("approved_use_case"),
            "dev_gate_action": dev_response.get("dev_gate_action", "APPROVE"),
            "dev_decision_reason": dev_response.get("dev_decision_reason", ""),
        })

        # Resume — will run stages 3-4 then pause at solution_review
        result = graph.invoke(None, config)
        _log(f"Stages 3-4 done for: {uc.get('title', '?')}")

        # Get current state from checkpoint for review
        state = graph.get_state(config)
        vals = state.values if hasattr(state, 'values') else (state if isinstance(state, dict) else {})

        st.session_state.solution_data = {
            "solution_code": vals.get("solution_code", ""),
            "scope_flags": vals.get("scope_flags", []),
            "scope_verdict": vals.get("scope_verdict", ""),
            "sdk_notes": vals.get("sdk_notes", []),
            "use_case_title": uc.get("title", ""),
            "sandbox_ok": vals.get("sandbox_ok"),
            "sandbox_error_type": vals.get("sandbox_error_type", ""),
            "sandbox_stdout": vals.get("sandbox_stdout", ""),
            "sandbox_stderr": vals.get("sandbox_stderr", ""),
            "solution_critic_scores": vals.get("solution_critic_scores", {}),
            "solution_critic_rounds": vals.get("solution_critic_rounds"),
        }
        st.session_state.phase = "solution_review"
        st.rerun()
    except Exception as e:
        st.error(f"Pipeline error: {e}")
        _log(f"ERROR stages 3-4: {e}")


# ── SOLUTION REVIEW ───────────────────────────────────────────────────────────
elif phase == "solution_review":
    sd = st.session_state.solution_data
    if not sd:
        st.error("No solution data.")
        st.stop()

    st.success(f"Solution generated for: **{sd.get('use_case_title', '?')}**")
    st.subheader("Review Generated Solution")

    st.code(sd.get("solution_code", "# No code generated"), language="python")

    # Sandbox execution result (real run of the solution before finalizing)
    sandbox_ok = sd.get("sandbox_ok")
    if sandbox_ok is not None:
        err_type = sd.get("sandbox_error_type", "")
        rounds = sd.get("solution_critic_rounds")
        round_note = f" · {rounds} critic round(s)" if rounds else ""
        if sandbox_ok:
            st.success(f"🧪 Sandbox: solution ran successfully{round_note}")
        elif err_type in ("MISSING_API_KEY", "IMPORT_ERROR"):
            st.warning(
                f"🧪 Sandbox: not fully run ({err_type}) — host is missing an API key or "
                f"library; the solution logic was not penalized{round_note}"
            )
        elif err_type == "SANDBOX_DISABLED":
            st.info("🧪 Sandbox disabled (ENABLE_SANDBOX=false) — solution was not executed")
        else:
            st.error(f"🧪 Sandbox: solution failed to run ({err_type or 'error'}){round_note}")
        with st.expander("Sandbox execution details"):
            if sd.get("solution_critic_scores"):
                st.markdown(f"**Critic scores:** {sd['solution_critic_scores']}")
            if sd.get("sandbox_stdout", "").strip():
                st.markdown("**stdout:**")
                st.code(sd["sandbox_stdout"][:4000])
            if sd.get("sandbox_stderr", "").strip():
                st.markdown("**stderr:**")
                st.code(sd["sandbox_stderr"][:4000])

    if sd.get("scope_flags"):
        with st.expander("Scope Verification Details"):
            for flag in sd["scope_flags"]:
                verdict = flag.get("verdict", "")
                icon = {"KEEP": "✅", "ALLOW_WITH_NOTE": "⚠️", "REVISE": "❌"}.get(verdict, "❓")
                st.markdown(f"{icon} **{flag.get('element', '')}** — {verdict}: {flag.get('reason', '')}")

    if sd.get("sdk_notes"):
        with st.expander("SDK Notes (will be added to question text)"):
            for note in sd["sdk_notes"]:
                st.markdown(f"- {note}")

    st.divider()

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Approve Solution", type="primary", use_container_width=True):
            # Resume pipeline — will run stages 5-8 then pause at test_review
            graph, config = _get_graph_and_config()
            if graph and config:
                try:
                    st.info("Running Stages 5-8 (Split, Q-Text, Test Cases, Verify)...")
                    result = graph.invoke(None, config)
                    _log("Stages 5-8 done")

                    state = graph.get_state(config)
                    vals = state.values if hasattr(state, 'values') else (state if isinstance(state, dict) else {})

                    st.session_state.test_data = {
                        "test_cases": vals.get("test_cases", []),
                        "verification_verdict": vals.get("verification_verdict", ""),
                        "verification_feedback": vals.get("verification_feedback", ""),
                        "question_text_md": vals.get("question_text_md", ""),
                        "boilerplate_code": vals.get("boilerplate_code", ""),
                        "evaluation_scores": vals.get("evaluation_scores", []),
                    }
                    st.session_state.phase = "test_review"
                    st.rerun()
                except Exception as e:
                    st.error(f"Pipeline error: {e}")
                    _log(f"ERROR stages 5-8: {e}")
    with c2:
        reject_reason = st.text_input("Rejection feedback:", key="sol_reject_reason")
        if st.button("Reject & Regenerate", use_container_width=True):
            _log(f"Solution rejected: {reject_reason}")
            # Rebuild graph fresh and re-run the full pipeline from scratch
            # (stages 1-2 are fast since data is already ingested)
            from pipeline.graph import build_graph
            new_run_id = str(uuid.uuid4())[:8]
            graph, ckpt = build_graph(with_interrupt=True)
            config = {"configurable": {"thread_id": new_run_id}}
            st.session_state["_graph"] = graph
            st.session_state["_config"] = config
            st.session_state.run_id = new_run_id

            try:
                # Re-run stages 1-2 (fast — data already in DB)
                result = graph.invoke({
                    "session_id": st.session_state.session_id,
                    "session_number": st.session_state.session_number,
                    "session_py_path": st.session_state.py_path,
                    "reading_material_path": st.session_state.md_path,
                    "toughness": st.session_state.toughness,
                    "run_id": new_run_id,
                    "solution_generation_attempt": 0,
                    "test_generation_attempt": 0,
                    "human_solution_feedback": reject_reason,  # Pass feedback to solution generator
                    "errors": [],
                }, config)
                _log(f"Re-ran stages 1-2 for retry (feedback: {reject_reason})")

                # Auto-approve the same use case and go to stages 3-4
                uc = st.session_state.approved_use_cases[st.session_state.current_uc_index]
                st.session_state._dev_response = {
                    "approved_use_case": uc,
                    "dev_gate_action": "APPROVE",
                    "dev_decision_reason": f"Retry after rejection: {reject_reason}",
                }
                st.session_state.phase = "running_3_4"
                st.rerun()
            except Exception as e:
                st.error(f"Retry failed: {e}")
                _log(f"ERROR retry: {e}")
    with c3:
        if st.button("Back to Use Cases", use_container_width=True):
            st.session_state.phase = "dev_gate"
            st.rerun()


# ── TEST CASE REVIEW ──────────────────────────────────────────────────────────
elif phase == "test_review":
    td = st.session_state.test_data
    if not td:
        st.error("No test data.")
        st.stop()

    st.success("Test cases generated. Review before final packaging.")

    # Show question text preview
    with st.expander("Question Text Preview", expanded=False):
        st.markdown(td.get("question_text_md", ""))

    # Show boilerplate
    with st.expander("Boilerplate Code (what students see)", expanded=False):
        st.code(td.get("boilerplate_code", ""), language="python")

    # Evaluation Scores
    scores = td.get("evaluation_scores", [])
    if scores:
        st.subheader("Evaluation Scores")
        score_rows = []
        for s in scores:
            score_rows.append({
                "ID": s.get("id", ""),
                "Name": s.get("name", ""),
                "Result": "✅ PASS" if s.get("static_pass") else "❌ FAIL",
                "Weight": s.get("weightage", 0),
            })
        st.dataframe(score_rows, use_container_width=True, hide_index=True)

        passed = sum(1 for s in scores if s.get("static_pass"))
        total = len(scores)
        pass_weight = sum(s.get("weightage", 0) for s in scores if s.get("static_pass"))
        total_weight = sum(s.get("weightage", 0) for s in scores)
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            st.metric("Test Cases Passed", f"{passed}/{total}")
        with col_m2:
            st.metric("Weight Score", f"{pass_weight:.1f}/{total_weight:.1f}")

        st.divider()

    # Show test cases
    st.subheader("Test Case Details")
    test_cases = td.get("test_cases", [])
    if test_cases:
        for tc in test_cases:
            # Find matching score
            tc_pass = None
            for s in scores:
                if s.get("id") == tc.get("id"):
                    tc_pass = s.get("static_pass")
                    break
            icon = "✅" if tc_pass else ("❌" if tc_pass is False else "❓")
            with st.expander(f"{icon} {tc.get('id', '?')}: {tc.get('name', '?')} — weight: {tc.get('weightage', 0)}"):
                st.markdown(f"**Condition:** {tc.get('condition', '')}")
                st.markdown(f"**Fail if:** {tc.get('fail_if', '')}")
                st.markdown(f"**Must contain:** `{tc.get('must_contain', [])}`")
                st.markdown(f"**Flexibility:** {tc.get('flexibility_note', '')}")

        total_w = sum(tc.get("weightage", 0) for tc in test_cases)
        st.caption(f"Total weightage: {total_w} (will be normalized to 10.0)")
    else:
        st.warning("No test cases generated.")

    if td.get("verification_feedback"):
        st.info(f"Verifier feedback: {td['verification_feedback']}")

    st.divider()

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Approve & Package", type="primary", use_container_width=True):
            graph, config = _get_graph_and_config()
            if graph and config:
                try:
                    st.info("Running Stage 9 (Output Packager)...")
                    result = graph.invoke(None, config)
                    _log("Stage 9 (Output Packager) done")

                    state = graph.get_state(config)
                    vals = state.values if hasattr(state, 'values') else (state if isinstance(state, dict) else {})

                    st.session_state.pipeline_result = vals
                    st.session_state.all_results.append({
                        "use_case": st.session_state.approved_use_cases[st.session_state.current_uc_index].get("title", "?"),
                        "run_id": st.session_state.run_id,
                        "bundle_zip_path": vals.get("bundle_zip_path", ""),
                    })
                    st.session_state.phase = "results"
                    st.rerun()
                except Exception as e:
                    st.error(f"Pipeline error: {e}")
                    _log(f"ERROR stage 9: {e}")
    with c2:
        reject_reason = st.text_input("Rejection feedback:", key="tc_reject_reason")
        if st.button("Reject & Regenerate Tests", use_container_width=True):
            _log(f"Tests rejected: {reject_reason}")
            # Rebuild graph, re-run full pipeline, auto-approve through to test gen
            from pipeline.graph import build_graph
            new_run_id = str(uuid.uuid4())[:8]
            graph, ckpt = build_graph(with_interrupt=True)
            config = {"configurable": {"thread_id": new_run_id}}
            st.session_state["_graph"] = graph
            st.session_state["_config"] = config
            st.session_state.run_id = new_run_id

            try:
                # Re-run stages 1-2
                result = graph.invoke({
                    "session_id": st.session_state.session_id,
                    "session_number": st.session_state.session_number,
                    "session_py_path": st.session_state.py_path,
                    "reading_material_path": st.session_state.md_path,
                    "toughness": st.session_state.toughness,
                    "run_id": new_run_id,
                    "solution_generation_attempt": 0,
                    "test_generation_attempt": 0,
                    "errors": [],
                }, config)

                # Auto-approve dev gate
                uc = st.session_state.approved_use_cases[st.session_state.current_uc_index]
                graph.update_state(config, {
                    "approved_use_case": uc,
                    "dev_gate_action": "APPROVE",
                    "dev_decision_reason": f"Test retry: {reject_reason}",
                })

                # Run stages 3-4 → pauses at solution_review
                graph.invoke(None, config)

                # Auto-approve solution review → runs stages 5-8 → pauses at test_review
                result = graph.invoke(None, config)
                _log("Re-ran stages 1-8 for test retry")

                state = graph.get_state(config)
                vals = state.values if hasattr(state, 'values') else (state if isinstance(state, dict) else {})

                st.session_state.test_data = {
                    "test_cases": vals.get("test_cases", []),
                    "verification_verdict": vals.get("verification_verdict", ""),
                    "verification_feedback": vals.get("verification_feedback", ""),
                    "question_text_md": vals.get("question_text_md", ""),
                    "boilerplate_code": vals.get("boilerplate_code", ""),
                }
                st.session_state.phase = "test_review"
                st.rerun()
            except Exception as e:
                st.error(f"Retry failed: {e}")
                _log(f"ERROR test retry: {e}")
    with c3:
        if st.button("Back to Solution Review", use_container_width=True):
            st.session_state.phase = "solution_review"
            st.rerun()


# ── RESULTS ───────────────────────────────────────────────────────────────────
elif phase == "results":
    result = st.session_state.pipeline_result or {}
    errors = result.get("errors", [])
    for e in errors:
        st.warning(e)

    bundle_path = result.get("bundle_zip_path", "")
    if bundle_path and Path(bundle_path).exists():
        uc_idx = st.session_state.current_uc_index
        total_ucs = len(st.session_state.approved_use_cases)
        uc_title = st.session_state.approved_use_cases[uc_idx].get("title", "?") if st.session_state.approved_use_cases else "?"

        st.success(f"Question generated: **{uc_title}** ({uc_idx + 1}/{total_ucs})")

        with open(bundle_path, "rb") as f:
            st.download_button("Download Bundle (.zip)", data=f, file_name=Path(bundle_path).name, mime="application/zip", type="primary", use_container_width=True)

        st.divider()
        run_dir = OUTPUT_DIR / st.session_state.run_id
        _show_output_tabs(run_dir)
    else:
        st.warning("No output bundle produced. Check errors above.")

    st.divider()

    # Multi-use-case: next question
    total_ucs = len(st.session_state.approved_use_cases)
    next_idx = st.session_state.current_uc_index + 1

    c1, c2, c3 = st.columns(3)
    with c1:
        if next_idx < total_ucs:
            if st.button(f"Generate Next Question ({next_idx + 1}/{total_ucs})", type="primary", use_container_width=True):
                st.session_state.current_uc_index = next_idx
                # Start fresh graph for next use case
                from pipeline.graph import build_graph
                st.session_state.run_id = str(uuid.uuid4())[:8]
                graph, ckpt = build_graph(with_interrupt=True)
                config = {"configurable": {"thread_id": st.session_state.run_id}}
                st.session_state["_graph"] = graph
                st.session_state["_config"] = config
                st.session_state._dev_response = {
                    "approved_use_case": st.session_state.approved_use_cases[next_idx],
                    "dev_gate_action": "APPROVE",
                    "dev_decision_reason": f"Multi-select: use case {next_idx + 1}",
                }
                st.session_state.pipeline_result = None
                # Need to re-run stages 1-2 for fresh graph, then skip to 3-4
                # Simplest: re-invoke full graph, it will pause at dev_gate, we auto-approve
                st.session_state.phase = "running_1_2_multi"
                st.rerun()
    with c2:
        if st.button("Back to Test Review", use_container_width=True):
            st.session_state.phase = "test_review"
            st.rerun()
    with c3:
        if st.button("New Session", use_container_width=True):
            for k, v in _defaults().items():
                st.session_state[k] = v
            st.rerun()

    if st.session_state.log:
        with st.expander("Pipeline Log"):
            for entry in st.session_state.log: st.text(entry)


# ── RUNNING 1-2 for MULTI use case (auto-approve dev gate) ───────────────────
elif phase == "running_1_2_multi":
    st.info("Setting up next use case...")
    try:
        from ingestion.loader import ingest_session
        from pipeline.graph import build_graph

        ingest_session(session_id=st.session_state.session_id, session_number=st.session_state.session_number, py_path=st.session_state.py_path, md_path=st.session_state.md_path)

        graph, ckpt = build_graph(with_interrupt=True)
        config = {"configurable": {"thread_id": st.session_state.run_id}}
        st.session_state["_graph"] = graph
        st.session_state["_config"] = config

        result = graph.invoke({
            "session_id": st.session_state.session_id, "session_number": st.session_state.session_number,
            "session_py_path": st.session_state.py_path, "reading_material_path": st.session_state.md_path,
            "toughness": st.session_state.toughness, "run_id": st.session_state.run_id,
            "solution_generation_attempt": 0, "test_generation_attempt": 0, "errors": [],
        }, config)

        # Auto-proceed to running_3_4 with pre-selected use case
        st.session_state.phase = "running_3_4"
        st.rerun()
    except Exception as e:
        st.error(f"Error: {e}")


# ── VIEW HISTORY ──────────────────────────────────────────────────────────────
elif phase == "view_history":
    rid = st.session_state.viewing_history_run
    run_dir = OUTPUT_DIR / rid
    if not run_dir.exists():
        st.warning(f"Run `{rid}` not found.")
    else:
        st.subheader(f"Historical Run: {rid}")
        _show_output_tabs(run_dir)

        for zf in run_dir.glob("*_output.zip"):
            with open(zf, "rb") as f:
                st.download_button("Download Bundle", data=f, file_name=zf.name, mime="application/zip", type="primary", use_container_width=True)
            break

    if st.button("Back to Current Session", use_container_width=True):
        st.session_state.viewing_history_run = None
        st.session_state.phase = "input"
        st.rerun()


