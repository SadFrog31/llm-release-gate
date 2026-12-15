"""Additional answer checks for custom captures only.

The held-1 freeze pins gate/evaluation.py and gate/release.py by hash, so
these checks live here and are merged into custom reports by
gate.captured. The sealed study and its report never use them.
"""

from collections import Counter
from typing import Any

from .contracts import Case, Policy, Response

CHANGES = {
    (True, True): "passed",
    (False, True): "resolved",
    (True, False): "regression",
    (False, False): "persistent",
}


def flags(
    policy: Policy, cases: list[Case], responses: list[Response], strict: bool
) -> set[tuple[str, str, str]]:
    """Return sparse failures as (case_id, check, item) for one role."""
    answers = {r.case_id: r for r in responses}
    found = set()
    for case in cases:
        response = answers[case.case_id]
        facts, citations = set(response.facts), set(response.citations)
        for fact in facts - policy.facts.keys():
            found.add((case.case_id, "unknown_fact", fact))
        if strict:
            for fact in (facts & policy.facts.keys()) - set(case.facts):
                found.add((case.case_id, "extra_fact", fact))
            for clause in (citations & policy.clauses.keys()) - set(case.citations):
                found.add((case.case_id, "extra_citation", clause))
    return found


def merge(report: dict[str, Any], baseline: set, candidate: set) -> dict[str, Any]:
    """Add sparse checks to a dumped report and recompute counts and verdict.

    Each flag means the response contained an ID it should not have
    (expected False, observed True). A role without the flag passes.
    """
    rows = list(report["checks"])
    for key in sorted(baseline | candidate):
        before, after = key in baseline, key in candidate
        case_id, check, item = key
        rows.append(
            dict(
                case_id=case_id,
                check=check,
                item=item,
                expected=False,
                baseline=before,
                candidate=after,
                change=CHANGES[not before, not after],
            )
        )
    rows.sort(key=lambda row: (row["case_id"], row["check"], row["item"]))
    counts = Counter(row["change"] for row in rows)
    new = counts["regression"]
    return report | dict(
        verdict="BLOCK" if new else "PASS",
        reason=f"New failed checks: {new}",
        counts={name: counts[name] for name in CHANGES.values()},
        checks=rows,
    )
