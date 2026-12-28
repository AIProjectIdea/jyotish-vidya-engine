from datetime import date

from jyotish_vidya import panchang, rashifal

DELHI = (28.6139, 77.2090)


def test_delhi_28_dec_2026():
    p = panchang.compute(date(2026, 12, 28), *DELHI, "Asia/Kolkata", "Delhi")
    assert (p["sunrise"], p["sunset"]) == ("07:12", "17:32")
    assert (p["tithi"]["paksha_en"], p["tithi"]["en"], p["tithi"]["ends_hm"]) == (
        "Krishna",
        "Panchami",
        "14:58",
    )
    assert (p["nakshatra"]["en"], p["nakshatra"]["ends_hm"]) == ("Magha", "16:33")
    assert (p["yoga"]["en"], p["karana"]["en"], p["vara"]["en"]) == ("Priti", "Taitila", "Monday")
    assert (p["month"]["amanta_en"], p["month"]["purnimanta_en"]) == ("Margashirsha", "Pausha")
    assert p["samvat"] == {"vikram": 2083, "shaka": 1948}
    assert p["rahu_kaal"] == {"start": "08:30", "end": "09:47"}  # Monday: 2nd eighth of the day
    assert p["abhijit"] == {"start": "12:01", "end": "12:43"}


def test_diwali_2026_is_kartik_amavasya():
    # 8 Nov 2026: Chaturdashi at sunrise, Amavasya from late morning; Ashwin (amanta) = Kartik (purnimanta).
    p = panchang.compute(date(2026, 11, 8), *DELHI)
    assert p["tithi"]["en"] == "Chaturdashi" and p["tithi"]["paksha_en"] == "Krishna"
    assert (p["month"]["amanta_en"], p["month"]["purnimanta_en"]) == ("Ashwin", "Kartik")


def test_rashifal_daily_and_week():
    d = rashifal.daily(1, date(2026, 12, 28))
    assert 0 <= d["stars"] <= 5 and d["lines"][0]["planet"] == "moon"
    assert all(line["rule"].startswith("gochar-") and 1 <= line["house"] <= 12 for line in d["lines"])
    w = rashifal.span(1, date(2026, 12, 28), 7)
    assert w["end"] == "2027-01-03"
    assert not set(w["good_days"]) & set(w["careful_days"])


def test_every_transit_line_is_safe():
    from jyotish_vidya.guard import barred_outcome

    for planet in rashifal.AREA:
        for house in range(1, 13):
            line = rashifal._line(planet, house)
            for lang in ("en", "hi"):
                assert not barred_outcome(line[lang]), line
