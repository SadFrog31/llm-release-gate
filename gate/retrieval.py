"""Review a lexical pair against trusted development protocol 91c7166."""

import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path

from .io import read
from .release import EXIT_CODES

ROOT = Path(__file__).resolve().parents[1] / "retrieval"
EXPECTED = {
    "version": 1,
    "input": "5408f438bc4cc132840e2fbae42901ce9949d5bb2ea0ca4606394c78fd4d685a",
    "corpus": "bc95a43ab5d48d1160d2d8881669c29305348117f7eb035b473ae7640884023b",
    "implementation": "52376175fc066c003b984e120814a4e721abf445aed18c93cada4f005120e018",
    "config": ["answer.candidates", "fts5", "bm25", "score,path,start,id", 10],
}


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def trusted(name, key):
    value = read(ROOT / f"{name}.json")
    if hashlib.sha256(canonical(value)).hexdigest() != EXPECTED[key]:
        raise ValueError(f"Restore pinned {name}.json")
    return value


def validate(payload, mode, suite, catalog):
    if not isinstance(payload, dict):
        raise ValueError(f"{mode}: expected an export object")
    header = {k: v for k, v in payload.items() if k != "observations"}
    expected = dict(EXPECTED, mode=mode)
    for field, value in expected.items():
        if canonical(header.get(field)) != canonical(value):
            raise ValueError(f"{mode}: wrong or missing {field}")
    if header.keys() != expected.keys():
        raise ValueError(f"{mode}: unexpected header field")
    rows = payload.get("observations")
    if not isinstance(rows, dict) or rows.keys() != suite.keys():
        raise ValueError(f"{mode}: supply exactly the pinned case IDs")
    for key, hits in rows.items():
        if not isinstance(hits, list) or len(hits) > 10:
            raise ValueError(f"{mode}/{key}: expected up to ten hits")
        seen = set()
        for hit in hits:
            if (
                not isinstance(hit, list)
                or len(hit) != 2
                or not all(isinstance(s, str) for s in hit)
                or catalog.get(hit[1]) != hit[0]
                or hit[0] in seen
            ):
                raise ValueError(
                    f"{mode}/{key}: invalid or duplicate passage reference"
                )
            seen.add(hit[0])
    return rows


def score(rows, suite):
    ranks = {}
    unsupported = []
    for key, (_, target) in suite.items():
        if target is None:
            if rows[key]:
                unsupported.append(key)
            continue
        ranks[key] = next(
            (i for i, (_, ref) in enumerate(rows[key], 1) if ref == target), None
        )
    top = {k for k, r in ranks.items() if r and r <= 3}
    mrr = sum(Fraction(1, r) for r in ranks.values() if r) / Fraction(len(ranks))
    summary = dict(
        hits_at_3=len(top),
        supported=len(ranks),
        recall_at_3=len(top) / len(ranks),
        mrr_at_10=float(mrr),
        unsupported_hits=len(unsupported),
        unsupported=len(suite) - len(ranks),
        ranks=ranks,
        matched=unsupported,
    )
    return summary, top, mrr


def decision(baseline, before, old, candidate, after, new, policy):
    if policy not in ("regression", "promotion"):
        raise ValueError("Unknown retrieval policy")
    added = sorted(set(candidate["matched"]) - set(baseline["matched"]))
    failures = []
    if policy == "promotion" and len(after) <= len(before):
        failures.append("Recall@3 must improve")
    if policy == "regression" and before - after:
        failures.append("Lost top-three hits on " + ", ".join(sorted(before - after)))
    if new < old:
        failures.append("MRR@10 declined")
    if added:
        failures.append("New unsupported hits on " + ", ".join(added))
    return dict(
        verdict="BLOCK" if failures else "PASS",
        reason=". ".join(failures)
        or (
            "Higher Recall@3, stable or higher MRR and no new unsupported hits"
            if policy == "promotion"
            else "No lost top-three hits, MRR decline or new unsupported hits"
        ),
    )


def compare(directory):
    suite = trusted("suite", "input")
    catalog = trusted("catalog", "corpus")

    def evaluate(mode):
        rows = validate(read(directory / f"{mode}.json"), mode, suite, catalog)
        return score(rows, suite)

    baseline, before, old = evaluate("AND")
    candidate, after, new = evaluate("OR")
    return dict(
        **decision(baseline, before, old, candidate, after, new, "promotion"),
        gains=sorted(after - before),
        losses=sorted(before - after),
        AND=baseline,
        OR=candidate,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, nargs="?", default=ROOT)
    try:
        report = compare(parser.parse_args().directory)
    except (ValueError, RecursionError) as error:
        report = dict(verdict="ERROR", reason=str(error))
    print(json.dumps(report, indent=2))
    return EXIT_CODES[report["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())
