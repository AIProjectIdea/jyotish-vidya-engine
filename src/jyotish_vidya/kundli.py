"""Janam Kundli: the D1 chart (whole-sign houses from the Lagna) and the Navamsa (D9)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime

from . import ephemeris
from .constants import (
    DEBILITATION,
    EXALTATION,
    NAK_LORD,
    NAK_SPAN,
    NAKSHATRAS,
    OWN_SIGNS,
    PADA_SPAN,
    PLANET_NAMES,
    PLANETS,
    SIGN_LORD,
    SIGNS,
)


def sign_of(lon: float) -> int:
    return int(lon // 30.0) % 12


def nakshatra_of(lon: float) -> tuple[int, int]:
    """(nakshatra 0..26, pada 1..4)"""
    n = int(lon // NAK_SPAN) % 27
    pada = int((lon % NAK_SPAN) // PADA_SPAN) + 1
    return n, pada


def navamsa_sign(lon: float) -> int:
    """D9 sign: each 3°20' from 0° Aries counts one sign onward (BPHS, Shodashavarga)."""
    return int(lon // PADA_SPAN) % 12


def dms(deg: float) -> str:
    d = int(deg)
    m_full = (deg - d) * 60
    m = int(m_full)
    s = int(round((m_full - m) * 60))
    if s == 60:
        m, s = m + 1, 0
    if m == 60:
        d, m = d + 1, 0
    return f"{d}°{m:02d}'{s:02d}\""


def dignity(planet: str, sign: int) -> str:
    if planet in ("rahu", "ketu"):
        return ""
    if EXALTATION.get(planet) == sign:
        return "exalted"
    if DEBILITATION.get(planet) == sign:
        return "debilitated"
    if sign in OWN_SIGNS.get(planet, []):
        return "own"
    return ""


DIGNITY_HI = {"exalted": "उच्च", "debilitated": "नीच", "own": "स्वगृही", "": ""}


@dataclass
class Placement:
    key: str
    longitude: float
    sign: int
    degree: float
    nakshatra: int
    pada: int
    house: int
    navamsa: int
    retrograde: bool = False
    speed: float = 0.0
    dignity: str = ""

    def as_dict(self) -> dict:
        hi, en, hinglish = PLANET_NAMES[self.key]
        return {
            **asdict(self),
            "name_hi": hi,
            "name_en": en,
            "name_hinglish": hinglish,
            "sign_hi": SIGNS[self.sign][0],
            "sign_en": SIGNS[self.sign][1],
            "degree_dms": dms(self.degree),
            "nakshatra_hi": NAKSHATRAS[self.nakshatra][0],
            "nakshatra_en": NAKSHATRAS[self.nakshatra][1],
            "nakshatra_lord": NAK_LORD[self.nakshatra],
            "navamsa_hi": SIGNS[self.navamsa][0],
            "navamsa_en": SIGNS[self.navamsa][1],
            "dignity_hi": DIGNITY_HI[self.dignity],
            "sign_lord": SIGN_LORD[self.sign],
        }


@dataclass
class Kundli:
    birth: datetime
    lat: float
    lon: float
    place: str
    ayanamsa: float
    lagna: Placement
    planets: dict[str, Placement] = field(default_factory=dict)

    def house_of(self, planet: str) -> int:
        return self.planets[planet].house

    def occupants(self, house: int) -> list[str]:
        return [p for p, pl in self.planets.items() if pl.house == house]

    def sign_occupants(self, sign: int) -> list[str]:
        return [p for p, pl in self.planets.items() if pl.sign == sign]

    @property
    def moon_sign(self) -> int:
        return self.planets["moon"].sign

    def as_dict(self) -> dict:
        houses = []
        for h in range(1, 13):
            sign = (self.lagna.sign + h - 1) % 12
            houses.append(
                {
                    "house": h,
                    "sign": sign,
                    "sign_hi": SIGNS[sign][0],
                    "sign_en": SIGNS[sign][1],
                    "lord": SIGN_LORD[sign],
                    "planets": self.occupants(h),
                }
            )
        moon = self.planets["moon"]
        return {
            "birth": self.birth.isoformat(),
            "place": self.place,
            "lat": self.lat,
            "lon": self.lon,
            "ayanamsa": {
                "name": "Lahiri (Chitrapaksha)",
                "degrees": self.ayanamsa,
                "dms": dms(self.ayanamsa),
            },
            "lagna": self.lagna.as_dict(),
            "planets": {k: v.as_dict() for k, v in self.planets.items()},
            "houses": houses,
            "rashi": {"sign": moon.sign, "hi": SIGNS[moon.sign][0], "en": SIGNS[moon.sign][1]},
            "nakshatra": {
                "index": moon.nakshatra,
                "hi": NAKSHATRAS[moon.nakshatra][0],
                "en": NAKSHATRAS[moon.nakshatra][1],
                "pada": moon.pada,
                "lord": NAK_LORD[moon.nakshatra],
            },
            "method": "Sidereal, Lahiri ayanamsa, NASA JPL DE440s via Skyfield, whole-sign houses, mean nodes",
        }


def _placement(key: str, lon: float, lagna_sign: int, retro: bool = False, speed: float = 0.0) -> Placement:
    sign = sign_of(lon)
    n, pada = nakshatra_of(lon)
    return Placement(
        key=key,
        longitude=lon,
        sign=sign,
        degree=lon % 30.0,
        nakshatra=n,
        pada=pada,
        house=(sign - lagna_sign) % 12 + 1,
        navamsa=navamsa_sign(lon),
        retrograde=retro,
        speed=speed,
        dignity=dignity(key, sign),
    )


def compute(birth: datetime, lat: float, lon: float, place: str = "") -> Kundli:
    """birth must carry its time zone."""
    t = ephemeris.to_time(birth)
    asc = ephemeris.ascendant_sidereal(t, lat, lon)
    lagna_sign = sign_of(asc)
    lagna = _placement("lagna", asc, lagna_sign)
    k = Kundli(birth=birth, lat=lat, lon=lon, place=place, ayanamsa=ephemeris.ayanamsa(t), lagna=lagna)
    for name, b in ephemeris.all_bodies(t).items():
        k.planets[name] = _placement(name, b.longitude, lagna_sign, b.retrograde, b.speed)
    assert list(k.planets) == PLANETS
    return k
