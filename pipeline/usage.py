"""Per-run LLM token/cost accounting via a LangChain callback.

A UsageCallback instance is passed to `graph.astream(..., config={"callbacks": [cb]})`; LangChain
propagates it to every `llm.invoke` inside the pipeline nodes (via the active run context), so we
tally tokens for a whole run without touching each node. Cost is estimated from configurable
per-1M-token prices (account-level actual spend comes from OpenRouter's /auth/key).
"""

from typing import Any

from langchain_core.callbacks import BaseCallbackHandler

from config.settings import get_settings


class UsageCallback(BaseCallbackHandler):
    def __init__(self) -> None:
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0
        self.calls = 0

    def on_llm_end(self, response: Any, **kwargs: Any) -> None:  # noqa: ANN401
        self.calls += 1
        # Preferred: OpenAI-style token_usage in llm_output.
        usage = {}
        llm_output = getattr(response, "llm_output", None) or {}
        if isinstance(llm_output, dict):
            usage = llm_output.get("token_usage") or llm_output.get("usage") or {}
        p = usage.get("prompt_tokens")
        c = usage.get("completion_tokens")
        t = usage.get("total_tokens")

        # Fallback: LangChain-normalized usage_metadata on the message.
        if p is None and c is None:
            try:
                gen = response.generations[0][0]
                um = getattr(getattr(gen, "message", None), "usage_metadata", None) or {}
                p = um.get("input_tokens", 0)
                c = um.get("output_tokens", 0)
                t = um.get("total_tokens", (p or 0) + (c or 0))
            except Exception:  # noqa: BLE001
                p = c = t = 0

        p, c = int(p or 0), int(c or 0)
        self.prompt_tokens += p
        self.completion_tokens += c
        self.total_tokens += int(t if t is not None else p + c)

    def summary(self) -> dict:
        s = get_settings()
        cost = (
            self.prompt_tokens / 1_000_000 * s.price_per_1m_input
            + self.completion_tokens / 1_000_000 * s.price_per_1m_output
        )
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "calls": self.calls,
            "cost_usd": round(cost, 6),
        }
