"""Verify the package can be imported and called from a Mojo entry point."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

LIBRARY_ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_ROOT = LIBRARY_ROOT.parents[1]


def test_native_package_import_and_invocation() -> None:
    mojo = shutil.which("mojo")
    assert mojo is not None, "Mojo must be available in the active Pixi environment"

    source = LIBRARY_ROOT / "tests/python_compat/native_smoke.mojo"
    package_path = LIBRARY_ROOT / "mojo"
    with tempfile.TemporaryDirectory(prefix="pyromojo-statistics-smoke-") as temp_dir:
        executable = Path(temp_dir) / "statistics_smoke"
        subprocess.run(
            [
                mojo,
                "build",
                str(source),
                "-I",
                str(package_path),
                "-o",
                str(executable),
            ],
            cwd=REPOSITORY_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        result = subprocess.run(
            [str(executable)],
            cwd=REPOSITORY_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

    assert result.stdout.splitlines() == ["2.0", "2", "3"]
