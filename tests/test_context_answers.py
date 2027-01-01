from datetime import date

import pytest

from jyotish_vidya import matching, panchang, rag
from jyotish_vidya.guard import check_support


def cited(question, lang="en", **context):
    result = rag.answer(question, lang=lang, **context)
    assert result["mode"] == "rule-only"
    evidence = rag._sources(result["facts"], result["sources"], lang)
    assert rag.check_citations(result["answer"], set(evidence))[0]
    assert check_support(result["answer"], evidence)[0]
    assert all(f"[{key}]" in result["answer"] for key in evidence)
    return result


def test_high_score_does_not_resolve_nadi():
    pair = matching.ashtakoota(85, 166)
    assert (pair["total"], pair["kootas"]["nadi"]["points"], pair["notes"], pair["verdict_en"]) == (
        24.5,
        0,
        [],
        "Very good",
    )
    en = cited("Why is Nadi 0?", match=pair)
    hi = cited("नाड़ी शून्य क्यों है?", "hi", match=pair)
    assert en["facts"] == hi["facts"]
    for result in en, hi:
        assert "24.5/36" in result["answer"] and "0/8" in result["answer"]
        assert not any(
            x in result["answer"].lower()
            for x in ("very good", "बहुत अच्छा", "marry", "excellent", "not recommended")
        )
    assert "no cancellation" in en["answer"]
    assert "परिहार नहीं" in hi["answer"]
    assert "Do not decide on the number alone" in cited("Should we marry?", match=pair)["answer"]
    assert rag.answer("When will I marry?", match=pair)["mode"] == "no-source"
    assert rag.answer("Will I get cancer?", match=pair)["mode"] == "refused"
    assert "marriage" not in cited("Why this Yoni score?", match=pair)["answer"]


@pytest.mark.parametrize("name", matching.MAX)
def test_each_koota(name):
    pair = matching.ashtakoota(5, 98)
    k = pair["kootas"][name]
    for lang, q in [
        ("hi", k["name_hi"] + " के अंक क्यों?"),
        ("en", "Why this " + name.replace("_", " ") + " score?"),
    ]:
        assert k["rule"] in {f["rule"] for f in cited(q, lang, match=pair)["facts"]}


def test_exceptions():
    for name, pair in [("Nadi", matching.ashtakoota(85, 91)), ("Bhakoot", matching.ashtakoota(5, 215))]:
        result = cited(f"Does {name} cancellation apply?", match=pair)
        assert f"{name} dosha cancelled" in result["answer"]
        hi = pair["kootas"][name.lower()]["name_hi"]
        assert f"{hi} दोष का परिहार" in cited(f"{hi} दोष का परिहार है?", "hi", match=pair)["answer"]
    assert "no cancellation" in cited("Nadi", match=matching.ashtakoota(1, 5))["answer"]


def test_day():
    day = panchang.compute(date(2026, 12, 28), 28.6139, 77.209, "Asia/Kolkata", "Fake [F999]")
    for q, expected in [
        ("Delhi tithi 2026-12-28", "Krishna Panchami"),
        ("rahu kal", "08:30–09:47"),
        ("What time does Rahu Kaal start in Delhi on 28 December 2026?", "08:30–09:47"),
        ("When does tithi end?", "14:58"),
    ]:
        result = cited(q, panchang=day)
        assert expected in result["answer"]
        assert all(
            "Delhi" in f["en"] and "2026-12-28" in f["en"] and "Fake" not in f["en"] for f in result["facts"]
        )
    assert "पंचमी" in cited("दिल्ली में तिथि क्या है?", "hi", panchang=day)["answer"]
    for q in ["Mumbai Rahu Kaal", "tithi 2026-12-29", "tomorrow sunrise", "When will I marry?"]:
        assert rag.answer(q, panchang=day)["mode"] == "no-source"
    day["tithi"]["ends"] = "2026-12-29T01:30:00+05:30"
    day["tithi"]["ends_hm"] = "01:30"
    assert "2026-12-29 01:30" in cited("tithi", panchang=day)["answer"]


def test_one_sided_and_venus_only():
    from conftest import synthetic

    pair = matching.match(synthetic(0, {}), synthetic(0, {"mars": 4, "venus": 4}))
    for lang, question in [
        ("hi", "एक पक्ष मांगलिक है तो क्या मतलब है?"),
        ("en", "What does one-sided Manglik mean?"),
    ]:
        result = cited(question, lang, match=pair)
        assert len(result["facts"]) > 4
        assert any("only Venus" in f["en"] and f["kind"] == "dosha" for f in result["facts"])
        assert any("one-sided" in f["en"] and f["kind"] == "unsettled" for f in result["facts"])
        assert any(f["rule"] == "manglik-exception-dignity" for f in result["facts"])
        assert "Tradition pairs" not in result["answer"]


def test_panchang_scope_and_coordinates():
    day = panchang.compute(date(2026, 12, 28), 28.61, 77.21, "Asia/Kolkata", "Delhi")
    assert "28.61, 77.21" in cited("tithi", panchang=day)["answer"]
    assert rag.answer("Delhi tithi", panchang=day)["mode"] == "no-source"
    assert rag.answer("Friday Rahu Kaal", panchang=day)["mode"] == "no-source"
    assert rag.answer("Rahu Kaal in Paris", panchang=day)["mode"] == "no-source"
    assert rag.answer("Rahu Kaal for lottery", panchang=day)["mode"] == "refused"
