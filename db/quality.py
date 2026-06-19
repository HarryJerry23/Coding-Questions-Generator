"""CRUD helpers for the Question Quality collection."""

import uuid
from typing import Optional

from db.client import get_quality_collection


def add_quality_record(
    question_id: str,
    session_id: str,
    toughness_target: str,
    pass_rate: float = 0.0,
    avg_test_score: float = 0.0,
    difficulty_flag: str = "UNSET",
    toughness_actual: str = "",
    calibration_note: str = "",
) -> str:
    """Store quality metrics for a generated question."""
    collection = get_quality_collection()
    doc_id = str(uuid.uuid4())
    doc_text = f"Session: {session_id} | Target: {toughness_target} | {calibration_note}"
    collection.add(
        ids=[doc_id],
        documents=[doc_text],
        metadatas=[{
            "question_id": question_id,
            "session_id": session_id,
            "pass_rate": pass_rate,
            "avg_test_score": avg_test_score,
            "difficulty_flag": difficulty_flag,
            "toughness_actual": toughness_actual,
            "toughness_target": toughness_target,
            "calibration_note": calibration_note,
        }],
    )
    return doc_id


def get_calibration_for_session_type(
    session_type: str,
    limit: int = 10,
) -> dict:
    """Retrieve quality calibration data for similar sessions."""
    collection = get_quality_collection()
    return collection.query(
        query_texts=[session_type],
        n_results=limit,
    )


def update_quality_record(
    doc_id: str,
    pass_rate: Optional[float] = None,
    avg_test_score: Optional[float] = None,
    difficulty_flag: Optional[str] = None,
    toughness_actual: Optional[str] = None,
    calibration_note: Optional[str] = None,
) -> None:
    """Update quality metrics after student outcomes are available."""
    collection = get_quality_collection()
    existing = collection.get(ids=[doc_id])
    if not existing["ids"]:
        raise ValueError(f"Quality record {doc_id} not found")

    metadata = existing["metadatas"][0]
    if pass_rate is not None:
        metadata["pass_rate"] = pass_rate
    if avg_test_score is not None:
        metadata["avg_test_score"] = avg_test_score
    if difficulty_flag is not None:
        metadata["difficulty_flag"] = difficulty_flag
    if toughness_actual is not None:
        metadata["toughness_actual"] = toughness_actual
    if calibration_note is not None:
        metadata["calibration_note"] = calibration_note

    collection.update(ids=[doc_id], metadatas=[metadata])


def get_collection_count() -> int:
    """Return total number of records in the quality collection."""
    return get_quality_collection().count()
