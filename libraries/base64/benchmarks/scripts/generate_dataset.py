#!/usr/bin/env python3
"""Generate the deterministic base64 benchmark dataset with CPython 3.12.3.

Usage:

    /usr/bin/python3.12 generate_dataset.py <workloads.bin>

Decoder inputs are produced by the exact CPython 3.12.3 standard-library
``base64`` module so both timing drivers receive byte-identical, valid inputs.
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
    print(
        f"dataset: {len(workloads)} workloads, {path.stat().st_size} bytes -> {path}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
