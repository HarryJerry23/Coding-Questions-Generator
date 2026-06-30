# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Agentic pipeline for NxtWave's AI/LLM course that auto-generates portal-ready Python coding questions from session `.py` files and reading materials. Built with LangGraph, ChromaDB, and Streamlit.

## Commands

```bash
# Install dependencies
pip install -e .

# Launch the Streamlit UI (primary way to use the app)
python main.py
# or directly:
streamlit run ui/app.py

# CLI alternatives (optional):
python main.py ingest --session-id tool-calling-groq-v1 --session-number 1 --py sample.py --md sample.md
python main.py run --session-id tool-calling-groq-v1 --session-number 1 --py sample.py --md sample.md --toughness MEDIUM

# Run tests
pytest tests/
```

## Architecture

**9-stage LangGraph pipeline** with two conditional retry loops and one human-in-the-loop interrupt:

```
Session input → ① Analyser → ② Use Case Gen → [INTERRUPT] 👤 Dev Gate (Streamlit)
→ ③ Solution Gen → ④ Scope Verify ⟲ (max 3 retries)
→ ⑤ Code Splitter → ⑥ Q-Text Gen → ⑦ Test Gen → ⑧ Dual Verify ⟲ (max 3 retries)
→ ⑨ Output Packager → question.json + bundle.zip
```

**Key design decisions:**
- LLM calls go through OpenRouter API (`langchain-openai`'s `ChatOpenAI` with custom base URL). Model is configurable in `.env`.
- Dev gate uses LangGraph's `interrupt_before` + `MemorySaver` checkpointer. Streamlit reads/writes state via JSON files in `output/`.
- Vector DB is ChromaDB (local persistent). Three collections: `curriculum`, `generation_memory`, `question_quality`.
- Embeddings use `all-MiniLM-L6-v2` (sentence-transformers, runs locally, free).
- All prompts are Markdown files in `prompts/` loaded at runtime by `config/llm.py:load_prompt()`.

## Key Modules

- `config/settings.py` — Pydantic Settings, loaded from `.env`
- `config/llm.py` — LLM client factory (`get_llm()`, `get_llm_strict()`) and `load_prompt()`
- `db/` — ChromaDB client and CRUD helpers per collection
- `ingestion/` — Markdown chunker and AST-based `.py` parser
- `pipeline/state.py` — `PipelineState` TypedDict (the central state object)
- `pipeline/graph.py` — LangGraph graph builder with conditional edges
- `pipeline/nodes/` — One file per pipeline stage
- `pipeline/edges.py` — Routing functions for scope/verification retry loops
- `scripts/` — Output format conversion (adapted from NxtWave's existing scripts)
- `ui/app.py` — Unified Streamlit UI (input, pipeline run, dev gate, results, settings)
- `ui/dev_gate.py` — Standalone dev gate (legacy, used by CLI runner)

## Output Format

The pipeline produces portal-compatible output matching NxtWave's existing loading infrastructure:
- `input_questions.json` — Portal question payload
- `bundle.zip` — Contains `ide_based_coding_questions.json`, `question_sets_questions.json`, `boilerplate/`, `solution/`, `question_text.md`
- `sheet_row.json` — Google Sheets row data for portal loading

## Environment Variables

Copy `.env.example` to `.env` and fill in:
- `OPENROUTER_API_KEY` — Required for all LLM calls
- `LLM_MODEL` — Model to use (default: `google/gemma-2-9b-it` for dev)
- `LLM_BASE_URL` — API base URL (default: OpenRouter)
- `ENABLE_SANDBOX` / `SANDBOX_TIMEOUT` — Real-execution sandbox for the solution loop. When enabled,
  generated solutions are run in an isolated subprocess (`sandbox/runner.py`). It is NOT a security
  sandbox — it runs untrusted code as the same user with real network + whatever API keys are in the
  environment. The host venv must contain the libraries the solutions import (e.g. `groq`,
  `google-genai`), and the relevant live keys (`GROQ_API_KEY`, `GOOGLE_API_KEY`, …) must be set, or the
  run reports a non-blocking `IMPORT_ERROR`/`MISSING_API_KEY` warning.
- `VALIDATE_URLS` / `URL_CHECK_TIMEOUT` — Live HTTP validation of `### Resources` links in the question
  text (`scripts/url_validator.py`); confirmed-dead links are dropped at output-packaging time.

## Multi-agent loops

Use-case, solution, and test-case generation are internal generate→critique→revise loops (see
`pipeline/agents/`: `loop.py`, `context.py` with `TOUGHNESS_TABLE`, `parsing.py`). The solution loop
runs the sandbox each round so the critic/reviser get real execution feedback. These loops live
*inside* the existing nodes — the LangGraph topology, `MemorySaver` checkpointer, and the three
`interrupt_before` gates are unchanged. Loop bounds/thresholds are in `config/settings.py`
(`max_*_critic_rounds`, `critic_pass_threshold`); the 8–15 test-case band is enforced as a REGEN gate
in `dual_verifier` plus a max-side clamp in `scripts/question_json_builder.py`.

Note: `pyproject.toml`'s `build-backend` is currently set to an invalid value, so `pip install -e .`
fails — install dependencies directly or fix the backend to `setuptools.build_meta`.
