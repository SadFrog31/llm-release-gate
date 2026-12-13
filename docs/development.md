# Development

Use Python 3.12 and uv. From the repository root, run `uv sync --locked` once to provision dependencies. A populated cache also supports `uv sync --offline --frozen`.

Run `bash verify.sh` for Ruff, formatting and pytest including CLI replay. On Linux with user namespaces, use `unshare -Urn bash verify.sh` to disable networking. GitHub Actions uses network access for checkout and provisioning, then runs the checks as the runner user inside an isolated network namespace. No inference is needed.

Run `.venv/bin/python -m gate` to emit JSON. Override local files with `--policy`, `--suite`, `--baseline` or `--candidate`. The bundled example deliberately exits 1. See [evaluation](evaluation.md).

## Held-1 replay

From the repository root run `.venv/bin/python -m gate.study --summary` for failures by seed, or omit `--summary` for full JSON. Both read the sealed local capture without contacting Ollama. Exit codes match the fixture CLI.

The study command verifies the exact manifest from `f05f52e`, checks its file hashes and verifies the samples and checksum against the capture from `b4c24ed`. After scoring, it compares the full result with the original report. Any mismatch returns ERROR. This assumes a trusted checkout of the verification code. The frozen `gate.protocol` helper alone checks local manifest consistency only. The internal repeat aggregator assumes trusted, internally generated reports.

The original one-time command was `.venv/bin/python -m gate.study --capture --windows --summary`. Held-1 is closed. Capture now returns ERROR even if local artifacts are missing. Preserve the seal and use a separate preregistration and new cases for future evaluations.

## Clean reproduction

After provisioning, run `unshare -Urn .venv/bin/python scripts/reproduce.py` on Linux with user namespaces enabled. The script clones committed HEAD into a temporary directory under .venv, creates an independent environment from the local uv cache, runs verification, and checks both CLI exit codes and exact JSON bytes against committed reports. It checks Git cleanliness before removing its temporary clone. Without user namespaces, omit `unshare -Urn` to run with uv offline only.

## Verifier provenance

Run `.venv/bin/python -m gate.protocol` to check the typed manifest. The freeze includes its own original verifier. That entry uses the byte-for-byte copy at gate/protocol_v1.txt from f05f52e. Every other entry uses its original path. Study replay additionally checks the SHA-256 of the current gate/protocol.py in gate/study.py. Review changes to this pin alongside the verifier. These checks assume trusted review code.
