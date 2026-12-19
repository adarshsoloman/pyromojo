"""Session fixtures for CSV Phase 3 differential tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from csv_smoke_support import build_cli, check_oracle_python, check_pinned_toolchain


@pytest.fixture(scope="session", autouse=True)
def _verify_pinned_environment() -> None:
    assert check_pinned_toolchain() == "Mojo 1.2.0 (2016d0cd)"
    assert check_oracle_python() == "3.12.3"


@pytest.fixture(scope="session")
def csv_cli_binary(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_cli(tmp_path_factory.mktemp("csv_diff_cli") / "csv_cli")
