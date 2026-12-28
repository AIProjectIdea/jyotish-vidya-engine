#!/usr/bin/env bash
# mcp-hub:graphsnip-nudge
# Claude Code PreToolUse hook. Runs graphsnip's hook (nudge mode) and lets at most
# GRAPHSNIP_NUDGE_MAX nudges (default 3) through per session. Written by `mcp-hub init`.
# It fails open: if graphsnip or python is missing, or anything goes wrong, it prints
# nothing and exits 0, so the tool call goes ahead. It never denies a call.
command -v graphsnip >/dev/null 2>&1 || exit 0
if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
elif command -v python >/dev/null 2>&1; then
  PYTHON=python
else
  exit 0
fi
input="$(cat 2>/dev/null)" || exit 0
out="$(printf '%s' "$input" | graphsnip hook pretooluse 2>/dev/null)" || exit 0
[ -n "$out" ] || exit 0
GS_INPUT="$input" GS_OUT="$out" GS_MAX="${GRAPHSNIP_NUDGE_MAX:-3}" \
  GS_DIR="${CLAUDE_PROJECT_DIR:-.}/.graphsnip/nudges" "$PYTHON" - <<'PY' 2>/dev/null || true
import json, os, pathlib, re, sys

out = json.loads(os.environ["GS_OUT"])
spec = out.get("hookSpecificOutput") or {}
if spec.get("permissionDecision") == "deny":
    sys.exit(0)  # fail open even if graphsnip was switched to strict mode
if spec.get("permissionDecision") or not spec.get("additionalContext"):
    sys.stdout.write(json.dumps(out))  # not a nudge (e.g. graphsnip's output filter)
    sys.exit(0)
payload = json.loads(os.environ["GS_INPUT"] or "{}")
session = re.sub(r"[^A-Za-z0-9_.-]", "_", str(payload.get("session_id") or "default"))[:100]
counter = pathlib.Path(os.environ["GS_DIR"]) / session
seen = int(counter.read_text() or 0) if counter.is_file() else 0
if seen >= int(os.environ["GS_MAX"]):
    sys.exit(0)
counter.parent.mkdir(parents=True, exist_ok=True)
counter.write_text(str(seen + 1))
sys.stdout.write(json.dumps(out))
PY
exit 0
