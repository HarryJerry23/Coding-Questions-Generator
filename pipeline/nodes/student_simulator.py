"""Stage 8.5: Student Simulator — validate the test cases by simulating student submissions.

A cheap "basic" LLM generates labeled student variants (one call); each is scored DETERMINISTICALLY
against the test cases using the same static `must_contain` semantics as dual_verifier, and — when
enabled — actually EXECUTED in the sandbox for a runtime signal beyond string-matching. Every variant
type has an EXPECTED outcome; if the test cases don't discriminate as expected (an unchanged/partial
student passes too much, or a wrong approach passes everything), the set is weak and we route back to
test_case_generator via the existing REGEN retry loop.

Blocking decisions stay DETERMINISTIC (static pass counts + thresholds) so environment flakiness in
the sandbox can never falsely block; execution results enrich the reasons and the weak-test signal.
"""

from langchain_core.messages import HumanMessage

from config.llm import get_llm_validation, load_prompt, render_prompt
from config.settings import get_settings
from pipeline.agents.parsing import parse_json_response
from pipeline.agents.sandbox import run_solution
from pipeline.state import PipelineState

# Expected discrimination per variant type.
_EXPECT_ALL_PASS = {"COMPLETE_CORRECT", "EXTRA_CODE"}
_EXPECT_SOME_FAIL = {"PARTIAL", "WRONG_APPROACH", "ALMOST_THERE", "PREFILLED_ONLY"}

# Sandbox failures that are NOT the submission's fault (missing host key/lib or disabled).
_ENV_FAILURE_TYPES = {"MISSING_API_KEY", "IMPORT_ERROR", "SANDBOX_DISABLED"}


def _variant_passed_count(code: str, test_cases: list[dict]) -> tuple[int, int]:
    """A test case passes for this variant if any of its must_contain strings appears in the code
    (same static semantics as dual_verifier._static_check)."""
    total = len(test_cases)
    passed = 0
    for tc in test_cases:
        must = tc.get("must_contain", []) or []
        if must and any(s in code for s in must):
            passed += 1
    return passed, total


def _run_code(code: str) -> dict:
    """Execute a submission in the sandbox and classify the runtime outcome (best-effort, never
    raises). status: ok | failed | env | disabled | not_run."""
    if not code:
        return {"status": "not_run", "error_type": "", "detail": "no code"}
    try:
        r = run_solution(code, timeout=get_settings().sandbox_timeout)
    except Exception as e:  # noqa: BLE001 — execution must never break validation
        return {"status": "not_run", "error_type": "INTERNAL", "detail": str(e)[:400]}
    if r.error_type == "SANDBOX_DISABLED":
        return {"status": "disabled", "error_type": "", "detail": ""}
    if r.error_type in _ENV_FAILURE_TYPES:
        return {"status": "env", "error_type": r.error_type, "detail": (r.stderr or "")[:400]}
    if r.ok:
        return {"status": "ok", "error_type": "", "detail": ""}
    return {"status": "failed", "error_type": r.error_type or "RUNTIME_ERROR", "detail": (r.stderr or "")[:400]}


def _evaluate_variant(variant: dict, test_cases: list[dict], settings) -> dict:
    vtype = (variant.get("variant_type") or "").upper()
    code = variant.get("code", "") or ""
    passed, total = _variant_passed_count(code, test_cases)
    frac = (passed / total) if total else 0.0

    expected = "ALL_PASS" if vtype in _EXPECT_ALL_PASS else ("SOME_FAIL" if vtype in _EXPECT_SOME_FAIL else "")
    mismatch = False
    blocking = False  # only reliable deterministic signals force a REGEN
    reason = ""

    if vtype == "PREFILLED_ONLY":
        # The strongest signal: an unchanged submission passing more than a small fraction of tests
        # means the tests mostly check what the boilerplate already contains → genuinely weak.
        allowed = settings.max_prefilled_pass_fraction
        if total > 0 and frac > allowed:
            mismatch = True
            blocking = True
            reason = (
                f"PREFILLED_ONLY (unchanged boilerplate) passed {passed}/{total} test cases "
                f"({frac:.0%} > {allowed:.0%} allowed) — the tests don't detect that no work was done; "
                "add checks for the logic the student must write."
            )
    elif vtype in _EXPECT_SOME_FAIL:
        # A should-fail variant that passes EVERYTHING is a weak-test signal.
        if total > 0 and passed == total:
            mismatch = True
            blocking = bool(settings.block_on_wrong_approach_pass)
            reason = (
                f"{vtype} variant passed ALL {total} test cases — the tests don't catch an incorrect "
                "submission; tighten them to fail on the wrong approach."
            )
    elif vtype in _EXPECT_ALL_PASS:
        # Advisory only: a correct-but-differently-written variant may miss EXACT must_contain
        # strings. That's static-matching brittleness, not necessarily a faulty test — never block.
        if passed < total:
            mismatch = True
            reason = (
                f"{vtype} variant passed only {passed}/{total} (advisory — may be exact-string "
                "brittleness rather than a real test fault)."
            )

    return {
        "variant_type": vtype,
        "description": variant.get("description", ""),
        "expected": expected,
        "passed": passed,
        "total": total,
        "pass_fraction": round(frac, 3),
        "mismatch": mismatch,
        "blocking": blocking,
        "reason": reason,
        "ran": None,  # filled in by execution pass when enabled
    }


def _execute_variants(results: list[dict], variants_by_type: dict, settings) -> None:
    """Run the most informative variants in the sandbox (cost-capped) and attach `ran` to results.
    Prioritise the should-fail variants — a PREFILLED_ONLY / WRONG_APPROACH that executes cleanly is
    the clearest weak-test evidence."""
    if not (settings.execute_variants and settings.execute_variants_max > 0):
        return
    priority = ["PREFILLED_ONLY", "WRONG_APPROACH", "PARTIAL", "ALMOST_THERE", "COMPLETE_CORRECT", "EXTRA_CODE"]
    budget = settings.execute_variants_max
    for vtype in priority:
        if budget <= 0:
            break
        v = variants_by_type.get(vtype)
        r = next((x for x in results if x["variant_type"] == vtype), None)
        if not v or not r:
            continue
        r["ran"] = _run_code(v.get("code", ""))
        budget -= 1
        # A PREFILLED_ONLY that executes cleanly (the "student" did nothing but it still runs and
        # passes tests) is a strong weak-test reason — enrich the message.
        if vtype == "PREFILLED_ONLY" and r["ran"]["status"] == "ok" and r["passed"] > 0:
            r["mismatch"] = True
            r["reason"] = (
                r["reason"] or f"PREFILLED_ONLY passed {r['passed']}/{r['total']}."
            ) + " It also executes without error, so tests can't tell it apart from a real solution."


def student_simulator_node(state: PipelineState) -> dict:
    """Simulate students, evaluate (static + real execution), and flag weak test cases for REGEN."""
    settings = get_settings()
    test_cases = state.get("test_cases", []) or []

    if not settings.enable_student_sim or not test_cases:
        return {"student_sim_verdict": "PASS", "student_variants": [], "student_eval_results": [],
                "weak_test": False, "student_reference_run": {}}

    solution_code = state.get("solution_code", "")
    boilerplate_code = state.get("boilerplate_code", "")
    question_text = state.get("question_text_md", "")

    prompt = render_prompt(
        load_prompt("student_simulator"),
        question_text=question_text,
        solution_code=solution_code,
        boilerplate_code=boilerplate_code,
        variant_count=str(settings.student_variant_count),
    )
    resp = get_llm_validation().invoke([HumanMessage(content=prompt)])  # cheap 'basic' model (cost guard)
    parsed = parse_json_response(resp.content, default={}) or {}
    variants = parsed.get("variants", []) if isinstance(parsed, dict) else []

    if not variants:
        # Simulation failed to produce variants — do not block the pipeline.
        return {
            "student_sim_verdict": "PASS",
            "student_variants": [],
            "student_eval_results": [],
            "weak_test": False,
            "student_reference_run": {},
            "errors": ["Student simulator produced no variants; skipping validation."],
        }

    results = [_evaluate_variant(v, test_cases, settings) for v in variants]

    # --- Real execution signal (cost-capped, cheap model via the sandbox shim) ---
    variants_by_type = {(v.get("variant_type") or "").upper(): v for v in variants}
    _execute_variants(results, variants_by_type, settings)
    reference_run = (
        _run_code(solution_code)
        if (settings.execute_variants and settings.execute_variants_max > 0 and solution_code)
        else {}
    )

    blocking = [r for r in results if r.get("blocking")]
    advisory = [r for r in results if r.get("mismatch") and not r.get("blocking")]
    weak_test = bool(blocking) or bool(advisory)

    # Never block on the final test-generation attempt — finalize with warnings rather than loop
    # into error_terminal and produce no output.
    attempt = state.get("test_generation_attempt", 1)
    can_regen = attempt < settings.max_test_retries

    out = {
        "student_variants": variants,
        "student_eval_results": results,
        "weak_test": weak_test,
        "student_reference_run": reference_run,
    }
    warns: list[str] = []
    if reference_run.get("status") in {"failed", "not_run"}:
        warns.append(
            f"Reference solution did not run cleanly in the sandbox (status={reference_run.get('status')}, "
            f"{reference_run.get('error_type') or 'error'}). Verify the provided solution executes."
        )

    if blocking and can_regen:
        out["student_sim_verdict"] = "REGEN"
        out["verification_feedback"] = "Student-simulation found weak test cases:\n" + "\n".join(
            f"- {m['reason']}" for m in blocking
        )
        if warns:
            out["errors"] = warns
    else:
        out["student_sim_verdict"] = "PASS"
        warns += ["Student-sim advisory (non-blocking): " + m["reason"] for m in (blocking + advisory)]
        if warns:
            out["errors"] = warns
    return out
