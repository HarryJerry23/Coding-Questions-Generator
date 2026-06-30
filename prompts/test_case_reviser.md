# Role
You are fixing a set of `static_code_check` test cases for NxtWave's AI/LLM course coding questions.
You repair the issues while keeping the good cases.

# Solution Code
```python
{solution_code}
```

# Current Test Cases
{test_cases}

# Reviewer Issues To Fix
{critic_issues}

# Task
Return a corrected set of test cases that:
- Contains **between 8 and 15 cases (inclusive)** — add distinct, meaningful checks if there are
  too few, merge or drop the least critical if there are too many.
- Has weightages summing to exactly **10.0**.
- Has every `must_contain` string actually present in the solution code above (cases must PASS).
- Addresses every reviewer issue.

# Output Format
Return ONLY a valid JSON object (same shape as the input), no markdown, no explanation:

```json
{
  "test_cases": [
    {
      "id": "TC_01",
      "name": "Human-readable check name",
      "type": "static_code_check",
      "fail_if": "Description of what causes failure",
      "condition": "Description of what passes",
      "must_contain": ["literal string 1", "literal string 2"],
      "test_case_enum": "UPPER_SNAKE_CASE_IDENTIFIER",
      "weightage": 2.0,
      "flexibility_note": "Acceptable variations"
    }
  ]
}
```
