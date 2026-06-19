"""Stage 2: Use Case Generator — produces candidate use cases with memory-informed recommendations."""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm, load_prompt, render_prompt
from db.memory import query_similar_decisions
from pipeline.state import PipelineState


def use_case_generator_node(state: PipelineState) -> dict:
    """Generate 5-8 use case candidates based on session context and past decisions."""
    context_object = state["context_object"]

    # Query generation memory for past decisions on similar sessions
    session_summary = context_object.get("session_summary", "")
    memory_results = query_similar_decisions(
        query_text=session_summary,
        record_type="use_case_decision",
        limit=10,
    )

    # Format memory context for the prompt
    memory_context = "No past decisions available."
    if memory_results and memory_results.get("documents") and memory_results["documents"][0]:
        memory_entries = []
        for doc, meta in zip(memory_results["documents"][0], memory_results["metadatas"][0]):
            decision = meta.get("decision", "UNKNOWN")
            memory_entries.append(f"- [{decision}] {doc[:200]}")
        memory_context = "\n".join(memory_entries)

    # Check for candidates to avoid (if this is a regeneration)
    avoid_candidates = "None — this is the first batch."
    existing = state.get("use_case_candidates")
    if existing:
        titles = [c["title"] for c in existing]
        avoid_candidates = f"Avoid these previously shown candidates: {', '.join(titles)}"

    prompt_template = load_prompt("use_case_generator")
    prompt = render_prompt(
        prompt_template,
        context_object=json.dumps(context_object, indent=2),
        memory_context=memory_context,
        avoid_candidates=avoid_candidates,
        num_candidates="5-8",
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
        candidates = json.loads(response_text)
    except json.JSONDecodeError:
        candidates = [{
            "title": "Parse Error — Regenerate",
            "scenario": "LLM response could not be parsed. Please regenerate.",
            "target_concept": "",
            "api_dependency": "",
            "recommendation": "BAD",
            "recommendation_reason": "LLM output was not valid JSON",
        }]

    return {"use_case_candidates": candidates}
