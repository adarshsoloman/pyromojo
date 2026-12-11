"""Run the Decimo, native Mojo, and CPython differential test suites."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from mojo.run import subprocess_run_mojo

LIBRARY_ROOT = Path(__file__).resolve().parents[1]


COMMANDS = (
    ("Decimo backend smoke test", ["run", "tests/mojo/test_decimo_backend.mojo"]),
    (
        "Fraction native tests",
        ["run", "-I", "mojo", "tests/mojo/test_fraction.mojo"],
    ),
)


def main() -> int:
    for label, command in COMMANDS:
        print(f"--- {label}", flush=True)
        result = subprocess_run_mojo(command, cwd=LIBRARY_ROOT)
        if result.returncode:
            return result.returncode

    print("--- CPython differential suite", flush=True)
    result = subprocess.run(
        [sys.executable, str(LIBRARY_ROOT / "tests/python_compat/run_differential.py")],
        cwd=LIBRARY_ROOT,
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
