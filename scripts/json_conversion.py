"""Convert question JSON to portal-ready ZIP — adapted from the process doc's json_conversion_script.py."""

import json
import uuid
import zipfile
from pathlib import Path


def build_ide_entry(question_json: dict, order: int = 2, question_set_id: str = "") -> tuple[dict, dict]:
    """Build the (ide_based_coding_questions entry, question_sets_questions entry) pair
    for one question in the portal-canonical nested format (see docs/portal_format.md)."""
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

    if solutions_meta:
        solutions = list(solutions_meta)
    else:
        solutions = [{
            "order": 1,
            "title": {"content": short_text, "content_type": "MARKDOWN"},
            "description": {"content": f"An approach to build {short_text}", "content_type": "MARKDOWN"},
            "ide_session_id": str(uuid.uuid4()),
        }]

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
    set_entry = {
        "question_set_id": question_set_id,
        "question_id": question_id,
        "order": order,
    }
    return ide_entry, set_entry


def build_json_bundle(ide_entries: list[dict], set_entries: list[dict], zip_title: str, output_dir: str) -> Path:
    """Write the portal JSON zip: exactly two files at root (no folders)."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    zip_path = output_path / f"{zip_title}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("ide_based_coding_questions.json", json.dumps(ide_entries, indent=4, ensure_ascii=False))
        zf.writestr("question_sets_questions.json", json.dumps(set_entries, indent=4, ensure_ascii=False))
    return zip_path


def build_code_zip(app_code: str, env_content: str, requirements: str, zip_name: str, output_dir: str) -> Path:
    """Write a flat code zip: app.py, .env, and requirements.txt (only if non-empty)."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    zip_path = output_path / f"{zip_name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("app.py", app_code or "")
        zf.writestr(".env", env_content or "")
        if (requirements or "").strip():
            zf.writestr("requirements.txt", requirements)
    return zip_path


def convert_to_portal_bundle(
    question_json: dict,
    boilerplate_code: str,
    solution_code: str,
    question_text_md: str,
    question_set_id: str = "",
    order_start: int = 2,
    output_dir: str = "./output",
) -> Path:
    """Single-question convenience: write the portal JSON zip (2 files) and separate
    PrefillCode.zip + Solution.zip. Returns the JSON zip path.

    Kept for backward compatibility with output_packager; multi-question aggregation
    uses build_ide_entry + build_json_bundle directly.
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if not question_set_id:
        question_set_id = str(uuid.uuid4())

    ide_entry, set_entry = build_ide_entry(question_json, order=order_start, question_set_id=question_set_id)
    zip_path = build_json_bundle([ide_entry], [set_entry], question_set_id + "_output", str(output_path))
    build_code_zip(boilerplate_code, "", "", "PrefillCode", str(output_path))
    build_code_zip(solution_code, "", "", "Solution", str(output_path))
    return zip_path


def _legacy_convert_to_portal_bundle(
    question_json: dict,
    boilerplate_code: str,
    solution_code: str,
    question_text_md: str,
    question_set_id: str = "",
    order_start: int = 1,
    output_dir: str = "./output",
) -> Path:
    """Deprecated: the old single-zip layout with nested folders. Retained for reference."""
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
