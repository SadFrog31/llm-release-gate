# Project scope

A release reviewer should be able to answer two questions. Which policy checks got worse after a change, and what evidence supports the verdict?

Start with a fictional store's returns and warranty policy. Give each clause a stable ID and version the policy alongside its development cases. Include eligibility boundaries, exclusions, and questions where the policy or customer details cannot support a decision.

## Boundaries

1. **Generation** produces structured responses. M1 uses hand-authored baseline and candidate fixtures. A later local Ollama adapter can produce the same format without access to expected answers.
2. **Evaluation** validates the inputs and scores each response independently against the same case expectations. It records evidence for each check.
3. **Release policy** compares those records and returns one [explained verdict](evaluation.md). Changing the blocking rule should require no new generation or scoring.

Replay uses local files. Cloud inference, databases, dashboards, and model judges are outside the initial scope. Development cases demonstrate the gate's behavior and cannot establish general model quality.

## Milestone acceptance

- M0 documents the scope and rules.
- M1 delivers 12 development cases, validated paired fixtures, deterministic evidence, all three exit codes and offline CI checks.
- M2 adds repeat aggregation, readable failure summaries and tests for missing runs and non-offsetting regressions.
- M3 captures structured local Ollama output and provenance for two prompts. Test with mocks and smoke-test both on development data.
- M4 freezes a disjoint synthetic suite, policy, prompts, model digest, thresholds and repeat schedule in Git. Verify integrity before generation and replay.
- M5 attempts every scheduled local sample once. Preserve raw results, report failures and replay without tuning. A BLOCK is a valid experiment outcome. Incomplete evidence must remain ERROR.
- M6 documents measured results and limitations. Reproduce checks and byte-identical reports from a clean checkout, verify CI and remote state.
