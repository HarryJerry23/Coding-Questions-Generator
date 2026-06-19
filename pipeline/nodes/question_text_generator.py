"""Stage 6: Question Text Generator — produces the student-facing question in Markdown."""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm, load_prompt, render_prompt
from db.memory import query_similar_decisions
from pipeline.state import PipelineState


def question_text_generator_node(state: PipelineState) -> dict:
    """Generate the question text in Markdown format using reference examples."""
    context_object = state.get("context_object", {})
    approved_use_case = state.get("approved_use_case", {})
    solution_code = state.get("solution_code", "")
    boilerplate_code = state.get("boilerplate_code", "")
    sdk_notes = state.get("sdk_notes", [])

    sdk_notes_text = "\n".join(f"- {note}" for note in sdk_notes) if sdk_notes else "None — all concepts are from the session."

    # Fetch reference question texts from memory for few-shot examples
    use_case_text = approved_use_case.get("scenario", "") or approved_use_case.get("title", "")
    ref_results = query_similar_decisions(
        query_text=use_case_text,
        record_type="reference_question_text",
        limit=2,
    )

    reference_examples = "No reference examples available."
    if ref_results and ref_results.get("documents") and ref_results["documents"][0]:
        examples = []
        for i, doc in enumerate(ref_results["documents"][0][:2]):
            # Truncate very long examples to keep prompt manageable
            truncated = doc[:4000] if len(doc) > 4000 else doc
            examples.append(f"--- Reference Example {i+1} ---\n{truncated}\n--- End Example {i+1} ---")
        reference_examples = "\n\n".join(examples)

    prompt_template = load_prompt("question_text_generator")
    prompt = render_prompt(
        prompt_template,
        use_case=json.dumps(approved_use_case, indent=2),
        context_object=json.dumps(context_object, indent=2),
        solution_code=solution_code,
        boilerplate_code=boilerplate_code,
        sdk_notes=sdk_notes_text,
        reference_examples=reference_examples,
    )

    llm = get_llm()
    response = llm.invoke([HumanMessage(content=prompt)])

    return {"question_text_md": response.content.strip()}
