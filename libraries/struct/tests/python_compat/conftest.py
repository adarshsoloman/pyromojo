"""Build the native struct differential CLI for the pytest session."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

COMPAT = Path(__file__).resolve().parent
ROOT = COMPAT.parents[3]
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.mojo_runner import build_cli  # noqa: E402
from support.oracle import find_oracle  # noqa: E402


@pytest.fixture(scope="session")
def struct_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    binary = tmp_path_factory.mktemp("struct-bin") / "struct_cli"
    return build_cli(binary)


@pytest.fixture(scope="session")
def struct_oracle() -> Path:
    return find_oracle()
