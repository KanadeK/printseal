"""Run the complete local release gate for PrintSeal."""

from __future__ import annotations

import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "release"
CHECK_ENV = ROOT / ".check-venv"


def run(*args: str, python: str | Path = sys.executable, expected: int = 0) -> None:
    command = [str(python), *args]
    completed = subprocess.run(command, cwd=ROOT, check=False)
    if completed.returncode != expected:
        raise SystemExit(f"FAILED ({completed.returncode}): {' '.join(command)}")


def main() -> int:
    run("-m", "ruff", "check", "printseal", "tests", "scripts")
    run("-m", "ruff", "format", "--check", "printseal", "tests", "scripts")
    run("-m", "mypy", "printseal")
    run("-m", "unittest", "discover", "-s", "tests", "-v")
    run("-m", "compileall", "-q", "printseal", "tests")

    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir(parents=True)
    run("-m", "build", "--no-isolation", "--wheel", "--sdist", "--outdir", str(BUILD))

    if CHECK_ENV.exists():
        shutil.rmtree(CHECK_ENV)
    venv.EnvBuilder(with_pip=True, clear=True).create(CHECK_ENV)
    clean_python = CHECK_ENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    wheel = next(BUILD.glob("*.whl"))
    run(
        "-m",
        "pip",
        "install",
        "--no-index",
        "--no-deps",
        "--find-links",
        str(BUILD),
        str(wheel),
        python=clean_python,
    )
    installed_cli = CHECK_ENV / (
        "Scripts/printseal.exe" if sys.platform == "win32" else "bin/printseal"
    )
    run(
        "audit",
        "examples/clean.gcode",
        "--policy",
        "examples/ender3.policy.json",
        "--format",
        "json",
        python=installed_cli,
    )
    run(
        "audit",
        "examples/suspicious.gcode",
        "--policy",
        "examples/ender3.policy.json",
        "--format",
        "text",
        python=installed_cli,
        expected=1,
    )
    print("PRINTSEAL CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
