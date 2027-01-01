# Plan: Explain a match result, its doshas and exceptions, and panchang questions, with cited facts

Why: Ask accepts one birth only, and facts() holds no matching or panchang facts, although the owner's brief requires cited answers for both. The top failure in the case against is a family with a high score and a dosha that still goes to a pandit, which the research also names as the biggest risk.
- From the matching screen, the user can ask why a koota scored as it did, whether a Nadi or Bhakoot cancellation applies and what a one-sided Manglik means, in Hindi and English
- The answer states the score, each dosha, each exception found and which points the sources do not settle, and every sentence is cited
- A fixture with a high score and Nadi dosha gives the same conclusion in both languages and gives no marry or do-not-marry verdict
- A panchang question about a chosen date and city answers from computed panchang facts

## Changes to make

# Plan: cited answers for matching and panchang

This is a plan only. I changed no files and ran no tests.

**Needs your OK: ADR 0002 conflicts with this task.** Amendment point 2 says every fact must cover half the question's terms. Under that rule, "Why is Nadi 0?" would drop a Manglik dosha, but the task requires every dosha to be stated. I propose a dated amendment: the 50% floor still decides *whether* we answer. Once one match fact passes it, the score, doshas, exceptions and unsettled points are always included.

## Flow

```
question + match or panchang → barred topic? → refused
  → no fact passes the 50% floor, or wrong city/day → no-source
  → facts that answer the question, then (match only) the full summary → cited answer
```

These answers skip the local model. ADR 0002 only lets it copy source sentences, and it could leave out a dosha.

## Steps

1. **Write failing tests first** in new `tests/test_context_answers.py`, plus `tests/test_matching.py`, `tests/test_api.py` and `tests/test_citations.py`.

2. **Fill the matching gaps in `src/jyotish_vidya/matching.py`.**
   - Add Gana cancellation when Gana scores 0. It applies if the lords are mutual friends, Tara is a full 3/3, or the signs match but the nakshatras differ.
   - Return each Moon's pada. Scores do not change.

3. **Add `src/jyotish_vidya/context_facts.py` with `match_facts(result)`.** Each fact has Hindi and English text, a rule ID, search words and a kind: `score`, `koota`, `dosha`, `exception` or `unsettled`. The unsettled facts, added only when they apply, are:
   - Only one partner is Manglik: our rule covers only both being Manglik.
   - Same nakshatra and same sign: the Nadi rule does not cover a pada difference.
   - A good total with an uncancelled dosha: no rule says which outweighs the other.
   - The Bhakoot cancellation and Manglik exception are tradition, with no verse confirmed.
   - Mars counts only from Venus: the rule includes Venus, but `manglik()` ignores it for the status.

4. **Add `panchang_facts(result)` to the same file.**
   - Cover the five limbs, sunrise and sunset, month, samvat, Rahu Kaal, Yamaganda, Gulika and Abhijit.
   - Every fact names its date and city. End times include the date when they pass midnight.
   - Take the city name from `places.py` by coordinates, otherwise show the coordinates. Client text must never enter a cited fact.

5. **Connect them in `src/jyotish_vidya/rag.py`.**
   - `answer()` gains optional `match` and `panchang` arguments. `facts()` and chart answers stay as they are.
   - Build the full answer without the 4-fact limit in `_rule_only()`.
   - Never quote the score bands ("Excellent", "Not recommended") or the `manglik-matching` text.
   - In `src/jyotish_vidya/knowledge/rules.toml`, make the `koota-yoni` clause about avoiding marriage its own sentence, so match answers can leave it out.
   - Return `no-source` if the question names a different city or day. Treat "rahu kal" as Rahu Kaal, not "tomorrow".
   - "Should we marry?" returns the facts and "do not decide on the number alone". "When will I marry?" stays `no-source`.

6. **Extend `/api/ask` in `src/jyotish_vidya/api.py`.**
   - Accept `match` (two births) or `panchang` (day, latitude, longitude, time zone).
   - The server recalculates the result and never trusts one sent by the browser.
   - Return 422 for more than one context, a bad date or a bad time zone. Responses stay `no-store`.

7. **Add an ask box to the matching and panchang screens** in `src/jyotish_vidya/web/app.js`, `index.html` and `style.css`.
   - Include example questions in Hindi, Hinglish and English.
   - Keep the exact births or date used for the result on screen. Clear the answer on a new result, and ask again on a language change.
   - Look up a tapped citation in its own answer. Today one global `lastAsk` would mix up F1 between screens.

8. **Update the docs and run the checks.**
   - Edit `docs/adr/0002-rag-citations.md`, `docs/sources.md`, `docs/privacy.md`, `README.md` and `docs/knowledge/decisions.md`.
   - Run `make test-unit` and `bash scripts/check.sh`, then try both screens in a browser.

## Tests for each criterion

| Criterion | Proof |
|---|---|
| Ask from the matching screen | API tests in Hindi and English for a koota score, Nadi and Bhakoot cancellation (applies and does not), and one-sided Manglik. Ask box checked by hand in the browser. |
| Complete and cited | For all 27×27 nakshatra pairs plus sign-boundary cases, the answer has the score and every dosha, exception and unsettled point. It also passes `check_citations` and `check_support`. |
| High score with Nadi dosha | Bride Punarvasu (Gemini), groom Hasta (Virgo): **24.5/36**, Nadi 0, no cancellation. Hindi and English must cite the same facts in the same order, with no verdict wording. I worked this score out by hand; the test will confirm it. |
| Panchang for a date and city | Delhi, 28 Dec 2026: Krishna Panchami until 14:58, Rahu Kaal 08:30–09:47. Also a second city, a wrong-city question and an end time after midnight. |

## Risks
- **The match card still shows a verdict.** This couple would see "Very good" above an answer that gives none. I left it because the task covers answers only, but I recommend changing it next.
- **Gana dosha has no agreed cutoff.** I use 0 points, as for Nadi and Bhakoot. A Rakshasa bride with a Deva groom scores 1, so it is not flagged.
- **"Verdict" and "फैसला" are refused as legal terms**, even in a matching question. I would leave that guard alone.

**Not checked:** I could not read your Obsidian notes (permission not granted). `HANDOFF.md` and `docs/architecture.md` do not exist here, so I followed the current module layout.
