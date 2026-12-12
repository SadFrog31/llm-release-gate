from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

type ID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")]
type Text = Annotated[str, StringConstraints(pattern=r"\S")]
type Decision = Literal["approve", "deny", "abstain"]
type Role = Literal["baseline", "candidate"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Policy(Contract):
    version: ID
    clauses: dict[ID, Text] = Field(min_length=1)
    facts: dict[ID, Text] = Field(min_length=1)


class Response(Contract):
    case_id: ID
    decision: Decision
    facts: list[ID]
    citations: list[ID]

    @field_validator("facts", "citations")
    @classmethod
    def unique(cls, ids):
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate ID")
        return ids


class Case(Response):
    question: Text
    policy_version: ID


class Suite(Contract):
    revision: ID
    cases: list[Case] = Field(min_length=1)


class Fixture(Contract):
    role: Role
    revision: ID
    policy_version: ID
    source: Literal["hand-authored"]
    responses: list[Response] = Field(min_length=1)


class Replay(Contract):
    policy: Policy
    suite: Suite
    baseline: Fixture
    candidate: Fixture

    @model_validator(mode="after")
    def validate_links(self):
        ids = set()
        for case in self.suite.cases:
            if case.case_id in ids:
                raise ValueError(f"suite: duplicate case {case.case_id}")
            ids.add(case.case_id)
            if case.policy_version != self.policy.version:
                raise ValueError(f"suite: policy mismatch for {case.case_id}")
            for field in ("facts", "citations"):
                known = self.policy.facts if field == "facts" else self.policy.clauses
                if set(getattr(case, field)) - known.keys():
                    raise ValueError(f"suite: unknown {field} for {case.case_id}")
        for role in ("baseline", "candidate"):
            fixture = getattr(self, role)
            if fixture.role != role or fixture.policy_version != self.policy.version:
                raise ValueError(f"{role}: wrong role or policy version")
            seen = set()
            for item in fixture.responses:
                if item.case_id in seen:
                    raise ValueError(f"{role}: duplicate case {item.case_id}")
                seen.add(item.case_id)
            if seen != ids:
                raise ValueError(
                    f"{role}: missing {sorted(ids - seen)}, extra {sorted(seen - ids)}"
                )
        return self
