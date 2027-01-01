"""Ashtakoota Guna Milan (36 points) from the bride's and groom's Moon, with the Manglik check.

Tables and their sources: constants.py and docs/sources.md. Where commentaries differ the
choice is written there; the result names every koota's rule so it can be cited.
"""

from __future__ import annotations

from .constants import (
    GANA_NAMES,
    GANA_POINTS,
    NADI_NAMES,
    NAK_GANA,
    NAK_NADI,
    NAK_SPAN,
    NAK_YONI,
    NAKSHATRAS,
    SIGN_LORD,
    SIGNS,
    VARNA,
    VARNA_NAMES,
    VASHYA_NAMES,
    VASHYA_POINTS,
    YONI_NAMES,
    YONI_POINTS,
    relation,
    vashya_group,
)
from .doshas import manglik
from .kundli import Kundli, nakshatra_of

MAX = {"varna": 1, "vashya": 2, "tara": 3, "yoni": 4, "graha_maitri": 5, "gana": 6, "bhakoot": 7, "nadi": 8}
KOOTA_HI = {
    "varna": "वर्ण",
    "vashya": "वश्य",
    "tara": "तारा",
    "yoni": "योनि",
    "graha_maitri": "ग्रह मैत्री",
    "gana": "गण",
    "bhakoot": "भकूट",
    "nadi": "नाड़ी",
}


def _tara(from_nak: int, to_nak: int) -> bool:
    """Counting from one's nakshatra to the other's; remainders 3, 5 and 7 (of 9) are inauspicious."""
    r = ((to_nak - from_nak) % 27 + 1) % 9
    return r not in (3, 5, 7)


def _maitri(a: str, b: str) -> float:
    if a == b:
        return 5
    ra, rb = relation(a, b), relation(b, a)
    pair = sorted([ra, rb])
    return {
        ("friend", "friend"): 5,
        ("friend", "neutral"): 4,
        ("neutral", "neutral"): 3,
        ("enemy", "friend"): 1,
        ("enemy", "neutral"): 0.5,
        ("enemy", "enemy"): 0,
    }[tuple(pair)]


def ashtakoota(bride_moon: float, groom_moon: float) -> dict:
    """Moon sidereal longitudes in degrees."""
    bs, gs = int(bride_moon // 30) % 12, int(groom_moon // 30) % 12
    bn, gn = int(bride_moon // NAK_SPAN) % 27, int(groom_moon // NAK_SPAN) % 27
    k = {}
    # 1 Varna: the groom's varna equal to or higher than the bride's.
    bv, gv = VARNA[bs], VARNA[gs]
    k["varna"] = {"points": 1 if gv >= bv else 0, "bride": VARNA_NAMES[bv], "groom": VARNA_NAMES[gv]}
    # 2 Vashya
    bva, gva = vashya_group(bride_moon), vashya_group(groom_moon)
    k["vashya"] = {"points": VASHYA_POINTS[bva][gva], "bride": VASHYA_NAMES[bva], "groom": VASHYA_NAMES[gva]}
    # 3 Tara: 1.5 for each direction that is auspicious.
    k["tara"] = {"points": 1.5 * _tara(bn, gn) + 1.5 * _tara(gn, bn)}
    # 4 Yoni
    by, gy = NAK_YONI[bn], NAK_YONI[gn]
    k["yoni"] = {"points": YONI_POINTS[by][gy], "bride": YONI_NAMES[by], "groom": YONI_NAMES[gy]}
    # 5 Graha Maitri: lords of the Moon signs.
    bl, gl = SIGN_LORD[bs], SIGN_LORD[gs]
    k["graha_maitri"] = {"points": _maitri(bl, gl), "bride": bl, "groom": gl}
    # 6 Gana
    bg, gg = NAK_GANA[bn], NAK_GANA[gn]
    k["gana"] = {"points": GANA_POINTS[bg][gg], "bride": GANA_NAMES[bg], "groom": GANA_NAMES[gg]}
    # 7 Bhakoot: 2/12, 5/9 and 6/8 sign relations score 0.
    dist = (gs - bs) % 12 + 1
    bad = dist in (2, 12, 5, 9, 6, 8)
    k["bhakoot"] = {"points": 0 if bad else 7, "relation": f"{dist}/{(bs - gs) % 12 + 1}"}
    # 8 Nadi: the same nadi scores 0.
    bnd, gnd = NAK_NADI[bn], NAK_NADI[gn]
    k["nadi"] = {"points": 0 if bnd == gnd else 8, "bride": NADI_NAMES[bnd], "groom": NADI_NAMES[gnd]}

    # Classical cancellations (noted, the score is not changed): same nakshatra lord etc.
    notes = []
    if bnd == gnd and (bs != gs) and bn == gn:
        notes.append(
            {
                "hi": "एक ही नक्षत्र पर अलग राशि: नाड़ी दोष का परिहार",
                "en": "Same nakshatra, different sign: Nadi dosha cancelled",
                "rule": "nadi-dosha-cancellation",
            }
        )
    if bnd == gnd and bs == gs and bn != gn:
        notes.append(
            {
                "hi": "एक ही राशि, अलग नक्षत्र: नाड़ी दोष का परिहार",
                "en": "Same sign, different nakshatra: Nadi dosha cancelled",
                "rule": "nadi-dosha-cancellation",
            }
        )
    if bad and (bl == gl or (relation(bl, gl) == "friend" and relation(gl, bl) == "friend")):
        notes.append(
            {
                "hi": "राशि स्वामी एक या परस्पर मित्र: भकूट दोष का परिहार",
                "en": "Sign lords the same or mutual friends: Bhakoot dosha cancelled",
                "rule": "bhakoot-dosha-cancellation",
            }
        )

    total = sum(v["points"] for v in k.values())
    for name, v in k.items():
        v["max"] = MAX[name]
        v["name_hi"] = KOOTA_HI[name]
        v["rule"] = f"koota-{name.replace('_', '-')}"
    verdict = (
        ("उत्तम", "Excellent")
        if total > 32
        else ("बहुत अच्छा", "Very good")
        if total > 24
        else ("मध्यम", "Acceptable")
        if total >= 18
        else ("अनुशंसित नहीं", "Not recommended")
    )
    return {
        "total": total,
        "max": 36,
        "kootas": k,
        "notes": notes,
        "verdict_hi": verdict[0],
        "verdict_en": verdict[1],
        "bride": {
            "pada": nakshatra_of(bride_moon)[1],
            "sign_hi": SIGNS[bs][0],
            "sign_en": SIGNS[bs][1],
            "nakshatra_hi": NAKSHATRAS[bn][0],
            "nakshatra_en": NAKSHATRAS[bn][1],
        },
        "groom": {
            "pada": nakshatra_of(groom_moon)[1],
            "sign_hi": SIGNS[gs][0],
            "sign_en": SIGNS[gs][1],
            "nakshatra_hi": NAKSHATRAS[gn][0],
            "nakshatra_en": NAKSHATRAS[gn][1],
        },
        "rule": "ashtakoota-threshold",
    }


def match(bride: Kundli, groom: Kundli) -> dict:
    result = ashtakoota(bride.planets["moon"].longitude, groom.planets["moon"].longitude)
    bm, gm = manglik(bride), manglik(groom)
    result["manglik"] = {
        "bride": bm,
        "groom": gm,
        "balanced": bm["manglik"] == gm["manglik"],
        "rule": "manglik-matching",
    }
    return result
