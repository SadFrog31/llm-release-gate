import json
import subprocess
import sys
from pathlib import Path

import pytest

from gate.captured import answers, retrieval
from gate.contracts import Replay
from gate.io import read


def test_answers():
    data = read(Path("examples/answers.json"))
    with pytest.raises(ValueError):
        Replay.model_validate(data)
    assert answers(data)["counts"]["regression"] == 1
    data["candidate"]["responses"] = data["baseline"]["responses"]
    assert answers(data)["verdict"] == "PASS"


@pytest.mark.parametrize(
    "change",
    [
        {"policy_version": "bad"},
        {"role": "baseline"},
        {"responses": []},
        {"source": "hand-authored"},
        {"other": True},
    ],
)
def test_bad_answer(change):
    data = read(Path("examples/answers.json"))
    data["candidate"].update(change)
    with pytest.raises(ValueError):
        answers(data)


@pytest.mark.parametrize("hits", [["hours"] * 2, ["bad"], [5], "hours", None])
def test_bad_ranking(hits):
    data = read(Path("examples/rankings.json"))
    data["candidate"]["rankings"]["open"] = hits
    with pytest.raises(ValueError):
        retrieval(data)


def test_rules():
    data = read(Path("examples/rankings.json"))
    assert retrieval(data)["verdict"] == "PASS"
    candidate = data["candidate"]["rankings"]
    candidate["fees"] = ["hours"]
    assert "unsupported" in retrieval(data)["reason"]
    candidate["fees"] = []
    candidate["open"] = []
    assert retrieval(data)["verdict"] == "PASS"
    assert "improve" in retrieval(data, "promotion")["reason"]
    data["baseline"]["rankings"]["open"] = ["hours"]
    assert retrieval(data)["verdict"] == "BLOCK"
    candidate["open"] = ["hours"]
    assert retrieval(data)["verdict"] == "PASS"
    assert retrieval(data, "promotion")["verdict"] == "BLOCK"
    del candidate["fees"]
    with pytest.raises(ValueError):
        retrieval(data)


def test_mrr_decline():
    data = read(Path("examples/rankings.json"))
    data["suite"]["other"] = ["Where is the desk?", "directions"]
    data["catalog"].append("fees")
    data["baseline"]["rankings"]["other"] = ["directions"]
    data["candidate"]["rankings"].update(
        open=["directions", "fees", "hours"], other=["fees", "hours", "directions"]
    )
    assert "declined" in retrieval(data)["reason"]


@pytest.mark.parametrize(
    "kind,file,code",
    [
        ("answers", "answers", 1),
        ("retrieval", "rankings", 0),
        ("answers", "rankings", 2),
        ("retrieval", "bad", 2),
    ],
)
def test_cli(tmp_path, kind, file, code):
    path = Path(f"examples/{file}.json")
    if file == "bad":
        path = tmp_path / "duplicate"
        path.write_text('{"a":"private content","a":0}')
    result = subprocess.run(
        [sys.executable, "-m", "gate.captured", kind, str(path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == code
    report = json.loads(result.stdout)
    assert report["verdict"] == ["PASS", "BLOCK", "ERROR"][code]
    assert "private content" not in result.stdout + result.stderr
    if code != 2:
        assert len(report["input_sha256"]) == 64
