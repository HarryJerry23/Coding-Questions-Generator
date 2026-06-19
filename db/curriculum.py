"""CRUD helpers for the Curriculum collection."""

import uuid
from typing import Optional

from db.client import get_curriculum_collection


def add_chunk(
    session_id: str,
    session_number: int,
    content_type: str,
    text: str,
    concept_tags: list[str],
    source_url: str = "",
) -> str:
    """Add a curriculum chunk (reading material section, session code, etc.)."""
    collection = get_curriculum_collection()
    doc_id = str(uuid.uuid4())
    collection.add(
        ids=[doc_id],
        documents=[text],
        metadatas=[{
            "session_id": session_id,
            "session_number": session_number,
            "content_type": content_type,
            "concept_tags": ",".join(concept_tags),
            "source_url": source_url,
        }],
    )
    return doc_id


def query_by_session(session_id: str, limit: int = 50) -> dict:
    """Get all chunks for a specific session."""
    collection = get_curriculum_collection()
    return collection.get(
        where={"session_id": session_id},
        limit=limit,
    )


def query_by_session_number_range(
    max_session_number: int,
    content_type: Optional[str] = None,
    limit: int = 50,
) -> dict:
    """Get chunks from sessions up to a given number (curriculum awareness)."""
    collection = get_curriculum_collection()
    where = {"session_number": {"$lte": max_session_number}}
    if content_type:
        where = {"$and": [where, {"content_type": content_type}]}
    return collection.get(where=where, limit=limit)


def query_semantic(query_text: str, session_id: Optional[str] = None, limit: int = 5) -> dict:
    """Semantic search across curriculum chunks."""
    collection = get_curriculum_collection()
    where = {"session_id": session_id} if session_id else None
    return collection.query(
        query_texts=[query_text],
        n_results=limit,
        where=where,
    )


def query_by_concept(concept_tag: str, limit: int = 20) -> dict:
    """Find chunks tagged with a specific concept."""
    collection = get_curriculum_collection()
    return collection.get(
        where={"concept_tags": {"$contains": concept_tag}},
        limit=limit,
    )


def get_collection_count() -> int:
    """Return total number of documents in the curriculum collection."""
    return get_curriculum_collection().count()
