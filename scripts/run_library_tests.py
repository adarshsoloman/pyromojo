"""Run one library's compatibility, vector, and native Mojo tests."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_RUNNER_SPEC = spec_from_file_location("pyromojo_test_runner", ROOT / "scripts/run_all_tests.py")
if _RUNNER_SPEC is None or _RUNNER_SPEC.loader is None:
    raise RuntimeError("could not load scripts/run_all_tests.py")
_RUNNER = module_from_spec(_RUNNER_SPEC)
_RUNNER_SPEC.loader.exec_module(_RUNNER)
MOJO_SUITES = _RUNNER.MOJO_SUITES
_audioop_reference_python = _RUNNER._audioop_reference_python
_base64_reference_python = _RUNNER._base64_reference_python

VECTOR_COMMANDS = {
    "msgpack": ["libraries/msgpack/python_reference/generate_vectors.py", "--check"],
    "levenshtein": ["libraries/levenshtein/python_reference/generate_vectors.py", "--check"],
    "bitarray": ["libraries/bitarray/python_reference/generate_vectors.py", "--check"],
    "audioop": [
        "libraries/audioop/python_reference/generate_audioop_vectors.py",
        "--check",
    ],
    "resampy": ["libraries/resampy/tests/vectors/generate_resample_vectors.py", "--check"],
    "difflib": ["libraries/difflib/tests/vectors/generate_vectors.py", "--check"],
    "struct": ["libraries/struct/tests/vectors/generate_vectors.py", "--check"],
    "base64": ["libraries/base64/tests/vectors/generate_vectors.py", "--check"],
    "csv": ["libraries/csv/tests/vectors/generate_vectors.py", "--check"],
    "re": ["libraries/re/tests/python/golden/generate_golden.py", "--check"],
    "binascii": ["libraries/binascii/tests/python/generate_golden.py", "--check"],
    "hashlib": ["libraries/hashlib/scripts/run_official_vectors.py"],
}


def _base64_reference_python() -> list[str]:
    """Require the exact CPython 3.12.3 interpreter for base64 vectors."""
    candidate = "/usr/bin/python3.12"
    check = subprocess.run(
        [candidate, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if check.returncode == 0 and check.stdout.strip() == "3.12.3":
        return [candidate]
    raise SystemExit("base64 differential vectors need exact CPython 3.12.3 at /usr/bin/python3.12")


def _struct_reference_python() -> list[str]:
    """Require the exact CPython 3.12.3 interpreter for struct vectors."""
    candidate = "/usr/bin/python3.12"
    check = subprocess.run(
        [candidate, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if check.returncode == 0 and check.stdout.strip() == "3.12.3":
        return [candidate]
    raise SystemExit("struct differential vectors need exact CPython 3.12.3 at /usr/bin/python3.12")


def _csv_reference_python() -> list[str]:
    """Require the exact CPython 3.12.3 interpreter for CSV vectors."""
    candidate = "/usr/bin/python3.12"
    check = subprocess.run(
        [candidate, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if check.returncode == 0 and check.stdout.strip() == "3.12.3":
        return [candidate]
    raise SystemExit("csv differential vectors need exact CPython 3.12.3 at /usr/bin/python3.12")


def _re_reference_python() -> list[str]:
    """Require the exact CPython 3.12.3 interpreter for Regex golden cases."""
    candidate = "/usr/bin/python3.12"
    check = subprocess.run(
        [candidate, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if check.returncode == 0 and check.stdout.strip() == "3.12.3":
        return [candidate]
    raise SystemExit("re golden cases need exact CPython 3.12.3 at /usr/bin/python3.12")


def _binascii_reference_python() -> list[str]:
    """Require the exact CPython 3.12.3 interpreter for binascii golden cases."""
    candidate = "/usr/bin/python3.12"
    check = subprocess.run(
        [candidate, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if check.returncode == 0 and check.stdout.strip() == "3.12.3":
        return [candidate]
    raise SystemExit("binascii golden cases need exact CPython 3.12.3 at /usr/bin/python3.12")


def _difflib_reference_python() -> list[str]:
    """Require an exact CPython 3.12.3 interpreter for Difflib vectors."""
    candidates = [
        os.environ.get("PYROMOJO_DIFFLIB_ORACLE"),
        "/usr/bin/python3.12",
        sys.executable,
    ]
    for candidate in candidates:
        if not candidate:
            continue
        check = subprocess.run(
            [candidate, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if check.returncode == 0 and check.stdout.strip() == "3.12.3":
            return [candidate]
    raise SystemExit(
        "difflib differential vectors need CPython 3.12.3; "
        "set PYROMOJO_DIFFLIB_ORACLE to an exact interpreter"
    )


def run(label: str, command: list[str], env: dict[str, str] | None = None) -> None:
    print(f"--- {label}: {' '.join(command)}", flush=True)
    result = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True)
    output = (result.stdout + result.stderr).strip()
    if output:
        print(output, flush=True)
    if result.returncode:
        raise SystemExit(f"{label} failed with exit code {result.returncode}")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(
            "usage: run_library_tests.py "
            "<msgpack|levenshtein|bitarray|audioop|heapq|bisect|statistics|resampy|fractions|difflib|struct|base64|csv|re|binascii|hashlib>"
        )

    library = sys.argv[1]
    if library == "fractions":
        run(
            "fractions native and differential tests",
            [sys.executable, "libraries/fractions/tests/run_native_tests.py"],
        )
        print("fractions: all tests passed", flush=True)
        return 0

    suite = next(
        (item for item in MOJO_SUITES if item["tests_dir"].split("/")[1] == library),
        None,
    )
    if suite is None:
        raise SystemExit(f"unknown library: {library}")

    mojo = shutil.which("mojo")
    if mojo is None:
        raise SystemExit("mojo compiler not found in the active Pixi environment")
    version = subprocess.run([mojo, "--version"], cwd=ROOT, text=True, capture_output=True)
    version_text = (version.stdout + version.stderr).strip()
    print(f"mojo toolchain: {version_text}", flush=True)
    if version.returncode or version_text != "Mojo 1.2.0 (2016d0cd)":
        raise SystemExit("need Mojo 1.2.0 (2016d0cd) from the active Pixi environment")

    if library in VECTOR_COMMANDS:
        if library == "audioop":
            vector_python = _audioop_reference_python()
        elif library == "difflib":
            vector_python = _difflib_reference_python()
        elif library == "struct":
            vector_python = _struct_reference_python()
        elif library == "base64":
            vector_python = _base64_reference_python()
        elif library == "csv":
            vector_python = _csv_reference_python()
        elif library == "re":
            vector_python = _re_reference_python()
        elif library == "binascii":
            vector_python = _binascii_reference_python()
        else:
            vector_python = [sys.executable]
        run(
            f"{library} vector drift check",
            [*vector_python, *VECTOR_COMMANDS[library]],
        )

    if library == "hashlib":
        run(
            "hashlib differential suite",
            [sys.executable, "libraries/hashlib/scripts/run_differential.py"],
        )

    python_tests = {
        "csv": "libraries/csv/tests/python",
        "re": "libraries/re/tests/python",
        "binascii": "libraries/binascii/tests/python",
        "hashlib": "libraries/hashlib/tests/python",
    }.get(library, f"libraries/{library}/tests/python_compat")
    run(
        f"{library} pytest",
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            python_tests,
        ],
    )

    with tempfile.TemporaryDirectory(prefix=f"pyromojo-{library}-") as temp_dir:
        env = os.environ.copy()
        if library == "resampy":
            cli = str(Path(temp_dir) / "resampy_cli")
            run(
                "build resampy CLI",
                [
                    mojo,
                    "build",
                    "libraries/resampy/mojo/cli.mojo",
                    "-I",
                    "libraries/resampy/mojo",
                    "--fp-mode",
                    "contract=off",
                    "-o",
                    cli,
                ],
            )
            env["RESAMPY_CLI"] = cli

        for name in suite["tests"]:
            binary = str(Path(temp_dir) / f"{suite['prefix']}{name}")
            command = [mojo, "build", f"{suite['tests_dir']}/{name}.mojo"]
            for include in suite["includes"]:
                command += ["-I", include]
            command += suite.get("build_flags", [])
            command += ["-o", binary]
            run(f"build {library}/{name}", command)
            run(f"run {library}/{name}", [binary], env=env)

    print(f"{library}: all tests passed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
