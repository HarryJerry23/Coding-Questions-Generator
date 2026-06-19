"""Pure-Python JSON-backed vector store with TF-IDF similarity search.

Drop-in replacement for ChromaDB that requires no Rust bindings or DLLs.
Data is persisted as JSON files in the configured chroma_persist_dir.
Similarity search uses scikit-learn's TfidfVectorizer (lightweight, pure Python).
"""

import json
import math
import re
import uuid
from collections import Counter
from pathlib import Path
from typing import Optional


class _TfidfIndex:
    """Minimal TF-IDF similarity engine using only stdlib."""

    def __init__(self):
        self._vocab: dict[str, int] = {}
        self._idf: dict[str, float] = {}
        self._doc_vectors: list[dict[str, float]] = []
        self._doc_ids: list[str] = []

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r'[a-z0-9_]+', text.lower())

    def _tf(self, tokens: list[str]) -> dict[str, float]:
        counts = Counter(tokens)
        total = len(tokens) or 1
        return {t: c / total for t, c in counts.items()}

    def build(self, doc_ids: list[str], documents: list[str]):
        """Build the TF-IDF index from scratch."""
        self._doc_ids = list(doc_ids)
        self._doc_vectors = []

        # Tokenize all docs
        all_tokens = []
        for doc in documents:
            all_tokens.append(self._tokenize(doc))

        # Build vocab + IDF
        n_docs = len(documents) or 1
        doc_freq: dict[str, int] = Counter()
        for tokens in all_tokens:
            for t in set(tokens):
                doc_freq[t] += 1

        self._idf = {t: math.log(n_docs / (df + 1)) + 1 for t, df in doc_freq.items()}

        # Build TF-IDF vectors
        for tokens in all_tokens:
            tf = self._tf(tokens)
            vec = {t: tf_val * self._idf.get(t, 1.0) for t, tf_val in tf.items()}
            self._doc_vectors.append(vec)

    def query(self, text: str, n_results: int = 5) -> list[tuple[str, float]]:
        """Return top-N (doc_id, score) pairs by cosine similarity."""
        if not self._doc_vectors:
            return []

        tokens = self._tokenize(text)
        tf = self._tf(tokens)
        q_vec = {t: tf_val * self._idf.get(t, 1.0) for t, tf_val in tf.items()}

        # Cosine similarity
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
        results = []
        for i, d_vec in enumerate(self._doc_vectors):
            dot = sum(q_vec.get(t, 0) * d_vec.get(t, 0) for t in set(q_vec) | set(d_vec))
            d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
            score = dot / (q_norm * d_norm)
            results.append((self._doc_ids[i], score))

        results.sort(key=lambda x: x[1], reverse=True)
        return results[:n_results]


class Collection:
    """A single named collection backed by a JSON file."""

    def __init__(self, name: str, persist_dir: Path):
        self._name = name
        self._path = persist_dir / f"{name}.json"
        self._data: dict = {"ids": [], "documents": [], "metadatas": []}
        self._index = _TfidfIndex()
        self._load()

    def _load(self):
        if self._path.exists():
            self._data = json.loads(self._path.read_text(encoding="utf-8"))
            self._rebuild_index()

    def _save(self):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._data, default=str), encoding="utf-8")

    def _rebuild_index(self):
        self._index.build(self._data["ids"], self._data["documents"])

    def add(self, ids: list[str], documents: list[str], metadatas: list[dict] | None = None):
        """Add documents to the collection."""
        metadatas = metadatas or [{}] * len(ids)
        self._data["ids"].extend(ids)
        self._data["documents"].extend(documents)
        self._data["metadatas"].extend(metadatas)
        self._rebuild_index()
        self._save()

    def get(self, ids: list[str] | None = None, where: dict | None = None, limit: int = 50) -> dict:
        """Get documents by ID or metadata filter."""
        result = {"ids": [], "documents": [], "metadatas": []}

        for i, doc_id in enumerate(self._data["ids"]):
            if ids is not None and doc_id not in ids:
                continue
            if where is not None and not self._match_where(self._data["metadatas"][i], where):
                continue
            result["ids"].append(doc_id)
            result["documents"].append(self._data["documents"][i])
            result["metadatas"].append(self._data["metadatas"][i])
            if len(result["ids"]) >= limit:
                break

        return result

    def query(self, query_texts: list[str], n_results: int = 5, where: dict | None = None) -> dict:
        """Semantic (TF-IDF) search with optional metadata filter."""
        if not query_texts:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        text = query_texts[0]

        # If there's a where filter, pre-filter then search within results
        if where:
            filtered = self.get(where=where, limit=9999)
            if not filtered["ids"]:
                return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

            mini_index = _TfidfIndex()
            mini_index.build(filtered["ids"], filtered["documents"])
            ranked = mini_index.query(text, n_results)
            id_set = {r[0] for r in ranked}

            result_ids, result_docs, result_metas, result_dists = [], [], [], []
            for doc_id, score in ranked:
                idx = filtered["ids"].index(doc_id)
                result_ids.append(doc_id)
                result_docs.append(filtered["documents"][idx])
                result_metas.append(filtered["metadatas"][idx])
                result_dists.append(1.0 - score)

            return {"ids": [result_ids], "documents": [result_docs], "metadatas": [result_metas], "distances": [result_dists]}

        # No filter — search all
        ranked = self._index.query(text, n_results)
        result_ids, result_docs, result_metas, result_dists = [], [], [], []
        for doc_id, score in ranked:
            idx = self._data["ids"].index(doc_id)
            result_ids.append(doc_id)
            result_docs.append(self._data["documents"][idx])
            result_metas.append(self._data["metadatas"][idx])
            result_dists.append(1.0 - score)

        return {"ids": [result_ids], "documents": [result_docs], "metadatas": [result_metas], "distances": [result_dists]}

    def update(self, ids: list[str], metadatas: list[dict] | None = None):
        """Update metadata for existing documents."""
        for doc_id, meta in zip(ids, metadatas or []):
            if doc_id in self._data["ids"]:
                idx = self._data["ids"].index(doc_id)
                self._data["metadatas"][idx] = meta
        self._save()

    def count(self) -> int:
        return len(self._data["ids"])

    def _match_where(self, metadata: dict, where: dict) -> bool:
        """Evaluate a ChromaDB-style where filter against a metadata dict."""
        if "$and" in where:
            return all(self._match_where(metadata, clause) for clause in where["$and"])
        if "$or" in where:
            return any(self._match_where(metadata, clause) for clause in where["$or"])

        for key, condition in where.items():
            if key.startswith("$"):
                continue
            val = metadata.get(key)
            if isinstance(condition, dict):
                for op, cmp_val in condition.items():
                    if op == "$lte" and not (val is not None and val <= cmp_val):
                        return False
                    elif op == "$gte" and not (val is not None and val >= cmp_val):
                        return False
                    elif op == "$lt" and not (val is not None and val < cmp_val):
                        return False
                    elif op == "$gt" and not (val is not None and val > cmp_val):
                        return False
                    elif op == "$ne" and not (val != cmp_val):
                        return False
                    elif op == "$contains" and not (isinstance(val, str) and cmp_val in val):
                        return False
            else:
                if val != condition:
                    return False
        return True
