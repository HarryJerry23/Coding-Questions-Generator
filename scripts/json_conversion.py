"""Convert question JSON to portal-ready ZIP — adapted from the process doc's json_conversion_script.py."""

import json
import uuid
import zipfile
from pathlib import Path


def convert_to_portal_bundle(
    question_json: dict,
    boilerplate_code: str,
    solution_code: str,
    question_text_md: str,
    question_set_id: str = "",
    order_start: int = 1,
    output_dir: str = "./output",
) -> Path:
    """Convert a question JSON into the portal-ready ZIP bundle.

    Produces:
    - ide_based_coding_questions.json
    - question_sets_questions.json
    - boilerplate/main.py
    - solution/main.py
    - question_text.md
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if not question_set_id:
        question_set_id = str(uuid.uuid4())

    question_id = question_json["question_id"]
    ide_session = question_json["ide_session_id"]
    short_text = question_json["short_text"]
    toughness = question_json.get("toughness", "EASY")
    language = question_json.get("language", "ENGLISH")
    content_type = question_json.get("content_type", "MARKDOWN")
    content = question_json["question_text"]
    multimedia = question_json.get("multimedia", [])
    companies = question_json.get("question_asked_by_companies_info", [])
    hints = question_json.get("hints", [])
    solutions_meta = question_json.get("solutions_metadata", [])

    # Build test cases with metadata: null
    test_cases = []
    for tc in question_json.get("test_cases", []):
        test_cases.append({
            "id": tc["id"],
            "display_text": tc["display_text"],
            "weightage": tc["weightage"],
            "metadata": None,
            "test_case_enum": tc["test_case_enum"],
        })

    score = sum(tc["weightage"] for tc in test_cases)

    # Build solutions block
    solutions = []
    if solutions_meta:
        solutions = list(solutions_meta)
    else:
        solutions.append({
            "order": 1,
            "title": {
                "content": short_text,
                "content_type": "MARKDOWN",
            },
            "description": {
                "content": f"An approach to build {short_text}",
                "content_type": "MARKDOWN",
            },
            "ide_session_id": str(uuid.uuid4()),
        })

    # Build ide_based_coding_questions entry
    ide_entry = {
        "question_type": "IDE_BASED_CODING",
        "question": {
            "question_id": question_id,
            "content": content,
            "short_text": short_text,
            "multimedia": multimedia,
            "language": language,
            "content_type": content_type,
            "difficulty": toughness,
            "default_tag_names": [],
            "concept_tag_names": [],
            "metadata": None,
        },
        "question_asked_by_companies_info": companies,
        "ide_session_id": ide_session,
        "test_cases": test_cases,
        "score": score,
        "solutions": solutions,
        "hints": hints,
    }

    # Build question_sets_questions entry
    set_entry = {
        "question_set_id": question_set_id,
        "question_id": question_id,
        "order": order_start,
    }

    # Write ZIP
    zip_name = f"{question_set_id}_output.zip"
    zip_path = output_path / zip_name

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "ide_based_coding_questions.json",
            json.dumps([ide_entry], indent=4, ensure_ascii=False),
        )
        zf.writestr(
            "question_sets_questions.json",
            json.dumps([set_entry], indent=4, ensure_ascii=False),
        )
        zf.writestr("boilerplate/main.py", boilerplate_code)
        zf.writestr("solution/main.py", solution_code)
        zf.writestr("question_text.md", question_text_md)

    return zip_path
