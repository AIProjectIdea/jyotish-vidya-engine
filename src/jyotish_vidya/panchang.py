"""Daily Panchang for a place: the five limbs at sunrise with their end times, the Hindu month,
Samvat, and the day's periods (Rahu Kaal, Yamaganda, Gulika, Abhijit Muhurat).

Sunrise is the upper limb on the horizon with standard refraction (-0.8333°), as Drik
panchangs use. Tithi = (Moon - Sun) / 12°, Nakshatra = Moon / 13°20', Yoga = (Sun + Moon) / 13°20',
Karana = half-tithi (Surya Siddhanta, Muhurta Chintamani).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from skyfield import almanac
from skyfield.api import wgs84

from . import ephemeris
from .constants import (
    GULIKA_PART,
    NAK_SPAN,
    NAKSHATRAS,
    RAHU_KAAL_PART,
    SIGNS,
    WEEKDAYS,
    YAMAGANDA_PART,
    YOGAS,
    karana_name,
    tithi_name,
)

MONTHS = [
    ("चैत्र", "Chaitra"),
    ("वैशाख", "Vaishakha"),
    ("ज्येष्ठ", "Jyeshtha"),
    ("आषाढ़", "Ashadha"),
    ("श्रावण", "Shravana"),
    ("भाद्रपद", "Bhadrapada"),
    ("आश्विन", "Ashwin"),
    ("कार्तिक", "Kartik"),
    ("मार्गशीर्ष", "Margashirsha"),
    ("पौष", "Pausha"),
    ("माघ", "Magha"),
    ("फाल्गुन", "Phalguna"),
]


def _sun_moon(t) -> tuple[float, float]:
    return ephemeris.sidereal_longitude("sun", t), ephemeris.sidereal_longitude("moon", t)


def _elong(t) -> float:
    s, m = _sun_moon(t)
    return (m - s) % 360.0


LIMBS = {
    "tithi": lambda t: int(_elong(t) // 12.0),
    "nakshatra": lambda t: int(ephemeris.sidereal_longitude("moon", t) // NAK_SPAN) % 27,
    "yoga": lambda t: int(sum(_sun_moon(t)) % 360.0 // NAK_SPAN),
    "karana": lambda t: int(_elong(t) // 6.0),
}


def _next_change(index_of, t0, hours: float = 36.0, step_h: float = 1.0):
    """The first moment after t0 where index_of changes, to about 20 seconds; None if not within hours."""
    ts = ephemeris.timescale()
    start = index_of(t0)
    prev = t0.tt
    k = 1
    while k * step_h <= hours:
        cur = t0.tt + k * step_h / 24.0
        if index_of(ts.tt_jd(cur)) != start:
            lo, hi = prev, cur
            while (hi - lo) * 86400 > 20:
                mid = (lo + hi) / 2
                if index_of(ts.tt_jd(mid)) == start:
                    lo = mid
                else:
                    hi = mid
            return ts.tt_jd(hi)
        prev = cur
        k += 1
    return None


def _prev_new_moon(t):
    """The last moment before t where the Sun-Moon elongation passed 0° (Amavasya end)."""
    ts = ephemeris.timescale()
    jd = t.tt - (_elong(t) / 12.19) - 0.5  # about the right day; the Moon gains ~12.19°/day
    lo, hi = jd - 2.0, jd + 2.0
    # find bracket where elongation wraps from ~360 to ~0
    step = 0.25
    x = lo
    while x < hi:
        a, b = _elong(ts.tt_jd(x)), _elong(ts.tt_jd(x + step))
        if a > 300 and b < 60:
            lo2, hi2 = x, x + step
            while (hi2 - lo2) * 86400 > 30:
                mid = (lo2 + hi2) / 2
                if _elong(ts.tt_jd(mid)) > 300:
                    lo2 = mid
                else:
                    hi2 = mid
            return ts.tt_jd(hi2)
        x += step
    raise RuntimeError("new moon not found")


def lunar_month(t) -> dict:
    """Amanta month (new moon to new moon) and Purnimanta (full moon to full moon) names.
    A month is Adhik (extra) when the Sun stays in one sign from one new moon to the next."""
    ts = ephemeris.timescale()
    nm = _prev_new_moon(t)
    nxt = _prev_new_moon(ts.tt_jd(nm.tt + 31.0))
    sun_start = int(ephemeris.sidereal_longitude("sun", nm) // 30)
    sun_end = int(ephemeris.sidereal_longitude("sun", nxt) // 30)
    adhik = sun_start == sun_end
    amanta = (sun_start + 1) % 12
    krishna = _elong(t) >= 180.0
    purnimanta = (amanta + 1) % 12 if krishna else amanta
    return {
        "amanta_hi": MONTHS[amanta][0],
        "amanta_en": MONTHS[amanta][1],
        "purnimanta_hi": MONTHS[purnimanta][0],
        "purnimanta_en": MONTHS[purnimanta][1],
        "adhik": adhik,
        "index": amanta,
    }


def _rise_set(d: date, lat: float, lon: float, tz: ZoneInfo):
    ts, eph = ephemeris._sky()
    start = datetime.combine(d, time(0, 0), tz)
    t0, t1 = ts.from_datetime(start), ts.from_datetime(start + timedelta(days=1))
    f = almanac.sunrise_sunset(eph, wgs84.latlon(lat, lon))
    times, ups = almanac.find_discrete(t0, t1, f)
    rise = next((t for t, u in zip(times, ups, strict=True) if u), None)
    sset = next((t for t, u in zip(times, ups, strict=True) if not u), None)
    return rise, sset


def _local(t, tz: ZoneInfo) -> datetime:
    return t.utc_datetime().astimezone(tz)


def _hm(dt: datetime | None) -> str | None:
    return dt.strftime("%H:%M") if dt else None


def _part(rise: datetime, sset: datetime, n: int) -> dict:
    eighth = (sset - rise) / 8
    s = rise + eighth * (n - 1)
    return {"start": _hm(s), "end": _hm(s + eighth)}


def compute(d: date, lat: float, lon: float, tz_name: str = "Asia/Kolkata", place: str = "") -> dict:
    tz = ZoneInfo(tz_name)
    rise_t, set_t = _rise_set(d, lat, lon, tz)
    if rise_t is None or set_t is None:
        raise ValueError("the Sun does not rise or set at this place on this day")
    rise, sset = _local(rise_t, tz), _local(set_t, tz)
    next_rise_t, _ = _rise_set(d + timedelta(days=1), lat, lon, tz)

    def limb(key: str, names) -> dict:
        idx = LIMBS[key](rise_t)
        end_t = _next_change(LIMBS[key], rise_t)
        end = _local(end_t, tz) if end_t is not None else None
        out = {"index": idx, **names(idx), "ends": end.isoformat() if end else None, "ends_hm": _hm(end)}
        if end_t is not None and next_rise_t is not None and end_t.tt > next_rise_t.tt:
            out["note"] = "runs past next sunrise"
        return out

    def tithi_names(i):
        ph, pe, nh, ne = tithi_name(i)
        return {"paksha_hi": ph, "paksha_en": pe, "hi": nh, "en": ne, "number": i % 15 + 1}

    wd = d.weekday()
    day = sset - rise
    noon = rise + day / 2
    abhijit = {"start": _hm(noon - day / 30), "end": _hm(noon + day / 30)}
    if wd == 2:
        abhijit["note_hi"] = "बुधवार को अभिजित मुहूर्त वर्जित माना जाता है"
        abhijit["note_en"] = "Traditionally avoided on Wednesdays"
    month = lunar_month(rise_t)
    vikram = d.year + (56 if (d.month <= 4 and month["index"] >= 9) else 57)
    sun_sid, moon_sid = _sun_moon(rise_t)
    return {
        "date": d.isoformat(),
        "place": place,
        "lat": lat,
        "lon": lon,
        "timezone": tz_name,
        "sunrise": _hm(rise),
        "sunset": _hm(sset),
        "vara": {"hi": WEEKDAYS[wd][0], "en": WEEKDAYS[wd][1]},
        "tithi": limb("tithi", tithi_names),
        "nakshatra": limb("nakshatra", lambda i: {"hi": NAKSHATRAS[i][0], "en": NAKSHATRAS[i][1]}),
        "yoga": limb("yoga", lambda i: {"hi": YOGAS[i][0], "en": YOGAS[i][1]}),
        "karana": limb("karana", lambda i: dict(zip(("hi", "en"), karana_name(i), strict=True))),
        "month": month,
        "samvat": {"vikram": vikram, "shaka": vikram - 135},
        "sun_sign": {"hi": SIGNS[int(sun_sid // 30)][0], "en": SIGNS[int(sun_sid // 30)][1]},
        "moon_sign": {"hi": SIGNS[int(moon_sid // 30)][0], "en": SIGNS[int(moon_sid // 30)][1]},
        "rahu_kaal": _part(rise, sset, RAHU_KAAL_PART[wd]),
        "yamaganda": _part(rise, sset, YAMAGANDA_PART[wd]),
        "gulika": _part(rise, sset, GULIKA_PART[wd]),
        "abhijit": abhijit,
        "method": "Sidereal Lahiri, NASA JPL DE440s; limbs at local sunrise (upper limb, refraction)",
    }


def now_utc() -> datetime:
    return datetime.now(UTC)
