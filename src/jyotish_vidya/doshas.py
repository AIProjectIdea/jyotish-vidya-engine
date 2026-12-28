"""Mangal (Manglik), Kaal Sarp and Sade Sati checks. Each result says which rule it used, so the
assistant can cite it; the knowledge ids are in knowledge/rules.toml."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from . import ephemeris
from .constants import SIGNS
from .kundli import Kundli

MANGLIK_HOUSES = (1, 2, 4, 7, 8, 12)

KAAL_SARP_NAMES = [  # by Rahu's house 1..12
    ("अनंत", "Anant"),
    ("कुलिक", "Kulik"),
    ("वासुकि", "Vasuki"),
    ("शंखपाल", "Shankhpal"),
    ("पद्म", "Padma"),
    ("महापद्म", "Mahapadma"),
    ("तक्षक", "Takshak"),
    ("कर्कोटक", "Karkotak"),
    ("शंखचूड़", "Shankhchud"),
    ("घातक", "Ghatak"),
    ("विषधर", "Vishdhar"),
    ("शेषनाग", "Sheshnag"),
]


def manglik(k: Kundli) -> dict:
    """Mars in the 1st, 2nd, 4th, 7th, 8th or 12th, counted from the Lagna, the Moon and Venus."""
    mars = k.planets["mars"].sign
    refs = {"lagna": k.lagna.sign, "moon": k.planets["moon"].sign, "venus": k.planets["venus"].sign}
    found = {}
    for ref, sign in refs.items():
        house = (mars - sign) % 12 + 1
        found[ref] = {"house": house, "manglik": house in MANGLIK_HOUSES}
    exceptions = []
    if k.planets["mars"].dignity in ("own", "exalted"):
        exceptions.append(
            {
                "hi": "मंगल स्वराशि या उच्च में है",
                "en": "Mars is in its own or exaltation sign",
                "rule": "manglik-exception-dignity",
            }
        )
    is_manglik = found["lagna"]["manglik"] or found["moon"]["manglik"]
    return {
        "manglik": is_manglik,
        "from": found,
        "exceptions": exceptions,
        "severity": "mild" if is_manglik and exceptions else ("present" if is_manglik else "none"),
        "rule": "manglik-houses",
    }


def kaal_sarp(k: Kundli) -> dict:
    """All seven planets on one side of the Rahu-Ketu axis."""
    rahu = k.planets["rahu"].longitude
    sides = [
        ((k.planets[p].longitude - rahu) % 360.0) < 180.0
        for p in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn")
    ]
    present = all(sides) or not any(sides)
    rahu_house = k.planets["rahu"].house
    name = KAAL_SARP_NAMES[rahu_house - 1]
    return {
        "present": present,
        "type_hi": name[0] if present else "",
        "type_en": name[1] if present else "",
        "rahu_house": rahu_house,
        "rule": "kaal-sarp",
    }


def _saturn_sign(t) -> int:
    return int(ephemeris.sidereal_longitude("saturn", t) // 30) % 12


def _scan_saturn(start: datetime, years: float, step_days: float = 5.0):
    """(datetime, sign) at every Saturn sign change in the window, to about a day."""
    ts = ephemeris.timescale()
    t = ts.from_datetime(start)
    jd, end = t.tt, t.tt + years * 365.25
    cur = _saturn_sign(t)
    changes = []
    while jd < end:
        nxt = jd + step_days
        s = _saturn_sign(ts.tt_jd(nxt))
        if s != cur:
            lo, hi = jd, nxt
            while hi - lo > 0.5:
                mid = (lo + hi) / 2
                if _saturn_sign(ts.tt_jd(mid)) == cur:
                    lo = mid
                else:
                    hi = mid
            changes.append((ts.tt_jd(hi).utc_datetime(), s))
            cur = s
        jd = nxt
    return changes


def sade_sati(moon_sign: int, moment: datetime | None = None) -> dict:
    """Saturn's transit of the 12th, 1st and 2nd signs from the natal Moon sign (7½ years);
    Dhaiya (Kantaka/Ashtama Shani) is its transit of the 4th or 8th."""
    moment = moment or datetime.now(UTC)
    ts = ephemeris.timescale()
    sat = _saturn_sign(ts.from_datetime(moment))
    rel = (sat - moon_sign) % 12 + 1
    phase = {12: 1, 1: 2, 2: 3}.get(rel)
    window = {(moon_sign - 1) % 12, moon_sign, (moon_sign + 1) % 12}
    # Find the start and end of the current (or next) Sade Sati by scanning Saturn's ingresses.
    changes = _scan_saturn(moment - timedelta(days=365.25 * 10), 40.0)
    periods, inside, began = [], False, None
    for when, sign in changes:
        if sign in window and not inside:
            inside, began = True, when
        elif sign not in window and inside:
            periods.append((began, when))
            inside = False
    if inside:
        periods.append((began, None))
    # Saturn's retrograde can step out of the window for a few months; tradition counts the
    # Sade Sati from the first entry to the final exit, so join spans less than ~14 months apart.
    merged: list[tuple] = []
    for p in periods:
        if merged and merged[-1][1] is not None and (p[0] - merged[-1][1]).days < 420:
            merged[-1] = (merged[-1][0], p[1])
        else:
            merged.append(p)
    current = next((p for p in merged if p[0] <= moment and (p[1] is None or moment < p[1])), None)
    upcoming = next((p for p in merged if p[0] > moment), None)

    def fmt(p):
        return (
            None
            if not p
            else {"start": p[0].date().isoformat(), "end": p[1].date().isoformat() if p[1] else None}
        )

    return {
        "active": current is not None,
        "phase": phase,
        "phase_hi": {1: "पहला चरण (उदय)", 2: "दूसरा चरण (शिखर)", 3: "तीसरा चरण (अस्त)"}.get(phase, ""),
        "saturn_sign_hi": SIGNS[sat][0],
        "saturn_sign_en": SIGNS[sat][1],
        "dhaiya": rel in (4, 8),
        "house_from_moon": rel,
        "current": fmt(current),
        "next": fmt(upcoming),
        "rule": "sade-sati",
    }
