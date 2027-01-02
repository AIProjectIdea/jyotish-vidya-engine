# Recent decisions

Agents read this before every task, so keep it short: newest first, one line each, about
20 lines. Move older lines to `decisions-archive.md` in this folder.

<!-- - YYYY-MM-DD: what was decided. Why: the reason. -->
- 2027-01-02: Install Playwright and axe only through `make screenshots` so Windows startup and unit tests stay independent of browser tooling.
- 2027-01-01: Include the full cited match summary after one eligible fact so narrow questions cannot hide doshas. See ADR 0002.

- 2027-01-01: Read Wellcome PrintSpace in position order to exclude margins. Hash the marked OCR before and after page-specific corrections so edits can be reproduced. Require page evidence for verse-level rules.
- 2027-01-01: Remove running headers during Wellcome staging so they cannot pollute continuing verses. After NOTES in end mode, text on a numbered line starts a verse and a bare marker closes the note.
- 2027-01-01: Pair Wellcome printed labels with one-based scan positions because the 1885 edition repeats labels and some scans lack a number.
- 2027-01-01: Bind corpus imports to a rights manifest and file hash. Bind human checks to passage text and page so OCR changes invalidate the badge. Cache document vectors locally by model and text.
- 2027-01-01: Keep held_out pairs frozen and tune only on dev. Fail on invented final references and count rejected drafts separately to measure what reaches users.
- 2026-12-28: Keep pytest below 9.2 in the mutation extra because mutmut 3.5 reads the removed _nodeid field during test collection.
- 2026-12-28: Filter barred topics and require 50% weighted lexical coverage before ranking. Require complete cited sentences to prevent unsupported claims with valid IDs. See ADR 0002.
- 2026-12-28: Windows starts directly from the stamped environment for offline use. Only get-model.bat pulls optional models, keeping the web API read-only for model status.
- 2026-12-28: Ask and /api/source share one citation record so the displayed text and verification level always match. Hinglish uses English summaries and added verses keep their original language.
- 2026-12-28: `make test-unit` is the test entry point. Lint stays in `scripts/check.sh`. The engine needs a command to run the existing tests.
