#!/usr/bin/env python3
"""Validate a mojo_re benchmark result JSON document."""

from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path
from typing import Any

REQUIRED_ENV = {
    "os",
    "kernel",
    "architecture",
    "cpu_model",
    "physical_cores",
    "logical_cores",
    "total_ram_bytes",
    "available_ram_bytes_at_start",
    "mojo_version",
    "cpython_version",
    "driver_python_version",
    "benchmark_runner_version",
}


def _approx(left: float, right: float, rel: float = 1e-9, abs_tol: float = 1e-6) -> bool:
    return math.isclose(left, right, rel_tol=rel, abs_tol=abs_tol)


def _check_stats(
    identifier: str,
    impl: str,
    stats: dict[str, Any],
    meta: dict[str, Any],
    runs: int,
) -> list[str]:
    problems: list[str] = []
    expected_samples = int(meta["samples"]) * runs
    samples = stats.get("samples_ns")
    per_run = stats.get("per_run_samples_ns")
    if not isinstance(samples, list) or len(samples) != expected_samples:
        problems.append(f"{identifier}/{impl}: expected {expected_samples} pooled samples")
        return problems
    if not isinstance(per_run, list) or len(per_run) != runs:
        problems.append(f"{identifier}/{impl}: expected {runs} per-run sample lists")
        return problems
    if any(not isinstance(run, list) or len(run) != int(meta["samples"]) for run in per_run):
        problems.append(f"{identifier}/{impl}: per-run sample count mismatch")
        return problems
    if [value for run in per_run for value in run] != samples:
        problems.append(f"{identifier}/{impl}: pooled samples differ from per-run samples")
    if any(not isinstance(value, int) or value <= 0 for value in samples):
        problems.append(f"{identifier}/{impl}: non-positive/non-integer sample")
    median = statistics.median(samples)
    mean = statistics.fmean(samples)
    stdev = statistics.stdev(samples) if len(samples) > 1 else 0.0
    if not _approx(stats.get("median_ns", -1), median, abs_tol=1e-6):
        problems.append(f"{identifier}/{impl}: median mismatch")
    if not _approx(stats.get("mean_ns", -1), mean, abs_tol=1e-6):
        problems.append(f"{identifier}/{impl}: mean mismatch")
    if not _approx(stats.get("stdev_ns", -1), stdev, abs_tol=1e-6):
        problems.append(f"{identifier}/{impl}: stdev mismatch")
    if stats.get("min_ns") != min(samples):
        problems.append(f"{identifier}/{impl}: min mismatch")
    if stats.get("max_ns") != max(samples):
        problems.append(f"{identifier}/{impl}: max mismatch")
    per_run_medians = [statistics.median(run) for run in per_run]
    if stats.get("per_run_median_ns") != per_run_medians:
        problems.append(f"{identifier}/{impl}: per-run median mismatch")
    reps = int(meta["reps"])
    if reps > 0:
        latency = stats.get("median_latency_ns_per_operation")
        if latency is None or not _approx(latency, median / reps, abs_tol=1e-9):
            problems.append(f"{identifier}/{impl}: latency mismatch")
        ops_per_second = stats.get("operations_per_second")
        if ops_per_second is None or not _approx(
            ops_per_second, reps * 1_000_000_000.0 / median, rel=1e-9, abs_tol=1e-6
        ):
            problems.append(f"{identifier}/{impl}: ops/sec mismatch")
    for key in (
        "min_ns",
        "median_ns",
        "max_ns",
        "mean_ns",
        "stdev_ns",
        "coefficient_of_variation",
    ):
        value = stats.get(key)
        if value is not None and not math.isfinite(value):
            problems.append(f"{identifier}/{impl}: non-finite {key}")
    return problems


def validate_document(document: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
    problems: list[str] = []
    if document.get("format") != "pyromojo-re-bench-v1":
        problems.append("unexpected format")
    environment = document.get("environment")
    if not isinstance(environment, dict):
        problems.append("missing environment")
    else:
        missing = REQUIRED_ENV - set(environment)
        if missing:
            problems.append(f"environment missing keys: {sorted(missing)}")
        if environment.get("mojo_version") != "Mojo 1.2.0 (2016d0cd)":
            problems.append("unexpected Mojo version")
        if environment.get("cpython_version") != "3.12.3":
            problems.append("unexpected CPython version")
    dataset = document.get("dataset")
    if not isinstance(dataset, dict):
        problems.append("missing dataset block")
        return problems, {}
    validation = dataset.get("validation", {})
    if validation.get("matched") is not True:
        problems.append("validation was not matched")
    workload_list = document.get("workloads")
    results = document.get("results")
    if not isinstance(workload_list, list) or not isinstance(results, dict):
        problems.append("missing workloads/results")
        return problems, {}
    workloads = {item["id"]: item for item in workload_list}
    if len(workloads) != len(workload_list):
        problems.append("duplicate workload metadata id")
    if dataset.get("workload_count") != len(workloads):
        problems.append("dataset workload_count mismatch")
    if set(results) != set(workloads):
        problems.append("result id set does not match workload metadata")
    methodology = document.get("methodology", {})
    runs = methodology.get("process_runs")
    if not isinstance(runs, int) or runs < 1:
        problems.append("invalid process_runs")
        return problems, {}
    categories: dict[str, dict[str, int]] = {}
    max_cv = 0.0
    for identifier, meta in workloads.items():
        result = results.get(identifier)
        if result is None:
            continue
        if result.get("category") != meta.get("category"):
            problems.append(f"{identifier}: category mismatch")
        if result.get("operation") != meta.get("operation"):
            problems.append(f"{identifier}: operation mismatch")
        if result.get("correctness_validated") is not True:
            problems.append(f"{identifier}: not correctness validated")
        if not isinstance(result.get("guard_checksum"), int):
            problems.append(f"{identifier}: missing guard checksum")
        mojo = result.get("mojo", {})
        cpython = result.get("cpython", {})
        problems.extend(_check_stats(identifier, "mojo", mojo, meta, runs))
        problems.extend(_check_stats(identifier, "cpython", cpython, meta, runs))
        if mojo and cpython:
            speedup = result.get("speedup_cpython_over_mojo")
            expected = cpython["median_ns"] / mojo["median_ns"]
            if speedup is None or not _approx(speedup, expected, rel=1e-9, abs_tol=1e-9):
                problems.append(f"{identifier}: speedup mismatch")
            relative = result.get("relative")
            if expected > 1.05:
                expected_relative = "mojo_faster"
            elif expected < 0.95:
                expected_relative = "cpython_faster"
            else:
                expected_relative = "similar"
            if relative != expected_relative:
                problems.append(f"{identifier}: relative classification mismatch")
            cv = mojo.get("coefficient_of_variation")
            if isinstance(cv, (int, float)):
                max_cv = max(max_cv, float(cv))
            group = categories.setdefault(
                meta["category"], {"mojo_faster": 0, "cpython_faster": 0, "similar": 0}
            )
            group[expected_relative] += 1
    summary = {
        "workloads": len(workloads),
        "process_runs": runs,
        "categories": categories,
        "max_mojo_cv": max_cv,
        "validation_sha256": validation.get("sha256"),
    }
    return problems, summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("result", help="path to benchmark result JSON")
    args = parser.parse_args()
    path = Path(args.result)
    document = json.loads(path.read_text(encoding="utf-8"))
    problems, summary = validate_document(document)
    if problems:
        for problem in problems[:100]:
            print("PROBLEM:", problem)
        print(f"validation FAILED ({len(problems)} problems)")
        return 1
    print(
        f"validation OK: {summary['workloads']} workloads, "
        f"{summary['process_runs']} process runs, "
        f"validation sha256 {summary['validation_sha256']}, "
        f"max Mojo CV {summary['max_mojo_cv']:.3f}"
    )
    for category, counts in sorted(summary["categories"].items()):
        print(
            f"  {category}: mojo_faster={counts['mojo_faster']} "
            f"cpython_faster={counts['cpython_faster']} similar={counts['similar']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
