# LLM Release Gate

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
