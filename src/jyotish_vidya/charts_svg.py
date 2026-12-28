"""North Indian (houses fixed) and South Indian (signs fixed) charts as SVG."""

from __future__ import annotations

from html import escape

from .constants import PLANET_SHORT, PLANET_SHORT_EN
from .kundli import Kundli

# North Indian: (planets x, y), (sign number x, y) for houses 1..12 in a 300x300 box.
_NORTH = {
    1: ((150, 70), (150, 132)),
    2: ((75, 28), (75, 62)),
    3: ((26, 75), (60, 75)),
    4: ((75, 145), (132, 150)),
    5: ((26, 225), (60, 225)),
    6: ((75, 272), (75, 240)),
    7: ((150, 220), (150, 172)),
    8: ((225, 272), (225, 240)),
    9: ((274, 225), (240, 225)),
    10: ((225, 145), (168, 150)),
    11: ((274, 75), (240, 75)),
    12: ((225, 28), (225, 62)),
}
# South Indian: grid cell (row, col) of each sign, Aries = 0.
_SOUTH = {
    11: (0, 0),
    0: (0, 1),
    1: (0, 2),
    2: (0, 3),
    3: (1, 3),
    4: (2, 3),
    5: (3, 3),
    6: (3, 2),
    7: (3, 1),
    8: (3, 0),
    9: (2, 0),
    10: (1, 0),
}

_STYLE = (
    "<style>.ln{stroke:#7a3e00;stroke-width:1.4;fill:none}.p{font:600 12px 'Noto Sans Devanagari',"
    "'Mangal',sans-serif;fill:#3b1f00}.s{font:11px sans-serif;fill:#a0692e}.t{font:600 13px 'Noto Sans "
    "Devanagari',sans-serif;fill:#7a3e00}</style>"
)


def _labels(k: Kundli, keys: list[str], lang: str) -> list[str]:
    short = PLANET_SHORT if lang == "hi" else PLANET_SHORT_EN
    out = []
    for p in keys:
        if p == "lagna":
            out.append(short["lagna"])
            continue
        pl = k.planets[p]
        mark = ("(व)" if lang == "hi" else "(R)") if pl.retrograde and p not in ("rahu", "ketu") else ""
        out.append(f"{short[p]}{mark}")
    return out


def _stack(x: float, y: float, items: list[str], per_line: int = 3) -> str:
    lines = [" ".join(items[i : i + per_line]) for i in range(0, len(items), per_line)] or [""]
    top = y - (len(lines) - 1) * 7
    return "".join(
        f'<text class="p" x="{x}" y="{top + i * 14}" text-anchor="middle">{escape(t)}</text>'
        for i, t in enumerate(lines)
    )


def north(k: Kundli, lang: str = "hi", divisional: str = "D1") -> str:
    lagna_sign = k.lagna.navamsa if divisional == "D9" else k.lagna.sign
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" role="img" '
        f'aria-label="North Indian chart {divisional}">',
        _STYLE,
        '<rect x="1" y="1" width="298" height="298" class="ln" fill="#fffaf0"/>',
        '<path class="ln" d="M1 1L299 299M299 1L1 299M150 1L299 150L150 299L1 150Z"/>',
    ]
    for house in range(1, 13):
        sign = (lagna_sign + house - 1) % 12
        if divisional == "D9":
            keys = [p for p, pl in k.planets.items() if pl.navamsa == sign]
        else:
            keys = k.occupants(house)
        if house == 1:
            keys = ["lagna", *keys]
        (px, py), (sx, sy) = _NORTH[house]
        parts.append(f'<text class="s" x="{sx}" y="{sy}" text-anchor="middle">{sign + 1}</text>')
        parts.append(_stack(px, py, _labels(k, keys, lang)))
    parts.append("</svg>")
    return "".join(parts)


def south(k: Kundli, lang: str = "hi", divisional: str = "D1") -> str:
    lagna_sign = k.lagna.navamsa if divisional == "D9" else k.lagna.sign
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" role="img" '
        f'aria-label="South Indian chart {divisional}">',
        _STYLE,
        '<rect x="1" y="1" width="298" height="298" class="ln" fill="#fffaf0"/>',
    ]
    for i in (75, 150, 225):
        parts.append(f'<path class="ln" d="M{i} 1V299M1 {i}H299"/>')
    parts.append('<rect x="75.5" y="75.5" width="149" height="149" fill="#fffaf0"/>')
    title = "राशि चक्र" if lang == "hi" else "Rashi chart"
    if divisional == "D9":
        title = "नवांश" if lang == "hi" else "Navamsa"
    parts.append(f'<text class="t" x="150" y="155" text-anchor="middle">{escape(title)}</text>')
    for sign, (row, col) in _SOUTH.items():
        x0, y0 = col * 75, row * 75
        if divisional == "D9":
            keys = [p for p, pl in k.planets.items() if pl.navamsa == sign]
        else:
            keys = k.sign_occupants(sign)
        if sign == lagna_sign:
            keys = ["lagna", *keys]
            parts.append(f'<path class="ln" d="M{x0} {y0 + 18}L{x0 + 18} {y0}"/>')
        parts.append(f'<text class="s" x="{x0 + 68}" y="{y0 + 70}" text-anchor="end">{sign + 1}</text>')
        parts.append(_stack(x0 + 37.5, y0 + 37, _labels(k, keys, lang), per_line=2))
    parts.append("</svg>")
    return "".join(parts)
