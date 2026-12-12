"""One-time capture and offline replay of the held-1 experiment."""

import argparse
import hashlib
import json
from pathlib import Path

from pydantic import ValidationError

from .evaluation import score
from .io import unique_object
from .ollama import Sample, generate
from .protocol import ROLES, SEEDS, verify
from .release import EXIT_CODES, Error, compare
from .series import Series, aggregate

RAW = Path("study/samples.jsonl")
CHECKSUM = Path("study/samples.sha256")


def schedule(suite):
    for seed in SEEDS:
        for case in suite.cases:
            for role in ROLES:
                yield seed, case, role


def capture(windows: bool):
    policy, suite = verify()
    if CHECKSUM.exists():
        raise ValueError("Capture already sealed")
    with RAW.open("x", encoding="utf-8") as out:
        for seed, case, role in schedule(suite):
            try:
                sample = generate(
                    policy, case.case_id, case.question, role, seed, windows
                )
                line = sample.model_dump_json()
            except Exception as exc:
                line = json.dumps(
                    {
                        "seed": seed,
                        "case_id": case.case_id,
                        "role": role,
                        "error": type(exc).__name__,
                    }
                )
            print(line, file=out, flush=True)
    with CHECKSUM.open("x") as f:
        print(hashlib.sha256(RAW.read_bytes()).hexdigest(), file=f)


def evaluate() -> Series | Error:
    policy, suite = verify()
    raw = RAW.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CHECKSUM.read_text().strip():
        raise ValueError("Capture checksum mismatch")
    rows = raw.decode().splitlines()
    slots = list(schedule(suite))
    if len(rows) != len(slots):
        raise ValueError("Missing or extra samples")
    answers = {(seed, role): [] for seed in SEEDS for role in ROLES}
    errors = []
    for line, (seed, case, role) in zip(rows, slots, strict=True):
        label = f"{seed}/{case.case_id}/{role}"
        try:
            record = json.loads(line, object_pairs_hook=unique_object)
            if isinstance(record, dict) and "error" in record:
                errors.append(f"{label} capture failed")
                continue
            sample = Sample.model_validate(record)
            if (sample.seed, sample.case_id, sample.role) != (seed, case.case_id, role):
                raise ValueError("wrong slot")
            answers[seed, role].append(sample.response())
        except ValidationError as exc:
            detail = exc.errors(include_input=False)[0]
            errors.append(f"{label} {detail['loc']} {detail['msg']}")
        except ValueError as exc:
            errors.append(f"{label} {exc}")
    if errors:
        return Error(reason=" | ".join(errors))
    runs = {}
    for seed in SEEDS:
        runs[seed] = compare(
            score(policy, suite.cases, answers[seed, "baseline"]),
            score(policy, suite.cases, answers[seed, "candidate"]),
            policy_version=policy.version,
            suite_revision=suite.revision,
            baseline_revision=f"held-1-baseline-{seed}",
            candidate_revision=f"held-1-candidate-{seed}",
        )
    return aggregate(SEEDS, runs)


def run(capture_live=False, windows=False):
    try:
        if capture_live:
            capture(windows)
        return evaluate()
    except ValidationError as exc:
        return Error(reason=f"Invalid study input at {exc.errors()[0]['loc']}")
    except (OSError, ValueError) as exc:
        return Error(reason=str(exc))
    except Exception as exc:
        return Error(reason=f"Study failed: {type(exc).__name__}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--capture", action="store_true", help="Run the one-time local experiment"
    )
    parser.add_argument("--windows", action="store_true")
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    result = run(args.capture, args.windows)
    print(
        result.summary()
        if args.summary and isinstance(result, Series)
        else result.model_dump_json(indent=2)
    )
    raise SystemExit(EXIT_CODES[result.verdict])
