"""Classical texts the owner adds, split verse by verse, so answers can quote them.

Only texts whose licence allows it: public domain (for example N. Chidambaram Iyer's 1885
English Brihat Jataka) or an open licence. A modern copyrighted translation is refused.
The corpus lives in the data folder, not in the repository.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..ephemeris import data_dir

ALLOWED_LICENCES = {"public-domain", "cc0", "cc-by", "cc-by-sa", "own-work"}
_CHAPTER = re.compile(r"^\s*(?:chapter|adhyaya|अध्याय)\s*[:.\-]?\s*([0-9IVXLC०-९]+)", re.I)
_VERSE = re.compile(r"(?:^|\n)\s*(?:[॥|]{0,2}\s*)?([0-9०-९]{1,3})\s*[.)॥|]\s+")


def folder() -> Path:
    path = data_dir() / "corpus"
    path.mkdir(parents=True, exist_ok=True)
    return path


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "work"


def split_verses(text: str) -> list[dict]:
    """Chunks of one verse each, with chapter and verse numbers when the text marks them."""
    chunks: list[dict] = []
    chapter = ""
    for block in re.split(r"\n(?=\s*(?:chapter|adhyaya|अध्याय)\b)", text, flags=re.I):
        m = _CHAPTER.match(block)
        if m:
            chapter = m.group(1)
        parts = _VERSE.split(block)
        if len(parts) < 3:
            body = " ".join(block.split())
            if len(body) > 40:
                chunks.append({"chapter": chapter, "verse": "", "text": body[:1500]})
            continue
        for i in range(1, len(parts) - 1, 2):
            body = " ".join(parts[i + 1].split())
            if body:
                chunks.append({"chapter": chapter, "verse": parts[i], "text": body[:1500]})
    return chunks


def add(path: Path, work: str, edition: str, licence: str) -> dict:
    if licence not in ALLOWED_LICENCES:
        raise ValueError(
            f"licence must be one of {sorted(ALLOWED_LICENCES)}: modern translations under "
            "copyright are not added"
        )
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    chunks = split_verses(text)
    if not chunks:
        raise ValueError("no text found")
    name = slug(f"{work} {edition}")
    out = folder() / f"{name}.jsonl"
    with out.open("w", encoding="utf-8") as fh:
        for n, c in enumerate(chunks):
            fh.write(
                json.dumps(
                    {
                        "id": f"{name}:{c['chapter'] or 0}.{c['verse'] or n}",
                        "work": work,
                        "edition": edition,
                        "licence": licence,
                        **c,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    return {"work": work, "edition": edition, "file": str(out), "chunks": len(chunks)}


def load() -> list[dict]:
    items = []
    counts = {}
    for f in sorted(folder().glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                base = item["id"]
                counts[base] = counts.get(base, 0) + 1
                if counts[base] > 1:
                    item["id"] = f"{base}-{counts[base]}"
                items.append(item)
    return items


def listing() -> list[dict]:
    works: dict[str, dict] = {}
    for c in load():
        w = works.setdefault(
            c["work"] + " | " + c["edition"],
            {"work": c["work"], "edition": c["edition"], "licence": c["licence"], "chunks": 0},
        )
        w["chunks"] += 1
    return list(works.values())
