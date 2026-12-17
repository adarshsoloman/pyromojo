"""Environment and oracle checks for the struct compatibility suite."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LIBRARY = ROOT / "libraries/struct"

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
    assert environment["struct_file"].endswith("struct.py")


def test_mojo_toolchain_is_pinned() -> None:
    _, version = mojo_version()
    assert version == "Mojo 1.2.0 (2016d0cd)"


def test_phase2_library_layout_exists() -> None:
    package = LIBRARY / "mojo/mojo_struct"
    expected = [
        "__init__.mojo",
        "codec.mojo",
        "writer.mojo",
        "reader.mojo",
        "value.mojo",
        "format.mojo",
    ]
    for name in expected:
        assert (package / name).is_file(), f"missing package file: {name}"
    tests = LIBRARY / "tests/mojo"
    for name in ["test_codec", "test_io", "test_value", "test_format"]:
        assert (tests / f"{name}.mojo").is_file(), f"missing test: {name}"
    assert (COMPAT / "cli/struct_cli.mojo").is_file()
