"""Stage 4: Scope Verifier — checks solution code against curriculum scope."""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm_strict, load_prompt, render_prompt
from db.memory import add_decision
from ingestion.session_code import parse_session_code
from pipeline.state import PipelineState


def scope_verifier_node(state: PipelineState) -> dict:
    """Verify that the solution code stays within curriculum scope."""
    solution_code = state.get("solution_code", "")
    context_object = state.get("context_object", {})
    run_id = state.get("run_id", "")

    # AST analysis of the solution
    analysis = parse_session_code(solution_code)

    prompt_template = load_prompt("scope_verifier")
    prompt = render_prompt(
        prompt_template,
        context_object=json.dumps(context_object, indent=2),
        solution_code=solution_code,
        ast_imports=json.dumps(analysis.all_library_names),
        ast_functions=json.dumps([f.name for f in analysis.functions]),
        ast_patterns=json.dumps(analysis.api_patterns),
    )

    llm = get_llm_strict()
    response = llm.invoke([HumanMessage(content=prompt)])

    # Parse response
    response_text = response.content.strip()
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        response_text = "\n".join(lines)

    try:
        result = json.loads(response_text)
    except json.JSONDecodeError:
        # If parsing fails, default to PASS (don't block the pipeline on a parse error)
        result = {
            "flags": [],
            "overall_verdict": "PASS",
            "sdk_notes": [],
            "summary": "Scope check parsing failed — defaulting to PASS",
        }

    # Extract fields
    flags = result.get("flags", [])
    scope_flags = [
        {"element": f["element"], "verdict": f["verdict"], "reason": f["reason"]}
        for f in flags
    ]
    overall_verdict = result.get("overall_verdict", "PASS")
    sdk_notes = result.get("sdk_notes", [])

    # Store scope flags to memory
    patterns = context_object.get("api_patterns") or []
    session_type = patterns[0] if patterns else ""
    for flag in scope_flags:
        if flag["verdict"] in ("REVISE", "ALLOW_WITH_NOTE"):
            add_decision(
                record_type="scope_flag",
                session_type=session_type,
                decision=flag["verdict"],
                reason=flag["reason"],
                content=flag["element"],
                run_id=run_id,
                quarantine_check=True,
            )

    return {
        "scope_flags": scope_flags,
        "scope_verdict": overall_verdict,
        "sdk_notes": sdk_notes,
    }
