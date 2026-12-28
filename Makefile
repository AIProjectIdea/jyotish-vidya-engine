.PHONY: test-unit
test-unit:
	@command -v uv >/dev/null || { echo "install uv first: https://docs.astral.sh/uv/"; exit 1; }
	[ -d .venv ] || uv venv --python 3.11 .venv
	PY=.venv/bin/python; [ -x .venv/Scripts/python.exe ] && PY=.venv/Scripts/python.exe; \
	uv pip install --python "$$PY" -q -e ".[dev]" && \
	"$$PY" -m jyotish_vidya.cli setup && \
	"$$PY" -m pytest -q
