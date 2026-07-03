# NxtWave Content Pipeline — Web UI

Next.js 15 (App Router) front-end for the agentic content pipeline. Talks to the FastAPI
backend (`api/main.py`) over SSE.

## Run

```bash
# 1. Backend (from repo root, venv active)
uvicorn api.main:app --reload --port 8000

# 2. Frontend
cd web
cp .env.local.example .env.local   # set NEXT_PUBLIC_API_BASE if not localhost:8000
npm install
npm run dev                         # http://localhost:3000
```

## Flow
1. **Home** — create a project (name + number of questions).
2. **Dashboard** — per-question status; aggregate + download bundle.zip / sheets.xlsx.
3. **Workspace** — run a question; the **agent trace** streams each pipeline step
   (critic rounds, sandbox result, scope flags, student-simulator validation); approve the
   three human gates inline (dev / solution / test review); on completion the question state
   is stored for aggregation.

## Dev-server gotchas
- **Use `npm run dev:clean`** if the UI 404s, renders unstyled, or 500s with `vendor-chunks` /
  `_document.js` errors. It frees port 3000, kills stray `next-server` instances, `rm -rf .next`,
  and starts one clean dev server (`scripts/dev-clean.sh`). Use plain `npm run dev` for normal work.
- **Never run `next build` and `next dev` against the same `.next`.** `build` writes production
  artifacts; starting `dev` afterward serves stale asset paths (CSS/JS **404** → unstyled + broken
  hydration). After any `npm run build`, run `rm -rf .next` (or `npm run dev:clean`) before dev.
- **Run only one dev server.** Orphaned `next dev` instances fight over port 3000 — `dev:clean` clears them.
- Above-the-fold content uses the CSS `animate-fade-up` utility (not JS-only animation) so it stays
  visible even if the JS bundle hasn't hydrated.

## Where outputs go
- **Per question (on success):** `output/<run_id>/` — written by `output_packager` when the run
  reaches the end (includes `input_questions.json`, the bundle, `question_text.md`, `solution.py`,
  `boilerplate.py`, `test_cases.json`). A run that ends without this dir **failed** (the workspace
  shows the error), so no files are produced.
- **Combined portal bundle (after Aggregate):** `output/<project_id>/` — `bundle.zip` (the 2-file
  portal JSON), `portal_sheets.xlsx` (3 subsheets), per-question code zips, and `input_questions.json`.
  The dashboard's Download buttons serve these; you must click **Aggregate** first.

> Runs are cheapest with `MAX_*_CRITIC_ROUNDS=1` in `.env`, but tight retry budgets make the pipeline
> more likely to hit `error_terminal`. Raise `max_test_retries` / critic rounds for more reliable runs.
