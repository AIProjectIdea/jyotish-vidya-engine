#!/usr/bin/env bash
# mcp-hub:context
# Claude Code SessionStart, SubagentStart and UserPromptSubmit hook, written by `mcp-hub
# init`. Before an agent starts work it refreshes this repository's code graph and adds the
# graph, the decisions note and a context pack to the conversation (`mcp-hub hook`).
# It fails open: on any error it exits 0. Where mcp-hub is not installed it says so, so a
# session never works without the graph unnoticed.
event="${1:-session-start}"
input="$(cat 2>/dev/null || true)"
if command -v mcp-hub >/dev/null 2>&1; then
  printf '%s' "$input" | mcp-hub hook "$event" 2>/dev/null || true
elif command -v py >/dev/null 2>&1 && [ -f "${CLAUDE_PROJECT_DIR:-.}/mcp-hub.py" ]; then
  printf '%s' "$input" | py -I "${CLAUDE_PROJECT_DIR:-.}/mcp-hub.py" hook "$event" 2>/dev/null || true
elif [ "$event" = session-start ]; then
  name=SessionStart
  case "$input" in *'"SubagentStart"'*) name=SubagentStart ;; esac
  printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"'"$name"'","additionalContext":"mcp-hub is not installed here, so this session has no Graphify or Graphsnip context, which this repository requires. Before any other work: in a codespace run `bash devkit.sh`; elsewhere install mcp-hub and run `mcp-hub up --graph-only`. If neither works, tell the user before you continue. Read docs/knowledge/decisions.md first either way."}}'
fi
exit 0
