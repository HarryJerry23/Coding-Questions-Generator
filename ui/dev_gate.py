"""Streamlit Dev Gate UI — developer approval interface for use case candidates."""

import json
from pathlib import Path

import streamlit as st

# Page config
st.set_page_config(page_title="Dev Gate — Question Generator", layout="wide")

PENDING_GATE_PATH = Path("output/.pending_gate.json")
STATE_PATH = Path("output/.gate_state.json")
RESPONSE_PATH = Path("output/.gate_response.json")


def load_gate_state() -> dict | None:
    """Load the pipeline state from the pending gate file."""
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return None


def save_gate_response(response: dict) -> None:
    """Save the developer's response for the pipeline to pick up."""
    RESPONSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESPONSE_PATH.write_text(json.dumps(response, indent=2), encoding="utf-8")


def main():
    st.title("Developer Approval Gate")
    st.markdown("Review and approve use case candidates for the coding question.")

    # Load pipeline state
    gate_state = load_gate_state()

    if not gate_state:
        st.info(
            "No pending approval. Run the pipeline first:\n\n"
            "```\npython main.py run --session-id <session> --toughness MEDIUM\n```"
        )

        # Check if a response was already submitted
        if RESPONSE_PATH.exists():
            st.success("Response already submitted. Pipeline should resume automatically.")
        return

    # Display session info
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Session", gate_state.get("session_id", "Unknown"))
    with col2:
        st.metric("Difficulty", gate_state.get("toughness", "MEDIUM"))
    with col3:
        st.metric("Run ID", gate_state.get("run_id", "")[:8] + "...")

    st.divider()

    # Display context summary
    context = gate_state.get("context_object", {})
    with st.expander("Session Context", expanded=False):
        st.markdown(f"**Summary:** {context.get('session_summary', 'N/A')}")
        st.markdown(f"**Libraries:** {', '.join(context.get('libraries', []))}")
        st.markdown(f"**Patterns:** {', '.join(context.get('api_patterns', []))}")
        st.markdown(f"**Style:** {context.get('coding_style_notes', 'N/A')}")

    st.divider()

    # Display candidates
    candidates = gate_state.get("use_case_candidates", [])
    if not candidates:
        st.warning("No candidates were generated. Something went wrong in Stage 2.")
        return

    st.subheader(f"Use Case Candidates ({len(candidates)})")

    # Selection
    selected_idx = st.radio(
        "Select a use case to approve:",
        range(len(candidates)),
        format_func=lambda i: f"{candidates[i]['title']} {'✓' if candidates[i].get('recommendation') == 'GOOD' else '✗'}",
        key="candidate_selection",
    )

    # Show all candidates as cards
    for i, candidate in enumerate(candidates):
        is_selected = i == selected_idx
        rec = candidate.get("recommendation", "")
        rec_color = "green" if rec == "GOOD" else "red"

        with st.expander(
            f"{'→ ' if is_selected else ''}{candidate['title']} — :{rec_color}[{rec}]",
            expanded=is_selected,
        ):
            st.markdown(f"**Scenario:** {candidate.get('scenario', '')}")
            st.markdown(f"**Target Concept:** {candidate.get('target_concept', '')}")
            st.markdown(f"**API Dependency:** {candidate.get('api_dependency', 'None')}")
            st.markdown(f"**Recommendation:** :{rec_color}[{rec}] — {candidate.get('recommendation_reason', '')}")

    st.divider()

    # Action buttons
    reason = st.text_input("Reason for your decision (optional):", key="reason")

    # Edit mode for "Approve with Modification"
    edit_mode = st.checkbox("Edit the selected use case before approving", key="edit_mode")

    edited_candidate = None
    if edit_mode and selected_idx is not None:
        selected = candidates[selected_idx]
        edited_title = st.text_input("Title:", value=selected["title"], key="edit_title")
        edited_scenario = st.text_area("Scenario:", value=selected.get("scenario", ""), key="edit_scenario")
        edited_concept = st.text_input("Target Concept:", value=selected.get("target_concept", ""), key="edit_concept")
        edited_api = st.text_input("API Dependency:", value=selected.get("api_dependency", ""), key="edit_api")

        edited_candidate = {
            **selected,
            "title": edited_title,
            "scenario": edited_scenario,
            "target_concept": edited_concept,
            "api_dependency": edited_api,
        }

    col_approve, col_regen = st.columns(2)

    with col_approve:
        if st.button("Approve Selected", type="primary", use_container_width=True):
            if selected_idx is not None:
                approved = edited_candidate if edit_mode and edited_candidate else candidates[selected_idx]
                action = "APPROVE_MODIFIED" if edit_mode else "APPROVE"

                response = {
                    "approved_use_case": approved,
                    "dev_gate_action": action,
                    "dev_decision_reason": reason or f"Approved: {approved['title']}",
                }
                save_gate_response(response)
                st.success(f"Approved: **{approved['title']}**")
                st.info("Pipeline will resume automatically. You can close this window.")

    with col_regen:
        if st.button("Regenerate All", use_container_width=True):
            response = {
                "approved_use_case": None,
                "dev_gate_action": "REGENERATE",
                "dev_decision_reason": reason or "Requested new batch",
            }
            save_gate_response(response)
            st.warning("Regeneration requested. Pipeline will generate a new batch.")

    # Show past responses
    if RESPONSE_PATH.exists():
        with st.expander("Last Submitted Response"):
            st.json(json.loads(RESPONSE_PATH.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
