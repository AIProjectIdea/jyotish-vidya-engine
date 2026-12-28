from datetime import UTC, datetime, timedelta

import pytest

from conftest import synthetic
from jyotish_vidya import dasha, doshas, kundli, yogas
from jyotish_vidya.constants import DASHA_YEARS, NAK_SPAN


# ---------- kundli ----------
def test_nakshatra_pada_and_navamsa():
    assert kundli.nakshatra_of(0.0) == (0, 1)
    assert kundli.nakshatra_of(NAK_SPAN - 0.001) == (0, 4)
    assert kundli.nakshatra_of(359.999) == (26, 4)
    # D9: Aries 0-3°20' is Aries navamsa, Taurus 0° starts at Capricorn, Gemini 0° at Libra.
    assert kundli.navamsa_sign(1.0) == 0
    assert kundli.navamsa_sign(30.5) == 9
    assert kundli.navamsa_sign(60.5) == 6
    assert kundli.navamsa_sign(90.5) == 3


def test_dms():
    assert kundli.dms(5.976) == "5°58'34\""
    assert kundli.dms(29.99999) == "30°00'00\""


def test_sample_chart(chart_1990):
    k = chart_1990
    assert k.lagna.sign == 4  # Leo
    assert (k.planets["moon"].sign, k.planets["moon"].nakshatra) == (1, 3)  # Taurus, Rohini
    assert k.planets["jupiter"].dignity == "exalted"
    assert k.planets["mars"].dignity == "own"
    assert k.planets["sun"].house == 12  # Cancer from a Leo Lagna
    assert all(1 <= p.house <= 12 for p in k.planets.values())
    d = k.as_dict()
    assert d["rashi"]["en"] == "Taurus" and len(d["houses"]) == 12


# ---------- dasha ----------
def test_vimshottari_spans_120_years_and_antardashas_fit(chart_1990):
    periods = dasha.vimshottari(chart_1990.planets["moon"].longitude, chart_1990.birth, depth=3)
    assert [p.lord for p in periods][0] == "moon"  # Rohini is ruled by the Moon
    total_days = (periods[-1].end - periods[0].start).total_seconds() / 86400
    assert abs(total_days - 120 * dasha.YEAR_DAYS) < 1
    for md in periods:
        assert md.sub[0].lord == md.lord
        assert abs((md.sub[-1].end - md.end).total_seconds()) < 60
        assert md.sub[0].sub[0].lord == md.lord
    assert periods[0].start <= chart_1990.birth < periods[0].end


def test_balance():
    lord, run, left = dasha.balance(NAK_SPAN * 2.5)  # half way through Krittika (Sun)
    assert lord == "sun" and abs(run - 0.5) < 1e-9 and abs(left - DASHA_YEARS["sun"] / 2) < 1e-9


def test_current_chain(chart_1990):
    periods = dasha.vimshottari(chart_1990.planets["moon"].longitude, chart_1990.birth, depth=3)
    chain = dasha.current(periods, chart_1990.birth + timedelta(days=1))
    assert len(chain) == 3 and chain[0].lord == "moon"


# ---------- yogas ----------
def test_mahapurusha_and_gajakesari():
    # Leo Lagna; Mars in Scorpio (own, 4th house); Jupiter in Aquarius, 7th from a Leo Moon.
    k = synthetic(4, {"mars": 7, "moon": 4, "jupiter": 10, "sun": 0, "mercury": 2})
    keys = {y["key"] for y in yogas.detect(k)}
    assert "ruchaka" in keys and "gajakesari" in keys
    assert all(y["rule"].startswith("yoga-") for y in yogas.detect(k))


def test_kemadruma_and_its_cancellation():
    # Taurus Lagna, Moon alone in Cancer: nothing but Sun/Mercury (which do not count) in Gemini or Leo,
    # and no planet in a kendra from the Lagna (Taurus, Leo, Scorpio, Aquarius) -> Kemadruma.
    alone = {"moon": 3, "sun": 5, "mercury": 5, "mars": 8, "jupiter": 8, "venus": 11, "saturn": 11, "rahu": 1}
    assert "kemadruma" in {y["key"] for y in yogas.detect(synthetic(1, alone))}
    # Mars moved to Scorpio, the 7th from the Lagna (a kendra): cancelled.
    assert "kemadruma" not in {y["key"] for y in yogas.detect(synthetic(1, alone | {"mars": 7}))}
    # Jupiter moved to Leo, next to the Moon: no Kemadruma at all.
    assert "kemadruma" not in {y["key"] for y in yogas.detect(synthetic(1, alone | {"jupiter": 4}))}


def test_budhaditya():
    k = synthetic(0, {"sun": 5, "mercury": 5})
    assert "budhaditya" in {y["key"] for y in yogas.detect(k)}


# ---------- doshas ----------
@pytest.mark.parametrize(
    "mars_house,expected",
    [(1, True), (2, True), (3, False), (4, True), (7, True), (8, True), (9, False), (12, True)],
)
def test_manglik_houses(mars_house, expected):
    # Aries Lagna and Moon in Gemini; Mars placed by house from the Lagna, from the Moon it differs.
    k = synthetic(0, {"mars": mars_house - 1, "moon": 0, "venus": 0})
    assert doshas.manglik(k)["from"]["lagna"]["manglik"] is expected


def test_kaal_sarp():
    # Rahu in Aries, everything else in Taurus..Virgo: all on one side.
    k = synthetic(
        0, {"rahu": 0, "sun": 1, "moon": 2, "mars": 3, "mercury": 1, "jupiter": 4, "venus": 5, "saturn": 2}
    )
    r = doshas.kaal_sarp(k)
    assert r["present"] and r["type_en"] == "Anant"
    k = synthetic(0, {"rahu": 0, "sun": 1, "moon": 8})
    assert not doshas.kaal_sarp(k)["present"]


def test_sade_sati_spans_about_seven_and_a_half_years():
    r = doshas.sade_sati(1, datetime(2026, 12, 28, tzinfo=UTC))  # Taurus Moon
    assert not r["active"] and r["next"]["start"].startswith("2027")
    start, end = (datetime.fromisoformat(r["next"][k]) for k in ("start", "end"))
    assert 6.5 < (end - start).days / 365.25 < 8.5
    r = doshas.sade_sati(11, datetime(2026, 12, 28, tzinfo=UTC))  # Pisces Moon, Saturn in Pisces
    assert r["active"] and r["phase"] == 2
