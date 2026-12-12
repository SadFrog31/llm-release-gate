from pathlib import Path

import pytest

from gate.__main__ import replay
from gate.contracts import Replay
from gate.evaluation import Key, Observation
from gate.release import Error, compare
from gate.series import aggregate


@pytest.fixture
def blocked():
    return replay({name: Path("data") / f"{name}.json" for name in Replay.model_fields})


def test_repeat(blocked):
    scores = {Key("R01", "decision"): Observation("approve", "approve")}
    passed = compare(
        scores,
        scores,
        policy_version=blocked.policy_version,
        suite_revision=blocked.suite_revision,
        baseline_revision="b",
        candidate_revision="c",
    )
    series = aggregate([3, 5], {5: passed, 3: blocked})
    assert series.verdict == "BLOCK"
    assert "regression W01 citation WAR-01" in series.summary()
    assert aggregate([5], {5: passed}).verdict == "PASS"


def test_invalid_series(blocked):
    for seeds in ([], [1, 2], [1, 1], [2]):
        assert aggregate(seeds, {1: blocked}).verdict == "ERROR"
    assert (
        aggregate([1, 2], {1: blocked, 2: Error(reason="missing")}).verdict == "ERROR"
    )
    other = blocked.model_copy(update={"policy_version": "other"})
    assert aggregate([1, 2], {1: blocked, 2: other}).verdict == "ERROR"
