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

## Retrieval

Copy [rankings.json](../examples/rankings.json). Supply a unique passage
catalog and a suite mapping case IDs to a question and one expected
passage ID, or null for unsupported questions. IDs start with an ASCII
letter or digit and may also contain dots, underscores and hyphens.
For each role, include every case with zero to ten distinct passage IDs
in best-first order. Use an empty list for a search that returned nothing.
Do not convert failed or missing calls into empty results.

Recall@3 must improve, MRR@10 must not fall and no unsupported case may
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
