"""Stage 7: Test Case Generator — multi-agent generate -> critique -> revise loop.

Produces `static_code_check` test cases, then has a critic check coverage, the 8-15 count
band, weightage sum, and pass-on-solution before returning. The loop is internal to the node;
the outer dual_verifier -> test_case_generator retry loop and the graph are unchanged.
"""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm, get_llm_strict, load_prompt, render_prompt
from config.settings import get_settings
from db.memory import query_similar_decisions
from pipeline.agents import run_generate_critique_revise
from pipeline.agents.loop import CritiqueResult
from pipeline.agents.parsing import parse_json_response
from pipeline.state import PipelineState


def _format_patterns(memory_results) -> str:
    if memory_results and memory_results.get("documents") and memory_results["documents"][0]:
        return "\n".join(f"- {doc[:300]}" for doc in memory_results["documents"][0])
    return "No past patterns available."


def _extract_test_cases(parsed) -> list:
    if isinstance(parsed, dict):
        return parsed.get("test_cases", []) or []
    if isinstance(parsed, list):
        return parsed
    return []


def test_case_generator_node(state: PipelineState) -> dict:
    """Generate test cases via a generate/critique/revise loop enforcing the 8-15 band."""
    settings = get_settings()
    solution_code = state.get("solution_code", "")
    question_text = state.get("question_text_md", "")
    attempt = state.get("test_generation_attempt", 0) + 1

    memory_results = query_similar_decisions(
        query_text=question_text[:500],
        record_type="test_pattern",
        decision="PASS",
        limit=5,
    )
    test_patterns = _format_patterns(memory_results)

    # Round-1 revision instructions from the OUTER dual_verifier retry loop.
    revision_instructions = ""
    if attempt > 1:
        feedback = state.get("verification_feedback", "")
        if feedback:
            revision_instructions = (
                "## REVISION REQUIRED\n"
                "The previous test cases failed verification. Fix these issues:\n"
                f"{feedback}\n\n"
                "Generate improved test cases that address these problems."
            )

    gen_template = load_prompt("test_case_generator")
    critic_template = load_prompt("test_case_critic")
    reviser_template = load_prompt("test_case_reviser")

    def generate_fn():
        prompt = render_prompt(
            gen_template,
            solution_code=solution_code,
            question_text=question_text,
            test_patterns=test_patterns,
            revision_instructions=revision_instructions,
        )
        resp = get_llm().invoke([HumanMessage(content=prompt)])
        return _extract_test_cases(parse_json_response(resp.content, default={}))

    def critique_fn(test_cases) -> CritiqueResult:
        prompt = render_prompt(
            critic_template,
            solution_code=solution_code,
            question_text=question_text,
            test_cases=json.dumps(test_cases, indent=2),
        )
        resp = get_llm_strict().invoke([HumanMessage(content=prompt)])
        parsed = parse_json_response(resp.content, default={}) or {}
        return CritiqueResult(
            verdict=parsed.get("verdict", "REVISE"),
            scores=parsed.get("scores", {}) or {},
            issues=parsed.get("issues", []) or [],
            raw=parsed,
        )

    def revise_fn(test_cases, critique: CritiqueResult):
        issues = "\n".join(f"- {i}" for i in critique.issues) or "- (improve coverage and count)"
        n = len(test_cases)
        if n < settings.min_test_cases:
            issues += f"\n- Only {n} test cases — add more to reach at least {settings.min_test_cases}."
        elif n > settings.max_test_cases:
            issues += f"\n- {n} test cases — merge/drop down to at most {settings.max_test_cases}."
        prompt = render_prompt(
            reviser_template,
            solution_code=solution_code,
            test_cases=json.dumps(test_cases, indent=2),
            critic_issues=issues,
        )
        resp = get_llm().invoke([HumanMessage(content=prompt)])
        revised = _extract_test_cases(parse_json_response(resp.content, default={}))
        return revised or test_cases

    def is_acceptable(critique: CritiqueResult) -> bool:
        scores_ok = bool(critique.scores) and all(
            isinstance(v, (int, float)) and v >= settings.critic_pass_threshold
            for v in critique.scores.values()
        )
        return critique.verdict == "PASS" and scores_ok

    result = run_generate_critique_revise(
        generate_fn=generate_fn,
        critique_fn=critique_fn,
        revise_fn=revise_fn,
        max_rounds=settings.max_test_critic_rounds,
        is_acceptable=is_acceptable,
    )

    test_cases = result["final_artifact"]
    critique = result["last_critique"]
    out = {
        "test_cases": test_cases,
        "test_generation_attempt": attempt,
        "test_critic_scores": critique.scores,
        "test_critic_rounds": result["rounds"],
        "test_critic_history": result["history"],
    }
    if not result["passed"]:
        out["errors"] = [
            f"Test-case loop exhausted {result['rounds']} round(s) without full pass "
            f"(count={len(test_cases)}, scores={critique.scores})."
        ]
    return out
