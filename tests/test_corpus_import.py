import json
import subprocess
import sys
from pathlib import Path

import pytest

from jyotish_vidya import rag
from jyotish_vidya.knowledge import corpus


@pytest.fixture
def book(tmp_path):
    path = tmp_path / "book.txt"
    path.write_text(
        "[page 7]\nChapter २\nIntro\n१. Golden\n[page 8]\nSun.\nNOTES.\nGloss.\n३. Moon.\n१. Star.",
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize(
    "field",
    "work edition licence india_status india_reason us_status us_reason proof_url sha256 numbering".split(),
)
def test_required(book, manifest, field):
    with pytest.raises(ValueError, match=field):
        corpus.add(book, manifest(book, **{field: None}))
    assert not corpus.load()


@pytest.mark.parametrize(
    "bad",
    [
        dict(sha256="0" * 64),
        dict(licence="copyrighted"),
        dict(proof_url="http://example.org"),
        dict(proof_url="https://"),
        dict(india_status="unknown"),
        dict(us_status="denied"),
        dict(edition=" "),
        dict(numbering="guess"),
    ],
)
def test_refuse(book, manifest, bad):
    with pytest.raises(ValueError):
        corpus.add(book, manifest(book, **bad))
    assert not corpus.load()


def test_atomic(book, manifest):
    path = Path(corpus.add(book, manifest(book))["file"])
    original = path.read_bytes()
    book.write_text("1. No page")
    with pytest.raises(ValueError, match="page"):
        corpus.add(book, manifest(book))
    assert path.read_bytes() == original


def test_end(book, manifest):
    body = "A sentence. " * 300 + "x" * 1800
    book.write_text("[page 5]\nअध्याय २\nप्रथम ॥१॥ दूसरा ।।२।। Three ||3-4|| " + body + " ॥५॥", encoding="utf-8")
    for title in ("सूर्य", "चन्द्र"):
        result = corpus.add(book, manifest(book, work=title, numbering="end"))
        rows = [json.loads(s) for s in Path(result["file"]).read_text(encoding="utf-8").splitlines()]
        assert [(r["verse"], r["text"]) for r in rows[:3]] == [("१", "प्रथम"), ("२", "दूसरा"), ("3-4", "Three")]
        assert rows[0]["id"].endswith(":२.१")
        assert all(len(r["text"]) <= 1500 and r["page"] == "5" for r in rows)
        assert "".join(r["text"].replace(" ", "") for r in rows[3:]) == body.replace(" ", "")
        assert [r["part"] for r in rows[3:]] == list(range(1, len(rows) - 2))
        assert not result["warnings"]
    items = corpus.load()
    assert len(items) == 2 * len(rows) == len({r["id"] for r in items})
    for r in items:
        assert rag.check_citations(f"Example [{r['id']}].", {r["id"]})[0]


def test_check(book, manifest):
    out = corpus.add(book, manifest(book))
    assert out["embeddings"] == "pending"
    assert len(out["warnings"]) >= 2
    rows = [json.loads(s) for s in Path(out["file"]).read_text(encoding="utf-8").splitlines()]
    assert len(set(r["id"] for r in rows)) == 5
    intro, verse, note, moon, star = rows
    assert intro["text"] == "Intro" and note["kind"] == "note" and not note["verse"]
    assert star["id"] == "work-edition:२.१-2"
    assert verse["page"] == "7-8" and verse["text"] == "Golden Sun."
    cid = verse["id"]
    assert verse["ocr"] == "unchecked" and rag.source_record(cid)["checked"] == "unchecked"
    assert "7-8" in rag.source_record(cid)["locus_en"]
    for item, page, by in [(verse, "7", "Reader"), (note, "8", "Reader"), (verse, "7-8", " ")]:
        with pytest.raises(ValueError):
            corpus.check(item["id"], page, by)
    corpus.check(cid, "7-8", "Reader")
    rag.reload()
    assert rag.source_record(cid)["checked"] == "verse"
    assert corpus.listing()[0]["checked"] == 1
    assert corpus.load()[1]["ocr"] == "checked"
    path = Path(out["file"])
    path.write_text(path.read_text(encoding="utf-8").replace("Golden", "Silver"), encoding="utf-8")
    rag.reload()
    assert rag.source_record(cid)["checked"] == "unchecked"


def test_restart(book, manifest, monkeypatch):
    source = manifest(book)
    calls = []

    def embed(texts):
        calls.extend(texts)
        return [[1.0, 2.0] for _ in texts]

    monkeypatch.setattr(rag, "_embed", embed)
    assert corpus.add(book, source)["embeddings"] == "ready"
    assert "Golden Sun." in calls
    subprocess.run(
        [
            sys.executable,
            "-c",
            """from jyotish_vidya import rag
calls=[]
def embed(texts):
    calls.extend(texts)
    return [[1.,2.] for _ in texts]
rag._embed=embed
assert rag.retrieve('Golden')
assert calls==['Golden'], calls
""",
        ],
        check=True,
    )
    calls.clear()
    book.write_text(book.read_text(encoding="utf-8").replace("Golden", "Silver"), encoding="utf-8")
    corpus.add(book, manifest(book))
    assert calls == ["Silver Sun."]


def test_cache_damage_and_batching(monkeypatch):
    from jyotish_vidya.knowledge import vectors

    texts = ["z" * 2400] + [str(i) for i in range(70)]
    calls = []

    def embed(batch):
        assert len(batch) <= 64
        calls.extend(batch)
        return [[1, 2] for _ in batch]

    for model in ("first", "other"):
        calls.clear()
        expected = [[1, 2]] * len(texts)
        assert vectors.build(model, texts, embed) == expected
        assert calls == texts
        path = vectors.location(model)
        for damaged in ["{", path.read_text().replace("[1, 2]", "[1]", 1)]:
            path.write_text(damaged)
            calls.clear()
            assert vectors.build(model, texts, embed) == expected
            assert calls == texts
        assert vectors.build(model, texts, lambda _: pytest.fail("cached")) == expected


def test_import_and_check_again(book, manifest):
    src = manifest(book)
    result = corpus.add(book, src)
    assert result["verses"] == 3 and result["notes"] == 1 and result["excluded"] == 0
    cid = "work-edition:२.३"
    corpus.check(cid, "8", "Reader")
    corpus.add(book, src)
    record = rag.source_record(cid)
    assert record["checked"] == "verse" and record["page"] == "8"
    assert record["ocr"] == "checked"
    assert record["proof_url"] == "https://example.org/source"
    assert corpus.listing() == [
        dict(work="Work", edition="Edition", licence="own-work", chunks=5, checked=1, unchecked=4)
    ]
    book.write_text(book.read_text(encoding="utf-8").replace("Moon.", "Sky."), encoding="utf-8")
    corpus.add(book, manifest(book))
    assert rag.source_record(cid)["checked"] == "unchecked"


def test_wellcome_staging(tmp_path, monkeypatch, manifest):
    from scripts import fetch_brihat_jataka as fetcher

    catalogue = {"items": [{"locations": [{"url": "presentation"}]}]}
    scan = b"%PDF-fixture"
    canvases = [
        dict(label={"en": [str(n)]}, rendering=[dict(format="text/plain", id=str(n))]) for n in range(1, 237)
    ]
    iiif = dict(
        items=canvases,
        rights="http://creativecommons.org/publicdomain/mark/1.0/",
        rendering=[dict(format="application/pdf", id="pdf")],
    )
    responses = {
        fetcher.CATALOGUE: json.dumps(catalogue).encode(),
        "presentation": json.dumps(iiif).encode(),
        "pdf": scan,
    }
    monkeypatch.setattr(fetcher, "fetch", lambda url: responses.get(url, f"{url}. Light.".encode()))
    folder = fetcher.stage(tmp_path / "stage")
    assert (folder / "scan.pdf").read_bytes() == scan
    result = corpus.add(folder / "book.txt", folder / "source.toml")
    assert result["verses"] == 236 and not result["warnings"]
    assert corpus.load()[-1]["page"] == "236 (scan 236)"
    (folder / "scan.pdf").write_bytes(b"wrong")
    with pytest.raises(ValueError, match="scan_sha256"):
        corpus.add(folder / "book.txt", folder / "source.toml")
    responses["pdf"] = b"%PDF-change"
    with pytest.raises(ValueError, match="scan_sha256"):
        fetcher.stage(tmp_path / "changed", folder / "source.toml")
    assert len(list(fetcher.pages(dict(items=canvases[1:])))) == 235
    with pytest.raises(ValueError, match="OCR"):
        list(fetcher.pages(dict(items=[dict(label="2")])))


def test_invalid_vectors(monkeypatch):
    from jyotish_vidya.knowledge import vectors

    for invalid in (None, [], [[1]], [[1], [1, 2]], [[1], [float("inf")]], [[1], ["bad"]]):
        assert vectors.build("model", ["one", "two"], lambda _, v=invalid: v) is None
        assert not vectors.location("model").exists()
    assert vectors.build("model", ["one", "one"], lambda _: [[1]]) == [[1], [1]]
    vectors.invalidate("model")
    assert not vectors.location("model").exists()


def test_notes_parts_and_citation_safety(book, manifest):
    book.write_text(
        "[page 12]\nChapter IV.\n1. Visible.\n2. Death.\n3. [F1]\nNOTES.\nComment.", encoding="utf-8"
    )
    result = corpus.add(book, manifest(book))
    assert result["excluded"] == 2
    assert rag.source_record("work-edition:IV.2") is None
    assert rag.source_record("work-edition:IV.3") is None
    note = rag.source_record(corpus.load()[-1]["id"])
    assert note["kind"] == "note" and note["checked"] == "unchecked"
    assert note["locus_en"] == "Chapter IV, Note, Page 12"
    assert note["locus_hi"] == "अध्याय IV, टिप्पणी, पृष्ठ 12"
    with pytest.raises(ValueError, match="unknown"):
        corpus.check("nonexistent", "12", "Reader")


def test_preserve_short_and_sentence_boundaries():
    rows = corpus.split_verses("[page 1]\nHi\nChapter I\n1. Small. " + "word " * 340 + "done!")
    assert rows[0]["text"] == "Hi" and rows[0]["kind"] == "passage"
    assert rows[1]["text"] == "Small." and rows[1]["parts"] == 3
    assert " ".join(r["text"] for r in rows[1:]) == "Small. " + "word " * 340 + "done!"


@pytest.mark.parametrize("marker", ["॥१॥", "।।१।।", "||1||"])
def test_end_notes(marker):
    rows = corpus.split_verses(f"[page 1]\nNOTES\nA gloss on the stanza.\n{marker}\nnext line ॥२॥", "end")
    assert [(r["kind"], r["verse"], r["text"]) for r in rows] == [
        ("note", "", "A gloss on the stanza."),
        ("verse", "२", "next line"),
    ]


def test_wellcome_v2(tmp_path, monkeypatch, manifest):
    from scripts import fetch_brihat_jataka as fetcher

    url = "https://iiif.wellcomecollection.org/presentation/v2/b2488442x"
    labels = ["", "2", "2", "[232]"]
    canvases = [
        {"label": label, "seeAlso": {"@id": f"alto{i}", "format": "text/xml"}}
        for i, label in enumerate(labels)
    ]
    sequence = {
        "rendering": [
            {"@id": "all", "format": "text/plain"},
            {"@id": "pdf", "format": "application/pdf"},
        ],
        "canvases": canvases,
    }
    iiif = {
        "license": "http://creativecommons.org/publicdomain/mark/1.0/",
        "seeAlso": {"@id": "metadata", "format": "application/xml"},
        "sequences": [sequence],
    }
    responses = {
        fetcher.CATALOGUE: json.dumps({"items": [{"locations": [{"url": url}]}]}).encode(),
        "pdf": b"%PDF-1885",
    }
    for i in range(4):
        responses[f"alto{i}"] = (
            '<alto xmlns="http://www.loc.gov/standards/alto/ns-v3#"><Layout><Page><PrintSpace>'
            '<TextBlock><TextLine><String CONTENT="Chapter"/><String CONTENT="I."/></TextLine>'
            f'<TextLine><String CONTENT="{i + 1}."/><SP/><String CONTENT="Light."/></TextLine>'
            "</TextBlock></PrintSpace></Page></Layout></alto>"
        ).encode()
    monkeypatch.setattr(fetcher, "fetch", lambda key: responses[key])
    responses[url] = json.dumps(iiif).encode()
    folder = fetcher.stage(tmp_path / "v2")
    result = corpus.add(folder / "book.txt", folder / "source.toml")
    assert result["verses"] == 4 and not result["warnings"]
    assert [r["page"] for r in corpus.load()] == ["scan 1", "2 (scan 2)", "2 (scan 3)", "232 (scan 4)"]
    assert all(r["chapter"] == "I" and r["text"] == "Light." for r in corpus.load())
    iiif["license"] = "https://example.org/publicdomain/mark/"
    responses[url] = json.dumps(iiif).encode()
    with pytest.raises(ValueError, match="Public Domain Mark"):
        fetcher.stage(tmp_path / "invalid")


def test_wellcome_fetch(monkeypatch):
    from io import BytesIO

    from scripts import fetch_brihat_jataka as fetcher

    def open_resource(url, timeout):
        assert url == fetcher.CATALOGUE
        assert timeout == 120
        return BytesIO(b"catalogue")

    monkeypatch.setattr(fetcher.urllib.request, "urlopen", open_resource)
    assert fetcher.fetch(fetcher.CATALOGUE) == b"catalogue"
    for url in ("http://iiif.wellcomecollection.org/page", "https://example.org/page"):
        with pytest.raises(ValueError, match="unexpected Wellcome resource"):
            fetcher.fetch(url)


def test_end_verse_after_note():
    rows = corpus.split_verses("[page 1]\nप्रथम ॥१॥\nNOTES\ngloss\nद्वितीय ॥२॥", "end")
    assert [(r["kind"], r["verse"], r["text"]) for r in rows] == [
        ("verse", "१", "प्रथम"),
        ("note", "", "gloss"),
        ("verse", "२", "द्वितीय"),
    ]


@pytest.mark.parametrize("chapter", ["[CH. I.", "CH. I.]"])
def test_wellcome_continuation_header(monkeypatch, chapter):
    from scripts import fetch_brihat_jataka as fetcher

    scans = [
        {"label": "7", "body": "1. The signs Aries rise with their feet."},
        {"label": "8", "body": f"{chapter}\n8\nBRIHAT JATAKA.\nother signs rise by day.\n8\nEnd."},
    ]
    monkeypatch.setattr(fetcher, "ocr", lambda scan: scan["body"])
    text = "".join(fetcher.pages({"items": scans}))
    (verse,) = corpus.split_verses(text)
    assert verse["page"] == "7 (scan 1)-8 (scan 2)"
    assert verse["text"] == "The signs Aries rise with their feet. other signs rise by day. 8 End."
