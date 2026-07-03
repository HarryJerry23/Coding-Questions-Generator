from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # LLM
    openrouter_api_key: str = ""
    llm_model: str = "anthropic/claude-haiku-4-5"
    llm_base_url: str = "https://openrouter.ai/api/v1"
    # Cheaper "basic" model for testing/validation stages (dual-verifier judge, student simulator).
    # Generation stays on llm_model; this trims cost on the high-volume validation calls.
    validation_llm_model: str = "google/gemini-2.5-flash"

    # ChromaDB
    chroma_persist_dir: str = "./chroma_data"

    # Pipeline
    max_solution_retries: int = 3
    max_test_retries: int = 3

    # Cost guard: max full runs (initial + reruns) allowed per question. Each run drives the whole
    # graph and costs tokens; this caps repeated re-triggering from the UI. 0 or negative = unlimited.
    max_runs_per_question: int = 5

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
    # Route the sandboxed solution's LLM calls through OpenRouter for testing (best-effort shim):
    # fakes google.colab, injects OpenAI-compatible env, reroutes langchain init_chat_model.
    sandbox_route_openrouter: bool = True
    sandbox_llm_model: str = "google/gemini-2.5-flash"

    # URL validation (live HTTP check of question-text resource links)
    validate_urls: bool = True
    url_check_timeout: float = 5.0

    # Student-simulator auto-evaluation (validates test cases via simulated submissions)
    enable_student_sim: bool = True
    student_variant_count: int = 5  # number of student variants to simulate
    # Weak-test gating: block (force test REGEN) when an unchanged PREFILLED_ONLY submission passes
    # more than this fraction of tests (tests don't detect that no work was done).
    max_prefilled_pass_fraction: float = 0.34
    # Block when a WRONG_APPROACH (or other should-fail) variant passes ALL tests.
    block_on_wrong_approach_pass: bool = True
    # Real execution: actually run the reference solution + key variants in the sandbox (cheap model)
    # to get a runtime signal beyond static string-matching. Cost guard: cap how many variants run.
    execute_variants: bool = True
    execute_variants_max: int = 3  # 0 disables variant execution

    # Cost estimation (USD per 1M tokens) — defaults for Claude Haiku 4.5; override in .env.
    # Per-run cost is an ESTIMATE from token counts; account-level spend comes from OpenRouter.
    price_per_1m_input: float = 1.0
    price_per_1m_output: float = 5.0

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
