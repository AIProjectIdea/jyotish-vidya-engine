"""Classical texts the owner adds, split verse by verse, so answers can quote them.

Only texts whose licence allows it: public domain (for example N. Chidambaram Iyer's 1885
English Brihat Jataka) or an open licence. A modern copyrighted translation is refused.
The corpus lives in the data folder, not in the repository.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

from ..ephemeris import data_dir
from ..guard import CITE

ALLOWED_LICENCES = {"public-domain", "cc0", "cc-by", "cc-by-sa", "own-work"}
_CHAPTER = re.compile(r"^\s*(?:chapter|adhyaya|अध्याय)\s*[:.\-]?\s*([0-9IVXLC०-९]+)(?=\s|[.:-]|$)", re.I)
_NUMBER = r"([0-9०-९]+(?:\s*[-–]\s*[0-9०-९]+)?)"
_START = re.compile(r"^" + _NUMBER + r"[.)॥|]\s+")
_END = re.compile(r"(?:॥|।।|\|\|)\s*" + _NUMBER + r"\s*(?:॥|।।|\|\|)")
_PAGE = re.compile(r"\[page ((?:[0-9०-९]+|[ivxlcdm]+)(?: \(scan [1-9][0-9]*\))?|scan [1-9][0-9]*)\]", re.I)


def folder() -> Path:
    path = data_dir() / "corpus"
    path.mkdir(parents=True, exist_ok=True)
    return path


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def slug(text: str) -> str:
    name = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if not text.isascii() or not name:
        return (name or "work") + "-" + digest(text.encode())[:16]
    return name


def _parts(body):
    while len(body) > 1500:
        ends = list(re.finditer(r"[।.!?](?=\s)", body[:1501]))
        cut = ends[-1].end() if ends else body.rfind(" ", 0, 1501)
        if cut <= 0:
            cut = 1500
        yield body[:cut]
        body = body[cut:].lstrip()
    if body:
        yield body


def split_verses(text: str, numbering: str = "start", *, warnings: list[str] | None = None) -> list[dict]:
    if numbering not in ("start", "end"):
        raise ValueError("numbering must be start or end")
    chunks = []
    last_verse = 0
    chapter = page = verse = ""
    kind = "passage"
    lines = []

    def append(line):
        if line.strip():
            lines.append((page, line.strip()))

    def flush():
        if not lines:
            return
        first, last = lines[0][0], lines[-1][0]
        body = " ".join(line for _, line in lines)
        parts = list(_parts(body))
        for i, part in enumerate(parts, 1):
            chunks.append(
                dict(
                    chapter=chapter,
                    verse=verse,
                    text=part,
                    kind=kind,
                    page=first if first == last else f"{first}-{last}",
                    part=i,
                    parts=len(parts),
                )
            )
        lines.clear()

    for line in map(str.strip, text.splitlines()):
        if not line:
            continue
        if m := _PAGE.fullmatch(line):
            page = m[1]
            continue
        if line.lower().startswith("[page ") or not page:
            raise ValueError("missing page marker")
        if (m := _CHAPTER.match(line)) and not line[m.end() :].lstrip(".:- ")[:1].islower():
            last_verse = 0
            flush()
            chapter, verse, kind = m[1], "", "passage"
            append(line[m.end() :].lstrip(".:- "))
        elif line.upper().rstrip(".:") == "NOTES":
            flush()
            verse, kind = "", "note"
        elif numbering == "start":
            if m := _START.match(line):
                numbers = re.split(r"[-–]", m[1])
                if kind == "note" and int(numbers[0]) <= last_verse:
                    if warnings is not None:
                        warnings.append(f"possible footnote: Chapter {chapter}, page {page}: {m[1]}")
                    append(line)
                    continue
                last_verse = int(numbers[-1])
                flush()
                verse, kind = re.sub(r"\s+", "", m[1]).replace("–", "-"), "verse"
                line = line[m.end() :]
            append(line)
        else:
            offset = 0
            for m in _END.finditer(line):
                body = line[offset : m.start()]
                if kind == "note" and body.strip():
                    flush()
                    kind = "passage"
                append(body)
                if kind != "note":
                    verse, kind = re.sub(r"\s+", "", m[1]).replace("–", "-"), "verse"
                flush()
                verse, kind = "", "passage"
                offset = m.end()
            append(line[offset:])
    flush()
    return chunks


def _source(path, raw):
    with Path(path).open("rb") as f:
        source = tomllib.load(f)
    fields = "work edition licence india_status india_reason us_status us_reason proof_url sha256 numbering"
    for key in fields.split():
        if not isinstance(source.get(key), str) or not source[key].strip():
            raise ValueError(f"missing {key}")
    if source["licence"] not in ALLOWED_LICENCES:
        raise ValueError("unsupported licence")
    for key in ("india_status", "us_status"):
        if source[key] != "cleared":
            raise ValueError(f"{key} must be cleared")
    url = urlsplit(source["proof_url"])
    if url.scheme != "https" or not url.hostname or re.search(r"\s", source["proof_url"]):
        raise ValueError("invalid proof_url")
    if source["sha256"] != digest(raw):
        raise ValueError("sha256 mismatch")
    if "scan_sha256" in source:
        scan = Path(path).with_name("scan.pdf")
        if not scan.is_file() or digest(scan.read_bytes()) != source["scan_sha256"]:
            raise ValueError("scan_sha256 mismatch")
    return source


def _write(path, rows):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as f:
        tmp = Path(f.name)
    try:
        with tmp.open("w", encoding="utf-8") as out:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False), file=out)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _rows(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _fingerprint(row):
    keys = ("id", "work", "edition", "chapter", "verse", "page", "text", "part", "parts")
    values = [row[k] for k in keys]
    values.extend(row["source"].get(k) for k in ("proof_url", "scan_sha256"))
    return digest(json.dumps(values).encode())


def verified(row):
    check = row.get("check") or {}
    return bool(
        row.get("kind") == "verse"
        and row.get("verse")
        and row.get("page")
        and row.get("source")
        and row.get("ocr") == "checked"
        and isinstance(check.get("by"), str)
        and check["by"].strip()
        and check.get("page") == row["page"]
        and check.get("hash") == _fingerprint(row)
    )


def check(cid, page, by):
    from .. import rag

    if not by.strip():
        raise ValueError("reviewer required")
    for path in folder().glob("*.jsonl"):
        rows = _rows(path)
        for row in rows:
            if row["id"] != cid:
                continue
            if row.get("kind") != "verse" or not row.get("source") or row.get("page") != str(page):
                raise ValueError("expected a verse and its exact page range")
            row["check"] = dict(by=by.strip(), page=str(page), hash=_fingerprint(row))
            row["ocr"] = "checked"
            _write(path, rows)
            rag.reload()
            return row["check"]
    raise ValueError("unknown id")


def _unique(base, used):
    cid = base
    n = 1
    while cid in used:
        n += 1
        cid = f"{base}-{n}"
    used.add(cid)
    return cid


def add(path: Path, manifest: Path) -> dict:
    from .. import rag

    raw = Path(path).read_bytes()
    source = _source(manifest, raw)
    source.pop("corrections", None)
    warnings = []
    chunks = split_verses(raw.decode("utf-8-sig"), source["numbering"], warnings=warnings)
    if not chunks:
        raise ValueError("no text found")
    work, edition = source["work"], source["edition"]
    name = slug(f"{work} {edition}")
    out = folder() / f"{name}.jsonl"
    old = _rows(out) if out.exists() else []
    if any((r["work"], r["edition"]) != (work, edition) for r in old):
        raise ValueError("another edition already uses this filename")
    checks = {r["id"]: r["check"] for r in old if verified(r)}
    used = set()
    expected = {}
    for n, c in enumerate(chunks, 1):
        chapter, verse = c["chapter"], c["verse"]
        if verse and c["part"] == 1:
            numbers = list(map(int, verse.split("-")))
            want = expected.get(chapter, 1)
            if numbers[0] != want or numbers[-1] < numbers[0]:
                reason = "missing" if numbers[0] > want else "repeated or out of order"
                warnings.append(
                    f"{reason}: Chapter {chapter}, page {c['page']}: expected {want}, found {verse}"
                )
            expected[chapter] = numbers[-1] + 1
        base = f"{name}:{chapter or 0}.{verse or 'p' + str(n)}"
        if c["parts"] > 1:
            base += f":part{c['part']}"
        cid = _unique(base, used)
        if not CITE.fullmatch(f"[{cid}]"):
            raise ValueError("invalid citation id")
        c.update(
            id=cid, work=work, edition=edition, licence=source["licence"], source=source, ocr="unchecked"
        )
        if cid in checks and checks[cid]["hash"] == _fingerprint(c):
            c.update(check=checks[cid], ocr="checked")
    _write(out, chunks)
    rag.reload()
    indexed = sum(d["id"] in used for d in rag._index().docs)
    return dict(
        work=work,
        edition=edition,
        file=str(out),
        chunks=len(chunks),
        warnings=warnings,
        verses=sum(c["kind"] == "verse" and c["part"] == 1 for c in chunks),
        notes=sum(c["kind"] == "note" and c["part"] == 1 for c in chunks),
        excluded=len(chunks) - indexed,
        embeddings="ready" if rag._embeddings() else "pending",
    )


def load() -> list[dict]:
    items = []
    used = set()
    for path in sorted(folder().glob("*.jsonl")):
        for row in _rows(path):
            row["id"] = _unique(row["id"], used)
            if not verified(row):
                row["ocr"] = "unchecked"
            items.append(row)
    return items


def listing() -> list[dict]:
    works = {}
    for c in load():
        key = c["work"], c["edition"]
        w = works.setdefault(
            key,
            dict(
                work=c["work"], edition=c["edition"], licence=c["licence"], chunks=0, checked=0, unchecked=0
            ),
        )
        w["chunks"] += 1
        w[c["ocr"]] += 1
    return list(works.values())
