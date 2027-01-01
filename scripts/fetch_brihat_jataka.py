"""Stage Wellcome's page OCR and PDF outside the repository for human review."""

import argparse
import json
import re
import tomllib
import urllib.request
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


def resource(node, mime):
    for link in node.get("rendering", []) + node.get("seeAlso", []):
        if link.get("format") == mime:
            return link.get("id") or link["@id"]
    raise ValueError(f"missing {mime} for {node.get('id')}")


def pages(manifest):
    previous = 0
    for canvas in manifest["items"]:
        label = canvas.get("label", {})
        label = next(iter(label.values()), [""])[0] if isinstance(label, dict) else label
        match = re.fullmatch(r"\[?(\d+)\]?", label.strip())
        if not match:
            continue
        page = int(match[1])
        if page != previous + 1:
            raise ValueError(f"verify printed page after {previous}: {label}")
        previous = page
        text = fetch(resource(canvas, "text/plain")).decode("utf-8-sig").strip()
        if not text or re.search(r"(?im)^\s*\[page ", text):
            raise ValueError(f"review OCR on page {page}")
        yield f"[page {page}]\n{text}\n"
    if previous != 236:
        raise ValueError(f"expected 236 numbered pages, found {previous}")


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
    if "publicdomain/mark/" not in manifest.get("rights", ""):
        raise ValueError("confirm the scan's Public Domain Mark")
    scan = fetch(resource(manifest, "application/pdf"))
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
