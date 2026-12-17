"""Measure process-level peak RSS for one struct benchmark driver run.

Each invocation launches exactly one child process and reports that child's peak
resident set size via ``getrusage(RUSAGE_CHILDREN)``. Run it once per
implementation so the high-water mark is not polluted by other children:

    python measure_memory.py mojo --binary <built-benchmark> --dataset <bin>
    python measure_memory.py python --dataset <bin>

The CPython oracle defaults to ``/usr/bin/python3.12``. This is a
process-level figure for the full timing dataset, not a per-workload
measurement.
"""

from __future__ import annotations

import argparse
import json
import resource
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PYTHON_DRIVER = ROOT / "libraries/struct/benchmarks/python/benchmark_struct.py"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("impl", choices=["mojo", "python"])
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--oracle", type=Path, default=Path("/usr/bin/python3.12"))
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=3600)
    args = parser.parse_args()

    if args.impl == "mojo":
        if args.binary is None:
            raise SystemExit("--binary is required for the mojo implementation")
        with args.dataset.open("rb") as stream:
            result = subprocess.run(
                [str(args.binary)],
                stdin=stream,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=args.timeout,
            )
    else:
        result = subprocess.run(
            [str(args.oracle), str(PYTHON_DRIVER), str(args.dataset)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=args.timeout,
        )
    if result.returncode != 0:
        sys.stderr.write(result.stderr.decode(errors="replace"))
        return result.returncode

    peak_kib = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    print(json.dumps({"impl": args.impl, "peak_rss_kib": peak_kib}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
