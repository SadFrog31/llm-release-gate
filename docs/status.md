# Release checks

[Custom ranking checks](captured.md) default to regression testing.
Choose promotion to require improved recall. The pinned replay preserves
the historical policy and report. Independent captures use a new directory.

Custom answer captures now fail invented fact IDs. `--strict` also fails
extra known facts and citations. `python -m gate.noise` shows that five
held-1 regressions held on both seeds and H06 regressed on one seed because
its baseline flipped. The new checks live in `gate/checks.py` and
`gate/noise.py` because the freeze pins the scoring modules.

Local verification passed the full suite and reproduced the original
retrieval BLOCK byte for byte. Capture tests use a simulated provider.
[Hosted CI](https://github.com/SadFrog31/llm-release-gate/actions/runs/49501558201)
passed on 46a451e. A live replication remains unverified.

`gate/uncertainty.py` adds a paired bootstrap interval beside the verdict. It is offline and leaves verdicts unchanged. Actions are SHA-pinned with Dependabot (actions only: `uv.lock` is frozen), and the job summary shows the result.
