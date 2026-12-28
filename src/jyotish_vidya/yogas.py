"""Basic yoga detection. Every yoga found names its rule id in knowledge/rules.toml."""

from __future__ import annotations

from .constants import DEBILITATION, EXALTATION, SIGN_LORD
from .kundli import Kundli

KENDRA = (1, 4, 7, 10)
MAHAPURUSHA = {
    "mars": ("ruchaka", "रुचक", "Ruchaka"),
    "mercury": ("bhadra", "भद्र", "Bhadra"),
    "jupiter": ("hamsa", "हंस", "Hamsa"),
    "venus": ("malavya", "मालव्य", "Malavya"),
    "saturn": ("shasha", "शश", "Shasha"),
}


def _from(k: Kundli, planet: str, ref_sign: int) -> int:
    return (k.planets[planet].sign - ref_sign) % 12 + 1


def detect(k: Kundli) -> list[dict]:
    found: list[dict] = []

    def add(key: str, hi: str, en: str, why_hi: str, why_en: str):
        found.append(
            {
                "key": key,
                "name_hi": hi,
                "name_en": en,
                "why_hi": why_hi,
                "why_en": why_en,
                "rule": f"yoga-{key}",
            }
        )

    # Pancha Mahapurusha: Mars, Mercury, Jupiter, Venus or Saturn in its own or exaltation sign
    # in a kendra from the Lagna.
    for planet, (key, hi, en) in MAHAPURUSHA.items():
        p = k.planets[planet]
        if p.house in KENDRA and p.dignity in ("own", "exalted"):
            add(
                key,
                f"{hi} योग",
                f"{en} Yoga",
                f"{p.as_dict()['name_hi']} {p.house}वें भाव (केंद्र) में {p.as_dict()['dignity_hi']} है",
                f"{p.as_dict()['name_en']} is {p.dignity} in house {p.house} (a kendra)",
            )
    # Gajakesari: Jupiter in a kendra from the Moon.
    moon_sign = k.planets["moon"].sign
    jh = _from(k, "jupiter", moon_sign)
    if jh in KENDRA:
        add(
            "gajakesari",
            "गजकेसरी योग",
            "Gajakesari Yoga",
            f"गुरु चंद्र से {jh}वें भाव (केंद्र) में है",
            f"Jupiter is in house {jh} from the Moon (a kendra)",
        )
    # Budhaditya: Sun and Mercury in the same sign.
    if k.planets["sun"].sign == k.planets["mercury"].sign:
        add(
            "budhaditya",
            "बुधादित्य योग",
            "Budhaditya Yoga",
            "सूर्य और बुध एक ही राशि में हैं",
            "the Sun and Mercury are in the same sign",
        )
    # Chandra-Mangala: Moon and Mars together.
    if k.planets["moon"].sign == k.planets["mars"].sign:
        add(
            "chandra-mangala",
            "चंद्र-मंगल योग",
            "Chandra-Mangala Yoga",
            "चंद्र और मंगल एक ही राशि में हैं",
            "the Moon and Mars are in the same sign",
        )
    # Kemadruma: no planet (other than the Sun, Rahu, Ketu) in the 2nd or 12th from the Moon,
    # and none with the Moon; cancelled when a planet is in a kendra from the Lagna or the Moon.
    around = {(moon_sign + 1) % 12, (moon_sign - 1) % 12, moon_sign}
    others = ("mars", "mercury", "jupiter", "venus", "saturn")
    if not any(k.planets[p].sign in around for p in others):
        cancelled = any(
            k.planets[p].house in KENDRA or _from(k, p, moon_sign) in KENDRA
            for p in ("moon", *others)
            if p != "moon"
        )
        if not cancelled:
            add(
                "kemadruma",
                "केमद्रुम योग",
                "Kemadruma Yoga",
                "चंद्र के दोनों ओर और साथ कोई ग्रह नहीं, और केंद्र में भी कोई ग्रह नहीं",
                "no planet beside or with the Moon, and none in a kendra to cancel it",
            )
    # Neecha Bhanga (simple form): a debilitated planet whose debilitation sign's lord, or the
    # lord of its exaltation sign, is in a kendra from the Lagna or the Moon.
    for planet, deb in DEBILITATION.items():
        if k.planets[planet].sign != deb:
            continue
        helpers = {SIGN_LORD[deb], SIGN_LORD[EXALTATION[planet]]} - {planet}
        if any(k.planets[h].house in KENDRA or _from(k, h, moon_sign) in KENDRA for h in helpers):
            name = k.planets[planet].as_dict()
            add(
                "neecha-bhanga",
                f"नीचभंग राजयोग ({name['name_hi']})",
                f"Neecha Bhanga Raja Yoga ({name['name_en']})",
                f"{name['name_hi']} नीच है, पर उसकी राशि या उच्च राशि का स्वामी केंद्र में है",
                f"{name['name_en']} is debilitated, but the lord of its sign or exaltation sign is in a kendra",
            )
    return found
