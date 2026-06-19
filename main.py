"""CLI entry point for the Coding Question Generator pipeline."""

import argparse
import json
import sys
import uuid

from rich.console import Console
from rich.table import Table

console = Console()


def cmd_ingest(args):
    """Ingest a session's code and reading material into ChromaDB."""
    from ingestion.loader import ingest_session

    console.print(f"\n[bold]Ingesting session:[/bold] {args.session_id}")
    console.print(f"  Session number: {args.session_number}")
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
    table.add_row("Session code chunks", str(stats["session_code_chunks"]))
    table.add_row("Reading material chunks", str(stats["reading_material_chunks"]))
    table.add_row("Total ingested", str(stats["total"]))
    table.add_row("Collection total", str(stats["collection_total"]))
    console.print(table)


def cmd_run(args):
    """Run the full pipeline for a session."""
    import time
    import webbrowser
    import subprocess
    import os
    from pathlib import Path

    from pipeline.graph import build_graph
    from db.curriculum import query_by_session

    run_id = str(uuid.uuid4())[:8]
    session_id = args.session_id

    console.print(f"\n[bold]Running pipeline[/bold]")
    console.print(f"  Session: {session_id}")
    console.print(f"  Toughness: {args.toughness}")
    console.print(f"  Run ID: {run_id}\n")

    # Check if session data has been ingested
    curriculum = query_by_session(session_id)
    if not curriculum or not curriculum.get("ids"):
        console.print("[red]Session not found in curriculum DB. Run 'ingest' first.[/red]")
        sys.exit(1)

    # Find session files
    py_path = args.py if hasattr(args, "py") and args.py else ""
    md_path = args.md if hasattr(args, "md") and args.md else ""

    if not py_path or not md_path:
        console.print("[red]Session .py and .md paths are required. Use --py and --md flags.[/red]")
        sys.exit(1)

    # Build initial state
    initial_state = {
        "session_id": session_id,
        "session_number": getattr(args, "session_number", 1),
        "session_py_path": py_path,
        "reading_material_path": md_path,
        "toughness": args.toughness,
        "run_id": run_id,
        "solution_generation_attempt": 0,
        "test_generation_attempt": 0,
        "errors": [],
    }

    config = {"configurable": {"thread_id": run_id}}

    # Build graph with dev gate interrupt
    graph, checkpointer = build_graph(with_interrupt=True)

    # Run stages 1-2 (will pause at dev gate)
    console.print("[cyan]Running Stage 1 (Session Analyser) + Stage 2 (Use Case Generator)...[/cyan]")
    result = graph.invoke(initial_state, config)

    # Save state for Streamlit to read
    gate_state_path = Path("output/.gate_state.json")
    gate_state_path.parent.mkdir(parents=True, exist_ok=True)
    response_path = Path("output/.gate_response.json")

    # Serialize the state for Streamlit
    import copy
    gate_data = {
        "session_id": session_id,
        "toughness": args.toughness,
        "run_id": run_id,
        "context_object": result.get("context_object", {}),
        "use_case_candidates": result.get("use_case_candidates", []),
    }
    gate_state_path.write_text(json.dumps(gate_data, indent=2, default=str), encoding="utf-8")

    # Remove old response file
    if response_path.exists():
        response_path.unlink()

    # Launch Streamlit
    console.print("\n[bold yellow]Pipeline paused at Dev Gate.[/bold yellow]")
    console.print("[bold]Launching Streamlit for use case approval...[/bold]\n")

    ui_path = os.path.join(os.path.dirname(__file__), "ui", "dev_gate.py")
    streamlit_proc = subprocess.Popen(
        ["streamlit", "run", ui_path, "--server.headless", "true"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(2)
    webbrowser.open("http://localhost:8501")

    # Wait for developer approval
    console.print("[dim]Waiting for approval in Streamlit UI... (Ctrl+C to cancel)[/dim]")
    try:
        while not response_path.exists():
            time.sleep(1)
    except KeyboardInterrupt:
        console.print("\n[red]Pipeline cancelled by user.[/red]")
        streamlit_proc.terminate()
        sys.exit(1)

    # Read developer response
    dev_response = json.loads(response_path.read_text(encoding="utf-8"))
    console.print(f"\n[green]Developer response: {dev_response.get('dev_gate_action')}[/green]")

    if dev_response.get("dev_gate_action") == "REGENERATE":
        console.print("[yellow]Regeneration requested. Re-run the pipeline.[/yellow]")
        streamlit_proc.terminate()
        # Clean up
        gate_state_path.unlink(missing_ok=True)
        response_path.unlink(missing_ok=True)
        return

    # Update graph state with developer's decision
    graph.update_state(config, {
        "approved_use_case": dev_response.get("approved_use_case"),
        "dev_gate_action": dev_response.get("dev_gate_action", "APPROVE"),
        "dev_decision_reason": dev_response.get("dev_decision_reason", ""),
    })

    # Resume pipeline (stages 3-9)
    console.print("\n[cyan]Resuming pipeline: Stages 3-9...[/cyan]")
    final_result = graph.invoke(None, config)

    # Terminate Streamlit
    streamlit_proc.terminate()

    # Clean up gate files
    gate_state_path.unlink(missing_ok=True)
    response_path.unlink(missing_ok=True)

    # Display results
    errors = final_result.get("errors", [])
    if errors:
        console.print("\n[red]Pipeline completed with errors:[/red]")
        for e in errors:
            console.print(f"  [red]- {e}[/red]")
    else:
        console.print("\n[bold green]Pipeline completed successfully![/bold green]")

    bundle_path = final_result.get("bundle_zip_path", "")
    if bundle_path:
        console.print(f"\n[bold]Output artifacts:[/bold]")
        console.print(f"  Bundle ZIP: {bundle_path}")
        console.print(f"  Output dir: output/{run_id}/")

        table = Table(title="Generated Files")
        table.add_column("File", style="cyan")
        table.add_column("Description")
        table.add_row("input_questions.json", "Portal question payload")
        table.add_row("*_output.zip", "Portal-ready bundle")
        table.add_row("sheet_row.json", "Google Sheets row data")
        table.add_row("question_text.md", "Question text for review")
        table.add_row("solution.py", "Complete solution")
        table.add_row("boilerplate.py", "Student scaffold")
        table.add_row("test_cases.json", "Test case definitions")
        console.print(table)


def cmd_ui(args):
    """Launch the full Streamlit UI (default entry point)."""
    import subprocess
    import os

    ui_path = os.path.join(os.path.dirname(__file__), "ui", "app.py")
    console.print(f"[bold]Launching Streamlit UI...[/bold]")
    subprocess.run(["streamlit", "run", ui_path])


def main():
    parser = argparse.ArgumentParser(
        description="Coding Question Generator — Agentic Pipeline",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # --- ingest ---
    p_ingest = subparsers.add_parser("ingest", help="Ingest session data into ChromaDB")
    p_ingest.add_argument("--session-id", required=True, help="Session identifier (e.g. tool-calling-groq-v1)")
    p_ingest.add_argument("--session-number", type=int, required=True, help="Ordinal position in course")
    p_ingest.add_argument("--py", required=True, help="Path to session .py file")
    p_ingest.add_argument("--md", required=True, help="Path to reading material .md file")
    p_ingest.add_argument("--source-url", default="", help="Optional source URL for traceability")
    p_ingest.set_defaults(func=cmd_ingest)

    # --- run ---
    p_run = subparsers.add_parser("run", help="Run the question generation pipeline")
    p_run.add_argument("--session-id", required=True, help="Session to generate question for")
    p_run.add_argument("--session-number", type=int, default=1, help="Session ordinal position in course")
    p_run.add_argument("--py", required=True, help="Path to session .py file")
    p_run.add_argument("--md", required=True, help="Path to reading material .md file")
    p_run.add_argument("--toughness", default="MEDIUM", choices=["EASY", "MEDIUM", "HARD"])
    p_run.set_defaults(func=cmd_run)

    # --- ui ---
    p_ui = subparsers.add_parser("ui", help="Launch Streamlit dev gate UI")
    p_ui.set_defaults(func=cmd_ui)

    # --- load-evals ---
    p_evals = subparsers.add_parser("load-evals", help="Bootstrap generation memory with eval reference sets")
    p_evals.set_defaults(func=lambda _: __import__("evals.loader", fromlist=["load_all"]).load_all())

    args = parser.parse_args()
    if not args.command:
        # Default: launch the Streamlit UI
        import subprocess
        import os

        ui_path = os.path.join(os.path.dirname(__file__), "ui", "app.py")
        console.print("[bold]Launching Streamlit UI...[/bold]")
        console.print("[dim]Tip: Use 'python main.py --help' for CLI commands[/dim]")
        subprocess.run(["streamlit", "run", ui_path])
        return

    args.func(args)


if __name__ == "__main__":
    main()
