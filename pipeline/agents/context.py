"""Build the explicit anchor block shared by every generator/critic/reviser prompt.

The old prompts dumped the whole context_object JSON and never referenced
`toughness` or `taught_concepts` by name, so generated solutions drifted off the
session outcome and ignored difficulty. `build_anchor` surfaces these as named
placeholders, and TOUGHNESS_TABLE turns the EASY/MEDIUM/HARD enum into a concrete
size/shape directive that the critic scores against.
"""

import json

TOUGHNESS_TABLE = {
    "EASY": (
        "Single function, ONE core concept from the session, ~10-20 lines. "
        "No error handling beyond what the session itself demonstrated. "
        "One API call or pure logic — nothing more."
    ),
    "MEDIUM": (
        "2-3 functions combining 2-3 taught concepts, ~25-50 lines. "
        "Minimal happy-path handling only. Still strictly within taught patterns."
    ),
    "HARD": (
        "Several taught concepts composed together, ~50-90 lines. "
        "Harder by COMPOSITION of taught patterns, NOT by introducing new "
        "libraries, async, databases, or anything outside the session scope."
    ),
}


def toughness_directive(toughness: str) -> str:
    """Return the size/shape directive for a toughness level (defaults to MEDIUM)."""
    return TOUGHNESS_TABLE.get((toughness or "MEDIUM").upper(), TOUGHNESS_TABLE["MEDIUM"])


def build_anchor(context_object: dict, toughness: str) -> dict:
    """Build the named-placeholder anchor injected into generation prompts.

    Values are JSON-serialized where they are lists/dicts so they render cleanly
    via render_prompt's plain string replacement.
    """
    context_object = context_object or {}
    level = (toughness or "MEDIUM").upper()
    return {
        "toughness": level,
        "toughness_directive": toughness_directive(level),
        "taught_concepts": json.dumps(context_object.get("taught_concepts", []), indent=2),
        "taught_builtins": json.dumps(context_object.get("taught_builtins", []), indent=2),
        "out_of_scope": json.dumps(context_object.get("out_of_scope", []), indent=2),
        "libraries": json.dumps(context_object.get("libraries", []), indent=2),
        "coding_style_notes": context_object.get("coding_style_notes", ""),
        "session_summary": context_object.get("session_summary", ""),
    }
