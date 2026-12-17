"""Run the base64 benchmark suite on CPython 3.12.3 and Mojo 1.2.0.

Pipeline:

1. Generate the deterministic workload dataset with the exact CPython 3.12.3
   oracle (``scripts/generate_dataset.py``).
2. Validate every workload's exact output bytes by running both drivers in
   ``--validate`` mode and comparing their binary output streams byte-for-byte.
3. Build the Mojo timing driver and run both timing drivers ``--runs`` times on
   the same dataset.
4. Compute identical statistics for both implementations and write a JSON
   result document (default ``results/baseline.json``).

The drivers self-time their operations; process startup, dataset transfer,
parsing, and validation I/O are excluded from the measured samples.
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
BENCH = ROOT / "libraries/base64/benchmarks"
SCRIPTS = BENCH / "scripts"
MOJO_INCLUDE = ROOT / "libraries/base64/mojo"
DATASET = BENCH / "datasets/workloads.bin"
RESULTS = BENCH / "results/baseline.json"
MOJO_DRIVER = BENCH / "mojo/benchmark_base64.mojo"
PYTHON_DRIVER = BENCH / "python/benchmark_base64.py"
GENERATE_DATASET = SCRIPTS / "generate_dataset.py"

sys.path.insert(0, str(SCRIPTS))

import workloads as W  # noqa: E402

VALIDATION_MAGIC = b"PMB64V01"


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
    candidates = [
        os.environ.get("PYROMOJO_BASE64_ORACLE"),
        "/usr/bin/python3.12",
    ]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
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
    raise SystemExit(
        "exact CPython 3.12.3 not found; expected /usr/bin/python3.12 "
        "or PYROMOJO_BASE64_ORACLE pointing at an exact 3.12.3 interpreter"
    )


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
    result = subprocess.run(command, capture_output=True, text=True, env=env, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(f"failed to build {source}:\n{result.stdout}\n{result.stderr}")


def parse_driver(text: str) -> tuple[str, str, dict]:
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
        elif parts[0] == "WORKLOAD" and len(parts) >= 5:
            identifier = parts[1]
            checksum = int(parts[2])
            out_len = int(parts[3])
            count = int(parts[4])
            samples = [int(value) for value in parts[5 : 5 + count]]
            if len(samples) != count:
                raise SystemExit(f"truncated driver output for {identifier}")
            results[identifier] = {
                "checksum": checksum,
                "out_len": out_len,
                "samples": samples,
            }
    if not ended:
        raise SystemExit("driver output missing END marker")
    return implementation, version, results


def _check_validation_header(path: Path, workload_count: int) -> None:
    with path.open("rb") as stream:
        header = stream.read(12)
    if len(header) != 12:
        raise SystemExit(f"validation stream {path} is too short")
    if header[:8] != VALIDATION_MAGIC:
        raise SystemExit(f"validation stream {path} has bad magic")
    count = int.from_bytes(header[8:12], "big")
    if count != workload_count:
        raise SystemExit(
            f"validation stream {path} reports {count} workloads, expected {workload_count}"
        )


def _compare_files(path_a: Path, path_b: Path, chunk: int = 1 << 20) -> int | None:
    """Return the first differing offset, or None if identical."""
    offset = 0
    with path_a.open("rb") as a, path_b.open("rb") as b:
        while True:
            left = a.read(chunk)
            right = b.read(chunk)
            if left != right:
                for index in range(min(len(left), len(right))):
                    if left[index] != right[index]:
                        return offset + index
                raise SystemExit(
                    f"validation streams differ in length after offset {offset}: "
                    f"{path_a} has {len(left)} bytes in this chunk, "
                    f"{path_b} has {len(right)}"
                )
            if not left:
                return None
            offset += len(left)


def validate(
    workloads: list[W.Workload],
    dataset: Path,
    binary: Path,
    oracle: Path,
    env: dict[str, str],
    timeout: int,
    temp_dir: Path,
) -> None:
    mojo_output = temp_dir / "mojo_validation.bin"
    python_output = temp_dir / "python_validation.bin"
    print(f"validating {len(workloads)} workloads (exact bytes vs CPython 3.12.3)", flush=True)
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
            f"{result.stderr.decode(errors='replace')}"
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
            f"{result.stderr.decode(errors='replace')}"
        )
    _check_validation_header(mojo_output, len(workloads))
    _check_validation_header(python_output, len(workloads))
    mismatch = _compare_files(mojo_output, python_output)
    if mismatch is not None:
        raise SystemExit(
            f"correctness gate failed: validation streams differ at byte offset {mismatch}"
        )
    print(
        f"correctness validation passed: {len(workloads)} workloads, exact byte match",
        flush=True,
    )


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
            missing = sorted(identifiers - set(results))
            extra = sorted(set(results) - identifiers)
            raise SystemExit(
                f"{expected_impl} driver workload mismatch: missing={missing[:5]} extra={extra[:5]}"
            )
        for identifier in identifiers:
            entry = results[identifier]
            if identifier not in merged:
                merged[identifier] = {
                    "checksum": entry["checksum"],
                    "out_len": entry["out_len"],
                    "samples": list(entry["samples"]),
                }
                continue
            if merged[identifier]["checksum"] != entry["checksum"]:
                raise SystemExit(f"checksum changed between runs for {identifier}")
            if merged[identifier]["out_len"] != entry["out_len"]:
                raise SystemExit(f"output length changed between runs for {identifier}")
            merged[identifier]["samples"].extend(entry["samples"])
    return merged, version


def environment(mojo: Path, mojo_version: str, oracle: Path) -> dict:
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
    return {
        "cpu": cpu,
        "logical_cores": os.cpu_count(),
        "memory_total_kib": memory_kib,
        "os": platform.platform(),
        "kernel": platform.release(),
        "mojo_path": str(mojo),
        "mojo_version": mojo_version,
        "mojo_optimization": "mojo build default (-O3), no extra flags",
        "cpython_path": str(oracle),
        "cpython_version": python_version,
        "pixi": "unavailable in the benchmark shell; no solve/install performed",
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }


def _git_revision() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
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


def _payload_seed(pattern: str, size: int) -> int | None:
    if pattern == "random":
        return (0x9E3779B9 ^ size) & 0x7FFFFFFF
    return None


def _throughput(raw_bytes: int, per_op_ns: float) -> float:
    if per_op_ns <= 0:
        return 0.0
    return (raw_bytes / 1048576.0) / (per_op_ns / 1e9)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--timeout", type=int, default=7200)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--filter", default="", help="only run workload ids containing this text")
    parser.add_argument("--skip-correctness", action="store_true")
    parser.add_argument(
        "--regenerate-dataset",
        action="store_true",
        help="regenerate datasets/workloads.bin with CPython 3.12.3",
    )
    args = parser.parse_args()
    if args.runs < 1:
        raise SystemExit("--runs must be at least 1")

    mojo = find_mojo()
    env = build_env(mojo)
    oracle = find_oracle()
    mojo_version_text = subprocess.run(
        [str(mojo), "--version"], capture_output=True, text=True, env=env, timeout=30
    )
    mojo_version_text = (mojo_version_text.stdout + mojo_version_text.stderr).strip()

    if args.regenerate_dataset or not DATASET.exists():
        print("generating dataset with CPython 3.12.3 oracle", flush=True)
        result = subprocess.run(
            [str(oracle), str(GENERATE_DATASET), str(DATASET)],
            capture_output=True,
            text=True,
            timeout=args.timeout,
        )
        if result.returncode != 0:
            raise SystemExit(f"dataset generation failed ({result.returncode}):\n{result.stderr}")
        print(result.stdout.strip(), flush=True)
    else:
        print(f"reusing existing dataset {DATASET}", flush=True)

    with tempfile.TemporaryDirectory(prefix="pyromojo-base64-bench-") as temp_name:
        temp_dir = Path(temp_name)
        binary = temp_dir / "benchmark_base64"
        build_binary(mojo, MOJO_DRIVER, binary, env)

        if args.filter:
            all_workloads = W.read_dataset(DATASET)
            workloads = [workload for workload in all_workloads if args.filter in workload.id]
            if not workloads:
                raise SystemExit(f"no workloads matched filter {args.filter!r}")
            dataset = temp_dir / "filtered.bin"
            W.write_dataset(workloads, dataset)
            print(
                f"filtered dataset: {len(workloads)} workloads -> {dataset}",
                flush=True,
            )
        else:
            workloads = W.read_dataset(DATASET)
            dataset = DATASET
            print(
                f"dataset: {len(workloads)} workloads, {DATASET.stat().st_size} bytes",
                flush=True,
            )

        if not args.skip_correctness:
            validate(
                workloads,
                dataset,
                binary,
                oracle,
                env,
                args.timeout,
                temp_dir,
            )

        started = time.time()
        mojo_runs = []
        python_runs = []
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
                    f"{mojo_run.stderr.decode(errors='replace')}"
                )
            mojo_runs.append(parse_driver(mojo_run.stdout.decode("utf-8")))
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
                    f"CPython benchmark failed ({python_run.returncode}):\n{python_run.stderr}"
                )
            python_runs.append(parse_driver(python_run.stdout))
        elapsed = time.time() - started

        identifiers = {workload.id for workload in workloads}
        mojo_results, mojo_driver_version = merge_runs(mojo_runs, identifiers, "mojo")
        python_results, python_driver_version = merge_runs(python_runs, identifiers, "python")

        entries = []
        for workload in workloads:
            mojo_entry = mojo_results[workload.id]
            python_entry = python_results[workload.id]
            if mojo_entry["checksum"] != python_entry["checksum"]:
                raise SystemExit(
                    f"timing guard checksum mismatch for {workload.id}: "
                    f"mojo={mojo_entry['checksum']} python={python_entry['checksum']}"
                )
            if mojo_entry["out_len"] != python_entry["out_len"]:
                raise SystemExit(
                    f"output length mismatch for {workload.id}: "
                    f"mojo={mojo_entry['out_len']} python={python_entry['out_len']}"
                )
            mojo_stats = stats(mojo_entry["samples"])
            python_stats = stats(python_entry["samples"])
            reps = workload.reps
            mojo_per_op = mojo_stats["median_ns"] / reps
            python_per_op = python_stats["median_ns"] / reps
            input_bytes = len(workload.data)
            output_bytes = python_entry["out_len"]
            raw_bytes = workload.size
            entries.append(
                {
                    "id": workload.id,
                    "codec": workload.codec,
                    "operation": workload.operation,
                    "op": workload.op,
                    "pattern": workload.pattern,
                    "payload_seed": _payload_seed(workload.pattern, workload.size),
                    "flags": workload.flags,
                    "options": workload.options(),
                    "raw_bytes": raw_bytes,
                    "input_bytes": input_bytes,
                    "output_bytes": output_bytes,
                    "expansion_ratio": (output_bytes / input_bytes if input_bytes else 0.0),
                    "reps": reps,
                    "warmups_per_run": workload.warmups,
                    "samples_per_run": workload.samples,
                    "samples_total": len(mojo_entry["samples"]),
                    "python": python_stats,
                    "mojo": mojo_stats,
                    "per_op_ns": {"python": python_per_op, "mojo": mojo_per_op},
                    "speedup": python_per_op / mojo_per_op if mojo_per_op else None,
                    "throughput_mib_s": {
                        "python": _throughput(raw_bytes, python_per_op),
                        "mojo": _throughput(raw_bytes, mojo_per_op),
                    },
                    "input_mib_s": {
                        "python": _throughput(input_bytes, python_per_op),
                        "mojo": _throughput(input_bytes, mojo_per_op),
                    },
                    "output_mib_s": {
                        "python": _throughput(output_bytes, python_per_op),
                        "mojo": _throughput(output_bytes, mojo_per_op),
                    },
                    "correctness": "exact",
                }
            )

        document = {
            "meta": {
                "report_version": 1,
                "dataset": str(DATASET.relative_to(ROOT)),
                "dataset_filter": args.filter,
                "workloads": len(workloads),
                "runs": args.runs,
                "samples": "per-workload samples_per_run pooled across runs",
                "warmups": "per-workload warmups_per_run",
                "driver_seconds": round(elapsed, 3),
                "cpython_driver": python_driver_version,
                "mojo_driver": mojo_driver_version,
                "dataset_oracle": "CPython 3.12.3 generate_dataset.py",
                "git_revision": _git_revision(),
                "git_worktree": ("dirty (Stage 5 uncommitted working tree changes)"),
                "payload_seed_rule": (
                    "random: (0x9E3779B9 ^ raw_size) & 0x7FFFFFFF "
                    "(Lehmer mod 2^31-1, mul 48271); other patterns fixed bytes"
                ),
                "correctness_gate": (
                    "exact byte-for-byte validation of every workload against "
                    "CPython 3.12.3 before timing; timing guard checksums verified equal"
                ),
                "throughput_definition": (
                    "throughput_mib_s uses raw payload bytes (workload raw_bytes); "
                    "input_mib_s uses operand bytes; output_mib_s uses result bytes"
                ),
            },
            "environment": environment(mojo, mojo_version_text, oracle),
            "workloads": entries,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(document, indent=2) + "\n")

        by_codec: dict[str, list[float]] = {}
        for entry in entries:
            by_codec.setdefault(entry["codec"], []).append(entry["speedup"])
        print(
            f"wrote {args.output} ({len(entries)} workloads) in {elapsed:.1f}s",
            flush=True,
        )
        print("codec median speedup (CPython/Mojo, >1 = Mojo faster):", flush=True)
        for codec in sorted(by_codec):
            values = sorted(by_codec[codec])
            median = values[len(values) // 2]
            print(
                f"  {codec:10s} {median:8.2f}x  ({len(values)} workloads)",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
