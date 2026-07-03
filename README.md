# Coding Questions Generator

An agentic pipeline that turns a teaching session (`.py` code + reading material) into
**portal-ready Python coding questions** for NxtWave's AI/LLM course — question text, boilerplate,
reference solution, test cases, portal JSON, code ZIPs, and 3-subsheet Google Sheets.

It pairs a **LangGraph** engine (multi-agent generate→critique→revise loops, a real execution
sandbox, scope verification, and test-case self-validation) with a **FastAPI + SSE** backend and a
modern **Next.js** dashboard that streams every agent step and pauses at human review gates.

---

## Architecture

```
Session input
  → ① Session Analyser → ② Use-Case Gen → [GATE] 👤 Dev Gate
  → ③ Solution Gen (sandbox + critic loop) → ④ Scope Verify ⟲
  → [GATE] 👤 Solution Review → ⑤ Code Splitter → ⑥ Question Text
  → ⑦ Test-Case Gen → ⑧ Dual Verify ⟲ → ⑧·⑤ Student Simulator ⟲
  → [GATE] 👤 Test Review → ⑨ Output Packager → question.json + bundle.zip + sheets
```

- **Two modes.** *Generate* (pick a use case → generate a solution) and *Configure existing*
  (bring your own solution + reading material → validate against the session → question + tests).
- **Multi-agent loops** live *inside* nodes (use-case, solution, test-case): generate → critique →
  revise, bounded by `MAX_*_CRITIC_ROUNDS`.
- **Real sandbox.** Generated/provided solutions run in an isolated subprocess for execution
  feedback (not a security sandbox).
- **Test self-validation.** A student simulator generates labeled submissions
  (correct / partial / wrong / prefilled-only) and flags **weak tests** that don't discriminate,
  forcing a test regeneration.
- **Cost-aware model routing.** Generation → `LLM_MODEL` (Haiku 4.5); the sandbox's solution runs →
  `SANDBOX_LLM_MODEL` (Gemini); cheap validation/judging → `VALIDATION_LLM_MODEL`. A per-question
  **rerun cap** (`MAX_RUNS_PER_QUESTION`) guards spend.
- **Human gates.** Three `interrupt_before` gates (dev / solution / test review) stream a `gate_open`
  event and resume on the UI's decision — no graph-topology change.

See [`docs/architecture.md`](docs/architecture.md) and [`docs/portal_format.md`](docs/portal_format.md).

---

## Quickstart

**Prerequisites:** Python ≥ 3.10, Node ≥ 18, an OpenRouter API key.

### 1. Backend (FastAPI)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .                      # or: pip install -r requirements.txt
cp .env.example .env                  # then set OPENROUTER_API_KEY
uvicorn api.main:app --reload         # http://localhost:8000
```

### 2. Web app (Next.js)

```bash
cd web
npm install
cp .env.local.example .env.local      # NEXT_PUBLIC_API_BASE=http://localhost:8000
npm run dev                           # http://localhost:3000
# npm run dev:clean  — kill stray servers + clear .next, then start fresh
```

Or use the Makefile from the repo root: `make install`, `make backend`, `make web`, `make dev`.

### CLI (headless / scripting)

```bash
python main.py ingest --session-id tool_calling_v3 --session-number 1 \
  --py data/samples/tool_calling_v3/session_code.py \
  --md data/samples/tool_calling_v3/reading_material.md

python main.py run --session-id tool_calling_v3 --session-number 1 \
  --py data/samples/tool_calling_v3/session_code.py \
  --md data/samples/tool_calling_v3/reading_material.md --toughness MEDIUM
```

---

## Configuration

Copy `.env.example` → `.env`. Key variables:

| Variable | Default | Purpose |
|---|---|---|
| `OPENROUTER_API_KEY` | — | **Required.** All LLM calls (starts with `sk-or-v1-`). |
| `LLM_MODEL` | `anthropic/claude-haiku-4-5` | Generation model (nodes + critic loops). |
| `VALIDATION_LLM_MODEL` | `google/gemini-2.5-flash` | Cheap model for judging / student-sim. |
| `SANDBOX_LLM_MODEL` | `google/gemini-2.5-flash` | Model the sandboxed solution's own LLM calls use. |
| `ENABLE_SANDBOX` / `SANDBOX_TIMEOUT` | `true` / `60` | Real subprocess execution of solutions. |
| `MAX_RUNS_PER_QUESTION` | `5` | Rerun cost guard per question (0 = unlimited). |
| `MAX_*_CRITIC_ROUNDS` | `2`–`3` | Multi-agent loop bounds. |
| `MIN_TEST_CASES` / `MAX_TEST_CASES` | `8` / `15` | Enforced test-case band. |
| `MAX_PREFILLED_PASS_FRACTION` | `0.34` | Weak-test gate: block if boilerplate passes more. |
| `BLOCK_ON_WRONG_APPROACH_PASS` | `true` | Block if a wrong submission passes all tests. |
| `VALIDATE_URLS` / `URL_CHECK_TIMEOUT` | `true` / `5` | Live check of resource links in question text. |

Web: `web/.env.local` → `NEXT_PUBLIC_API_BASE` (backend URL).

---

## Project structure

```
api/            FastAPI + SSE backend wrapping the LangGraph graph
config/         Settings (pydantic) + LLM client factory + prompt loader
pipeline/       LangGraph graph, state, edges, nodes/, agents/ (critic loops), project runner
db/             Pure-Python TF-IDF store + curriculum/memory/quality collections
ingestion/      Markdown chunker + AST-based .py parser
sandbox/        Subprocess solution runner + OpenRouter reroute shim
scripts/        Portal output builders (question JSON, sheets, response re-import)
prompts/        Markdown prompt templates loaded at runtime
evals/          Reference eval sets used to seed generation memory
web/            Next.js 15 dashboard (App Router, SSE client, gates, run history)
data/samples/   Curated sample sessions (fixtures); data/uploads/ is runtime-only
docs/           PRD, architecture, portal format, reference material
output/         Generated artifacts (gitignored)
```

## Output

Per question: `question_text.md`, `boilerplate.py`, `solution.py`, `test_cases.json`,
`input_questions.json`. Per project (after **Aggregate**): combined `input_questions.json`,
`bundle.zip` (code ZIPs), and `portal_sheets.xlsx` (3 subsheets). See
[`docs/portal_format.md`](docs/portal_format.md).

## Development

```bash
make test          # pytest
make clean         # remove caches + output
```

Guidance for AI assistants working in this repo lives in [`CLAUDE.md`](CLAUDE.md).
