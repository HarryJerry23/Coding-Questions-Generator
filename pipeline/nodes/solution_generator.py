"""Stage 3: Solution Generator — multi-agent generate -> sandbox -> critique -> revise loop.

A single LLM call used to produce over-engineered code that ignored difficulty and the
session outcome. This node now drafts a minimal solution, runs it in a real sandbox, has a
critic score it on minimality / alignment / scope / executability, and a reviser fix it —
looping up to `max_solution_critic_rounds`. The loop is internal to the node, so the graph
topology, checkpointer, and human gates are unchanged.
"""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm, get_llm_strict, load_prompt, render_prompt
from config.settings import get_settings
from pipeline.agents import build_anchor, run_generate_critique_revise
from pipeline.agents.loop import CritiqueResult
from pipeline.agents.parsing import parse_json_response, strip_code_fences
from pipeline.agents.sandbox import run_solution
from pipeline.state import PipelineState

# Sandbox failures that are NOT the solution's fault (missing host key/lib or disabled).
_ENV_FAILURE_TYPES = {"MISSING_API_KEY", "IMPORT_ERROR", "SANDBOX_DISABLED"}


def _sandbox_to_dict(result) -> dict:
    return {
        "ok": result.ok,
        "stdout": (result.stdout or "")[:8000],
        "stderr": (result.stderr or "")[:8000],
        "exit_code": result.exit_code,
        "error_type": result.error_type,
        "timed_out": result.timed_out,
    }


def _build_revision_instructions(state: PipelineState, attempt: int) -> str:
    """Round-1 generator instructions from human feedback + outer-loop scope flags."""
    parts = []
    human_feedback = state.get("human_solution_feedback", "")
    if human_feedback:
        parts.append(
            "## DEVELOPER FEEDBACK\n"
            "The developer reviewed the previous solution and rejected it with this feedback:\n"
            f"> {human_feedback}\n\n"
            "You MUST address this feedback. Generate a DIFFERENT solution that fixes the issues above."
        )
    if attempt > 1:
        revise_flags = [f for f in state.get("scope_flags", []) if f.get("verdict") == "REVISE"]
        if revise_flags:
            lines = ["## SCOPE REVISION REQUIRED", "Avoid these out-of-scope elements:"]
            for flag in revise_flags:
                lines.append(f"- **{flag['element']}**: {flag['reason']}")
            parts.append("\n".join(lines))
    return "\n\n".join(parts)


def solution_generator_node(state: PipelineState) -> dict:
    """Generate a minimal, executable solution via a generate/sandbox/critique/revise loop."""
    settings = get_settings()
    context_object = state.get("context_object", {})
    approved_use_case = state.get("approved_use_case", {}) or {}
    toughness = state.get("toughness", "MEDIUM")
    attempt = state.get("solution_generation_attempt", 0) + 1

    anchor = build_anchor(context_object, toughness)
    use_case_str = json.dumps(approved_use_case, indent=2)
    revision_instructions = _build_revision_instructions(state, attempt)

    gen_template = load_prompt("solution_generator")
    critic_template = load_prompt("solution_critic")
    reviser_template = load_prompt("solution_reviser")

    def generate_fn():
        prompt = render_prompt(
            gen_template,
            use_case=use_case_str,
            revision_instructions=revision_instructions,
            **anchor,
        )
        resp = get_llm().invoke([HumanMessage(content=prompt)])
        return strip_code_fences(resp.content)

    def critique_fn(code: str) -> CritiqueResult:
        sandbox = run_solution(code, timeout=settings.sandbox_timeout)
        sb = _sandbox_to_dict(sandbox)
        prompt = render_prompt(
            critic_template,
            solution_code=code,
            use_case=use_case_str,
            sandbox_ok=str(sb["ok"]),
            sandbox_error_type=sb["error_type"] or "none",
            sandbox_stderr=(sb["stderr"] or "(none)")[:2000],
            **anchor,
        )
        resp = get_llm_strict().invoke([HumanMessage(content=prompt)])
        parsed = parse_json_response(resp.content, default={}) or {}
        return CritiqueResult(
            verdict=parsed.get("verdict", "REVISE"),
            scores=parsed.get("scores", {}) or {},
            issues=parsed.get("issues", []) or [],
            raw={**parsed, "sandbox": sb},
        )

    def revise_fn(code: str, critique: CritiqueResult) -> str:
        sb = critique.raw.get("sandbox", {})
        execution_feedback = (
            f"ran_ok: {sb.get('ok')}, error_type: {sb.get('error_type') or 'none'}\n"
            f"stderr:\n{(sb.get('stderr') or '(none)')[:2000]}"
        )
        issues = "\n".join(f"- {i}" for i in critique.issues) or "- (use execution feedback below)"
        prompt = render_prompt(
            reviser_template,
            solution_code=code,
            critic_issues=issues,
            execution_feedback=execution_feedback,
            **anchor,
        )
        resp = get_llm().invoke([HumanMessage(content=prompt)])
        return strip_code_fences(resp.content)

    def is_acceptable(critique: CritiqueResult) -> bool:
        sb = critique.raw.get("sandbox", {})
        env_failure = sb.get("error_type") in _ENV_FAILURE_TYPES
        sandbox_ok = sb.get("ok") or env_failure
        # A missing host key/lib is not the solution's fault — don't gate on executability then.
        relevant = {
            k: v
            for k, v in critique.scores.items()
            if not (env_failure and k == "executability")
        }
        scores_ok = bool(relevant) and all(
            (isinstance(v, (int, float)) and v >= settings.critic_pass_threshold)
            for v in relevant.values()
        )
        return critique.verdict == "PASS" and scores_ok and sandbox_ok

    result = run_generate_critique_revise(
        generate_fn=generate_fn,
        critique_fn=critique_fn,
        revise_fn=revise_fn,
        max_rounds=settings.max_solution_critic_rounds,
        is_acceptable=is_acceptable,
    )

    code = result["final_artifact"]
    critique = result["last_critique"]
    sb = critique.raw.get("sandbox", {})

    out = {
        "solution_code": code,
        "solution_generation_attempt": attempt,
        "solution_critic_scores": critique.scores,
        "solution_critic_rounds": result["rounds"],
        "solution_critic_history": result["history"],
        "sandbox_ok": bool(sb.get("ok")),
        "sandbox_stdout": sb.get("stdout", ""),
        "sandbox_stderr": sb.get("stderr", ""),
        "sandbox_exit_code": sb.get("exit_code"),
        "sandbox_error_type": sb.get("error_type", ""),
        "sandbox_timed_out": bool(sb.get("timed_out")),
    }

    if not result["passed"]:
        out["errors"] = [
            "Solution loop exhausted "
            f"{result['rounds']} round(s) without full pass; "
            f"best scores={critique.scores}, sandbox_ok={sb.get('ok')}, "
            f"error_type={sb.get('error_type') or 'none'}."
        ]
    return out
