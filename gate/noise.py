"""Separate seed-dependent regressions from consistent ones in a repeat series.

A series blocks when any seed has a new failure. This report does not change
that verdict. It shows which regressions held on every seed and which checks
flipped between seeds within one role, so a reviewer can tell model noise
from a stable change. With few seeds it describes the sample; it cannot
estimate a flip rate with confidence.

Run `python -m gate.noise` to analyse the sealed held-1 replay offline.
"""

import json

from .release import EXIT_CODES, Error
from .series import Series


def label(key):
    case_id, check, item = key
    return f"{case_id} {check} {item}".rstrip()


def analyze(series: Series) -> dict:
    seeds = list(series.runs)
    outcomes = {}
    for seed, report in series.runs.items():
        for row in report.checks:
            key = (row.case_id, row.check, row.item)
            outcomes.setdefault(key, {})[seed] = (
                row.baseline == row.expected,
                row.candidate == row.expected,
                row.change,
            )
    # Sparse checks (unknown citations) are absent where both roles passed.
    passed = (True, True, "passed")
    consistent, seed_dependent = [], []
    flaky = {"baseline": [], "candidate": []}
    for key in sorted(outcomes):
        per_seed = [outcomes[key].get(seed, passed) for seed in seeds]
        regressions = [
            seed
            for seed, o in zip(seeds, per_seed, strict=True)
            if o[2] == "regression"
        ]
        if regressions:
            target = consistent if len(regressions) == len(seeds) else seed_dependent
            target.append({"check": label(key), "seeds": regressions})
        for index, role in enumerate(("baseline", "candidate")):
            if len({o[index] for o in per_seed}) > 1:
                flaky[role].append(label(key))
    return {
        "verdict": series.verdict,
        "seeds": seeds,
        "checks": len(outcomes),
        "regressions": {
            "consistent": consistent,
            "seed_dependent": seed_dependent,
        },
        "flaky": flaky,
    }


def main():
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
