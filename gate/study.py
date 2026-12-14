"""Independent replication and sealed replay of the held-1 experiment."""

import argparse
import hashlib
import json
from pathlib import Path

from pydantic import ValidationError

from .evaluation import score
from .io import unique_object
from .ollama import Sample, generate
from .protocol import ROLES, SEEDS
from .protocol import verify as verify_inputs
from .release import EXIT_CODES, Error, compare
from .series import Series, aggregate

RAW = Path("study/samples.jsonl")
CHECKSUM = Path("study/samples.sha256")
FREEZE = Path("study/freeze.json")
REPORT = Path("study/report.json")
# Independent anchors from the pre-registration (f05f52e) and capture (b4c24ed).
FREEZE_SHA256 = "b119fd3514985b57e8f1c7031eeb5da30662a1de52b4859610bade15f324551f"
CAPTURE_SHA256 = "618b0eba9098f6e4bc741d02fb9c1fd1f84f37bb5e8161239c42dce3ccec5b75"
REPORT_SHA256 = "530ed767dbbfd7a406cca9058ab54234a7a9c90b373b4124e187edd328048795"
# The maintained verifier is versioned separately from its frozen v1 input.
VERIFIER_SHA256 = "a5dc7b482f4f665b4f402cffc8fc744bf3cbe0e3c42763f9019429dc495e7f24"


def verify():
    if hashlib.sha256(FREEZE.read_bytes()).hexdigest() != FREEZE_SHA256:
        raise ValueError("Frozen manifest differs from f05f52e")
    if (
        hashlib.sha256(Path("gate/protocol.py").read_bytes()).hexdigest()
        != VERIFIER_SHA256
    ):
        raise ValueError("Study verifier changed")
    return verify_inputs()


def schedule(suite):
    for seed in SEEDS:
        for case in suite.cases:
            for role in ROLES:
                yield seed, case, role


def capture(windows: bool, directory: Path):
    policy, suite = verify()
    directory.mkdir(mode=0o700)
    raw = directory / "samples.jsonl"
    with raw.open("x", encoding="utf-8") as out:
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
    data = raw.read_bytes()
    with (directory / "samples.sha256").open("x") as f:
        print(hashlib.sha256(data).hexdigest(), file=f)
    return _score_capture(policy, suite, data)


def evaluate() -> Series | Error:
    policy, suite = verify()
    raw = RAW.read_bytes()
    if (
        hashlib.sha256(raw).hexdigest() != CAPTURE_SHA256
        or CHECKSUM.read_bytes() != (CAPTURE_SHA256 + "\n").encode()
    ):
        raise ValueError("Capture checksum mismatch")
    result = _score_capture(policy, suite, raw)
    if isinstance(result, Error):
        return result
    # Compare only after scoring. Never use stored verdicts to decide a release.
    saved = REPORT.read_bytes()
    if hashlib.sha256(saved).hexdigest() != REPORT_SHA256:
        raise ValueError("Stored report differs from b4c24ed")
    if (result.model_dump_json(indent=2) + "\n").encode() != saved:
        raise ValueError("Replay evidence or verdict differs from the sealed report")
    return result


def _score_capture(policy, suite, raw: bytes) -> Series | Error:
    rows = raw.decode().splitlines()
    slots = list(schedule(suite))
    if len(rows) != len(slots):
        return Error(reason="Missing or extra samples")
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


def run(capture_live=False, windows=False, replicate=None):
    try:
        if capture_live:
            raise ValueError(
                "Capture already sealed. Use --replicate DIR for an independent run."
            )
        if replicate is not None:
            return capture(windows, replicate)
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
        "--capture",
        action="store_true",
        help="Held-1 is sealed. Repeat capture returns ERROR.",
    )
    parser.add_argument(
        "--replicate",
        type=Path,
        help="Run local inference into a new directory without changing held-1",
    )
    parser.add_argument("--windows", action="store_true")
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    result = run(args.capture, args.windows, args.replicate)
    print(
        result.summary()
        if args.summary and isinstance(result, Series)
        else result.model_dump_json(indent=2)
    )
    raise SystemExit(EXIT_CODES[result.verdict])
