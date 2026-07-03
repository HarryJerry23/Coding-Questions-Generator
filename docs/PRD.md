# Coding Question Generator — Product Requirements Document

**Version:** 1.0 &nbsp;|&nbsp; **Status:** Draft &nbsp;|&nbsp; **Team:** NxtWave &nbsp;|&nbsp; **Date:** June 2026

---

## 1. Overview

The Coding Question Generator is an agentic pipeline that automatically produces end-to-end loadable coding questions from session source code and reading materials. It is designed for the NxtWave AI/LLM course content team and eliminates the manual effort of crafting, verifying, and packaging Python coding exercises for the student portal.

| | |
|---|---|
| **Primary input** | Session `.py` file + reading material (Notion / PDF / text) |
| **Primary output** | `question.json`, `bundle.zip`, Google Sheet row — portal-ready |
| **Language scope** | Python only (v1.0) |
| **Human touchpoints** | One — developer approves use case shortlist before generation proceeds |
| **Evaluation mode** | LLM-as-judge (primary) + static `must_contain` check (secondary) |
| **Memory / learning** | Automated in-context learning via Vector DB — no weight updates required |

---

## 2. Problem Statement

Creating portal-ready coding questions for each session currently requires a content author to manually:

1. Identify a suitable real-world use case that fits the session's scope
2. Write a complete Python solution from scratch
3. Check that no untaught libraries or methods are used
4. Split the solution into a prefilled scaffold and a student-facing TODO skeleton
5. Write the question text in Markdown with correct I/O spec and constraints
6. Author semantic test cases in the portal's `static_code_check` format
7. Package everything into the correct JSON and ZIP structure for loading

This process takes 2–4 hours per question, is error-prone, and does not scale as the course expands. The pipeline automates all seven steps while keeping a developer in the loop for use case approval.

---

## 3. Goals & Non-Goals

### Goals

- Reduce question creation time from hours to minutes per session
- Guarantee curriculum scope compliance — no untaught methods in student-facing code
- Produce portal-loadable output in one run with zero manual formatting
- Improve output quality automatically over time through automated memory capture
- Provide full curriculum context so questions reference only concepts already taught

### Non-Goals (v1.0)

- Multi-language support (JavaScript, SQL, etc.) — Python only
- True RLHF / model fine-tuning — in-context learning only
- Fully unsupervised operation — developer approval gate is mandatory
- Student-facing UI changes — output targets existing portal infrastructure
- Automated portal upload — output is packaged for manual or scripted import

---

## 4. System Architecture

The system has three layers: a Vector DB knowledge store, a 9-stage agentic pipeline, and a student outcome feedback loop that closes back into the knowledge store.

### Layer 1 — Vector Database *(ChromaDB dev / Supabase pgvector prod)*

| Collection | Update cadence | Contents |
|---|---|---|
| **Curriculum** | Per session | Reading materials, session code + notes, concept-to-session map, out-of-scope rules |
| **Generation Memory** | Per run | Dev use case decisions, scope flag outcomes, verified test patterns, code split examples |
| **Question Quality** | Post-delivery | Pass rate per question, avg test case scores, difficulty calibration, too-easy / too-hard flags |

### Layer 2 — Agentic Pipeline *(9 stages)*

```
Session input → ① Analyser → ② Use case gen → 👤 Dev gate → ③ Solution gen
→ ④ Scope verify → ⑤ Splitter → ⑥ Q-text gen → ⑦ Test gen → ⑧ Dual verify
→ ⑨ Packager → Output
```

### Layer 3 — Student Outcome Loop

Portal eval scores flow back into the Quality collection after live delivery, closing the feedback loop from generation to real student outcomes.

---

## 5. Pipeline Stages — Detailed Spec

| # | Stage | Agent type | Key inputs | Key outputs |
|---|---|---|---|---|
| **①** | Session Analyser | Generation | Session `.py` + reading material | Context object: libs, patterns, taught builtins, out-of-scope list |
| **②** | Use Case Generator | Generation | Context object + generation memory (few-shot) | 5–8 candidates with title, scenario, target concept, verdict |
| **👤** | Dev Approval Gate | Human | Candidate shortlist + rejection option | Approved use case + reason (auto-written to memory) |
| **③** | Solution Generator | Generation | Approved use case + context object | Full working Python solution |
| **④** | Scope Verifier | Verification | Solution + context out-of-scope list + curriculum collection | PASS or REVISE signal with specific flags |
| **⑤** | Code Splitter | Structural | Verified solution + session learning outcome | `boilerplate.zip` (prefilled) + `solution.py` |
| **⑥** | Question Text Gen | Generation | Use case + split code + curriculum context | `question_text.md` (Markdown, portal format) |
| **⑦** | Test Case Generator | Generation | Solution + question text + test pattern memory | `testcase_details.json` (`static_code_check` format) |
| **⑧** | Dual Verifier | Verification | Test cases + solution + prefilled code | PASS or REGEN — LLM judge + `must_contain` static check |
| **⑨** | Output Packager | Structural | All above | `question.json` + `bundle.zip` + Sheet row |

### 5.1 Scope Verifier — Decision Rules

The scope verifier evaluates each element found in the generated solution against the curriculum collection and returns one of three verdicts:

| Verdict | Condition | Action |
|---|---|---|
| `KEEP` | Element present in session material | Proceed — no change needed |
| `ALLOW_WITH_NOTE` | New SDK or minor extension — useful but not taught | Proceed — add SDK explanation block to question text |
| `REVISE` | Out-of-scope pattern (async, DB, OAuth, multi-agent) | Send structured feedback to Stage ③ to regenerate without this element |

### 5.2 Dual Verifier — Pass Criteria

> **Primary — LLM judge:** Each test case must semantically validate against the solution code AND the LLM must confirm the prefilled scaffold would fail at least the critical test cases.

> **Secondary — Static check:** Each `must_contain[]` array in the test case is matched against the solution source literally. Runs before LLM evaluation as a fast pre-filter. If static check fails, LLM evaluation is skipped and regeneration is triggered immediately.

---

## 6. Vector DB Schema

Three collections in ChromaDB (dev) / Supabase pgvector (prod). All records include a metadata envelope for filtering without semantic search.

### 6.1 Curriculum Collection

Embedding unit: one chunk = one logical section of a reading material or a single session code file.

| Field | Type | Description |
|---|---|---|
| `session_id` | string | e.g. `"tool-calling-groq-v1"` |
| `session_number` | integer | Ordinal position in course — used for curriculum-awareness queries |
| `content_type` | enum | `reading_material` \| `session_code` \| `concept_note` \| `out_of_scope_rule` |
| `concept_tags` | string[] | e.g. `["tool_calling", "groq", "requests"]` |
| `text` | string | Raw chunk content — embedded as vector |
| `source_url` | string | Notion URL or file path for traceability |

### 6.2 Generation Memory Collection

| Field | Type | Description |
|---|---|---|
| `record_type` | enum | `use_case_decision` \| `scope_flag` \| `test_pattern` \| `split_example` |
| `session_type` | string | Broad category — e.g. `"tool-calling"`, `"rag"`, `"prompt-chaining"` |
| `decision` | enum | `APPROVED` \| `REJECTED` \| `KEEP` \| `REVISE` \| `ALLOW_WITH_NOTE` \| `PASS` \| `REGEN` |
| `reason` | string | Dev-provided or LLM-inferred reason — embedded for semantic retrieval |
| `content` | string | The use case, scope element, test case, or code snippet being recorded |
| `run_id` | string | UUID of the pipeline run that produced this record |
| `quarantine_check` | boolean | `true` = passed coherence check before storage |
| `timestamp` | ISO datetime | Auto-set at write time |

### 6.3 Question Quality Collection

| Field | Type | Description |
|---|---|---|
| `question_id` | UUID | Matches portal `question_id` |
| `session_id` | string | Source session |
| `pass_rate` | float | 0.0 – 1.0, computed after live delivery |
| `avg_test_score` | float | Mean score across all test cases |
| `difficulty_flag` | enum | `TOO_EASY` \| `CALIBRATED` \| `TOO_HARD` \| `UNSET` |
| `toughness_actual` | enum | `EASY` \| `MEDIUM` \| `HARD` — inferred from pass_rate |
| `toughness_target` | enum | `EASY` \| `MEDIUM` \| `HARD` — set at generation time |
| `calibration_note` | string | Auto-generated note for future difficulty targeting |

---

## 7. Output Format

### 7.1 `question.json` *(input_questions.json)*

| Field | Type | Notes |
|---|---|---|
| `question_id` | UUID | Auto-generated |
| `ide_session_id` | UUID | Auto-generated |
| `short_text` | string | Brief title — max 100 chars |
| `question_key` | string | `snake_case` identifier |
| `question_text` | Markdown | Full problem statement with I/O spec and constraints |
| `content_type` | enum | `"MARKDOWN"` — fixed |
| `toughness` | enum | `EASY` \| `MEDIUM` \| `HARD` |
| `language` | enum | `"ENGLISH"` — fixed for v1.0 |
| `question_type` | enum | `"IDE_BASED_CODING"` — fixed |
| `question_format` | enum | `"CODING_PRACTICE"` — fixed |
| `test_cases[]` | array | Array of `static_code_check` objects — see §7.2 |

### 7.2 Test Case Object *(static_code_check)*

| Field | Type | Notes |
|---|---|---|
| `id` | string | e.g. `"TC_01"` |
| `name` | string | Human-readable check name |
| `type` | enum | `"static_code_check"` — fixed |
| `fail_if` | string | Sentence describing the failure condition |
| `condition` | string | Sentence describing the pass condition |
| `must_contain` | string[] | Literal strings the solution source must include |
| `test_case_enum` | string | Portal enum — e.g. `"SECOND_LLM_CALL"` |
| `weightage` | float | Score contribution — all test cases sum to `10.0` |
| `flexibility_note` | string | Acceptable variations (quote styles, param name aliases) |

### 7.3 Bundle ZIP Structure

```
bundle.zip
├── ide_based_coding_questions.json   # full portal payload
├── question_sets_questions.json      # set mapping with ORDER_START = 1
├── boilerplate/                      # prefilled scaffold code (uploaded to S3)
├── solution/                         # complete solution .py file
└── question_text.md                  # raw Markdown for manual review
```

---

## 8. Memory & Automated Learning

The system uses automated in-context learning rather than model fine-tuning. The LLM weights are never updated. Instead, past decisions and outcomes are stored in the Vector DB and retrieved as few-shot context on every subsequent run.

| Trigger | What is auto-captured | Effect on next run |
|---|---|---|
| Dev approves use case | `APPROVED` record + reason → generation memory | Use case generator biased toward similar scenarios |
| Dev rejects use case | `REJECTED` record + reason (after quarantine check) | Generator avoids similar patterns for this session type |
| Scope verifier flags element | `REVISE` or `ALLOW_WITH_NOTE` record | Verifier uses as precedent for same element in future |
| Test verifier passes | Verified test pattern stored with `must_contain` array | Test generator reuses proven structures |
| Test verifier regens | Failed pattern quarantined, not stored | Generator avoids ineffective test structures |
| Student pass rate > 85% | `TOO_EASY` flag + calibration note → quality collection | Future difficulty targeting tightened for this session type |
| Student pass rate < 20% | `TOO_HARD` flag + calibration note | Future questions scaffolded more generously |

> **Quarantine check:** Before any dev decision is written to generation memory, a lightweight LLM call validates that the decision is coherent with curriculum scope rules. Incoherent decisions surface a warning — the dev can confirm or undo before the record is stored.

---

## 9. Developer Approval Gate

The only mandatory human touchpoint. Sits between use case generation and solution code generation, preventing compute waste on rejected scenarios.

### What the dev sees

- Session name and difficulty tier
- 5–8 candidate use cases, each with: title, scenario summary, target concept, API dependency, and an auto-generated GOOD/BAD recommendation from the generation memory
- One-line reason for each recommendation pulled from past similar decisions

### Dev actions

- **Approve one candidate** → pipeline proceeds to Stage ③
- **Request a new batch** → loops Stage ② with "avoid previous candidates" instruction
- **Approve with modification** → dev edits the scenario inline before confirming

### Auto-capture on decision

- Decision type, chosen/rejected candidate, reason → quarantine check → generation memory
- If quarantine warns: dev shown conflict with curriculum rules, can confirm override or reconsider

---

## 10. Technology Stack

| Component | Choice | Notes |
|---|---|---|
| **LLM backbone** | Claude Sonnet (API) | All generation and evaluation agents |
| **Vector DB — dev** | ChromaDB | Local, zero infra, identical query interface to prod |
| **Vector DB — prod** | Supabase pgvector | Multi-user, persistent, hosted Postgres |
| **Embeddings** | `text-embedding-3-small` (OpenAI) or Cohere | Consistent model across dev and prod |
| **Pipeline orchestration** | Python — LangGraph or custom state machine | Manages stage transitions and retry loops |
| **Output packaging** | Python scripts (from Notion doc) | Converts `input_questions.json` → portal ZIP |
| **Dev gate UI** | CLI (v1.0) → lightweight web UI (v2.0) | CLI sufficient for initial rollout |
| **Storage — code files** | AWS S3 | `boilerplate.zip` uploaded per question |
| **Session code input** | `.py` file or pasted text | Reading material from Notion URL or plain text |

---

## 11. Implementation Order

> **Rationale:** Build data infrastructure before agents. Each agent is testable in isolation once the Vector DB schema is in place. The dev gate can be a CLI stub initially and upgraded without touching agent logic.

| Phase | Deliverable | Tasks | Done when |
|---|---|---|---|
| **1** | Vector DB schema | Create 3 collections, define metadata fields, write + test read/write helpers | All 3 collections queryable with sample data |
| **2** | Curriculum ingestion | Parse Notion reading materials, chunk, embed, load into curriculum collection | Session analyser can retrieve taught concepts by session number |
| **3** | Session analyser | Prompt + context retrieval, output context object as structured JSON | Given a `.py` file, produces accurate context object |
| **4** | Use case generator + Dev gate | Generator prompt with memory retrieval, CLI approval UI, quarantine check, auto-capture | Dev can approve / reject / re-batch; decision stored to memory |
| **5** | Solution gen + Scope verifier | Solution generation prompt, verifier logic with curriculum-aware rules, retry loop | Verified solution passes scope check for 3 test sessions |
| **6** | Code splitter + Q-text gen | Splitter prompt, question text template, Markdown output | Produces valid `boilerplate.zip` and `question_text.md` |
| **7** | Test gen + Dual verifier | Test case generation, static `must_contain` check, LLM judge, retry loop | Tests pass on solution, fail on prefill for 3 test sessions |
| **8** | Output packager | Wire conversion scripts, produce portal-ready JSON + ZIP + Sheet row | Output passes portal import validation |
| **9** | End-to-end run + memory validation | Run full pipeline on 3 real sessions, verify memory records written correctly | Memory store grows coherently across runs |

---

## 12. Open Items

| # | Item | Owner | Status |
|---|---|---|---|
| 1 | Google Sheet column mapping — confirm exact column names and order for portal batch import | Kiran / Portal team | ⏳ Awaiting portal format doc |
| 2 | S3 bucket path convention for `boilerplate.zip` uploads | Infra / NxtWave DevOps | 🔴 Not started |
| 3 | Embedding model selection — finalise between `text-embedding-3-small` and Cohere | Engineering | 🔴 Not started |
| 4 | Dev gate UI — confirm CLI is sufficient for v1.0 or if a minimal web UI is needed from day one | Kiran | ⏳ Decision pending |
| 5 | Student outcome data pipeline — confirm how portal eval scores are exported for quality collection | Portal team | ⏳ Awaiting portal API docs |

---

## 13. Revision History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | June 2026 | Kiran + Claude | Initial draft — 9-stage pipeline, 3-collection Vector DB, automated memory capture, student outcome loop |

---

*NxtWave · AI/LLM Course — Internal · v1.0*
