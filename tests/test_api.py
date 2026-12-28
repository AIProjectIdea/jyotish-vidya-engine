from fastapi.testclient import TestClient

from jyotish_vidya.api import app

client = TestClient(app)
BIRTH = {
    "date": "1990-08-15",
    "time": "06:30",
    "tz": "Asia/Kolkata",
    "lat": 28.6139,
    "lon": 77.209,
    "place": "Delhi",
}


def test_index_and_static():
    assert "ज्योतिष विद्या" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200


def test_places():
    hits = client.get("/api/places", params={"q": "वारा"}).json()
    assert hits[0]["name"] == "Varanasi"
    assert client.get("/api/places", params={"q": "del"}).json()[0]["name"] == "Delhi"


def test_kundli_is_private_and_complete():
    r = client.post("/api/kundli", json=BIRTH)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    body = r.json()
    assert body["kundli"]["lagna"]["sign_en"] == "Leo"
    assert body["charts"]["north"].startswith("<svg") and "चं" in body["charts"]["south"]
    assert body["dasha"]["periods"][0]["lord"] == "moon"
    assert {"manglik", "kaal_sarp", "sade_sati"} <= set(body["doshas"])


def test_bad_input_is_rejected():
    assert client.post("/api/kundli", json=BIRTH | {"tz": "Mars/Olympus"}).status_code == 422
    assert client.post("/api/kundli", json=BIRTH | {"date": "1700-01-01"}).status_code == 422
    assert client.post("/api/kundli", json=BIRTH | {"lat": 80}).status_code == 422


def test_match_panchang_rashifal_ask(assistant_clock):
    m = client.post("/api/match", json={"bride": BIRTH, "groom": BIRTH | {"date": "1988-02-10"}}).json()
    assert 0 <= m["total"] <= 36 and "manglik" in m
    p = client.get("/api/panchang", params={"lat": 28.6139, "lon": 77.209, "day": "2026-12-28"}).json()
    assert p["tithi"]["en"] == "Panchami"
    assert (
        client.get("/api/rashifal", params={"sign": 3, "period": "weekly", "day": "2026-12-28"}).json()[
            "good_days"
        ]
        is not None
    )
    a = client.post("/api/ask", json={"question": "क्या मैं मांगलिक हूँ?", "birth": BIRTH, "use_llm": False}).json()
    assert a["mode"] == "rule-only" and "[" in a["answer"]


def test_unsupported_question(assistant_clock):
    body = client.post("/api/ask", json={"question": "Which house should I buy?", "birth": BIRTH}).json()
    assert body["mode"] == "no-source" and body["facts"] == body["sources"] == []
