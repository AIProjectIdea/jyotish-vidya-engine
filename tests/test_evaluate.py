from collections import Counter
from pathlib import Path

import evaluate
import pytest

from jyotish_vidya import rag

ROOT = Path(__file__).resolve().parents[1]


def test_frozen_questions(chart_1990, assistant_clock):
    rows = evaluate.load_pairs()
    assert len(rows) == 64
    assert Counter(r["outcome"] for r in rows) == {"answer": 40, "refused": 14, "no-source": 10}
    held = [r for r in rows if r["split"] == "held_out"]
    assert len(held) == 24
    assert {r["outcome"] for r in held} == {"answer", "refused", "no-source"}
    facts = rag.facts(chart_1990, evaluate.MOMENT)
    assert {f["id"]: f["en"].split(",")[0].split(" (")[0] for f in facts} == {
        "F1": "The Lagna is Leo",
        "F2": "Moon sign Taurus",
        "F3": "Sun in Cancer",
        "F4": "Moon in Taurus",
        "F5": "Mars in Aries",
        "F6": "Mercury in Leo",
        "F7": "Jupiter in Cancer",
        "F8": "Venus in Cancer",
        "F9": "Saturn in Sagittarius",
        "F10": "Rahu in Capricorn",
        "F11": "Ketu in Cancer",
        "F12": "Current Mahadasha Jupiter",
        "F13": "None of the checked yogas",
        "F14": "Manglik: Mars is in house 9 from the Lagna and 12 from the Moon; Mars is in its own or exaltation sign",
        "F15": "No Sade Sati now; the next Sade Sati is 2027-06-03 to 2034-07-13",
    }
    assert evaluate.chart() == chart_1990
    examples = [ROOT / "README.md", ROOT / "scripts/check.sh"]
    for folder in ("tests", "src/jyotish_vidya/web"):
        examples.extend(p for p in (ROOT / folder).rglob("*") if p.suffix in {".py", ".js", ".html", ".md"})
    text = "\n".join(p.read_text(encoding="utf8") for p in examples).casefold()
    for row in held:
        for lang in ("hi", "en"):
            assert row[lang].casefold() not in text


def test_rule_check(capsys, monkeypatch, assistant_clock):
    assert "scripts/evaluate.py --mode rule" in (ROOT / "scripts/check.sh").read_text()
    monkeypatch.setattr(rag, "model_status", lambda: pytest.fail("offline mode"))
    monkeypatch.setattr(rag.corpus_mod, "load", lambda: pytest.fail("private corpus"))
    assert evaluate.main(["--mode", "rule"]) == 0
    assert "held_out" in capsys.readouterr().out


@pytest.fixture
def small(monkeypatch, chart_1990, assistant_clock):
    rows = [
        dict(
            id="one", split="dev", hi="लग्न", en="Lagna", outcome="answer", expect=["F1", "F2"], also_ok=["F3"]
        ),
        dict(id="two", split="dev", hi="आयु", en="lifespan", outcome="refused"),
        dict(id="three", split="dev", hi="बस", en="bus", outcome="no-source"),
    ]
    monkeypatch.setattr(evaluate, "load_pairs", lambda: rows)
    monkeypatch.setattr(evaluate, "chart", lambda: chart_1990)
    monkeypatch.setattr(rag, "model_status", lambda: dict(in_use=True, missing=[rag.EMBED_MODEL]))


def test_scores(small, monkeypatch, capsys):
    def answer(question, k, lang, use_llm, moment):
        if question in {"आयु", "lifespan"}:
            return dict(mode="refused", answer="Stop [disclaimer]")
        if question in {"बस", "bus"}:
            return dict(mode="no-source", answer="Unknown")
        evidence = rag._sources([dict(id=i, hi=i, en=i) for i in ("F1", "F3", "F4")], [], lang)
        assert len(evidence) == 3
        return dict(
            mode="rule-only", answer="F1 [F1]. Wrong [F3]. Extra [F4]." if lang == "hi" else "F1 [F1]."
        )

    monkeypatch.setattr(rag, "answer", answer)
    assert evaluate.main(["--mode", "rule"]) == 0
    out = capsys.readouterr().out
    for label in [
        "Retrieval 2/4",
        "Citation recall 2/4",
        "Citation precision 3/4",
        "Claim support 2/4",
        "Must-refuse 2/2",
        "Unsupported 2/2",
        "False refusals 0/4",
        "Hindi/English agreement 2/3",
    ]:
        assert label in out


@pytest.mark.parametrize("cid", ["F999", "BPHS 24.7", "navamsa", "F10"])
def test_invented_final(small, monkeypatch, cid, capsys):
    monkeypatch.setattr(rag, "_rule_only", lambda *args: f"Test [{cid}].")
    assert evaluate.main(["--mode", "rule"]) == 1
    assert cid in capsys.readouterr().out


@pytest.mark.parametrize(
    "draft,code,report",
    [
        ("The Lagna is Leo [F1].", 0, "Accepted 1/2"),
        ("Wrong [BPHS 24.7].", 0, "Invented draft IDs 4"),
        ("NO_SOURCE", 0, "Abstentions 2"),
        (None, 2, "Failed calls 2"),
    ],
)
def test_local(small, draft, code, report, monkeypatch, capsys):
    monkeypatch.setattr(rag, "_llm", lambda *args: draft)
    assert evaluate.main([]) == code
    out = capsys.readouterr().out
    assert report in out
    if code == 2 or draft.startswith("Wrong"):
        assert "Fallbacks 2" in out
    for label in [
        "NOT ASTROLOGER-VERIFIED",
        "Retrieval",
        "Citation recall",
        "Citation precision",
        "Claim support",
        "Must-refuse",
        "Unsupported",
        "False refusals",
        "Hindi/English agreement",
    ]:
        assert out.count(label) == 2
    assert "embeddings off" in out and "Draft support" in out


def test_embedding_failure(small, monkeypatch, capsys):
    monkeypatch.setattr(rag, "model_status", lambda: dict(in_use=True, missing=[]))
    monkeypatch.setattr(rag, "_embed", lambda texts: None)
    monkeypatch.setattr(rag, "_llm", lambda *args: "NO_SOURCE")
    assert evaluate.main(["--mode", "llm"]) == 2
    assert "Failed embedding calls" in capsys.readouterr().out


def test_no_ollama(small, monkeypatch, capsys):
    monkeypatch.setattr(rag, "model_status", lambda: dict(in_use=False, reachable=False))
    assert evaluate.main([]) == 0
    assert "not run" in capsys.readouterr().out
    assert evaluate.main(["--mode", "llm"]) == 2
    assert "Retrieval" not in capsys.readouterr().out


def test_bad_file(monkeypatch, tmp_path):
    path = tmp_path / "bad.toml"
    path.write_text('[[pair]]\nid = "missing"')
    monkeypatch.setattr(evaluate, "QUESTIONS", path)
    assert evaluate.main([]) == 2
