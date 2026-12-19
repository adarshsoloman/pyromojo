#!/usr/bin/env python3
"""Run the CSV benchmark suite against CPython 3.12.3 and Mojo 1.2.0.

Pipeline:
1. Generate the deterministic workload dataset with exact CPython 3.12.3
   (unless an existing dataset is reused).
2. Validate every workload's exact canonical output bytes by running both
   drivers in ``--validate`` mode and comparing the binary streams byte-for-byte.
3. Build the Mojo timing driver and run both timing drivers ``--runs`` times
   on the same dataset.
4. Compute identical statistics for both implementations and write a JSON
   result document (default ``results/baseline.json``).

Drivers self-time each operation; process startup, dataset transfer, dataset
parsing, input preparation, and validation I/O are outside timed samples.
"""

from __future__ import annotations

import argparse
import contextlib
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
BENCH = ROOT / "libraries/csv/benchmarks"
SCRIPTS = BENCH / "scripts"
MOJO_INCLUDE = ROOT / "libraries/csv/mojo"
DATASET = BENCH / "datasets/workloads.bin"
DEFAULT_OUTPUT = BENCH / "results/baseline.json"
MOJO_DRIVER = BENCH / "mojo/benchmark_csv.mojo"
PYTHON_DRIVER = BENCH / "python/benchmark_csv.py"
GENERATE_DATASET = SCRIPTS / "generate_dataset.py"

sys.path.insert(0, str(SCRIPTS))

import workloads as W  # noqa: E402

VALIDATION_MAGIC = b"PMC5VAL1"


def find_mojo() -> Path:
    candidates = [
        ROOT / ".pixi/envs/default/bin/mojo",
        os.environ.get("MOJO"),
        shutil.which("mojo"),
    ]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if not path.is_file():
            continue
        probe = subprocess.run([str(path), "--version"], capture_output=True, text=True, timeout=30)
        version = (probe.stdout + probe.stderr).strip()
        if probe.returncode == 0 and version == "Mojo 1.2.0 (2016d0cd)":
            return path
    raise SystemExit("pinned Mojo 1.2.0 (2016d0cd) not found")


def find_oracle() -> Path:
    candidates = [
        Path("/usr/bin/python3.12"),
        Path(os.environ.get("PYROMOJO_CSV_ORACLE", "/nonexistent")),
    ]
    for path in candidates:
        if not path.is_file():
            continue
        probe = subprocess.run(
            [
                str(path),
                "-c",
                "import sys; print('.'.join(map(str, sys.version_info[:3])))",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if probe.returncode == 0 and probe.stdout.strip() == "3.12.3":
            return path
    raise SystemExit("exact CPython 3.12.3 not found at /usr/bin/python3.12 or PYROMOJO_CSV_ORACLE")


def build_env(mojo: Path) -> dict[str, str]:
    env = os.environ.copy()
    if "MODULAR_HOME" not in env:
        candidate = Path(mojo).resolve().parents[1] / "share/max"
        if candidate.exists():
            env["MODULAR_HOME"] = str(candidate)
    return env


def build_binary(mojo: Path, source: Path, output: Path, env: dict[str, str]) -> None:
    command = [
        str(mojo),
        "build",
        str(source),
        "-I",
        str(MOJO_INCLUDE),
        "-o",
        str(output),
    ]
    result = subprocess.run(
        command, capture_output=True, text=True, env=env, cwd=ROOT, timeout=1200
    )
    if result.returncode != 0:
        raise SystemExit(
            f"failed to build {source}:\n{result.stdout[-4000:]}\n{result.stderr[-4000:]}"
        )


def parse_driver(text: str, expected_impl: str) -> tuple[str, str, dict[str, dict]]:
    implementation = ""
    version = ""
    ended = False
    results: dict[str, dict] = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "IMPL" and len(parts) == 2:
            implementation = parts[1]
        elif parts[0] == "VERSION" and len(parts) == 2:
            version = parts[1]
        elif parts[0] == "END":
            ended = True
        elif parts[0] == "WORKLOAD" and len(parts) >= 4:
            identifier = parts[1]
            checksum = int(parts[2])
            count = int(parts[3])
            samples = [int(value) for value in parts[4 : 4 + count]]
            if len(samples) != count:
                raise SystemExit(f"truncated driver samples for {identifier}")
            if identifier in results:
                raise SystemExit(f"duplicate driver workload result {identifier}")
            results[identifier] = {"checksum": checksum, "samples": samples}
    if not ended:
        raise SystemExit("driver output missing END marker")
    if implementation != expected_impl:
        raise SystemExit(f"expected {expected_impl} driver, got {implementation!r} ({version})")
    return implementation, version, results


def _compare_files(path_a: Path, path_b: Path, chunk: int = 1 << 20) -> int | None:
    offset = 0
    with path_a.open("rb") as a, path_b.open("rb") as b:
        while True:
            left = a.read(chunk)
            right = b.read(chunk)
            if left != right:
                for index in range(min(len(left), len(right))):
                    if left[index] != right[index]:
                        return offset + index
                return offset + min(len(left), len(right))
            if not left:
                return None
            offset += len(left)


def _validation_header(path: Path, workload_count: int) -> None:
    with path.open("rb") as stream:
        header = stream.read(12)
    if len(header) != 12 or header[:8] != VALIDATION_MAGIC:
        raise SystemExit(f"validation stream {path} has bad header")
    count = int.from_bytes(header[8:12], "big")
    if count != workload_count:
        raise SystemExit(
            f"validation stream {path} reports {count} workloads, expected {workload_count}"
        )


def _validation_lengths(path: Path, workloads: list[W.Workload]) -> dict[str, int]:
    """Read per-workload canonical result byte lengths from validation stream."""
    lengths: dict[str, int] = {}
    with path.open("rb") as stream:
        header = stream.read(12)
        if len(header) != 12 or header[:8] != VALIDATION_MAGIC:
            raise SystemExit(f"validation stream {path} has bad header")
        count = int.from_bytes(header[8:12], "big")
        if count != len(workloads):
            raise SystemExit(f"validation stream {path}: count mismatch")
        for workload in workloads:
            id_len_raw = stream.read(4)
            if len(id_len_raw) != 4:
                raise SystemExit(f"validation stream {path}: truncated id length")
            id_len = int.from_bytes(id_len_raw, "big")
            identifier = stream.read(id_len).decode("utf-8")
            if identifier != workload.id:
                raise SystemExit(
                    f"validation stream {path}: expected {workload.id}, got {identifier}"
                )
            length_raw = stream.read(4)
            if len(length_raw) != 4:
                raise SystemExit(f"validation stream {path}: truncated result length")
            result_len = int.from_bytes(length_raw, "big")
            remaining = result_len
            while remaining:
                chunk = stream.read(min(1 << 20, remaining))
                if not chunk:
                    raise SystemExit(f"validation stream {path}: truncated result")
                remaining -= len(chunk)
            lengths[identifier] = result_len
        if stream.read(1):
            raise SystemExit(f"validation stream {path}: trailing bytes")
    return lengths


def validate(
    workloads: list[W.Workload],
    dataset: Path,
    binary: Path,
    oracle: Path,
    env: dict[str, str],
    timeout: int,
    temp_dir: Path,
) -> tuple[dict[str, int], int]:
    mojo_output = temp_dir / "mojo_validation.bin"
    python_output = temp_dir / "python_validation.bin"
    print(
        f"correctness gate: validating {len(workloads)} workloads against CPython 3.12.3",
        flush=True,
    )
    with dataset.open("rb") as ds, mojo_output.open("wb") as out:
        result = subprocess.run(
            [str(binary), "--validate"],
            stdin=ds,
            stdout=out,
            stderr=subprocess.PIPE,
            env=env,
            timeout=timeout,
        )
    if result.returncode != 0:
        raise SystemExit(
            f"Mojo validation failed ({result.returncode}):\n"
            f"{result.stderr.decode(errors='replace')[-4000:]}"
        )
    with python_output.open("wb") as out:
        result = subprocess.run(
            [str(oracle), str(PYTHON_DRIVER), str(dataset), "--validate"],
            stdout=out,
            stderr=subprocess.PIPE,
            env=env,
            timeout=timeout,
        )
    if result.returncode != 0:
        raise SystemExit(
            f"CPython validation failed ({result.returncode}):\n"
            f"{result.stderr.decode(errors='replace')[-4000:]}"
        )
    _validation_header(mojo_output, len(workloads))
    _validation_header(python_output, len(workloads))
    mismatch = _compare_files(mojo_output, python_output)
    if mismatch is not None:
        raise SystemExit(
            f"correctness gate failed: validation streams differ at byte offset {mismatch}"
        )
    lengths = _validation_lengths(python_output, workloads)
    stream_bytes = python_output.stat().st_size
    print(
        f"correctness validation passed: {len(workloads)} workloads, "
        f"exact byte match ({stream_bytes} bytes)",
        flush=True,
    )
    return lengths, stream_bytes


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
    runs: list[tuple[str, str, dict[str, dict]]],
    identifiers: set[str],
    expected_impl: str,
    samples_by_id: dict[str, int],
) -> tuple[dict[str, dict], str]:
    merged: dict[str, dict] = {}
    version = ""
    for implementation, run_version, results in runs:
        if implementation != expected_impl:
            raise SystemExit(f"expected {expected_impl} driver, got {implementation!r}")
        version = run_version
        if set(results) != identifiers:
            missing = sorted(identifiers - set(results))
            extra = sorted(set(results) - identifiers)
            raise SystemExit(
                f"{expected_impl} driver workload mismatch: missing={missing[:5]} extra={extra[:5]}"
            )
        for identifier in identifiers:
            entry = results[identifier]
            expected_samples = samples_by_id[identifier]
            if len(entry["samples"]) != expected_samples:
                raise SystemExit(
                    f"{identifier}: expected {expected_samples} samples per run, "
                    f"got {len(entry['samples'])}"
                )
            if identifier not in merged:
                merged[identifier] = {
                    "checksum": entry["checksum"],
                    "samples": list(entry["samples"]),
                }
                continue
            if merged[identifier]["checksum"] != entry["checksum"]:
                raise SystemExit(f"timing guard checksum changed between runs for {identifier}")
            merged[identifier]["samples"].extend(entry["samples"])
    return merged, version


def _git(args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            cwd=ROOT,
            timeout=30,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except OSError:
        pass
    return "unknown"


def environment(mojo: Path, mojo_version: str, oracle: Path) -> dict:
    cpu = ""
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        cpu = platform.processor()
    memory_kib = 0
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal"):
                memory_kib = int(line.split()[1])
                break
    except OSError:
        pass
    governor = "unknown"
    with contextlib.suppress(OSError):
        governor = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").read_text().strip()
    python_version = subprocess.run(
        [
            str(oracle),
            "-c",
            "import sys; print('Python ' + sys.version.split()[0])",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    ).stdout.strip()
    loadavg = ""
    with contextlib.suppress(OSError):
        loadavg = Path("/proc/loadavg").read_text().strip()
    return {
        "cpu": cpu,
        "logical_cores": os.cpu_count(),
        "memory_total_kib": memory_kib,
        "os": platform.platform(),
        "kernel": platform.release(),
        "cpu_governor": governor,
        "loadavg_at_measurement": loadavg,
        "mojo_path": str(mojo),
        "mojo_version": mojo_version,
        "mojo_optimization": "mojo build default, no extra flags",
        "cpython_path": str(oracle),
        "cpython_version": python_version,
        "driver_python_version": sys.version.split()[0],
        "pixi": "unavailable in the benchmark shell; no solve/install performed",
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--filter", default="", help="only run workload ids containing this text")
    parser.add_argument("--regenerate-dataset", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--label", default="baseline")
    parser.add_argument(
        "--skip-validation", action="store_true", help="debug only; never for reported results"
    )
    args = parser.parse_args()
    if args.runs < 1:
        raise SystemExit("--runs must be at least 1")
    if args.output.exists() and not args.overwrite:
        raise SystemExit(
            f"output exists (use --overwrite only for an intentional new run): {args.output}"
        )

    mojo = find_mojo()
    env = build_env(mojo)
    oracle = find_oracle()
    mojo_version = subprocess.run(
        [str(mojo), "--version"], capture_output=True, text=True, env=env, timeout=30
    )
    mojo_version_text = (mojo_version.stdout + mojo_version.stderr).strip()

    if args.regenerate_dataset or not DATASET.exists():
        print("generating deterministic dataset with CPython 3.12.3", flush=True)
        result = subprocess.run(
            [str(oracle), str(GENERATE_DATASET), str(DATASET)],
            capture_output=True,
            text=True,
            timeout=args.timeout,
        )
        if result.returncode != 0:
            raise SystemExit(
                f"dataset generation failed ({result.returncode}):\n{result.stderr[-4000:]}"
            )
        print(result.stdout.strip(), flush=True)
    else:
        print(f"reusing dataset {DATASET}", flush=True)

    with tempfile.TemporaryDirectory(prefix="pyromojo-csv-bench-") as temp_name:
        temp_dir = Path(temp_name)
        binary = temp_dir / "benchmark_csv"
        build_binary(mojo, MOJO_DRIVER, binary, env)

        workloads = W.read_dataset(DATASET)
        if args.filter:
            workloads = [
                workload
                for workload in workloads
                if args.filter in workload.id or args.filter in workload.profile
            ]
            if not workloads:
                raise SystemExit(f"no workloads matched filter {args.filter!r}")
            dataset = temp_dir / "filtered.bin"
            W.write_dataset(workloads, dataset)
            print(
                f"filtered dataset: {len(workloads)} workloads -> {dataset}",
                flush=True,
            )
        else:
            dataset = DATASET
            print(
                f"dataset: {len(workloads)} workloads, {DATASET.stat().st_size} bytes",
                flush=True,
            )

        output_lengths: dict[str, int] = {}
        validation_bytes = 0
        if not args.skip_validation:
            output_lengths, validation_bytes = validate(
                workloads, dataset, binary, oracle, env, args.timeout, temp_dir
            )
        else:
            output_lengths = {workload.id: 0 for workload in workloads}
            print("WARNING: --skip-validation used; results are not reportable", flush=True)

        started = time.time()
        mojo_runs: list[tuple[str, str, dict[str, dict]]] = []
        python_runs: list[tuple[str, str, dict[str, dict]]] = []
        for run_index in range(args.runs):
            print(f"run {run_index + 1}/{args.runs}: Mojo driver", flush=True)
            with dataset.open("rb") as ds:
                mojo_run = subprocess.run(
                    [str(binary)],
                    stdin=ds,
                    capture_output=True,
                    timeout=args.timeout,
                    env=env,
                )
            if mojo_run.returncode != 0:
                raise SystemExit(
                    f"Mojo benchmark failed ({mojo_run.returncode}):\n"
                    f"{mojo_run.stderr.decode(errors='replace')[-4000:]}"
                )
            mojo_runs.append(parse_driver(mojo_run.stdout.decode("utf-8"), "mojo"))
            print(f"run {run_index + 1}/{args.runs}: CPython driver", flush=True)
            python_run = subprocess.run(
                [str(oracle), str(PYTHON_DRIVER), str(dataset)],
                capture_output=True,
                text=True,
                timeout=args.timeout,
                env=env,
            )
            if python_run.returncode != 0:
                raise SystemExit(
                    f"CPython benchmark failed ({python_run.returncode}):\n"
                    f"{python_run.stderr[-4000:]}"
                )
            python_runs.append(parse_driver(python_run.stdout, "python"))
        elapsed = time.time() - started

        identifiers = {workload.id for workload in workloads}
        samples_by_id = {workload.id: workload.samples for workload in workloads}
        mojo_results, mojo_driver_version = merge_runs(
            mojo_runs, identifiers, "mojo", samples_by_id
        )
        python_results, python_driver_version = merge_runs(
            python_runs, identifiers, "python", samples_by_id
        )

        entries = []
        for workload in workloads:
            mojo_entry = mojo_results[workload.id]
            python_entry = python_results[workload.id]
            if workload.op == W.OP_PARSE and mojo_entry["checksum"] != python_entry["checksum"]:
                raise SystemExit(
                    f"parse timing guard mismatch for {workload.id}: "
                    f"mojo={mojo_entry['checksum']} python={python_entry['checksum']}"
                )
            mojo_stats = stats(mojo_entry["samples"])
            python_stats = stats(python_entry["samples"])
            reps = workload.reps
            mojo_per_op = mojo_stats["median_ns"] / reps
            python_per_op = python_stats["median_ns"] / reps
            input_bytes = workload.input_bytes
            output_bytes = output_lengths[workload.id]
            sec_mojo = mojo_per_op / 1e9
            sec_python = python_per_op / 1e9
            entries.append(
                {
                    "id": workload.id,
                    "profile": workload.profile,
                    "operation": workload.operation,
                    "op": workload.op,
                    "row_count": workload.row_count,
                    "seed": workload.seed,
                    "payload_bytes": workload.payload_bytes,
                    "input_bytes": input_bytes,
                    "output_bytes": output_bytes,
                    "expansion_ratio": output_bytes / input_bytes if input_bytes else 0.0,
                    "reps": reps,
                    "warmups_per_run": workload.warmups,
                    "samples_per_run": workload.samples,
                    "samples_total": len(mojo_entry["samples"]),
                    "dialect": {
                        "delimiter": workload.dialect.delimiter,
                        "quotechar": workload.dialect.quotechar,
                        "has_quotechar": workload.dialect.has_quotechar,
                        "escapechar": workload.dialect.escapechar,
                        "has_escapechar": workload.dialect.has_escapechar,
                        "doublequote": workload.dialect.doublequote,
                        "skipinitialspace": workload.dialect.skipinitialspace,
                        "lineterminator": workload.dialect.lineterminator,
                        "quoting": workload.dialect.quoting,
                        "strict": workload.dialect.strict,
                        "field_size_limit": workload.dialect.field_size_limit,
                    },
                    "options": workload.dialect.options(),
                    "python": python_stats,
                    "mojo": mojo_stats,
                    "per_op_ns": {"python": python_per_op, "mojo": mojo_per_op},
                    "speedup": python_per_op / mojo_per_op if mojo_per_op else None,
                    "rows_per_s": {
                        "python": workload.row_count / sec_python if sec_python else 0.0,
                        "mojo": workload.row_count / sec_mojo if sec_mojo else 0.0,
                    },
                    "throughput_mib_s": {
                        "python": (input_bytes / 1048576.0) / sec_python if sec_python else 0.0,
                        "mojo": (input_bytes / 1048576.0) / sec_mojo if sec_mojo else 0.0,
                    },
                    "output_mib_s": {
                        "python": (output_bytes / 1048576.0) / sec_python if sec_python else 0.0,
                        "mojo": (output_bytes / 1048576.0) / sec_mojo if sec_mojo else 0.0,
                    },
                    "timing_checksums": {
                        "python": python_entry["checksum"],
                        "mojo": mojo_entry["checksum"],
                    },
                    "correctness": "exact",
                }
            )

        document = {
            "meta": {
                "report_version": 1,
                "label": args.label,
                "dataset": str(DATASET.relative_to(ROOT)),
                "dataset_filter": args.filter,
                "workloads": len(workloads),
                "runs": args.runs,
                "samples": "per-workload samples_per_run pooled across runs",
                "warmups": "per-workload warmups_per_run",
                "driver_seconds": round(elapsed, 3),
                "validation_stream_bytes": validation_bytes,
                "cpython_driver": python_driver_version,
                "mojo_driver": mojo_driver_version,
                "dataset_oracle": "CPython 3.12.3 generate_dataset.py",
                "correctness_gate": (
                    "exact byte-for-byte validation stream comparison of every "
                    "workload against CPython 3.12.3 before timing; per-impl "
                    "timing guard checksums verified stable across runs"
                ),
                "throughput_definition": (
                    "throughput_mib_s uses semantic input bytes (UTF-8 CSV text "
                    "for parse; UTF-8 field content bytes for write); "
                    "output_mib_s uses validation canonical output bytes "
                    "(serialized rows for parse; exact UTF-8 output for write)"
                ),
                "timing_guard_definition": (
                    "parse: shared structural shape guard (row/field counts); "
                    "write: output length in implementation's native count units "
                    "(Mojo UTF-8 bytes, CPython code points); exact content is "
                    "guaranteed by validation, not by the timing guard"
                ),
                "git_revision": _git(["rev-parse", "HEAD"]),
                "git_status_short": _git(["status", "--short"]),
            },
            "environment": environment(mojo, mojo_version_text, oracle),
            "workloads": entries,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(document, indent=2) + "\n")
        print(
            f"wrote {args.output} ({len(entries)} workloads) in {elapsed:.1f}s",
            flush=True,
        )
        by_op: dict[str, list[float]] = {}
        for entry in entries:
            by_op.setdefault(entry["operation"], []).append(entry["speedup"])
        for op in sorted(by_op):
            values = sorted(by_op[op])
            median = values[len(values) // 2]
            faster = sum(1 for value in values if value > 1.0)
            print(
                f"  {op:10s} median speedup={median:.2f}x "
                f"faster={faster}/{len(values)} (CPython/Mojo, >1 = Mojo faster)",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
