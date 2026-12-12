# Status

**M0 · Documentation drafted.** Only documentation is in scope. No implementation, fixtures, CI runs, or model results exist yet.

## Approved M1

- Write a versioned fictional policy and at least 12 original development cases. Target six returns and six warranty cases, with approvals, denials, and abstentions in each domain. Cover exact cutoffs, just outside the limit, exclusions, and missing evidence.
- Validate case, response, and report contracts. Supply paired hand-authored baseline and candidate fixtures for every case.
- Implement offline replay, [deterministic scoring and release rules](evaluation.md), and a local report with per-check evidence.
- Add pytest coverage and a GitHub Actions workflow following the [development plan](development.md).

## Acceptance criteria

A clean replay of identical responses passes. A deliberate regression blocks even alongside an improvement. Invalid or incomplete inputs produce ERROR. Tests exercise every check and verify stable reports and exit codes. Ruff, tests, and replay run offline in CI.

M0 through M6 authorized. Continue sequentially with M1.
