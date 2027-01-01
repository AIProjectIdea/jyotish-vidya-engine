"""Bilingual evidence built exclusively from server calculations."""

from .constants import PLANET_NAMES, relation
from .places import at_coordinates


class Facts(list):
    def add(self, kind, rule, hi, en, search=""):
        self.append(dict(id=f"F{len(self) + 1}", kind=kind, rule=rule, hi=hi, en=en, search=search))


def _pair(result, key, k, lang):
    """The two inputs to the scoring table, in bride/groom order."""
    hi = lang == "hi"
    if key == "tara":
        names = [result[p]["nakshatra_" + lang] for p in ("bride", "groom")]
        count = int(k["points"] / 1.5)
        return " / ".join(names) + (
            f", {count} शुभ दिशाएँ × 1.5" if hi else f", {count} auspicious directions × 1.5"
        )
    if key == "nadi":
        return " / ".join(
            f"{result[p]['nakshatra_' + lang]} ({k[p][0 if hi else 1]})" for p in ("bride", "groom")
        )
    if key == "bhakoot":
        names = [result[p]["sign_" + lang] for p in ("bride", "groom")]
        signs = " / ".join(names) if hi else f"sign {names[0]} and {names[1]}"
        return f"{signs}, {k['relation']}"
    values = [k[p] for p in ("bride", "groom")]
    if key == "graha_maitri":
        a, b = values
        lords = " / ".join(PLANET_NAMES[p][0 if hi else 1] for p in values)
        if a == b:
            return lords + (" (एक ही स्वामी)" if hi else " (same lord)")
        labels = {"friend": "मित्र", "neutral": "सम", "enemy": "शत्रु"}
        ties = (relation(a, b), relation(b, a))
        return lords + ", " + " / ".join(labels[t] if hi else t for t in ties)
    return " / ".join(v[0 if hi else 1] for v in values)


def match_facts(result):
    out = Facts()
    total = f"{result['total']:g}/36"
    out.add(
        "score",
        result["rule"],
        f"गुण मिलान का कुल स्कोर {total} है",
        f"The total match score is {total}",
        "matching guna milan points compatibility",
    )
    cancelled = {note["rule"] for note in result["notes"]}
    unresolved = False
    for key, k in result["kootas"].items():
        hi, en = k["name_hi"], key.replace("_", " ").title()
        points = f"{k['points']:g}/{k['max']}"
        dosha = key in ("nadi", "bhakoot")
        out.add(
            "dosha" if dosha else "koota",
            k["rule"],
            f"{hi} कूट में कन्या और वर के लिए {_pair(result, key, k, 'hi')} से {points} अंक मिले",
            f"The {en} table gives {points} for {_pair(result, key, k, 'en')} (bride / groom)",
            f"{hi} {en} koota score points scored अंक गुण शून्य zero"
            if not k["points"]
            else f"{hi} {en} koota score points अंक",
        )
        if not dosha:
            continue
        rule = key + "-dosha-cancellation"
        search = f"{hi} {en} dosha cancellation applies cancel parihar दोष परिहार लागू"
        if k["points"]:
            out.add("dosha", k["rule"], f"{hi} दोष नहीं है", f"There is no {en} dosha", search)
        elif rule not in cancelled:
            unresolved = True
            out.add(
                "dosha",
                rule,
                f"{hi} दोष है और जाँचे गए नियम से परिहार नहीं मिला",
                f"{en} dosha is present with no cancellation under the checked rule",
                search,
            )
    for note in result["notes"]:
        out.add(
            "exception",
            note["rule"],
            note["hi"] + ", अंक अपरिवर्तित",
            note["en"] + ", points unchanged",
            "cancellation applies cancel parihar परिहार लागू",
        )
        if note["rule"] == "bhakoot-dosha-cancellation":
            out.add(
                "unsettled",
                note["rule"],
                "भकूट परिहार परंपरा पर आधारित है, श्लोक सत्यापित नहीं है",
                "Bhakoot cancellation follows tradition without a verified verse",
            )
    if result.get("manglik"):
        _manglik(out, result["manglik"])
        unresolved |= not result["manglik"]["balanced"]
    if unresolved and result["total"] >= 18:
        out.add(
            "unsettled",
            result["rule"],
            "स्रोत तय नहीं करते कि कुल अंक दोष से अधिक महत्वपूर्ण हैं या नहीं",
            "The sources do not settle whether the total outweighs the dosha",
        )
    return out


def _manglik(out, mg):
    for partner, hi, en in (("bride", "कन्या", "Bride"), ("groom", "वर", "Groom")):
        m = mg[partner]
        houses = " / ".join(str(m["from"][p]["house"]) for p in ("lagna", "moon", "venus"))
        out.add(
            "dosha",
            m["rule"],
            f"{hi} {'मांगलिक है' if m['manglik'] else 'मांगलिक नहीं है'}, लग्न / चंद्र / शुक्र से मंगल के भाव {houses}",
            f"{en} is {'Manglik' if m['manglik'] else 'not Manglik'}, Mars houses from Lagna / Moon / Venus are {houses}",
            "one sided manglik mangal dosha मंगल दोष मांगलिक एक पक्ष मतलब एकतरफा",
        )
        if m["severity"] == "mild":
            out.add(
                "exception",
                "manglik-exception-dignity",
                f"गणना में {hi} का मांगलिक दोष हल्का है",
                f"The calculation treats the {partner}'s Manglik dosha as mild",
            )
        if not m["manglik"] and m["from"]["venus"]["manglik"]:
            out.add(
                "dosha",
                m["rule"],
                f"{hi} के लिए केवल शुक्र से शर्त पूरी हुई, गणना में स्थिति लग्न या चंद्र से तय होती है",
                f"For the {partner} only Venus qualifies, and the calculation uses Lagna or Moon for status",
            )
        for exc in m["exceptions"]:
            out.add(
                "exception",
                exc["rule"],
                f"{hi} के लिए {exc['hi']} (परंपरा, श्लोक सत्यापित नहीं)",
                f"{en} exception — {exc['en']} (tradition without a verified verse)",
                "manglik exception मांगलिक परिहार",
            )
    if not mg["balanced"]:
        out.add(
            "unsettled",
            mg["rule"],
            "एक पक्ष मांगलिक है, परंपरा में दोनों के मांगलिक होने पर संतुलन बताया है, एकतरफ़ा स्थिति का निष्कर्ष नहीं",
            "Only one partner is Manglik and the tradition covers balance for two Manglik partners, leaving the one-sided case unsettled",
            "one sided manglik means meaning एक ही मांगलिक मतलब एकतरफा",
        )
    elif mg["bride"]["manglik"]:
        out.add(
            "dosha",
            mg["rule"],
            "परंपरा में दोनों मांगलिक होने से दोष संतुलित माना जाता है",
            "Tradition treats two Manglik partners as balanced",
        )
    out.add(
        "unsettled",
        mg["rule"],
        "मांगलिक मिलान के लिए सत्यापित श्लोक उपलब्ध नहीं है",
        "Manglik matching follows tradition without a verified verse",
    )


def panchang_facts(result):
    out = Facts()
    day = result["date"]
    city, city_hi = at_coordinates(result["lat"], result["lon"])

    def add(hi, en, rule="panchang-five", search=""):
        out.add(
            "panchang", rule, f"{city_hi}, {day} — {hi}", f"{city}, {day} — {en}", search + " पंचांग panchang"
        )

    for key, hi, en in (
        ("tithi", "तिथि", "Tithi"),
        ("nakshatra", "नक्षत्र", "Nakshatra"),
        ("yoga", "योग", "Yoga"),
        ("karana", "करण", "Karana"),
        ("vara", "वार", "Weekday"),
    ):
        limb = result[key]
        end = ""
        if limb.get("ends"):
            date = limb["ends"][:10]
            end = (date + " " if date != day else "") + limb["ends_hm"]
        add(
            f"{hi} {limb.get('paksha_hi', '')} {limb['hi']}".replace("  ", " ")
            + (f" {end} तक" if end else ""),
            f"{en} {limb.get('paksha_en', '')} {limb['en']}".replace("  ", " ")
            + (f" ends at {end}" if end else ""),
            search=key + (" paksha पक्ष" if key == "tithi" else ""),
        )
    add(f"सूर्योदय {result['sunrise']}", f"Sunrise {result['sunrise']}")
    add(f"सूर्यास्त {result['sunset']}", f"Sunset {result['sunset']}")
    month, year = result["month"], result["samvat"]
    add(
        f"{'अधिक ' if month['adhik'] else ''}मास अमांत {month['amanta_hi']}, पूर्णिमांत {month['purnimanta_hi']}",
        f"{'Adhik ' if month['adhik'] else ''}month Amanta {month['amanta_en']}, Purnimanta {month['purnimanta_en']}",
    )
    add(
        f"विक्रम संवत {year['vikram']}, शक {year['shaka']}",
        f"Vikram Samvat {year['vikram']}, Shaka {year['shaka']}",
    )
    for key, hi, en, rule in (
        ("rahu_kaal", "राहुकाल", "Rahu Kaal", "rahu-kaal"),
        ("yamaganda", "यमगंड", "Yamaganda", "panchang-five"),
        ("gulika", "गुलिक", "Gulika", "panchang-five"),
        ("abhijit", "अभिजित मुहूर्त", "Abhijit Muhurat", "abhijit"),
    ):
        part = result[key]
        span = f"{part['start']}–{part['end']}"
        add(f"{hi} {span}", f"{en} {span}", rule, "राहु काल rahukal rahukaal" if key == "rahu_kaal" else "")
        if "note_hi" in part:
            add(f"{hi} — {part['note_hi']}", f"{en} — {part['note_en']}", rule)
    return out
