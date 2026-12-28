#!/usr/bin/env python3
"""No change before the code graph is read. Claude Code, Codex and Grok, app and CLI.

mcp-hub:graph-gate, written by `mcp-hub init` (this repository) and `mcp-hub global` (every
repository of the owner on this machine). Runs before an agent edits a file, or writes one
through the shell. Until this session has read both Graphsnip and Graphify it reads them
itself, refuses the change once, and hands the agent what they say. If either tool is
missing or fails, every change is refused until it works. A repository without code has
nothing to read, so it passes; a new one must get its graph setup first (`--global`).

Only the standard library and the two tools: it works where mcp-hub is not installed.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

GRAPHIFY = 'graphifyy[mcp]==0.9.118'
GRAPHSNIP = 'graphsnip==0.3.0'
INSTALL = f"uv tool install '{GRAPHIFY}' && uv tool install '{GRAPHSNIP}' --with '{GRAPHIFY}'"
GATE = '.claude/hooks/graph-gate.py'
CODE = ('.py', '.js', '.jsx', '.ts', '.tsx', '.mjs', '.go', '.rs', '.java', '.kt', '.rb', '.php',
        '.cs', '.c', '.cc', '.cpp', '.h', '.hpp', '.swift', '.scala', '.sh', '.lua')
SHELLS = ('bash', 'shell', 'run_terminal_command', 'exec_command', 'powershell')
WRITES = re.compile(r'(?<![0-9&=<-])>{1,2}\s*(?!&|/dev/null)[^\s&>|]|\bsed\b[^|;]*\s-i|\bperl\b[^|;]*\s-p?i'
                    r'|\btee\s|\bgit\s+(-C\s+\S+\s+)?(commit|push|apply|am)\b|\bapply_patch\b'
                    r'|\b(Set|Add)-Content\b|\bOut-File\b|\b(mv|cp|rm|touch)\s|\.write(_text|FileSync)?\('
                    r'|\b(New|Copy|Move|Remove|Rename)-Item\b|\[(System\.)?IO\.File\]::(Write|Append|Create|Copy|Move'
                    r'|Delete|Replace)|(^|[;&|({\n])\s*(ni|ac|cpi|mi|ri|rni|sc(?!\s+(query|qc)\w*\b))\s', re.I)
PATCHED = re.compile(r'^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$', re.M)
MOVED_TO = re.compile(r'(?:\b(?:cd|chdir|pushd|Set-Location|sl)\s+(?:/d\s+)?(?:-(?:Literal)?Path\s+)?|\bgit\s+-C\s+)'
                      r'''("[^"]+"|'[^']+'|[^\s;&|]+)''', re.I)
FULL_PATH = re.compile(r'''(?<![\w./\\:-])((?:~|[A-Za-z]:)?[\\/][^\s"';|&<>()]+)|["']((?:~|[A-Za-z]:)?[\\/][^"']+)["']''')
TOOLING = re.compile(r'^\s*(cd\s+\S+\s*&&\s*)?(\S*/)?(graphify|graphsnip|mcp-hub|uv\s+tool\s+install|bash\s+devkit\.sh)\b')
NO_MATCH = re.compile(r'\bno (symbols?|nodes?|match\w*|results?)\b', re.I)  # read, but nothing about this task
LIMIT = 16000


def sh(args, cwd, timeout=60):
    try:
        # The tools are Python: on Windows they write a pipe in the console code page and fail on
        # any character it lacks (a '\u2192' in a graph). Have them write what is read here, UTF-8.
        env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
        done = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True, timeout=timeout, env=env,
                              encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL, check=False)
        return done.returncode, done.stdout, done.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, '', str(exc)


def tool(name):
    found = shutil.which(name)
    if found:
        return found
    for path in (Path.home() / '.local/bin' / name, Path.home() / '.local/bin' / (name + '.exe')):
        if path.is_file():
            return str(path)
    return None


def session_of(payload):
    found = payload.get('session_id') or payload.get('sessionId') or os.environ.get('GROK_SESSION_ID')
    return str(found or time.strftime('hour-%Y%m%d%H'))


def mark_path(repo, session):
    base = Path(os.environ.get('GRAPH_GATE_STATE') or Path.home() / '.cache' / 'graph-gate')
    name = re.sub(r'[^\w.-]', '_', session)[:100]
    return base / hashlib.sha256(str(Path(repo).resolve()).encode()).hexdigest()[:12] / name


def mark(repo, session, agent='unknown'):
    path = mark_path(repo, session)
    path.parent.mkdir(parents=True, exist_ok=True)
    for old in path.parent.iterdir():
        if time.time() - old.stat().st_mtime > 7 * 86400:
            old.unlink()
    try:
        with path.open('x', encoding='utf-8') as out:
            out.write(agent)
    except FileExistsError:
        pass


def code_files(repo):
    _, out, _ = sh(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], repo)
    return [f for f in out.splitlines()
            if f.lower().endswith(CODE) and not f.startswith('.') and (Path(repo) / f).is_file()]


def read_graphs(repo, task):
    """(what both tools say, '') or ('', why it did not work)."""
    graphify, graphsnip = tool('graphify'), tool('graphsnip')
    missing = [n for n, found in (('graphify', graphify), ('graphsnip', graphsnip)) if not found]
    if missing:
        return '', f'{" and ".join(missing)} not installed here. Install them, then try again: {INSTALL}'
    graph = Path(repo) / 'graphify-out' / 'graph.json'
    if not graph.is_file():
        code, out, err = sh([graphify, 'extract', '.', '--code-only'], repo, 110)
        if not graph.is_file():
            return '', f'the code graph could not be built (graphify extract . --code-only): {(err or out)[-400:]}'
    task = ' '.join(task.split())[:400] or 'overview'
    parts = []
    for name, args in (('Graphsnip', [graphsnip, 'pack', task, '--budget', '2500', '--quiet', '--root', str(repo)]),
                       ('Graphify', [graphify, 'query', task, '--budget', '1200', '--graph', str(graph)])):
        code, out, err = sh(args, repo, 45)
        if code != 0 and not NO_MATCH.search(out + err):
            return '', f'{name} failed: {(err or out).strip()[-400:]}'
        parts.append(f'## {name}\n{out.strip()[:LIMIT // 2] or "(no match for this task)"}')
    return '\n\n'.join(parts), ''


def deny(payload, reason):
    if 'toolName' in payload or os.environ.get('GROK_SESSION_ID'):
        print(json.dumps({'decision': 'deny', 'reason': reason}))
    else:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                                 'permissionDecisionReason': reason}}))


def owned(repo, owners):
    """The owner's repository, or a new one that is not on a server yet."""
    _, out, _ = sh(['git', 'remote', '-v'], repo)
    if not out.strip():
        return True
    return any(re.search(r'[:/]' + re.escape(o) + r'(/|\.git\b|\s)', out, re.I) for o in owners)


def folder(path, cwd):
    """The nearest existing folder of a path as the agent wrote it."""
    path = str(path).strip().strip('"\'')
    if os.name == 'nt':
        path = re.sub(r'^/(?:mnt/)?([a-zA-Z])(?=/)', r'\1:', path)  # Git Bash and Ubuntu spelling
    try:
        where = cwd / os.path.expanduser(path)
        while not where.is_dir():
            if where == where.parent:
                return None  # a drive that is not there
            where = where.parent
        return where
    except (OSError, ValueError):
        return None


def touched(name, given, command, cwd):
    """The repositories a change is in: where its files are, not only where the agent was opened."""
    target = str(given.get('file_path') or given.get('path') or given.get('target_file')
                 or given.get('notebook_path') or '')
    if target:
        paths = [str(Path(target).parent)]
    elif PATCHED.search(command):
        paths = [str(Path(p).parent) for p in PATCHED.findall(command)]
    else:
        paths = ['.']
        if name.lower() in SHELLS:
            paths += [m.group(1) for m in MOVED_TO.finditer(command)]
            paths += [a or b for a, b in FULL_PATH.findall(command)]
    found = []
    for where in dict.fromkeys(folder(p, cwd) for p in paths[:40]):
        if where is None or any(where == r for r in found):
            continue
        code, out, _ = sh(['git', 'rev-parse', '--show-toplevel'], where)
        if code == 0 and out.strip() and Path(out.strip()) not in found:
            found.append(Path(out.strip()))
    return target, found


def check(repo, payload, session, about):
    """Why this change must wait in `repo`, or '' when it may go on."""
    if mark_path(repo, session).is_file():
        return ''
    has_code = bool(code_files(repo))
    if '--global' in sys.argv:
        set_up = (repo / GATE).is_file()
        if not set_up and not owned(repo, sys.argv[sys.argv.index('--global') + 1].split(',')):
            return ''
        new = sh(['git', 'rev-parse', '-q', '--verify', 'HEAD'], repo)[0] != 0
        if not set_up and (has_code or new):
            return (f'{repo.name} has no Graphify and Graphsnip setup, and every repository must have it '
                    'before the first change. Run `mcp-hub init` in it, then make this change again. If mcp-hub is '
                    'not installed, tell the user.')
    if not has_code:
        return ''
    said, problem = read_graphs(repo, about)
    if problem:
        return f'No change is allowed in {repo.name} before Graphsnip and Graphify are read, and {problem}'
    mark(repo, session, agent_of(payload))
    return (f'Before the first change in {repo.name}, read what its code graphs say (below). Check that your '
            'change still fits, look up callers with gs_impact or `graphify query "<question>"` if unsure, then make '
            f'the change again; it will be allowed.\n\n{said}')


def agent_of(payload):
    if '--agent' in sys.argv:
        return sys.argv[sys.argv.index('--agent') + 1]
    if 'toolName' in payload or os.environ.get('GROK_SESSION_ID'):
        return 'grok'
    if payload.get('tool_name') == 'apply_patch' or os.environ.get('CODEX_THREAD_ID'):
        return 'codex'
    return 'claude'


def main():
    payload = json.loads(sys.stdin.read())
    if os.environ.get('MCP_HUB_GATE', '').lower() == 'off':
        return
    name = str(payload.get('tool_name') or payload.get('toolName') or '')
    if not name:
        return
    given = payload.get('tool_input') or payload.get('toolInput') or {}
    given = given if isinstance(given, dict) else {'command': str(given)}
    command = str(given.get('command') or given.get('cmd') or given.get('input') or given.get('patch') or '')
    if name.lower() in SHELLS and (TOOLING.search(command) or not WRITES.search(command)):
        return
    cwd = Path(payload.get('cwd') or os.environ.get('CLAUDE_PROJECT_DIR') or '.')
    target, repos = touched(name, given, command, cwd)
    about = f'{target} {given.get("description") or ""} {command[:300]}'
    waiting = [why for why in (check(repo, payload, session_of(payload), about) for repo in repos[:3]) if why]
    if waiting:
        each = LIMIT // len(waiting)
        deny(payload, '\n\n'.join(why[:each] for why in waiting))


if __name__ == '__main__':
    try:
        main()
    except ValueError:
        pass  # not a hook event
