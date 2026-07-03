"""Pipeline state definition — the TypedDict that flows through all LangGraph nodes."""

from typing import Literal, Optional

from typing_extensions import Annotated, TypedDict
import operator


class ScopeFlag(TypedDict):
    element: str
    verdict: Literal["KEEP", "ALLOW_WITH_NOTE", "REVISE"]
    reason: str


class UseCase(TypedDict):
    title: str
    scenario: str
    target_concept: str
    api_dependency: str
    recommendation: Literal["GOOD", "BAD"]
    recommendation_reason: str


class TestCase(TypedDict):
    id: str
    name: str
    type: str  # always "static_code_check"
    fail_if: str
    condition: str
    must_contain: list[str]
    test_case_enum: str
    weightage: float
    flexibility_note: str


class PipelineState(TypedDict, total=False):
    # --- Inputs ---
    session_id: str
    session_number: int
    session_py_path: str
    reading_material_path: str
    toughness: str  # EASY | MEDIUM | HARD
    run_id: str

    # --- Stage 1: Session Analyser ---
    context_object: dict

    # --- Stage 2: Use Case Generator ---
    use_case_candidates: list[UseCase]
    use_case_critic_scores: dict
    use_case_critic_rounds: int
    use_case_critic_history: list[dict]

    # --- Dev Gate ---
    approved_use_case: Optional[UseCase]
    approved_use_cases: list[UseCase]  # multi-select: all approved use cases
    current_use_case_index: int        # which one we're generating for now
    dev_decision_reason: str
    dev_gate_action: str  # APPROVE | REGENERATE | APPROVE_MODIFIED
    awaiting_dev_gate: bool

    # --- Stage 3: Solution Generator ---
    solution_code: str
    solution_generation_attempt: int
    human_solution_feedback: str  # rejection reason from human review

    # Solution multi-agent loop + sandbox (last run, from the solution loop)
    solution_critic_scores: dict
    solution_critic_rounds: int
    solution_critic_history: list[dict]
    sandbox_ok: bool
    sandbox_stdout: str
    sandbox_stderr: str
    sandbox_exit_code: Optional[int]
    sandbox_error_type: str
    sandbox_timed_out: bool

    # --- Stage 4: Scope Verifier ---
    scope_flags: list[ScopeFlag]
    scope_verdict: str  # PASS | REVISE
    sdk_notes: list[str]

    # --- Stage 5: Code Splitter ---
    boilerplate_code: str
    solution_file: str

    # --- Stage 6: Question Text Generator ---
    question_text_md: str

    # --- Stage 7: Test Case Generator ---
    test_cases: list[TestCase]
    test_generation_attempt: int
    test_critic_scores: dict
    test_critic_rounds: int
    test_critic_history: list[dict]

    # --- Stage 8: Dual Verifier ---
    static_check_result: str  # PASS | FAIL
    llm_judge_result: str  # PASS | FAIL
    verification_verdict: str  # PASS | REGEN
    verification_feedback: str
    evaluation_scores: list[dict]  # per-test-case: {id, name, static_pass, weightage}

    # --- Stage 8.5: Student Simulator (test-case self-validation) ---
    student_variants: list[dict]  # [{variant_type, description, code}]
    student_eval_results: list[dict]  # [{variant_type, expected, passed, total, mismatch, ran, ...}]
    student_sim_verdict: str  # PASS | REGEN
    weak_test: bool  # tests failed to discriminate correct/incorrect submissions
    student_reference_run: dict  # sandbox run of the reference solution {status, error_type, detail}

    # --- Stage 9: Output Packager ---
    question_json: dict
    bundle_zip_path: str
    sheet_row: dict

    # --- Error tracking ---
    errors: Annotated[list[str], operator.add]
