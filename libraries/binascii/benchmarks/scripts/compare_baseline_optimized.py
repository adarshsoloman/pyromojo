#!/usr/bin/env python3
"""Compare binascii baseline and optimized benchmark result documents.

Usage:

    python compare_baseline_optimized.py \\
        results/baseline.json results/optimized.json \\
        --output results/optimization_comparison.json
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("optimized", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    baseline = json.loads(args.baseline.read_text())
    optimized = json.loads(args.optimized.read_text())
    if baseline["meta"]["dataset_sha256"] != optimized["meta"]["dataset_sha256"]:
        raise SystemExit("baseline and optimized datasets differ")
    if baseline["meta"]["workloads"] != optimized["meta"]["workloads"]:
        raise SystemExit("baseline and optimized workload counts differ")
    before = {entry["id"]: entry for entry in baseline["workloads"]}
    after = {entry["id"]: entry for entry in optimized["workloads"]}
    if set(before) != set(after):
        raise SystemExit("baseline and optimized workload ids differ")

    crc32_rows = []
    non_crc_ratios = []
    for identifier, entry in after.items():
        previous = before[identifier]
        ratio = entry["per_op_ns"]["mojo"] / previous["per_op_ns"]["mojo"]
        if entry["operation"] == "crc32":
            crc32_rows.append(
                {
                    "id": identifier,
                    "input_bytes": entry["input_bytes"],
                    "python_per_op_ns": entry["per_op_ns"]["python"],
                    "mojo_before_per_op_ns": previous["per_op_ns"]["mojo"],
                    "mojo_after_per_op_ns": entry["per_op_ns"]["mojo"],
                    "mojo_improvement_factor": (
                        previous["per_op_ns"]["mojo"] / entry["per_op_ns"]["mojo"]
                    ),
                    "speedup_before": previous["speedup"],
                    "speedup_after": entry["speedup"],
                    "python_latency_ns": entry["latency_ns"]["python"],
                    "mojo_latency_before_ns": previous["latency_ns"]["mojo"],
                    "mojo_latency_after_ns": entry["latency_ns"]["mojo"],
                    "mojo_latency_improvement_factor": (
                        previous["latency_ns"]["mojo"] / entry["latency_ns"]["mojo"]
                    ),
                }
            )
        else:
            non_crc_ratios.append((ratio, identifier))
    crc32_rows.sort(key=lambda row: (row["input_bytes"], row["id"]))
    ratios = [ratio for ratio, _ in non_crc_ratios]
    document = {
        "schema_version": 1,
        "baseline": str(args.baseline),
        "optimized": str(args.optimized),
        "dataset_sha256": optimized["meta"]["dataset_sha256"],
        "workloads": len(after),
        "runs": optimized["meta"]["runs"],
        "crc32": crc32_rows,
        "non_crc32_changes": {
            "workloads": len(ratios),
            "definition": "optimized Mojo batch per-op ns / baseline Mojo batch per-op ns",
            "median_ratio": statistics.median(ratios),
            "min_ratio": min(ratios),
            "max_ratio": max(ratios),
            "min_id": min(non_crc_ratios)[1],
            "max_id": max(non_crc_ratios)[1],
            "workloads_gt_10pct": sum(1 for ratio in ratios if abs(ratio - 1.0) > 0.10),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, indent=2) + "\n")
    print(
        f"wrote {args.output}: {len(crc32_rows)} CRC-32 rows, "
        f"{len(ratios)} non-CRC-32 change ratios"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
