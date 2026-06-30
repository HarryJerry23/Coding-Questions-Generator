"""Shared JSON parsing for LLM responses.

Consolidates the fence-stripping + json.loads logic that was duplicated across
solution_generator, use_case_generator, test_case_generator, scope_verifier,
and dual_verifier.
"""

import json
from typing import Any


def strip_code_fences(text: str) -> str:
    """Remove leading/trailing markdown code fences from an LLM response."""
    text = text.strip()
    if not text.startswith("```"):
        return text
    lines = text.split("\n")
    lines = [l for l in lines if not l.strip().startswith("```")]
    return "\n".join(lines).strip()


def parse_json_response(text: str, default: Any = None) -> Any:
    """Parse a (possibly fence-wrapped) LLM response into JSON.

    Returns ``default`` (None unless provided) if the text is not valid JSON.
    Falls back to extracting the first {...} or [...] block when the model
    wraps the JSON in prose.
    """
    cleaned = strip_code_fences(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Best-effort: grab the outermost JSON object/array if surrounded by prose.
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = cleaned.find(open_ch)
        end = cleaned.rfind(close_ch)
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                continue
    return default
