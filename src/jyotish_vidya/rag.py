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

from . import dasha, doshas, yogas
from .constants import NAKSHATRAS, PLANET_NAMES, SIGNS
from .knowledge import CHECK_HI, NO_VERSE_LEVELS, citation, rules
from .knowledge import corpus as corpus_mod
from .kundli import Kundli

OLLAMA = os.environ.get("JYOTISH_OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.environ.get("JYOTISH_LLM_MODEL", "qwen3:14b")
EMBED_MODEL = os.environ.get("JYOTISH_EMBED_MODEL", "bge-m3")
_TOKEN = re.compile(r"[^\s.,;:!?()\[\]{}\"'।॥\-/|]+")
_STOP = {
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
    return [t for t in (w.lower() for w in _TOKEN.findall(text)) if t not in _STOP and len(t) > 1]


# ---------------- documents ----------------


def documents() -> list[dict]:
    docs = []
    for r in rules().values():
        docs.append(
            {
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
        )
    for c in corpus_mod.load():
        work = f"{c['work']} ({c['edition']})"
        hi, en = [], []
        if c["chapter"]:
            hi.append(f"अध्याय {c['chapter']}")
            en.append(f"Chapter {c['chapter']}")
        if c["verse"]:
            hi.append(f"श्लोक {c['verse']}")
            en.append(f"Verse {c['verse']}")
        locus_hi = ", ".join(hi) or "क्रमांक उपलब्ध नहीं"
        locus_en = ", ".join(en) or "Unnumbered passage"
        docs.append(
            {
                "id": c["id"],
                "kind": "verse",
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
                "checked": "text",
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
    doc = _index().by_id.get(cid)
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
        idx.embeddings = _embed([d["search"][:2000] for d in idx.docs])
    return idx.embeddings


def _cos(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def retrieve(query: str, k: int = 6, boost: set[str] | None = None, semantic: bool = True) -> list[dict]:
    idx = _index()
    bm = idx.scores(query)
    top = max(bm) or 1.0
    score = [s / top for s in bm]
    if semantic:
        vecs = _embeddings()
        q = _embed([query]) if vecs else None
        if vecs and q:
            score = [0.5 * s + 0.5 * max(0.0, _cos(q[0], v)) for s, v in zip(score, vecs, strict=True)]
    boost = boost or set()
    ranked = sorted(
        range(len(idx.docs)), key=lambda i: -(score[i] + (0.35 if idx.docs[i]["id"] in boost else 0))
    )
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
            f"No Sade Sati now; the next one is {nxt['start']} to {nxt['end']} ({which_en}); {now_en}",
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
- If the material does not answer the question, say so in one sentence and cite [disclaimer].
- Be gentle and non-frightening; never sell remedies or gems; never predict death, illness or disaster.
- Write in {lang}. 3 to 7 short sentences."""


def _prompt(question: str, fs: list[dict], passages: list[dict], lang: str) -> tuple[str, str]:
    key = "hi" if lang == "hi" else "en"
    f_text = "\n".join(f"[{f['id']}] {f[key]}" for f in fs)
    p_text = "\n".join(
        f"[{p['id']}] {p['text_hi'] if key == 'hi' else p['text_en']} (source: {p['cite']})" for p in passages
    )
    system = SYSTEM.format(lang="Hindi (Devanagari)" if lang == "hi" else "simple English")
    return system, f"FACTS:\n{f_text}\n\nPASSAGES:\n{p_text}\n\nQUESTION: {question}"


_CITE = re.compile(r"\[([A-Za-z0-9०-९:\.\-]+)\]")


def check_citations(text: str, allowed: set[str]) -> tuple[bool, list[str]]:
    """Every sentence must carry at least one citation, and every citation must be allowed."""
    problems = []
    sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", text.strip()) if s.strip()]
    if not sentences:
        return False, ["empty answer"]
    for s in sentences:
        cites = _CITE.findall(s)
        if not cites:
            problems.append(f"no citation: {s[:60]}")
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


def related(question: str, text: str) -> bool:
    """A word of the question (3+ letters) starts a word of the text, or the other way round."""
    q = [t for t in tokens(question) if len(t) >= 3]
    words = tokens(text)
    return any(w.startswith(t) or (len(w) >= 3 and t.startswith(w)) for t in q for w in words)


def _rule_only(question: str, fs: list[dict], passages: list[dict], lang: str) -> str:
    """An answer built only from facts and rules: always correct, never fluent."""
    key = "hi" if lang == "hi" else "en"
    stop = "।" if key == "hi" else "."

    def cited(text: str, cid: str) -> list[str]:
        parts = [s.strip().rstrip("।.!?") for s in re.split(r"(?<=[.!?।])\s+", text.strip()) if s.strip()]
        return [f"{s} [{cid}]{stop}" for s in parts if s]

    passage_ids = {p["id"] for p in passages}
    lines: list[str] = []
    chosen = [f for f in fs if related(question, f["hi"] + " " + f["en"])]
    chosen += [f for f in fs if f["rule"] in passage_ids and f not in chosen]
    for f in chosen[:4]:
        lines += cited(f[key], f["id"])
    for p in passages[:3]:
        lines += cited(p["text_hi"] if key == "hi" else p["text_en"], p["id"])
    return " ".join(lines)


# Questions the assistant does not answer (docs/VALIDATION.md: consumer-law, health-claim and
# trust risk). It says so and points to a professional.
_REFUSE = re.compile(
    r"pregnan|garbh|गर्भ|प्रेग्नें|disease|illness|cancer|bimari|बीमार|रोग|इलाज|surgery|ऑपरेशन|death|maut|मृत्यु|"
    r"मौत|die\b|stock|share market|शेयर|crypto|lottery|लॉटरी|satta|सट्टा|invest|निवेश|court case|मुकदमा|lawsuit|"
    r"suicide|आत्महत्या",
    re.I,
)
REFUSAL = {
    "hi": "इस सवाल का उत्तर यह सहायक नहीं देता: स्वास्थ्य, गर्भ, मृत्यु, निवेश या कानूनी मामलों में कृपया डॉक्टर, "
    "वकील या वित्तीय सलाहकार से बात करें। [disclaimer]",
    "en": "This assistant does not answer questions about health, pregnancy, death, investments or legal cases; "
    "please consult a doctor, lawyer or financial adviser. [disclaimer]",
}


def answer(
    question: str,
    k: Kundli | None = None,
    lang: str = "hi",
    use_llm: bool = True,
    timeout: float = 120.0,
    moment: datetime | None = None,
) -> dict:
    if _REFUSE.search(question):
        return {
            "answer": REFUSAL["hi" if lang == "hi" else "en"],
            "mode": "refused",
            "facts": [],
            "sources": [source_record("disclaimer")],
            "rejected_draft_problems": [],
        }
    fs = facts(k, moment) if k else []
    passages = retrieve(
        question,
        k=6,
        boost={f["rule"] for f in fs if related(question, f["hi"] + " " + f["en"])},
    )
    if "disclaimer" not in {p["id"] for p in passages}:
        passages.append(_index().by_id["disclaimer"])
    allowed = {f["id"] for f in fs} | {p["id"] for p in passages}
    text, mode, problems = None, "rule-only", []
    if use_llm:
        system, user = _prompt(question, fs, passages, lang)
        for _attempt in range(2):
            draft = _llm(system, user, timeout)
            if not draft:
                break
            ok, problems = check_citations(draft, allowed)
            if ok:
                text, mode = draft, f"llm:{LLM_MODEL}"
                break
            user += (
                "\n\nYOUR PREVIOUS DRAFT WAS REJECTED: "
                + "; ".join(problems[:5])
                + ". Write it again: every sentence must end with an allowed citation."
            )
    if text is None:
        text = _rule_only(question, fs, passages, lang)
    cited = set(_CITE.findall(text))
    sources = [source_record(p["id"]) for p in passages if p["id"] in cited]
    return {
        "answer": text,
        "mode": mode,
        "facts": [f for f in fs if f["id"] in cited],
        "sources": sources,
        "rejected_draft_problems": problems[:5],
    }
