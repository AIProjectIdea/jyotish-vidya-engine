"""Stage Wellcome's page OCR and PDF outside the repository for human review."""

import argparse
import json
import re
import tomllib
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

from jyotish_vidya.ephemeris import data_dir
from jyotish_vidya.knowledge.corpus import digest

TEMPLATE = Path(__file__).resolve().parents[1] / "sources/brihat-jataka-1885.toml"
CATALOGUE = "https://api.wellcomecollection.org/catalogue/v2/works/afmgm695?include=items"


def fetch(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in {
        "api.wellcomecollection.org",
        "iiif.wellcomecollection.org",
    }:
        raise ValueError("unexpected Wellcome resource")
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def links(node, key):
    value = node.get(key, [])
    return value if isinstance(value, list) else [value]


def resource(node, mime):
    for link in links(node, "rendering") + links(node, "seeAlso"):
        if link.get("format") == mime:
            return link.get("id") or link["@id"]
    return None


def ocr(canvas):
    url = resource(canvas, "text/xml") or resource(canvas, "application/alto+xml")
    if url:
        root = ET.fromstring(fetch(url))
        if root.tag.split("}")[-1] != "alto":
            raise ValueError("expected ALTO OCR")
        lines = root.findall(".//{*}PrintSpace//{*}TextLine")
        lines.sort(key=lambda line: (float(line.get("VPOS", 0)), float(line.get("HPOS", 0))))
        return "\n".join(
            " ".join(word.attrib["CONTENT"] for word in line.findall("{*}String")) for line in lines
        )
    url = resource(canvas, "text/plain")
    if url:
        return fetch(url).decode("utf-8-sig")
    return None


def without_running_header(text, label):
    """Strip only leading furniture from the 1885 scan, preserving body numbers."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        line = line.strip()
        if not line or line == label:
            continue
        if re.fullmatch(
            r"BR(?:IH|III|1H)AT\s+JATAKA\.?|\[?C[HN]\s*\.\s*(?:[IVXLCDM]+|\d+)\.?\]?", line, re.I
        ):
            continue
        return "\n".join(lines[index:])
    return ""


def pages(manifest):
    v2 = "sequences" in manifest
    canvases = manifest["sequences"][0]["canvases"] if v2 else manifest["items"]
    found = False
    for index, canvas in enumerate(canvases, 1):
        label = canvas.get("label") or ""
        if isinstance(label, dict):
            label = next(iter(label.values()), [""])[0]
        match = re.fullmatch(r"\[?(\d+|[ivxlcdm]+)\]?", label.strip(), re.I)
        text = ocr(canvas)
        if text is None:
            if match:
                raise ValueError(f"missing OCR on scan {index}")
            continue
        text = without_running_header(text.strip(), match[1] if match else "")
        if not text:
            continue
        if re.search(r"(?im)^\s*\[page ", text):
            raise ValueError(f"review OCR on scan {index}")
        page = f"scan {index}"
        if match:
            page = f"{match[1]} ({page})"
        found = True
        yield f"[page {page}]\n{text}\n"
    if not found:
        raise ValueError("no page OCR")


def correct_pages(marked, corrections):
    """Apply each documented change exactly once, leaving page markers intact."""
    pages_by_label = {}
    for page in marked:
        marker, body = page.split("\n", 1)
        pages_by_label[marker[6:-1]] = body
    for change in corrections:
        for field in ("page", "old", "new", "reason"):
            if not isinstance(change.get(field), str) or not change[field].strip():
                raise ValueError(f"missing correction {field}")
        label, old, new = change["page"], change["old"], change["new"]
        body = pages_by_label.get(label, "")
        if body.count(old) != 1 or "\n" in new or "\n" in old:
            raise ValueError(f"review correction on page {label}")
        pages_by_label[label] = body.replace(old, new)
    return "".join(f"[page {label}]\n{body}" for label, body in pages_by_label.items())


def stage(directory, template=TEMPLATE):
    source = template.read_text(encoding="utf-8")
    pins = tomllib.loads(source)
    work = json.loads(fetch(CATALOGUE))
    url = next(
        loc["url"]
        for item in work["items"]
        for loc in item["locations"]
        if "presentation" in loc.get("url", "")
    )
    manifest = json.loads(fetch(url))
    mark = manifest.get("license") or manifest.get("rights", "")
    if not re.fullmatch(r"https?://creativecommons\.org/publicdomain/mark/1\.0/?", mark):
        raise ValueError("confirm the scan's Public Domain Mark")
    sequence = manifest["sequences"][0] if "sequences" in manifest else manifest
    pdf = resource(sequence, "application/pdf")
    if not pdf:
        raise ValueError("missing application/pdf")
    scan = fetch(pdf)
    if not scan.startswith(b"%PDF-"):
        raise ValueError("invalid scan")
    marked = list(pages(manifest))
    raw = "".join(marked).encode()
    text = correct_pages(marked, pins.get("corrections", [])).encode()
    for key, data in (("scan_sha256", scan), ("raw_sha256", raw), ("sha256", text)):
        value = digest(data)
        if key in pins:
            if pins[key] != value:
                raise ValueError(f"{key} mismatch")
        else:
            source = f'{key} = "{value}"\n' + source
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "scan.pdf").write_bytes(scan)
    (directory / "book.txt").write_bytes(text)
    (directory / "source.toml").write_text(source, encoding="utf-8")
    return directory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=data_dir() / "brihat-jataka-1885")
    print(stage(parser.parse_args().output))
