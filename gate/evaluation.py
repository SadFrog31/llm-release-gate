from typing import Literal, NamedTuple

from .contracts import Case, Policy, Response

type Check = Literal["decision", "abstention", "fact", "citation", "unknown_citation"]
type Value = bool | str


class Key(NamedTuple):
    case_id: str
    check: Check
    item: str = ""


class Observation(NamedTuple):
    expected: Value
    actual: Value


type Scores = dict[Key, Observation]


def score(policy: Policy, cases: list[Case], responses: list[Response]) -> Scores:
    """Score one validated role independently. Unknown citations are sparse failures."""
    answers = {r.case_id: r for r in responses}
    results = {}
    for case in cases:
        cid = case.case_id
        response = answers[cid]
        abstain = case.decision == "abstain"
        results[Key(cid, "abstention")] = Observation(
            abstain, response.decision == "abstain"
        )
        if not abstain:
            results[Key(cid, "decision")] = Observation(
                case.decision, response.decision
            )
        for fact in case.facts:
            results[Key(cid, "fact", fact)] = Observation(True, fact in response.facts)
        for clause in case.citations:
            results[Key(cid, "citation", clause)] = Observation(
                True, clause in response.citations
            )
        for clause in set(response.citations) - policy.clauses.keys():
            results[Key(cid, "unknown_citation", clause)] = Observation(False, True)
    return results
