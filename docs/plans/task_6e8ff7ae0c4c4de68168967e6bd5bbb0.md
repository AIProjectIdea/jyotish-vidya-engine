# Plan: Make verse import accurate and traceable, then ingest the 1885 Brihat Jataka

Why: No classical book is in the corpus. The splitter (corpus.py:18) only finds a number at the start of a line, so Sanskrit numbering at the end of a verse is missed. Devanagari verse numbers would produce IDs that the citation pattern (rag.py:318) rejects. Long chunks are cut silently at 1500 character
- Tests cover end-of-verse ॥१॥ numbering, Devanagari digits, unique IDs and no silent truncation
- Import refuses a source without edition, licence, India and US status, proof URL and file hash
- Each verse carries a page reference and a checked or unchecked OCR flag, and only page-checked verses can be shown as 'verse checked'
- Embeddings are built at import and reused after a restart

## Changes to make

I've finished reading the code, ADRs and the 1885 scan's catalogue record. Here is the plan; I edited nothing and ran no tests.

# Plan: accurate, traceable verse import, then the 1885 Brihat Jataka

It fits ADR 0001 and ADR 0002. Barred-topic filtering, the 50% coverage rule and optional Ollama all stay.

**Source found:** [Wellcome Collection](https://wellcomecollection.org/works/afmgm695) holds the Foster Press, Madras, 1885 edition under a Public Domain Mark.
- It offers OCR for each page, with printed page labels.
- Its whole-book text has no reliable page breaks, so I'll use the per-page files.
- Stanzas are numbered `1.` at the start and restart in each chapter. Iyer's notes sit under `NOTES.`
- The OCR is poor to moderate, and some stanza numbers are misread.

## Steps

1. **Commit failing tests first.** They go in `tests/test_corpus_import.py` (new), using a small page-marked fixture and no network. I'll also update these files:
   - `tests/test_knowledge_rag.py` and `tests/test_citations.py`: the new import call, and `unchecked` where they now expect `text`. The embedding retry test will need one vector per text.
   - `tests/conftest.py`: a temporary embedding cache, so tests never write to the real one.

2. **Rewrite the splitter in `src/jyotish_vidya/knowledge/corpus.py`.**
   - The source file declares `numbering = "start"` or `"end"`, so nothing is guessed. `end` handles `॥१॥`, `।।१।।`, `||1||` and ranges.
   - Text over 1500 characters is split into linked parts at sentence ends, never cut. Short blocks and text before the first verse are kept.
   - Translator's notes become separate records, never labelled as verses.
   - Final IDs are stored at import, unique, and checked against `guard.CITE`. Existing Devanagari IDs keep their form.
   - Two Hindi titles currently get the same file name and overwrite each other. I'll fix that too.
   - The import reports missing, repeated or out-of-order verse numbers.

3. **Require a source record in the same file.** `corpus.add(path, manifest)` reads a TOML file.
   - It refuses the import if any of these is missing: work, edition, licence, India status with reason, US status with reason, `https` proof URL or SHA-256.
   - It also refuses a hash that doesn't match the file, a status that isn't cleared, or text without page markers.
   - Files are written atomically, so a failed import leaves the old corpus intact.

4. **Add page references and the OCR flag**, in `corpus.py`, `src/jyotish_vidya/knowledge/__init__.py`, `src/jyotish_vidya/rag.py` and `src/jyotish_vidya/web/app.js`.
   - Every verse stores its printed page or page range and starts as `unchecked`.
   - `jyotish corpus check ID --page N --by NAME` records a person's check, tied to a hash of that verse's text. If the text changes, the check lapses.
   - Only a verse with a valid check shows "verse checked". Notes and older imports never do.
   - The page appears in the citation.

5. **Save embeddings**, in `src/jyotish_vidya/knowledge/vectors.py` (new) and `rag.py`.
   - Import embeds in batches and saves vectors in the data folder, keyed by model name and text hash.
   - After a restart, only new or changed text is embedded. I'll also remove the silent 2000-character cut here.
   - A damaged file or wrong vector size triggers a rebuild.
   - Without Ollama the import still succeeds and reports embeddings as pending. They are built at first semantic use.

6. **Update the command line and mutation check.**
   - `src/jyotish_vidya/cli.py`: `corpus add FILE --source FILE.toml`, `corpus check`, and checked/unchecked counts in `corpus list`.
   - `pyproject.toml`: add `corpus.py` and `vectors.py` to the existing `make test-mutation` target, which already fails below 60%.

7. **Ingest the book.**
   - New files: `scripts/fetch_brihat_jataka.py` and `sources/brihat-jataka-1885.toml`. The script downloads the page OCR and builds the page-marked text. The TOML pins its hash and the scan's hash.
   - I'll correct only chapter headings and verse numbers, each against its page image and listed in the TOML.
   - The book goes into the data folder, not the repo, as `docs/sources.md` requires.
   - I'll report verses, notes, numbering gaps and how many passages the topic filter hides.

8. **Document, verify and commit locally.**
   - Update `README.md`, `docs/sources.md`, `docs/VALIDATION.md` and `docs/knowledge/decisions.md`.
   - Run `make test-unit`, `bash scripts/check.sh` and `make test-mutation`.
   - Restart the app and confirm a Brihat Jataka citation opens with its page and "not yet checked".

## Tests for each criterion

| Criterion | Proof in `tests/test_corpus_import.py` |
|---|---|
| Numbering, digits, IDs, truncation | `॥१॥` closes the right verse; Devanagari IDs pass the citation check; repeated numbers and Hindi titles stay unique; every source word survives import |
| Refusals | One case per missing field, plus wrong hash, uncleared status and no page markers; nothing is written |
| Page and OCR flag | Verses spanning two pages; new verses are `unchecked`; only a valid check gives `verse`; edited text, notes and old imports do not |
| Embeddings | Built at import; a fresh process embeds only the question; changed text re-embeds alone; import works without Ollama |

## Decisions for the reviewer

1. **India status.** I found no death date for Iyer. Indian copyright lasts for the author's life plus 60 years, so he would have to have lived past 1966 for it to still apply. He was already a graduate in 1885, so that is very unlikely. I recommend accepting it as public domain, with "death date not found" in the recorded reason. US status is clear from the 1885 publication date.
2. **Who checks verses.** I recommend that only a person can mark one checked. The whole book will therefore start as "not yet checked".

## Limits

- **Hidden verses:** the topic filter drops verses mentioning children, death or illness, and also the sign "Cancer". I won't loosen it here.
- **Hindi questions:** they will rarely match this English text, because the coverage rule compares words.
- **Not read:** permission was refused for your Obsidian note and the Graphify query, so I used the engine's graph pack. `HANDOFF.md` and `docs/architecture.md` don't exist here.
