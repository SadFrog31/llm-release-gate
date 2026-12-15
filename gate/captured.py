"""Compare user-supplied JSON locally, independently of pinned experiments."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, ValidationError

from .checks import flags, merge
from .contracts import ID, Contract, Fixture, Replay, Text
from .evaluation import score
from .io import unique_object
from .release import EXIT_CODES, compare
from .retrieval import decision
from .retrieval import score as rank_score


class CapturedAnswers(Fixture):
    source: Literal["captured"]


class AnswerPair(Replay):
    baseline: CapturedAnswers
    candidate: CapturedAnswers


class Ranking(Contract):
    revision: ID
    rankings: dict[ID, list[ID]]


class RankingPair(Contract):
    revision: ID
    catalog: list[ID] = Field(min_length=1)
    suite: dict[ID, list[Text | None]] = Field(min_length=1)
    baseline: Ranking
    candidate: Ranking


def answers(payload, strict=False) -> dict[str, Any]:
    pair = AnswerPair.model_validate(payload)
    report = compare(
        score(pair.policy, pair.suite.cases, pair.baseline.responses),
        score(pair.policy, pair.suite.cases, pair.candidate.responses),
        policy_version=pair.policy.version,
        suite_revision=pair.suite.revision,
        baseline_revision=pair.baseline.revision,
        candidate_revision=pair.candidate.revision,
    ).model_dump()
    # Invented fact IDs always fail, like invented citations. --strict also
    # fails known facts and clauses that the case does not require.
    report = merge(
        report,
        flags(pair.policy, pair.suite.cases, pair.baseline.responses, strict),
        flags(pair.policy, pair.suite.cases, pair.candidate.responses, strict),
    )
    return report | {"strict": strict}


def retrieval(payload, policy="regression"):
    pair = RankingPair.model_validate(payload)
    catalog = set(pair.catalog)
    if len(catalog) != len(pair.catalog):
        raise ValueError("Duplicate passage IDs")
    for row in pair.suite.values():
        if (
            len(row) != 2
            or not row[0]
            or (row[1] is not None and row[1] not in catalog)
        ):
            raise ValueError("Expected a question and a known target ID or null")
    if all(target is None for _, target in pair.suite.values()):
        raise ValueError("Supply at least one answerable question")

    def evaluate(run):
        if run.rankings.keys() != pair.suite.keys():
            raise ValueError("Expected every case exactly once per run")
        rows = {}
        for key, hits in run.rankings.items():
            if len(hits) > 10 or len(hits) != len(set(hits)) or set(hits) - catalog:
                raise ValueError("Expected up to ten unique known passages per case")
            rows[key] = [(hit, hit) for hit in hits]
        return rank_score(rows, pair.suite)

    base, before, old = evaluate(pair.baseline)
    candidate, after, new = evaluate(pair.candidate)
    return dict(
        **decision(base, before, old, candidate, after, new, policy),
        policy=policy,
        suite_revision=pair.revision,
        baseline_revision=pair.baseline.revision,
        candidate_revision=pair.candidate.revision,
        baseline=base,
        candidate=candidate,
        gains=sorted(after - before),
        losses=sorted(before - after),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("answers", "retrieval"))
    parser.add_argument("capture", type=Path)
    parser.add_argument("--policy", choices=("regression", "promotion"))
    parser.add_argument(
        "--strict",
        action="store_true",
        help="answers: also fail known facts and citations the case does not require",
    )
    args = parser.parse_args()
    if args.kind == "answers" and args.policy:
        parser.error("--policy requires retrieval")
    if args.kind == "retrieval" and args.strict:
        parser.error("--strict requires answers")
    try:
        raw = args.capture.read_bytes()
        payload = json.loads(raw, object_pairs_hook=unique_object)
        report = (
            answers(payload, args.strict)
            if args.kind == "answers"
            else retrieval(payload, args.policy or "regression")
        )
        report["input_sha256"] = hashlib.sha256(raw).hexdigest()
    except ValidationError as exc:
        error = exc.errors(include_input=False)[0]
        report = {"verdict": "ERROR", "reason": error["msg"]}
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        report = {"verdict": "ERROR", "reason": "Unreadable or malformed capture"}
    except ValueError as exc:
        report = {"verdict": "ERROR", "reason": str(exc)}
    report["mode"] = "custom-" + args.kind
    print(json.dumps(report, indent=2))
    return EXIT_CODES[report["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())
