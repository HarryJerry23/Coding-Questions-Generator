# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Agentic pipeline for NxtWave's AI/LLM course that auto-generates portal-ready Python coding questions
from session `.py` files and reading materials. Built with **LangGraph** (engine), **FastAPI + SSE**
(backend), and a **Next.js 15** dashboard (`web/`). The local store is pure-Python TF-IDF (`db/store.py`),
not ChromaDB. See `README.md` and `docs/architecture.md` for the full picture.

## Commands

```bash
# Install backend (editable)
pip install -e .                       # or: pip install -r requirements.txt

# Run the backend (FastAPI + SSE)
uvicorn api.main:app --reload          # http://localhost:8000

# Run the web app
cd web && npm install && npm run dev    # http://localhost:3000  (npm run dev:clean for a fresh start)

# Or use the Makefile from repo root
make install | make backend | make web | make dev | make test | make clean

# CLI (headless / scripting)
python main.py ingest --session-id tool_calling_v3 --session-number 1 \
  --py data/samples/tool_calling_v3/session_code.py --md data/samples/tool_calling_v3/reading_material.md
python main.py run --session-id tool_calling_v3 --session-number 1 \
  --py data/samples/tool_calling_v3/session_code.py --md data/samples/tool_calling_v3/reading_material.md --toughness MEDIUM

# Tests
pytest tests/
```

## Architecture

**LangGraph pipeline** with conditional retry loops and three human-in-the-loop interrupts. Two graphs
in `pipeline/graph.py`: `build_graph()` (Generate) and `build_configure_graph()` (Configure existing —
user provides the solution; runs it in the sandbox, skips use-case + solution generation).

```
Session input → ① Analyser → ② Use-Case Gen → [GATE] 👤 Dev Gate
→ ③ Solution Gen (sandbox+critic) → ④ Scope Verify ⟲ → [GATE] 👤 Solution Review
→ ⑤ Code Splitter → ⑥ Q-Text → ⑦ Test Gen → ⑧ Dual Verify ⟲ → ⑧·⑤ Student Simulator ⟲
→ [GATE] 👤 Test Review → ⑨ Output Packager → input_questions.json + bundle.zip + sheets
```

**Key design decisions:**
- LLM calls go through OpenRouter (`langchain-openai`'s `ChatOpenAI`, custom base URL).
- **Cost-aware model routing:** generation → `LLM_MODEL` (`get_llm`/`get_llm_strict`); validation/
  judging → `VALIDATION_LLM_MODEL` (`get_llm_validation`); sandboxed solution's own calls →
  `SANDBOX_LLM_MODEL` (rerouted by `sandbox/shim/sitecustomize.py`).
- Gates use LangGraph's `interrupt_before` + `MemorySaver`. `api/main.py` streams SSE and resumes via
  `update_state` + `astream(None, …)`. Projects/runs persist as flat JSON under `output/`.
- Local store is pure-Python TF-IDF (`db/store.py`) with `curriculum`, `memory`, `quality` collections.
- All prompts are Markdown in `prompts/`, loaded by `config/llm.py:load_prompt()`.

## Key Modules

- `config/settings.py` — Pydantic Settings from `.env`
- `config/llm.py` — LLM factories (`get_llm`, `get_llm_strict`, `get_llm_validation`) + `load_prompt()`
- `api/main.py` — FastAPI + SSE backend; run/gate endpoints; usage; rerun cost guard
- `db/` — pure-Python store (`store.py`) + `client.py`, `memory.py`, `curriculum.py`, `quality.py`
- `ingestion/` — Markdown chunker + AST-based `.py` parser
- `pipeline/state.py` — `PipelineState` TypedDict (central state)
- `pipeline/graph.py` — graph builders (generate + configure) with conditional edges
- `pipeline/edges.py` — routing for scope / verification / student-sim retry loops
- `pipeline/nodes/` — one file per stage (incl. `student_simulator.py`, `solution_runner.py`)
- `pipeline/project.py` — project/run persistence + headless runners
- `pipeline/usage.py` — per-run token/cost accounting (`UsageCallback`)
- `sandbox/` — subprocess `runner.py` + OpenRouter reroute `shim/`
- `scripts/` — portal output builders (question JSON, sheets, response re-import)
- `web/` — Next.js dashboard (App Router, SSE client, gates, run history)

## Output Format

Per question: `question_text.md`, `boilerplate.py`, `solution.py`, `test_cases.json`,
`input_questions.json`. Per project (after Aggregate): combined `input_questions.json`, `bundle.zip`,
`portal_sheets.xlsx` (3 subsheets). Details in `docs/portal_format.md`.

## Environment Variables

Copy `.env.example` to `.env`. Highlights (full list + defaults in `.env.example` / README table):
`OPENROUTER_API_KEY` (required), `LLM_MODEL`, `VALIDATION_LLM_MODEL`, `SANDBOX_LLM_MODEL`,
`ENABLE_SANDBOX`/`SANDBOX_TIMEOUT`, `MAX_RUNS_PER_QUESTION` (rerun cost guard),
`MAX_*_CRITIC_ROUNDS`, `MIN/MAX_TEST_CASES`, weak-test gates (`MAX_PREFILLED_PASS_FRACTION`,
`BLOCK_ON_WRONG_APPROACH_PASS`, `EXECUTE_VARIANTS*`), `VALIDATE_URLS`/`URL_CHECK_TIMEOUT`.
The sandbox is NOT a security sandbox — it runs untrusted code as the same user; the host venv must
have the libs the solutions import, and live keys (`GROQ_API_KEY`, `GOOGLE_API_KEY`, …) set, or the
run reports a non-blocking `IMPORT_ERROR`/`MISSING_API_KEY`.

## Multi-agent loops

Use-case, solution, and test-case generation are internal generate→critique→revise loops
(`pipeline/agents/`: `loop.py`, `context.py` with `TOUGHNESS_TABLE`, `parsing.py`). The solution loop
runs the sandbox each round for real execution feedback. These loops live *inside* the nodes — the
graph topology, `MemorySaver`, and the `interrupt_before` gates are unchanged. Bounds are in
`config/settings.py` (`max_*_critic_rounds`, `critic_pass_threshold`); the 8–15 test-case band is a
REGEN gate in `dual_verifier` + a clamp in `scripts/question_json_builder.py`. The student simulator
(`pipeline/nodes/student_simulator.py`) validates that tests discriminate correct from incorrect
submissions and forces a REGEN on weak tests.
