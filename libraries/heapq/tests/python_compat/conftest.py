"""Build the native Heapq CLI for Python compatibility tests."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
CLI_SOURCE = ROOT / "libraries/heapq/mojo/cli.mojo"
MOJO_INCLUDE = ROOT / "libraries/heapq/mojo"
MOJO_PYTHON = ROOT / ".venv/bin/python"
MOJO_LAUNCHER = ROOT / ".venv/bin/mojo"


@pytest.fixture(scope="session")
def heapq_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    binary = tmp_path_factory.mktemp("heapq-bin") / "heapq_cli"
    command = [
        str(MOJO_PYTHON),
        str(MOJO_LAUNCHER),
        "build",
        str(CLI_SOURCE),
        "-I",
        str(MOJO_INCLUDE),
        "-o",
        str(binary),
    ]
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0:
        pytest.fail(
            "failed to build Heapq CLI\n"
            f"command: {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )
    return binary
