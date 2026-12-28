# Jyotish Calculation Engine — Architecture Outline

## Goal
Accurate, classical Parashari Jyotish calculations that match AstroSage / Drik Panchang quality on core features, with a clean modern mobile-first interface and optional chart-aware AI insights.

## Core Calculation Stack
1. **Ephemeris**: Swiss Ephemeris (pyswisseph) or pure alternatives (pyephemera / vedic-panchang). Use JPL DE431/DE440 data.
2. **Ayanamsa**: Lahiri (Chitrapaksha) as default. Support Raman and KP as options.
3. **House system**: Whole Sign (standard Parashari) as primary. Sripati optional.
4. **Nodes**: Mean nodes (traditional Vedic).

## Modules (priority order)

### Phase 1 — Core Free Tools
- Birth chart (Lagna + planetary longitudes, signs, nakshatras, padas)
- North Indian + South Indian chart rendering
- Vimshottari Dasha (Maha + Antar minimum; Pratyantar later)
- Ashtakoot matching (36-point Guna Milan) + Manglik / Kaal Sarp / Sade Sati checks
- Daily Panchang (Tithi, Nakshatra, Yoga, Karana, Rahu Kaal, Abhijit)
- Basic Yoga detection (Mahapurusha, Gajakesari, etc.)

### Phase 2 — Engagement
- Personalized daily/weekly insight driven by current Mahadasha + major transits (not pure GPT)
- Shareable chart images / simple PDF
- Muhurat finder (basic events)
- Baby name letters by Nakshatra/Rashi
- Lucky color/number/gem (simple rule-based)

### Phase 3 — Depth
- Full Shodashavarga (D1–D60)
- Shadbala / Ashtakavarga
- More yogas with cancellation rules
- Optional light AI chat that receives the calculated chart JSON as context

## Existing Open-Source Starting Points (research only — evaluate license & accuracy)
- https://github.com/adarshj322/dashaflow (Swiss + Lahiri, dashas, yogas)
- https://github.com/chethandvg/vedic-astrology-toolkit
- https://pypi.org/project/vedic-panchang/
- https://github.com/srinidhi-git/astro-app

**Recommendation**: Do not copy code blindly. Use as reference for API design and verify outputs against AstroSage / Drik Panchang on a set of known birth charts.

## Verification Strategy
- Maintain a small set of reference charts (famous or personal) with expected Lagna, Moon nakshatra, current Mahadasha.
- Compare planetary longitudes to within 1 arc-minute of established sources.
- Document every rule with source (BPHS chapter, Phaladeepika, etc.).

## Tech Stack Suggestion
- Backend: Python (FastAPI) + pyswisseph or vedic-panchang
- Frontend: Next.js / React (mobile-first, Hindi + Hinglish)
- Charts: SVG or canvas (North/South styles)
- Optional AI: Pass structured chart JSON to LLM with strict system prompt that forbids inventing positions
