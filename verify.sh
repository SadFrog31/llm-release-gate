set -eu
export UV_OFFLINE=1 UV_FROZEN=1
.venv/bin/ruff check gate tests
.venv/bin/ruff format --check gate tests
.venv/bin/python -m pytest -q
