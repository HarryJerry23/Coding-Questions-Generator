from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # LLM
    openrouter_api_key: str = ""
    llm_model: str = "anthropic/claude-haiku-4-5"
    llm_base_url: str = "https://openrouter.ai/api/v1"

    # ChromaDB
    chroma_persist_dir: str = "./chroma_data"

    # Pipeline
    max_solution_retries: int = 3
    max_test_retries: int = 3

    # Multi-agent critic loops (generator -> critic -> reviser, internal to nodes)
    max_solution_critic_rounds: int = 3
    max_use_case_critic_rounds: int = 2
    max_test_critic_rounds: int = 3
    critic_pass_threshold: int = 4  # minimum per-dimension score (1-5) to pass

    # Test-case band (enforced in dual_verifier + clamped in question builder)
    min_test_cases: int = 8
    max_test_cases: int = 15

    # Solution sandbox (real execution of generated code)
    enable_sandbox: bool = True  # graceful no-op pass-through when False
    sandbox_timeout: int = 60  # seconds per solution run

    # URL validation (live HTTP check of question-text resource links)
    validate_urls: bool = True
    url_check_timeout: float = 5.0

    # Paths
    output_dir: str = "./output"
    data_dir: str = "./data/sessions"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    @property
    def chroma_path(self) -> Path:
        return Path(self.chroma_persist_dir)

    @property
    def output_path(self) -> Path:
        return Path(self.output_dir)


_settings_cache: Settings | None = None


def get_settings() -> Settings:
    global _settings_cache
    if _settings_cache is None:
        _settings_cache = Settings()
    return _settings_cache


def clear_settings_cache():
    """Clear cached settings so next call to get_settings() reloads from .env."""
    global _settings_cache
    _settings_cache = None
