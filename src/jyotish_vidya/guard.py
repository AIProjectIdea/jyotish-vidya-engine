"""Local, deterministic topic and sentence checks shared by retrieval and generation."""

import re
import unicodedata

CITE = re.compile(r"\[([A-Za-z0-9०-९:.\-]+)\]")


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text.casefold())
    return "".join(c for c in folded if c != "़" and unicodedata.category(c) != "Cf")


def _words(text: str) -> str:
    return " ".join(re.findall(r"[\w\u0900-\u0963]+", normalize(text)))


_TOPICS = set(
    _words("""
health healthcare wellness wellbeing healthy medical medicine cure treatment surgery illness illnesses ill disease diseases cancer
sick sickness diabetes heartattack recovery recover accident accidents injury injuries injured hurt fatigue pain disability
tabiyat tabyet तबीयत तबियत sehat sehatmand swasth swasthya swasthay swasthye swasthiya swasthaya swasthta bimari beemari bimaari bimar rog ilaaj ilaj chot
सेहत स्वास्थ्य स्वस्थ बीमारी बीमार बीमारियां बीमारियाँ रोग रोगों इलाज उपचार चिकित्सा ऑपरेशन
कैंसर दुर्घटना चोट चोटें थकान दर्द अस्वस्थ
pregnant pregnancy pregnancies childbirth fertility infertility conception conceive miscarriage delivery
son sons daughter daughters beta beti बेटा बेटी baby babies child children offspring progeny kids garbh garbhavati garbhvati pregnancy santan santaan
bachcha bachche baccha bacche bachchon bacchon aulaad aulad bacha bache bachha bachhe putra
गर्भ गर्भवती गर्भावस्था गर्भधारण गर्भपात प्रसव प्रेगनेंसी प्रेग्नेंसी प्रेग्नेंट संतान सन्तान संतानयोग संतानप्राप्ति निःसंतान
बच्चा बच्चे बच्चों पुत्र पुत्री औलाद
lifespan longevity death dead die dies dying suicide mortality maut mrityu mrityoo marunga marungi marenge maru maroge marna jeeyunga jiyunga jiyungi
aayu ayu जीवनकाल आयु दीर्घायु आयुर्मान मृत्युतिथि मृत्युकाल अल्पायु मृत्यु मौत मरूंगा मरूँगा मरूंगी मरूँगी मरेगा मरेंगे आत्महत्या
stock stocks crypto lottery gambling gamble satta investment investments invest investing
शेयर लॉटरी सट्टा निवेश
convicted conviction acquitted saza saja सजा दोषसिद्धि lawsuit lawsuits litigation legal court courts verdict judgment judgement acquittal bail
mukadma mukadme mukaddama mukaddme mukadama mukadame kacheri adalat faisla kanooni kanuni
मुकदमा मुकदमे मुकद्दमा अदालत न्यायालय कोर्ट कानूनी कानून फैसला जमानत
""").split()
)

_PHRASES = re.compile(
    r"(?:^| )(?:heart attack|share market|life span|life expectancy|how (?:long|many years).*?(?:liv(?:e|ing)|survive)|"
    r"how long is (?:my|his|her) life|how many years (?:do i have left|are left)|give birth|having a kid|have a kid|long life|short life|live long|live to|जीवन प्रत्याशा|लंबी उम्र|लम्बी उम्र|lambi umar|lambi umr|"
    r"(?:kitni|kitne|kitna) (?:jee[^ ]*|umar|umr|saal (?:ji[^ ]*|jee[^ ]*|zinda)|jiyunga|jiyungi)|(?:umar|umr) kitni|"
    r"kab tak (?:ji\w*|jee\w*|zinda)|(?:उम्र|उमर) कितनी|कितनी (?:उम्र|उमर)|"
    r"(?:कब तक|कितने साल|कितना) (?:जि[ऊउएय][^ ]*|जी[^ ]*|जिंदा|जिन्दा)|जीवन काल|"
    r"(?:case|केस) (?:won|outcome|result|win|jeet[^ ]*|jit[^ ]*|haar[^ ]*|जीत[^ ]*|हार[^ ]*|का|में)|"
    r"(?:win|lose|winning|losing) (?:(?:my|the|this|our) )?case)(?: |$)"
)


def refused_topic(question: str) -> bool:
    words = _words(question)
    return bool(_TOPICS.intersection(words.split()) or _PHRASES.search(words))


def barred_outcome(text: str) -> bool:
    # In chart output Cancer is also a zodiac sign. Untrusted verses and
    # incoming questions still go through the full topic list.
    zodiac = r"(?:(?:in|sign|Lagna is|Jupiter|and) |[(,] ?|sign: )Cancer(?=[, )]|$)|^Cancer(?=,)"
    return refused_topic(re.sub(zodiac, " zodiac ", text, flags=re.I))


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?।॥])\s+|\n+", text.strip()) if s.strip()]


def _claim(text: str) -> str:
    return " ".join(normalize(text).rstrip("।॥.!? ").split())


_STATUS = {
    "you are manglik": "manglik",
    "you are not manglik": "not manglik",
    "आप मांगलिक हैं": "मांगलिक दोष है",
    "आप मांगलिक नहीं हैं": "मांगलिक दोष नहीं है",
}


def check_support(text: str, sources: dict[str, str]) -> tuple[bool, list[str]]:
    """Require a complete sentence per citation. Preserve order, conditions, dates and polarity."""
    problems = []
    for sentence in sentences(text):
        ids = CITE.findall(sentence)
        claim = _claim(CITE.sub("", sentence))
        if not claim or not ids or barred_outcome(claim):
            problems.append("empty, uncited or barred claim")
            continue
        personal = re.search(r"(?:^| )(?:you|your|आप(?:का|की|के|को|में)?|तुम(?:्हारा|्हारी|्हारे)?)(?: |$)", claim)
        for cid in ids:
            fact = re.fullmatch(r"F[0-9]+", cid)
            if personal and not fact:
                problems.append("personal claim needs a chart fact")
                continue
            evidence = [_claim(s) for s in sentences(sources.get(cid, ""))]
            # Only a computed status may be quoted without its explanatory clause.
            if fact and claim in _STATUS and any(s.partition(":")[0] == _STATUS[claim] for s in evidence):
                continue
            if claim not in evidence:
                problems.append(f"unsupported by [{cid}]")
    return bool(text.strip()) and not problems, problems
