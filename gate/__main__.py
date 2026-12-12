import argparse
import json
from pathlib import Path

from pydantic import ValidationError

from .contracts import Replay
from .evaluation import score
from .release import EXIT_CODES, Error, Report, compare


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def read(path: Path):
    try:
        return json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=unique_object
        )
    except (OSError, ValueError, RecursionError) as exc:
        raise ValueError(f"{path.name}: {exc}") from exc


def replay(paths: dict[str, Path]) -> Report | Error:
    try:
        data = Replay.model_validate({name: read(path) for name, path in paths.items()})
        return compare(
            score(data.policy, data.suite.cases, data.baseline.responses),
            score(data.policy, data.suite.cases, data.candidate.responses),
            policy_version=data.policy.version,
            suite_revision=data.suite.revision,
            baseline_revision=data.baseline.revision,
            candidate_revision=data.candidate.revision,
        )
    except ValidationError as exc:
        error = exc.errors(include_input=False)[0]
        location = ".".join(map(str, error["loc"])) or "replay"
        return Error(reason=f"{location}: {error['msg']}")
    except ValueError as exc:
        return Error(reason=str(exc))
    except Exception as exc:
        return Error(reason=f"Replay failed: {type(exc).__name__}")


def main():
    parser = argparse.ArgumentParser(description="Compare offline policy responses")
    for name in Replay.model_fields:
        parser.add_argument(
            f"--{name}", type=Path, default=Path("data") / f"{name}.json"
        )
    report = replay(vars(parser.parse_args()))
    print(report.model_dump_json(indent=2))
    return EXIT_CODES[report.verdict]


if __name__ == "__main__":
    raise SystemExit(main())
