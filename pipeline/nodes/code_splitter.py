"""Stage 5: Code Splitter — splits solution into boilerplate scaffold and solution file."""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm, load_prompt, render_prompt
from pipeline.state import PipelineState


def code_splitter_node(state: PipelineState) -> dict:
    """Split the verified solution into boilerplate (prefilled) and solution."""
    solution_code = state.get("solution_code", "")
    context_object = state.get("context_object", {})

    prompt_template = load_prompt("code_splitter")
    prompt = render_prompt(
        prompt_template,
        context_object=json.dumps(context_object, indent=2),
        solution_code=solution_code,
    )

    llm = get_llm()
    response = llm.invoke([HumanMessage(content=prompt)])

    # Parse response
    response_text = response.content.strip()
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        response_text = "\n".join(lines)

    try:
        result = json.loads(response_text)
        boilerplate = result.get("boilerplate", "")
        solution = result.get("solution", solution_code)
    except json.JSONDecodeError:
        # Fallback: use solution as-is
        boilerplate = "# TODO: Implement the solution\npass"
        solution = solution_code

    return {
        "boilerplate_code": boilerplate,
        "solution_file": solution,
    }
