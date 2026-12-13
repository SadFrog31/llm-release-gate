"""Integrity checks for the pre-registered local comparison."""

import hashlib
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
            name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in FILES
        },
    }


def verify():
    if read(Path("study/freeze.json")) != manifest():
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
