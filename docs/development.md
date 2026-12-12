# Development plan

M0 has no setup or run commands. For documentation changes, verify relative links, inspect Git status, and check whitespace.

## Proposed M1 workflow

Use Python with uv, a committed lockfile, pytest, and Ruff. Keep fictional policy data, development cases, and saved responses in separate versioned files. Pair responses by case ID so file order never changes the verdict.

1. Validate inputs before scoring. Test malformed records, duplicate and missing cases, and policy version mismatches.
2. Test each check with passing and failing examples. Include an invented citation, an unnecessary abstention, and an unsupported approval.
3. Test the release policy independently, including persistent failures, mixed improvements and regressions, and ERROR precedence.
4. Replay paired fixtures twice and compare reports and exit codes. Repeat with shuffled records.

## Offline GitHub Actions

Plan for a runner provisioned with Python, uv, and the locked dependencies in a local cache. Run uv in offline and frozen mode. Fail clearly if prerequisites are missing. Run Ruff lint and format checks, pytest, and fixture replay with network access disabled for those steps. Assert expected verdicts for deliberate failures.

GitHub orchestration and checkout require connectivity. Document runner provisioning and verify offline execution in M1 before claiming CI support.
