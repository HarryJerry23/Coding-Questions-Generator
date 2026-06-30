"""Build input_questions.json from pipeline state — adapted from the process doc script."""

import uuid

from config.constants import MAX_TEST_CASES


def build_question_json(
    question_text_md: str,
    test_cases: list[dict],
    toughness: str = "EASY",
    short_text: str = "",
) -> dict:
    """Construct a single question JSON object from pipeline outputs.

    This replaces the process doc's read_all_questions + build_test_cases
    functions, reading from state instead of files.
    """
    question_id = str(uuid.uuid4())
    ide_session_id = str(uuid.uuid4())

    # Derive short_text from first line of question text if not provided
    if not short_text:
        first_line = question_text_md.split("\n", 1)[0]
        short_text = first_line.replace("#", "").strip()

    # Max-side safety net: never ship more than MAX_TEST_CASES. Keep the highest-weightage
    # cases; the weightage normalization below re-sums the surviving subset to exactly 10.0.
    if len(test_cases) > MAX_TEST_CASES:
        test_cases = sorted(
            test_cases, key=lambda tc: float(tc.get("weightage", 0.0)), reverse=True
        )[:MAX_TEST_CASES]

    # Build test cases in portal format, normalize weightages to sum to 10.0
    raw_test_cases = []
    for tc in test_cases:
        raw_test_cases.append({
            "id": tc.get("id", str(uuid.uuid4())),
            "display_text": tc.get("name", tc.get("condition", "")),
            "weightage": float(tc.get("weightage", 1.0)),
            "test_case_enum": tc.get("test_case_enum", "UNKNOWN"),
        })

    # Normalize weightages so they sum to exactly 10.0
    total_weight = sum(tc["weightage"] for tc in raw_test_cases) or 1.0
    portal_test_cases = []
    for tc in raw_test_cases:
        normalized = round(tc["weightage"] * 10.0 / total_weight, 2)
        portal_test_cases.append({**tc, "weightage": normalized})

    # Fix any rounding drift on the last test case
    if portal_test_cases:
        current_sum = sum(tc["weightage"] for tc in portal_test_cases)
        portal_test_cases[-1]["weightage"] = round(portal_test_cases[-1]["weightage"] + (10.0 - current_sum), 2)

    return {
        "question_id": question_id,
        "ide_session_id": ide_session_id,
        "short_text": short_text,
        "question_key": short_text,
        "question_text": question_text_md,
        "content_type": "MARKDOWN",
        "toughness": toughness,
        "language": "ENGLISH",
        "question_type": "IDE_BASED_CODING",
        "question_asked_by_companies_info": [],
        "question_format": "CODING_PRACTICE",
        "test_cases": portal_test_cases,
        "multimedia": [],
        "solutions_metadata": [],
        "hints": [],
    }


def validate_question_json(data: dict) -> list[str]:
    """Validate a question JSON object. Returns list of errors (empty if valid)."""
    errors = []

    required_fields = [
        "question_id", "ide_session_id", "short_text", "question_text",
        "content_type", "toughness", "question_type", "test_cases",
    ]
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")

    # Validate toughness
    if data.get("toughness") not in ("EASY", "MEDIUM", "HARD"):
        errors.append(f"Invalid toughness: {data.get('toughness')}")

    # Validate test cases
    test_cases = data.get("test_cases", [])
    if not test_cases:
        errors.append("No test cases")
    else:
        total_weight = sum(tc.get("weightage", 0) for tc in test_cases)
        if abs(total_weight - 10.0) > 0.01:
            errors.append(f"Test case weightages sum to {total_weight}, expected 10.0")

    return errors
