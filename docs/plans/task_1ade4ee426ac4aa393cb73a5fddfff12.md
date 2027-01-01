# Plan: Show the cited rule or verse text when the user taps any citation

Why: The selling point is that a buyer can check the statement, but /api/ask sources carry only an ID, a citation string and a level (rag.py:451-459), with no text. The kundli, matching and rashifal screens print bare IDs such as 'manglik-houses'. This raises differentiation and answers the reviewers' co
- Every citation on the Ask, kundli, matching and rashifal screens opens its text in the selected language, with work, chapter or verse and verification level
- Rules marked 'tradition', 'unchecked' or 'method' say in plain Hindi that no checked verse supports them
- An API test confirms that every citation ID these screens emit resolves to a source record

## Changes to make

**Plan (design only).** No files were changed and no tests were run. The task doesn't conflict with ADR 0001 or 0002. `HANDOFF.md` and `docs/architecture.md` don't exist in this worktree.

1. **One source record per citation.** Change `src/jyotish_vidya/knowledge/__init__.py` and `src/jyotish_vidya/rag.py`.
   - `documents()` also carries title, work and chapter or verse for rules and added verses.
   - A new `rag.source_record(id)` returns `id`, `kind`, Hindi and English title, text and locus, `work`, `checked`, `checked_hi`, `note_hi` and `note_en`.
   - The notes are set only for `tradition`, `unchecked` and `method`. The Hindi one reads: **"इस बात के पीछे कोई जाँचा हुआ श्लोक नहीं है।"**
   - Verse levels are shown as stored, never upgraded.

2. **Serve it.**
   - `src/jyotish_vidya/api.py` gets `GET /api/source?id=…`, which returns 404 for an unknown ID.
   - `/api/ask` `sources` in `rag.py` carry the same record, on both the normal and refusal paths. Existing keys stay.

3. **Fix added verses that can't open, or could open the wrong text.** Both problems come from reading the code; I haven't reproduced them.
   - In `rag.py`, `_CITE` must accept Devanagari digits (`०-९`). Without this, such a verse ID is rejected or dropped.
   - In `src/jyotish_vidya/knowledge/corpus.py`, `load()` gives repeated verse IDs a `-2`, `-3` suffix, so one ID never points to two texts.

4. **One citation chip and one tap handler** in `src/jyotish_vidya/web/app.js`.
   - A `cite(id)` helper makes a button with `data-cite`. A single delegated click handler opens the record.
   - Use it on Ask (answer, facts and sources), kundli, matching and rashifal. Also use it on panchang: it's outside the criteria, but costs three lines.
   - Take IDs from the API's `rule` fields where they exist, not from hard-coded strings.
   - Tapping `F3` shows that chart fact, then the record of the rule behind it.
   - Fix the answer's citation pattern to match step 3.

5. **The dialog.** Change `src/jyotish_vidya/web/index.html`, `src/jyotish_vidya/web/style.css` and `app.js`.
   - It shows title, text, work, chapter or verse, level and the no-verse note.
   - Rule text is labelled as a summary of the rule, not a quotation, even at `verse` level.
   - The Hindi note always appears; English is added under it for Hinglish and English.
   - A failed lookup shows an error in the dialog.

6. **Tests.** Add `tests/test_citations.py`.

   | Criterion | What the tests check |
   |---|---|
   | Every citation opens its text | Every rule has Hindi and English text, work, locus and level through `/api/source`. A Devanagari-digit verse and a repeated verse ID resolve to the right text. An unknown ID gives 404. Ask sources carry text, including refusals. `app.js` creates citation chips only in `cite()`. |
   | Plain Hindi "no checked verse" | For every rule, `note_hi` is present exactly when the level is `tradition`, `unchecked` or `method`. |
   | Every emitted ID resolves | Collect `rule` values from the kundli, match, rashifal (all 12 signs), panchang and ask responses. Add the IDs that only appear for some charts (yogas, cancellations, exceptions) and any literal `cite("…")` in `app.js`. Each one, and each `F#` fact's rule, must resolve. |

7. **Verify.** Run `make test-unit` and `scripts/check.sh`. Then tap citations on all five screens in all three languages in a browser, because the repo has no JavaScript tests.

8. **Record and commit.** Add one line to `docs/knowledge/decisions.md` and commit locally. Leave out the already-modified `.mcp.json` and `.codex/config.toml`.

**Limits of "selected language"** (my defaults):
- **Hinglish:** rule text shows in English, as the rest of the app already does. Real Hinglish text would mean writing it for every rule.
- **Added verses:** they show in their original language, with a line saying so.
- **Work and locus:** for built-in rules these stay as written in `rules.toml`, which is in English.
