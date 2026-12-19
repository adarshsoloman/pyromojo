#!/usr/bin/env python3
"""Generate the deterministic CSV benchmark dataset with exact CPython 3.12.3.

Usage:

    /usr/bin/python3.12 generate_dataset.py <workloads.bin>

Both timing drivers receive identical inputs from this dataset. Parsing
inputs are produced by CPython 3.12.3's standard-library csv writer using the
same dialect configuration; benchmark correctness is gated separately by
exact output comparison before timing.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import workloads as W  # noqa: E402


def main() -> int:
    if sys.version_info[:3] != (3, 12, 3):
        print(
            f"dataset generator requires CPython 3.12.3, got {sys.version}",
            file=sys.stderr,
        )
        return 2
    if len(sys.argv) != 2:
        print("usage: generate_dataset.py <workloads.bin>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    workloads = W.build_workloads()
    W.write_dataset(workloads, path)
    total_payload = sum(workload.payload_bytes for workload in workloads)
    print(
        f"dataset: {len(workloads)} workloads, "
        f"{path.stat().st_size} bytes on disk, "
        f"{total_payload} workload payload bytes -> {path}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
