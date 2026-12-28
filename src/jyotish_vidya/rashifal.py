"""Rashifal (daily, weekly, monthly) by Moon sign, from the real transits (gochar).

Not generic sun-sign text: each line comes from where a planet actually is from the reader's
Moon sign, with the rule it rests on (Phaladeepika, Adhyaya 26). Weekly and monthly use the
slow planets and the Moon's houses over the period.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from . import ephemeris
from .constants import PLANET_NAMES, SIGNS

GOOD_HOUSES = {
    "sun": {3, 6, 10, 11},
    "moon": {1, 3, 6, 7, 10, 11},
    "mars": {3, 6, 11},
    "mercury": {2, 4, 6, 8, 10, 11},
    "jupiter": {2, 5, 7, 9, 11},
    "venus": {1, 2, 3, 4, 5, 8, 9, 11, 12},
    "saturn": {3, 6, 11},
    "rahu": {3, 6, 11},
    "ketu": {3, 6, 11},
}
WEIGHT = {
    "moon": 3,
    "sun": 1,
    "mars": 1,
    "mercury": 1,
    "venus": 1,
    "jupiter": 2,
    "saturn": 2,
    "rahu": 1,
    "ketu": 1,
}
AREA = {  # (hi good, hi caution, en good, en caution)
    "sun": (
        "मान-सम्मान और स्वास्थ्य अच्छा रहेगा",
        "थकान और अधिकारियों से मतभेद से बचें",
        "standing and health are good",
        "avoid fatigue and friction with authority",
    ),
    "moon": (
        "मन प्रसन्न रहेगा, काम बनेंगे",
        "मन अशांत रह सकता है, खर्च पर नियंत्रण रखें",
        "a contented mind; things get done",
        "the mind may be restless; watch spending",
    ),
    "mars": (
        "साहस और ऊर्जा से सफलता मिलेगी",
        "क्रोध और जल्दबाज़ी से बचें",
        "courage and energy bring success",
        "avoid anger and haste",
    ),
    "mercury": (
        "व्यापार, बातचीत और पढ़ाई में लाभ",
        "गलतफहमी से बचें, कागज़ ध्यान से पढ़ें",
        "gains in trade, talks and study",
        "avoid misunderstandings; read papers carefully",
    ),
    "jupiter": (
        "धन, परिवार और प्रतिष्ठा में वृद्धि",
        "बड़े निर्णयों में सलाह लें",
        "growth in wealth, family and standing",
        "take advice on big decisions",
    ),
    "venus": (
        "सुख-सुविधा और संबंधों में मधुरता",
        "संबंधों में धैर्य रखें",
        "comfort and warmth in relationships",
        "be patient in relationships",
    ),
    "saturn": (
        "मेहनत का पूरा फल मिलेगा",
        "धैर्य रखें, काम में देरी संभव",
        "effort is fully rewarded",
        "be patient; delays are possible",
    ),
    "rahu": (
        "अचानक अवसर मिल सकते हैं",
        "भ्रम और जल्दबाज़ी से बचें",
        "sudden openings may come",
        "avoid confusion and rash moves",
    ),
    "ketu": (
        "आध्यात्मिक रुचि बढ़ेगी",
        "स्वास्थ्य पर ध्यान दें",
        "a turn towards the inner life",
        "look after your health",
    ),
}
# Traditional associations, not classical prediction: number of the Moon-sign lord, colour of
# the weekday lord.
LUCKY_NUMBER = {
    "sun": 1,
    "moon": 2,
    "jupiter": 3,
    "rahu": 4,
    "mercury": 5,
    "venus": 6,
    "ketu": 7,
    "saturn": 8,
    "mars": 9,
}
WEEKDAY_LORD = ["moon", "mars", "mercury", "jupiter", "venus", "saturn", "sun"]
COLOUR = {
    "sun": ("नारंगी", "Orange"),
    "moon": ("सफ़ेद", "White"),
    "mars": ("लाल", "Red"),
    "mercury": ("हरा", "Green"),
    "jupiter": ("पीला", "Yellow"),
    "venus": ("गुलाबी", "Pink"),
    "saturn": ("नीला", "Blue"),
}
SIGN_LORD = [
    "mars",
    "venus",
    "mercury",
    "moon",
    "sun",
    "mercury",
    "venus",
    "mars",
    "jupiter",
    "saturn",
    "saturn",
    "jupiter",
]


def _houses_from(moon_sign: int, t) -> dict[str, int]:
    return {p: (int(ephemeris.sidereal_longitude(p, t) // 30) - moon_sign) % 12 + 1 for p in WEIGHT}


def _line(planet: str, house: int) -> dict:
    good = house in GOOD_HOUSES[planet]
    hi_g, hi_c, en_g, en_c = AREA[planet]
    return {
        "planet": planet,
        "planet_hi": PLANET_NAMES[planet][0],
        "house": house,
        "favourable": good,
        "hi": hi_g if good else hi_c,
        "en": en_g if good else en_c,
        "rule": f"gochar-{'rahu' if planet == 'ketu' else planet}",
    }


def _score(houses: dict[str, int]) -> float:
    total = sum(WEIGHT.values())
    got = sum(WEIGHT[p] for p, h in houses.items() if h in GOOD_HOUSES[p])
    return round(5 * got / total, 1)  # 0..5 stars


def daily(moon_sign: int, d: date, tz_name: str = "Asia/Kolkata") -> dict:
    tz = ZoneInfo(tz_name)
    t = ephemeris.to_time(datetime.combine(d, time(6, 0), tz))
    houses = _houses_from(moon_sign, t)
    lines = [
        _line(p, houses[p]) for p in ("moon", "sun", "mercury", "venus", "mars", "jupiter", "saturn", "rahu")
    ]
    lord = WEEKDAY_LORD[d.weekday()]
    return {
        "period": "daily",
        "date": d.isoformat(),
        "sign_hi": SIGNS[moon_sign][0],
        "sign_en": SIGNS[moon_sign][1],
        "stars": _score(houses),
        "lines": lines,
        "lucky": {
            "number": LUCKY_NUMBER[SIGN_LORD[moon_sign]],
            "colour_hi": COLOUR[lord][0],
            "colour_en": COLOUR[lord][1],
            "note": "traditional association",
        },
    }


def span(moon_sign: int, start: date, days: int, tz_name: str = "Asia/Kolkata") -> dict:
    """Weekly (7) or monthly (30): slow planets at the middle, the Moon's good and hard days."""
    tz = ZoneInfo(tz_name)
    mid = ephemeris.to_time(datetime.combine(start + timedelta(days=days // 2), time(12, 0), tz))
    houses = _houses_from(moon_sign, mid)
    lines = [_line(p, houses[p]) for p in ("jupiter", "saturn", "rahu", "mars", "sun", "venus", "mercury")]
    good_days, hard_days = [], []
    for i in range(days):
        d = start + timedelta(days=i)
        t = ephemeris.to_time(datetime.combine(d, time(12, 0), tz))
        h = (int(ephemeris.sidereal_longitude("moon", t) // 30) - moon_sign) % 12 + 1
        (good_days if h in GOOD_HOUSES["moon"] else hard_days if h in (4, 8, 12) else []).append(
            d.isoformat()
        )
    return {
        "period": "weekly" if days <= 7 else "monthly",
        "start": start.isoformat(),
        "end": (start + timedelta(days=days - 1)).isoformat(),
        "sign_hi": SIGNS[moon_sign][0],
        "sign_en": SIGNS[moon_sign][1],
        "stars": _score(houses),
        "lines": lines,
        "good_days": good_days,
        "careful_days": hard_days,
        "rule_days": "gochar-moon",
    }


def today_utc() -> date:
    return datetime.now(UTC).date()
