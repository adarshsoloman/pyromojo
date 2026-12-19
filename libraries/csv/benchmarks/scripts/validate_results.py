#!/usr/bin/env python3
"""Validate the structural integrity of a CSV benchmark result document.

Usage:

    /usr/bin/python3.12 validate_results.py results/baseline.json

Checks metadata, environment versions, workload uniqueness/completeness,
sample counts, statistics consistency, throughput calculations, speedup
presence, and correctness status. It does not re-time anything.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

REQUIRED_META = {
    "report_version",
    "dataset",
    "workloads",
    "runs",
    "samples",
    "warmups",
    "correctness_gate",
    "throughput_definition",
    "timing_guard_definition",
    "dataset_oracle",
    "cpython_driver",
    "mojo_driver",
    "git_revision",
}
REQUIRED_ENV = {
    "cpu",
    "logical_cores",
    "memory_total_kib",
    "os",
    "kernel",
    "mojo_version",
    "mojo_path",
    "cpython_version",
    "cpython_path",
    "pixi",
    "timestamp_utc",
}
STAT_KEYS = {
    "samples_ns",
    "count",
    "median_ns",
    "min_ns",
    "max_ns",
    "mean_ns",
    "std_ns",
    "cv",
    "q1_ns",
    "q3_ns",
    "iqr_ns",
    "iqr_over_median",
}
ENTRY_KEYS = {
    "id",
    "profile",
    "operation",
    "op",
    "row_count",
    "seed",
    "payload_bytes",
    "input_bytes",
    "output_bytes",
    "expansion_ratio",
    "reps",
    "warmups_per_run",
    "samples_per_run",
    "samples_total",
    "dialect",
    "options",
    "python",
    "mojo",
    "per_op_ns",
    "speedup",
    "rows_per_s",
    "throughput_mib_s",
    "output_mib_s",
    "timing_checksums",
    "correctness",
}


def _check_stats(label: str, stats: dict, expected_samples: int) -> list[str]:
    errors: list[str] = []
    missing = STAT_KEYS - set(stats)
    if missing:
        return [f"{label}: missing stats keys {sorted(missing)}"]
    samples = stats["samples_ns"]
    if len(samples) != expected_samples or stats["count"] != expected_samples:
        errors.append(
            f"{label}: expected {expected_samples} samples, "
            f"got {len(samples)} / count {stats['count']}"
        )
    if not samples or any(value < 0 for value in samples):
        errors.append(f"{label}: samples must be non-negative")
        return errors
    if stats["min_ns"] != min(samples) or stats["max_ns"] != max(samples):
        errors.append(f"{label}: min/max do not match samples")
    if not (stats["min_ns"] <= stats["median_ns"] <= stats["max_ns"]):
        errors.append(f"{label}: median outside min/max")
    if stats["q1_ns"] > stats["median_ns"] or stats["median_ns"] > stats["q3_ns"]:
        errors.append(f"{label}: quartiles out of order")
    if stats["iqr_ns"] < 0:
        errors.append(f"{label}: negative IQR")
    return errors


def validate(document: dict) -> list[str]:
    errors: list[str] = []
    meta = document.get("meta", {})
    environment = document.get("environment", {})
    missing_meta = REQUIRED_META - set(meta)
    if missing_meta:
        errors.append(f"meta missing keys: {sorted(missing_meta)}")
    missing_env = REQUIRED_ENV - set(environment)
    if missing_env:
        errors.append(f"environment missing keys: {sorted(missing_env)}")
    if not str(environment.get("cpython_version", "")).startswith("Python 3.12.3"):
        errors.append(f"unexpected CPython version: {environment.get('cpython_version')!r}")
    if not str(environment.get("mojo_version", "")).startswith("Mojo 1.2.0"):
        errors.append(f"unexpected Mojo version: {environment.get('mojo_version')!r}")

    entries = document.get("workloads", [])
    if not entries:
        return errors + ["no workloads present"]
    if meta.get("workloads") != len(entries):
        errors.append(f"meta.workloads={meta.get('workloads')} but {len(entries)} entries present")
    runs = int(meta.get("runs", 0))
    identifiers = [entry.get("id") for entry in entries]
    if len(set(identifiers)) != len(identifiers):
        errors.append("duplicate workload ids")
    for entry in entries:
        identifier = entry.get("id", "<missing-id>")
        missing = ENTRY_KEYS - set(entry)
        if missing:
            errors.append(f"{identifier}: missing keys {sorted(missing)}")
            continue
        if entry["operation"] not in ("parse_csv", "write_csv"):
            errors.append(f"{identifier}: unexpected operation {entry['operation']!r}")
        if entry["op"] not in (1, 2):
            errors.append(f"{identifier}: unexpected op {entry['op']!r}")
        if entry["correctness"] != "exact":
            errors.append(f"{identifier}: correctness is not 'exact'")
        expected_samples = int(entry["samples_per_run"]) * runs
        if entry["samples_total"] != expected_samples:
            errors.append(
                f"{identifier}: samples_total={entry['samples_total']} != "
                f"samples_per_run*runs={expected_samples}"
            )
        errors += _check_stats(f"{identifier} python", entry["python"], expected_samples)
        errors += _check_stats(f"{identifier} mojo", entry["mojo"], expected_samples)
        reps = entry["reps"]
        if reps <= 0:
            errors.append(f"{identifier}: reps must be positive")
            continue
        for impl in ("python", "mojo"):
            expected_op = entry[impl]["median_ns"] / reps
            actual_op = entry["per_op_ns"][impl]
            if not math.isclose(expected_op, actual_op, rel_tol=1e-9):
                errors.append(f"{identifier}: per_op_ns differs from median/reps for {impl}")
            if entry["input_bytes"] < 0 or entry["output_bytes"] < 0:
                errors.append(f"{identifier}: negative byte size")
                continue
            expected_rows = entry["row_count"] / (actual_op / 1e9) if actual_op > 0 else 0.0
            if not math.isclose(
                expected_rows, entry["rows_per_s"][impl], rel_tol=1e-9, abs_tol=1e-9
            ):
                errors.append(f"{identifier}: rows_per_s inconsistent for {impl}")
            expected_tp = (
                (entry["input_bytes"] / 1048576.0) / (actual_op / 1e9) if actual_op > 0 else 0.0
            )
            if not math.isclose(
                expected_tp, entry["throughput_mib_s"][impl], rel_tol=1e-9, abs_tol=1e-9
            ):
                errors.append(f"{identifier}: throughput_mib_s inconsistent for {impl}")
            expected_out_tp = (
                (entry["output_bytes"] / 1048576.0) / (actual_op / 1e9) if actual_op > 0 else 0.0
            )
            if not math.isclose(
                expected_out_tp, entry["output_mib_s"][impl], rel_tol=1e-9, abs_tol=1e-9
            ):
                errors.append(f"{identifier}: output_mib_s inconsistent for {impl}")
        expected_speedup = (
            entry["per_op_ns"]["python"] / entry["per_op_ns"]["mojo"]
            if entry["per_op_ns"]["mojo"]
            else None
        )
        if expected_speedup is None or not math.isclose(
            expected_speedup, entry["speedup"], rel_tol=1e-9
        ):
            errors.append(f"{identifier}: speedup inconsistent with per_op_ns")
        if not isinstance(entry["timing_checksums"], dict):
            errors.append(f"{identifier}: timing_checksums must be a dict")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    document = json.loads(args.result.read_text(encoding="utf-8"))
    errors = validate(document)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(
        f"valid: {args.result} ({len(document['workloads'])} workloads, "
        f"{document['meta']['runs']} runs)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
