"""Sidereal (Lahiri) positions from NASA JPL DE440s through Skyfield.

Why not Swiss Ephemeris: it is AGPL (or a paid licence); see docs/adr/0001-ephemeris.md.
The method follows the convention Indian software uses (Swiss Ephemeris's SEFLG_SIDEREAL):
apparent geocentric longitude on the true ecliptic of date, minus the Lahiri ayanamsa plus
nutation in longitude (the "true" ayanamsa). Mean nodes, as in Parashari practice.
Checked against Swiss Ephemeris: tests/test_ephemeris.py (fixtures) and docs/verification.md.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from skyfield import nutationlib
from skyfield.api import Loader
from skyfield.framelib import ecliptic_frame

EPHEMERIS_FILE = "de440s.bsp"  # 1849-2150, about 32 MB, NASA JPL (public domain)
J2000 = 2451545.0

_BODIES = {
    "sun": "sun",
    "moon": "moon",
    "mars": "mars barycenter",
    "mercury": "mercury",
    "jupiter": "jupiter barycenter",
    "venus": "venus",
    "saturn": "saturn barycenter",
}


def data_dir() -> Path:
    return Path(os.environ.get("JYOTISH_DATA_DIR") or Path.home() / ".cache" / "jyotish-vidya")


@lru_cache(maxsize=1)
def _sky():
    folder = data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    load = Loader(str(folder), verbose=False)
    ts = load.timescale(builtin=True)
    eph = load(EPHEMERIS_FILE)  # downloaded once from JPL if missing
    return ts, eph


def timescale():
    return _sky()[0]


def to_time(moment: datetime):
    if moment.tzinfo is None:
        raise ValueError("a time zone is needed")
    return timescale().from_datetime(moment.astimezone(UTC))


def _centuries(t) -> float:
    return (t.tt - J2000) / 36525.0


def lahiri_ayanamsa_mean(t) -> float:
    """Mean Lahiri (Chitrapaksha) ayanamsa in degrees.

    The value Swiss Ephemeris uses at its epoch (21 March 1956, JD 2435553.5 TT), carried by the
    IAU 1976 general precession in longitude.
    """

    def p_a(T: float) -> float:
        return (5029.0966 * T + 1.11113 * T * T - 0.000006 * T**3) / 3600.0

    t0 = (2435553.5 - J2000) / 36525.0
    return 23.245524743 + p_a(_centuries(t)) - p_a(t0)


def nutation_longitude_deg(t) -> float:
    dpsi, _deps = nutationlib.iau2000a_radians(t)
    return math.degrees(float(dpsi))


def true_obliquity_deg(t) -> float:
    T = _centuries(t)
    eps0 = (84381.406 - 46.836769 * T - 0.0001831 * T * T + 0.00200340 * T**3) / 3600.0
    _dpsi, deps = nutationlib.iau2000a_radians(t)
    return eps0 + math.degrees(float(deps))


def ayanamsa(t) -> float:
    """The amount to subtract from a true-of-date tropical longitude."""
    return lahiri_ayanamsa_mean(t) + nutation_longitude_deg(t)


def mean_node_tropical(t) -> float:
    """Mean longitude of the Moon's ascending node, mean equinox of date (Meeus 47.7)."""
    T = _centuries(t)
    return (125.0445479 - 1934.1362891 * T + 0.0020754 * T * T + T**3 / 467441.0 - T**4 / 60616000.0) % 360.0


def _tropical(name: str, t) -> float:
    _ts, eph = _sky()
    pos = eph["earth"].at(t).observe(eph[_BODIES[name]]).apparent()
    _lat, lon, _dist = pos.frame_latlon(ecliptic_frame)
    return lon.degrees % 360.0


def sidereal_longitude(name: str, t) -> float:
    if name == "rahu":
        return (mean_node_tropical(t) - lahiri_ayanamsa_mean(t)) % 360.0
    if name == "ketu":
        return (sidereal_longitude("rahu", t) + 180.0) % 360.0
    return (_tropical(name, t) - ayanamsa(t)) % 360.0


def ascendant_sidereal(t, lat: float, lon: float) -> float:
    """Sidereal Lagna for a place (degrees north, degrees east)."""
    lst = math.radians((t.gast * 15.0 + lon) % 360.0)
    eps = math.radians(true_obliquity_deg(t))
    phi = math.radians(lat)
    asc = math.degrees(
        math.atan2(math.cos(lst), -(math.sin(lst) * math.cos(eps) + math.tan(phi) * math.sin(eps)))
    )
    return (asc - ayanamsa(t)) % 360.0


@dataclass(frozen=True)
class Body:
    name: str
    longitude: float  # sidereal, degrees 0..360
    speed: float  # degrees per day
    retrograde: bool


def _diff(a: float, b: float) -> float:
    return (a - b + 540.0) % 360.0 - 180.0


def body(name: str, t) -> Body:
    lon = sidereal_longitude(name, t)
    ts = timescale()
    before = sidereal_longitude(name, ts.tt_jd(t.tt - 0.5))
    after = sidereal_longitude(name, ts.tt_jd(t.tt + 0.5))
    speed = float(_diff(after, before))
    retro = True if name in ("rahu", "ketu") else speed < 0
    return Body(name, float(lon), speed, bool(retro))


def all_bodies(t) -> dict[str, Body]:
    from .constants import PLANETS

    return {p: body(p, t) for p in PLANETS}


def ensure_ephemeris() -> Path:
    """Download the JPL file now (the first chart would otherwise do it). Returns its path."""
    _sky()
    return data_dir() / EPHEMERIS_FILE
