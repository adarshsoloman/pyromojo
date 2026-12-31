"""Run the Phase 5 correctness regression checks and record their results."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

BENCHMARK_ROOT = Path(__file__).resolve().parents[1]
LIBRARY_ROOT = BENCHMARK_ROOT.parent
REPO_ROOT = LIBRARY_ROOT.parent.parent

DEFAULT_OUT = BENCHMARK_ROOT / "results" / "regression_checks.json"
PYTHON = REPO_ROOT / ".venv/bin/python"
RUFF = REPO_ROOT / ".venv/bin/ruff"
CPYTHON = Path("/usr/bin/python3.12")
MODULAR_HOME = REPO_ROOT / ".pixi/envs/default/share/max"


def _commands() -> list[tuple[str, list[str], float]]:
    return [
        (
            "native_mojo_and_smoke_tests",
            [str(PYTHON), "libraries/hashlib/tests/run_tests.py"],
            3600.0,
        ),
        (
            "differential_suite_with_shake_guards",
            [str(PYTHON), "libraries/hashlib/scripts/run_differential.py"],
            3600.0,
        ),
        (
            "official_known_answer_vectors",
            [str(PYTHON), "libraries/hashlib/scripts/run_official_vectors.py"],
            3600.0,
        ),
        (
            "cpython_reference_probes_check",
            [
                str(CPYTHON),
                "libraries/hashlib/python_reference/cpython_behavior_probes.py",
                "--check",
            ],
            600.0,
        ),
        (
            "mojo_toolchain_probes_check",
            [str(PYTHON), "libraries/hashlib/probes/run_probes.py", "--check"],
            600.0,
        ),
        (
            "ruff_check",
            [str(RUFF), "check", "libraries/hashlib"],
            300.0,
        ),
        (
            "ruff_format_check",
            [str(RUFF), "format", "--check", "libraries/hashlib"],
            300.0,
        ),
        (
            "python_byte_compilation",
            [str(PYTHON), "-m", "compileall", "-q", "libraries/hashlib"],
            300.0,
        ),
        (
            "artifact_json_toml_link_validation",
            [str(PYTHON), "libraries/hashlib/scripts/validate_artifacts.py"],
            300.0,
        ),
        (
            "git_diff_check",
            ["git", "--no-pager", "diff", "--check"],
            120.0,
        ),
    ]


def _environment() -> dict[str, str]:
    env = os.environ.copy()
    env["MODULAR_HOME"] = str(MODULAR_HOME)
    return env


def _tail(text: str, lines: int = 12) -> str:
    stripped = [line for line in text.splitlines() if line.strip()]
    return "\n".join(stripped[-lines:])


def _load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _details_for(name: str, combined: str) -> dict | None:
    if name == "native_mojo_and_smoke_tests":
        passed = 0
        failed = 0
        for match in re.finditer(
            r"Summary \[[^\]]*\] (\d+) tests run: (\d+) passed , (\d+) failed",
            combined,
        ):
            passed += int(match.group(2))
            failed += int(match.group(3))
        smoke_passed = None
        smoke_failed = None
        for line in combined.splitlines():
            match = re.search(r"(\d+) passed.*in [\d.]+s", line)
            if match:
                smoke_passed = int(match.group(1))
                fail_match = re.search(r"(\d+) failed", line)
                smoke_failed = int(fail_match.group(1)) if fail_match else 0
        return {
            "native_mojo_tests_passed": passed,
            "native_mojo_tests_failed": failed,
            "python_smoke_tests_passed": smoke_passed,
            "python_smoke_tests_failed": smoke_failed,
        }
    if name == "differential_suite_with_shake_guards":
        payload = _load_json(LIBRARY_ROOT / "tests/python/differential/results.json")
        if payload is not None:
            return dict(payload.get("summary", {}))
    if name == "official_known_answer_vectors":
        payload = _load_json(LIBRARY_ROOT / "tests/python/vectors/results.json")
        if payload is not None:
            return dict(payload.get("summary", {}))
    return None


def run_checks(skip: set[str] | None = None) -> dict:
    skip = skip or set()
    env = _environment()
    checks: list[dict] = []
    for name, command, timeout in _commands():
        if name in skip:
            checks.append(
                {
                    "name": name,
                    "command": " ".join(command),
                    "returncode": None,
                    "passed": None,
                    "skipped": True,
                    "output_tail": "",
                }
            )
            continue
        print(f"--- {name}", flush=True)
        result = subprocess.run(
            command,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout,
            check=False,
        )
        combined = (result.stdout or "") + (result.stderr or "")
        checks.append(
            {
                "name": name,
                "command": " ".join(command),
                "returncode": result.returncode,
                "passed": result.returncode == 0,
                "skipped": False,
                "output_tail": _tail(combined),
                "details": _details_for(name, combined),
            }
        )
        print(
            f"--- {name}: rc={result.returncode}",
            flush=True,
        )
        if result.returncode != 0:
            print(combined, flush=True)
    return {
        "schema": "pyromojo-hashlib-regression-checks-v1",
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "all_passed": all(check["passed"] for check in checks if not check["skipped"]),
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--skip",
        action="append",
        default=[],
        metavar="NAME",
        help="skip a named check; may be repeated",
    )
    args = parser.parse_args(argv)
    payload = run_checks(set(args.skip))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    return 0 if payload["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
