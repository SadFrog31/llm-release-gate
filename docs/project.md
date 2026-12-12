# Project scope

A release reviewer should be able to answer two questions. Which policy checks got worse after a change, and what evidence supports the verdict?

Start with a fictional store's returns and warranty policy. Give each clause a stable ID and version the policy alongside its development cases. Include eligibility boundaries, exclusions, and questions where the policy or customer details cannot support a decision.

## Planned boundaries

1. **Generation** produces structured responses. M1 will use hand-authored baseline and candidate fixtures. A later local Ollama adapter can produce the same format without access to expected answers.
2. **Evaluation** validates the inputs and scores each response independently against the same case expectations. It records evidence for each check.
3. **Release policy** compares those records and returns one [explained verdict](evaluation.md). Changing the blocking rule should require no new generation or scoring.

Replay will use local files. Cloud inference, databases, dashboards, and model judges are outside the initial scope. Development cases demonstrate the gate's behavior and cannot establish general model quality.
