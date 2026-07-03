"""Conditional edge functions for LangGraph routing."""

from config.settings import get_settings
from pipeline.state import PipelineState


def route_scope_verdict(state: PipelineState) -> str:
    """Route after scope verification: proceed or retry solution generation."""
    settings = get_settings()
    verdict = state.get("scope_verdict", "PASS")
    attempt = state.get("solution_generation_attempt", 1)

    if verdict == "REVISE" and attempt < settings.max_solution_retries:
        return "solution_generator"
    elif verdict == "REVISE":
        return "error_terminal"
    return "code_splitter"


def route_scope_verdict_configure(state: PipelineState) -> str:
    """Configure mode: the solution is user-provided (not generated), so a scope mismatch is a
    HARD STOP — there is nothing to regenerate. PASS runs the solution in the sandbox
    (solution_runner) then review; REVISE halts with a clear message."""
    verdict = state.get("scope_verdict", "PASS")
    return "error_terminal" if verdict == "REVISE" else "solution_runner"


def route_verification_verdict(state: PipelineState) -> str:
    """Route after dual verification: proceed to student simulation or retry test generation."""
    settings = get_settings()
    verdict = state.get("verification_verdict", "PASS")
    attempt = state.get("test_generation_attempt", 1)

    if verdict == "REGEN" and attempt < settings.max_test_retries:
        return "test_case_generator"
    elif verdict == "REGEN":
        return "error_terminal"
    return "student_simulator"


def route_student_sim_verdict(state: PipelineState) -> str:
    """Route after student simulation: proceed, or retry test generation if the sim found
    the test cases don't discriminate correct from incorrect submissions."""
    settings = get_settings()
    verdict = state.get("student_sim_verdict", "PASS")
    attempt = state.get("test_generation_attempt", 1)

    if verdict == "REGEN" and attempt < settings.max_test_retries:
        return "test_case_generator"
    elif verdict == "REGEN":
        return "error_terminal"
    return "output_packager"
