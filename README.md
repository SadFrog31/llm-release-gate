# LLM Release Gate

**Planned · M0 documentation only.** There is no runnable gate, dataset, test suite, or CI workflow yet. [M1 approved](docs/status.md).

The gate will compare baseline and candidate structured responses to the same synthetic returns and warranty questions. It will replay saved responses offline, check each against the policy, and explain which changes affect the release decision.

- **PASS** means the comparison completed without a new failed check.
- **BLOCK** means at least one previously passing check failed.
- **ERROR** means the comparison could not be completed reliably.

A PASS can include existing failures. See the [proposed evaluation rules](docs/evaluation.md) for examples.

## Guide

- [Project scope and architecture](docs/project.md)
- [Status and M1 proposal](docs/status.md)
- [Development and offline CI](docs/development.md)
- [Security and data handling](docs/security.md)
- [Prompt and fixture provenance](docs/prompts.md)
- [Contributor instructions](AGENTS.md)
