# Retrieval v1 · trusted development replay

Run `.venv/bin/python -m gate.retrieval` after `uv sync --locked`.
Defaults to the included [AND](AND.json) and [OR](OR.json) files.
See the [real report](report.json). Exit 1 is expected for this comparison.

Each file contains version 1, mode, input, corpus, implementation, config and
observations. The three revision strings are SHA-256 over Python
`json.dumps(value, sort_keys=True).encode()` for the [suite](suite.json),
[passage catalog](catalog.json) and package filename-to-source map respectively.
Passage IDs bind relative paths, file hashes and inclusive line ranges.
Config fixes question processing, FTS5, BM25, tie order and depth ten.
Each case ID maps to an ordered array of zero to ten unique
`[passage_id, "path:start-end"]` pairs. No labels or scores in the exports.
Validation checks both files against reviewed constants, including the same
implementation. It cannot authenticate rankings or detect fabricated omissions
inside an otherwise valid list. Regenerate for provenance.

## Policy from assistant 91c7166

For each supported case count its one target in the top three and take
1/rank through ten (zero if missing). Average over ten supported cases.
Count any hit on each of five null targets. PASS (0) requires higher
Recall@3, nondecreasing MRR@10 and no newly matched unsupported case.
BLOCK (1) means at least one condition failed. ERROR (2) means repair the
evidence. PASS only qualifies this development comparison. It cannot
establish answer quality, production safety or independent generalization.

Run `.venv/bin/python -m pytest -q tests/test_retrieval.py -k constructed`
to exercise all three exits. The constructed control empties unsupported OR
lists, then adds a distracting region match, then deletes that record.
These are contract tests, separate from the measured pair.

## Regenerate from a local assistant clone

From the gate root with both repos provisionable, use Bash. Adjust the
clone location as needed. Only the JSON crosses the boundary.

```bash
set -e
tmp=$(mktemp -d)
git clone -q ../local-knowledge-assistant "$tmp/source"
(
  cd "$tmp/source"
  git switch --detach 4e369633b2e60c87494c4b6f08de025df926d708
  uv sync --locked
  .venv/bin/python -m local_knowledge_assistant.lexical "$tmp/pair"
)
for mode in AND OR; do cmp "$tmp/pair/$mode.json" "retrieval/$mode.json"; done
.venv/bin/python -m gate.retrieval "$tmp/pair" > "$tmp/report" || test $? = 1
cmp "$tmp/report" retrieval/report.json
```
