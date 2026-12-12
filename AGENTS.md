# Working in LLM Release Gate

- Read [status](docs/status.md) and [scope](docs/project.md) first. The user approved M0 through M6 end to end, including isolated uv installs, local inference, verified milestone commits and pushes to this project. Continue sequentially without further milestone approval.
- Work only in this repository. Leave the sibling Local Knowledge Assistant repository untouched.
- Use original synthetic data. Keep replay offline and separate generation, evaluation, and release policy. Follow the [evaluation rules](docs/evaluation.md) and [security guidance](docs/security.md).
- Keep instructions concise. Update [status](docs/status.md) when scope or progress changes. Keep handoffs under 200 words and include changes, verification, limitations, and the next decision.
- Implement, test, review and fix each milestone before continuing. Verify reproduction in a clean checkout before claiming completion. Keep docs/status.md under 200 words.
- Freeze held-out cases, thresholds and repeats before evaluation. Never tune on held-out outcomes or weaken checks. Distinguish fixtures, replay and live evidence.
- Keep spending at zero and inference local. Ask only for genuine blockers after independent work, paid services, private data transfer, destructive operations or security-sensitive network changes.
