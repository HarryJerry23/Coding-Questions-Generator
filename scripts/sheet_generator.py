"""Generate the 3-subsheet portal loading workbook (ide_sessions, PromptConfigDetails,
AIEvaluationDetails), ported from the content tool's Sheet Generator (add-sheet-generator.md).

The evaluation prompt in PromptConfigDetails is loaded verbatim from prompts/portal_eval_prompt.md;
only the test-cases block is dynamic (fix-prompt-preservation.md).
"""

import json
import uuid
from pathlib import Path

from openpyxl import Workbook

from config.llm import load_prompt

IDE_SESSIONS_COLS = [
    "session_id", "session_display_id", "boilerplate_code_s3_url", "user_directory_path",
    "is_submit_enabled", "tests_download_url", "test_type", "metadata", "resource_id",
    "is_deploy_enabled", "session_url", "ide_type",
]
PROMPT_CONFIG_COLS = ["id", "name_enum", "prompt", "count", "field name", "field title"]
AI_EVAL_COLS = [
    "question_id", "answer", "prompt_config_id", "response_evaluation_field_config_exists",
    "name", "value", "data_type", "operator", "textual_answer_url", "service_enum",
]
SERVICE_ENUM = "AZURE_OPENAI/gpt-5-chat/gpt-5-chat"


def _session_display_id() -> str:
    # Reuse the pipeline's canonical generator (GENAI + 5 uppercase alphanumerics).
    from pipeline.nodes.output_packager import _generate_session_display_id

    return _generate_session_display_id()


def _dir_from_title(title: str) -> str:
    return "/home/nxtwave/" + "".join(title.split())


def _metadata(question_id: str, resource_id: str, trailing_blank: bool = False) -> str:
    obj = {
        "session_type": "QUESTION",
        "question_id": question_id,
        "resource_id": resource_id,
        "runtime": "DATASCIENCE",
        "requirements_enum": "GENAI",
    }
    s = json.dumps(obj, indent=4)
    if trailing_blank:  # solution row: extra blank line before closing brace (match reference)
        s = s[:-1].rstrip() + "\n \n}"
    return s


def _test_cases_block(test_cases: list[dict]) -> str:
    """Render the test cases with {{ }} escaping + 2-space indent, must_contain on one line."""
    lines = ["{{", '  "test_cases": [']
    for i, tc in enumerate(test_cases):
        comma = "," if i < len(test_cases) - 1 else ""
        must = json.dumps(tc.get("must_contain", []) or [])
        lines.append("    {{")
        lines.append(f'      "id": {json.dumps(tc.get("id", ""))},')
        lines.append(f'      "test_case_enum": {json.dumps(tc.get("test_case_enum", ""))},')
        lines.append(f'      "must_contain": {must}')
        lines.append("    }}" + comma)
    lines.append("  ]")
    lines.append("}}")
    return "\n".join(lines)


def _build_prompt(question_text: str, solution_code: str, test_cases: list[dict]) -> str:
    template = load_prompt("portal_eval_prompt")
    return (
        template
        .replace("{question_text}", question_text)
        .replace("{actual_answer}", solution_code)
        .replace("{test_cases_block}", _test_cases_block(test_cases))
        # {user_answer} intentionally left as a runtime placeholder
    )


def generate_sheets(
    questions: list[dict],
    resource_id: str,
    tests_download_url: str,
    output_dir: str,
    filename: str = "portal_sheets.xlsx",
) -> Path:
    """Build the 3-subsheet workbook.

    Each `questions[i]` is a dict:
      { "ide_entry": <nested ide_based entry from build_ide_entry>, "solution_code": str }
    """
    wb = Workbook()
    ws_ide = wb.active
    ws_ide.title = "ide_sessions"
    ws_ide.append(IDE_SESSIONS_COLS)
    ws_prompt = wb.create_sheet("PromptConfigDetails")
    ws_prompt.append(PROMPT_CONFIG_COLS)
    ws_eval = wb.create_sheet("AIEvaluationDetails")
    ws_eval.append(AI_EVAL_COLS)

    for q in questions:
        entry = q["ide_entry"]
        solution_code = q.get("solution_code", "")
        question = entry["question"]
        question_id = question["question_id"]
        title = question.get("short_text", "")
        question_text = question.get("content", "")
        q_session = entry["ide_session_id"]
        sol_session = entry["solutions"][0]["ide_session_id"] if entry.get("solutions") else str(uuid.uuid4())
        test_cases = entry.get("test_cases", [])

        # --- ide_sessions: 2 rows (question + solution) ---
        ws_ide.append([
            q_session, _session_display_id(), "", _dir_from_title(title),
            "TRUE", tests_download_url, "DATASCIENCE", _metadata(question_id, resource_id),
            resource_id, "FALSE", "", "CCBP_IDE_V2",
        ])
        ws_ide.append([
            sol_session, _session_display_id(), "", "/home/nxtwave/Solution",
            "FALSE", "", "DATASCIENCE", _metadata(question_id, resource_id, trailing_blank=True),
            resource_id, "FALSE", "", "CCBP_IDE_V2",
        ])

        # --- PromptConfigDetails: 4-row pattern ---
        prompt_config_id = str(uuid.uuid4())
        prompt_text = _build_prompt(question_text, solution_code, test_cases)
        ws_prompt.append([prompt_config_id, "LLM_AI_EVALUATION", prompt_text, len(test_cases), "", ""])
        ws_prompt.append(["", "", "", "", "passed_test_cases_count", "No.of Test cases passed"])
        ws_prompt.append(["", "", "", "", "total_test_cases_count", "Total No.of Test Cases"])
        ws_prompt.append(["", "", "", "", "test_case_details", "Test Case Details"])

        # --- AIEvaluationDetails: 1 row ---
        ws_eval.append([
            question_id, solution_code, prompt_config_id, "TRUE",
            "passed_test_cases_count", 6, "FLOAT", "GREATER_THAN_OR_EQUAL", "", SERVICE_ENUM,
        ])

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / filename
    wb.save(path)
    return path
