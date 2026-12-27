#!/usr/bin/env python3
"""Generate deterministic regex benchmark datasets and manifests.

Run with the pinned CPython 3.12.3 interpreter:

    /usr/bin/python3.12 libraries/re/benchmarks/generators/generate_datasets.py \
        --set timing \
        --output libraries/re/benchmarks/datasets/timing.bin \
        --manifest libraries/re/benchmarks/datasets/timing.manifest.json

The output dataset contains only workload execution fields. The manifest adds
descriptive metadata (pattern lengths, group counts, input sizes) derived from
the deterministic workload definitions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

BENCH = Path(__file__).resolve().parents[1]
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

import workloads as W  # noqa: E402


def _groups(pattern: str, flags: int, operation: str) -> int | None:
    if operation == "escape":
        return None
    if pattern == "" and operation == "prepare_only":
        return None
    return re.compile(pattern, flags).groups


def build_manifest(workloads: list[W.Workload], dataset: bytes, set_name: str) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for workload in workloads:
        groups = _groups(workload.pattern, workload.flags, workload.operation)
        meta = W.workload_metadata(workload, groups=groups)
        records.append(meta)
    return {
        "format": "pyromojo-re-bench-manifest-v1",
        "workload_set": set_name,
        "workload_count": len(workloads),
        "dataset_sha256": hashlib.sha256(dataset).hexdigest(),
        "dataset_bytes": len(dataset),
        "oracle": "CPython",
        "oracle_version": ".".join(map(str, sys.version_info[:3])),
        "workloads": records,
    }


def main() -> int:
    if sys.version_info[:3] != (3, 12, 3):
        version = ".".join(map(str, sys.version_info[:3]))
        raise SystemExit(
            "mojo_re benchmark dataset generator requires CPython 3.12.3, got " + version
        )
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", dest="set_name", choices=["timing", "memory"], required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--manifest", default="")
    args = parser.parse_args()

    workloads = W.selected_workloads(args.set_name)
    dataset = W.encode_dataset(workloads)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(dataset)
    manifest_path = (
        Path(args.manifest)
        if args.manifest
        else output.with_suffix(output.suffix + ".manifest.json")
    )
    manifest = build_manifest(workloads, dataset, args.set_name)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"wrote {output} ({len(dataset)} bytes, {len(workloads)} workloads); "
        f"manifest {manifest_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
