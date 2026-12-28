"""Vimshottari Dasha: Mahadasha, Antardasha and Pratyantardasha (BPHS, Vimshottari Dasha chapter).

The balance at birth is the part of the Moon's nakshatra still to run, times its lord's years.
A dasha year is 365.25 days here (the common software choice; some use 365.2422 or 360).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .constants import DASHA_ORDER, DASHA_YEARS, NAK_LORD, NAK_SPAN, PLANET_NAMES

YEAR_DAYS = 365.25
TOTAL_YEARS = 120


@dataclass
class Period:
    lord: str
    start: datetime
    end: datetime
    level: int  # 1 maha, 2 antar, 3 pratyantar
    sub: list[Period] | None = None

    def as_dict(self, depth: int = 2) -> dict:
        d = {
            "lord": self.lord,
            "lord_hi": PLANET_NAMES[self.lord][0],
            "lord_en": PLANET_NAMES[self.lord][1],
            "start": self.start.date().isoformat(),
            "end": self.end.date().isoformat(),
            "level": self.level,
        }
        if self.sub and depth > 1:
            d["sub"] = [s.as_dict(depth - 1) for s in self.sub]
        return d

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment < self.end


def _subdivide(lord: str, start: datetime, years: float, level: int, depth: int) -> list[Period]:
    """Split a period of `lord` lasting `years` among the nine lords, starting from `lord`."""
    i = DASHA_ORDER.index(lord)
    out, cursor = [], start
    for k in range(9):
        sub = DASHA_ORDER[(i + k) % 9]
        length = years * DASHA_YEARS[sub] / TOTAL_YEARS
        end = cursor + timedelta(days=length * YEAR_DAYS)
        p = Period(sub, cursor, end, level)
        if depth > level:
            p.sub = _subdivide(sub, cursor, length, level + 1, depth)
        out.append(p)
        cursor = end
    return out


def balance(moon_longitude: float) -> tuple[str, float, float]:
    """(lord at birth, fraction of the nakshatra already run, years of that dasha left)."""
    n = int(moon_longitude // NAK_SPAN) % 27
    run = (moon_longitude % NAK_SPAN) / NAK_SPAN
    lord = NAK_LORD[n]
    return lord, run, DASHA_YEARS[lord] * (1.0 - run)


def vimshottari(moon_longitude: float, birth: datetime, depth: int = 3) -> list[Period]:
    """Mahadashas from birth for 120 years. The first is the remainder of the birth dasha:
    its antardashas are laid out over the full dasha from its (pre-birth) start."""
    lord, run, _left = balance(moon_longitude)
    full = DASHA_YEARS[lord]
    start = birth - timedelta(days=full * run * YEAR_DAYS)
    i = DASHA_ORDER.index(lord)
    out, cursor = [], start
    for k in range(9):
        md = DASHA_ORDER[(i + k) % 9]
        years = DASHA_YEARS[md]
        end = cursor + timedelta(days=years * YEAR_DAYS)
        p = Period(md, cursor, end, 1)
        if depth >= 2:
            p.sub = _subdivide(md, cursor, years, 2, depth)
        out.append(p)
        cursor = end
    return out


def current(periods: list[Period], moment: datetime) -> list[Period]:
    """The running maha, antar and pratyantar at `moment` (as many levels as were computed)."""
    chain, level = [], periods
    while level:
        found = next((p for p in level if p.contains(moment)), None)
        if not found:
            break
        chain.append(found)
        level = found.sub or []
    return chain
