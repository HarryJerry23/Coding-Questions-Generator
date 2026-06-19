"""Stage 3: Solution Generator — produces complete Python solution for the approved use case."""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm, load_prompt, render_prompt
from pipeline.state import PipelineState


def solution_generator_node(state: PipelineState) -> dict:
    """Generate a complete Python solution for the approved use case."""
    context_object = state.get("context_object", {})
    approved_use_case = state.get("approved_use_case", {})
    attempt = state.get("solution_generation_attempt", 0) + 1

    # Build revision instructions from automated scope flags AND human feedback
    revision_instructions = ""
    revision_parts = []

    # Human feedback from review gate
    human_feedback = state.get("human_solution_feedback", "")
    if human_feedback:
        revision_parts.append(
            f"## DEVELOPER FEEDBACK\n"
            f"The developer reviewed the previous solution and rejected it with this feedback:\n"
            f"> {human_feedback}\n\n"
            f"You MUST address this feedback. Generate a DIFFERENT solution that fixes the issues described above."
        )

    # Automated scope verifier flags
    if attempt > 1:
        scope_flags = state.get("scope_flags", [])
        revise_flags = [f for f in scope_flags if f.get("verdict") == "REVISE"]
        if revise_flags:
            lines = ["## SCOPE REVISION REQUIRED", "Avoid these out-of-scope elements:"]
            for flag in revise_flags:
                lines.append(f"- **{flag['element']}**: {flag['reason']}")
            revision_parts.append("\n".join(lines))

    if revision_parts:
        revision_instructions = "\n\n".join(revision_parts)

    prompt_template = load_prompt("solution_generator")
    prompt = render_prompt(
        prompt_template,
        context_object=json.dumps(context_object, indent=2),
        use_case=json.dumps(approved_use_case, indent=2),
        revision_instructions=revision_instructions,
    )

    llm = get_llm()
    response = llm.invoke([HumanMessage(content=prompt)])

    # Clean up — strip markdown fences if present
    code = response.content.strip()
    if code.startswith("```python"):
        code = code[len("```python"):].strip()
    if code.startswith("```"):
        code = code[3:].strip()
    if code.endswith("```"):
        code = code[:-3].strip()

    return {
        "solution_code": code,
        "solution_generation_attempt": attempt,
    }
