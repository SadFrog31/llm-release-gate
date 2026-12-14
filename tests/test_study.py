import json
from pathlib import Path

import pytest

from gate import ollama, study


@pytest.fixture
def capture(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "RAW", tmp_path / "replica/samples.jsonl")
    monkeypatch.setattr(study, "CHECKSUM", tmp_path / "replica/samples.sha256")

    def fake(policy, case_id, question, role, seed, windows):
        return ollama.Sample(
            case_id=case_id,
            role=role,
            seed=seed,
            model=ollama.MODEL,
            digest=ollama.DIGEST,
            content=json.dumps({"decision": "abstain", "facts": [], "citations": []}),
            done_reason="stop",
            eval_count=9,
            total_duration=33,
        )

    monkeypatch.setattr(study, "generate", fake)
    study.capture(False, tmp_path / "replica")
    with pytest.raises(FileExistsError):
        study.capture(False, tmp_path / "replica")
    return study.RAW.read_text().splitlines()


def test_once(capture):
    assert len(capture) == 48
    assert (
        study._score_capture(*study.verify(), study.RAW.read_bytes()).verdict == "PASS"
    )
    # A different valid capture and its matching checksum cannot replace held-1.
    assert "checksum" in study.run().reason
    assert study.run(True).verdict == "ERROR"
    study.RAW.write_text("changed")
    assert "checksum" in study.run().reason


@pytest.mark.parametrize(
    "change", ["duplicate", "missing", "invalid", "truncated", "wrong_digest"]
)
def test_corrupt(capture, change):
    if change == "duplicate":
        capture[1] = capture[0]
    elif change == "missing":
        capture.pop()
    elif change == "invalid":
        capture[0] = "{}"
    elif change == "truncated":
        capture[0] = capture[0].replace("stop", "length")
    else:
        capture[0] = capture[0].replace(ollama.DIGEST, "other")
    study.RAW.write_text("\n".join(capture))
    assert (
        study._score_capture(*study.verify(), study.RAW.read_bytes()).verdict == "ERROR"
    )


def test_transport_failure_preserves_schedule(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "RAW", tmp_path / "replica/samples.jsonl")
    monkeypatch.setattr(study, "CHECKSUM", tmp_path / "replica/samples.sha256")
    attempts = []

    def unavailable(policy, case_id, question, role, seed, windows):
        attempts.append((seed, case_id, role))
        raise TimeoutError

    monkeypatch.setattr(study, "generate", unavailable)
    study.capture(False, tmp_path / "replica")
    with pytest.raises(FileExistsError):
        study.capture(False, tmp_path / "replica")
    result = study._score_capture(*study.verify(), study.RAW.read_bytes())
    assert result.verdict == "ERROR"
    assert len(attempts) == len(set(attempts)) == 48
    assert len(study.RAW.read_text().splitlines()) == 48
    assert attempts[:2] == [(17, "H01", "baseline"), (17, "H01", "candidate")]
    assert attempts[-1] == (43, "H12", "candidate")


def test_sealed_replay():
    result = study.run()
    assert result.verdict == "BLOCK"
    assert (result.model_dump_json(indent=2) + "\n").encode() == Path(
        "study/report.json"
    ).read_bytes()
    assert [r.counts["regression"] for r in result.runs.values()] == [5, 6]


@pytest.mark.parametrize(
    "field,value", [("attempts", True), ("max_new_failures", False)]
)
def test_manifest_type_drift(tmp_path, monkeypatch, field, value):
    manifest = json.loads(study.FREEZE.read_bytes())
    manifest[field] = value
    path = tmp_path / "freeze.json"
    path.write_text(json.dumps(manifest))
    monkeypatch.setattr(study, "FREEZE", path)
    assert "manifest" in study.run().reason


def test_replaced_report(tmp_path, monkeypatch):
    path = tmp_path / "report.json"
    path.write_bytes(study.REPORT.read_bytes().replace(b"BLOCK", b"PASS"))
    monkeypatch.setattr(study, "REPORT", path)
    assert "Stored report" in study.run().reason


def test_inconsistent_repeat(monkeypatch):
    compare = study.compare

    def contradictory(*args, **kwargs):
        return compare(*args, **kwargs).model_copy(update={"verdict": "PASS"})

    monkeypatch.setattr(study, "compare", contradictory)
    result = study.run()
    assert result.verdict == "ERROR"
    assert "verdict" in result.reason


def test_missing_capture_does_not_reopen_study(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "RAW", tmp_path / "samples.jsonl")
    monkeypatch.setattr(study, "CHECKSUM", tmp_path / "samples.sha256")
    monkeypatch.setattr(
        study, "generate", lambda *args: pytest.fail("unexpected inference")
    )
    assert "sealed" in study.run(True).reason


def test_changed_verifier(monkeypatch):
    monkeypatch.setattr(study, "VERIFIER_SHA256", "0" * 64)
    assert "verifier changed" in study.run().reason
