"""Positions agree with Swiss Ephemeris (Lahiri, mean node) to arcseconds.

The reference values in fixtures/swiss_ephemeris.json were made once with pyswisseph (Moshier),
which is a test oracle only and not a dependency (docs/adr/0001-ephemeris.md). A 300-date sweep
over 1900-2100 is in docs/verification.md.
"""

import json
from pathlib import Path

import pytest

from jyotish_vidya import ephemeris

CASES = json.loads((Path(__file__).parent / "fixtures" / "swiss_ephemeris.json").read_text(encoding="utf-8"))[
    "cases"
]
# arcseconds: the Moon moves fast and Moshier's own Moon is good to a few arcseconds
LIMIT = {"moon": 12.0, "lagna": 10.0}


def arcsec(a: float, b: float) -> float:
    return abs((a - b + 540.0) % 360.0 - 180.0) * 3600.0


@pytest.mark.parametrize("case", CASES, ids=[c["label"] for c in CASES])
def test_positions_match_swiss_ephemeris(case):
    y, m, d, h = case["utc"]
    t = ephemeris.timescale().ut1(y, m, d, h)
    assert arcsec(ephemeris.lahiri_ayanamsa_mean(t), case["ayanamsa_mean"]) < 1.0
    for name in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu"):
        assert arcsec(ephemeris.sidereal_longitude(name, t), case[name]) < LIMIT.get(name, 3.0), name
    assert arcsec(ephemeris.ascendant_sidereal(t, case["lat"], case["lon"]), case["lagna"]) < LIMIT["lagna"]


def test_ketu_is_opposite_rahu():
    t = ephemeris.timescale().utc(2026, 12, 28)
    assert (
        arcsec(ephemeris.sidereal_longitude("ketu", t), ephemeris.sidereal_longitude("rahu", t) + 180) < 1e-6
    )


def test_retrograde_flag():
    # Mercury was retrograde on 2026-03-05 (stationary late February to late March 2026).
    t = ephemeris.timescale().utc(2026, 3, 5)
    assert ephemeris.body("mercury", t).retrograde
    assert not ephemeris.body("sun", t).retrograde
    assert ephemeris.body("rahu", t).retrograde
