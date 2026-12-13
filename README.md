# LLM Release Gate

**BLOCK · Keep AND.** The new retrieval gate checks paired rankings
against a pinned development suite. OR recovered four missing passages,
but four unsupported questions gained matches. That violates the release rule.

| Synthetic development | Recall@3 | MRR@10 | Unsupported with hits |
| --- | ---: | ---: | ---: |
| AND | 6/10 | 0.60 | 0/5 |
| OR | 10/10 | 1.00 | 4/5 |

“Which format does ledger export use?” OR puts `operations.md` lines 10–11
first. “Export ledger rows as CSV.” That passage also matches a question
about authorization without naming anyone. No answers were generated.

```bash
uv sync --locked  # once with Python 3.12
.venv/bin/python -m gate.retrieval  # expected exit 1
```

```text
Paired JSON + trusted labels → validate IDs and revisions → score ranks → verdict
```

[Validator and scoring](gate/retrieval.py) · [Tests](tests/test_retrieval.py) · [Protocol and regeneration](retrieval/README.md) · [Report](retrieval/report.json) · [Two-minute demo](docs/two-minutes.md)

Use `bash verify.sh` for a green check when the expected BLOCK reproduces.
A PASS applies only to the pinned cases. Regeneration checks the observations.

## Compare your own outputs

Use [custom capture mode](docs/captured.md) for paired structured answers
or retrieval rankings. These offline examples use synthetic fixtures.

```bash
.venv/bin/python -m gate.captured answers examples/answers.json       # BLOCK
.venv/bin/python -m gate.captured retrieval examples/rankings.json   # PASS
```

The original commands retain their pinned evidence and integrity checks.

## Separate returns-policy experiment

Compare structured answers to synthetic returns and warranty questions. The gate scores each answer against a versioned policy, then reports regressions in decisions, required facts, citations and abstention.

**Local experiment verdict — BLOCK.** On Qwen 3.5 9B, the candidate prompt introduced 11 failed checks across three questions over two seeds. See [results and limitations](docs/results.md).

## Replay offline

Use Python 3.12 and uv from the repository root. Provision once with `uv sync --locked` or use `uv sync --offline --frozen` with a warm cache.

| Command | Evidence |
| --- | --- |
| `bash verify.sh` | Ruff, pytest and replay checks |
| `.venv/bin/python -m gate` | Hand-authored development fixtures, deliberate BLOCK |
| `.venv/bin/python -m gate.study --summary` | Saved local model answers, measured BLOCK |
| `.venv/bin/python -m gate.study` | Full JSON evidence for both seeds |

Neither replay calls a model. Study replay verifies the frozen inputs, saved answers and full report against the original revisions. PASS (0) means no new failed check. BLOCK (1) means at least one regression. ERROR (2) means the comparison could not be completed reliably. Existing failures can remain on PASS.

## Guide

- [Scope and milestones](docs/project.md) · [Status](docs/status.md)
- [Development, CI and clean reproduction](docs/development.md)
- [Scoring rules](docs/evaluation.md) · [Frozen protocol](docs/protocol.md)
- [Local generation and fixtures](docs/prompts.md) · [Data handling](docs/security.md)
- [Contributor instructions](AGENTS.md)
