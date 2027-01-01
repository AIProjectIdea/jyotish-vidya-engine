#!/usr/bin/env bash
# The whole check, on this PC (no GitHub Actions). From the repo root:
#   bash scripts/check.sh          lint + tests (ephemeris downloaded once, ~32 MB)
#   bash scripts/check.sh --llm    also asks the local Ollama model three questions
set -euo pipefail
cd "$(dirname "$0")/.."
command -v uv >/dev/null || { echo "install uv first: https://docs.astral.sh/uv/"; exit 1; }
[ -d .venv ] || uv venv --python 3.11 .venv
if [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe; BIN=.venv/Scripts; else PY=.venv/bin/python; BIN=.venv/bin; fi
uv pip install --python "$PY" -q -e ".[dev]"
"$BIN/jyotish" setup
"$BIN/ruff" check src tests scripts
"$BIN/ruff" format --check src tests scripts
"$PY" -m pytest -q
"$PY" scripts/evaluate.py --mode rule
if [ "${1:-}" = "--llm" ]; then
  "$BIN/jyotish" ask "मेरी साढ़ेसाती कब शुरू होगी?" --birth 1990-08-15 06:30 --place Delhi
  "$BIN/jyotish" ask "Am I Manglik?" --birth 1990-08-15 06:30 --place Delhi --lang en
  "$BIN/jyotish" ask "mere chart me kaun se yog hain" --birth 1990-08-15 06:30 --place Delhi
fi
echo "check passed"
