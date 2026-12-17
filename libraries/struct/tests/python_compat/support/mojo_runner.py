"""Build and run the private native struct differential CLI."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .serialization import Case, decode_response, encode_batch, parse_frames

ROOT = Path(__file__).resolve().parents[5]
CLI_SOURCE = ROOT / "libraries/struct/tests/python_compat/cli/struct_cli.mojo"
MOJO_INCLUDE = ROOT / "libraries/struct/mojo"
EXPECTED_VERSION = "Mojo 1.2.0 (2016d0cd)"


def resolve_mojo() -> tuple[str, dict[str, str]]:
    """Resolve and verify the pinned Mojo 1.2.0 compiler."""
    candidates: list[Path] = []
    pixi_mojo = ROOT / ".pixi/envs/default/bin/mojo"
    if pixi_mojo.is_file():
        candidates.append(pixi_mojo)
    venv_mojo = ROOT / ".venv/bin/mojo"
    if venv_mojo.is_file():
        candidates.append(venv_mojo)
    found = shutil.which("mojo")
    if found:
        candidates.append(Path(found))

    failures: list[str] = []
    for candidate in candidates:
        environment = os.environ.copy()
        if "MODULAR_HOME" not in environment:
            share = candidate.resolve().parents[1] / "share/max"
            if share.is_dir():
                environment["MODULAR_HOME"] = str(share)
        probe = subprocess.run(
            [str(candidate), "--version"],
            capture_output=True,
            text=True,
            timeout=30,
            env=environment,
        )
        version = (probe.stdout + probe.stderr).strip()
        if probe.returncode == 0 and version == EXPECTED_VERSION:
            return str(candidate), environment
        failures.append(f"{candidate}: exit={probe.returncode} version={version!r}")
    raise RuntimeError(
        "struct differential tests require pinned "
        f"{EXPECTED_VERSION}; tested: " + "; ".join(failures)
    )


def mojo_version() -> tuple[str, str]:
    mojo, environment = resolve_mojo()
    probe = subprocess.run(
        [mojo, "--version"],
        capture_output=True,
        text=True,
        timeout=30,
        env=environment,
    )
    return mojo, (probe.stdout + probe.stderr).strip()


def build_cli(output: Path) -> Path:
    mojo, environment = resolve_mojo()
    command = [
        mojo,
        "build",
        str(CLI_SOURCE),
        "-I",
        str(MOJO_INCLUDE),
        "-o",
        str(output),
    ]
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
        env=environment,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "failed to build struct differential CLI\n"
            f"command: {' '.join(command)}\n"
            f"exit: {result.returncode}\n"
            f"stdout:\n{result.stdout[-4000:]}\n"
            f"stderr:\n{result.stderr[-4000:]}"
        )
    return output


def run_native(binary: Path, cases: list[Case]) -> list[dict[str, Any]]:
    result = subprocess.run(
        [str(binary)],
        input=encode_batch(cases),
        capture_output=True,
        timeout=300,
    )
    if result.returncode != 0:
        raise AssertionError(
            "native struct CLI failed\n"
            f"exit: {result.returncode}\n"
            f"stderr:\n{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    if result.stderr:
        raise AssertionError(
            "native struct CLI wrote to stderr:\n"
            f"{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    frames = parse_frames(result.stdout)
    if len(frames) != len(cases):
        raise AssertionError(f"native CLI returned {len(frames)} frames for {len(cases)} cases")
    results: list[dict[str, Any]] = []
    for case, (status, payload) in zip(cases, frames, strict=True):
        try:
            results.append(decode_response(case.op, status, payload))
        except AssertionError as exc:
            raise AssertionError(
                f"{exc}\nwhile decoding native response for: {case.describe()}"
            ) from exc
    return results
