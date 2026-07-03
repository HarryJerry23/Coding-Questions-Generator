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

    # Max-side safety net: never ship more than MAX_TEST_CASES (all weightages are equal now).
    if len(test_cases) > MAX_TEST_CASES:
        test_cases = test_cases[:MAX_TEST_CASES]

    # Portal-canonical format (tool): each test case weightage is the integer 5;
    # score = number_of_test_cases * 5 (see docs/portal_format.md).
    portal_test_cases = []
    for tc in test_cases:
        portal_test_cases.append({
            "id": tc.get("id", str(uuid.uuid4())),
            "display_text": tc.get("name", tc.get("condition", "")),
            "weightage": 5,
            "test_case_enum": tc.get("test_case_enum", "UNKNOWN"),
        })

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

    # Validate test cases — portal-canonical: each weightage is integer 5.
    test_cases = data.get("test_cases", [])
    if not test_cases:
        errors.append("No test cases")
    else:
        bad = [tc.get("test_case_enum", "?") for tc in test_cases if tc.get("weightage") != 5]
        if bad:
            errors.append(f"Test case weightages must all be 5; offenders: {bad}")

    return errors
