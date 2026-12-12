import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from gate.contracts import Replay
from gate.evaluation import Key, Observation
from gate.release import Error, Report, compare


@pytest.fixture
def inputs():
    return {
        name: json.loads(Path(f"data/{name}.json").read_text())
        for name in Replay.model_fields
    }


def run(*args, code=1):
    p = subprocess.run(
        [sys.executable, "-m", "gate", *args],
        check=False,
        capture_output=True,
        text=True,
    )
    assert p.returncode == code, p.stderr or p.stdout
    (Error if code == 2 else Report).model_validate_json(p.stdout)
    return p.stdout


def test_default():
    report = json.loads(run())
    assert report["verdict"] == "BLOCK"
    assert report["counts"] == dict(regression=4, passed=46, resolved=1, persistent=1)
    assert [
        (r["case_id"], r["check"], r["item"])
        for r in report["checks"]
        if r["change"] == "regression"
    ] == [
        ("W01", "citation", "WAR-01"),
        ("W01", "fact", "coverage-window"),
        ("W01", "unknown_citation", "WAR-99"),
        ("W05", "abstention", ""),
    ]


def test_order(inputs, tmp_path):
    args = []
    for name, value in inputs.items():
        rows = value.get("cases", value.get("responses", []))
        rows.reverse()
        for row in rows:
            row["facts"].reverse()
            row["citations"].reverse()
        path = tmp_path / name
        path.write_text(json.dumps(value))
        args.extend([f"--{name}", path])
    assert run(*args) == run() == run()


def test_identical(inputs, tmp_path):
    path = tmp_path / "candidate"
    candidate = inputs["candidate"]
    candidate["responses"] = inputs["baseline"]["responses"]
    path.write_text(json.dumps(candidate))
    result = json.loads(run("--candidate", path, code=0))
    assert result["verdict"] == "PASS"
    assert result["counts"]["persistent"] == 2
    candidate["responses"].pop()
    path.write_text(json.dumps(candidate))
    assert "missing" in json.loads(run("--candidate", path, code=2))["reason"]


@pytest.mark.parametrize("body", ["{", "{}", '{"x":0,"x":1}', "null"])
def test_error(body, tmp_path):
    path = tmp_path / "bad"
    path.write_text(body)
    assert json.loads(run("--baseline", path, code=2))["verdict"] == "ERROR"


@pytest.mark.parametrize(
    "edit",
    [
        lambda d: d["suite"]["cases"].clear(),
        lambda d: d["suite"]["cases"].append(d["suite"]["cases"][0]),
        lambda d: d["suite"]["cases"][0].update(facts=["unknown"]),
        lambda d: d["suite"]["cases"][0].update(citations=["unknown"]),
        lambda d: d["baseline"].update(role="candidate"),
        lambda d: d["candidate"].update(policy_version="v2"),
        lambda d: d["candidate"]["responses"].append(d["candidate"]["responses"][0]),
        lambda d: d["candidate"]["responses"][0].update(case_id="alien"),
        lambda d: d["candidate"]["responses"][0].update(decision="yes"),
        lambda d: d["candidate"]["responses"][0].update(facts=["a", "a"]),
        lambda d: d["candidate"]["responses"][0].update(citations=[1]),
        lambda d: d["candidate"]["responses"][0].update(extra=True),
    ],
)
def test_contract(inputs, edit):
    edit(inputs)
    with pytest.raises(ValidationError):
        Replay.model_validate(inputs)


def test_release():
    a, b = Key("A", "decision"), Key("B", "decision")
    good, bad = Observation("approve", "approve"), Observation("approve", "deny")
    versions = dict(
        policy_version="p",
        suite_revision="s",
        baseline_revision="b",
        candidate_revision="c",
    )
    assert compare({a: bad, b: good}, {a: good, b: bad}, **versions).verdict == "BLOCK"
    assert compare({a: bad}, {a: good}, **versions).verdict == "PASS"


def test_unnecessary_abstention(inputs):
    from gate.evaluation import score

    data = Replay.model_validate(inputs)
    response = data.baseline.responses[0]
    response.decision = "abstain"
    scores = score(data.policy, [data.suite.cases[0]], [response])
    assert scores[Key("R01", "abstention")] == (False, True)
    assert scores[Key("R01", "decision")] == ("approve", "abstain")
