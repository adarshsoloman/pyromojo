#!/usr/bin/env python3
"""Build and run the isolated Mojo 1.2.0 feasibility probes for ipaddress Phase 1.

The runner verifies the pinned Mojo executable and exact version, builds each
probe in a temporary directory, runs it, and writes deterministic
machine-readable results. It does not import or exercise any production
library code (none exists in Phase 1).

Run from the repository root:

    .venv/bin/python libraries/ipaddress/scripts/inspect_mojo_capabilities.py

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
PROBES_DIR = ROOT / "libraries/ipaddress/probes"
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
EXPECTED_MOJO = "Mojo 1.2.0 (2016d0cd)"
DEFAULT_OUTPUT = PROBES_DIR / "results/mojo_probe_results.json"
SCHEMA_VERSION = 1

PROBES: tuple[dict[str, Any], ...] = (
    {
        "name": "probe_int_widths",
        "source": "probe_int_widths.mojo",
        "purpose": "UInt8..UInt128 widths, masks, shifts, cross-width conversion",
    },
    {
        "name": "probe_storage_types",
        "source": "probe_storage_types.mojo",
        "purpose": "StaticTuple storage and copy isolation, List ordering, struct value semantics",
    },
    {
        "name": "probe_struct_api",
        "source": "probe_struct_api.mojo",
        "purpose": "Plain Error prefixes, overloads, defaults, String building/comparison",
    },
    {
        "name": "probe_string_parse_format",
        "source": "probe_string_parse_format.mojo",
        "purpose": "String byte access, slicing, Int/String conversion, find/startswith",
    },
    {
        "name": "probe_packing",
        "source": "probe_packing.mojo",
        "purpose": "Big-endian packed conversion and dotted-quad/hex parsing feasibility",
    },
    {
        "name": "probe_type_overloads",
        "source": "probe_type_overloads.mojo",
        "purpose": "Constructor overloads by argument type (String/UInt32/Span) and raises",
    },
    {
        "name": "probe_string_methods",
        "source": "probe_string_methods.mojo",
        "purpose": "String lower/upper/startswith/endswith/find/count/strip/split",
    },
    {
        "name": "probe_writable_optional",
        "source": "probe_writable_optional.mojo",
        "purpose": "Writable custom formatting, Optional[String] fields, Variant isa",
    },
    {
        "name": "probe_hashable_ordering",
        "source": "probe_hashable_ordering.mojo",
        "purpose": "Comparable operators, Hashable with Set/Dict, ImplicitlyCopyable",
    },
    {
        "name": "probe_iteration_contains",
        "source": "probe_iteration_contains.mojo",
        "purpose": "__iter__/__next__/StopIteration for-loop support and __contains__",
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
    with tempfile.TemporaryDirectory(prefix="pyromojo-ipaddress-probes-") as temp:
        temp_dir = Path(temp)
        for probe in PROBES:
            source = PROBES_DIR / probe["source"]
            binary = temp_dir / probe["name"]
            build_command = [
                str(MOJO),
                "build",
                str(source),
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
                "source": f"libraries/ipaddress/probes/{probe['source']}",
                "purpose": probe["purpose"],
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
            "Deterministic feasibility probes only. Outputs are compiler/CPU "
            "observations recorded with the pinned Mojo 1.2.0 toolchain; no "
            "production mojo_ipaddress code exists in Phase 1. "
            "Unguarded UInt128 shifts by >= 128 bits were observed to return "
            "non-zero, run-dependent garbage, so probes record a guarded "
            "shift helper instead."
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
