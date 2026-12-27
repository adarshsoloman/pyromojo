"""Session fixtures for mojo_re tests (smoke and Phase 3 suites)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from re_smoke_support import build_cli, check_oracle_python, check_pinned_toolchain

PYTHON_ROOT = Path(__file__).resolve().parent
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))


@pytest.fixture(scope="session", autouse=True)
def _verify_pinned_environment() -> None:
    assert check_pinned_toolchain() == "Mojo 1.2.0 (2016d0cd)"
    assert check_oracle_python() == "3.12.3"


@pytest.fixture(scope="session")
def re_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_cli(tmp_path_factory.mktemp("re_smoke_cli") / "re_cli")
