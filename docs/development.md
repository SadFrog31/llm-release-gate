# Development

Use Python 3.12 and uv. From the repository root, run `uv sync --locked` once to provision dependencies. A populated cache also supports `uv sync --offline --frozen`.

Run `bash verify.sh` for Ruff, formatting and pytest including CLI replay. On Linux with user namespaces, use `unshare -Urn bash verify.sh` to disable networking. GitHub Actions uses network access for checkout and provisioning, then runs the checks as the runner user inside an isolated network namespace. No inference is needed.

Run `.venv/bin/python -m gate` to emit JSON. Override local files with `--policy`, `--suite`, `--baseline` or `--candidate`. The bundled example deliberately exits 1. See [evaluation](evaluation.md).

## Held-1 replay

From the repository root run `.venv/bin/python -m gate.protocol` to verify frozen inputs. Run `.venv/bin/python -m gate.study --summary` for failures by seed, or omit `--summary` for full JSON. Both read the sealed local capture without contacting Ollama. Exit codes match the fixture CLI.

The original one-time command was `.venv/bin/python -m gate.study --capture --windows --summary`. Capture refuses to overwrite results. Preserve the seal and use a separate preregistration and new cases for future evaluations.

## Clean reproduction

After provisioning, run `unshare -Urn .venv/bin/python scripts/reproduce.py` on Linux with user namespaces enabled. The script clones committed HEAD into a temporary directory under .venv, creates an independent environment from the local uv cache, runs verification, and checks both CLI exit codes and exact JSON bytes against committed reports. It checks Git cleanliness before removing its temporary clone. Without user namespaces, omit `unshare -Urn` to run with uv offline only.
