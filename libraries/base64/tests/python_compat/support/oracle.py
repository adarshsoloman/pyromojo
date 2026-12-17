"""Exact CPython 3.12.3 oracle resolution and batch runner."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[5]
ORACLE = Path("/usr/bin/python3.12")
REFERENCE_RUNNER = Path(__file__).with_name("reference_runner.py")
EXPECTED_VERSION = "3.12.3"


def find_oracle() -> Path:
    if not ORACLE.is_file():
        raise RuntimeError(
            "base64 differential tests require exact CPython 3.12.3 at /usr/bin/python3.12"
        )
    probe = subprocess.run(
        [
            str(ORACLE),
            "-c",
            "import sys; print('.'.join(map(str, sys.version_info[:3])))",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    version = probe.stdout.strip()
    if probe.returncode != 0 or version != EXPECTED_VERSION:
        raise RuntimeError(
            "base64 differential tests require exact CPython 3.12.3 at "
            f"/usr/bin/python3.12; got {version!r} (exit {probe.returncode})"
        )
    return ORACLE


def run_reference(
    cases: list[Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    oracle = find_oracle()
    for case in cases:
        if getattr(case, "op", None) in {"standard_b64decode", "urlsafe_b64decode"} and getattr(
            case, "validate", False
        ):
            raise RuntimeError(
                "CPython standard_b64decode/urlsafe_b64decode do not accept "
                "validate; wrapper differential cases must use validate=False"
            )
    payload = json.dumps([case.to_reference_json() for case in cases], ensure_ascii=True)
    result = subprocess.run(
        [str(oracle), str(REFERENCE_RUNNER)],
        input=payload,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "CPython reference runner failed\n"
            f"command: {oracle} {REFERENCE_RUNNER}\n"
            f"exit: {result.returncode}\n"
            f"stdout:\n{result.stdout[-2000:]}\n"
            f"stderr:\n{result.stderr[-2000:]}"
        )
    try:
        document = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "CPython reference runner returned invalid JSON: "
            f"{exc}\nstdout:\n{result.stdout[-2000:]}\n"
            f"stderr:\n{result.stderr[-2000:]}"
        ) from exc
    environment = document["environment"]
    if environment.get("version") != EXPECTED_VERSION:
        raise RuntimeError(
            f"reference runner reported Python {environment.get('version')!r}, "
            f"expected {EXPECTED_VERSION!r}"
        )
    if Path(environment.get("executable", "")).resolve() != oracle.resolve():
        raise RuntimeError(
            "reference runner did not use the exact oracle executable: "
            f"{environment.get('executable')!r}"
        )
    return environment, document["results"]


def reference_environment() -> dict[str, Any]:
    environment, _ = run_reference([])
    return environment
