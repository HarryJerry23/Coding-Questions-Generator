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


def route_verification_verdict(state: PipelineState) -> str:
    """Route after dual verification: proceed or retry test generation."""
    settings = get_settings()
    verdict = state.get("verification_verdict", "PASS")
    attempt = state.get("test_generation_attempt", 1)

    if verdict == "REGEN" and attempt < settings.max_test_retries:
        return "test_case_generator"
    elif verdict == "REGEN":
        return "error_terminal"
    return "output_packager"
