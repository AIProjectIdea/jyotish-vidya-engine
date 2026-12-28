#!/usr/bin/env python3
"""Fail-open hook entry for Claude, Grok and Codex. stdin is the event JSON.

Written by `mcp-hub init`. It locates `mcp-hub` (or this repository's mcp-hub.py)
and runs `mcp-hub hook <event>`. Any error exits 0 so a session never stops here.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MISSING = (
    'mcp-hub is not installed here, so this session has no Graphify or Graphsnip context, which this '
    'repository requires. Before any other work: in a codespace run `bash devkit.sh`; elsewhere install '
    'mcp-hub and run `mcp-hub up --graph-only`. If neither works, tell the user before you continue. '
    'Read docs/knowledge/decisions.md first either way.')


def project_root() -> Path:
    for env in ('CLAUDE_PROJECT_DIR', 'GROK_WORKSPACE_ROOT'):
        value = os.environ.get(env)
        if value and Path(value).is_dir():
            return Path(value)
    here = Path.cwd().resolve()
    for candidate in [here, *here.parents]:
        if (candidate / 'mcp-hub.py').is_file() or (candidate / '.mcp-hub.json').is_file() \
                or (candidate / '.git').exists():
            return candidate
    return here


def commands(event: str, extra: list) -> list:
    found = []
    hub_py = project_root() / 'mcp-hub.py'
    py = shutil.which('py') or shutil.which('python') or shutil.which('python3')
    if py and hub_py.is_file():
        found.append([py, '-I', str(hub_py), 'hook', event, *extra])
    mcp = shutil.which('mcp-hub')
    if mcp:
        found.append([mcp, 'hook', event, *extra])
    cmd = shutil.which('mcp-hub.cmd')
    if cmd:
        found.append([cmd, 'hook', event, *extra])
    return found


def main() -> int:
    event = sys.argv[1] if len(sys.argv) > 1 else 'session-start'
    extra = sys.argv[2:]
    for command in commands(event, extra):
        try:
            result = subprocess.run(command, check=False)
        except OSError:
            continue
        return 0 if result.returncode != 2 else 0
    if event == 'session-start':
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': MISSING}}))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception:
        raise SystemExit(0)
