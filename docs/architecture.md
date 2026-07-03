# Architecture

## Overview

The system has three layers:

1. **LangGraph engine** (`pipeline/`) — a `StateGraph` over `PipelineState` (`pipeline/state.py`)
   with conditional retry loops and three `interrupt_before` human gates. Two graphs are built in
   `pipeline/graph.py`:
   - `build_graph()` — full *Generate* flow.
   - `build_configure_graph()` — *Configure existing* flow (user provides the solution; skips
     use-case + solution generation, runs the provided solution in the sandbox, then validates).
2. **FastAPI + SSE backend** (`api/main.py`) — wraps the compiled graph, streams a typed event per
   node (`node`, `gate_open`, `done`, `failed`), and resumes gates via `update_state` +
   `astream(None, …)`. Persists projects/runs as flat JSON under `output/`.
3. **Next.js dashboard** (`web/`) — consumes the SSE stream (SSE-over-POST in `lib/api.ts`), renders
   the pipeline stepper, agent trace, validation summary, and human-gate panels.

## Pipeline stages

| # | Node | Role |
|---|------|------|
| 1 | `session_analyser` | Build the `context_object` from reading material + code. |
| 2 | `use_case_generator` | Propose use cases (generate→critique→revise loop). |
| — | `dev_gate` 👤 | Human picks a use case. |
| 3 | `solution_generator` | Draft a minimal solution; run in sandbox; critic/reviser loop. |
| 4 | `scope_verifier` | Flag out-of-scope elements vs. what the session taught. |
| — | `solution_runner` | *(configure mode)* execute the user-provided solution. |
| — | `solution_review` 👤 | Human reviews the solution + sandbox result. |
| 5 | `code_splitter` | Split into boilerplate (prefilled) + solution. |
| 6 | `question_text_generator` | Produce the portal question markdown. |
| 7 | `test_case_generator` | Generate 8–15 `static_code_check` test cases (critic loop). |
| 8 | `dual_verifier` | Static `must_contain` check + LLM judge (cheap model). |
| 8.5 | `student_simulator` | Simulate submissions; execute key variants; flag weak tests. |
| — | `test_review` 👤 | Human reviews test cases + weak-test findings. |
| 9 | `output_packager` | Emit portal JSON, boilerplate/solution, sheets, bundle. |

## Multi-agent loops

Use-case, solution, and test-case generation are internal generate→critique→revise loops
(`pipeline/agents/`: `loop.py`, `context.py`, `parsing.py`). The solution loop runs the sandbox each
round so the critic/reviser get real execution feedback. Bounds are in `config/settings.py`
(`max_*_critic_rounds`, `critic_pass_threshold`).

## Model routing (cost-aware)

- **Generation** → `LLM_MODEL` (`get_llm` / `get_llm_strict`).
- **Validation / judging** → `VALIDATION_LLM_MODEL` (`get_llm_validation`) — dual-verifier judge,
  student simulator.
- **Sandboxed solution's own LLM calls** → `SANDBOX_LLM_MODEL`, rerouted via the shim
  (`sandbox/shim/sitecustomize.py`) without editing the solution.

## Persistence

Flat files under `output/`: `output/<project_id>/project.json`,
`output/<project_id>/runs/<run_id>.json` (run records: node sequence, gate decisions, usage,
outcome), and `output/<run_id>/` per-run artifacts. The store in `db/` is pure-Python TF-IDF
(`db/store.py`) with curriculum / memory / quality collections — not ChromaDB.

## Cost controls

- `MAX_RUNS_PER_QUESTION` caps full runs per question (enforced in `api/main.py` before any graph
  work; 429 on exceed).
- Critic-loop rounds and the 8–15 test-case band bound per-run work.
- Usage is tallied by `pipeline/usage.py` (`UsageCallback`); account spend is authoritative via
  OpenRouter.
