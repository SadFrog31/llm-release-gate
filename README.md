# LLM Release Gate

Offline fixture replay is available. See [milestone status](docs/status.md). Run `uv sync --locked`, then `.venv/bin/python -m gate`. The synthetic example deliberately returns BLOCK (exit 1). Run `bash verify.sh` for checks.

The gate compares baseline and candidate structured responses to the same synthetic returns and warranty questions. It replays saved responses offline, checks each against the policy, and explains which changes affect the release decision.

- **PASS** means the comparison completed without a new failed check.
- **BLOCK** means at least one previously passing check failed.
- **ERROR** means the comparison could not be completed reliably.

A PASS can include existing failures. See the [evaluation rules](docs/evaluation.md) for examples.

## Guide

- [Project scope and architecture](docs/project.md)
- [Status and M1 proposal](docs/status.md)
- [Development and offline CI](docs/development.md)
- [Security and data handling](docs/security.md)
- [Prompt and fixture provenance](docs/prompts.md)
- [Contributor instructions](AGENTS.md)
