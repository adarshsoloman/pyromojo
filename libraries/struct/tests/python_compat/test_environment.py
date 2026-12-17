"""Phase 2 environment and pinned-oracle checks for the struct port.

The full differential campaign belongs to Phase 3. This test only verifies
that the repository's exact CPython 3.12.3 oracle is present and that the
Phase 2 library layout exists. It deliberately does not depend on the
interpreter executing pytest.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LIBRARY = ROOT / "libraries/struct"


def _exact_oracle() -> str:
    candidates = [
        os.environ.get("PYROMOJO_STRUCT_ORACLE"),
        "/usr/bin/python3.12",
    ]
    for candidate in candidates:
        if not candidate:
            continue
        probe = subprocess.run(
            [
                candidate,
                "-c",
                "import sys, struct; "
                "print('.'.join(map(str, sys.version_info[:3]))); "
                "print(struct.calcsize('>i'))",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if probe.returncode == 0 and probe.stdout.splitlines() == ["3.12.3", "4"]:
            return candidate
    raise AssertionError(
        "struct needs an exact CPython 3.12.3 oracle "
        "(set PYROMOJO_STRUCT_ORACLE or provide /usr/bin/python3.12)"
    )


def test_reference_oracle_is_exact_cpython_3123() -> None:
    assert _exact_oracle() == "/usr/bin/python3.12"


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
