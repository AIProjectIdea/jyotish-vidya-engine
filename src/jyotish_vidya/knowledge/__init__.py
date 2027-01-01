"""The rule base (rules.toml) and the classical-text corpus the owner adds (corpus.py)."""

from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path

CHECK_LEVELS = ("verse", "chapter", "unchecked", "tradition", "method")
NO_VERSE_LEVELS = {"tradition", "unchecked", "method"}
CHECK_HI = {
    "verse": "श्लोक सत्यापित",
    "chapter": "अध्याय सत्यापित",
    "unchecked": "अभी सत्यापित नहीं",
    "tradition": "परंपरा (शास्त्रीय श्लोक नहीं)",
    "method": "गणना विधि",
}


@lru_cache(maxsize=1)
def rules() -> dict[str, dict]:
    data = tomllib.loads((Path(__file__).parent / "rules.toml").read_text(encoding="utf-8"))
    out = {}
    for r in data["rule"]:
        if r["checked"] not in CHECK_LEVELS:
            raise ValueError(f"{r['id']}: checked must be one of {CHECK_LEVELS}")
        if r["checked"] == "verse":
            for field in ("edition", "page", "proof_url"):
                if not isinstance(r.get(field), str) or not r[field].strip():
                    raise ValueError(f"{r['id']}: missing {field}")
        if r["id"] in out:
            raise ValueError(f"duplicate rule id {r['id']}")
        out[r["id"]] = r
    return out


def citation(rule: dict, lang: str = "hi") -> str:
    level = CHECK_HI[rule["checked"]] if lang == "hi" else rule["checked"]
    return f"{rule['source']}, {rule['locus']} ({level})"
