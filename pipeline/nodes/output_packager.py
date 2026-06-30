"""Stage 9: Output Packager — produces portal-ready JSON, ZIP bundle, and sheet row."""

import json
import random
import string
import uuid
from pathlib import Path

from config.settings import get_settings
from scripts.question_json_builder import build_question_json, validate_question_json
from scripts.json_conversion import convert_to_portal_bundle
from scripts.url_validator import validate_and_clean
from pipeline.state import PipelineState


def _generate_session_display_id() -> str:
    """Generate a session display ID with GENAI prefix."""
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
    return f"GENAI{suffix}"


def _build_sheet_row(question_json: dict, boilerplate_code: str, solution_code: str) -> dict:
    """Build the Google Sheet row data for portal loading."""
    question_id = question_json["question_id"]
    ide_session_id = question_json["ide_session_id"]
    prompt_config_id = str(uuid.uuid4())

    metadata = {
        "session_type": "QUESTION",
        "question_id": question_id,
        "resource_id": "",  # To be filled by user
        "runtime": "DATASCIENCE",
        "requirements_enum": "GENAI",
    }

    return {
        "session_id": ide_session_id,
        "question_id": question_id,
        "resource_id": "",  # To be filled by user
        "prompt_config_id": prompt_config_id,
        "session_display_id": _generate_session_display_id(),
        "boilerplate_code_s3_url": "",  # To be filled after S3 upload
        "user_directory_path": "/home/nxtwave/project",
        "is_submit_enabled": "TRUE",
        "test_type": "DATASCIENCE",
        "answer": solution_code,
        "textual_answer_url": "",  # To be filled after S3 upload
        "service_enum": "AZURE_OPENAI/gpt-5-chat/gpt-5-chat",
        "metadata": json.dumps(metadata),
    }


def output_packager_node(state: PipelineState) -> dict:
    """Package all pipeline outputs into portal-ready artifacts."""
    settings = get_settings()
    run_id = state.get("run_id", "unknown")

    # Create run-specific output directory
    run_output_dir = Path(settings.output_dir) / run_id
    run_output_dir.mkdir(parents=True, exist_ok=True)

    # Live-validate resource URLs in the question text; drop confirmed-dead links.
    question_text_md = state.get("question_text_md", "")
    dead_link_errors: list[str] = []
    if settings.validate_urls and question_text_md:
        question_text_md, checks = validate_and_clean(
            question_text_md, timeout=settings.url_check_timeout
        )
        dead_link_errors = [
            f"Dead link dropped: {c.url} ({c.reason})"
            for c in checks
            if not c.alive and not c.network_error
        ]

    # Build question JSON
    question_json = build_question_json(
        question_text_md=question_text_md,
        test_cases=state.get("test_cases", []),
        toughness=state.get("toughness", "EASY"),
    )

    # Validate
    errors = validate_question_json(question_json)
    if errors:
        return {"errors": [f"Question JSON validation: {e}" for e in errors]}

    # Save question JSON
    json_path = run_output_dir / "input_questions.json"
    json_path.write_text(json.dumps([question_json], indent=4), encoding="utf-8")

    # Build portal bundle ZIP
    bundle_path = convert_to_portal_bundle(
        question_json=question_json,
        boilerplate_code=state.get("boilerplate_code", ""),
        solution_code=state.get("solution_file", state.get("solution_code", "")),
        question_text_md=question_text_md,
        output_dir=str(run_output_dir),
    )

    # Build sheet row
    sheet_row = _build_sheet_row(
        question_json=question_json,
        boilerplate_code=state.get("boilerplate_code", ""),
        solution_code=state.get("solution_file", state.get("solution_code", "")),
    )

    # Save sheet row
    sheet_path = run_output_dir / "sheet_row.json"
    sheet_path.write_text(json.dumps(sheet_row, indent=2), encoding="utf-8")

    # Save individual files for easy review
    (run_output_dir / "question_text.md").write_text(question_text_md, encoding="utf-8")
    (run_output_dir / "solution.py").write_text(
        state.get("solution_file", state.get("solution_code", "")), encoding="utf-8"
    )
    (run_output_dir / "boilerplate.py").write_text(
        state.get("boilerplate_code", ""), encoding="utf-8"
    )
    (run_output_dir / "test_cases.json").write_text(
        json.dumps(state.get("test_cases", []), indent=2), encoding="utf-8"
    )

    # Auto-memorize successful generation for future reference
    from db.memory import add_decision

    question_text = question_text_md
    if question_text:
        first_line = question_text.split("\n", 1)[0].replace("#", "").strip()
        add_decision(
            record_type="reference_question_text",
            session_type=state.get("session_id", ""),
            decision="APPROVED",
            reason=f"Auto-memorized from run {run_id}: {first_line}",
            content=question_text,
            run_id=run_id,
            quarantine_check=True,
        )

    test_cases_data = state.get("test_cases", [])
    if test_cases_data:
        add_decision(
            record_type="approved_test_bundle",
            session_type=state.get("session_id", ""),
            decision="APPROVED",
            reason=f"Auto-memorized {len(test_cases_data)} test cases from run {run_id}",
            content=json.dumps(test_cases_data),
            run_id=run_id,
            quarantine_check=True,
        )

    result = {
        "question_json": question_json,
        "bundle_zip_path": str(bundle_path),
        "sheet_row": sheet_row,
    }
    if dead_link_errors:
        result["errors"] = dead_link_errors
    return result
