import hashlib
import json

import pytest

from gate import ollama, study


@pytest.fixture
def capture(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "RAW", tmp_path / "raw")
    monkeypatch.setattr(study, "CHECKSUM", tmp_path / "checksum")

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
    study.capture(False)
    return study.RAW.read_text().splitlines()


def test_once(capture):
    assert len(capture) == 48
    assert study.run().verdict == "PASS"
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
    study.CHECKSUM.write_text(hashlib.sha256(study.RAW.read_bytes()).hexdigest())
    assert study.run().verdict == "ERROR"


def test_transport_failure_preserves_schedule(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "RAW", tmp_path / "raw")
    monkeypatch.setattr(study, "CHECKSUM", tmp_path / "checksum")
    attempts = []

    def unavailable(policy, case_id, question, role, seed, windows):
        attempts.append((seed, case_id, role))
        raise TimeoutError

    monkeypatch.setattr(study, "generate", unavailable)
    result = study.run(True)
    assert result.verdict == "ERROR"
    assert len(attempts) == len(set(attempts)) == 48
    assert len(study.RAW.read_text().splitlines()) == 48
    assert attempts[:2] == [(17, "H01", "baseline"), (17, "H01", "candidate")]
    assert attempts[-1] == (43, "H12", "candidate")


def test_sealed_replay():
    from pathlib import Path

    result = study.run()
    assert result.verdict == "BLOCK"
    assert (result.model_dump_json(indent=2) + "\n").encode() == Path(
        "study/report.json"
    ).read_bytes()
    assert [r.counts["regression"] for r in result.runs.values()] == [5, 6]
