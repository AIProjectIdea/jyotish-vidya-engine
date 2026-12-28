# Recent decisions

Agents read this before every task, so keep it short: newest first, one line each, about
20 lines. Move older lines to `decisions-archive.md` in this folder.

<!-- - YYYY-MM-DD: what was decided. Why: the reason. -->

- 2026-12-28: Windows starts directly from the stamped environment for offline use. Only get-model.bat pulls optional models, keeping the web API read-only for model status.
- 2026-12-28: Ask and /api/source share one citation record so the displayed text and verification level always match. Hinglish uses English summaries and added verses keep their original language.
- 2026-12-28: `make test-unit` is the test entry point. Lint stays in `scripts/check.sh`. The engine needs a command to run the existing tests.
