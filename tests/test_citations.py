import re

from fastapi.testclient import TestClient

from jyotish_vidya import rag, yogas
from jyotish_vidya.api import WEB, app
from jyotish_vidya.knowledge import CHECK_HI, corpus, rules

client = TestClient(app)
BIRTH = {"date": "1990-08-15", "time": "06:30", "lat": 28.6139, "lon": 77.209}
NOTE = "इस बात के पीछे कोई जाँचा हुआ श्लोक नहीं है।"


def source(cid):
    response = client.get("/api/source", params={"id": cid})
    assert response.status_code == 200, cid
    record = response.json()
    assert record["id"] == cid
    return record


def test_rule_sources():
    assert client.get("/api/source?id=missing").status_code == 404
    for cid, rule in rules().items():
        record = source(cid)
        assert record["kind"] == "rule"
        assert record["work"] == rule["source"]
        assert record["checked"] == rule["checked"]
        assert record["checked_hi"] == CHECK_HI[rule["checked"]]
        warn = rule["checked"] in {"tradition", "unchecked", "method"}
        assert record["note_hi"] == (NOTE if warn else "")
        assert bool(record["note_en"]) == warn
        for lang in ("hi", "en"):
            assert record[f"title_{lang}"] == rule[f"title_{lang}"]
            assert record[f"text_{lang}"] == rule[f"text_{lang}"]
            assert record[f"locus_{lang}"] == rule["locus"]


def test_repeated_verses(tmp_path, monkeypatch, manifest):
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    src = tmp_path / "verses.txt"
    src.write_text("[page 1]\nChapter २\n१. पहला उदाहरण।\n१. दूसरा उदाहरण।", encoding="utf-8")
    corpus.add(src, manifest(src))
    rag.reload()
    try:
        ids = ["work-edition:२.१", "work-edition:२.१-2"]
        assert rag.check_citations(f"संदर्भ [{ids[0]}] [{ids[1]}]।", set(ids))[0]
        assert rag.check_support(f"पहला उदाहरण [{ids[0]}]।", {ids[0]: "पहला उदाहरण।"})[0]
        for cid, text in zip(ids, ["पहला उदाहरण।", "दूसरा उदाहरण।"], strict=True):
            record = source(cid)
            assert record["kind"] == "verse" and record["checked"] == "unchecked"
            assert record["text_hi"] == record["text_en"] == text
            assert "२" in record["locus_hi"] and "१" in record["locus_en"]
            assert record["work"] == "Work" and record["edition"] == "Edition"
        answer = client.post("/api/ask", json={"question": "उदाहरण", "use_llm": False}).json()
        assert [s for s in answer["sources"] if s["kind"] == "verse"] == [source(i) for i in ids]
    finally:
        rag.reload()


def response_rules(response):
    response.raise_for_status()
    data = response.json()
    assert data
    return rule_ids(data)


def rule_ids(data):
    if isinstance(data, dict):
        for key, value in data.items():
            if key in {"rule", "rule_days"}:
                yield value
            else:
                yield from rule_ids(value)
    elif isinstance(data, list):
        for item in data:
            yield from rule_ids(item)


def test_screen_citations_resolve():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    ids = set(re.findall(r'cite\("([^"]+)"\)', js))
    assert {"panchang-five", "method-lahiri", "vimshottari"} <= ids
    ids.update(f"yoga-{key}" for key, *_ in yogas.MAHAPURUSHA.values())
    ids.update(
        {
            "yoga-gajakesari",
            "yoga-budhaditya",
            "yoga-chandra-mangala",
            "yoga-kemadruma",
            "yoga-neecha-bhanga",
            "nadi-dosha-cancellation",
            "bhakoot-dosha-cancellation",
            "manglik-exception-dignity",
            "kaal-sarp",
            "method-houses",
            "bhava-meanings",
            "dignity",
        }
    )
    ids.update(response_rules(client.post("/api/kundli", json=BIRTH)))
    ids.update(response_rules(client.post("/api/match", json={"bride": BIRTH, "groom": BIRTH})))
    ids.update(response_rules(client.get("/api/panchang", params={"lat": 28.6, "lon": 77.2})))
    for sign in range(12):
        ids.update(response_rules(client.get("/api/rashifal", params={"sign": sign, "period": "weekly"})))
    for cid in ids:
        assert source(cid)["text_hi"]
    assert js.count('class="cite"') == 1
    assert "data-cite=" in js


def test_ask_citations_resolve(assistant_clock):
    ids = set()
    for question in ("Am I Manglik?", "Should I invest?"):
        answer = client.post("/api/ask", json={"question": question, "birth": BIRTH, "use_llm": False}).json()
        ids.update(rule_ids(answer))
        if question == "Am I Manglik?":
            assert answer["facts"] and answer["mode"] == "rule-only"
        else:
            assert answer["mode"] == "refused"
        assert answer["sources"]
        for record in answer["sources"]:
            assert record == source(record["id"])
        supplied = {s["id"] for s in answer["sources"] + answer["facts"]}
        assert set(re.findall(r"\[([^\]]+)\]", answer["answer"])) <= supplied
    for cid in ids:
        assert source(cid)["text_hi"]


def test_disclaimer_is_resolvable_but_never_retrieved():
    result = rag.answer("Meri sehat kaisi rahegi?", use_llm=False)
    assert result["mode"] == "refused"
    assert result["sources"] == [source("disclaimer")]
    assert all(d["id"] != "disclaimer" for d in rag.documents())


def test_context_citations_resolve():
    for question, context in [
        ("Nadi", {"match": {"bride": BIRTH, "groom": BIRTH}}),
        ("panchang", {"panchang": {"day": "2026-12-28", "lat": 28.6139, "lon": 77.209}}),
    ]:
        answer = client.post("/api/ask", json={"question": question, **context}).json()
        assert answer["facts"]
        for fact in answer["facts"]:
            assert source(fact["rule"])["text_en"]
        for record in answer["sources"]:
            assert record == source(record["id"])
