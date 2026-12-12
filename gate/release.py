from collections import Counter
from typing import Literal

from pydantic import Field

from .contracts import ID, Contract, Text
from .evaluation import Check, Observation, Scores, Value

EXIT_CODES = {"PASS": 0, "BLOCK": 1, "ERROR": 2}
type Change = Literal["passed", "regression", "resolved", "persistent"]


class Evidence(Contract):
    case_id: ID
    check: Check
    item: str
    expected: Value
    baseline: Value
    candidate: Value
    change: Change


class Report(Contract):
    verdict: Literal["PASS", "BLOCK"]
    reason: Text
    policy_version: ID
    suite_revision: ID
    baseline_revision: ID
    candidate_revision: ID
    counts: dict[Change, int]
    checks: list[Evidence] = Field(min_length=1)


class Error(Contract):
    verdict: Literal["ERROR"] = "ERROR"
    reason: Text


def compare(baseline: Scores, candidate: Scores, **versions) -> Report:
    rows = []
    changes = {
        (True, True): "passed",
        (False, True): "resolved",
        (True, False): "regression",
        (False, False): "persistent",
    }
    for key in sorted(baseline.keys() | candidate.keys()):
        if key.check == "unknown_citation":
            absent = Observation(False, False)
            before = baseline.get(key, absent)
            after = candidate.get(key, absent)
        else:
            before, after = baseline[key], candidate[key]
        if before.expected != after.expected:
            raise ValueError("inconsistent expectations")
        expected = before.expected
        change = changes[before.actual == expected, after.actual == expected]
        rows.append(
            Evidence(
                **key._asdict(),
                expected=expected,
                baseline=before.actual,
                candidate=after.actual,
                change=change,
            )
        )
    counts = Counter(row.change for row in rows)
    n = counts["regression"]
    return Report(
        verdict="BLOCK" if n else "PASS",
        reason=f"New failed checks: {n}",
        counts={name: counts[name] for name in changes.values()},
        checks=rows,
        **versions,
    )
