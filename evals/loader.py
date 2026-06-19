"""Load evaluation sets into ChromaDB generation memory for few-shot bootstrapping.

Run this once to seed the Vector DB with reference examples so the pipeline
has quality context from the very first run.

Usage: python -m evals.loader
"""

import json
import uuid
from pathlib import Path

EVALS_DIR = Path(__file__).parent


def load_use_case_evals():
    """Load use case eval set into generation memory."""
    from db.memory import add_decision

    data = json.loads((EVALS_DIR / "use_cases.json").read_text(encoding="utf-8"))
    count = 0

    for item in data:
        decision = "APPROVED" if item["verdict"] == "GOOD" else "REJECTED"
        content = json.dumps({
            "title": item["title"],
            "scenario": item.get("scenario", ""),
            "target_concept": item.get("target_concept", ""),
            "api_dependency": item.get("api_dependency", ""),
        })

        add_decision(
            record_type="use_case_decision",
            session_type=item.get("session_type", "tool_calling"),
            decision=decision,
            reason=item["why"],
            content=content,
            run_id=f"eval_bootstrap_{item['id']}",
            quarantine_check=True,
        )
        count += 1

    return count


def load_scope_check_evals():
    """Load scope check eval set into generation memory."""
    from db.memory import add_decision

    data = json.loads((EVALS_DIR / "scope_checks.json").read_text(encoding="utf-8"))
    count = 0

    for item in data:
        add_decision(
            record_type="scope_flag",
            session_type="tool_calling",
            decision=item["verdict"],
            reason=item["why"],
            content=item["element"],
            run_id=f"eval_bootstrap_{item['id']}",
            quarantine_check=True,
        )
        count += 1

    return count


def load_test_case_evals():
    """Load test case eval set into generation memory."""
    from db.memory import add_decision

    data = json.loads((EVALS_DIR / "test_cases.json").read_text(encoding="utf-8"))
    count = 0

    for item in data:
        decision = "PASS" if item["verdict"] == "GOOD" else "REGEN"
        content = json.dumps(item.get("test_case", {}))

        add_decision(
            record_type="test_pattern",
            session_type="tool_calling",
            decision=decision,
            reason=item["why"],
            content=content,
            run_id=f"eval_bootstrap_{item['id']}",
            quarantine_check=True,
        )
        count += 1

    return count


def load_all():
    """Load all eval sets into generation memory."""
    print("Loading evaluation sets into generation memory...")

    uc = load_use_case_evals()
    print(f"  Use cases: {uc} records")

    sc = load_scope_check_evals()
    print(f"  Scope checks: {sc} records")

    tc = load_test_case_evals()
    print(f"  Test cases: {tc} records")

    total = uc + sc + tc
    print(f"\nTotal: {total} eval records loaded into generation memory.")
    return total


if __name__ == "__main__":
    load_all()
