"""Run native Mojo tests and Python smoke tests for mojo_binascii."""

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
EXPECTED_ORACLE = "3.12.3"

NATIVE_TESTS = (
    "test_hex",
    "test_base64",
    "test_uu",
    "test_quoted_printable",
    "test_checksum",
    "test_errors",
    "test_safety",
)


def _environment() -> dict[str, str]:
    env = os.environ.copy()
    env["MODULAR_HOME"] = str(MODULAR_HOME)
    return env


def _run(command: list[str], *, label: str, env: dict[str, str]) -> None:
    print(f"--- {label}", flush=True)
    result = subprocess.run(command, cwd=ROOT, text=True, env=env)
    if result.returncode != 0:
        raise SystemExit(f"{label} failed with exit code {result.returncode}")


def _check_toolchain(env: dict[str, str]) -> None:
    if not MOJO.is_file():
        raise SystemExit(f"pinned mojo not found: {MOJO}")
    if not MODULAR_HOME.is_dir():
        raise SystemExit(f"pinned MODULAR_HOME not found: {MODULAR_HOME}")
    probe = subprocess.run([str(MOJO), "--version"], capture_output=True, text=True, env=env)
    version = (probe.stdout + probe.stderr).strip()
    if probe.returncode != 0 or version != EXPECTED_MOJO:
        raise SystemExit(f"need {EXPECTED_MOJO}, got {version!r}")
    if not ORACLE_PYTHON.is_file():
        raise SystemExit(f"CPython 3.12 oracle not found: {ORACLE_PYTHON}")
    oracle = subprocess.run(
        [
            str(ORACLE_PYTHON),
            "-c",
            "import sys; print('.'.join(map(str, sys.version_info[:3])))",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    oracle_version = oracle.stdout.strip()
    if oracle.returncode != 0 or oracle_version != EXPECTED_ORACLE:
        raise SystemExit(f"need CPython {EXPECTED_ORACLE} oracle, got {oracle_version!r}")


def main() -> int:
    env = _environment()
    _check_toolchain(env)

    with tempfile.TemporaryDirectory(prefix="pyromojo-binascii-tests-") as temp:
        build_dir = Path(temp)
        for name in NATIVE_TESTS:
            binary = build_dir / name
            _run(
                [
                    str(MOJO),
                    "build",
                    f"libraries/binascii/tests/mojo/{name}.mojo",
                    "-I",
                    "libraries/binascii/mojo",
                    "-I",
                    "libraries/binascii/tests/mojo",
                    "-o",
                    str(binary),
                ],
                label=f"build {name}",
                env=env,
            )
            result = subprocess.run([str(binary)], env=env, text=True, cwd=ROOT)
            if result.returncode != 0:
                raise SystemExit(f"{name} failed with exit code {result.returncode}")
            print(f"--- run {name} passed", flush=True)

    python = ROOT / ".venv/bin/python"
    if not python.is_file():
        candidate = shutil.which(sys.executable)
        if candidate is None:
            raise SystemExit("Python interpreter for smoke tests not found")
        python = Path(candidate)

    tests = subprocess.run(
        [
            str(python),
            "-m",
            "pytest",
            "-q",
            "libraries/binascii/tests/python",
        ],
        cwd=ROOT,
        env=env,
    )
    if tests.returncode != 0:
        return tests.returncode
    print("binascii: all tests passed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
