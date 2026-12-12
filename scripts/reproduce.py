"""Reproduce the committed revision from a clean local clone with a warm uv cache."""

import hashlib
import os
import subprocess
import tempfile
from pathlib import Path


def run(root, *command, expected=0):
    result = subprocess.run(command, cwd=root, stdout=subprocess.PIPE, check=False)
    if result.returncode != expected:
        raise SystemExit(
            f"{command} exited {result.returncode}, expected {expected}\n{result.stdout.decode()}"
        )
    return result.stdout


def main():
    os.environ.update(UV_OFFLINE="1", UV_PYTHON_DOWNLOADS="never")
    for key in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONPATH"):
        os.environ.pop(key, None)
    with tempfile.TemporaryDirectory(dir=".venv") as directory:
        root = Path(directory).resolve()
        run(".", "git", "clone", "--quiet", "--no-hardlinks", ".", str(root))
        print("Clean revision", run(root, "git", "rev-parse", "HEAD").decode().strip())
        run(root, "uv", "sync", "--offline", "--locked", "--python", "3.12")
        print(run(root, "bash", "verify.sh").decode(), end="")
        for module, reference in (
            ("gate", "data/report.json"),
            ("gate.study", "study/report.json"),
        ):
            report = run(root, ".venv/bin/python", "-m", module, expected=1)
            if report != (root / reference).read_bytes():
                raise SystemExit(f"Report mismatch for {module}")
            print(module, "BLOCK", hashlib.sha256(report).hexdigest())
        if run(root, "git", "status", "--porcelain"):
            raise SystemExit("Reproduction changed the checkout")


if __name__ == "__main__":
    main()
