"""HTTP API and the web app.

Privacy (DPDP Act 2023): birth details arrive only in POST bodies (never in URLs), are used for
the one calculation and are not stored or logged; there are no accounts. See docs/privacy.md.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import charts_svg, dasha, doshas, ephemeris, kundli, matching, panchang, places, rag, rashifal, yogas
from .constants import NAKSHATRAS, WEEKDAYS, YOGAS, karana_name, tithi_name
from .knowledge import corpus, rules

WEB = Path(__file__).parent / "web"
app = FastAPI(title="Jyotish Vidya", version="0.1.0", docs_url="/api/docs", redoc_url=None)


class Birth(BaseModel):
    date: str = Field(examples=["1990-08-15"])
    time: str = Field(examples=["06:30"])
    tz: str = "Asia/Kolkata"
    lat: float = Field(ge=-66.5, le=66.5)  # beyond the polar circles the Lagna is not defined well
    lon: float = Field(ge=-180, le=180)
    place: str = ""

    def moment(self) -> datetime:
        try:
            tz = ZoneInfo(self.tz)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise HTTPException(422, f"unknown time zone {self.tz}") from exc
        try:
            local = datetime.fromisoformat(f"{self.date}T{self.time}")
        except ValueError as exc:
            raise HTTPException(422, "date must be YYYY-MM-DD and time HH:MM") from exc
        if not 1850 <= local.year <= 2149:
            raise HTTPException(422, "dates from 1850 to 2149 are supported")
        return local.replace(tzinfo=tz)

    def chart(self) -> kundli.Kundli:
        return kundli.compute(self.moment(), self.lat, self.lon, self.place)


class MatchRequest(BaseModel):
    bride: Birth
    groom: Birth


class PanchangRequest(BaseModel):
    day: str = Field(min_length=10, max_length=10)
    lat: float = Field(ge=-66.5, le=66.5)
    lon: float = Field(ge=-180, le=180)
    tz: str = "Asia/Kolkata"


class AskRequest(BaseModel):
    match: MatchRequest | None = None
    panchang: PanchangRequest | None = None
    question: str = Field(min_length=2, max_length=500)
    birth: Birth | None = None
    lang: str = "hi"
    use_llm: bool = True


def _private(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


def _janma_panchang(moment: datetime) -> dict:
    t = ephemeris.to_time(moment)
    ti = panchang.LIMBS["tithi"](t)
    ph, pe, nh, ne = tithi_name(ti)
    n = panchang.LIMBS["nakshatra"](t)
    y = panchang.LIMBS["yoga"](t)
    kh, ke = karana_name(panchang.LIMBS["karana"](t))
    wd = moment.weekday()
    return {
        "tithi_hi": f"{ph} {nh}",
        "tithi_en": f"{pe} {ne}",
        "nakshatra_hi": NAKSHATRAS[n][0],
        "nakshatra_en": NAKSHATRAS[n][1],
        "yoga_hi": YOGAS[y][0],
        "yoga_en": YOGAS[y][1],
        "karana_hi": kh,
        "karana_en": ke,
        "vara_hi": WEEKDAYS[wd][0],
        "vara_en": WEEKDAYS[wd][1],
    }


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "rules": len(rules()), "corpus": corpus.listing()}


@app.get("/api/model")
def model() -> dict:
    return rag.model_status()


@app.get("/api/places")
def place_search(q: str = Query(min_length=1, max_length=40)) -> list[dict]:
    return places.search(q)


@app.post("/api/kundli")
def kundli_endpoint(b: Birth, response: Response, lang: str = "hi") -> dict:
    _private(response)
    k = b.chart()
    now = datetime.now(UTC)
    periods = dasha.vimshottari(k.planets["moon"].longitude, k.birth, depth=3)
    lord, _run, left = dasha.balance(k.planets["moon"].longitude)
    return {
        "kundli": k.as_dict(),
        "charts": {
            "north": charts_svg.north(k, lang),
            "south": charts_svg.south(k, lang),
            "north_d9": charts_svg.north(k, lang, "D9"),
            "south_d9": charts_svg.south(k, lang, "D9"),
        },
        "janma_panchang": _janma_panchang(k.birth),
        "dasha": {
            "balance": {"lord": lord, "years": round(left, 2)},
            "periods": [p.as_dict(depth=2) for p in periods],
            "current": [p.as_dict(depth=1) for p in dasha.current(periods, now)],
        },
        "yogas": yogas.detect(k),
        "doshas": {
            "manglik": doshas.manglik(k),
            "kaal_sarp": doshas.kaal_sarp(k),
            "sade_sati": doshas.sade_sati(k.moon_sign, now),
        },
    }


@app.get("/api/panchang")
def panchang_endpoint(
    lat: float = Query(ge=-66.5, le=66.5),
    lon: float = Query(ge=-180, le=180),
    tz: str = "Asia/Kolkata",
    day: str | None = None,
    place: str = "",
) -> dict:
    try:
        d = date.fromisoformat(day) if day else datetime.now(ZoneInfo(tz)).date()
        if not 1850 <= d.year <= 2149:
            raise ValueError("dates from 1850 to 2149 are supported")
        return panchang.compute(d, lat, lon, tz, place)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/api/match")
def match_endpoint(m: MatchRequest, response: Response) -> dict:
    _private(response)
    return matching.match(m.bride.chart(), m.groom.chart())


@app.get("/api/rashifal")
def rashifal_endpoint(
    sign: int = Query(ge=0, le=11), period: str = "daily", day: str | None = None, tz: str = "Asia/Kolkata"
) -> dict:
    d = date.fromisoformat(day) if day else datetime.now(ZoneInfo(tz)).date()
    if period == "daily":
        return rashifal.daily(sign, d, tz)
    if period in ("weekly", "monthly"):
        return rashifal.span(sign, d, 7 if period == "weekly" else 30, tz)
    raise HTTPException(422, "period is daily, weekly or monthly")


@app.post("/api/ask")
def ask_endpoint(a: AskRequest, response: Response) -> dict:
    _private(response)
    if sum(x is not None for x in (a.birth, a.match, a.panchang)) > 1:
        raise HTTPException(422, "Choose one question context")
    pair = match_endpoint(a.match, response) if a.match else None
    day = panchang_endpoint(**a.panchang.model_dump()) if a.panchang else None
    k = a.birth.chart() if a.birth else None
    return rag.answer(
        a.question, k, lang="hi" if a.lang == "hi" else "en", use_llm=a.use_llm, match=pair, panchang=day
    )


@app.get("/api/source")
def source_endpoint(id: str) -> dict:
    record = rag.source_record(id)
    if record is None:
        raise HTTPException(404, "Unknown citation")
    return record


@app.get("/api/knowledge")
def knowledge_endpoint() -> list[dict]:
    return [
        {k: r[k] for k in ("id", "topic", "title_hi", "title_en", "source", "locus", "checked")}
        for r in rules().values()
    ]


app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB / "index.html")
