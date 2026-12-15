import json
import subprocess
import sys

from gate.evaluation import Key, Observation
from gate.noise import analyze
from gate.release import compare
from gate.series import aggregate

VERSIONS = dict(
    policy_version="p1",
    suite_revision="s1",
    baseline_revision="b",
    candidate_revision="c",
)


def run(base, cand):
    """One seed: each argument maps a check name to whether that role passed."""
    scores = []
    for passed in (base, cand):
        scores.append(
            {
                Key("c1", "fact", name): Observation(True, ok)
                for name, ok in passed.items()
            }
        )
    return compare(*scores, **VERSIONS)


def test_splits_consistent_and_seed_dependent():
    series = aggregate(
        [1, 2],
        {
            1: run(
                {"a": True, "b": True, "c": True}, {"a": False, "b": False, "c": True}
            ),
            2: run(
                {"a": True, "b": False, "c": True}, {"a": False, "b": False, "c": True}
            ),
        },
    )
    result = analyze(series)
    assert result["verdict"] == "BLOCK"
    assert result["regressions"]["consistent"] == [
        {"check": "c1 fact a", "seeds": [1, 2]}
    ]
    # b regressed on seed 1 only, because the baseline itself failed on seed 2.
    assert result["regressions"]["seed_dependent"] == [
        {"check": "c1 fact b", "seeds": [1]}
    ]
    assert result["flaky"] == {"baseline": ["c1 fact b"], "candidate": []}


def test_stable_pass_has_no_noise():
    stable = run({"a": True}, {"a": True})
    result = analyze(aggregate([1, 2], {1: stable, 2: stable}))
    assert result["verdict"] == "PASS"
    assert result["regressions"] == {"consistent": [], "seed_dependent": []}
    assert result["flaky"] == {"baseline": [], "candidate": []}


def test_sealed_study_matches_documented_regressions():
    result = subprocess.run(
        [sys.executable, "-m", "gate.noise"], capture_output=True, text=True
    )
    assert result.returncode == 0
    report = json.loads(result.stdout)
    consistent = report["regressions"]["consistent"]
    dependent = report["regressions"]["seed_dependent"]
    # docs/results.md: 11 regressions; H06 only on seed 43.
    assert sum(len(r["seeds"]) for r in consistent + dependent) == 11
    assert dependent == [{"check": "H06 citation RET-02", "seeds": [43]}]
    assert report["flaky"]["baseline"] == ["H06 citation RET-02"]
