"""Real-execution sandbox for generated solution code.

SECURITY NOTE: this runs untrusted, LLM-generated Python in a subprocess as the
SAME OS user, on the SAME filesystem, with REAL network access and whatever API
keys are present in the environment. It is NOT a security sandbox — there is no
container, seccomp, or network namespace. The only mitigations implemented here
are a wall-clock timeout, an isolated temporary working directory, and no shell
(argv list, shell=False). If you ever run adversarial input, run the whole
pipeline inside a disposable container/VM.

The runner NEVER raises into the pipeline: every failure path returns a
SandboxResult with ok=False and a classified error_type.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from config.settings import get_settings

# error_type values
TIMEOUT = "TIMEOUT"
IMPORT_ERROR = "IMPORT_ERROR"
MISSING_API_KEY = "MISSING_API_KEY"
RUNTIME_ERROR = "RUNTIME_ERROR"
SANDBOX_DISABLED = "SANDBOX_DISABLED"
INTERNAL = "INTERNAL"

_IMPORT_SIGNATURES = ("ModuleNotFoundError", "ImportError")
_AUTH_SIGNATURES = (
    "AuthenticationError",
    "Invalid API key",
    "API key not found",
    "invalid_api_key",
    "Incorrect API key",
    "401",
    "PermissionDenied",
    "Unauthorized",
)


@dataclass
class SandboxResult:
    ok: bool
    stdout: str = ""
    stderr: str = ""
    exit_code: Optional[int] = None
    error_type: str = ""
    timed_out: bool = False


def _classify_stderr(stderr: str) -> str:
    """Best-effort classification of a non-zero run's stderr."""
    if any(sig in stderr for sig in _IMPORT_SIGNATURES):
        return IMPORT_ERROR
    if any(sig in stderr for sig in _AUTH_SIGNATURES):
        return MISSING_API_KEY
    return RUNTIME_ERROR


def run_solution(
    code: str,
    timeout: Optional[int] = None,
    env: Optional[dict] = None,
    workdir: Optional[str] = None,
) -> SandboxResult:
    """Execute `code` as a standalone script and capture the result.

    Real API keys in the host environment are passed through to the child so the
    solution can hit live LLM APIs. Missing libraries / missing keys surface as a
    classified non-zero exit, never an exception.
    """
    settings = get_settings()
    if not settings.enable_sandbox:
        return SandboxResult(
            ok=True,
            stdout="",
            stderr="sandbox disabled (ENABLE_SANDBOX=false) — solution not executed",
            exit_code=0,
            error_type=SANDBOX_DISABLED,
            timed_out=False,
        )

    if timeout is None:
        timeout = settings.sandbox_timeout

    tmpdir = workdir or tempfile.mkdtemp(prefix="cqg_sandbox_")
    own_tmpdir = workdir is None
    try:
        script_path = os.path.join(tmpdir, "solution.py")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(code)

        child_env = {**os.environ, **(env or {})}
        child_env["PYTHONUNBUFFERED"] = "1"

        # Best-effort: route the solution's LLM calls through OpenRouter for testing by preloading
        # the shim (sandbox/shim/sitecustomize.py auto-imports when its dir is on PYTHONPATH).
        if getattr(settings, "sandbox_route_openrouter", False) and settings.openrouter_api_key:
            shim_dir = str(Path(__file__).parent / "shim")
            existing = child_env.get("PYTHONPATH", "")
            child_env["PYTHONPATH"] = shim_dir + (os.pathsep + existing if existing else "")
            child_env["OPENROUTER_API_KEY"] = settings.openrouter_api_key
            child_env["SANDBOX_OPENROUTER_BASE"] = settings.llm_base_url
            child_env["SANDBOX_LLM_MODEL"] = getattr(settings, "sandbox_llm_model", "google/gemini-2.5-flash")

        try:
            proc = subprocess.run(
                [sys.executable, script_path],
                capture_output=True,
                text=True,
                timeout=timeout,
                env=child_env,
                cwd=tmpdir,
                shell=False,
            )
        except subprocess.TimeoutExpired as e:
            return SandboxResult(
                ok=False,
                stdout=(e.stdout or "") if isinstance(e.stdout, str) else "",
                stderr=((e.stderr or "") if isinstance(e.stderr, str) else "")
                + f"\n[sandbox] killed after {timeout}s timeout",
                exit_code=None,
                error_type=TIMEOUT,
                timed_out=True,
            )

        ok = proc.returncode == 0
        error_type = "" if ok else _classify_stderr(proc.stderr or "")
        return SandboxResult(
            ok=ok,
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
            exit_code=proc.returncode,
            error_type=error_type,
            timed_out=False,
        )
    except Exception as e:  # noqa: BLE001 — sandbox must never raise into the pipeline
        return SandboxResult(
            ok=False,
            stdout="",
            stderr=f"[sandbox] internal error: {e}",
            exit_code=None,
            error_type=INTERNAL,
            timed_out=False,
        )
    finally:
        if own_tmpdir:
            shutil.rmtree(tmpdir, ignore_errors=True)
