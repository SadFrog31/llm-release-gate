# LLM Release Gate

A release check for teams changing a prompt, model or search setting: it compares old and new outputs case by case, returns PASS, BLOCK or ERROR, and names every regression.

![AND found 6 of 10 relevant passages and OR found 10. OR also matched 4 of 5 unsupported questions, so the gate blocked it.](docs/media/overview.svg)

## Key results

- **Blocked a risky search change before release.** On a 15-question development suite, switching from AND to OR search found all 10 relevant passages instead of 6, but it also matched 4 of 5 questions the documents can't answer, so the gate returned BLOCK.
- **Found 11 newly failing checks in a prompt change.** A comparison of two Qwen prompts across three synthetic questions and two seeds listed each regression, and one new failure is enough to block.
- **Fails closed instead of passing by accident.** Invalid or drifted evidence returns ERROR (exit code 2), not PASS, and `gate.noise` separates seed-dependent failures from stable regressions.

**Tech:** Python 3.12 · Pydantic · Ollama (structured output capture) · uv · GitHub Actions

## Quick start

Use Python 3.12 and uv from the repository root. The bundled comparison needs no API key or running model.

```bash
uv sync --locked
source .venv/bin/activate
python -m gate.retrieval
```

Expect **BLOCK** and exit code `1`. Run `bash verify.sh` to check that this expected outcome matches the saved report. To evaluate your own JSON, see the [capture guide](docs/captured.md).

## Results in detail

**Keep AND.** On the [15-question development suite](retrieval/report.json), OR recovered four missing passages. It also matched unsupported questions about encryption, refresh intervals, permissions and regions. For example, a passage about CSV export says nothing about who can authorize it.

A [separate Qwen prompt comparison](docs/results.md) found **11 newly failing checks** across three synthetic questions and two seeds. Run `python -m gate.study --summary` to see each regression.

## Limits

A pass applies only to the supplied cases, and errors shared by both runs do not block. Several checks can fail because of one model error. Use `--strict` to also fail extra facts and citations, and [`gate.noise`](docs/captured.md#separate-noise-from-stable-regressions) to separate seed-dependent regressions. A valid capture can still omit relevant evidence, so keep the original outputs and [regenerate rankings](retrieval/README.md) when auditing a result.

## Next steps for production

- **Scaling:** run the gate as a CI step on every prompt, model or index change, and keep each run's captures as build artifacts so any verdict can be replayed.
- **Monitoring:** track block rate and the most frequent failing checks per release to spot weak areas early.
- **Cost:** replaying saved outputs needs no model. Only capture calls a model, so cost is cases × repeats × price per call, and the case suite can grow without raising replay cost.

## Design decisions

- **Compare each case.** Custom retrieval checks allow unchanged rankings and block lost top-three hits, lower mean reciprocal rank or new unsupported matches. The pinned promotion rule requires higher top-three recall. [Replay the decision](docs/two-minutes.md).
- **Expose regressions.** The [answer checks](docs/evaluation.md) compare decisions, abstention, facts and citations. One new failure blocks release even when other checks improve.
- **Separate evidence.** Custom captures use their own commands. The [frozen study](docs/protocol.md) keeps its original inputs. Exit codes distinguish pass (`0`), block (`1`) and invalid evidence (`2`).
