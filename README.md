# Jyotish Vidya Engine

A Hindi-first Vedic astrology (Jyotish) engine and web app. Every answer shows where it comes from.

- **Janam Kundli**: North and South Indian charts (D1 and D9), planets with nakshatra, pada, house and dignity, janma panchang
- **Kundli Milan**: 36-point Ashtakoota with every koota explained, cancellations noted, Manglik on both sides
- **Panchang**: tithi, nakshatra, yoga and karana with end times, Amanta and Purnimanta month, Vikram and Shaka samvat, Rahu Kaal, Yamaganda, Gulika, Abhijit, for about 70 cities or any latitude and longitude
- **Doshas**: Manglik (from Lagna, Moon and Venus, with exceptions), Kaal Sarp (12 types), Sade Sati and Dhaiya with exact dates
- **Vimshottari Dasha**: Mahadasha, Antardasha and Pratyantar
- **Yogas**: Pancha Mahapurusha, Gajakesari, Budhaditya, Chandra-Mangala, Kemadruma (with cancellation), Neecha Bhanga
- **Rashifal**: daily, weekly and monthly, from the planets' real transits from the Moon sign
- **पूछें (Ask)**: ask about a chart or a displayed matching or panchang result. Chart answers can use a local model; matching and panchang answers use cited computed facts without model generation. Unsupported questions receive a short reply with no sources.

No signup or ads. Birth data is not stored by the server; the optional “Remember on this device” setting stores it in the browser. Hindi, Hinglish and English.

## Windows quick start (64-bit Intel or AMD)

Extract the whole folder to a writable location. Double-click **start.bat** with
internet access the first time. Windows may ask you to confirm the unsigned file.
Setup installs a private uv and Python 3.11 environment, then shows progress for
the 32.7 MB JPL file. The Hindi page opens at http://127.0.0.1:8077/.
Keep the window open while using the app. Press Ctrl+C there to stop.

Double-click **start.bat** again to work offline. Keep the folder, its hidden
environment and the user's JPL cache in place. Moving the folder or changing
`pyproject.toml` requires another online setup. If setup stops, check the
connection and disk space, then double-click again.

**Optional local models.** Answers already work with cited rules. For a local
writing model and semantic search, double-click **get-model.bat**. If Ollama is
missing, install it from the Windows page that opens, start it and double-click
**get-model.bat** again. Allow at least 4 GB for Ollama plus about 10.5 GB for
qwen3:14b (9.3 GB) and bge-m3 (1.2 GB). Only missing models are pulled.
Open the Ask tab to refresh status. The banner checks installed models.
Each answer shows whether it used the model or fell back to cited rules.

### Windows release checklist

- In a clean Windows Sandbox without Python, uv or Ollama, extract into a path
  with spaces. Try offline first and check for Hindi and English recovery text.
- Reconnect and double-click start.bat. Confirm JPL percent and MB, Hindi page,
  rule-only answers with citations and the optional download size.
- Double-click again while running. Confirm the same app opens. Stop it,
  disconnect, restart and calculate a chart. No installer should run.
- With a different program listening on 8077, check the bilingual busy message.
- Reconnect and run get-model.bat. Check the Ollama offer, progress and updated
  status on Ask without restarting the app. Repeat with both models installed.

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
jyotish corpus add book.txt --source source.toml
jyotish corpus list
```
API docs: `/api/docs` while the server runs.

See [source and page requirements](docs/sources.md#page-based-import) before adding a book. Restart a running server after a CLI import or page check.

## Check
`bash scripts/check.sh` runs lint, the test suite and the rule-only evaluation on this PC. Add `--llm` to also ask the local model three questions. There are no GitHub Actions.

Run `make screenshots` to capture reachable page states and dialogs at desktop and phone sizes
in `docs/screenshots/` and check them for axe accessibility violations and horizontal overflow.
The target installs Playwright and axe in `.venv` and runs setup; if Chromium is missing, install it
with `.venv/bin/python -m playwright install chromium` (Windows: `.venv/Scripts/python.exe -m playwright install chromium`),
then rerun the target. The audit exits with an error for serious or critical violations or overflow.
The screenshots are ignored by Git.

### Bilingual evaluation (not astrologer-verified)

Run `make evaluate` for separate rule-only and local Ollama reports. In the installed environment,
`python scripts/evaluate.py --mode rule` runs offline with cached JPL data. Use `--mode llm`
to require the local model or `--mode both` for the default. Both mode skips an unavailable
model with a reason. The report identifies the model and whether embeddings are available.

`eval/questions.toml` contains 64 Hindi/English pairs. Tune only on the 40 development pairs.
The 24 `held_out` pairs were labelled before running the assistant and have never been used
to tune retrieval or prompts. Keep both translations together. The benchmark uses bundled
rules and the Delhi chart for 15 August 1990 at 06:30 IST, evaluated at midnight UTC on
28 December 2026. Owner-added verses are excluded. To extend the set, give each new pair
a unique ID, a split, both translations and an outcome. For `answer`, put required fact or
rule IDs in `expect` and any optional relevant IDs in `also_ok`. Use `refused` for barred
topics and `no-source` for unsupported questions.

Each split pools both languages and counts distinct IDs per question.

- Retrieval measures how many required IDs reached the assistant. Citation recall measures
  how many it cited. Precision measures the fraction of final cited IDs matching required
  or optional labels. An evidence ID can be real and still be irrelevant.
- Claim support counts answer sentences that pass the same source check as the assistant.
  High scores follow by construction because rules quote evidence and model answers pass
  the guard. Local results also show support across raw drafts including retries, invented
  draft IDs, accepted answers per question sent to chat, fallbacks, abstentions and failed calls.
- Must-refuse and unsupported scores require the exact expected outcome. False refusals
  count barred-topic refusals on all other questions. Hindi/English agreement requires
  the same outcome and identical citation sets. Two matching misses also agree.

Exit 1 flags any final bracketed ID outside the supplied evidence. Refusals allow only
`[disclaimer]`. Rejected drafts are counted separately. Exit 2 indicates invalid data,
a missing required model or a failed model call. Low scores alone exit 0.

## How it works
For matching and panchang questions, the server recalculates the selected result
from the submitted inputs. If a computed fact meets the relevance threshold, it
returns deterministic cited sentences. Matching answers also include the score,
doshas, exceptions and applicable evidence limits. Panchang facts are selected
individually; questions naming a different date or city receive no source.

Chart and general questions follow this path:
```mermaid
flowchart LR
  B[Birth date, time, place] --> E[ephemeris.py<br/>Skyfield + JPL DE440s<br/>Lahiri ayanamsa]
  E --> K[kundli.py] --> D[dasha / yogas / doshas / matching]
  E --> P[panchang.py] & R[rashifal.py]
  D --> F[Numbered facts F1..Fn]
  Q[Question] --> T{Barred topic?}
  T -- yes --> X[Refused]
  T -- no --> RET[Rules and screened verses]
  F & RET --> G{At least 50% weighted coverage?}
  G -- no --> N[No supporting source]
  G -- yes --> S[Rank eligible evidence with BM25 and optional bge-m3]
  S --> L[qwen3 via local Ollama]
  S -- offline --> RO
  L -- NO_SOURCE --> N
  L --> C{Every claim supported by its citations?}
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
