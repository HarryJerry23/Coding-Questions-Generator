"""CLI entry point for the Coding Question Generator pipeline.

The interactive, human-gated experience now lives in the web app (FastAPI backend + Next.js UI).
This CLI keeps `ingest` and a headless `run` for scripting; `ui` prints how to launch the web app.
"""

import argparse

from rich.console import Console
from rich.table import Table

console = Console()


def cmd_ingest(args):
    """Ingest a session's code and reading material into the local store."""
    from ingestion.loader import ingest_session

    console.print(f"\n[bold]Ingesting session:[/bold] {args.session_id}")
    console.print(f"  Code file: {args.py}")
    console.print(f"  Reading material: {args.md}\n")

    stats = ingest_session(
        session_id=args.session_id,
        session_number=args.session_number,
        py_path=args.py,
        md_path=args.md,
        source_url=getattr(args, "source_url", ""),
    )

    table = Table(title="Ingestion Results")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="green")
    for k, v in stats.items():
        table.add_row(str(k), str(v))
    console.print(table)


def cmd_run(args):
    """Run the pipeline headlessly for one session (auto-approves the human gates).

    For the interactive, human-in-the-loop flow, use the web app (`python main.py ui`).
    """
    from pipeline.project import run_question_headless

    console.print(f"\n[bold]Running pipeline[/bold]  session={args.session_id}  toughness={args.toughness}\n")
    st = run_question_headless(
        session_id=args.session_id,
        session_number=args.session_number,
        py_path=args.py,
        md_path=args.md,
        toughness=args.toughness,
    )

    if st.get("bundle_zip_path"):
        console.print("[bold green]Completed![/bold green]")
        console.print(f"  Output dir: output/{st.get('run_id')}/")
        console.print(f"  Bundle:     {st.get('bundle_zip_path')}")
    else:
        console.print("[red]Pipeline did not produce output (retries exhausted or error).[/red]")
        for e in st.get("errors", []):
            console.print(f"  [red]- {e}[/red]")


def cmd_ui(args=None):
    """Print how to launch the web app (the Streamlit UI has been retired)."""
    console.print("[bold]NxtWave Content Pipeline — web app[/bold]\n")
    console.print("  Backend:  [cyan]uvicorn api.main:app --port 8000[/cyan]")
    console.print("  Frontend: [cyan]cd web && npm install && npm run dev[/cyan]  → http://localhost:3000\n")
    console.print("[dim]The interactive, human-gated flow (dev/solution/test gates, live agent trace,")
    console.print("history, usage) all live in the web app. The Streamlit UI has been retired.[/dim]")


def main():
    parser = argparse.ArgumentParser(description="Coding Question Generator — Agentic Pipeline")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    p_ingest = subparsers.add_parser("ingest", help="Ingest session data into the local store")
    p_ingest.add_argument("--session-id", required=True)
    p_ingest.add_argument("--session-number", type=int, required=True)
    p_ingest.add_argument("--py", required=True, help="Path to session .py file")
    p_ingest.add_argument("--md", required=True, help="Path to reading material .md file")
    p_ingest.add_argument("--source-url", default="")
    p_ingest.set_defaults(func=cmd_ingest)

    p_run = subparsers.add_parser("run", help="Run the pipeline headlessly (auto-approves gates)")
    p_run.add_argument("--session-id", required=True)
    p_run.add_argument("--session-number", type=int, default=1)
    p_run.add_argument("--py", required=True, help="Path to session .py file")
    p_run.add_argument("--md", required=True, help="Path to reading material .md file")
    p_run.add_argument("--toughness", default="MEDIUM", choices=["EASY", "MEDIUM", "HARD"])
    p_run.set_defaults(func=cmd_run)

    p_ui = subparsers.add_parser("ui", help="Show how to launch the web app")
    p_ui.set_defaults(func=cmd_ui)

    p_evals = subparsers.add_parser("load-evals", help="Bootstrap generation memory with eval reference sets")
    p_evals.set_defaults(func=lambda _: __import__("evals.loader", fromlist=["load_all"]).load_all())

    args = parser.parse_args()
    if not args.command:
        cmd_ui()
        console.print("\n[dim]Tip: 'python main.py --help' for CLI commands (ingest, run).[/dim]")
        return
    args.func(args)


if __name__ == "__main__":
    main()
