#!/usr/bin/env python3
"""Build and run the isolated Mojo 1.2.0 feasibility probes for hashlib Phase 1.

The runner verifies the pinned Mojo executable and exact version, builds each
probe in a temporary directory with the flags recorded below, runs it, and
writes deterministic machine-readable results. It does not import or exercise
any production library code (none exists in Phase 1).

Run from the repository root:

    .venv/bin/python libraries/hashlib/probes/run_probes.py

Use ``--check`` to verify the stored result matches a fresh run.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
PROBES_DIR = Path(__file__).resolve().parent
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
EXPECTED_MOJO = "Mojo 1.2.0 (2016d0cd)"
DEFAULT_OUTPUT = PROBES_DIR / "results" / "mojo_probe_results.json"
SCHEMA_VERSION = 1

PROBES: tuple[dict[str, Any], ...] = (
    {
        "name": "probe_fixed_state_copy",
        "source": "probe_fixed_state_copy.mojo",
        "purpose": "StaticTuple fixed state/buffer fields and copy isolation",
        "linker_flags": [],
    },
    {
        "name": "probe_bit_ops_endian",
        "source": "probe_bit_ops_endian.mojo",
        "purpose": "32/64-bit shifts, masks, wrapping multiply, big-endian load/store",
        "linker_flags": [],
    },
    {
        "name": "probe_hash_api_shape",
        "source": "probe_hash_api_shape.mojo",
        "purpose": "Typed Hash struct fields, mutating update, default Int arg, copy, raises",
        "linker_flags": [],
    },
    {
        "name": "probe_api_calling_conventions",
        "source": "probe_api_calling_conventions.mojo",
        "purpose": "Overloads by arity, keyword-only defaults, String.lower/byte_length",
        "linker_flags": [],
    },
    {
        "name": "probe_std_hash_surface",
        "source": "probe_std_hash_surface.mojo",
        "purpose": "std.hash exposes generic hash only (no cryptographic digest API)",
        "linker_flags": [],
    },
    {
        "name": "probe_ffi_dynamic_openSSL",
        "source": "probe_ffi_dynamic_openSSL.mojo",
        "purpose": "OwnedDLHandle dynamic libcrypto loading and EVP symbol resolution",
        "linker_flags": [],
    },
    {
        "name": "probe_ffi_static_openSSL",
        "source": "probe_ffi_static_openSSL.mojo",
        "purpose": "external_call static link against libcrypto via -Xlinker -lcrypto",
        "linker_flags": ["-Xlinker", "-lcrypto"],
    },
)


def _environment() -> dict[str, str]:
    env = os.environ.copy()
    env["MODULAR_HOME"] = str(MODULAR_HOME)
    return env


def _check_toolchain(env: dict[str, str]) -> str:
    if not MOJO.is_file():
        raise SystemExit(f"pinned mojo not found: {MOJO}")
    if not MODULAR_HOME.is_dir():
        raise SystemExit(f"pinned MODULAR_HOME not found: {MODULAR_HOME}")
    probe = subprocess.run(
        [str(MOJO), "--version"],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    version = (probe.stdout + probe.stderr).strip()
    if probe.returncode != 0 or version != EXPECTED_MOJO:
        raise SystemExit(f"need {EXPECTED_MOJO}, got {version!r}")
    return version


def build_results() -> dict[str, Any]:
    env = _environment()
    version = _check_toolchain(env)
    records: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="pyromojo-hashlib-probes-") as temp:
        temp_dir = Path(temp)
        for probe in PROBES:
            source = PROBES_DIR / probe["source"]
            binary = temp_dir / probe["name"]
            build_command = [
                str(MOJO),
                "build",
                str(source),
                *probe["linker_flags"],
                "-o",
                str(binary),
            ]
            build = subprocess.run(
                build_command,
                cwd=ROOT,
                env=env,
                text=True,
                capture_output=True,
                timeout=300,
            )
            record: dict[str, Any] = {
                "name": probe["name"],
                "source": f"libraries/hashlib/probes/{probe['source']}",
                "purpose": probe["purpose"],
                "linker_flags": list(probe["linker_flags"]),
                "build_exit": build.returncode,
                "build_output": (build.stdout + build.stderr).strip(),
            }
            if build.returncode == 0 and binary.is_file():
                run = subprocess.run(
                    [str(binary)],
                    cwd=ROOT,
                    env=env,
                    text=True,
                    capture_output=True,
                    timeout=60,
                )
                record["run_exit"] = run.returncode
                record["output_lines"] = [
                    line for line in (run.stdout + run.stderr).splitlines() if line
                ]
            else:
                record["run_exit"] = None
                record["output_lines"] = []
            records.append(record)
    return {
        "schema_version": SCHEMA_VERSION,
        "toolchain": {
            "mojo_path": ".pixi/envs/default/bin/mojo",
            "mojo_version": version,
            "modular_home": "$PWD/.pixi/envs/default/share/max",
        },
        "notes": (
            "Deterministic feasibility probes only. The dynamic OpenSSL probe "
            "uses the host x86-64 path /lib/x86_64-linux-gnu/libcrypto.so.3; "
            "the static OpenSSL probe requires -Xlinker -lcrypto and the host "
            "OpenSSL 3 development library."
        ),
        "probes": records,
    }


def canonical_json(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"result JSON path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="regenerate and compare against the stored result instead of writing",
    )
    args = parser.parse_args(argv)
    text = canonical_json(build_results())
    if args.check:
        if not args.output.is_file():
            print(f"missing result file: {args.output}", file=sys.stderr)
            return 1
        if args.output.read_text(encoding="utf-8") != text:
            print(f"Mojo probe result drift detected in {args.output}", file=sys.stderr)
            return 1
        print(f"Mojo probe results match stored result: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
