# Evaluation rules

## Replay contracts

- A policy version identifies a fixed set of clause IDs and fact IDs.
- Each case has a unique ID, policy version, question, expected decision, required fact IDs, and required citation IDs. Decisions are `approve`, `deny`, or `abstain`.
- Each response has a case ID, decision, fact IDs, and citation IDs. The decision encodes abstention. Empty lists are valid. A fixture set records its role and policy version.
- Require exactly one response per case per role. Reject empty suites, mismatched versions, duplicate IDs within a list, invalid types, unknown fields, invalid decisions, and unresolved references in expectations. A well-formed invented citation in a response is a scoring failure.

## Deterministic checks

Compare exact IDs as unordered sets. Score both roles independently.

| Check | Passing condition |
| --- | --- |
| Decision | For answerable cases, the decision matches the expected approval or denial. Skip this check when abstention is expected. |
| Required facts | Each required fact ID is present. Score each ID separately. |
| Citations | Each required clause ID is present. Also flag each cited ID absent from the policy. |
| Abstention | The response abstains exactly when the case requires it. |

An abstention can still require facts or citations about missing evidence. These checks do not verify prose, extra facts, or the relevance of additional known citations. Custom captures can add those checks with [`--strict`](captured.md#structured-answers). The sealed study does not use them.

The gate is relative. A check that both baseline and candidate fail stays `persistent` and does not block. In held-1 both prompts approved H04 against the 21-day limit on every run. Read persistent failures as a separate quality signal.

## Release policy

Compare failed checks by case ID, check name, and affected ID where applicable. A new failure is a regression. Report resolved and unchanged failures separately. Improvements cannot cancel regressions.

| Priority | Outcome | Exit code | Reason |
| --- | --- | --- | --- |
| 1 | ERROR | 2 | Input, validation, or execution failure prevents a complete comparison. |
| 2 | BLOCK | 1 | At least one new failure. |
| 3 | PASS | 0 | Complete comparison with no new failures. |

The report identifies the policy and fixture versions, verdict, reason, and counts by change type. Include expected and observed values for both roles by case and check in stable ID order. For ERROR, identify the affected input and problem. Never present partial results as a complete comparison.

For example, if both responses approve a return but only the baseline cites required clause `RET-01`, the missing citation blocks release. If the candidate record itself is missing, return ERROR.

## Repeats

Compare baseline and candidate at each scheduled seed independently. Require one complete comparison per distinct seed with a common policy and suite. Any ERROR takes precedence. Any blocked repeat blocks the series. The summary lists changed and persistent failures per seed. The JSON retains all passing checks as well.

## Paired uncertainty

`python -m gate.uncertainty` (held-1 replay) or `--dev` (development comparison) adds a report beside the verdict. It never changes a verdict or exit code. Each case counts as one paired unit: worse if any check regressed, better if a check was resolved and none regressed, otherwise unchanged. Seeds average per case. The net change is the mean case score with a 95% percentile bootstrap interval over cases (fixed seed, 10,000 resamples, standard library). Fewer than 30 cases is reported as too few to rely on the interval. A PASS means no detected regression, not equivalence. This command exits 0 whenever the report is produced, even for a BLOCK; the gate commands keep their exit codes.
