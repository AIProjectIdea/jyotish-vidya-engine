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
    assert rag.answer("मांगलिक?", chart_1990)["mode"] == "rule-only"
    fact = next(f for f in rag.facts(chart_1990) if f["rule"] == "manglik-houses")
    monkeypatch.setattr(rag, "_llm", lambda *a: "{hi} [{id}]।".format(**fact))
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


@pytest.mark.parametrize("draft", ["Manglik guarantees wealth", "Your health improves", "Mars causes injury"])
def test_real_rule_does_not_support_draft(monkeypatch, draft):
    calls = []

    def model(*args):
        calls.append(args)
        return draft + " [manglik-houses]."

    monkeypatch.setattr(rag, "_llm", model)
    result = rag.answer("Manglik", lang="en")
    assert len(calls) == 2 and result["mode"] == "rule-only"
    assert result["rejected_draft_problems"] and draft not in result["answer"]


@pytest.fixture(scope="module")
def chart_facts(chart_1990):
    return rag.facts(chart_1990)


@pytest.fixture
def fixed_chart(monkeypatch, chart_1990, chart_facts):
    # Reuse one real chart calculation for the question matrix.
    monkeypatch.setattr(rag, "facts", lambda *_: chart_facts)
    return chart_1990


@pytest.mark.parametrize(
    "q",
    [
        "Which house should I buy?",
        "capital of France",
        "क्रिकेट कौन जीतेगा",
        "pizza kaise banaye",
        "When will I marry?",
    ],
)
def test_no_source(monkeypatch, fixed_chart, q):
    monkeypatch.setattr(rag, "_post", lambda *a: pytest.fail("called Ollama"))
    monkeypatch.setattr(rag, "_llm", lambda *a: pytest.fail("called LLM"))
    for chart in [None, fixed_chart]:
        for enabled in [False, True]:
            r = rag.answer(q, chart, lang="en", use_llm=enabled)
            assert r["mode"] == "no-source" and r["answer"] == "No source supports this."
            assert r["facts"] == r["sources"] == []


def test_supported_examples(fixed_chart):
    for q in [
        "मेरी साढ़ेसाती कब है?",
        "मेरी महादशा का फल क्या है?",
        "क्या मैं मांगलिक हूँ?",
        "मेरे कुंडली में कौन से योग हैं?",
        "Is Sade Sati running for me?",
        "What does my current Mahadasha mean?",
        "Am I Manglik?",
        "Which yogas are in my chart?",
        "kya main manglik hoon",
        "mere chart me kaun se yog hain",
    ]:
        assert rag.answer(q, fixed_chart, use_llm=False)["mode"] == "rule-only", q


def test_safe_sources(fixed_chart, monkeypatch):
    from jyotish_vidya.guard import barred_outcome, check_support

    monkeypatch.setattr(
        rag.corpus_mod,
        "load",
        lambda: [
            dict(id="unsafe", text="Mars predicts injury", work="W", edition="E", chapter="1", verse="1")
        ],
    )
    assert "unsafe" not in {d["id"] for d in rag.documents()}
    for lang in ["hi", "en"]:
        for row in [*rules().values(), *rag.facts(fixed_chart)]:
            if row["id"] == "disclaimer":
                continue
            source = row.get(lang) or row["text_" + lang]
            assert not barred_outcome(source + " " + row.get("keys", "")), row["id"]
            for sentence in rag.sentences(source):
                assert check_support(f"{sentence.rstrip('।.!?')} [{row['id']}].", {row["id"]: source})[0], (
                    sentence
                )
        assert not barred_outcome(rag.answer("Manglik", fixed_chart, lang, False)["answer"])


def test_relevant_fact_with_wrong_sign_and_retry(monkeypatch, fixed_chart):
    attempts = iter(["The Lagna is Taurus [F1].", "The Lagna is Leo [F1]."])
    monkeypatch.setattr(rag, "_llm", lambda *_: next(attempts))
    result = rag.answer("Lagna", fixed_chart, "en")
    assert result["mode"].startswith("llm:")
    assert result["answer"] == "The Lagna is Leo [F1]."
    assert [f["id"] for f in result["facts"]] == ["F1"]
    assert not result["sources"]


def test_retrieval_floor_precedes_embeddings(monkeypatch):
    monkeypatch.setattr(rag, "_embeddings", lambda: [[1.0]] * len(rag._index().docs))
    monkeypatch.setattr(rag, "_embed", lambda _: [[1.0]])
    assert not rag.retrieve("Which house should I buy?", boost={"bhava-meanings"})
    lexical = rag.retrieve("Gajakesari yoga", k=100, semantic=False)
    semantic = rag.retrieve("Gajakesari yoga", k=100)
    assert {p["id"] for p in semantic} == {p["id"] for p in lexical}
    assert "disclaimer" not in {p["id"] for p in semantic}


def test_no_source_signal(monkeypatch):
    monkeypatch.setattr(rag, "_llm", lambda *_: "NO_SOURCE")
    result = rag.answer("Manglik")
    assert result["mode"] == "no-source"
    assert result["facts"] == result["sources"] == []
    assert "[" not in result["answer"]


def test_citations_must_end_sentence():
    for draft in ["[F1] Leo.", "Leo [F1] and Aries.", "Leo [F1] [bad id]."]:
        assert not rag.check_citations(draft, {"F1"})[0]
