"""Validate the structural integrity of a base64 benchmark result document.

Usage:

    /usr/bin/python3.12 validate_results.py results/baseline.json

Checks metadata, workload uniqueness and completeness, sample counts, statistics
consistency, throughput calculations, speedup presence, and the optional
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
    "samples",
    "warmups",
    "correctness_gate",
    "throughput_definition",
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
    "codec",
    "operation",
    "op",
    "pattern",
    "flags",
    "options",
    "raw_bytes",
    "input_bytes",
    "output_bytes",
    "expansion_ratio",
    "reps",
    "warmups_per_run",
    "samples_per_run",
    "samples_total",
    "python",
    "mojo",
    "per_op_ns",
    "speedup",
    "throughput_mib_s",
    "input_mib_s",
    "output_mib_s",
    "correctness",
}
CODECS = {"base16", "base32", "base32hex", "base64", "multiline", "base85", "ascii85"}
PATTERNS = {"random", "zeros", "repeated", "sequential", "text", "spaces"}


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
    runs = int(meta.get("runs", 0))
    identifiers = [entry.get("id") for entry in entries]
    if len(set(identifiers)) != len(identifiers):
        errors.append("duplicate workload ids")
    codecs: dict[str, int] = {}
    for entry in entries:
        identifier = entry.get("id", "<missing-id>")
        missing = ENTRY_KEYS - set(entry)
        if missing:
            errors.append(f"{identifier}: missing keys {sorted(missing)}")
            continue
        if entry["codec"] not in CODECS:
            errors.append(f"{identifier}: unknown codec {entry['codec']!r}")
        if entry["pattern"] not in PATTERNS:
            errors.append(f"{identifier}: unknown pattern {entry['pattern']!r}")
        expected_samples = int(entry["samples_per_run"]) * runs
        if entry["samples_total"] != expected_samples:
            errors.append(
                f"{identifier}: samples_total={entry['samples_total']} != "
                f"samples_per_run*runs={expected_samples}"
            )
        errors += _check_stats(f"{identifier} python", entry["python"], expected_samples)
        errors += _check_stats(f"{identifier} mojo", entry["mojo"], expected_samples)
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
            expected_throughput = (
                (entry["raw_bytes"] / 1048576.0) / (actual_op / 1e9) if actual_op > 0 else 0.0
            )
            actual_throughput = entry["throughput_mib_s"][impl]
            if not math.isclose(expected_throughput, actual_throughput, rel_tol=1e-9, abs_tol=1e-9):
                errors.append(f"{identifier}: throughput_mib_s inconsistent for {impl}")
        expected_speedup = (
            entry["per_op_ns"]["python"] / entry["per_op_ns"]["mojo"]
            if entry["per_op_ns"]["mojo"]
            else None
        )
        if expected_speedup is None or not math.isclose(
            expected_speedup, entry["speedup"], rel_tol=1e-9
        ):
            errors.append(f"{identifier}: speedup inconsistent with per_op_ns")
        codecs[entry["codec"]] = codecs.get(entry["codec"], 0) + 1
    return errors, codecs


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
    errors, codecs = validate(document)
    memory_path = args.memory or (args.baseline.parent / "memory.json")
    errors += validate_memory(memory_path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(
        f"ok: {len(document['workloads'])} workloads, "
        f"{len(codecs)} codecs, {document['meta']['runs']} runs"
    )
    for codec in sorted(codecs):
        print(f"  {codec:12s} {codecs[codec]}")
    if memory_path.exists():
        print(f"ok: memory document {memory_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
