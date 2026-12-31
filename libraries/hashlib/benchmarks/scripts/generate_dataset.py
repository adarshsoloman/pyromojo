"""Generate the deterministic hashlib benchmark workload dataset.

The dataset is a binary interchange format shared by the native Mojo driver and
the CPython 3.12.3 driver. It contains workload configuration only; input bytes
are regenerated deterministically by both drivers.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BENCHMARK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCHMARK_ROOT))

import workloads as W  # noqa: E402

DEFAULT_OUTPUT = BENCHMARK_ROOT / "results" / "workloads.bin"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="dataset output path (default: %(default)s)",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=None,
        metavar="GLOB",
        help="include only workload ids matching this glob; may be repeated",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list selected workload ids instead of writing a dataset",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    workloads = W.filter_workloads(W.make_workloads(), args.only)
    if args.list:
        for workload in workloads:
            print(workload.id)
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    W.write_dataset(args.output, workloads)
    print(f"wrote {len(workloads)} workloads to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
