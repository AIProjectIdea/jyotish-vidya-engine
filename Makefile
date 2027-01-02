.PHONY: test-unit
test-unit:
	@command -v uv >/dev/null || { echo "install uv first: https://docs.astral.sh/uv/"; exit 1; }
	[ -d .venv ] || uv venv --python 3.11 .venv
	PY=.venv/bin/python; [ -x .venv/Scripts/python.exe ] && PY=.venv/Scripts/python.exe; \
	uv pip install --python "$$PY" -q -e ".[dev]" && \
	"$$PY" -m jyotish_vidya.cli setup && \
	"$$PY" -m pytest -q

.PHONY: test-mutation
test-mutation:
	[ -d .venv ] || uv venv --python 3.11 .venv
	BIN=.venv/bin; [ -x .venv/Scripts/python.exe ] && BIN=.venv/Scripts; \
	uv pip install --python "$$BIN/python" -q -e ".[dev,mutation]" && \
	"$$BIN/python" -m jyotish_vidya.cli setup && \
	"$$BIN/mutmut" run && \
	"$$BIN/mutmut" export-cicd-stats && \
	"$$BIN/python" scripts/mutation_score.py

.PHONY: evaluate
evaluate:
	[ -d .venv ] || uv venv --python 3.11 .venv
	PY=.venv/bin/python; [ -x .venv/Scripts/python.exe ] && PY=.venv/Scripts/python.exe; \
	uv pip install --python "$$PY" -q -e . && \
	"$$PY" scripts/evaluate.py

.PHONY: screenshots
screenshots:
	[ -d .venv ] || uv venv --python 3.11 .venv
	PY=.venv/bin/python; [ -x .venv/Scripts/python.exe ] && PY=.venv/Scripts/python.exe; \
	uv pip install --python "$$PY" -q -e . playwright axe-playwright-python && \
	"$$PY" -m jyotish_vidya.cli setup && \
	"$$PY" scripts/screenshots.py
