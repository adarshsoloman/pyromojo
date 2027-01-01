"""Run every repository test suite with the pinned toolchain.

From the repository root::

    uv sync --extra dev
    .venv/bin/python scripts/run_all_tests.py

Steps, in order: ruff lint, ruff format check, golden-vector drift checks,
the full pytest suite, then each native Mojo test executable (built once
into ``build/`` and run). The Resampy native suite and vector drift check
are included. The first failing step stops the run with exit 1 and prints
the failing command plus its output tail; nothing is skipped silently. The
Mojo compiler must report version 1.2.x; anything else fails instead of
falling back to a system toolchain.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build"
RESAMPY_TMP = Path("/tmp/pyromojo_resampy_phase3")
# Native test suites. Each suite builds its tests only against its own
# trees; MessagePack entries come first and are untouched by later ones.
MOJO_SUITES = [
    {
        "tests_dir": "libraries/msgpack/tests/mojo",
        "includes": [
            "libraries/msgpack/mojo",
            "libraries/msgpack/tests/mojo",
        ],
        "prefix": "",
        "tests": [
            "test_depth",
            "test_integer_codec",
            "test_scalar_codec",
            "test_container_codec",
            "test_extension_codec",
            "test_regressions",
            "test_generated_vectors",
        ],
    },
    {
        "tests_dir": "libraries/levenshtein/tests/mojo",
        "includes": [
            "libraries/levenshtein/mojo",
            "libraries/levenshtein/tests/mojo",
        ],
        "prefix": "levenshtein_",
        "tests": [
            "test_distance",
            "test_ratio",
            "test_hamming",
            "test_myers_parity",
            "test_lcs_parity",
            "test_trimming",
            "test_guards",
            "test_generated_vectors",
        ],
    },
    {
        "tests_dir": "libraries/bitarray/tests/mojo",
        "includes": [
            "libraries/bitarray/mojo",
            "libraries/bitarray/tests/mojo",
        ],
        "prefix": "bitarray_",
        "tests": [
            "test_storage",
            "test_sequence",
            "test_mutation",
            "test_bitwise",
            "test_count_search",
            "test_sequence_extras",
            "test_serialization",
        ],
    },
    {
        "tests_dir": "libraries/audioop/tests/mojo",
        "includes": [
            "libraries/audioop/mojo",
            "libraries/audioop/tests/mojo",
        ],
        "prefix": "audioop_",
        "tests": [
            "test_samples",
            "test_arithmetic",
            "test_statistics",
            "test_peak_analysis",
            "test_channels",
            "test_ratecv",
            "test_g711",
            "test_adpcm",
        ],
    },
    {
        "tests_dir": "libraries/heapq/tests/mojo",
        "includes": [
            "libraries/heapq/mojo",
            "libraries/heapq/tests/mojo",
        ],
        "prefix": "heapq_",
        "tests": ["test_core"],
    },
    {
        "tests_dir": "libraries/bisect/tests/mojo",
        "includes": [
            "libraries/bisect/mojo",
            "libraries/bisect/tests/mojo",
        ],
        "prefix": "bisect_",
        "tests": ["test_core"],
    },
    {
        "tests_dir": "libraries/statistics/tests/mojo",
        "includes": [
            "libraries/statistics/mojo",
            "libraries/statistics/tests/mojo",
        ],
        "prefix": "statistics_",
        "tests": ["test_statistics"],
    },
    {
        "tests_dir": "libraries/difflib/tests/mojo",
        "includes": [
            "libraries/difflib/mojo",
            "libraries/difflib/tests/mojo",
        ],
        "prefix": "difflib_",
        "tests": [
            "test_sequence_matcher",
            "test_text_diff",
            "test_close_matches",
        ],
    },
    {
        "tests_dir": "libraries/struct/tests/mojo",
        "includes": [
            "libraries/struct/mojo",
            "libraries/struct/tests/mojo",
        ],
        "prefix": "struct_",
        "tests": [
            "test_codec",
            "test_io",
            "test_value",
            "test_format",
        ],
    },
    {
        "tests_dir": "libraries/base64/tests/mojo",
        "includes": [
            "libraries/base64/mojo",
            "libraries/base64/tests/mojo",
        ],
        "prefix": "base64_",
        "tests": [
            "test_base16",
            "test_base32",
            "test_base64",
            "test_base85",
            "test_multiline",
            "test_options",
            "test_safety",
        ],
    },
    {
        "tests_dir": "libraries/csv/tests/mojo",
        "includes": [
            "libraries/csv/mojo",
            "libraries/csv/tests/mojo",
        ],
        "prefix": "csv_",
        "tests": [
            "test_dialect",
            "test_parser",
            "test_writer",
            "test_utf8",
            "test_safety",
        ],
    },
    {
        "tests_dir": "libraries/re/tests/native",
        "includes": [
            "libraries/re/mojo",
            "libraries/re/tests/native",
        ],
        "prefix": "re_",
        "tests": [
            "test_unicode",
            "test_tokenizer",
            "test_parser",
            "test_compiler",
            "test_vm",
            "test_api",
            "test_security",
        ],
    },
    {
        "tests_dir": "libraries/binascii/tests/mojo",
        "includes": [
            "libraries/binascii/mojo",
            "libraries/binascii/tests/mojo",
        ],
        "prefix": "binascii_",
        "tests": [
            "test_hex",
            "test_base64",
            "test_uu",
            "test_quoted_printable",
            "test_checksum",
            "test_errors",
            "test_safety",
        ],
    },
    {
        "tests_dir": "libraries/hashlib/tests/mojo",
        "includes": [
            "libraries/hashlib/mojo",
            "libraries/hashlib/tests/mojo",
        ],
        "prefix": "hashlib_",
        "tests": [
            "test_md5",
            "test_sha1",
            "test_sha2",
            "test_sha3",
            "test_blake2",
            "test_api",
            "test_safety",
        ],
    },
    {
        "tests_dir": "libraries/resampy/tests/mojo",
        "includes": [
            "libraries/resampy/mojo",
            "libraries/resampy/tests/mojo",
        ],
        "prefix": "resampy_",
        "build_flags": ["--fp-mode", "contract=off"],
        "tests": [
            "test_signal",
            "test_output",
            "test_float_codec",
            "test_json_codec",
            "test_coefficients",
            "test_numerical_compare",
            "test_golden_vector",
            "test_cli",
            "test_resample",
        ],
    },
]


def _resolve_tool(name: str) -> list[str]:
    venv_tool = ROOT / ".venv" / "bin" / name
    if name == "mojo":
        venv_python = ROOT / ".venv" / "bin" / "python"
        if venv_tool.exists() and venv_python.exists():
            return [str(venv_python), str(venv_tool)]
    if name == "pytest":
        venv_python = ROOT / ".venv" / "bin" / "python"
        if venv_python.exists():
            return [str(venv_python), "-m", "pytest"]
    if venv_tool.exists():
        return [str(venv_tool)]
    if shutil.which("uv") is not None:
        return ["uv", "run", name]
    sys.exit(f"run_all_tests: cannot find {name} (.venv/bin/{name} or uv)")


def _audioop_reference_python() -> list[str]:
    """The audioop vectors require the pinned CPython 3.12 reference venv."""
    venv_python = ROOT / "libraries/audioop/python_reference/.venv/bin/python"
    if not venv_python.exists():
        sys.exit(
            "run_all_tests: audioop vector drift check needs the isolated "
            f"CPython 3.12 reference venv at {venv_python}"
        )
    return [str(venv_python)]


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
    sys.exit("run_all_tests: base64 vectors need exact CPython 3.12.3 at /usr/bin/python3.12")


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
    sys.exit("run_all_tests: csv vectors need exact CPython 3.12.3 at /usr/bin/python3.12")


def _re_reference_python() -> list[str]:
    """Require the exact CPython 3.12.3 interpreter for Regex golden checks."""
    candidate = "/usr/bin/python3.12"
    check = subprocess.run(
        [candidate, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if check.returncode == 0 and check.stdout.strip() == "3.12.3":
        return [candidate]
    sys.exit("run_all_tests: re golden cases need exact CPython 3.12.3 at /usr/bin/python3.12")


def _binascii_reference_python() -> list[str]:
    """Require the exact CPython 3.12.3 interpreter for binascii golden checks."""
    candidate = "/usr/bin/python3.12"
    check = subprocess.run(
        [candidate, "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if check.returncode == 0 and check.stdout.strip() == "3.12.3":
        return [candidate]
    sys.exit(
        "run_all_tests: binascii golden cases need exact CPython 3.12.3 at /usr/bin/python3.12"
    )


def _check_mojo(mojo: list[str]) -> None:
    result = subprocess.run([*mojo, "--version"], capture_output=True, text=True, cwd=ROOT)
    version = (result.stdout + result.stderr).strip()
    print(f"mojo toolchain: {' '.join(mojo)} -> {version}")
    if result.returncode != 0 or "Mojo 1.2." not in version:
        sys.exit(
            "run_all_tests: need the pinned Mojo 1.2.x toolchain "
            f"(.venv/bin/mojo or `uv run mojo`), got: {version!r}"
        )


def _run(label: str, command: list[str], env: dict[str, str] | None = None) -> None:
    print(f"--- {label}: {' '.join(command)}")
    result = subprocess.run(command, capture_output=True, text=True, cwd=ROOT, env=env)
    output = (result.stdout + result.stderr).strip()
    if result.returncode != 0:
        print(output[-4000:])
        sys.exit(f"run_all_tests: FAILED: {label} (exit {result.returncode})")
    tail = output[-500:] if output else "(no output)"
    print(tail)


def main() -> int:
    python = _resolve_tool("python")
    mojo = _resolve_tool("mojo")
    ruff = _resolve_tool("ruff")
    pytest = _resolve_tool("pytest")
    _check_mojo(mojo)
    pixi = shutil.which("pixi")
    if pixi is None:
        sys.exit("run_all_tests: Fractions tests require Pixi and its isolated workspace")

    _run("ruff check", [*ruff, "check", "libraries", "shared", "scripts"])
    _run("ruff format check", [*ruff, "format", "--check", "libraries", "shared", "scripts"])
    _run(
        "vector drift check",
        [*python, "libraries/msgpack/python_reference/generate_vectors.py", "--check"],
    )
    _run(
        "levenshtein vector drift check",
        [*python, "libraries/levenshtein/python_reference/generate_vectors.py", "--check"],
    )
    _run(
        "bitarray vector drift check",
        [*python, "libraries/bitarray/python_reference/generate_vectors.py", "--check"],
    )
    _run(
        "audioop vector drift check",
        [
            *_audioop_reference_python(),
            "libraries/audioop/python_reference/generate_audioop_vectors.py",
            "--check",
        ],
    )
    _run(
        "resampy vector drift check",
        [*python, "libraries/resampy/tests/vectors/generate_resample_vectors.py", "--check"],
    )
    _run(
        "struct vector drift check",
        [*python, "libraries/struct/tests/vectors/generate_vectors.py", "--check"],
    )
    _run(
        "base64 vector drift check",
        [
            *_base64_reference_python(),
            "libraries/base64/tests/vectors/generate_vectors.py",
            "--check",
        ],
    )
    _run(
        "csv vector drift check",
        [
            *_csv_reference_python(),
            "libraries/csv/tests/vectors/generate_vectors.py",
            "--check",
        ],
    )
    _run(
        "re golden corpus drift check",
        [
            *_re_reference_python(),
            "libraries/re/tests/python/golden/generate_golden.py",
            "--check",
        ],
    )
    _run(
        "binascii golden corpus drift check",
        [
            *_binascii_reference_python(),
            "libraries/binascii/tests/python/generate_golden.py",
            "--check",
        ],
    )
    _run(
        "hashlib official known-answer vectors",
        [*python, "libraries/hashlib/scripts/run_official_vectors.py"],
    )
    _run(
        "hashlib differential suite",
        [*python, "libraries/hashlib/scripts/run_differential.py"],
    )
    _run("pytest", [*pytest, "-q"])

    BUILD_DIR.mkdir(exist_ok=True)
    RESAMPY_TMP.mkdir(parents=True, exist_ok=True)
    resampy_cli = str(BUILD_DIR / "resampy_cli")
    _run(
        "build resampy CLI",
        [
            *mojo,
            "build",
            "libraries/resampy/mojo/cli.mojo",
            "-I",
            "libraries/resampy/mojo",
            "--fp-mode",
            "contract=off",
            "-o",
            resampy_cli,
        ],
    )
    test_env = {**os.environ, "RESAMPY_CLI": resampy_cli}
    for suite in MOJO_SUITES:
        for name in suite["tests"]:
            binary = str(BUILD_DIR / f"{suite['prefix']}{name}")
            source = f"{suite['tests_dir']}/{name}.mojo"
            command = [*mojo, "build", source]
            for include in suite["includes"]:
                command += ["-I", include]
            command += suite.get("build_flags", [])
            command += ["-o", binary]
            _run(f"build {name}", command)
            _run(f"run {name}", [binary], env=test_env)

    _run(
        "fractions isolated workspace",
        [pixi, "run", "--manifest-path", "libraries/fractions/pixi.toml", "test"],
    )

    print("run_all_tests: all suites passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
