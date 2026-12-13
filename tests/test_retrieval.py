"""Constructed controls are mutations of copied observations only."""

import json
import subprocess
import sys

import pytest

from gate.retrieval import ROOT, compare, read


@pytest.fixture
def pair(tmp_path):
    for mode in ("AND", "OR"):
        payload = read(ROOT / f"{mode}.json")
        if mode == "OR":
            # Construct a qualifying control by removing unsupported matches.
            for k, (_, target) in read(ROOT / "suite.json").items():
                if target is None:
                    payload["observations"][k] = []
        save(tmp_path, payload)
    return tmp_path


def save(pair, payload):
    (pair / (payload["mode"] + ".json")).write_text(json.dumps(payload))


def run(pair, code, verdict):
    result = subprocess.run(
        [sys.executable, "-m", "gate.retrieval", str(pair)],
        capture_output=True,
        check=False,
    )
    assert result.returncode == code
    report = json.loads(result.stdout)
    assert report["verdict"] == verdict and report["reason"]
    return result.stdout


def test_replay():
    assert run(ROOT, 1, "BLOCK") == (ROOT / "report.json").read_bytes()


def test_constructed_controls(pair):
    run(pair, 0, "PASS")
    payload = read(pair / "OR.json")
    payload["observations"]["region"] = payload["observations"]["restore"]
    save(pair, payload)
    run(pair, 1, "BLOCK")
    del payload["observations"]["region"]
    save(pair, payload)
    run(pair, 2, "ERROR")


def test_boundaries(pair):
    payload = read(pair / "OR.json")
    rows = payload["observations"]
    for k in ["class", "capacity", "restore", "format"]:
        rows[k] = []
    save(pair, payload)
    assert "Recall" in compare(pair)["reason"]
    # One extra hit, two rank-two results, exactly equal MRR.
    original = read(ROOT / "OR.json")["observations"]
    rows["class"] = original["class"][::-1]
    rows["expiry"] = original["expiry"][::-1]
    save(pair, payload)
    assert compare(pair)["verdict"] == "PASS"
    rows["restart"] = original["restart"][::-1]
    save(pair, payload)
    assert "MRR" in compare(pair)["reason"]


@pytest.mark.parametrize(
    "key,value",
    [
        ("version", True),
        ("version", 1.0),
        ("extra", 1),
        ("corpus", "x"),
        ("implementation", "x"),
        ("input", None),
        ("config", []),
        ("observations", []),
        ("mode", "AND"),
    ],
)
def test_header(pair, key, value):
    path = pair / "OR.json"
    path.write_text(json.dumps(read(path) | {key: value}))
    with pytest.raises(ValueError):
        compare(pair)


@pytest.mark.parametrize("bad", [None, {}, [["x", "y"]], [["x", []]], [True], [["x"]]])
def test_bad_row(pair, bad):
    payload = read(pair / "OR.json")
    payload["observations"]["literal"] = bad
    save(pair, payload)
    with pytest.raises(ValueError):
        compare(pair)


def test_duplicate_and_limits(pair):
    payload = read(pair / "OR.json")
    rows = payload["observations"]
    rows["literal"] *= 2
    save(pair, payload)
    with pytest.raises(ValueError, match="duplicate"):
        compare(pair)
    hits = [[pid, ref] for ref, pid in read(ROOT / "catalog.json").items()]
    rows["literal"] = hits
    save(pair, payload)
    with pytest.raises(ValueError, match="ten"):
        compare(pair)
    rows["literal"] = hits[:10]
    save(pair, payload)
    assert compare(pair)["OR"]["ranks"]["literal"] == 10
    path = pair / "OR.json"
    path.write_text('{"version":1,' + path.read_text()[1:])
    with pytest.raises(ValueError, match="duplicate"):
        compare(pair)
