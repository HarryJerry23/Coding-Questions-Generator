"""Stage 1: Session Analyser — extracts structured context from session code + reading material."""

import json
from pathlib import Path

from langchain_core.messages import HumanMessage

from config.llm import get_llm, load_prompt, render_prompt
from db.curriculum import query_by_session
from pipeline.state import PipelineState


def session_analyser_node(state: PipelineState) -> dict:
    """Analyse session code and reading material to produce a context object.

    Reads the session .py and .md files, queries curriculum DB for additional
    context, then uses the LLM to extract a structured context object.
    """
    session_code = Path(state["session_py_path"]).read_text(encoding="utf-8")
    reading_material = Path(state["reading_material_path"]).read_text(encoding="utf-8")

    # Query curriculum DB for any existing context on this session
    curriculum_results = query_by_session(state["session_id"])
    curriculum_context = ""
    if curriculum_results and curriculum_results.get("documents"):
        curriculum_context = "\n---\n".join(curriculum_results["documents"][:5])

    # Build prompt
    prompt_template = load_prompt("session_analyser")
    prompt = render_prompt(
        prompt_template,
        session_code=session_code,
        reading_material=reading_material,
        curriculum_context=curriculum_context or "No prior curriculum context available.",
    )

    llm = get_llm()
    response = llm.invoke([HumanMessage(content=prompt)])

    # Parse the JSON response
    response_text = response.content.strip()
    # Strip markdown code fences if present
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        # Remove first and last lines (```json and ```)
        lines = [l for l in lines if not l.strip().startswith("```")]
        response_text = "\n".join(lines)

    try:
        context_object = json.loads(response_text)
    except json.JSONDecodeError:
        # If JSON parsing fails, return a minimal context from AST analysis
        from ingestion.session_code import parse_session_code
        analysis = parse_session_code(session_code)
        context_object = {
            "libraries": analysis.all_library_names,
            "from_imports": analysis.from_imports,
            "functions_defined": [
                {"name": f.name, "args": f.args, "description": f.docstring}
                for f in analysis.functions
            ],
            "global_variables": analysis.global_variables,
            "api_patterns": analysis.api_patterns,
            "taught_concepts": [],
            "taught_builtins": [],
            "out_of_scope": [],
            "session_summary": "Auto-extracted from AST (LLM parsing failed)",
            "coding_style_notes": "",
            "_parse_error": "LLM response was not valid JSON; fell back to AST analysis",
        }

    return {"context_object": context_object}
