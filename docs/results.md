# Held-1 results

**BLOCK the candidate prompt.** The same local Qwen 3.5 9B model answered 12 new synthetic questions under two prompts at seeds 17 and 43. All 48 attempts produced valid responses. The [protocol](protocol.md) was frozen in Git at `f05f52e` before generation. No retries or post-run changes to the protocol.

| Seed | Checks passing in both | New failures | Resolved | Persistent failures |
| --- | ---: | ---: | ---: | ---: |
| 17 | 44 | 5 | 0 | 2 |
| 43 | 44 | 6 | 0 | 1 |

The **11 regressions** are paired checks across three questions. Some checks reflect the same underlying error.

- **H10** gave a purchase age of 190 days and a delivery age of 170 days. Coverage ends 180 days after purchase. On both seeds the baseline denied coverage, while the candidate abstained and omitted the coverage limit. That failed decision, abstention and fact checks each time.
- **H12** left the cause of damage uncertain. Both prompts abstained. The candidate dropped both warranty citations on both seeds.
- **H06** left engraving unknown. The candidate omitted RET-02 on both seeds. The baseline also omitted it on seed 17, making only seed 43 a regression.

Both prompts also approved H04 on both seeds despite four weeks exceeding the 21-day return limit. This persistent error illustrates why passing a relative gate cannot establish absolute quality.

## Evidence and limits

[Raw answer strings](../study/samples.jsonl) and the [per-check report](../study/report.json) support offline inspection. [Replay instructions](development.md) require no model. The [development report](../data/report.json) uses hand-authored fixtures and provides no model measurements.

Two seeds on the same small public synthetic suite do not establish statistical confidence or production performance. Schema constraints restrict invented IDs. Scoring checks required IDs and misses irrelevant extras. For example, the candidate added a missing-engraving fact to the H12 warranty answer. Future work should use development examples and a fresh held-out set. Fresh inference can vary.
