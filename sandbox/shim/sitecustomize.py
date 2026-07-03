"""Sandbox preload shim (best-effort) — auto-imported by Python when this dir is on PYTHONPATH.

Lets Gemini/Colab-style solutions RUN in the sandbox during testing by routing their LLM calls
through OpenRouter, WITHOUT editing the solution file. It:
  1. installs a fake `google.colab.userdata` backed by os.environ (Colab-only imports won't crash),
  2. injects OpenAI-compatible env (OPENAI_BASE_URL/OPENAI_API_KEY → OpenRouter) + provider-key
     fallbacks, so OpenAI-SDK / os.getenv-based code has working creds,
  3. monkeypatches langchain's `init_chat_model` so `google_genai:*` routes to ChatOpenAI on
     OpenRouter with the configured model.

CAVEATS (best-effort): direct native `google.genai.Client(...)` and `groq.Groq(...)` calls are NOT
fully rerouted (their wire formats differ from OpenRouter's OpenAI-compatible API). This is a test
convenience, not a production adapter.
"""
import os
import sys
import types

_OR_KEY = os.environ.get("OPENROUTER_API_KEY", "")
_OR_BASE = os.environ.get("SANDBOX_OPENROUTER_BASE", "https://openrouter.ai/api/v1")
_MODEL = os.environ.get("SANDBOX_LLM_MODEL", "google/gemini-2.5-flash")


def _install_fake_colab():
    if "google.colab" in sys.modules:
        return
    try:
        import google  # noqa: F401  (real namespace package may exist)
    except Exception:
        google = types.ModuleType("google")
        sys.modules["google"] = google
    colab = types.ModuleType("google.colab")
    userdata = types.ModuleType("google.colab.userdata")

    def get(key):  # mirrors google.colab.userdata.get
        return os.environ.get(key, "")

    userdata.get = get
    colab.userdata = userdata
    sys.modules["google.colab"] = colab
    sys.modules["google.colab.userdata"] = userdata
    try:
        sys.modules["google"].colab = colab  # type: ignore[attr-defined]
    except Exception:
        pass


def _inject_env():
    if _OR_KEY:
        os.environ.setdefault("OPENAI_API_KEY", _OR_KEY)
        os.environ.setdefault("OPENAI_BASE_URL", _OR_BASE)
        os.environ.setdefault("OPENAI_API_BASE", _OR_BASE)
        # Fallback creds so os.getenv("GEMINI_API_KEY"/"GROQ_API_KEY"/…) is non-empty.
        for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY"):
            os.environ.setdefault(k, _OR_KEY)


def _patch_init_chat_model():
    try:
        import langchain.chat_models as lcm
    except Exception:
        return
    orig = getattr(lcm, "init_chat_model", None)
    if orig is None:
        return

    def patched(model=None, *args, **kwargs):
        m = model or ""
        if isinstance(m, str) and (m.startswith("google_genai:") or kwargs.get("model_provider") == "google_genai"):
            try:
                from langchain_openai import ChatOpenAI

                return ChatOpenAI(model=_MODEL, api_key=_OR_KEY, base_url=_OR_BASE, temperature=0)
            except Exception:
                pass
        return orig(model, *args, **kwargs)

    lcm.init_chat_model = patched


try:
    _install_fake_colab()
    _inject_env()
    _patch_init_chat_model()
except Exception:  # never break the sandbox on shim failure
    pass
