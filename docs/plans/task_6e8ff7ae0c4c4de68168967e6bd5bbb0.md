# Plan: Make verse import accurate and traceable, then ingest the 1885 Brihat Jataka

**Status:** The importer, reproducible staging, citation checks and associated tests are implemented. The repository does not record a completed scan review or book import; the corpus is local to each data directory. The edition's hashes are not pinned in the template, and the translator's death date remains unverified. Do not treat ingestion or legal clearance as established by the implementation.

Why: The earlier splitter missed Sanskrit numbering at the end of a verse, citation IDs did not support Devanagari numbers, and long chunks could be truncated.
- Tests cover end-of-verse ॥१॥ numbering, Devanagari digits, unique IDs and no silent truncation
- Import refuses a source without edition, licence, India and US status, proof URL and file hash
- Each verse carries a page reference and a checked or unchecked OCR flag, and only page-checked verses can be shown as 'verse checked'
- Embeddings are built at import and reused after a restart

## Gaps addressed in code

| # | Gap | Where |
|---|---|---|
| A | A numbered footnote inside `NOTES` is stored as a verse. | `corpus.py:105-110` |
| B | A wrapped note line such as "Chapter X. of his work" starts a false chapter, so later verses get the wrong reference. | `corpus.py:22` |
| C | Two built-in rules show "verse checked" with no page record. One cites only a website. | `rules.toml:275`, `rules.toml:359` |
| D | The book's hashes aren't pinned, and OCR corrections can't be reproduced. | `sources/brihat-jataka-1885.toml` |
| E | If embedding fails partway, all finished batches are lost. | `vectors.py:54-63` |
| F | `corpus add`, `check` and `list` have no command-line test. | `cli.py` |

## Implementation and remaining work

Steps 1–5 and 7 describe the implemented changes; the test table below names tests now present. Step 6 and the import/restart check in step 8 remain unverified until their results are recorded. Test execution and historical test-first order are not established by this plan.

1. **Commit failing tests first** for gaps A–F, in `tests/test_corpus_import.py` and `tests/test_knowledge_rag.py`. Existing assertions stay as they are.

2. **Fix the splitter** in `src/jyotish_vidya/knowledge/corpus.py`.
   - Inside a note, a number at or below the chapter's last verse stays in the note, and the import warns about it.
   - A chapter line followed by lowercase prose is not a heading.
   - Higher-numbered footnotes remain ambiguous, so step 6 checks them against the scan.

3. **Enforce "verse checked" for rules** in `src/jyotish_vidya/knowledge/__init__.py` and `src/jyotish_vidya/knowledge/rules.toml`.
   - A rule marked `verse` must have an edition, page and proof URL, or loading fails.
   - `koota-yoni` and `nadi-dosha-cancellation` become `unchecked` until someone records a page.

4. **Keep finished embedding batches** in `src/jyotish_vidya/knowledge/vectors.py`. If a later batch fails, the valid ones are saved and the next attempt resumes. A wrong vector size still clears the cache.

5. **Make staging reproducible** in `scripts/fetch_brihat_jataka.py` and `sources/brihat-jataka-1885.toml`.
   - Pin the raw OCR hash and the final text hash separately.
   - List each correction with its page, old text, new text and reason. Staging refuses one that doesn't match exactly once on its page.
   - Pin the PDF hash only if two downloads match. Otherwise keep it in the local manifest only.
   - Leave the correction list out of each stored verse.

6. **Ingest the book** into the data folder, never Git.
   - Stage it, then compare chapter headings, verse numbers and import warnings with the page images. Correct only headings and numbers.
   - Import it, then report verses, notes, remaining warnings, hidden passages and embedding status.
   - Every verse stays `unchecked`.
   - If Wellcome can't be reached, I'll report the ingest as not done.

7. **Update the command help, mutation scope and docs.**
   - `src/jyotish_vidya/cli.py`: add `corpus check` to the help text.
   - `pyproject.toml`: add `knowledge/__init__.py` to the mutation paths. `make test-mutation` already fails below 60%.
   - `docs/sources.md`, `docs/VALIDATION.md` and `docs/knowledge/decisions.md`: record the new behaviour.

8. **Verify and commit locally.**
   - Run `make test-unit`, `bash scripts/check.sh` and `make test-mutation`.
   - Import, restart the app, and open a Brihat Jataka citation. It should show its page and "not yet checked".
   - Leave the existing `.mcp.json` and `.codex/config.toml` changes out of the commit.

## Tests for each criterion

Tests are in `tests/test_corpus_import.py` unless noted.

| Criterion | Already there | To add |
|---|---|---|
| Numbering, digits, IDs, truncation | `test_end`, `test_end_notes`, `test_preserve_short_and_sentence_boundaries`, `test_repeated_verses` (`tests/test_citations.py`) | `test_footnote_stays_note`, `test_wrapped_chapter_reference` |
| Import refusals | `test_required`, `test_refuse`, `test_atomic` | `test_cli_corpus`, including a refusal |
| Page and OCR flag | `test_check`, `test_import_and_check_again` | `test_verse_rule_needs_page` (`tests/test_knowledge_rag.py`) |
| Embeddings | `test_restart`, `test_cache_damage_and_batching` | `test_partial_embedding_resumes` |
| Ingest | `test_wellcome_staging`, `test_wellcome_v2` | `test_corrections_apply_once`, `test_raw_and_final_hashes` |

## Outstanding source decision

1. **Is the India status acceptable?** The template says `cleared`, but also says the translator's death date is unverified. Copyright would still apply only if they lived past 1966, and they were already a graduate in 1885. I recommend accepting it, with that reasoning recorded. Step 6 depends on your answer.
The two rules now have `unchecked` status pending page evidence; their scores do not change.

## Limits

- **Test order:** the earlier commits added tests and code together. Only the new gaps can be test-first without rewriting history.
- **Hidden verses:** the topic filter also hides verses that mention the sign Cancer, and any passage containing square brackets. I'll report the count but not loosen the filter.
