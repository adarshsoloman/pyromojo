"""Build the private native Statistics CLI once for differential tests."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
CLI_SOURCE = ROOT / "libraries/statistics/tests/python_compat/statistics_cli.mojo"
MOJO_INCLUDE = ROOT / "libraries/statistics/mojo"


@pytest.fixture(scope="session")
def statistics_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    mojo = shutil.which("mojo")
    if mojo is None:
        pytest.fail("Mojo 1.2.0 compiler is not available in the active Pixi environment")

    binary = tmp_path_factory.mktemp("statistics-bin") / "statistics_cli"
    command = [mojo, "build", str(CLI_SOURCE), "-I", str(MOJO_INCLUDE), "-o", str(binary)]
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0:
        pytest.fail(
            "failed to build Statistics differential CLI\n"
            f"command: {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )
    return binary
