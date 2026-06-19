"""Vector DB client — uses pure-Python JSON store (no ChromaDB/Rust DLLs needed)."""

from functools import lru_cache
from pathlib import Path

from config.settings import get_settings
from db.store import Collection


@lru_cache
def _persist_dir() -> Path:
    settings = get_settings()
    p = settings.chroma_path
    p.mkdir(parents=True, exist_ok=True)
    return p


@lru_cache
def get_curriculum_collection() -> Collection:
    return Collection("curriculum", _persist_dir())


@lru_cache
def get_memory_collection() -> Collection:
    return Collection("generation_memory", _persist_dir())


@lru_cache
def get_quality_collection() -> Collection:
    return Collection("question_quality", _persist_dir())
