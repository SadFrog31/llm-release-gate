"""Combine paired repeats without averaging away regressions."""

from typing import Literal

from .contracts import Contract, Text
from .release import Error, Report


class Series(Contract):
    verdict: Literal["PASS", "BLOCK"]
    reason: Text
    runs: dict[int, Report]

    def summary(self) -> str:
        lines = [f"{self.verdict} — {self.reason}"]
        for seed, report in self.runs.items():
            lines.append(f"Seed {seed} — {report.verdict}")
            for row in report.checks:
                if row.change == "passed":
                    continue
                label = f"{row.check} {row.item}".rstrip()
                lines.append(
                    f"  {row.change} {row.case_id} {label} | expected {row.expected}, baseline {row.baseline}, candidate {row.candidate}"
                )
        return "\n".join(lines)


def aggregate(seeds: list[int], results: dict[int, Report | Error]) -> Series | Error:
    if not seeds or len(set(seeds)) != len(seeds) or set(seeds) != results.keys():
        return Error(reason="Missing, extra or duplicate repeats")
    runs = {}
    for seed in seeds:
        result = results[seed]
        if isinstance(result, Error):
            return Error(reason=f"Seed {seed}: {result.reason}")
        runs[seed] = result
    if len({(r.policy_version, r.suite_revision) for r in runs.values()}) != 1:
        return Error(reason="Inconsistent suite or policy across repeats")
    blocked = sum(r.verdict == "BLOCK" for r in runs.values())
    return Series(
        verdict="BLOCK" if blocked else "PASS",
        reason=f"{blocked} of {len(runs)} repeats blocked",
        runs=runs,
    )
