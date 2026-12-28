---
description: Answer a code question or task from the graphsnip code graph (exact code, token-budgeted)
argument-hint: <question or task> | symbol NAME | impact NAME | outline PATH | savings
allowed-tools: mcp__graphsnip__gs_route, mcp__graphsnip__gs_pack, mcp__graphsnip__gs_find, mcp__graphsnip__gs_symbol, mcp__graphsnip__gs_impact, mcp__graphsnip__gs_outline, mcp__graphsnip__gs_savings, Read, Task, Agent
model: haiku
---
Use the graphsnip code graph (Graphify under the hood) to answer from exact code instead of reading whole files.

Request: $ARGUMENTS

Step 1. Your first tool call must be `gs_route` (task = the request, client = "claude", running_tier = "light"), once, for the request as a whole. Do not search, grep or read any file before it.
   - If the result says ESCALATE to <tier>, print exactly one line: `Escalating to <model> (<tier> tier) and continuing...`, then call the Agent tool (also called Task) with subagent_type `graphsnip-<tier>` and, as its prompt, the user's full original request. Return the subagent's answer as your answer. Call no other tool yourself.
   - Otherwise continue.

Step 2. Pick the first row that fits the request:

| Request looks like | Do this |
|---|---|
| empty, or "savings" / "stats" | call `gs_savings` and report tokens saved, % saved and the call count |
| "symbol NAME" | call `gs_symbol` with NAME |
| "impact NAME" or "what breaks if I change NAME" | call `gs_impact` with NAME, then `gs_symbol` on the top dependents if needed |
| "outline PATH" | call `gs_outline` with PATH |
| "find ..." or "where is ..." | call `gs_find` with the question |
| anything else (a question or a task) | call `gs_pack` with the request as the task, then answer from the returned code |

Rules:
- Start from the graph: call `gs_pack` (or the matching graphsnip tool) before any built-in search, grep or file read, even when the request is vague. Use your own words to rephrase the request if the first result is thin, and try `gs_find` before falling back.
- Answer from the returned code and `file:line` references. Read a file directly only if the graph has no match or you need a literal string, config or docs.
- If the graphsnip tools are missing or fail, say once: run `graphsnip doctor` in the repo. Then carry on with your normal tools (search, read files, run commands) and still complete the request; never stop because graphsnip is unavailable.
- If the request is an action rather than a code question (run tests, coverage, builds, git), just do it with your normal tools; use the graph only to find the relevant code.
- Keep the answer short. If a graphsnip tool reported token numbers, finish with one line `graphsnip: ~N tokens returned vs ~M for grep+read` using exactly those numbers; if no tool ran or none reported numbers, omit that line.
