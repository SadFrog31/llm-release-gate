"""Integrity checks for the pre-registered local comparison."""

import hashlib
import json
from pathlib import Path

from .contracts import Policy, Suite
from .io import read
from .ollama import DIGEST, MODEL, OPTIONS

SEEDS = [17, 43]
ROLES = ["baseline", "candidate"]
FILES = [
    "data/policy.json",
    "study/heldout.json",
    "uv.lock",
    "docs/protocol.md",
    "gate/contracts.py",
    "gate/io.py",
    "gate/ollama.py",
    "gate/evaluation.py",
    "gate/release.py",
    "gate/series.py",
    "gate/protocol.py",
]


def frozen_bytes(name):
    # The original manifest includes the verifier itself. Preserve that input.
    if name == "gate/protocol.py":
        return Path("gate/protocol_v1.txt").read_bytes()
    return Path(name).read_bytes()


def manifest():
    return {
        "seeds": SEEDS,
        "roles": ROLES,
        "max_new_failures": 0,
        "attempts": 1,
        "model": MODEL,
        "digest": DIGEST,
        "options": OPTIONS,
        "sha256": {
            name: hashlib.sha256(frozen_bytes(name)).hexdigest() for name in FILES
        },
    }


def verify():
    # Canonical JSON distinguishes false, 0 and 0.0 at every nesting level.
    actual = read(Path("study/freeze.json"))
    if json.dumps(actual, sort_keys=True) != json.dumps(manifest(), sort_keys=True):
        raise ValueError("Frozen experiment changed")
    policy = Policy.model_validate(read(Path("data/policy.json")))
    suite = Suite.model_validate(read(Path("study/heldout.json")))
    development = Suite.model_validate(read(Path("data/suite.json")))
    for field in ("case_id", "question"):
        values = {getattr(c, field) for c in suite.cases}
        if len(values) != 12 or values.intersection(
            getattr(c, field) for c in development.cases
        ):
            raise ValueError(f"Overlapping or duplicate {field}")
    for case in suite.cases:
        if (
            case.policy_version != policy.version
            or not set(case.facts) <= policy.facts.keys()
            or not set(case.citations) <= policy.clauses.keys()
        ):
            raise ValueError(f"Invalid expectation for {case.case_id}")
    return policy, suite


if __name__ == "__main__":
    verify()
    print("Freeze verified")
