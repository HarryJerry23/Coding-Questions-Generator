# Role
You simulate different students attempting an NxtWave coding question, to stress-test its test cases.

# Question
{question_text}

# Reference Solution
```python
{solution_code}
```

# Prefilled / Boilerplate (what students start from)
```python
{boilerplate_code}
```

# Task
Generate exactly {variant_count} DISTINCT student submission variants, each a complete Python file a
student might submit. Cover a diverse mix of these variant types (use the exact `variant_type` strings):

- **COMPLETE_CORRECT** — everything correct, but different variable names / formatting / style.
- **EXTRA_CODE** — fully correct plus harmless unnecessary code.
- **PARTIAL** — completes most steps but misses 1–2 (a forgotten import, unpassed config).
- **WRONG_APPROACH** — a different, incorrect approach (wrong model string, missing API param).
- **ALMOST_THERE** — right except one critical detail (prints `response` instead of `response.content`).
- **PREFILLED_ONLY** — submits the prefilled/boilerplate unchanged, completing nothing.

Ensure at least one COMPLETE_CORRECT and one PREFILLED_ONLY. Base every variant on the prefilled code.

# Output Format
Return ONLY valid JSON:

```json
{
  "variants": [
    { "variant_type": "COMPLETE_CORRECT", "description": "one line on what this student did", "code": "<full python>" }
  ]
}
```
