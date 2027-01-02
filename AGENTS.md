<!-- graphsnip:begin -->
## Code navigation (graphsnip)

This repo is indexed as a code knowledge graph (Graphify). Use the `graphsnip` MCP tools before grep or whole-file reads:

1. `gs_pack(task)` first for "how does X work" or before a change. It returns the exact relevant code, ranked and token-budgeted.
2. `gs_find(question)` to locate things; `gs_outline(path)` before opening a big file.
3. `gs_symbol(name)` to read one function/class instead of the whole file.
4. `gs_impact(name)` before changing a signature or behaviour.
5. Fall back to grep/Read for literal strings, config, docs, or when the graph has no match.

Prefer `Read` with `offset`/`limit` over whole-file reads. If you need long test/build output, run it through `graphsnip run -- <command>` to compress it.
Interactive map: `graphify-out/graph.html`. Savings dashboard: `.graphsnip/dashboard.html` (`graphsnip report`).
<!-- graphsnip:end -->

<!-- mcp-hub:graph-first:begin -->
## graphify — MANDATORY LOCAL GRAPH-FIRST WORKFLOW

Before reading ANY source file, running ANY grep on source code, or exploring ANY directory manually in THIS repository, you MUST query THIS repository's local knowledge graph first. PreToolUse hooks will deny your tool calls if you violate this.

Claude Code, Grok and Codex all load these rules. mcp-hub's hooks refresh the graph when a session starts and add a context pack for your first request to the conversation. Start from that pack and from `docs/knowledge/decisions.md`. Call Graphify (`gs_pack` / `graphify query`) and GraphSnip (`gs_find`, `gs_symbol`, `gs_impact`, `gs_outline`) before any other work.

Step 0 — Recall: Read `docs/knowledge/decisions.md` (recent decisions and why; the session-start hook adds it for you). Open other notes in `docs/knowledge/` only when the task needs them.
Step 1 — Orient: Call `gs_pack(task="<the user's question>", budget=8000)`. If the graph is cold, run `graphify .` or `graphify . --update` first.
Step 2 — Drill down: Use `gs_find`, `gs_symbol`, `gs_impact`, `gs_outline`, or `graphify query`.
Step 3 — Read source: Read only the specific files the graph points to.
Step 4 — Answer or edit.
Step 5 — Record: When you make or change a decision a later session needs, add one line at the top of the list in `docs/knowledge/decisions.md` (date, decision, why). Keep that list to about 20 lines; move older ones to `docs/knowledge/decisions-archive.md`.

No change of any kind (new file, edit, delete, commit) before Graphsnip AND Graphify are read in this session: `graph-gate.py` refuses it and shows you what they say. In a new repository, run `mcp-hub init` before the first file.

Never do: Start with `Read`, `cat`, `ls -R`, `find`, `grep -r`, or `rg` on source code. The gate fires on ALL source reads.

**Branches (mandatory):** work on `Ideas/NewFeatures` (create it from `main` if it is missing); commit and push every change there. Never commit or push to `main`: the owner merges. Create no other branch or pull request unless the owner asks. `architecture-atlas` and `obsidian-brain` are the exception: they use `main` only. Read any other repository only from its `main`.
<!-- mcp-hub:graph-first:end -->

<!-- orchestrator:project:begin -->
## Project build, run and test

- On 64-bit Intel or AMD Windows, extract the project to a writable folder and double-click `start.bat`. First setup needs internet; later starts use the stamped `.venv` and cached JPL data offline. Keep the window open while using the app.
- Ollama is optional. Double-click `get-model.bat` to set up the same environment and pull missing local models; the app can answer from cited rules without them. `GET /api/model` only reports model status.
- For development, install Python 3.11 and uv, create `.venv` and install `.[dev]` as described in README. Run `make test-unit` for tests or `bash scripts/check.sh` for lint and tests; `--llm` adds local model checks.
- Run `make screenshots` for desktop and phone screenshots and accessibility checks. Install Chromium separately with the environment's `python -m playwright install chromium` when prompted; captures go to `docs/screenshots/`.
- The Windows double-click and offline flow still require the manual Windows release checklist in README.
<!-- orchestrator:project:end -->
