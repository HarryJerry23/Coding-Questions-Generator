"""CLI: run a multi-question project headlessly and aggregate portal artifacts.

Example:
  python -m scripts.project_runner --name demo --resource-id RES1 \
      --question tc-v1:1:data/uploads/tool_calling_v3/session_code.py:data/uploads/tool_calling_v3/reading_material.md:EASY \
      --question wx-v1:2:sample.py:sample.md:MEDIUM
"""

import argparse

from pipeline.project import aggregate_project, new_project, run_question_headless, save_project


def main():
    ap = argparse.ArgumentParser(description="Run a multi-question content project headlessly.")
    ap.add_argument("--name", required=True)
    ap.add_argument("--resource-id", required=True, help="question_set_id used across the bundle")
    ap.add_argument("--zip-title", default="questions")
    ap.add_argument("--tests-download-url", default="")
    ap.add_argument(
        "--question", action="append", required=True,
        help="session_id:session_number:py_path:md_path:toughness (repeatable)",
    )
    args = ap.parse_args()

    project = new_project(args.name, len(args.question))
    save_project(project)

    states = []
    for spec in args.question:
        session_id, num, py, md, toughness = spec.split(":")
        print(f"[project] running question {session_id} ({toughness}) ...", flush=True)
        states.append(run_question_headless(session_id, int(num), py, md, toughness))

    result = aggregate_project(
        states,
        resource_id=args.resource_id,
        zip_title=args.zip_title,
        tests_download_url=args.tests_download_url,
    )
    print("[project] done:", result, flush=True)


if __name__ == "__main__":
    main()
