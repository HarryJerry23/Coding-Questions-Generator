"""LLM client factory — uses OpenRouter via langchain-openai's ChatOpenAI."""

from pathlib import Path

from langchain_openai import ChatOpenAI

from config.settings import get_settings

_llm_cache: ChatOpenAI | None = None
_llm_strict_cache: ChatOpenAI | None = None
_llm_validation_cache: ChatOpenAI | None = None


def get_llm() -> ChatOpenAI:
    """Get the configured LLM client (OpenRouter-compatible)."""
    global _llm_cache
    if _llm_cache is None:
        settings = get_settings()
        _llm_cache = ChatOpenAI(
            model=settings.llm_model,
            openai_api_key=settings.openrouter_api_key,
            openai_api_base=settings.llm_base_url,
            temperature=0.7,
        )
    return _llm_cache


def get_llm_strict() -> ChatOpenAI:
    """Get LLM with temperature=0 for deterministic tasks (verification, parsing)."""
    global _llm_strict_cache
    if _llm_strict_cache is None:
        settings = get_settings()
        _llm_strict_cache = ChatOpenAI(
            model=settings.llm_model,
            openai_api_key=settings.openrouter_api_key,
            openai_api_base=settings.llm_base_url,
            temperature=0.0,
        )
    return _llm_strict_cache


def get_llm_validation() -> ChatOpenAI:
    """Cheaper 'basic' model (temperature=0) for testing/validation stages — dual-verifier LLM judge
    and student-simulator variant generation. Keeps cost down on high-volume validation calls while
    generation stays on the primary llm_model."""
    global _llm_validation_cache
    if _llm_validation_cache is None:
        settings = get_settings()
        _llm_validation_cache = ChatOpenAI(
            model=settings.validation_llm_model,
            openai_api_key=settings.openrouter_api_key,
            openai_api_base=settings.llm_base_url,
            temperature=0.0,
        )
    return _llm_validation_cache


def clear_llm_cache():
    """Clear cached LLM clients so next call rebuilds with current settings."""
    global _llm_cache, _llm_strict_cache, _llm_validation_cache
    _llm_cache = None
    _llm_strict_cache = None
    _llm_validation_cache = None


def load_prompt(name: str) -> str:
    """Load a prompt template from the prompts/ directory."""
    prompt_path = Path(__file__).parent.parent / "prompts" / f"{name}.md"
    return prompt_path.read_text(encoding="utf-8")


def render_prompt(template: str, **kwargs) -> str:
    """Safe prompt rendering — replaces {key} placeholders without touching other braces."""
    for key, value in kwargs.items():
        template = template.replace("{" + key + "}", str(value))
    return template
