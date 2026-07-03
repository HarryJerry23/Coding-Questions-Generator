"""LangGraph graph definition — 9-stage pipeline with 3 human review gates."""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from pipeline.state import PipelineState
from pipeline.edges import (
    route_scope_verdict,
    route_scope_verdict_configure,
    route_verification_verdict,
    route_student_sim_verdict,
)
from pipeline.nodes.session_analyser import session_analyser_node
from pipeline.nodes.use_case_generator import use_case_generator_node
from pipeline.nodes.dev_gate import dev_gate_node
from pipeline.nodes.solution_generator import solution_generator_node
from pipeline.nodes.scope_verifier import scope_verifier_node
from pipeline.nodes.code_splitter import code_splitter_node
from pipeline.nodes.question_text_generator import question_text_generator_node
from pipeline.nodes.test_case_generator import test_case_generator_node
from pipeline.nodes.dual_verifier import dual_verifier_node
from pipeline.nodes.student_simulator import student_simulator_node
from pipeline.nodes.solution_runner import solution_runner_node
from pipeline.nodes.output_packager import output_packager_node


def _error_terminal_node(state: PipelineState) -> dict:
    if state.get("scope_verdict") == "REVISE":
        flags = [
            f"{f.get('element')} ({f.get('reason')})"
            for f in state.get("scope_flags", [])
            if f.get("verdict") == "REVISE"
        ]
        detail = "; ".join(flags[:5]) or "out-of-scope elements found"
        return {"errors": [f"Solution does not match the session scope — {detail}"]}
    return {"errors": ["Pipeline terminated: maximum retries exceeded."]}


def _solution_review_node(state: PipelineState) -> dict:
    """Pass-through node — graph interrupts BEFORE this for human review of solution."""
    return {}


def _test_review_node(state: PipelineState) -> dict:
    """Pass-through node — graph interrupts BEFORE this for human review of test cases."""
    return {}


def build_graph(with_interrupt: bool = True) -> tuple:
    """Build and compile the pipeline graph.

    When with_interrupt=True, the graph pauses at 3 human gates:
    1. dev_gate — approve use case candidates
    2. solution_review — review generated solution after scope verification
    3. test_review — review test cases after dual verification
    """
    builder = StateGraph(PipelineState)

    # Add all nodes
    builder.add_node("session_analyser", session_analyser_node)
    builder.add_node("use_case_generator", use_case_generator_node)
    builder.add_node("dev_gate", dev_gate_node)
    builder.add_node("solution_generator", solution_generator_node)
    builder.add_node("scope_verifier", scope_verifier_node)
    builder.add_node("solution_review", _solution_review_node)
    builder.add_node("code_splitter", code_splitter_node)
    builder.add_node("question_text_generator", question_text_generator_node)
    builder.add_node("test_case_generator", test_case_generator_node)
    builder.add_node("dual_verifier", dual_verifier_node)
    builder.add_node("student_simulator", student_simulator_node)
    builder.add_node("test_review", _test_review_node)
    builder.add_node("output_packager", output_packager_node)
    builder.add_node("error_terminal", _error_terminal_node)

    # Entry
    builder.set_entry_point("session_analyser")

    # Stage 1 → 2 → Dev Gate
    builder.add_edge("session_analyser", "use_case_generator")
    builder.add_edge("use_case_generator", "dev_gate")
    builder.add_edge("dev_gate", "solution_generator")

    # Solution Generator → Scope Verifier
    builder.add_edge("solution_generator", "scope_verifier")

    # Scope Verifier → conditional: solution_review (PASS) or retry (REVISE)
    builder.add_conditional_edges("scope_verifier", route_scope_verdict, {
        "solution_generator": "solution_generator",
        "code_splitter": "solution_review",  # interrupt before solution_review
        "error_terminal": "error_terminal",
    })

    # Solution Review → Code Splitter (after human approves)
    builder.add_edge("solution_review", "code_splitter")

    # Code Splitter → Q-Text → Test Cases
    builder.add_edge("code_splitter", "question_text_generator")
    builder.add_edge("question_text_generator", "test_case_generator")

    # Test Cases → Dual Verifier
    builder.add_edge("test_case_generator", "dual_verifier")

    # Dual Verifier → conditional: student_simulator (PASS) or retry (REGEN)
    builder.add_conditional_edges("dual_verifier", route_verification_verdict, {
        "test_case_generator": "test_case_generator",
        "student_simulator": "student_simulator",
        "error_terminal": "error_terminal",
    })

    # Student Simulator → conditional: test_review (PASS) or retry test generation (REGEN)
    builder.add_conditional_edges("student_simulator", route_student_sim_verdict, {
        "test_case_generator": "test_case_generator",
        "output_packager": "test_review",  # interrupt before test_review
        "error_terminal": "error_terminal",
    })

    # Test Review → Output Packager (after human approves)
    builder.add_edge("test_review", "output_packager")

    # Terminals
    builder.add_edge("output_packager", END)
    builder.add_edge("error_terminal", END)

    # Compile
    checkpointer = MemorySaver()
    interrupt = ["dev_gate", "solution_review", "test_review"] if with_interrupt else None
    graph = builder.compile(
        checkpointer=checkpointer,
        interrupt_before=interrupt,
    )

    return graph, checkpointer


def build_configure_graph(with_interrupt: bool = True) -> tuple:
    """Graph for "configure an existing question": the user provides the solution + reading material,
    so use-case + solution GENERATION are skipped. Runs downstream only, reusing the same nodes:

      session_analyser → scope_verifier → [solution_review] → code_splitter → question_text_generator
      → test_case_generator → dual_verifier → student_simulator → [test_review] → output_packager

    Scope mismatch is a HARD STOP (the provided solution is never auto-rewritten). The caller must
    seed initial state with `solution_code` = the provided solution.
    """
    builder = StateGraph(PipelineState)

    builder.add_node("session_analyser", session_analyser_node)
    builder.add_node("scope_verifier", scope_verifier_node)
    builder.add_node("solution_runner", solution_runner_node)
    builder.add_node("solution_review", _solution_review_node)
    builder.add_node("code_splitter", code_splitter_node)
    builder.add_node("question_text_generator", question_text_generator_node)
    builder.add_node("test_case_generator", test_case_generator_node)
    builder.add_node("dual_verifier", dual_verifier_node)
    builder.add_node("student_simulator", student_simulator_node)
    builder.add_node("test_review", _test_review_node)
    builder.add_node("output_packager", output_packager_node)
    builder.add_node("error_terminal", _error_terminal_node)

    builder.set_entry_point("session_analyser")
    # Skip use-case + solution generation; validate the provided solution directly.
    builder.add_edge("session_analyser", "scope_verifier")
    # PASS → run the provided solution in the sandbox, THEN interrupt for human review.
    builder.add_conditional_edges("scope_verifier", route_scope_verdict_configure, {
        "solution_runner": "solution_runner",
        "error_terminal": "error_terminal",
    })
    builder.add_edge("solution_runner", "solution_review")  # interrupt before solution_review
    builder.add_edge("solution_review", "code_splitter")
    builder.add_edge("code_splitter", "question_text_generator")
    builder.add_edge("question_text_generator", "test_case_generator")
    builder.add_edge("test_case_generator", "dual_verifier")
    builder.add_conditional_edges("dual_verifier", route_verification_verdict, {
        "test_case_generator": "test_case_generator",
        "student_simulator": "student_simulator",
        "error_terminal": "error_terminal",
    })
    builder.add_conditional_edges("student_simulator", route_student_sim_verdict, {
        "test_case_generator": "test_case_generator",
        "output_packager": "test_review",  # interrupt before test_review
        "error_terminal": "error_terminal",
    })
    builder.add_edge("test_review", "output_packager")
    builder.add_edge("output_packager", END)
    builder.add_edge("error_terminal", END)

    checkpointer = MemorySaver()
    interrupt = ["solution_review", "test_review"] if with_interrupt else None
    graph = builder.compile(checkpointer=checkpointer, interrupt_before=interrupt)
    return graph, checkpointer
