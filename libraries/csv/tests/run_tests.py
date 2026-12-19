"""Run native CSV Mojo tests and Python smoke tests with pinned tools."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
EXPECTED_MOJO = "Mojo 1.2.0 (2016d0cd)"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
GOLDEN_GENERATOR = ROOT / "libraries/csv/tests/vectors/generate_vectors.py"

NATIVE_TESTS = (
    "test_dialect",
    "test_parser",
    "test_writer",
    "test_utf8",
    "test_safety",
)


def _environment() -> dict[str, str]:
    env = os.environ.copy()
    env["MODULAR_HOME"] = str(MODULAR_HOME)
    return env


def _run(command: list[str], *, label: str, env: dict[str, str], cwd: Path = ROOT) -> None:
    print(f"--- {label}", flush=True)
    result = subprocess.run(command, cwd=cwd, text=True, env=env)
    if result.returncode != 0:
        raise SystemExit(f"{label} failed with exit code {result.returncode}")


def main() -> int:
    if not MOJO.is_file():
        raise SystemExit(f"pinned mojo not found: {MOJO}")
    if not MODULAR_HOME.is_dir():
        raise SystemExit(f"pinned MODULAR_HOME not found: {MODULAR_HOME}")
    if not ORACLE_PYTHON.is_file():
        raise SystemExit(f"CPython 3.12 oracle not found: {ORACLE_PYTHON}")
    if not GOLDEN_GENERATOR.is_file():
        raise SystemExit(f"golden generator not found: {GOLDEN_GENERATOR}")
    env = _environment()
    probe = subprocess.run([str(MOJO), "--version"], capture_output=True, text=True, env=env)
    version = (probe.stdout + probe.stderr).strip()
    if probe.returncode != 0 or version != EXPECTED_MOJO:
        raise SystemExit(f"need {EXPECTED_MOJO}, got {version!r}")

    with tempfile.TemporaryDirectory(prefix="pyromojo-csv-tests-") as temp:
        build_dir = Path(temp)
        for name in NATIVE_TESTS:
            binary = build_dir / name
            _run(
                [
                    str(MOJO),
                    "build",
                    f"libraries/csv/tests/mojo/{name}.mojo",
                    "-I",
                    "libraries/csv/mojo",
                    "-I",
                    "libraries/csv/tests/mojo",
                    "-o",
                    str(binary),
                ],
                label=f"build {name}",
                env=env,
                cwd=ROOT,
            )
            result = subprocess.run([str(binary)], env=env, text=True)
            if result.returncode != 0:
                raise SystemExit(f"{name} failed with exit code {result.returncode}")
            print(f"--- run {name} passed", flush=True)

    _run(
        [
            str(ORACLE_PYTHON),
            str(GOLDEN_GENERATOR),
            "--check",
        ],
        label="golden vector drift check",
        env=env,
    )

    python = ROOT / ".venv/bin/python"
    if not python.is_file():
        candidate = shutil.which(sys.executable)
        if candidate is None:
            raise SystemExit("Python interpreter for pytest smoke tests not found")
        driver = Path(candidate)
    else:
        driver = python
    smoke = subprocess.run(
        [str(driver), "-m", "pytest", "-q", "libraries/csv/tests/python"],
        cwd=ROOT,
        env=env,
    )
    if smoke.returncode != 0:
        return smoke.returncode
    print("csv: all tests passed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
