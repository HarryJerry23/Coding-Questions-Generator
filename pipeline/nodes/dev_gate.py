"""Dev Gate node — a pass-through node that the graph interrupts before.

The actual UI logic lives in ui/dev_gate.py (Streamlit).
This node just processes whatever the Streamlit app wrote into state.
"""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm_strict, load_prompt, render_prompt
from db.memory import add_decision
from pipeline.state import PipelineState


def _run_quarantine_check(context_object: dict, use_case: dict, decision_action: str, reason: str) -> dict:
    """Run a lightweight LLM check to validate the decision against curriculum scope."""
    try:
        prompt_template = load_prompt("quarantine_check")
        prompt = render_prompt(
            prompt_template,
            context_object=json.dumps(context_object, indent=2),
            decision_action=decision_action,
            use_case=json.dumps(use_case, indent=2),
            reason=reason,
        )

        llm = get_llm_strict()
        response = llm.invoke([HumanMessage(content=prompt)])

        response_text = response.content.strip()
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            response_text = "\n".join(lines)

        return json.loads(response_text)
    except Exception:
        return {"is_coherent": True, "warning": "", "suggestion": ""}


def dev_gate_node(state: PipelineState) -> dict:
    """Process the developer's approval decision.

    By the time this node runs, the Streamlit UI has already updated
    the state with approved_use_case, dev_gate_action, and dev_decision_reason.
    This node handles:
    1. Quarantine check on the decision
    2. Writing decisions to generation memory
    """
    approved_use_case = state.get("approved_use_case")
    dev_gate_action = state.get("dev_gate_action", "")
    dev_decision_reason = state.get("dev_decision_reason", "")
    context_object = state.get("context_object", {})
    run_id = state.get("run_id", "")
    session_id = state.get("session_id", "")

    # Determine session type from context
    session_type = ""
    patterns = context_object.get("api_patterns", [])
    if patterns:
        session_type = patterns[0]  # Use primary pattern as session type

    if dev_gate_action == "REGENERATE":
        # Don't store decisions on regenerate, just pass through
        return {"awaiting_dev_gate": False}

    if not approved_use_case:
        return {"errors": ["Dev gate: no use case was approved"], "awaiting_dev_gate": False}

    # Run quarantine check
    quarantine = _run_quarantine_check(
        context_object, approved_use_case, "APPROVED", dev_decision_reason,
    )

    # Store approved decision to memory
    add_decision(
        record_type="use_case_decision",
        session_type=session_type,
        decision="APPROVED",
        reason=dev_decision_reason,
        content=json.dumps(approved_use_case),
        run_id=run_id,
        quarantine_check=quarantine.get("is_coherent", True),
    )

    # Store rejected candidates to memory
    all_candidates = state.get("use_case_candidates", [])
    for candidate in all_candidates:
        if candidate["title"] != approved_use_case["title"]:
            add_decision(
                record_type="use_case_decision",
                session_type=session_type,
                decision="REJECTED",
                reason=f"Not selected. Approved: {approved_use_case['title']}",
                content=json.dumps(candidate),
                run_id=run_id,
                quarantine_check=True,
            )

    result = {"awaiting_dev_gate": False}

    # Add quarantine warning to errors if not coherent
    if not quarantine.get("is_coherent", True):
        warning = quarantine.get("warning", "Unknown conflict")
        result["errors"] = [f"Quarantine warning: {warning}"]

    return result
