"""Validate the structural integrity of a binascii benchmark result document.

Usage:

    /usr/bin/python3.12 validate_results.py results/baseline.json

Checks metadata, workload uniqueness and completeness, sample counts, statistics
consistency, throughput/latency calculations, speedup presence, and correctness
status. It does not re-time anything.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

REQUIRED_META = {
    "report_version",
    "dataset",
    "dataset_sha256",
    "workloads",
    "runs",
    "samples",
    "warmups",
    "latency",
    "correctness_gate",
    "speedup_definition",
    "throughput_definition",
}
REQUIRED_ENV = {
    "cpu",
    "logical_cores",
    "memory_total_kib",
    "memory_available_kib",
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
    "op",
    "operation",
    "family",
    "pattern",
    "flags",
    "options",
    "input_bytes",
    "payload_bytes",
    "output_bytes",
    "reps",
    "warmups_per_run",
    "samples_per_run",
    "latency_samples_per_run",
    "samples_total",
    "latency_samples_total",
    "python",
    "mojo",
    "python_latency",
    "mojo_latency",
    "per_op_ns",
    "speedup",
    "latency_ns",
    "latency_speedup",
    "ops_per_second",
    "throughput_mib_s",
    "output_mib_s",
    "correctness",
}
FAMILIES = {"hex", "base64", "uu", "quoted_printable", "checksum"}
PATTERNS = {"random", "ascii", "utf8", "nonprintable", "escaping"}


def _check_stats(label: str, stats: dict, expected_samples: int) -> list[str]:
    errors: list[str] = []
    missing = STAT_KEYS - set(stats)
    if missing:
        errors.append(f"{label}: missing stats keys {sorted(missing)}")
        return errors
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


def _throughput(byte_count: int, per_op_ns: float) -> float:
    if per_op_ns <= 0:
        return 0.0
    return (byte_count / 1048576.0) / (per_op_ns / 1e9)


def validate(document: dict) -> tuple[list[str], dict]:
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
        errors.append("no workloads present")
        return errors, {}
    if meta.get("workloads") != len(entries):
        errors.append(f"meta.workloads={meta.get('workloads')} but {len(entries)} entries present")
    runs = int(meta.get("runs", 0))
    identifiers = [entry.get("id") for entry in entries]
    if len(set(identifiers)) != len(identifiers):
        errors.append("duplicate workload ids")
    families: dict[str, int] = {}
    for entry in entries:
        identifier = entry.get("id", "<missing-id>")
        missing = ENTRY_KEYS - set(entry)
        if missing:
            errors.append(f"{identifier}: missing keys {sorted(missing)}")
            continue
        if entry["family"] not in FAMILIES:
            errors.append(f"{identifier}: unknown family {entry['family']!r}")
        if entry["pattern"] not in PATTERNS:
            errors.append(f"{identifier}: unknown pattern {entry['pattern']!r}")
        expected_batch = int(entry["samples_per_run"]) * runs
        expected_latency = int(entry["latency_samples_per_run"]) * runs
        if entry["samples_total"] != expected_batch:
            errors.append(
                f"{identifier}: samples_total={entry['samples_total']} != "
                f"samples_per_run*runs={expected_batch}"
            )
        if entry["latency_samples_total"] != expected_latency:
            errors.append(
                f"{identifier}: latency_samples_total={entry['latency_samples_total']} "
                f"!= latency_samples_per_run*runs={expected_latency}"
            )
        errors += _check_stats(f"{identifier} python", entry["python"], expected_batch)
        errors += _check_stats(f"{identifier} mojo", entry["mojo"], expected_batch)
        errors += _check_stats(
            f"{identifier} python_latency", entry["python_latency"], expected_latency
        )
        errors += _check_stats(
            f"{identifier} mojo_latency", entry["mojo_latency"], expected_latency
        )
        if entry["correctness"] != "exact":
            errors.append(f"{identifier}: correctness is not 'exact'")
        reps = entry["reps"]
        if reps <= 0:
            errors.append(f"{identifier}: reps must be positive")
            continue
        for impl in ("python", "mojo"):
            expected_op = entry[impl]["median_ns"] / reps
            actual_op = entry["per_op_ns"][impl]
            if not math.isclose(expected_op, actual_op, rel_tol=1e-9):
                errors.append(f"{identifier}: per_op_ns differs from median/reps for {impl}")
            expected_throughput = _throughput(entry["input_bytes"], actual_op)
            actual_throughput = entry["throughput_mib_s"][impl]
            if not math.isclose(expected_throughput, actual_throughput, rel_tol=1e-9, abs_tol=1e-9):
                errors.append(f"{identifier}: throughput_mib_s inconsistent for {impl}")
            expected_output = _throughput(entry["output_bytes"], actual_op)
            actual_output = entry["output_mib_s"][impl]
            if not math.isclose(expected_output, actual_output, rel_tol=1e-9, abs_tol=1e-9):
                errors.append(f"{identifier}: output_mib_s inconsistent for {impl}")
            expected_ops = 1e9 / actual_op if actual_op else 0.0
            if not math.isclose(
                entry["ops_per_second"][impl], expected_ops, rel_tol=1e-9, abs_tol=1e-9
            ):
                errors.append(f"{identifier}: ops_per_second inconsistent for {impl}")
            latency_median = entry[f"{impl}_latency"]["median_ns"]
            if not math.isclose(entry["latency_ns"][impl], latency_median, rel_tol=1e-9):
                errors.append(f"{identifier}: latency_ns inconsistent for {impl}")
        expected_speedup = (
            entry["per_op_ns"]["python"] / entry["per_op_ns"]["mojo"]
            if entry["per_op_ns"]["mojo"]
            else None
        )
        if expected_speedup is None or not math.isclose(
            expected_speedup, entry["speedup"], rel_tol=1e-9
        ):
            errors.append(f"{identifier}: speedup inconsistent with per_op_ns")
        expected_latency_speedup = (
            entry["latency_ns"]["python"] / entry["latency_ns"]["mojo"]
            if entry["latency_ns"]["mojo"]
            else None
        )
        if expected_latency_speedup is None or not math.isclose(
            expected_latency_speedup, entry["latency_speedup"], rel_tol=1e-9
        ):
            errors.append(f"{identifier}: latency_speedup inconsistent with latency_ns")
        families[entry["family"]] = families.get(entry["family"], 0) + 1
    return errors, families


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    document = json.loads(args.result.read_text())
    errors, families = validate(document)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(
        f"ok: {len(document['workloads'])} workloads, "
        f"{len(families)} families, {document['meta']['runs']} runs"
    )
    for family in sorted(families):
        print(f"  {family:16s} {families[family]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
