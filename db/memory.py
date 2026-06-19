"""CRUD helpers for the Generation Memory collection."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from db.client import get_memory_collection


def add_decision(
    record_type: str,
    session_type: str,
    decision: str,
    reason: str,
    content: str,
    run_id: str,
    quarantine_check: bool = True,
) -> str:
    """Store a generation decision (use case approval, scope flag, test pattern, etc.)."""
    collection = get_memory_collection()
    doc_id = str(uuid.uuid4())
    collection.add(
        ids=[doc_id],
        documents=[f"{reason}\n\n{content}"],
        metadatas=[{
            "record_type": record_type,
            "session_type": session_type,
            "decision": decision,
            "reason": reason,
            "run_id": run_id,
            "quarantine_check": quarantine_check,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }],
    )
    return doc_id


def query_similar_decisions(
    query_text: str,
    record_type: Optional[str] = None,
    session_type: Optional[str] = None,
    decision: Optional[str] = None,
    limit: int = 5,
) -> dict:
    """Find similar past decisions via semantic search with optional metadata filters."""
    collection = get_memory_collection()
    where_clauses = []
    if record_type:
        where_clauses.append({"record_type": record_type})
    if session_type:
        where_clauses.append({"session_type": session_type})
    if decision:
        where_clauses.append({"decision": decision})

    where = None
    if len(where_clauses) == 1:
        where = where_clauses[0]
    elif len(where_clauses) > 1:
        where = {"$and": where_clauses}

    return collection.query(
        query_texts=[query_text],
        n_results=limit,
        where=where,
    )


def get_decisions_by_run(run_id: str) -> dict:
    """Get all decisions from a specific pipeline run."""
    collection = get_memory_collection()
    return collection.get(where={"run_id": run_id})


def get_collection_count() -> int:
    """Return total number of records in the generation memory collection."""
    return get_memory_collection().count()
