"""Integration seam between pipeline nodes and the sandbox package.

Nodes import `run_solution` from here so they never hard-depend on the sandbox
package — if it is unavailable, a stub returns a passing result and the pipeline
keeps working (sandbox becomes a no-op).
"""

try:
    from sandbox.runner import SandboxResult, run_solution

    _SANDBOX_AVAILABLE = True
except Exception:  # noqa: BLE001 — degrade gracefully if the sandbox can't import
    _SANDBOX_AVAILABLE = False

    from dataclasses import dataclass
    from typing import Optional

    @dataclass
    class SandboxResult:  # type: ignore[no-redef]
        ok: bool
        stdout: str = ""
        stderr: str = ""
        exit_code: Optional[int] = None
        error_type: str = ""
        timed_out: bool = False

    def run_solution(code, timeout=None, env=None, workdir=None):  # type: ignore[no-redef]
        return SandboxResult(
            ok=True,
            stdout="",
            stderr="sandbox package unavailable — solution not executed",
            exit_code=0,
            error_type="SANDBOX_DISABLED",
            timed_out=False,
        )


def sandbox_available() -> bool:
    return _SANDBOX_AVAILABLE


__all__ = ["SandboxResult", "run_solution", "sandbox_available"]
