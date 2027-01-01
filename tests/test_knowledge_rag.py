from datetime import UTC, datetime

import pytest

from jyotish_vidya import rag
from jyotish_vidya.knowledge import CHECK_LEVELS, corpus, rules

pytestmark = pytest.mark.usefixtures("assistant_clock")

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


def test_corpus_refuses_copyrighted_and_splits_verses(tmp_path, monkeypatch, manifest):
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    src = tmp_path / "text.txt"
    src.write_text(
        "[page 1]\nChapter 1\n1. The first verse about the signs and their lords in full.\n"
        "2. The second verse about the planets and their natures.\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        corpus.add(src, manifest(src, work="BPHS", edition="Santhanam 1984", licence="copyrighted"))
    out = corpus.add(src, manifest(src, work="Test work", edition="own edition"))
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
def chart_facts(chart_1990, assistant_clock):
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


def test_ranking_inputs_and_scores():
    assert rag.tokens("yogas yog योगों भावों 7 a") == ["yoga", "yoga", "योग", "भाव", "7"]
    index = rag.BM25([{"id": "a", "search": "Mars Mars Venus"}, {"id": "b", "search": "Venus"}])
    assert index.scores("Mars Venus") == pytest.approx([0.9972676122, 0.2333715927])
    assert rag._cos([3, 4], [2, 0]) == pytest.approx(0.6)
    assert rag._cos([0, 0], [2, 0]) == 0.0


def test_local_model_requests_and_hidden_reasoning(monkeypatch):
    import io
    import json

    requests = []

    def local(req, timeout):
        requests.append((req.full_url, req.get_header("Content-type"), timeout, json.loads(req.data)))
        if req.full_url.endswith("/embed"):
            return io.BytesIO(b'{"embeddings":[[0.1]]}')
        return io.BytesIO(b'{"message":{"content":"<think>private\\ntext</think> Leo [F1]. "}}')

    monkeypatch.setattr(rag.urllib.request, "urlopen", local)
    assert rag._embed(["Lagna"]) == [[0.1]]
    assert rag._llm("quote", "Lagna?", 7) == "Leo [F1]."
    assert requests == [
        (rag.OLLAMA + "/api/embed", "application/json", 120, {"model": rag.EMBED_MODEL, "input": ["Lagna"]}),
        (
            rag.OLLAMA + "/api/chat",
            "application/json",
            7,
            {
                "model": rag.LLM_MODEL,
                "stream": False,
                "think": False,
                "options": {"temperature": 0.2},
                "messages": [{"role": "system", "content": "quote"}, {"role": "user", "content": "Lagna?"}],
            },
        ),
    ]


def test_bilingual_prompt_keeps_evidence_separate():
    facts = [{"id": "F1", "en": "Leo", "hi": "सिंह"}]
    passages = [{"id": "r", "text_en": "Sun", "text_hi": "सूर्य", "cite": "book"}]
    for lang, label, sign, planet in [
        ("en", "simple English", "Leo", "Sun"),
        ("hi", "Hindi (Devanagari)", "सिंह", "सूर्य"),
    ]:
        system, user = rag._prompt("Lagna?", facts, passages, lang)
        assert label in system and "NO_SOURCE" in system
        assert user == f"FACTS:\n[F1] {sign}\n\nPASSAGES:\n[r] {planet} (source: book)\n\nQUESTION: Lagna?"


def test_safe_verse_metadata_and_exclusions(monkeypatch):
    verse = dict(id="v1", text="Mars in Aries", work="Work", edition="Ed", chapter="3", verse="2")
    monkeypatch.setattr(
        rag.corpus_mod,
        "load",
        lambda: [verse, dict(verse, id="v2", text="Mars [F1]"), dict(verse, id="v3", work="Injury")],
    )
    docs = rag.documents()
    assert [d for d in docs if d["kind"] == "verse"] == [
        dict(
            id="v1",
            kind="verse",
            title="Work",
            title_hi="Work",
            title_en="Work",
            work="Work",
            edition="Ed",
            locus_hi="अध्याय 3, श्लोक 2",
            locus_en="Chapter 3, Verse 2",
            text_hi="Mars in Aries",
            text_en="Mars in Aries",
            cite="Work (Ed), अध्याय 3, श्लोक 2",
            checked="unchecked",
            search="Mars in Aries",
        )
    ]
    for doc in docs[:-1]:
        rule = rules()[doc["id"]]
        assert doc["kind"] == "rule" and doc["title"] == rule["title_hi"]
        assert doc["checked"] == rule["checked"]
        assert doc["cite"] == rag.citation(rule)
        assert doc["search"] == " ".join(
            rule[k] for k in ("keys", "title_hi", "title_en", "text_hi", "text_en")
        )
        for key in ["text_hi", "text_en"]:
            assert doc[key] == rule[key]


def test_chart_evidence_preserves_dates_signs_and_polarity(chart_1990):
    rows = rag.facts(chart_1990, datetime(2026, 12, 28, tzinfo=UTC))
    assert [f["id"] for f in rows] == [f"F{i}" for i in range(1, 16)]
    assert [f["rule"] for f in rows[:3]] == ["method-houses", "method-lahiri", "bhava-meanings"]
    assert rows[0]["en"] == "The Lagna is Leo"
    assert rows[1]["hi"] == "चंद्र राशि वृषभ, नक्षत्र रोहिणी पद 2"
    assert rows[2]["en"] == "Sun in Cancer, house 12"
    assert rows[6]["en"] == "Jupiter in Cancer, house 12, exalted"
    assert rows[6]["rule"] == "dignity"
    assert rows[8]["hi"] == "शनि धनु राशि में, 5वें भाव में, वक्री"
    assert rows[11]["en"] == (
        "Current Mahadasha Jupiter (2020-09-14 to 2036-09-14), Antardasha Mercury until 2027-08-22"
    )
    assert rows[12]["en"].startswith("None of the checked yogas")
    assert rows[13]["en"] == (
        "Manglik: Mars is in house 9 from the Lagna and 12 from the Moon; Mars is in its own or exaltation sign"
    )
    assert rows[14]["en"] == (
        "No Sade Sati now; the next Sade Sati is 2027-06-03 to 2034-07-13 "
        "(Saturn in Aries, Taurus, Gemini); Saturn is now in Pisces"
    )


def test_retrieval_without_ollama_matches_keyword_search(monkeypatch):
    rag.reload()
    monkeypatch.setattr(rag, "_embed", lambda texts: None)
    assert rag.retrieve("manglik") == rag.retrieve("manglik", semantic=False)
    rag.reload()


def test_embeddings_retry_failure_and_cache_success(monkeypatch):
    rag.reload()
    expected = [[1.0]] * len(rag._index().docs)
    attempts = iter([None, expected])
    monkeypatch.setattr(rag, "_embed", lambda texts: next(attempts))
    try:
        assert rag._embeddings() is None
        assert rag._embeddings() == expected
        assert rag._embeddings() == expected
    finally:
        rag.reload()


@pytest.mark.parametrize("field", ["edition", "page", "proof_url"])
def test_verse_rule_needs_page(monkeypatch, field):
    import tomllib

    rule = dict(id="example", checked="verse", edition="1885", page="12", proof_url="https://example.org")
    monkeypatch.setattr(tomllib, "loads", lambda text: dict(rule=[rule]))
    assert rules.__wrapped__()["example"] == rule
    rule.pop(field)
    with pytest.raises(ValueError, match=field):
        rules.__wrapped__()


def test_unverified_rules():
    for key in ("koota-yoni", "nadi-dosha-cancellation"):
        assert rules()[key]["checked"] == "unchecked"
