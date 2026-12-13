# Two-minute review

Run `uv sync --locked` once in each project with Python 3.12. Use a full assistant clone and start in
their common parent. This demo extracts the pinned exporter into a temporary directory so the implementation digest matches the reviewed evidence. The gate can also run alone using bundled JSON.

**0–30 seconds.** Open the first hit for the keywords ledger, export and
format. Check the actual lines. The CSV passage supports the format.
Raw search splits on spaces. The paired evaluation uses natural questions
and applies the same stop-word removal on both sides.

**30–75 seconds.** Compare top-three counts and first relevant ranks.
OR recovers four misses. Every previously retrieved target stays first.

**75–120 seconds.** Check the reason and the unsupported permission case.
The same CSV passage cannot say who may authorize export. Keep AND and
require fresh validation before rollout. The last comparison checks the
complete JSON so an unexpected exit or report fails the demo.

```bash
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd local-knowledge-assistant
git archive 4e369633b2e60c87494c4b6f08de025df926d708 src | tar -x -C "$tmp"
(
export PYTHONPATH="$tmp/src"
.venv/bin/lka --db "$tmp/index" index eval/lexical/corpus
.venv/bin/lka --db "$tmp/index" search --operator OR "ledger export format" |
  .venv/bin/python -c 'import json,sys; h=json.load(sys.stdin)["hits"][0]; print(h["path"], h["start"], h["end"], h["body"])'
.venv/bin/python -m local_knowledge_assistant.lexical "$tmp/pair"
)
cd ../llm-release-gate
status=0
.venv/bin/python -m gate.retrieval "$tmp/pair" > "$tmp/report" || status=$?
test "$status" -eq 1
cmp "$tmp/report" retrieval/report.json
head -3 "$tmp/report"
```

## Captured output

```text
{
  "changed": 4,
  "unchanged": 0,
  "removed": 0,
  "passages": 11
}
operations.md 10 11 # Ledger export
Export ledger rows as CSV.

AND hits@3 6 10 MRR@10 0.6 unsupported 0 5
OR hits@3 10 10 MRR@10 1.0 unsupported 4 5
{
  "verdict": "BLOCK",
  "reason": "New unsupported hits on encryption, interval, permission, region",
```
