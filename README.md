# Jyotish Vidya Engine

A Hindi-first Vedic astrology (Jyotish) engine and web app. Every answer shows where it comes from.

- **Janam Kundli**: North and South Indian charts (D1 and D9), planets with nakshatra, pada, house and dignity, janma panchang
- **Kundli Milan**: 36-point Ashtakoota with every koota explained, cancellations noted, Manglik on both sides
- **Panchang**: tithi, nakshatra, yoga and karana with end times, Amanta and Purnimanta month, Vikram and Shaka samvat, Rahu Kaal, Yamaganda, Gulika, Abhijit, for about 70 cities or any latitude and longitude
- **Doshas**: Manglik (from Lagna, Moon and Venus, with exceptions), Kaal Sarp (12 types), Sade Sati and Dhaiya with exact dates
- **Vimshottari Dasha**: Mahadasha, Antardasha and Pratyantar
- **Yogas**: Pancha Mahapurusha, Gajakesari, Budhaditya, Chandra-Mangala, Kemadruma (with cancellation), Neecha Bhanga
- **Rashifal**: daily, weekly and monthly, from the planets' real transits from the Moon sign
- **पूछें (Ask)**: a chart-aware assistant on a local model. Every sentence cites a computed fact or a rule, and invented citations are rejected.

No signup, no ads, and birth data is never stored. Hindi, Hinglish and English.

## Run it on this PC
```
uv venv --python 3.11 .venv
uv pip install -e ".[dev]"
.venv/Scripts/jyotish setup                # downloads NASA JPL DE440s once (~32 MB)
.venv/Scripts/jyotish serve                # http://127.0.0.1:8077
```
For the assistant, install [Ollama](https://ollama.com) and pull the two models it uses: `ollama pull qwen3:14b` and `ollama pull bge-m3`. Without them it still answers, from the rules alone.

Command line:
```
jyotish kundli 1990-08-15 06:30 --place Delhi
jyotish panchang --place Varanasi --date 2026-12-28
jyotish match 1992-03-10 09:15 Jaipur 1990-08-15 06:30 Delhi
jyotish ask "मेरी साढ़ेसाती कब शुरू होगी?" --birth 1990-08-15 06:30 --place Delhi
jyotish corpus add brihat-jataka.txt --work "Brihat Jataka" --edition "N. Chidambaram Iyer, 1885" --licence public-domain
```
API docs: `/api/docs` while the server runs.

## Check
`bash scripts/check.sh` runs lint and 58 tests on this PC. Add `--llm` to also ask the local model three questions. There are no GitHub Actions.

## How it works
```mermaid
flowchart LR
  B[Birth date, time, place] --> E[ephemeris.py<br/>Skyfield + JPL DE440s<br/>Lahiri ayanamsa]
  E --> K[kundli.py] --> D[dasha / yogas / doshas / matching]
  E --> P[panchang.py] & R[rashifal.py]
  D --> F[Numbered facts F1..Fn]
  Q[Question] --> RET[BM25 + bge-m3<br/>rules.toml + public-domain corpus]
  F & RET --> L[qwen3:14b via Ollama]
  L --> C{Every sentence cited?<br/>Every citation real?}
  C -- yes --> A[Answer + sources + verification level]
  C -- no, after one retry --> RO[Rule-only answer] --> A
```

## Docs
- [VALIDATION.md](docs/VALIDATION.md): market, the GOAT to beat (AstroSage), verdict and wedge
- [ADR 0001](docs/adr/0001-ephemeris.md): Skyfield and JPL, not AGPL Swiss Ephemeris
- [ADR 0002](docs/adr/0002-rag-citations.md): how the assistant cites and why it cannot invent
- [verification.md](docs/verification.md): accuracy against Swiss Ephemeris
- [sources.md](docs/sources.md): rule sources, verification levels, which texts are legal to add
- [privacy.md](docs/privacy.md): DPDP Act, disclaimers, distribution

Jyotish is a traditional discipline, not an established science. Do not base health, money, legal or marriage decisions on it alone.
