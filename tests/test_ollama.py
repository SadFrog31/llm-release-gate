import json
from pathlib import Path
from unittest.mock import patch

import pytest

from gate import ollama
from gate.contracts import Policy

POLICY = Policy.model_validate_json(Path("data/policy.json").read_bytes())


def test_payload():
    a, b = [ollama.payload(POLICY, "Question", role, 7) for role in ollama.PROMPTS]
    assert a["messages"][0] != b["messages"][0]
    assert (
        a["messages"][1] == b["messages"][1] == {"role": "user", "content": "Question"}
    )
    assert "case_id" not in json.dumps(a)
    assert a["options"] == b["options"]


@patch("gate.ollama.request")
def test_capture(request):
    request.side_effect = [
        {"models": [{"name": ollama.MODEL, "digest": ollama.DIGEST}]},
        {
            "model": ollama.MODEL,
            "done": True,
            "done_reason": "stop",
            "message": {"content": '{"decision":"deny","facts":[],"citations":[]}'},
            "eval_count": 10,
            "total_duration": 44,
        },
    ]
    sample = ollama.generate(POLICY, "A", "Question", "candidate", 3, False)
    assert sample.response().decision == "deny"
    sample.content = "bad"
    with pytest.raises(ValueError):
        sample.response()


@patch("gate.ollama.request", return_value={"models": []})
def test_missing_model(request):
    with pytest.raises(ValueError, match="unavailable"):
        ollama.generate(POLICY, "A", "Question", "candidate", 3, False)
    assert request.call_count == 1
