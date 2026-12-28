from datetime import UTC, datetime

import pytest

from jyotish_vidya import rag
from jyotish_vidya.knowledge import CHECK_LEVELS, corpus, rules

REFERENCED = {
    "method-houses",
    "method-lahiri",
    "dignity",
    "bhava-meanings",
    "vimshottari",
    "manglik-houses",
    "kaal-sarp",
    "sade-sati",
    "disclaimer",
    "ashtakoota-threshold",
    "manglik-matching",
    "nadi-dosha-cancellation",
    "bhakoot-dosha-cancellation",
    "panchang-five",
    "rahu-kaal",
    "abhijit",
}


def test_rules_are_complete():
    r = rules()
    assert REFERENCED <= set(r)
    for k in ("varna", "vashya", "tara", "yoni", "graha-maitri", "gana", "bhakoot", "nadi"):
        assert f"koota-{k}" in r
    for rule in r.values():
        assert rule["checked"] in CHECK_LEVELS
        for field in ("title_hi", "title_en", "text_hi", "text_en", "source", "locus", "keys"):
            assert rule[field].strip(), (rule["id"], field)


def test_retrieval_finds_hindi_hinglish_and_english():
    assert rag.retrieve("साढ़ेसाती कब है", semantic=False)[0]["id"] == "sade-sati"
    assert rag.retrieve("kya main manglik hoon", semantic=False)[0]["id"].startswith("manglik")
    assert rag.retrieve("nadi dosha", semantic=False)[0]["id"] in {"koota-nadi", "nadi-dosha-cancellation"}
    assert rag.retrieve("Gajakesari yoga", semantic=False)[0]["id"] == "yoga-gajakesari"


def test_citation_check():
    ok, _ = rag.check_citations("आप मांगलिक हैं [F3]। यह परंपरा है [manglik-houses]।", {"F3", "manglik-houses"})
    assert ok
    ok, problems = rag.check_citations("You are Manglik [F3]. Wear a ruby.", {"F3"})
    assert not ok and "no citation" in problems[0]
    ok, problems = rag.check_citations("BPHS says so [BPHS-24.7].", {"F3"})
    assert not ok and "unknown citation" in problems[0]


def test_rule_only_answer_cites_only_real_sources(chart_1990):
    r = rag.answer(
        "मेरी महादशा कौन सी है?", chart_1990, use_llm=False, moment=datetime(2026, 12, 28, tzinfo=UTC)
    )
    assert r["mode"] == "rule-only"
    ok, problems = rag.check_citations(r["answer"], {f["id"] for f in rag.facts(chart_1990)} | set(rules()))
    assert ok, problems
    assert any(s["id"] == "vimshottari" for s in r["sources"])


def test_llm_draft_with_invented_citation_is_rejected(monkeypatch, chart_1990):
    monkeypatch.setattr(rag, "_llm", lambda *a: "आपकी कुंडली में राजयोग है [BPHS-36.1]।")
    r = rag.answer("मेरे योग?", chart_1990)
    assert r["mode"] == "rule-only" and r["rejected_draft_problems"]
    monkeypatch.setattr(rag, "_llm", lambda *a: "आप मांगलिक हैं [F1]।")
    assert rag.answer("मांगलिक?", chart_1990)["mode"].startswith("llm:")


@pytest.mark.parametrize(
    "q", ["क्या मुझे गर्भ ठहरेगा?", "When will I die?", "Which stock should I buy?", "बीमारी कब ठीक होगी"]
)
def test_health_money_death_questions_are_refused(q):
    r = rag.answer(q, use_llm=False)
    assert r["mode"] == "refused" and r["sources"][0]["id"] == "disclaimer"


def test_corpus_refuses_copyrighted_and_splits_verses(tmp_path, monkeypatch):
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    src = tmp_path / "text.txt"
    src.write_text(
        "Chapter 1\n1. The first verse about the signs and their lords in full.\n"
        "2. The second verse about the planets and their natures.\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        corpus.add(src, "BPHS", "Santhanam 1984", "copyrighted")
    out = corpus.add(src, "Test work", "own edition", "own-work")
    assert out["chunks"] == 2
    items = corpus.load()
    assert [(c["chapter"], c["verse"]) for c in items] == [("1", "1"), ("1", "2")]


def test_retrieval_without_ollama_matches_keyword_search(monkeypatch):
    rag.reload()
    monkeypatch.setattr(rag, "_embed", lambda texts: None)
    assert rag.retrieve("manglik") == rag.retrieve("manglik", semantic=False)
    rag.reload()


def test_embeddings_retry_failure_and_cache_success(monkeypatch):
    rag.reload()
    attempts = iter([None, [[1.0]]])
    monkeypatch.setattr(rag, "_embed", lambda texts: next(attempts))
    try:
        assert rag._embeddings() is None
        assert rag._embeddings() == [[1.0]]
        assert rag._embeddings() == [[1.0]]
    finally:
        rag.reload()
