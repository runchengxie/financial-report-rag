"""Versioned local benchmark caches with explicit embedding provenance."""

import hashlib
import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any

CACHE_SCHEMA = "financial-report-rag.e5-vectors.v2"


def content_fingerprint(texts: list[str]) -> str:
    """Hash ordered, exact inputs with unambiguous boundaries."""
    return hashlib.sha256(
        json.dumps(texts, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def cache_key(identity: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(identity, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def cache_identity(
    *, model: dict[str, Any], provenance: dict[str, Any],
    passages: list[str], queries: list[str], sample: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema": CACHE_SCHEMA,
        "model": model,
        "embedding": provenance,
        "sample": sample,
        "passages_sha256": content_fingerprint(passages),
        "queries_sha256": content_fingerprint(queries),
        "passage_count": len(passages),
        "query_count": len(queries),
    }


def validate_cache(payload: Any, identity: dict[str, Any]) -> tuple[list[list[float]], list[list[float]]]:
    """Reject incompatible or malformed vectors before retrieval can consume them."""
    if identity.get("schema") != CACHE_SCHEMA:
        raise ValueError("Unsupported embedding cache schema")
    if not isinstance(payload, dict) or payload.get("identity") != identity:
        raise ValueError("Embedding cache identity mismatch")
    dimension = None
    groups = []
    for field, count_key in (("vectors", "passage_count"), ("query_vectors", "query_count")):
        vectors = payload.get(field)
        if not isinstance(vectors, list) or len(vectors) != identity[count_key]:
            raise ValueError("Embedding cache cardinality mismatch")
        for vector in vectors:
            if not isinstance(vector, list) or not vector:
                raise ValueError("Embedding cache vector must be nonempty")
            if dimension is None:
                dimension = len(vector)
            if len(vector) != dimension:
                raise ValueError("Embedding cache dimensions mismatch")
            if any(isinstance(x, bool) or not isinstance(x, (int, float))
                   or not math.isfinite(x) for x in vector):
                raise ValueError("Embedding cache contains invalid numeric values")
            if not any(x != 0 for x in vector):
                raise ValueError("Embedding cache contains zero vector")
        groups.append(vectors)
    return groups[0], groups[1]


def write_cache(path: Path, payload: dict[str, Any], identity: dict[str, Any]) -> None:
    """Validate and atomically publish a task-owned cache without partial JSON."""
    validate_cache(payload, identity)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=f".{path.name}.", delete=False) as target:
            temporary = Path(target.name)
            json.dump(payload, target, ensure_ascii=False, allow_nan=False)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
