"""Validate the structural integrity of a struct benchmark result document.

Usage:

    /usr/bin/python3.12 validate_results.py results/baseline.json

Checks metadata, workload uniqueness and completeness, sample counts, statistics
consistency, per-unit calculations, speedup presence, and the optional
process-level ``memory.json``. It does not re-time anything.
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
    "samples_per_run",
    "samples",
    "warmups",
    "correctness_gate",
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
    expected_samples = int(meta.get("samples", 0))
    per_run = int(meta.get("samples_per_run", 0))
    runs = int(meta.get("runs", 0))
    if per_run * runs != expected_samples:
        errors.append(f"samples mismatch: {per_run} per run × {runs} runs != {expected_samples}")
    identifiers = [entry.get("id") for entry in entries]
    if len(set(identifiers)) != len(identifiers):
        errors.append("duplicate workload ids")
    categories: dict[str, int] = {}
    for entry in entries:
        identifier = entry.get("id", "<missing-id>")
        for key in (
            "category",
            "reps",
            "units",
            "unit_name",
            "python",
            "mojo",
            "per_op_ns",
            "per_unit_ns",
            "speedup",
            "correctness",
        ):
            if key not in entry:
                errors.append(f"{identifier}: missing key {key}")
        if "python" not in entry or "mojo" not in entry:
            continue
        errors += _check_stats(f"{identifier} python", entry["python"], expected_samples)
        errors += _check_stats(f"{identifier} mojo", entry["mojo"], expected_samples)
        if entry["correctness"] != "validated":
            errors.append(f"{identifier}: correctness is not 'validated'")
        reps = entry.get("reps", 0)
        units = entry.get("units", 0)
        if reps <= 0 or units <= 0:
            errors.append(f"{identifier}: reps/units must be positive")
            continue
        for impl in ("python", "mojo"):
            expected_op = entry[impl]["median_ns"] / reps
            actual_op = entry["per_op_ns"][impl]
            if not math.isclose(expected_op, actual_op, rel_tol=1e-9):
                errors.append(f"{identifier}: per_op_ns differs from median/reps for {impl}")
            expected_unit = entry[impl]["median_ns"] / (reps * units)
            actual_unit = entry["per_unit_ns"][impl]
            if not math.isclose(expected_unit, actual_unit, rel_tol=1e-9):
                errors.append(
                    f"{identifier}: per_unit_ns differs from median/(reps*units) for {impl}"
                )
        expected_speedup = (
            entry["per_op_ns"]["python"] / entry["per_op_ns"]["mojo"]
            if entry["per_op_ns"]["mojo"]
            else None
        )
        if expected_speedup is None or not math.isclose(
            expected_speedup, entry["speedup"], rel_tol=1e-9
        ):
            errors.append(f"{identifier}: speedup inconsistent with per_op_ns")
        categories[entry["category"]] = categories.get(entry["category"], 0) + 1
    return errors, categories


def validate_memory(path: Path) -> list[str]:
    if not path.exists():
        return []
    errors: list[str] = []
    document = json.loads(path.read_text())
    runs = document.get("runs")
    if not runs:
        return [f"{path}: missing 'runs'"]
    seen = set()
    for row in runs:
        impl = row.get("impl")
        peak = row.get("peak_rss_kib")
        if impl not in {"mojo", "python"}:
            errors.append(f"{path}: unexpected impl {impl!r}")
        if not isinstance(peak, int) or peak <= 0:
            errors.append(f"{path}: invalid peak_rss_kib for {impl!r}")
        seen.add(impl)
    if seen != {"mojo", "python"}:
        errors.append(f"{path}: expected both mojo and python measurements, got {sorted(seen)}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--memory", type=Path, default=None)
    args = parser.parse_args()
    document = json.loads(args.baseline.read_text())
    errors, categories = validate(document)
    memory_path = args.memory or (args.baseline.parent / "memory.json")
    errors += validate_memory(memory_path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(
        f"ok: {len(document['workloads'])} workloads, "
        f"{len(categories)} categories, {document['meta']['samples']} samples each"
    )
    for category in sorted(categories):
        print(f"  {category:20s} {categories[category]}")
    if memory_path.exists():
        print(f"ok: memory document {memory_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
