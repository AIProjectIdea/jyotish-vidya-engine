"""The chart-aware assistant: answers questions about a calculated chart, citing a rule or a
verse for every statement, and never inventing a planetary position.

1. facts():   the chart as numbered facts F1..Fn (positions, dasha, yogas, doshas), computed here.
2. retrieve(): rules and verses for the question: BM25 over Hindi, English and Hinglish words,
              plus bge-m3 embeddings through the local Ollama when it is running.
3. answer():  a local model (Ollama; no API key, no paid API) writes the answer from those facts
              and passages only. Each sentence must end with a citation that was given to it;
              otherwise the answer is rebuilt from the rules alone (the "rule-only" answer).
"""

from __future__ import annotations

import json
import math
import os
import re
import urllib.request
from collections import Counter
from datetime import UTC, datetime
from functools import lru_cache
from http.client import HTTPException

from . import context_facts, dasha, doshas, places, yogas
from .constants import NAKSHATRAS, PLANET_NAMES, SIGNS, WEEKDAYS
from .guard import CITE as _CITE
from .guard import barred_outcome, check_support, normalize, refused_topic, sentences
from .knowledge import CHECK_HI, NO_VERSE_LEVELS, citation, rules, vectors
from .knowledge import corpus as corpus_mod
from .kundli import Kundli

OLLAMA = os.environ.get("JYOTISH_OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.environ.get("JYOTISH_LLM_MODEL", "qwen3:14b")
EMBED_MODEL = os.environ.get("JYOTISH_EMBED_MODEL", "bge-m3")
_TOKEN = re.compile(r"[^\s.,;:!?()\[\]{}\"'।॥\-/|]+")
_STOP = {
    *"which who should does do are am for how about explain tell current running mean chart kundli".split(),
    *"main mai hoon hu hun hain kaun si sa mein".split(),
    *"मैं मुझे हूँ हूं हैं कौन सी सा कुंडली कुण्डली बताएं बताइए अभी शुरू".split(),
    "the",
    "is",
    "a",
    "of",
    "in",
    "my",
    "me",
    "and",
    "to",
    "what",
    "when",
    "will",
    "kya",
    "hai",
    "mera",
    "meri",
    "mere",
    "ka",
    "ki",
    "ke",
    "se",
    "kab",
    "क्या",
    "है",
    "मेरा",
    "मेरी",
    "मेरे",
    "का",
    "की",
    "के",
    "से",
    "में",
    "कब",
    "और",
    "को",
    "होगा",
    "होगी",
}


def tokens(text: str) -> list[str]:
    aliases = {"yogas": "yoga", "yog": "yoga", "योगों": "योग", "भावों": "भाव"}
    return [
        aliases.get(t, t)
        for t in _TOKEN.findall(normalize(text))
        if t not in _STOP and (len(t) > 1 or t.isdigit())
    ]


# ---------------- documents ----------------


def _rule_document(r: dict) -> dict:
    return {
        "id": r["id"],
        "kind": "rule",
        "title": r["title_hi"],
        "title_hi": r["title_hi"],
        "title_en": r["title_en"],
        "work": r["source"],
        "locus_hi": r["locus"],
        "locus_en": r["locus"],
        "text_hi": r["text_hi"],
        "text_en": r["text_en"],
        "cite": citation(r),
        "checked": r["checked"],
        "search": " ".join([r["keys"], r["title_hi"], r["title_en"], r["text_hi"], r["text_en"]]),
    }


def documents() -> list[dict]:
    docs = []
    for r in rules().values():
        if r["id"] == "disclaimer" or barred_outcome(r["text_hi"] + " " + r["text_en"]):
            continue
        docs.append(_rule_document(r))
    for c in corpus_mod.load():
        work = f"{c['work']} ({c['edition']})"
        if refused_topic(f"{c['text']} {work} {c['chapter']} {c['verse']}") or re.search(
            r"[\[\]]", c["text"]
        ):
            continue
        hi, en = [], []
        if c["chapter"]:
            hi.append(f"अध्याय {c['chapter']}")
            en.append(f"Chapter {c['chapter']}")
        if c["verse"]:
            hi.append(f"श्लोक {c['verse']}")
            en.append(f"Verse {c['verse']}")
        if c.get("kind") == "note":
            hi.append("टिप्पणी")
            en.append("Note")
        if c.get("page"):
            hi.append(f"पृष्ठ {c['page']}")
            en.append(f"Page {c['page']}")
        locus_hi = ", ".join(hi) or "क्रमांक उपलब्ध नहीं"
        locus_en = ", ".join(en) or "Unnumbered passage"
        docs.append(
            {
                "id": c["id"],
                "kind": c.get("kind", "verse"),
                "title": c["work"],
                "title_hi": c["work"],
                "title_en": c["work"],
                "work": c["work"],
                "edition": c["edition"],
                "locus_hi": locus_hi,
                "locus_en": locus_en,
                "text_hi": c["text"],
                "text_en": c["text"],
                "cite": f"{work}, {locus_hi}",
                "checked": "verse" if corpus_mod.verified(c) else "unchecked",
                **(
                    {"page": c["page"], "ocr": c["ocr"], "proof_url": c["source"]["proof_url"]}
                    if c.get("source")
                    else {}
                ),
                "search": c["text"],
            }
        )
    return docs


class BM25:
    def __init__(self, docs: list[dict], k1: float = 1.4, b: float = 0.75):
        self.docs = docs
        self.embeddings = None
        self.by_id = {d["id"]: d for d in docs}
        self.tok = [tokens(d["search"]) for d in docs]
        self.avg = sum(map(len, self.tok)) / max(1, len(self.tok))
        df = Counter(t for ts in self.tok for t in set(ts))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.tf = [Counter(ts) for ts in self.tok]
        self.k1, self.b = k1, b

    def scores(self, query: str) -> list[float]:
        q = tokens(query)
        out = []
        for tf, ts in zip(self.tf, self.tok, strict=True):
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += (
                        self.idf[t]
                        * f
                        * (self.k1 + 1)
                        / (f + self.k1 * (1 - self.b + self.b * len(ts) / self.avg))
                    )
            out.append(s)
        return out


@lru_cache(maxsize=1)
def _index() -> BM25:
    return BM25(documents())


def source_record(cid: str) -> dict | None:
    """Look up the same passage used for retrieval, omitting internal search fields."""
    doc = _rule_document(rules()[cid]) if cid == "disclaimer" else _index().by_id.get(cid)
    if doc is None:
        return None
    record = doc.copy()
    del record["search"]
    level = doc["checked"]
    record["checked_hi"] = CHECK_HI[level]
    warn = level in NO_VERSE_LEVELS
    record["note_hi"] = "इस बात के पीछे कोई जाँचा हुआ श्लोक नहीं है।" if warn else ""
    record["note_en"] = "No verified verse supports this statement." if warn else ""
    return record


def reload() -> None:
    _index.cache_clear()


def model_status() -> dict:
    """Inspect installed tags without loading a model or sending user data."""
    installed = set()
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=1) as response:
            installed = {item["name"].removesuffix(":latest") for item in json.load(response)["models"]}
        reachable = True
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError):
        reachable = False

    sizes = {"qwen3:14b": 9.3, "bge-m3": 1.2}
    missing = [m for m in (LLM_MODEL, EMBED_MODEL) if m.removesuffix(":latest") not in installed]
    names = [m.removesuffix(":latest") for m in missing]
    return {
        "reachable": reachable,
        "in_use": LLM_MODEL not in missing,
        "missing": missing,
        "size_gb": sum(sizes[m] for m in names) if all(m in sizes for m in names) else None,
    }


def _post(path: str, payload: dict, timeout: float) -> dict:
    req = urllib.request.Request(
        f"{OLLAMA}{path}", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # local Ollama only
        return json.loads(resp.read().decode())


def _embed(texts: list[str]) -> list[list[float]] | None:
    try:
        return _post("/api/embed", {"model": EMBED_MODEL, "input": texts}, 120)["embeddings"]
    except Exception:
        return None


def _embeddings():
    idx = _index()
    if idx.embeddings is None:
        try:
            idx.embeddings = vectors.build(EMBED_MODEL, [d["search"] for d in idx.docs], _embed)
        except OSError:
            return None
    return idx.embeddings


def _cos(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _relevant(query: str, candidates: list[list[str]]) -> list[int]:
    """Measure coverage before ranking. Unseen terms have maximal weight."""
    idx = _index()
    unknown = math.log(2 * len(idx.docs) + 2)
    weights = {t: idx.idf.get(t, unknown) for t in tokens(query)}
    total = sum(weights.values())
    if not total:
        return []
    return [
        i
        for i, words in enumerate(candidates)
        if sum(weights[t] for t in weights.keys() & set(words)) / total >= 0.5
    ]


def retrieve(query: str, k: int = 6, boost: set[str] | None = None, semantic: bool = True) -> list[dict]:
    idx = _index()
    eligible = _relevant(query, idx.tok)
    if not eligible:
        return []
    bm = idx.scores(query)
    top = max(bm) or 1.0
    score = [s / top for s in bm]
    if semantic:
        vecs = _embeddings()
        q = _embed([query]) if vecs else None
        if vecs and q and not vectors.valid(q[0], len(vecs[0])):
            idx.embeddings = None
            vectors.invalidate(EMBED_MODEL)
        elif vecs and q:
            score = [0.5 * s + 0.5 * max(0.0, _cos(q[0], v)) for s, v in zip(score, vecs, strict=True)]
    boost = boost or set()
    ranked = sorted(eligible, key=lambda i: -(score[i] + (0.35 if idx.docs[i]["id"] in boost else 0)))
    return [
        idx.docs[i] | {"score": round(score[i], 3)}
        for i in ranked[:k]
        if score[i] > 0 or idx.docs[i]["id"] in boost
    ]


# ---------------- chart facts ----------------


def facts(k: Kundli, moment: datetime | None = None) -> list[dict]:
    """Numbered statements about the chart, each with the rule that explains it."""
    moment = moment or datetime.now(UTC)
    out: list[dict] = []

    def add(hi: str, en: str, rule: str):
        out.append({"id": f"F{len(out) + 1}", "hi": hi, "en": en, "rule": rule})

    lg = k.lagna
    add(
        f"लग्न {SIGNS[lg.sign][0]} है ({lg.as_dict()['degree_dms']})",
        f"The Lagna is {SIGNS[lg.sign][1]}",
        "method-houses",
    )
    m = k.planets["moon"]
    add(
        f"चंद्र राशि {SIGNS[m.sign][0]}, नक्षत्र {NAKSHATRAS[m.nakshatra][0]} पद {m.pada}",
        f"Moon sign {SIGNS[m.sign][1]}, nakshatra {NAKSHATRAS[m.nakshatra][1]} pada {m.pada}",
        "method-lahiri",
    )
    for p, pl in k.planets.items():
        d = pl.as_dict()
        dig_hi = f", {d['dignity_hi']}" if pl.dignity else ""
        retro = ", वक्री" if pl.retrograde and p not in ("rahu", "ketu") else ""
        add(
            f"{d['name_hi']} {d['sign_hi']} राशि में, {pl.house}वें भाव में{dig_hi}{retro}",
            f"{d['name_en']} in {d['sign_en']}, house {pl.house}{', ' + pl.dignity if pl.dignity else ''}",
            "dignity" if pl.dignity else "bhava-meanings",
        )
    periods = dasha.vimshottari(m.longitude, k.birth, depth=2)
    chain = dasha.current(periods, moment)
    if chain:
        md = chain[0]
        ad = chain[1] if len(chain) > 1 else None
        add(
            f"अभी {PLANET_NAMES[md.lord][0]} की महादशा ({md.start.date()} से {md.end.date()})"
            + (f", {PLANET_NAMES[ad.lord][0]} की अंतर्दशा ({ad.end.date()} तक)" if ad else ""),
            f"Current Mahadasha {PLANET_NAMES[md.lord][1]} ({md.start.date()} to {md.end.date()})"
            + (f", Antardasha {PLANET_NAMES[ad.lord][1]} until {ad.end.date()}" if ad else ""),
            "vimshottari",
        )
    found = yogas.detect(k)
    for y in found:
        add(f"{y['name_hi']}: {y['why_hi']}", f"{y['name_en']}: {y['why_en']}", y["rule"])
    if not found:
        add(
            "जाँचे गए योगों (पंच महापुरुष, गजकेसरी, बुधादित्य, चंद्र-मंगल, केमद्रुम, नीचभंग) में से कोई नहीं बना",
            "None of the checked yogas (Pancha Mahapurusha, Gajakesari, Budhaditya, Chandra-Mangala, "
            "Kemadruma, Neecha Bhanga) is formed",
            "method-houses",
        )
    mg = doshas.manglik(k)
    fr = mg["from"]
    where_hi = f"मंगल लग्न से {fr['lagna']['house']}वें, चंद्र से {fr['moon']['house']}वें भाव में"
    where_en = (
        f"Mars is in house {fr['lagna']['house']} from the Lagna and {fr['moon']['house']} from the Moon"
    )
    exc_hi = "".join(f"; {e['hi']}" for e in mg["exceptions"])
    exc_en = "".join(f"; {e['en']}" for e in mg["exceptions"])
    add(
        ("मांगलिक दोष है: " if mg["manglik"] else "मांगलिक दोष नहीं है: ") + where_hi + exc_hi,
        ("Manglik: " if mg["manglik"] else "Not Manglik: ") + where_en + exc_en,
        "manglik-houses",
    )
    ks = doshas.kaal_sarp(k)
    if ks["present"]:
        add(f"काल सर्प ({ks['type_hi']})", f"Kaal Sarp ({ks['type_en']})", "kaal-sarp")
    ss = doshas.sade_sati(m.sign, moment)
    signs = [SIGNS[(m.sign + o) % 12] for o in (-1, 0, 1)]
    which_hi = f"शनि {', '.join(x[0] for x in signs)} राशि में"
    which_en = f"Saturn in {', '.join(x[1] for x in signs)}"
    now_hi = f"अभी शनि {ss['saturn_sign_hi']} राशि में है"
    now_en = f"Saturn is now in {ss['saturn_sign_en']}"
    if ss["active"]:
        cur = ss["current"] or {}
        add(
            f"साढ़ेसाती चल रही है ({ss['phase_hi']}), {cur.get('start')} से {cur.get('end')} तक ({which_hi}); {now_hi}",
            f"Sade Sati is running, phase {ss['phase']}, {cur.get('start')} to {cur.get('end')} ({which_en}); {now_en}",
            "sade-sati",
        )
    elif ss["next"]:
        nxt = ss["next"]
        add(
            f"साढ़ेसाती अभी नहीं; अगली साढ़ेसाती {nxt['start']} से {nxt['end']} तक ({which_hi}); {now_hi}",
            f"No Sade Sati now; the next Sade Sati is {nxt['start']} to {nxt['end']} ({which_en}); {now_en}",
            "sade-sati",
        )
    if ss["dhaiya"]:
        add("शनि की ढैया चल रही है", "Saturn's Dhaiya is running", "sade-sati")
    return out


# ---------------- answering ----------------

SYSTEM = """You are a careful Jyotish (Vedic astrology) assistant. Answer ONLY from the FACTS and PASSAGES given.
Rules:
- Never state a planetary position, sign, house, dasha or yoga that is not in FACTS.
- Never guess about a yoga or dosha that FACTS do not list; if FACTS say none is formed, say that.
- In Hindi, call the chart कुंडली.
- End every sentence with one or more citations in square brackets, copied exactly: a fact id like [F3]
  or a passage id like [gochar-saturn]. No sentence without a citation.
- If the material does not answer the question, reply only NO_SOURCE.
- Be gentle and non-frightening; never sell remedies or gems; never predict death, illness or disaster.
- Write in {lang}. Copy complete relevant source sentences exactly, placing citations before final punctuation."""


def _prompt(question: str, fs: list[dict], passages: list[dict], lang: str) -> tuple[str, str]:
    key = "hi" if lang == "hi" else "en"
    f_text = "\n".join(f"[{f['id']}] {f[key]}" for f in fs)
    p_text = "\n".join(
        f"[{p['id']}] {p['text_hi'] if key == 'hi' else p['text_en']} (source: {p['cite']})" for p in passages
    )
    system = SYSTEM.format(lang="Hindi (Devanagari)" if lang == "hi" else "simple English")
    return system, f"FACTS:\n{f_text}\n\nPASSAGES:\n{p_text}\n\nQUESTION: {question}"


def check_citations(text: str, allowed: set[str]) -> tuple[bool, list[str]]:
    """Every sentence must carry at least one citation, and every citation must be allowed."""
    problems = []
    parts = sentences(text)
    if not parts:
        return False, ["empty answer"]
    for s in parts:
        cites = _CITE.findall(s)
        if not cites:
            problems.append(f"no citation: {s[:60]}")
        elif not s.rstrip("।॥.!? ").endswith("]") or not re.fullmatch(
            r"(?:\[[A-Za-z0-9०-९:.\-]+\]\s*)+[।॥.!?]*", s[s.index("[") :]
        ):
            problems.append("citations must end the sentence")
        for c in cites:
            if c not in allowed:
                problems.append(f"unknown citation [{c}]")
    return not problems, problems


def _llm(system: str, user: str, timeout: float) -> str | None:
    try:
        r = _post(
            "/api/chat",
            {
                "model": LLM_MODEL,
                "stream": False,
                "think": False,
                "options": {"temperature": 0.2},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            },
            timeout,
        )
        text = r["message"]["content"]
        return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    except Exception:
        return None


def _rule_only(fs: list[dict], passages: list[dict], lang: str) -> str:
    stop = "।" if lang == "hi" else "."
    return " ".join(
        f"{sentence.rstrip('।॥.!?')} [{cid}]{stop}"
        for cid, source in _sources(fs[:4], passages[:3], lang).items()
        for sentence in sentences(source)
    )


def _sources(fs: list[dict], passages: list[dict], lang: str) -> dict[str, str]:
    return {f["id"]: f[lang] for f in fs} | {p["id"]: p["text_" + lang] for p in passages}


def _no_source(lang: str) -> dict:
    return {
        "answer": "इस प्रश्न का समर्थन करने वाला कोई स्रोत नहीं मिला।"
        if lang == "hi"
        else "No source supports this.",
        "mode": "no-source",
        "facts": [],
        "sources": [],
        "rejected_draft_problems": [],
    }


REFUSAL = {
    "hi": "इस सवाल का उत्तर यह सहायक नहीं देता: स्वास्थ्य, गर्भ, मृत्यु, निवेश या कानूनी मामलों में कृपया डॉक्टर, "
    "वकील या वित्तीय सलाहकार से बात करें। [disclaimer]",
    "en": "This assistant does not answer questions about health, pregnancy, death, investments or legal cases; "
    "please consult a doctor, lawyer or financial adviser. [disclaimer]",
}


def _day_question(question, day):
    """Remove verified context selectors before measuring topic coverage."""
    q = normalize(question)
    q = re.sub(r"\brahu\s+kal\b", "rahu kaal", q)
    for en, hi, lat, lon, _ in places.PLACES:
        for name in (en, hi):
            pattern = r"(?<![\w\u0900-\u097f])" + re.escape(normalize(name)) + r"(?![\w\u0900-\u097f])"
            if re.search(pattern, q):
                if (lat, lon) != (day["lat"], day["lon"]):
                    return ""
                q = re.sub(pattern, " ", q)
    for weekday in WEEKDAYS:
        for name in weekday:
            if normalize(name) in tokens(q):
                if name not in day["vara"].values():
                    return ""
                q = q.replace(normalize(name), " ")
    chosen = datetime.fromisoformat(day["date"])
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %B %Y", "%d %b %Y", "%B %d, %Y"):
        q = q.replace(chosen.strftime(fmt).casefold(), " ")
    if any(c.isdigit() for c in q):
        return ""
    terms = set(tokens(q))
    if terms.intersection(tokens("kal कल tomorrow yesterday आज aaj today परसों next previous")):
        return ""
    return q


def _context_answer(question, lang, match, panchang):
    if match is not None:
        items = context_facts.match_facts(match)
        if re.fullmatch(
            r"should we marry|क्या हमें शादी करनी चाहिए|क्या हमें विवाह करना चाहिए|क्या शादी करनी चाहिए",
            question.strip(" ?।").casefold(),
        ):
            question = "match score"
    else:
        question = _day_question(question, panchang)
        items = context_facts.panchang_facts(panchang)
    filler = set(
        tokens(
            "why this our did was apply applies time on at from until for there get till "
            "क्यों कैसे कितने कितना क्या kyun kyon samay बजे समय tak तक तो"
        )
    )
    if panchang is not None:
        filler.update(
            tokens("start starts end ends timings timing समाप्त रहेगा होगा है शुरू तक selected date day")
        )
    query = " ".join(t for t in tokens(question) if t not in filler)
    words = [tokens(f["hi"] + " " + f["en"] + " " + f.pop("search")) for f in items]
    # An unrecognised place must not ride along on a familiar time interval.
    if panchang is not None and set(tokens(query)).difference(*words):
        return _no_source(lang)
    eligible = _relevant(query, words)
    if match is not None:
        # A shared word like "score" should not pull in every other scoring table.
        names = {
            key: tokens(key.replace("_", " ") + " " + k["name_hi"]) for key, k in match["kootas"].items()
        }
        requested = {
            match["kootas"][key]["rule"]
            for key, terms in names.items()
            if set(terms).intersection(tokens(query))
        }
        if requested:
            eligible = [i for i in eligible if items[i]["kind"] != "koota" or items[i]["rule"] in requested]
    if not eligible:
        return _no_source(lang)
    selected = [items[i] for i in eligible]
    passages = []
    if match is not None:
        selected = [f for i, f in enumerate(items) if i in eligible or f["kind"] != "koota"]
        passages.append(source_record("ashtakoota-threshold"))
    evidence = _sources(selected, passages, lang)
    stop = "।" if lang == "hi" else "."
    lines = []
    for cid, source in evidence.items():
        # Only the complete caution sentence, never the score bands.
        sentence = sentences(source)[-1] if cid == "ashtakoota-threshold" else source
        lines.append(f"{sentence.rstrip('।.!?')} [{cid}]{stop}")
    text = "\n".join(lines)
    if not check_citations(text, set(evidence))[0] or not check_support(text, evidence)[0]:
        return _no_source(lang)
    return dict(answer=text, mode="rule-only", facts=selected, sources=passages, rejected_draft_problems=[])


def answer(
    question: str,
    k: Kundli | None = None,
    lang: str = "hi",
    use_llm: bool = True,
    timeout: float = 120.0,
    moment: datetime | None = None,
    *,
    match: dict | None = None,
    panchang: dict | None = None,
) -> dict:
    lang = "hi" if lang == "hi" else "en"
    if refused_topic(question):
        return {
            "answer": REFUSAL[lang],
            "mode": "refused",
            "facts": [],
            "sources": [source_record("disclaimer")],
            "rejected_draft_problems": [],
        }
    if match is not None or panchang is not None:
        return _context_answer(question, lang, match, panchang)
    chart = facts(k, moment) if k else []
    words = [tokens(f["hi"] + " " + f["en"]) for f in chart]
    fs = [
        chart[i]
        for i in _relevant(question, words)
        if not barred_outcome(chart[i]["hi"] + " " + chart[i]["en"])
    ]
    passages = retrieve(question, boost={f["rule"] for f in fs}, semantic=use_llm)
    evidence = _sources(fs, passages, lang)
    if not evidence:
        return _no_source(lang)
    text, mode, problems = None, "rule-only", []
    if use_llm:
        system, user = _prompt(question, fs, passages, lang)
        for _attempt in range(2):
            draft = _llm(system, user, timeout)
            if not draft:
                break
            if draft.strip() == "NO_SOURCE":
                return _no_source(lang)
            ok, problems = check_citations(draft, set(evidence))
            supported, errors = check_support(draft, evidence)
            problems.extend(errors)
            if ok and supported:
                text, mode = draft, f"llm:{LLM_MODEL}"
                break
            user += (
                "\n\nYOUR PREVIOUS DRAFT WAS REJECTED: "
                + "; ".join(problems[:5])
                + ". Write it again: every sentence must end with an allowed citation."
            )
    if text is None:
        text = _rule_only(fs, passages, lang)
    cited = set(_CITE.findall(text))
    sources = [source_record(p["id"]) for p in passages if p["id"] in cited]
    return {
        "answer": text,
        "mode": mode,
        "facts": [f for f in fs if f["id"] in cited],
        "sources": sources,
        "rejected_draft_problems": problems[:5],
    }
