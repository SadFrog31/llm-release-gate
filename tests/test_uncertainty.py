import json
import subprocess
import sys

import pytest

from gate.evaluation import Key, Observation
from gate.release import compare
from gate.series import aggregate
from gate.uncertainty import analyze, case_scores

VERSIONS = dict(
    policy_version="p1",
    suite_revision="s1",
    baseline_revision="b",
    candidate_revision="c",
)


def run(base, cand):
    """One seed: each argument maps a case and check name to whether it passed."""
    scores = []
    for passed in (base, cand):
        scores.append(
            {
                Key(case_id, "fact", name): Observation(True, ok)
                for (case_id, name), ok in passed.items()
            }
        )
    return compare(*scores, **VERSIONS)


@pytest.fixture
def mixed_report():
    base = {
        ("c1", "a"): True,
        ("c1", "b"): False,
        ("c2", "a"): True,
        ("c3", "a"): False,
        ("c4", "a"): False,
        ("c4", "b"): True,
    }
    cand = {
        **base,
        ("c1", "a"): False,
        ("c1", "b"): True,
        ("c2", "a"): False,
        ("c3", "a"): True,
    }
    return run(base, cand)


def test_case_scores_prioritize_regressions_and_average_seeds(mixed_report):
    assert case_scores([mixed_report]) == {"c1": -1, "c2": -1, "c3": 1, "c4": 0}

    passed = {(row.case_id, row.item): True for row in mixed_report.checks}
    stable = run(passed, passed)
    assert case_scores([mixed_report, stable]) == {
        "c1": -0.5,
        "c2": -0.5,
        "c3": 0.5,
        "c4": 0,
    }


def test_analyze_counts_cases_and_means_their_scores(mixed_report):
    result = analyze(mixed_report)
    assert result["cases"] == 4
    assert (result["worse"], result["better"], result["unchanged"]) == (2, 1, 1)
    assert result["net_change"] == -0.25


def test_analyze_is_deterministic_and_interval_contains_net_change(mixed_report):
    result = analyze(mixed_report)
    assert analyze(mixed_report) == result
    bounds = result["interval"]
    assert isinstance(bounds, list)
    low, high = bounds
    assert low <= result["net_change"] <= high


@pytest.mark.parametrize("cases", [29, 30])
def test_regression_note_respects_case_minimum(cases):
    checks = [(f"c{i}", "a") for i in range(cases)]
    result = analyze(run(dict.fromkeys(checks, True), dict.fromkeys(checks, False)))
    if cases < 30:
        assert "too few" in result["note"].lower()
    else:
        low, high = result["interval"]
        assert low <= high < 0
        assert "net regression" in result["note"].lower()


def test_analyze_echoes_verdict_without_changing_report(mixed_report):
    original = mixed_report.model_dump()
    result = analyze(mixed_report)
    assert result["verdict"] == original["verdict"] == "BLOCK"
    assert mixed_report.model_dump() == original


def test_sealed_study_reports_twelve_cases():
    result = subprocess.run(
        [sys.executable, "-m", "gate.uncertainty"], capture_output=True, text=True
    )
    assert result.returncode == 0
    assert json.loads(result.stdout)["cases"] == 12


def test_analyze_accepts_series():
    base = {("c1", "a"): True, ("c2", "a"): False}
    series = aggregate(
        [1, 2],
        {
            1: run(base, {("c1", "a"): False, ("c2", "a"): True}),
            2: run(base, {("c1", "a"): True, ("c2", "a"): True}),
        },
    )
    result = analyze(series)
    assert result["verdict"] == "BLOCK"
    assert result["cases"] == 2
    assert (result["worse"], result["better"], result["unchanged"]) == (1, 1, 0)
    assert result["net_change"] == 0.25


def test_interval_trims_symmetrically_for_fractional_tails():
    from gate.uncertainty import interval

    low, high = interval([0, 1, 2, 3], resamples=10, seed=1)
    assert low <= high


def test_interval_rejects_empty_input():
    from gate.uncertainty import interval

    with pytest.raises(ValueError):
        interval([])


def test_identical_values_give_a_zero_width_interval():
    from gate.uncertainty import interval

    assert interval([-1.0] * 5) == (-1.0, -1.0)
    assert interval([0.0] * 5) == (0.0, 0.0)
