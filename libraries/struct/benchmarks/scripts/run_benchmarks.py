"""Run the struct benchmark suite on CPython 3.12.3 and Mojo 1.2.0.

Pipeline:

1. Build the deterministic workload matrix and write the shared binary dataset.
2. Validate every workload's operation result against the exact CPython 3.12.3
   oracle using the two benchmark drivers' ``--validate`` mode.
3. Build the Mojo timing driver and run both timing drivers ``--runs`` times.
4. Pool samples, compute identical statistics for both implementations, and
   write ``results/baseline.json``.

The drivers self-time their operations with a monotonic nanosecond clock;
process startup, dataset I/O, and correctness validation are not part of any
timed sample.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BENCH = ROOT / "libraries/struct/benchmarks"
SCRIPTS = BENCH / "scripts"
MOJO_INCLUDE = ROOT / "libraries/struct/mojo"
DATASET = BENCH / "datasets/workloads.bin"
RESULTS = BENCH / "results/baseline.json"
MOJO_DRIVER = BENCH / "mojo/benchmark_struct.mojo"
PYTHON_DRIVER = BENCH / "python/benchmark_struct.py"
ORACLE = Path("/usr/bin/python3.12")

sys.path.insert(0, str(SCRIPTS))

import workloads as W  # noqa: E402

SAMPLES = 7
WARMUPS = 5


def find_mojo() -> Path:
    candidates = [
        os.environ.get("MOJO"),
        str(ROOT / ".pixi/envs/default/bin/mojo"),
        shutil.which("mojo"),
    ]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if not path.exists():
            continue
        result = subprocess.run(
            [str(path), "--version"], capture_output=True, text=True, timeout=30
        )
        version = (result.stdout + result.stderr).strip()
        if result.returncode == 0 and version.startswith("Mojo 1.2.0"):
            return path
    raise SystemExit("Mojo 1.2.0 not found; set MOJO or install the pinned toolchain")


def find_oracle() -> Path:
    if not ORACLE.exists():
        raise SystemExit(f"required CPython 3.12.3 interpreter not found at {ORACLE}")
    result = subprocess.run([str(ORACLE), "--version"], capture_output=True, text=True, timeout=30)
    version = (result.stdout + result.stderr).strip()
    if result.returncode != 0 or version != "Python 3.12.3":
        raise SystemExit(f"expected Python 3.12.3 at {ORACLE}, got {version!r}")
    return ORACLE


def build_env(mojo: Path) -> dict[str, str]:
    env = os.environ.copy()
    if "MODULAR_HOME" not in env:
        candidate = Path(mojo).resolve().parents[1] / "share/max"
        if candidate.exists():
            env["MODULAR_HOME"] = str(candidate)
    return env


def build_binary(mojo: Path, source: Path, output: Path, env: dict[str, str]) -> None:
    command = [str(mojo), "build", str(source), "-I", str(MOJO_INCLUDE), "-o", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, env=env, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(f"failed to build {source}:\n{result.stdout}\n{result.stderr}")


def parse_validate(text: str, expected_impl: str) -> tuple[str, dict[str, tuple[int, int]]]:
    implementation = ""
    version = ""
    checksums: dict[str, tuple[int, int]] = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "IMPL" and len(parts) == 2:
            implementation = parts[1]
        elif parts[0] == "VERSION" and len(parts) == 2:
            version = parts[1]
        elif parts[0] == "VALIDATE" and len(parts) == 4:
            checksums[parts[1]] = (int(parts[2]), int(parts[3]))
    if implementation != expected_impl:
        raise SystemExit(f"expected {expected_impl} driver, got {implementation!r}")
    return version, checksums


def validate(workloads: list[W.Workload], env: dict[str, str], mojo: Path) -> None:
    dataset_bytes = DATASET.read_bytes()
    with tempfile.TemporaryDirectory(prefix="pyromojo-struct-bench-") as temp_dir:
        binary = Path(temp_dir) / "benchmark_struct"
        build_binary(mojo, MOJO_DRIVER, binary, env)
        print(f"validating {len(workloads)} workloads against CPython 3.12.3", flush=True)
        mojo_run = subprocess.run(
            [str(binary), "--validate"],
            input=dataset_bytes,
            capture_output=True,
            timeout=600,
            env=env,
        )
        if mojo_run.returncode != 0:
            raise SystemExit(
                f"Mojo validation failed ({mojo_run.returncode}):\n"
                f"{mojo_run.stderr.decode(errors='replace')}"
            )
        python_run = subprocess.run(
            [str(ORACLE), str(PYTHON_DRIVER), str(DATASET), "--validate"],
            capture_output=True,
            text=True,
            timeout=600,
            env=env,
        )
        if python_run.returncode != 0:
            raise SystemExit(
                f"CPython validation failed ({python_run.returncode}):\n{python_run.stderr}"
            )
    _, mojo_checksums = parse_validate(mojo_run.stdout.decode("utf-8"), "mojo")
    python_version, python_checksums = parse_validate(python_run.stdout, "python")
    if python_version != "3.12.3":
        raise SystemExit(f"CPython driver reported version {python_version!r}")
    expected_ids = {workload.id for workload in workloads}
    for label, checksums in (("Mojo", mojo_checksums), ("CPython", python_checksums)):
        if set(checksums) != expected_ids:
            missing = sorted(expected_ids - set(checksums))
            extra = sorted(set(checksums) - expected_ids)
            raise SystemExit(
                f"{label} validation ids differ: missing={missing[:5]} extra={extra[:5]}"
            )
    mismatches = [
        identifier
        for identifier in sorted(expected_ids)
        if mojo_checksums[identifier] != python_checksums[identifier]
    ]
    if mismatches:
        details = [
            f"{identifier}: mojo={mojo_checksums[identifier]} python={python_checksums[identifier]}"
            for identifier in mismatches[:10]
        ]
        raise SystemExit("validation checksum mismatch:\n" + "\n".join(details))
    print(f"correctness validation passed ({len(workloads)} workloads)", flush=True)


def parse_driver(text: str) -> tuple[str, str, dict[str, dict]]:
    implementation = ""
    version = ""
    results: dict[str, dict] = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "IMPL" and len(parts) == 2:
            implementation = parts[1]
        elif parts[0] == "VERSION" and len(parts) == 2:
            version = parts[1]
        elif parts[0] == "WORKLOAD" and len(parts) >= 4:
            identifier = parts[1]
            guard = int(parts[2])
            count = int(parts[3])
            samples = [int(value) for value in parts[4 : 4 + count]]
            if len(samples) != count:
                raise SystemExit(f"truncated driver output for {identifier}")
            results[identifier] = {"guard": guard, "samples": samples}
    return implementation, version, results


def _quantile(ordered: list[int], fraction: float) -> float:
    if len(ordered) == 1:
        return float(ordered[0])
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def stats(samples: list[int]) -> dict:
    ordered = sorted(samples)
    count = len(ordered)
    total = float(sum(ordered))
    mean = total / count
    variance = sum((value - mean) ** 2 for value in ordered) / count
    std = variance**0.5
    middle = count // 2
    median = float(ordered[middle]) if count % 2 else (ordered[middle - 1] + ordered[middle]) / 2.0
    q1 = _quantile(ordered, 0.25)
    q3 = _quantile(ordered, 0.75)
    return {
        "samples_ns": samples,
        "count": count,
        "median_ns": median,
        "min_ns": ordered[0],
        "max_ns": ordered[-1],
        "mean_ns": mean,
        "std_ns": std,
        "cv": std / mean if mean else 0.0,
        "q1_ns": q1,
        "q3_ns": q3,
        "iqr_ns": q3 - q1,
        "iqr_over_median": (q3 - q1) / median if median else 0.0,
    }


def merge_runs(
    runs: list[tuple[str, str, dict]], identifiers: set[str], expected_impl: str
) -> tuple[dict, str]:
    merged: dict[str, dict] = {}
    version = ""
    for implementation, run_version, results in runs:
        if implementation != expected_impl:
            raise SystemExit(f"expected {expected_impl} driver, got {implementation!r}")
        version = run_version
        if set(results) != identifiers:
            raise SystemExit(f"{expected_impl} driver did not report every workload")
        for identifier in identifiers:
            entry = results[identifier]
            if identifier not in merged:
                merged[identifier] = {
                    "guard": entry["guard"],
                    "samples": list(entry["samples"]),
                }
                continue
            if merged[identifier]["guard"] != entry["guard"]:
                raise SystemExit(f"timing guard changed between runs for {identifier}")
            merged[identifier]["samples"].extend(entry["samples"])
    return merged, version


def environment(
    mojo: Path, mojo_version: str, python_version: str, python_driver_version: str
) -> dict:
    cpu = ""
    memory_kib = 0
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        cpu = platform.processor()
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal"):
                memory_kib = int(line.split()[1])
                break
    except OSError:
        memory_kib = 0
    try:
        mojo_path = str(mojo.resolve().relative_to(ROOT))
    except ValueError:
        mojo_path = str(mojo)
    return {
        "cpu": cpu,
        "logical_cores": os.cpu_count(),
        "memory_total_kib": memory_kib,
        "os": platform.platform(),
        "kernel": platform.release(),
        "machine": platform.machine(),
        "mojo_path": mojo_path,
        "mojo_version": mojo_version,
        "mojo_optimization": "mojo build default flags (no extra optimization flags)",
        "cpython_path": str(ORACLE),
        "cpython_version": python_version,
        "cpython_driver_version": python_driver_version,
        "pixi": "unavailable in the benchmark shell; no solve/install performed",
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }


def _type_label(type_code: int) -> str:
    return "mixed" if type_code == 0 else W.CODE_TYPES[type_code]


def _endian_label(endian: int) -> str:
    return "little" if endian == 0 else "big"


def _op_label(workload: W.Workload) -> str:
    if workload.category == "writer":
        return {
            W.W_SCALAR: "scalar",
            W.W_MIXED: "mixed",
            W.W_BULK: "bulk",
            W.W_ZEROS: "zeros",
            W.W_CONSTRUCT_DEFAULT: "construct-default",
            W.W_CONSTRUCT_CAP: "construct-cap",
        }.get(workload.op, f"op-{workload.op}")
    if workload.category == "reader":
        return {
            W.R_SCALAR: "scalar",
            W.R_MIXED: "mixed",
            W.R_CURSOR: "cursor",
            W.R_REMAINING: "remaining",
        }.get(workload.op, f"op-{workload.op}")
    return ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--filter", default="", help="only run workload ids containing this text")
    parser.add_argument("--skip-correctness", action="store_true")
    args = parser.parse_args()
    if args.runs < 1:
        raise SystemExit("--runs must be at least 1")

    mojo = find_mojo()
    env = build_env(mojo)
    oracle = find_oracle()
    mojo_version = subprocess.run(
        [str(mojo), "--version"], capture_output=True, text=True, env=env, timeout=30
    )
    mojo_version_text = (mojo_version.stdout + mojo_version.stderr).strip()
    python_version = subprocess.run(
        [str(oracle), "--version"], capture_output=True, text=True, timeout=30
    )
    python_version_text = (python_version.stdout + python_version.stderr).strip()
    if python_version_text != "Python 3.12.3":
        raise SystemExit(f"expected Python 3.12.3 at {oracle}, got {python_version_text!r}")

    workloads = W.build_workloads()
    if args.filter:
        workloads = [workload for workload in workloads if args.filter in workload.id]
        if not workloads:
            raise SystemExit(f"no workloads matched filter {args.filter!r}")
    DATASET.parent.mkdir(parents=True, exist_ok=True)
    W.write_dataset(workloads, DATASET)
    print(
        f"dataset: {len(workloads)} workloads, {DATASET.stat().st_size} bytes -> {DATASET}",
        flush=True,
    )

    if not args.skip_correctness:
        validate(workloads, env, mojo)

    dataset_bytes = DATASET.read_bytes()
    mojo_runs: list[tuple[str, str, dict]] = []
    python_runs: list[tuple[str, str, dict]] = []
    mojo_wall = 0.0
    python_wall = 0.0
    with tempfile.TemporaryDirectory(prefix="pyromojo-struct-bench-") as temp_dir:
        binary = Path(temp_dir) / "benchmark_struct"
        build_binary(mojo, MOJO_DRIVER, binary, env)
        for run_index in range(args.runs):
            print(f"run {run_index + 1}/{args.runs}: Mojo driver", flush=True)
            started = time.perf_counter()
            mojo_run = subprocess.run(
                [str(binary)],
                input=dataset_bytes,
                capture_output=True,
                timeout=args.timeout,
                env=env,
            )
            mojo_wall += time.perf_counter() - started
            if mojo_run.returncode != 0:
                raise SystemExit(
                    f"Mojo benchmark failed ({mojo_run.returncode}):\n"
                    f"{mojo_run.stderr.decode(errors='replace')}"
                )
            mojo_runs.append(parse_driver(mojo_run.stdout.decode("utf-8")))
            print(f"run {run_index + 1}/{args.runs}: CPython driver", flush=True)
            started = time.perf_counter()
            python_run = subprocess.run(
                [str(oracle), str(PYTHON_DRIVER), str(DATASET)],
                capture_output=True,
                text=True,
                timeout=args.timeout,
                env=env,
            )
            python_wall += time.perf_counter() - started
            if python_run.returncode != 0:
                raise SystemExit(
                    f"CPython benchmark failed ({python_run.returncode}):\n{python_run.stderr}"
                )
            python_runs.append(parse_driver(python_run.stdout))

    identifiers = {workload.id for workload in workloads}
    mojo_results, mojo_driver_version = merge_runs(mojo_runs, identifiers, "mojo")
    python_results, python_driver_version = merge_runs(python_runs, identifiers, "python")

    entries = []
    for workload in workloads:
        mojo_entry = mojo_results[workload.id]
        python_entry = python_results[workload.id]
        mojo_stats = stats(mojo_entry["samples"])
        python_stats = stats(python_entry["samples"])
        reps = workload.reps
        units, unit_name = W.units_per_call(workload)
        total_units = reps * units
        mojo_per_op = mojo_stats["median_ns"] / reps
        python_per_op = python_stats["median_ns"] / reps
        mojo_per_unit = mojo_stats["median_ns"] / total_units
        python_per_unit = python_stats["median_ns"] / total_units
        entries.append(
            {
                "id": workload.id,
                "category": workload.category,
                "group": workload.group,
                "size_label": workload.size_label,
                "op": workload.op,
                "op_name": _op_label(workload),
                "type": _type_label(workload.type_code),
                "endian": _endian_label(workload.endian),
                "format": workload.format,
                "count": workload.count,
                "reps": reps,
                "offset": workload.offset,
                "param": workload.param,
                "buffer_bytes": len(workload.buffer),
                "payload_bytes": len(workload.payload),
                "field_count": len(workload.field_types),
                "units": units,
                "unit_name": unit_name,
                "python": python_stats,
                "mojo": mojo_stats,
                "per_op_ns": {"python": python_per_op, "mojo": mojo_per_op},
                "per_unit_ns": {"python": python_per_unit, "mojo": mojo_per_unit},
                "throughput_per_sec": {
                    "python": 1e9 / python_per_unit if python_per_unit else None,
                    "mojo": 1e9 / mojo_per_unit if mojo_per_unit else None,
                },
                "speedup": python_per_op / mojo_per_op if mojo_per_op else None,
                "correctness": "validated",
            }
        )

    elapsed = mojo_wall + python_wall
    document = {
        "meta": {
            "report_version": 1,
            "dataset": str(DATASET.relative_to(ROOT)),
            "workloads": len(workloads),
            "runs": args.runs,
            "samples_per_run": SAMPLES,
            "samples": SAMPLES * args.runs,
            "warmups": WARMUPS,
            "correctness_gate": "all workloads validated against CPython 3.12.3 before timing"
            if not args.skip_correctness
            else "skipped by --skip-correctness",
            "driver_seconds": round(elapsed, 3),
            "mojo_wall_seconds": round(mojo_wall, 3),
            "python_wall_seconds": round(python_wall, 3),
            "python_driver_version": python_driver_version,
            "mojo_driver_version": mojo_driver_version,
        },
        "environment": environment(
            mojo, mojo_version_text, python_version_text, python_driver_version
        ),
        "workloads": entries,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, indent=2) + "\n")

    by_category: dict[str, list[float]] = {}
    for entry in entries:
        by_category.setdefault(entry["category"], []).append(entry["speedup"])
    print(f"wrote {args.output} ({len(entries)} workloads) in {elapsed:.1f}s", flush=True)
    print("category median speedup (CPython/Mojo, >1 = Mojo faster):", flush=True)
    for category in sorted(by_category):
        values = sorted(by_category[category])
        median = values[len(values) // 2]
        print(f"  {category:20s} {median:10.2f}x  ({len(values)} workloads)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
