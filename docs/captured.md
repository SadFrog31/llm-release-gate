# Compare your own captures

Run from the repository root with the locked environment installed.
These small examples are hand-built schema demonstrations. They do
not represent measured model performance.

```bash
.venv/bin/python -m gate.captured answers examples/answers.json
.venv/bin/python -m gate.captured retrieval examples/rankings.json
```

The first command exits 1 because the candidate dropped a citation.
The second exits 0 because the candidate recovered a passage without
matching the unsupported question. Invalid or incomplete input exits 2.
Each successful comparison includes its mode, revisions and the SHA-256
of the exact input bytes. Keep the original file for audit. The digest
identifies the capture but cannot establish who generated it.

## Structured answers

Copy [answers.json](../examples/answers.json). Define the policy, facts,
clauses and labeled cases before collecting either set of responses.
Give each run its own revision and the matching role and policy version.
Use source `captured` and one response per case. Provide a decision
(`approve`, `deny` or `abstain`) and arrays of fact and citation IDs.
This mode compares a single paired run using the [existing checks](evaluation.md).
It does not grade arbitrary prose. A new failed check blocks release.
An unchanged failure can remain on a pass.

Custom captures add two checks that the sealed study does not use:

- `unknown_fact` fails a response fact ID that the policy does not define,
  just as an invented citation fails. This check is always on.
- With `--strict`, `extra_fact` and `extra_citation` also fail known fact
  and clause IDs that the case does not require. Without it, a response that
  cites every clause passes every citation check. The report records
  `"strict": true` or `false`.

```bash
.venv/bin/python -m gate.captured answers examples/answers.json --strict
```

## Retrieval

Copy [rankings.json](../examples/rankings.json). Supply a unique passage
catalog and a suite mapping case IDs to a question and one expected
passage ID, or null for unsupported questions. IDs start with an ASCII
letter or digit and may also contain dots, underscores and hyphens.
For each role, include every case with zero to ten distinct passage IDs
in best-first order. Use an empty list for a search that returned nothing.
Do not convert failed or missing calls into empty results.

The default regression policy passes unchanged rankings, including a
perfect baseline. It blocks the loss of any previously successful top-three
case. Add `--policy promotion` to apply the original aggregate rule instead.
That requires a strict increase in Recall@3 and can trade a lost case for
more gains. This differs from the answer checks, where improvements never
cancel a regression, so use the default policy for release decisions and
check `losses` in the report when promotion passes. In both modes MRR@10 must not fall and no unsupported case may
gain its first match. A suite with no unsupported cases cannot measure
that risk. Inspect the counts before interpreting the verdict.

To replay the assistant's reading room experiment with both updated
repositories side by side, run the following in Bash.

```bash
file=$(mktemp)
trap 'rm -f "$file"' EXIT
(cd ../local-knowledge-assistant && .venv/bin/python -m local_knowledge_assistant.benchmark --capture) > "$file" &&
  .venv/bin/python -m gate.captured retrieval "$file"
```

The expected result is BLOCK for q13 through q16. Neither custom command
loads or updates the pinned experiments. Keep captures local and omit
personal data, credentials and confidential text.

## Separate noise from stable regressions

```bash
.venv/bin/python -m gate.noise
```

This replays the sealed study offline and splits its regressions into
those that held on every seed and those on some seeds only. It also lists
checks whose outcome flipped between seeds within one role. On held-1, five
checks regressed on both seeds. H06 RET-02 regressed on seed 43 only because
the baseline itself omitted that citation on seed 17. Two seeds describe
the sample; they cannot estimate a flip rate. The verdict stays BLOCK: any
seed with a new failure blocks.

## Replicate the model study separately

`python -m gate.study` always verifies the sealed evidence offline.
With the trusted local model configured, use
`python -m gate.study --replicate /tmp/held-replica` to collect a separate
48-call run. The directory must be new. Add `--windows` only for the WSL
transport. A replica has its own samples and checksum. It cannot replace
the historical report. These cases are already known, so a replication
provides no fresh validation for tuning.
