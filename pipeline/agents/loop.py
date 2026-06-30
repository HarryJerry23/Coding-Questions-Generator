"""Generic generate -> critique -> revise driver for the multi-agent loops.

Used internally by solution_generator, use_case_generator, and test_case_generator.
The loop is graph-agnostic — it does not touch LangGraph state or edges. Each node
supplies three callbacks and an acceptance predicate; the driver runs them up to
`max_rounds`, tracks the best-scoring artifact, and never raises (a malformed
critic response degrades to a non-passing result so the loop tries again rather
than silently accepting a bad draft).
"""

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class CritiqueResult:
    verdict: str = "REVISE"  # "PASS" | "REVISE"
    scores: dict = field(default_factory=dict)  # {dimension: int 1-5}
    issues: list = field(default_factory=list)  # actionable problems
    raw: dict = field(default_factory=dict)  # full parsed critic JSON + extras (e.g. sandbox)

    def mean_score(self) -> float:
        vals = [v for v in self.scores.values() if isinstance(v, (int, float))]
        return sum(vals) / len(vals) if vals else 0.0


def run_generate_critique_revise(
    *,
    generate_fn: Callable[[], Any],
    critique_fn: Callable[[Any], CritiqueResult],
    revise_fn: Callable[[Any, CritiqueResult], Any],
    max_rounds: int,
    is_acceptable: Callable[[CritiqueResult], bool],
) -> dict:
    """Run the loop and return the best artifact found.

    Returns a dict:
      - final_artifact: the accepted artifact, or the best-scoring one on exhaustion
      - rounds:        how many generate/revise rounds ran (>=1)
      - history:       per-round [{round, verdict, scores, issues}]
      - passed:        whether an acceptable artifact was produced
      - last_critique: the CritiqueResult for final_artifact
    """
    max_rounds = max(1, max_rounds)
    history: list[dict] = []

    artifact = generate_fn()
    critique = critique_fn(artifact)

    best_artifact, best_critique = artifact, critique
    best_score = critique.mean_score()
    best_passed = is_acceptable(critique)

    rounds = 1
    history.append(_record(rounds, critique))

    while not best_passed and rounds < max_rounds:
        rounds += 1
        artifact = revise_fn(artifact, critique)
        critique = critique_fn(artifact)
        history.append(_record(rounds, critique))

        passed = is_acceptable(critique)
        score = critique.mean_score()
        # Prefer an acceptable draft; otherwise keep the highest mean score.
        if (passed and not best_passed) or (passed == best_passed and score > best_score):
            best_artifact, best_critique, best_score, best_passed = (
                artifact,
                critique,
                score,
                passed,
            )

    return {
        "final_artifact": best_artifact,
        "rounds": rounds,
        "history": history,
        "passed": best_passed,
        "last_critique": best_critique,
    }


def _record(round_num: int, critique: CritiqueResult) -> dict:
    return {
        "round": round_num,
        "verdict": critique.verdict,
        "scores": dict(critique.scores),
        "issues": list(critique.issues),
    }
