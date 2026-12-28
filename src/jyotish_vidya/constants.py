"""Names and classical tables. Every list is indexed from 0 (Aries / Ashwini / Sun ...).

Hindi first: each name is (hindi, english). Sources for each table are in docs/sources.md.
"""

from __future__ import annotations

NAK_SPAN = 360.0 / 27.0  # 13°20'
PADA_SPAN = NAK_SPAN / 4.0  # 3°20'

SIGNS = [
    ("मेष", "Aries"),
    ("वृषभ", "Taurus"),
    ("मिथुन", "Gemini"),
    ("कर्क", "Cancer"),
    ("सिंह", "Leo"),
    ("कन्या", "Virgo"),
    ("तुला", "Libra"),
    ("वृश्चिक", "Scorpio"),
    ("धनु", "Sagittarius"),
    ("मकर", "Capricorn"),
    ("कुंभ", "Aquarius"),
    ("मीन", "Pisces"),
]
SIGNS_HINGLISH = [
    "Mesh",
    "Vrishabh",
    "Mithun",
    "Kark",
    "Simha",
    "Kanya",
    "Tula",
    "Vrishchik",
    "Dhanu",
    "Makar",
    "Kumbh",
    "Meen",
]

# Planet keys used everywhere in the code and the API.
PLANETS = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]
PLANET_NAMES = {
    "sun": ("सूर्य", "Sun", "Surya"),
    "moon": ("चंद्र", "Moon", "Chandra"),
    "mars": ("मंगल", "Mars", "Mangal"),
    "mercury": ("बुध", "Mercury", "Budh"),
    "jupiter": ("गुरु", "Jupiter", "Guru"),
    "venus": ("शुक्र", "Venus", "Shukra"),
    "saturn": ("शनि", "Saturn", "Shani"),
    "rahu": ("राहु", "Rahu", "Rahu"),
    "ketu": ("केतु", "Ketu", "Ketu"),
    "lagna": ("लग्न", "Ascendant", "Lagna"),
}
PLANET_SHORT = {
    "sun": "सू",
    "moon": "चं",
    "mars": "मं",
    "mercury": "बु",
    "jupiter": "गु",
    "venus": "शु",
    "saturn": "श",
    "rahu": "रा",
    "ketu": "के",
    "lagna": "ल",
}
PLANET_SHORT_EN = {
    "sun": "Su",
    "moon": "Mo",
    "mars": "Ma",
    "mercury": "Me",
    "jupiter": "Ju",
    "venus": "Ve",
    "saturn": "Sa",
    "rahu": "Ra",
    "ketu": "Ke",
    "lagna": "As",
}

# Sign lords (BPHS, Rashi chapter): Aries..Pisces.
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
EXALTATION = {"sun": 0, "moon": 1, "mars": 9, "mercury": 5, "jupiter": 3, "venus": 11, "saturn": 6}
DEBILITATION = {p: (s + 6) % 12 for p, s in EXALTATION.items()}
OWN_SIGNS = {
    "sun": [4],
    "moon": [3],
    "mars": [0, 7],
    "mercury": [2, 5],
    "jupiter": [8, 11],
    "venus": [1, 6],
    "saturn": [9, 10],
}

# Natural (naisargika) relationships, BPHS: friends, neutrals; the rest are enemies.
FRIENDS = {
    "sun": {"moon", "mars", "jupiter"},
    "moon": {"sun", "mercury"},
    "mars": {"sun", "moon", "jupiter"},
    "mercury": {"sun", "venus"},
    "jupiter": {"sun", "moon", "mars"},
    "venus": {"mercury", "saturn"},
    "saturn": {"mercury", "venus"},
}
NEUTRALS = {
    "sun": {"mercury"},
    "moon": {"mars", "jupiter", "venus", "saturn"},
    "mars": {"venus", "saturn"},
    "mercury": {"mars", "jupiter", "saturn"},
    "jupiter": {"saturn"},
    "venus": {"mars", "jupiter"},
    "saturn": {"jupiter"},
}


def relation(a: str, b: str) -> str:
    """'friend', 'neutral' or 'enemy': how planet a regards planet b."""
    if b in FRIENDS[a]:
        return "friend"
    if b in NEUTRALS[a]:
        return "neutral"
    return "enemy"


NAKSHATRAS = [
    ("अश्विनी", "Ashwini"),
    ("भरणी", "Bharani"),
    ("कृत्तिका", "Krittika"),
    ("रोहिणी", "Rohini"),
    ("मृगशिरा", "Mrigashira"),
    ("आर्द्रा", "Ardra"),
    ("पुनर्वसु", "Punarvasu"),
    ("पुष्य", "Pushya"),
    ("आश्लेषा", "Ashlesha"),
    ("मघा", "Magha"),
    ("पूर्वा फाल्गुनी", "Purva Phalguni"),
    ("उत्तरा फाल्गुनी", "Uttara Phalguni"),
    ("हस्त", "Hasta"),
    ("चित्रा", "Chitra"),
    ("स्वाति", "Swati"),
    ("विशाखा", "Vishakha"),
    ("अनुराधा", "Anuradha"),
    ("ज्येष्ठा", "Jyeshtha"),
    ("मूल", "Mula"),
    ("पूर्वाषाढ़ा", "Purva Ashadha"),
    ("उत्तराषाढ़ा", "Uttara Ashadha"),
    ("श्रवण", "Shravana"),
    ("धनिष्ठा", "Dhanishtha"),
    ("शतभिषा", "Shatabhisha"),
    ("पूर्वा भाद्रपद", "Purva Bhadrapada"),
    ("उत्तरा भाद्रपद", "Uttara Bhadrapada"),
    ("रेवती", "Revati"),
]

# Vimshottari: lords in order from Ashwini, and their years (BPHS, Vimshottari Dasha chapter).
DASHA_ORDER = ["ketu", "venus", "sun", "moon", "mars", "rahu", "jupiter", "saturn", "mercury"]
DASHA_YEARS = {
    "ketu": 7,
    "venus": 20,
    "sun": 6,
    "moon": 10,
    "mars": 7,
    "rahu": 18,
    "jupiter": 16,
    "saturn": 19,
    "mercury": 17,
}
NAK_LORD = [DASHA_ORDER[i % 9] for i in range(27)]

TITHIS = [
    "प्रतिपदा",
    "द्वितीया",
    "तृतीया",
    "चतुर्थी",
    "पंचमी",
    "षष्ठी",
    "सप्तमी",
    "अष्टमी",
    "नवमी",
    "दशमी",
    "एकादशी",
    "द्वादशी",
    "त्रयोदशी",
    "चतुर्दशी",
]
TITHIS_EN = [
    "Pratipada",
    "Dwitiya",
    "Tritiya",
    "Chaturthi",
    "Panchami",
    "Shashthi",
    "Saptami",
    "Ashtami",
    "Navami",
    "Dashami",
    "Ekadashi",
    "Dwadashi",
    "Trayodashi",
    "Chaturdashi",
]


def tithi_name(index: int) -> tuple[str, str, str, str]:
    """index 0..29 -> (paksha_hi, paksha_en, name_hi, name_en)."""
    shukla = index < 15
    n = index % 15
    paksha = ("शुक्ल", "Shukla") if shukla else ("कृष्ण", "Krishna")
    if n == 14:
        name = ("पूर्णिमा", "Purnima") if shukla else ("अमावस्या", "Amavasya")
    else:
        name = (TITHIS[n], TITHIS_EN[n])
    return paksha[0], paksha[1], name[0], name[1]


YOGAS = [
    ("विष्कम्भ", "Vishkambha"),
    ("प्रीति", "Priti"),
    ("आयुष्मान", "Ayushman"),
    ("सौभाग्य", "Saubhagya"),
    ("शोभन", "Shobhana"),
    ("अतिगण्ड", "Atiganda"),
    ("सुकर्मा", "Sukarma"),
    ("धृति", "Dhriti"),
    ("शूल", "Shula"),
    ("गण्ड", "Ganda"),
    ("वृद्धि", "Vriddhi"),
    ("ध्रुव", "Dhruva"),
    ("व्याघात", "Vyaghata"),
    ("हर्षण", "Harshana"),
    ("वज्र", "Vajra"),
    ("सिद्धि", "Siddhi"),
    ("व्यतीपात", "Vyatipata"),
    ("वरीयान", "Variyan"),
    ("परिघ", "Parigha"),
    ("शिव", "Shiva"),
    ("सिद्ध", "Siddha"),
    ("साध्य", "Sadhya"),
    ("शुभ", "Shubha"),
    ("शुक्ल", "Shukla"),
    ("ब्रह्म", "Brahma"),
    ("इन्द्र", "Indra"),
    ("वैधृति", "Vaidhriti"),
]

MOVABLE_KARANAS = [
    ("बव", "Bava"),
    ("बालव", "Balava"),
    ("कौलव", "Kaulava"),
    ("तैतिल", "Taitila"),
    ("गर", "Gara"),
    ("वणिज", "Vanija"),
    ("विष्टि (भद्रा)", "Vishti (Bhadra)"),
]


def karana_name(half: int) -> tuple[str, str]:
    """half-tithi 0..59 -> karana. 0 is Kimstughna; 57, 58, 59 are Shakuni, Chatushpada, Naga."""
    if half == 0:
        return ("किंस्तुघ्न", "Kimstughna")
    if half >= 57:
        return [("शकुनि", "Shakuni"), ("चतुष्पद", "Chatushpada"), ("नाग", "Naga")][half - 57]
    return MOVABLE_KARANAS[(half - 1) % 7]


WEEKDAYS = [
    ("सोमवार", "Monday"),
    ("मंगलवार", "Tuesday"),
    ("बुधवार", "Wednesday"),
    ("गुरुवार", "Thursday"),
    ("शुक्रवार", "Friday"),
    ("शनिवार", "Saturday"),
    ("रविवार", "Sunday"),
]  # Python weekday() order
# Which eighth of the day (1..8, from sunrise) each period falls in, Python weekday() order.
RAHU_KAAL_PART = [2, 7, 5, 6, 4, 3, 8]
YAMAGANDA_PART = [4, 3, 2, 1, 7, 6, 5]
GULIKA_PART = [6, 5, 4, 3, 2, 1, 7]

# ----- Ashtakoota (sources: docs/sources.md, "Matching") -----
# Varna by Moon sign: 4 Brahmin, 3 Kshatriya, 2 Vaishya, 1 Shudra.
VARNA = [3, 2, 1, 4, 3, 2, 1, 4, 3, 2, 1, 4]
VARNA_NAMES = {
    4: ("ब्राह्मण", "Brahmin"),
    3: ("क्षत्रिय", "Kshatriya"),
    2: ("वैश्य", "Vaishya"),
    1: ("शूद्र", "Shudra"),
}

VASHYA_GROUPS = ["chatushpada", "nara", "jalachara", "vanachara", "keeta"]
VASHYA_NAMES = {
    "chatushpada": ("चतुष्पद", "Quadruped"),
    "nara": ("नर/मानव", "Human"),
    "jalachara": ("जलचर", "Water"),
    "vanachara": ("वनचर", "Wild"),
    "keeta": ("कीट", "Insect"),
}


def vashya_group(sid_lon: float) -> str:
    sign = int(sid_lon // 30) % 12
    first_half = (sid_lon % 30) < 15
    if sign == 8:  # Sagittarius: first half human, second half quadruped
        return "nara" if first_half else "chatushpada"
    if sign == 9:  # Capricorn: first half quadruped, second half aquatic
        return "chatushpada" if first_half else "jalachara"
    return {
        0: "chatushpada",
        1: "chatushpada",
        2: "nara",
        3: "jalachara",
        4: "vanachara",
        5: "nara",
        6: "nara",
        7: "keeta",
        10: "nara",
        11: "jalachara",
    }[sign]


# VASHYA_POINTS[bride][groom]
VASHYA_POINTS = {
    "chatushpada": {"chatushpada": 2, "nara": 1, "jalachara": 1, "vanachara": 0, "keeta": 1},
    "nara": {"chatushpada": 1, "nara": 2, "jalachara": 0.5, "vanachara": 0, "keeta": 1},
    "jalachara": {"chatushpada": 1, "nara": 0.5, "jalachara": 2, "vanachara": 1, "keeta": 1},
    "vanachara": {"chatushpada": 0, "nara": 0, "jalachara": 1, "vanachara": 2, "keeta": 0},
    "keeta": {"chatushpada": 1, "nara": 0, "jalachara": 1, "vanachara": 0, "keeta": 2},
}

YONI_ANIMALS = [
    "horse",
    "elephant",
    "sheep",
    "serpent",
    "dog",
    "cat",
    "rat",
    "cow",
    "buffalo",
    "tiger",
    "deer",
    "monkey",
    "mongoose",
    "lion",
]
YONI_NAMES = {
    "horse": ("अश्व", "Horse"),
    "elephant": ("गज", "Elephant"),
    "sheep": ("मेष", "Sheep"),
    "serpent": ("सर्प", "Serpent"),
    "dog": ("श्वान", "Dog"),
    "cat": ("मार्जार", "Cat"),
    "rat": ("मूषक", "Rat"),
    "cow": ("गौ", "Cow"),
    "buffalo": ("महिष", "Buffalo"),
    "tiger": ("व्याघ्र", "Tiger"),
    "deer": ("मृग", "Deer"),
    "monkey": ("वानर", "Monkey"),
    "mongoose": ("नकुल", "Mongoose"),
    "lion": ("सिंह", "Lion"),
}
# Nakshatra -> yoni (Muhurta Chintamani, Vivaha Prakarana 25-26).
NAK_YONI = [
    "horse",
    "elephant",
    "sheep",
    "serpent",
    "serpent",
    "dog",
    "cat",
    "sheep",
    "cat",
    "rat",
    "rat",
    "cow",
    "buffalo",
    "tiger",
    "buffalo",
    "tiger",
    "deer",
    "deer",
    "dog",
    "monkey",
    "mongoose",
    "monkey",
    "lion",
    "horse",
    "lion",
    "cow",
    "elephant",
]
# The seven Mahavaira (sworn enemy) pairs score 0 (Muhurta Chintamani, Vivaha 26).
MAHAVAIRA = [
    ("horse", "buffalo"),
    ("elephant", "lion"),
    ("sheep", "monkey"),
    ("serpent", "mongoose"),
    ("dog", "deer"),
    ("cat", "rat"),
    ("cow", "tiger"),
]
# Full 0-4 table in YONI_ANIMALS order. The 0s are exactly the Mahavaira pairs; the 1-3 values
# follow the table most Indian matching software uses (commentaries differ on them).
_Y = [
    [4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1],
    [2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0],
    [2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1],
    [3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2],
    [2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1],
    [2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1],
    [2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2],
    [1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1],
    [0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1],
    [1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1],
    [3, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1],
    [3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2],
    [2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2],
    [1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4],
]
YONI_POINTS = {a: {b: _Y[i][j] for j, b in enumerate(YONI_ANIMALS)} for i, a in enumerate(YONI_ANIMALS)}

GANAS = ["deva", "manushya", "rakshasa"]
GANA_NAMES = {"deva": ("देव", "Deva"), "manushya": ("मनुष्य", "Manushya"), "rakshasa": ("राक्षस", "Rakshasa")}
NAK_GANA = [
    "deva",
    "manushya",
    "rakshasa",
    "manushya",
    "deva",
    "manushya",
    "deva",
    "deva",
    "rakshasa",
    "rakshasa",
    "manushya",
    "manushya",
    "deva",
    "rakshasa",
    "deva",
    "rakshasa",
    "deva",
    "rakshasa",
    "rakshasa",
    "manushya",
    "manushya",
    "deva",
    "rakshasa",
    "rakshasa",
    "manushya",
    "manushya",
    "deva",
]
# GANA_POINTS[bride][groom]
GANA_POINTS = {
    "deva": {"deva": 6, "manushya": 6, "rakshasa": 0},
    "manushya": {"deva": 5, "manushya": 6, "rakshasa": 0},
    "rakshasa": {"deva": 1, "manushya": 0, "rakshasa": 6},
}

NADIS = ["adi", "madhya", "antya"]
NADI_NAMES = {"adi": ("आदि", "Adi"), "madhya": ("मध्य", "Madhya"), "antya": ("अन्त्य", "Antya")}
NAK_NADI = [["adi", "madhya", "antya", "antya", "madhya", "adi"][i % 6] for i in range(27)]
