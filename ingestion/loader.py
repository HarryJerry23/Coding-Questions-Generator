"""Ingest session data and reference materials into the Vector DB."""

from pathlib import Path

from db.curriculum import add_chunk, get_collection_count
from db.memory import add_decision, get_collection_count as memory_count, query_similar_decisions
from ingestion.reading_material import chunk_markdown
from ingestion.session_code import parse_session_code

REFERENCE_DIR = Path(__file__).parent.parent / "data" / "reference"


def ingest_session(
    session_id: str,
    session_number: int,
    py_path: str,
    md_path: str,
    source_url: str = "",
) -> dict:
    """Ingest a session's .py file and reading material into ChromaDB.

    Returns a summary dict with counts of ingested chunks.
    """
    py_file = Path(py_path)
    md_file = Path(md_path)

    if not py_file.exists():
        raise FileNotFoundError(f"Session code file not found: {py_path}")
    if not md_file.exists():
        raise FileNotFoundError(f"Reading material file not found: {md_path}")

    stats = {"session_code_chunks": 0, "reading_material_chunks": 0}

    # --- Ingest session code ---
    code = py_file.read_text(encoding="utf-8")
    analysis = parse_session_code(code)

    # Store full code as one chunk
    add_chunk(
        session_id=session_id,
        session_number=session_number,
        content_type="session_code",
        text=code,
        concept_tags=analysis.concept_tags,
        source_url=source_url or str(py_file),
    )
    stats["session_code_chunks"] += 1

    # Store a structured summary as a concept note
    summary_parts = [
        f"Session: {session_id}",
        f"Libraries: {', '.join(analysis.all_library_names)}",
        f"Functions: {', '.join(f.name for f in analysis.functions)}",
        f"Global variables: {', '.join(analysis.global_variables)}",
        f"Patterns: {', '.join(analysis.api_patterns)}",
    ]
    add_chunk(
        session_id=session_id,
        session_number=session_number,
        content_type="concept_note",
        text="\n".join(summary_parts),
        concept_tags=analysis.concept_tags,
        source_url=source_url or str(py_file),
    )
    stats["session_code_chunks"] += 1

    # --- Ingest reading material ---
    md_content = md_file.read_text(encoding="utf-8")
    chunks = chunk_markdown(md_content)

    for chunk in chunks:
        add_chunk(
            session_id=session_id,
            session_number=session_number,
            content_type="reading_material",
            text=chunk.text,
            concept_tags=chunk.concept_tags,
            source_url=source_url or str(md_file),
        )
        stats["reading_material_chunks"] += 1

    stats["total"] = stats["session_code_chunks"] + stats["reading_material_chunks"]
    stats["collection_total"] = get_collection_count()

    return stats


def ingest_reference_data() -> dict:
    """Bulk ingest reference data from the completed LLM Applications course.

    Loads:
    - QuestionText.md → 14 reference questions into generation memory
    - ReadingMaterial.md → curriculum chunks for full course context
    """
    stats = {"questions": 0, "reading_chunks": 0}

    # Check idempotency — skip if already loaded
    existing = query_similar_decisions(
        query_text="reference question",
        record_type="reference_question_text",
        limit=1,
    )
    if existing and existing.get("ids") and existing["ids"][0]:
        return {"skipped": True, "reason": "Reference data already loaded"}

    # --- Ingest reference question texts ---
    qt_path = REFERENCE_DIR / "QuestionText.md"
    if qt_path.exists():
        content = qt_path.read_text(encoding="utf-8")
        # Split on --- separators (each question is separated by ---)
        blocks = content.split("\n---\n")
        for block in blocks:
            block = block.strip()
            if not block or len(block) < 50:
                continue
            # Extract title from first line
            first_line = block.split("\n", 1)[0].replace("#", "").strip()
            add_decision(
                record_type="reference_question_text",
                session_type="reference",
                decision="APPROVED",
                reason=f"Reference question: {first_line}",
                content=block,
                run_id="reference_bootstrap",
                quarantine_check=True,
            )
            stats["questions"] += 1

    # --- Ingest reference reading material ---
    rm_path = REFERENCE_DIR / "ReadingMaterial.md"
    if rm_path.exists():
        content = rm_path.read_text(encoding="utf-8")
        chunks = chunk_markdown(content)
        for chunk in chunks:
            add_chunk(
                session_id="reference",
                session_number=0,
                content_type="reading_material",
                text=chunk.text,
                concept_tags=chunk.concept_tags,
                source_url=str(rm_path),
            )
            stats["reading_chunks"] += 1

    stats["total"] = stats["questions"] + stats["reading_chunks"]
    return stats
