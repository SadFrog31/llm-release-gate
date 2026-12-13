set -eu
export UV_OFFLINE=1 UV_FROZEN=1
.venv/bin/ruff check gate tests scripts
.venv/bin/ruff format --check gate tests scripts
.venv/bin/python -m pytest -q
# The checked-in retrieval comparison must block with the exact reviewed report.
report=$(mktemp)
trap 'rm -f "$report"' EXIT
status=0
.venv/bin/python -m gate.retrieval > "$report" || status=$?
test "$status" -eq 1
cmp "$report" retrieval/report.json
echo "Retrieval BLOCK reproduced"
