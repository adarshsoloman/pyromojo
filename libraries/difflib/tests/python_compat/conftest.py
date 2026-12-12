"""Build the private Difflib differential CLIs once per pytest session."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
COMPAT = ROOT / "libraries/difflib/tests/python_compat"
INCLUDES = [ROOT / "libraries/difflib/mojo", COMPAT]


def _build(source: Path, binary: Path) -> None:
    mojo = shutil.which("mojo")
    if mojo is None:
        pytest.fail("Mojo 1.2.0 compiler is not available in the active Pixi environment")
    command = [mojo, "build", str(source)]
    for include in INCLUDES:
        command += ["-I", str(include)]
    command += ["-o", str(binary)]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        pytest.fail(
            "failed to build Difflib differential CLI\n"
            f"command: {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )


@pytest.fixture(scope="session")
def difflib_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    binary = tmp_path_factory.mktemp("difflib-bin") / "difflib_cli"
    _build(COMPAT / "difflib_cli.mojo", binary)
    return binary


@pytest.fixture(scope="session")
def difflib_junk_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    binary = tmp_path_factory.mktemp("difflib-junk-bin") / "difflib_junk_cli"
    _build(COMPAT / "difflib_junk_cli.mojo", binary)
    return binary
