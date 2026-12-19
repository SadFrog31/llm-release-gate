"""Paired uncertainty for a release comparison.

The gate verdict counts new failures. This report adds how much a suite can
support that verdict. Each case is one paired unit: it got worse when any of
its checks regressed, better when a check was resolved and none regressed, and
is unchanged otherwise. Across repeated seeds a case scores the mean of its
seed outcomes. The net change is the mean case score, with a percentile
bootstrap interval over cases. The resampling uses a fixed seed and the
standard library, so a rerun prints identical output.

This report never changes a verdict or an exit code. With few cases the
interval is coarse: read the counts and treat a PASS as no detected regression.

Run `python -m gate.uncertainty` for the sealed held-1 replay, or add `--dev`
for the development comparison. Both run offline.
"""

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from .contracts import Replay
from .release import EXIT_CODES, Error, Report
from .series import Series

LEVEL = 0.95
RESAMPLES = 10_000
SEED = 20260101
MIN_CASES = 30


def case_scores(reports):
    """Map each case ID to its mean outcome across reports: -1, 0 or 1 per report."""
    scores = defaultdict(list)
    for report in reports:
        changes = defaultdict(set)
        for row in report.checks:
            changes[row.case_id].add(row.change)
        for case_id, seen in changes.items():
            if "regression" in seen:
                score = -1
            elif "resolved" in seen:
                score = 1
            else:
                score = 0
            scores[case_id].append(score)
    return {case_id: sum(v) / len(v) for case_id, v in scores.items()}


def interval(values, resamples=RESAMPLES, seed=SEED, level=LEVEL):
    """Percentile bootstrap interval for the mean of `values`."""
    if not values:
        raise ValueError("Bootstrap requires at least one case")
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(resamples))
    trim = int((1 - level) * resamples / 2)
    return means[trim], means[-trim - 1]


def note(n, low, high):
    if n < MIN_CASES:
        return (
            f"Only {n} cases: too few to rely on the interval. Read the counts, "
            "and treat a PASS as no detected regression, not as equivalence."
        )
    if low > 0:
        return "Net improvement: the interval excludes zero."
    if high < 0:
        return "Net regression: the interval excludes zero."
    return "The interval includes zero: no net change is established."


def analyze(source: Report | Series) -> dict:
    reports = [source] if isinstance(source, Report) else list(source.runs.values())
    scores = case_scores(reports)
    values = [scores[case_id] for case_id in sorted(scores)]
    n = len(values)
    low, high = interval(values)
    return {
        "verdict": source.verdict,
        "cases": n,
        "worse": sum(v < 0 for v in values),
        "better": sum(v > 0 for v in values),
        "unchanged": sum(v == 0 for v in values),
        "net_change": round(sum(values) / n, 4),
        "interval": [round(low, 4), round(high, 4)],
        "level": LEVEL,
        "resamples": RESAMPLES,
        "seed": SEED,
        "note": note(n, low, high),
    }


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "--dev", action="store_true", help="Analyse the development comparison."
    )
    if parser.parse_args().dev:
        from .__main__ import replay

        result = replay({n: Path("data") / f"{n}.json" for n in Replay.model_fields})
    else:
        # Imported here so analyze() can be reused without touching study inputs.
        from .study import run

        result = run()
    if isinstance(result, Error):
        print(result.model_dump_json(indent=2))
        return EXIT_CODES["ERROR"]
    print(json.dumps(analyze(result), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
