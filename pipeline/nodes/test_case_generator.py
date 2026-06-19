"""Stage 7: Test Case Generator — produces static_code_check test cases."""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm, load_prompt, render_prompt
from db.memory import query_similar_decisions
from pipeline.state import PipelineState


def test_case_generator_node(state: PipelineState) -> dict:
    """Generate test cases for the coding question."""
    solution_code = state.get("solution_code", "")
    question_text = state.get("question_text_md", "")
    attempt = state.get("test_generation_attempt", 0) + 1

    # Query memory for past verified test patterns
    memory_results = query_similar_decisions(
        query_text=question_text[:500],
        record_type="test_pattern",
        decision="PASS",
        limit=5,
    )

    test_patterns = "No past patterns available."
    if memory_results and memory_results.get("documents") and memory_results["documents"][0]:
        patterns = []
        for doc in memory_results["documents"][0]:
            patterns.append(f"- {doc[:300]}")
        test_patterns = "\n".join(patterns)

    # Build revision instructions if this is a retry
    revision_instructions = ""
    if attempt > 1:
        feedback = state.get("verification_feedback", "")
        if feedback:
            revision_instructions = (
                f"## REVISION REQUIRED\n"
                f"The previous test cases failed verification. Fix these issues:\n"
                f"{feedback}\n\n"
                f"Generate improved test cases that address these problems."
            )

    prompt_template = load_prompt("test_case_generator")
    prompt = render_prompt(
        prompt_template,
        solution_code=solution_code,
        question_text=question_text,
        test_patterns=test_patterns,
        revision_instructions=revision_instructions,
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
        test_cases = result.get("test_cases", [])
    except json.JSONDecodeError:
        test_cases = []

    return {
        "test_cases": test_cases,
        "test_generation_attempt": attempt,
    }
