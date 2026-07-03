"""Process the portal `response.zip` returned after loading questions.

Parses `ide_based_coding_questions.json` (ignores `question_sets_questions.json`), exposes each
question's real question_id + ide_session_ids + test-case IDs, and remaps a local test-case set's
`id` fields to the portal IDs (matched by `test_case_enum`). Ported from add-json-subtabs.md.
"""

import io
import json
import zipfile


def parse_response_zip(data: bytes) -> list[dict]:
    """Return per-question info from a portal response.zip's ide_based_coding_questions.json."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        name = next((n for n in z.namelist() if n.endswith("ide_based_coding_questions.json")), None)
        if not name:
            raise ValueError("response.zip has no ide_based_coding_questions.json")
        entries = json.loads(z.read(name))

    out = []
    for e in entries:
        q = e.get("question", {}) or {}
        ide_sessions = [e.get("ide_session_id", "")]
        for s in e.get("solutions", []) or []:
            sid = s.get("ide_session_id")
            if sid:
                ide_sessions.append(sid)
        out.append({
            "question_id": q.get("question_id", ""),
            "short_text": q.get("short_text", ""),
            "ide_session_ids": [s for s in ide_sessions if s],
            "test_cases": e.get("test_cases", []) or [],  # each has id + test_case_enum
        })
    return out


def remap_test_cases(response_test_cases: list[dict], local_test_cases: list[dict]) -> list[dict]:
    """Replace each local test case's `id` with the portal id matched by test_case_enum.
    Unmatched local test cases keep their original id."""
    enum_to_id = {
        tc.get("test_case_enum"): tc.get("id")
        for tc in response_test_cases
        if tc.get("test_case_enum")
    }
    result = []
    for tc in local_test_cases:
        new = dict(tc)
        rid = enum_to_id.get(tc.get("test_case_enum"))
        if rid:
            new["id"] = rid
        result.append(new)
    return result


def format_escaped_test_cases(test_cases: list[dict]) -> str:
    """Render test cases in the portal's {{ }}-escaped block (add-json-subtabs.md rules)."""
    lines = ["test cases: `", "["]
    for i, tc in enumerate(test_cases):
        comma = "," if i < len(test_cases) - 1 else ""
        lines.append("  {{")
        keys = ["id", "name", "test_case_enum", "type", "fail_if", "condition",
                "must_contain", "flexibility_note", "weight"]
        present = [k for k in keys if k in tc] + [k for k in tc if k not in keys]
        for j, k in enumerate(present):
            kcomma = "," if j < len(present) - 1 else ""
            lines.append(f'    "{k}": {json.dumps(tc[k])}{kcomma}')
        lines.append("  }}" + comma)
    lines.append("]")
    lines.append("")
    lines.append("`")
    return "\n".join(lines)
