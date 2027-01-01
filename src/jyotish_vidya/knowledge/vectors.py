"""Persistent document vectors. Never cache a user's questions."""

import json
import math
import os
import tempfile
from pathlib import Path

from ..ephemeris import data_dir
from .corpus import digest


def valid(vector, size):
    return (
        isinstance(vector, list)
        and len(vector) == size
        and size > 0
        and all(type(v) in (int, float) and math.isfinite(v) for v in vector)
    )


def _read(path):
    try:
        data = json.loads(path.read_bytes())
        rows = data["vectors"]
        size = data["size"]
        if all(valid(v, size) for v in rows.values()):
            return rows
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return {}
    return {}


def location(model):
    root = Path(os.environ.get("JYOTISH_VECTOR_DIR") or data_dir() / "vectors")
    return root / (digest(model.encode()) + ".json")


def invalidate(model):
    try:
        location(model).unlink(missing_ok=True)
    except OSError:
        return  # A read-only cache must not prevent lexical retrieval.


def build(model, texts, embed):
    path = location(model)
    root = path.parent
    rows = _read(path)
    initial_count = len(rows)
    keys = [digest(t.encode()) for t in texts]
    missing = {k: t for k, t in zip(keys, texts, strict=True) if k not in rows}
    todo = list(missing)
    size = len(next(iter(rows.values()), []))
    for start in range(0, len(todo), 64):
        batch = todo[start : start + 64]
        result = embed([missing[k] for k in batch])
        if not isinstance(result, list) or len(result) != len(batch) or not isinstance(result[0], list):
            break
        size = size or len(result[0])
        if not all(valid(v, size) for v in result):
            invalidate(model)
            return None
        rows.update(zip(batch, result, strict=True))
    if len(rows) > initial_count:
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
            tmp = Path(f.name)
        try:
            tmp.write_text(json.dumps(dict(size=size, vectors=rows)), encoding="utf-8")
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    if len(rows) < initial_count + len(todo):
        return None
    return [rows[k] for k in keys]
