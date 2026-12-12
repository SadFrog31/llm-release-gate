set -eu
export UV_OFFLINE=1 UV_FROZEN=1
.venv/bin/ruff check gate tests scripts
.venv/bin/ruff format --check gate tests scripts
.venv/bin/python -m pytest -q
