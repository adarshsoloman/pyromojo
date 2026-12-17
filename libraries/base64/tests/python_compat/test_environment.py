"""Environment and oracle checks for the base64 compatibility suite."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LIBRARY = ROOT / "libraries/base64"

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.mojo_runner import mojo_version  # noqa: E402
from support.oracle import find_oracle, reference_environment  # noqa: E402


def test_reference_oracle_is_exact_cpython_3123() -> None:
    oracle = find_oracle()
    environment = reference_environment()
    assert str(oracle) == "/usr/bin/python3.12"
    assert environment["version"] == "3.12.3"
    assert Path(environment["executable"]).resolve() == oracle.resolve()
    assert Path(environment["base64_file"]).name == "base64.py"


def test_mojo_toolchain_is_pinned() -> None:
    _, version = mojo_version()
    assert version == "Mojo 1.2.0 (2016d0cd)"


def test_library_layout_exists() -> None:
    package = LIBRARY / "mojo/mojo_base64"
    expected = [
        "__init__.mojo",
        "common.mojo",
        "tables.mojo",
        "base16.mojo",
        "base32.mojo",
        "base64.mojo",
        "base85.mojo",
        "multiline.mojo",
    ]
    for name in expected:
        assert (package / name).is_file(), f"missing package file: {name}"
    tests = LIBRARY / "tests/mojo"
    for name in [
        "test_base16",
        "test_base32",
        "test_base64",
        "test_base85",
        "test_multiline",
        "test_options",
        "test_safety",
    ]:
        assert (tests / f"{name}.mojo").is_file(), f"missing native test: {name}"
    for name in [
        "campaign.py",
        "generators.py",
        "mojo_runner.py",
        "oracle.py",
        "random_cases.py",
        "reference_runner.py",
        "reproduce.py",
        "serialization.py",
    ]:
        assert (COMPAT / "support" / name).is_file(), f"missing support file: {name}"
    assert (COMPAT / "cli/base64_cli.mojo").is_file()
    assert (LIBRARY / "tests/vectors/golden_cases.json").is_file()
