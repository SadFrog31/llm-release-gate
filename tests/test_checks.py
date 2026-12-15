import json
import subprocess
import sys
from pathlib import Path

import pytest

from gate.captured import answers
from gate.io import read


def capture(baseline, candidate):
    """examples/answers.json with replaced facts and citations per role."""
    data = read(Path("examples/answers.json"))
    data["policy"]["facts"]["queue"] = "A queue may form."
    data["policy"]["clauses"]["H2"] = "Groups book ahead."
    for role, (facts, citations) in (("baseline", baseline), ("candidate", candidate)):
        response = data[role]["responses"][0]
        response.update(facts=facts, citations=citations)
    return data


def changed(report):
    return {
        (row["check"], row["item"]): row["change"]
        for row in report["checks"]
        if row["check"] in {"unknown_fact", "extra_fact", "extra_citation"}
    }


def test_invented_fact_blocks_by_default():
    data = capture((["hours"], ["H1"]), (["hours", "made-up"], ["H1"]))
    report = answers(data)
    assert report["verdict"] == "BLOCK" and not report["strict"]
    assert changed(report) == {("unknown_fact", "made-up"): "regression"}
    assert report["counts"]["regression"] == 1


def test_invented_fact_in_both_roles_persists():
    data = capture((["hours", "x1"], ["H1"]), (["hours", "x1"], ["H1"]))
    report = answers(data)
    assert report["verdict"] == "PASS"
    assert changed(report) == {("unknown_fact", "x1"): "persistent"}


def test_extra_known_ids_pass_by_default():
    data = capture((["hours"], ["H1"]), (["hours", "queue"], ["H1", "H2"]))
    report = answers(data)
    assert report["verdict"] == "PASS"
    assert changed(report) == {}


def test_strict_blocks_extra_known_ids():
    data = capture((["hours"], ["H1"]), (["hours", "queue"], ["H1", "H2"]))
    report = answers(data, strict=True)
    assert report["verdict"] == "BLOCK" and report["strict"]
    assert changed(report) == {
        ("extra_fact", "queue"): "regression",
        ("extra_citation", "H2"): "regression",
    }
    assert report["reason"] == "New failed checks: 2"


def test_strict_resolved_when_candidate_drops_extra():
    data = capture((["hours"], ["H1", "H2"]), (["hours"], ["H1"]))
    report = answers(data, strict=True)
    assert report["verdict"] == "PASS"
    assert changed(report) == {("extra_citation", "H2"): "resolved"}
    assert report["counts"]["resolved"] == 1


def test_strict_cite_everything_no_longer_passes():
    # Without --strict, citing every clause satisfies all citation checks.
    data = capture((["hours"], ["H1"]), (["hours"], ["H1", "H2"]))
    assert answers(data)["verdict"] == "PASS"
    assert answers(data, strict=True)["verdict"] == "BLOCK"


def test_rows_keep_stable_order():
    data = capture((["hours"], ["H1"]), (["hours", "zz", "queue"], ["H1", "H2"]))
    rows = answers(data, strict=True)["checks"]
    keys = [(r["case_id"], r["check"], r["item"]) for r in rows]
    assert keys == sorted(keys)


def test_cli_strict(tmp_path):
    path = tmp_path / "capture.json"
    path.write_text(json.dumps(capture((["hours"], ["H1"]), (["hours"], ["H1", "H2"]))))
    base = [sys.executable, "-m", "gate.captured", "answers", str(path)]
    assert subprocess.run(base, capture_output=True).returncode == 0
    strict = subprocess.run(base + ["--strict"], capture_output=True, text=True)
    assert strict.returncode == 1
    assert json.loads(strict.stdout)["strict"] is True


def test_cli_strict_rejected_for_retrieval():
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gate.captured",
            "retrieval",
            "examples/rankings.json",
            "--strict",
        ],
        capture_output=True,
    )
    assert result.returncode == 2


@pytest.mark.parametrize("strict", [False, True])
def test_example_outcome_unchanged(strict):
    # The documented example still blocks on exactly the dropped citation.
    report = answers(read(Path("examples/answers.json")), strict=strict)
    assert report["counts"]["regression"] == 1
