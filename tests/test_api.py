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


def test_model_status_checks_installed_tags(monkeypatch):
    import io
    import json

    from jyotish_vidya import rag

    monkeypatch.setattr(rag, "LLM_MODEL", "qwen3:14b")
    monkeypatch.setattr(rag, "EMBED_MODEL", "bge-m3")
    tags = []

    def get(url, timeout):
        assert url.endswith("/api/tags") and timeout <= 2
        if tags is None:
            raise ConnectionRefusedError
        return io.BytesIO(json.dumps({"models": [{"name": tag} for tag in tags]}).encode())

    monkeypatch.setattr(rag.urllib.request, "urlopen", get)
    for tags, active, size in [
        (None, False, 10.5),
        ([], False, 10.5),
        (["bge-m3:latest"], False, 9.3),
        (["qwen3:14b"], True, 1.2),
        (["qwen3:14b", "bge-m3:latest"], True, 0),
    ]:
        status = client.get("/api/model").json()
        assert status["in_use"] is active
        assert status["size_gb"] == size
        assert status["reachable"] == (tags is not None)
    assert client.post("/api/model").status_code == 405


def test_offline_hindi_start(monkeypatch):
    import socket

    from jyotish_vidya import ephemeris

    def offline(*args, **kwargs):
        raise AssertionError("unexpected network connection")

    monkeypatch.setattr(socket, "create_connection", offline)
    ephemeris._sky.cache_clear()
    assert ephemeris.ensure_ephemeris().exists()
    assert ephemeris.timescale()
    page = client.get("/").text
    assert '<html lang="hi">' in page and 'id="model-status"' in page
    script = client.get("/static/app.js").text
    assert "/api/model" in script and "get-model.bat" in script
    for asset in (page, script, client.get("/static/style.css").text):
        assert "https://" not in asset and "http://" not in asset
