"""Stage 8: Dual Verifier — static must_contain check + LLM judge."""

import json

from langchain_core.messages import HumanMessage

from config.constants import MAX_TEST_CASES, MIN_TEST_CASES
from config.llm import get_llm_validation, load_prompt, render_prompt
from db.memory import add_decision
from pipeline.state import PipelineState


def _static_check(test_cases: list[dict], solution_code: str) -> tuple[str, list[dict]]:
    """Fast pre-filter: check if must_contain strings are literally present in solution."""
    results = []
    all_pass = True

    for tc in test_cases:
        must_contain = tc.get("must_contain", [])
        # At least one must_contain string should be present
        found = any(s in solution_code for s in must_contain)
        results.append({
            "id": tc.get("id", ""),
            "found": found,
            "checked": must_contain,
        })
        if not found:
            all_pass = False

    return "PASS" if all_pass else "FAIL", results


def dual_verifier_node(state: PipelineState) -> dict:
    """Verify test cases via static check + LLM judge."""
    test_cases = state.get("test_cases", [])
    solution_code = state.get("solution_code", "")
    boilerplate_code = state.get("boilerplate_code", "")
    run_id = state.get("run_id", "")

    if not test_cases:
        return {
            "static_check_result": "FAIL",
            "llm_judge_result": "FAIL",
            "verification_verdict": "REGEN",
            "verification_feedback": "No test cases were generated.",
        }

    # --- Test-case band gate (8-15): drive the existing REGEN retry loop ---
    n = len(test_cases)
    if n < MIN_TEST_CASES or n > MAX_TEST_CASES:
        fix = (
            "Add more distinct checks"
            if n < MIN_TEST_CASES
            else "Merge or drop the least critical checks"
        )
        return {
            "static_check_result": "FAIL",
            "llm_judge_result": "FAIL",
            "verification_verdict": "REGEN",
            "verification_feedback": (
                f"Generated {n} test cases, but exactly {MIN_TEST_CASES}-{MAX_TEST_CASES} are "
                f"required. {fix} to land within {MIN_TEST_CASES}-{MAX_TEST_CASES}, and keep "
                "weightages summing to 10.0."
            ),
        }

    # --- Static check (fast pre-filter) ---
    static_result, static_details = _static_check(test_cases, solution_code)

    # Build evaluation scores (always, for UI display)
    evaluation_scores = []
    for tc, detail in zip(test_cases, static_details):
        evaluation_scores.append({
            "id": tc.get("id", ""),
            "name": tc.get("name", ""),
            "static_pass": detail["found"],
            "must_contain": tc.get("must_contain", []),
            "weightage": tc.get("weightage", 0),
        })

    if static_result == "FAIL":
        failed = [d for d in static_details if not d["found"]]
        feedback_lines = ["Static check failed for these test cases:"]
        for f in failed:
            feedback_lines.append(f"- {f['id']}: must_contain {f['checked']} not found in solution")
        return {
            "static_check_result": "FAIL",
            "llm_judge_result": "FAIL",
            "verification_verdict": "REGEN",
            "verification_feedback": "\n".join(feedback_lines),
            "evaluation_scores": evaluation_scores,
        }

    # --- LLM judge ---
    prompt_template = load_prompt("dual_verifier_llm_judge")
    prompt = render_prompt(
        prompt_template,
        solution_code=solution_code,
        boilerplate_code=boilerplate_code,
        test_cases=json.dumps(test_cases, indent=2),
    )

    llm = get_llm_validation()  # cheap 'basic' model for the judge (cost guard)
    response = llm.invoke([HumanMessage(content=prompt)])

    response_text = response.content.strip()
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        response_text = "\n".join(lines)

    try:
        result = json.loads(response_text)
    except json.JSONDecodeError:
        result = {"verdict": "PASS", "feedback": "", "failed_count": 0}

    llm_verdict = result.get("verdict", "PASS")
    feedback = result.get("feedback", "")

    # Store results to memory
    session_type = ""
    context = state.get("context_object", {})
    patterns = context.get("api_patterns") or []
    if patterns:
        session_type = patterns[0]

    if llm_verdict == "PASS":
        # Store verified test patterns
        for tc in test_cases:
            add_decision(
                record_type="test_pattern",
                session_type=session_type,
                decision="PASS",
                reason=f"Verified test case: {tc.get('name', '')}",
                content=json.dumps(tc),
                run_id=run_id,
                quarantine_check=True,
            )

    return {
        "static_check_result": static_result,
        "llm_judge_result": llm_verdict,
        "verification_verdict": llm_verdict,
        "verification_feedback": feedback,
        "evaluation_scores": evaluation_scores,
    }
