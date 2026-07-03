# Canonical Portal Config Format

Source of truth: the **NxtWave content tool** (production) — `server/routes/json.js`,
`update-json-output-format.md`, `add-sheet-generator.md`. This doc is the target every
pipeline artifact must match. **NOT yet verified against a real portal-accepted upload** —
see "Open items" below; confirm with a real `response.zip` / accepted `input_questions.json`.

## 1. `ide_based_coding_questions.json` (array, one entry per question)

```jsonc
{
  "question_type": "IDE_BASED_CODING",
  "question": {
    "question_id": "<uuid4>",
    "content": "<full question markdown>",
    "short_text": "<title>",
    "multimedia": [],
    "language": "ENGLISH",
    "content_type": "MARKDOWN",
    "difficulty": "EASY|MEDIUM|HARD",     // NOTE: key is "difficulty", value is the toughness
    "default_tag_names": [],
    "concept_tag_names": [],
    "metadata": null
  },
  "question_asked_by_companies_info": [],
  "ide_session_id": "<uuid4>",             // question/prefilled session
  "test_cases": [
    { "id": "<uuid4>", "display_text": "<name>", "weightage": 5, "metadata": null, "test_case_enum": "<ENUM>" }
  ],
  "score": 35,                             // = number_of_test_cases * 5
  "solutions": [
    { "order": 1,
      "title": {"content": "<sol title>", "content_type": "MARKDOWN"},
      "description": {"content": "<sol desc>", "content_type": "MARKDOWN"},
      "ide_session_id": "<uuid4>" }        // separate solution session
  ],
  "hints": []
}
```

- `weightage` is integer **5** for every test case (NOT normalized to sum 10).
- `score` = `len(test_cases) * 5`.
- `metadata` is always `null`; `hints`, `multimedia`, company info, tag arrays are `[]`.

## 2. `question_sets_questions.json` (array, one entry per question)

```jsonc
{ "question_set_id": "<Resource ID>", "question_id": "<from question.question_id>", "order": 2 }
```

- `question_set_id` = the user-provided **Resource ID**, identical for all entries.
- `order` starts at **2** and increments (2, 3, 4, …).

## 3. ZIP layout

- **JSON zip** (`<ZIP Title>.zip`): exactly the **two** JSON files above, at root — no folders.
- **Code zips** (separate, flat, root-level files): `PrefillCode.zip` and `Solution.zip`, each with
  `app.py`, `.env`, and `requirements.txt` (requirements only if non-empty).

## 4. Sheets — see Part B (`scripts/sheet_generator.py`)

`ide_sessions` (12 cols, 2 rows/question: question + solution), `PromptConfigDetails`
(raw eval prompt, only the test-cases array dynamic, `{{`/`}}` escaped), `AIEvaluationDetails`.
Session display id = `GENAI` + 5 uppercase alphanumerics.

## Open items (need a real portal upload to confirm)

1. Is the portal payload the **nested** `ide_based_coding_questions.json` (tool) or the pipeline's
   legacy **flat** `input_questions.json`? Assuming nested (tool). The flat file may be dropped.
2. Confirm `weightage`/`score` scheme (flat 5 vs normalized) against a real accepted upload.
3. `user_directory_path` derives from the question title (tool) vs the old static `/home/nxtwave/project`.
