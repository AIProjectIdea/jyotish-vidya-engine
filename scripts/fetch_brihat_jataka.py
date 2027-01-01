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
        return "\n".join(
            " ".join(word.attrib["CONTENT"] for word in line.findall("{*}String"))
            for line in root.iterfind(".//{*}TextLine")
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
        if re.fullmatch(r"BRIHAT JATAKA\.?|\[?CH\.\s*[IVXLCDM]+\.?\]?", line, re.I):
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
    text = "".join(pages(manifest)).encode()
    for key, data in (("scan_sha256", scan), ("sha256", text)):
        value = digest(data)
        if key in pins:
            if pins[key] != value:
                raise ValueError(f"{key} mismatch")
        else:
            source += f'\n{key} = "{value}"\n'
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "scan.pdf").write_bytes(scan)
    (directory / "book.txt").write_bytes(text)
    (directory / "source.toml").write_text(source, encoding="utf-8")
    return directory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=data_dir() / "brihat-jataka-1885")
    print(stage(parser.parse_args().output))
