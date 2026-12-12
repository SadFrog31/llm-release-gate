"""Loopback-only Ollama generation. Never pull models or send expected answers."""

import argparse
import json
import subprocess
from typing import Literal

from .contracts import ID, Contract, Decision, Policy, Response, Role

MODEL = "qwen3.5:9b"
DIGEST = "56671c2ab9385f9cfcb404638e32cd62d88e3501d44822208363c010179a3c90"
OPTIONS = {"temperature": 0.2, "num_predict": 192, "num_ctx": 4096}
PROMPTS = {
    "baseline": "Decide the request using the store policy. Provide relevant fact IDs and cite clause IDs.",
    "candidate": "Apply exclusions first, then time limits. If no denial is established and a necessary detail is unknown, abstain. For abstention give the missing-detail fact, cite GEN-01 and each clause needed to resolve it. Otherwise list all supporting facts and clauses.",
}


class Answer(Contract):
    decision: Decision
    facts: list[ID]
    citations: list[ID]


class Sample(Contract):
    case_id: ID
    role: Role
    seed: int
    model: Literal["qwen3.5:9b"]
    digest: str
    content: str
    done_reason: str
    eval_count: int
    total_duration: int

    def response(self):
        from .io import unique_object

        if self.done_reason != "stop" or self.digest != DIGEST:
            raise ValueError(f"{self.case_id}: incomplete or unexpected model")
        answer = Answer.model_validate(
            json.loads(self.content, object_pairs_hook=unique_object)
        )
        return Response(case_id=self.case_id, **answer.model_dump())


def payload(policy: Policy, question: str, role: Role, seed: int):
    schema = Answer.model_json_schema()
    for field, values in [("facts", policy.facts), ("citations", policy.clauses)]:
        schema["properties"][field]["items"] = {
            "type": "string",
            "enum": sorted(values),
        }
    return {
        "model": MODEL,
        "stream": False,
        "think": False,
        "format": schema,
        "options": {**OPTIONS, "seed": seed},
        "messages": [
            {
                "role": "system",
                "content": PROMPTS[role]
                + " Return JSON with decision (approve, deny, abstain), facts and citations as arrays of IDs. Use only these definitions: "
                + policy.model_dump_json(),
            },
            {"role": "user", "content": question},
        ],
    }


def request(windows: bool, body=None):
    cmd = [
        "curl.exe" if windows else "curl",
        "--disable",
        "--noproxy",
        "*",
        "-fsS",
        "--max-time",
        "180",
    ]
    if body is not None:
        cmd.extend(["-H", "Content-Type: application/json", "--data-binary", "@-"])
    cmd.append("http://127.0.0.1:11434/api/" + ("chat" if body is not None else "tags"))
    result = subprocess.run(
        cmd,
        input=json.dumps(body).encode() if body is not None else b"",
        capture_output=True,
        check=True,
        timeout=190,
    )
    return json.loads(result.stdout)


def generate(
    policy: Policy, case_id: str, question: str, role: Role, seed: int, windows: bool
):
    models = request(windows)["models"]
    if not any(m["name"] == MODEL and m["digest"] == DIGEST for m in models):
        raise ValueError("Pinned local model unavailable")
    raw = request(windows, payload(policy, question, role, seed))
    if raw["model"] != MODEL or raw.get("done") is not True:
        raise ValueError("Unexpected Ollama response")
    return Sample(
        case_id=case_id,
        role=role,
        seed=seed,
        model=MODEL,
        digest=DIGEST,
        content=raw["message"]["content"],
        done_reason=raw["done_reason"],
        eval_count=raw["eval_count"],
        total_duration=raw["total_duration"],
    )


if __name__ == "__main__":
    from pathlib import Path

    from .contracts import Suite

    parser = argparse.ArgumentParser(description="Live development smoke test")
    parser.add_argument("--windows", action="store_true")
    args = parser.parse_args()
    policy = Policy.model_validate_json(Path("data/policy.json").read_bytes())
    case = Suite.model_validate_json(Path("data/suite.json").read_bytes()).cases[0]
    for role in PROMPTS:
        sample = generate(policy, case.case_id, case.question, role, 7, args.windows)
        print(sample.model_dump_json(), flush=True)
        sample.response()
