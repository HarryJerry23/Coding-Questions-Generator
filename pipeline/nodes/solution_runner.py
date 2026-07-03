"""Configure-mode sandbox runner.

In configure mode the user PROVIDES the solution, so `solution_generator` (the only node that runs
the sandbox in generate mode) is skipped — which meant the provided solution was scope-checked but
never actually executed. This node runs it once in the real sandbox and records the same `sandbox_*`
fields `solution_generator` produces, so the solution_review gate and the UI can show a real
execution result. It never raises into the pipeline.
"""

from config.settings import get_settings
from pipeline.agents.sandbox import run_solution
from pipeline.state import PipelineState

# Sandbox failures that are NOT the solution's fault (missing host key/lib or disabled).
_ENV_FAILURE_TYPES = {"MISSING_API_KEY", "IMPORT_ERROR", "SANDBOX_DISABLED"}


def solution_runner_node(state: PipelineState) -> dict:
    """Execute the user-provided solution in the sandbox; expose sandbox_* like solution_generator."""
    settings = get_settings()
    code = state.get("solution_code", "") or ""

    result = run_solution(code, timeout=settings.sandbox_timeout)
    env_failure = result.error_type in _ENV_FAILURE_TYPES

    out = {
        "sandbox_ok": bool(result.ok),
        "sandbox_stdout": (result.stdout or "")[:8000],
        "sandbox_stderr": (result.stderr or "")[:8000],
        "sandbox_exit_code": result.exit_code,
        "sandbox_error_type": result.error_type or "",
        "sandbox_timed_out": bool(result.timed_out),
    }
    # Surface a genuine runtime failure as a non-blocking advisory (env failures are host issues,
    # not the solution's fault, so they stay quiet).
    if not result.ok and not env_failure and result.error_type != "SANDBOX_DISABLED":
        out["errors"] = [
            f"Provided solution failed to run in the sandbox ({result.error_type or 'error'}). "
            "Review the solution before accepting it."
        ]
    return out
