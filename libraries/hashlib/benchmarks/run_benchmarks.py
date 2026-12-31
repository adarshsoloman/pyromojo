"""Run the Phase 5 hashlib benchmark suite for native Mojo and CPython 3.12.3."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import statistics
import struct
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

BENCHMARK_ROOT = Path(__file__).resolve().parent
LIBRARY_ROOT = BENCHMARK_ROOT.parent
REPO_ROOT = LIBRARY_ROOT.parent.parent

sys.path.insert(0, str(BENCHMARK_ROOT))

import workloads as W  # noqa: E402
from analyze_results import summarize  # noqa: E402

RESULTS_DIR = BENCHMARK_ROOT / "results"
MOJO_EXECUTABLE = REPO_ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = REPO_ROOT / ".pixi/envs/default/share/max"
CPYTHON_ORACLE = Path("/usr/bin/python3.12")
PYTHON_DRIVER = BENCHMARK_ROOT / "python/benchmark_cpython.py"
MOJO_SOURCE = BENCHMARK_ROOT / "mojo/benchmark_hashlib.mojo"
MOJO_PACKAGE_DIR = LIBRARY_ROOT / "mojo"
PYTHON_DRIVER_PYTHON = REPO_ROOT / ".venv/bin/python"
RUFF_EXECUTABLE = REPO_ROOT / ".venv/bin/ruff"

PINNED_MOJO_VERSION = "1.2.0"
PINNED_MOJO_BUILD = "2016d0cd"
PINNED_CPYTHON = "3.12.3"
VALIDATION_MAGIC = b"PMHLV001"

INPUT_THROUGHPUT_CATEGORIES = frozenset(
    {
        "one_shot",
        "one_shot_end_to_end",
        "incremental",
        "shake_absorption",
        "shake_output",
        "blake2_config",
        "blake2_incremental",
        "repeated_fresh",
    }
)


def _run(
    cmd: list[str],
    *,
    input_bytes: bytes | None = None,
    env: dict[str, str] | None = None,
    timeout: float | None = None,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        cmd,
        input=input_bytes,
        capture_output=True,
        check=False,
        env=env,
        timeout=timeout,
        cwd=cwd,
    )


def _text(result: subprocess.CompletedProcess[bytes]) -> str:
    return (result.stdout + result.stderr).decode("utf-8", "replace").strip()


def _capture(
    cmd: list[str],
    *,
    input_bytes: bytes | None = None,
    env: dict[str, str] | None = None,
    timeout: float | None = None,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[bytes]:
    try:
        result = _run(
            cmd,
            input_bytes=input_bytes,
            env=env,
            timeout=timeout,
            cwd=cwd,
        )
    except OSError as error:
        raise RuntimeError(f"failed to start {cmd[0]}: {error}") from error
    if result.returncode != 0:
        raise RuntimeError(
            f"command failed ({result.returncode}): {' '.join(cmd)}\n{_text(result)}"
        )
    return result


def _label(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def _mojo_env() -> dict[str, str]:
    env = os.environ.copy()
    env["MODULAR_HOME"] = str(MODULAR_HOME)
    return env


def _read_cpu_model() -> str | None:
    text = _read_text(Path("/proc/cpuinfo")) or ""
    for line in text.splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()
    return None


def _read_memory_total_bytes() -> int | None:
    text = _read_text(Path("/proc/meminfo")) or ""
    for line in text.splitlines():
        if line.startswith("MemTotal:"):
            parts = line.split()
            if len(parts) >= 2:
                return int(parts[1]) * 1024
    return None


def _read_lscpu_fields() -> dict[str, str] | None:
    result = _run(["lscpu", "-J"])
    if result.returncode != 0:
        return None
    try:
        payload = json.loads(result.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    fields: dict[str, str] = {}
    for item in payload.get("lscpu", []):
        key = str(item.get("field", "")).rstrip(":")
        if key:
            fields[key] = str(item.get("data", ""))
    return fields


def _read_cpu_frequency() -> dict[str, str | None]:
    base = Path("/sys/devices/system/cpu/cpu0/cpufreq")
    return {
        "scaling_governor": _read_text(base / "scaling_governor"),
        "scaling_cur_freq_khz": _read_text(base / "scaling_cur_freq"),
        "cpuinfo_max_freq_khz": _read_text(base / "cpuinfo_max_freq"),
        "cpuinfo_min_freq_khz": _read_text(base / "cpuinfo_min_freq"),
        "note": (
            "Snapshot at benchmark start; CPU boost and frequency scaling may affect measurements."
        ),
    }


def _git_value(args: list[str]) -> str | None:
    result = _run(["git", *args], cwd=REPO_ROOT)
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", "replace").strip()


def _git_metadata() -> dict:
    status_text = _git_value(["status", "--short", "--untracked-files=all"]) or ""
    status_lines = [line for line in status_text.splitlines() if line]
    return {
        "head": _git_value(["rev-parse", "HEAD"]),
        "branch": _git_value(["rev-parse", "--abbrev-ref", "HEAD"]),
        "dirty": bool(status_lines),
        "status_entry_count": len(status_lines),
    }


def _query_cpython(script: str) -> str:
    result = _capture([str(CPYTHON_ORACLE), "-c", script])
    return result.stdout.decode("utf-8", "replace").strip()


def collect_environment() -> dict:
    """Collect environment metadata for benchmark provenance."""
    mojo_result = _capture([str(MOJO_EXECUTABLE), "--version"], env=_mojo_env())
    mojo_version_text = _text(mojo_result)

    cpython_version = _query_cpython("import sys; print(sys.version.split()[0])")
    cpython_version_full = _query_cpython("import sys; print(sys.version.replace(chr(10), ' '))")
    openssl_version = _query_cpython("import ssl; print(ssl.OPENSSL_VERSION)")
    hashlib_algorithms = json.loads(
        _query_cpython(
            "import hashlib, json; print(json.dumps({"
            "'guaranteed': sorted(hashlib.algorithms_guaranteed), "
            "'available': sorted(hashlib.algorithms_available)}))"
        )
    )

    driver_version = _capture([str(PYTHON_DRIVER_PYTHON), "--version"])
    ruff_version = (
        _capture([str(RUFF_EXECUTABLE), "--version"]) if RUFF_EXECUTABLE.exists() else None
    )

    pixi_path = shutil.which("pixi")
    return {
        "timestamp_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "hostname": platform.node(),
        "platform": platform.platform(),
        "system": platform.system(),
        "kernel_release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "cpu_model": _read_cpu_model(),
        "logical_cpus": os.cpu_count(),
        "memory_total_bytes": _read_memory_total_bytes(),
        "lscpu": _read_lscpu_fields(),
        "cpu_frequency": _read_cpu_frequency(),
        "mojo": {
            "executable": _label(MOJO_EXECUTABLE),
            "version_text": mojo_version_text,
            "build": PINNED_MOJO_BUILD,
            "modular_home": _label(MODULAR_HOME),
            "optimization_level": "3 (default mojo build)",
        },
        "cpython": {
            "executable": _label(CPYTHON_ORACLE),
            "version": cpython_version,
            "version_full": cpython_version_full,
            "openssl_version": openssl_version,
            "hashlib_algorithms": hashlib_algorithms,
            "backend_note": (
                "CPython 3.12.3 uses OpenSSL-backed _hashlib for MD5, SHA-1, "
                "SHA-2, SHA-3, and SHAKE, and built-in _blake2 for BLAKE2b/BLAKE2s."
            ),
        },
        "python_driver": {
            "executable": _label(PYTHON_DRIVER_PYTHON),
            "version": _text(driver_version),
        },
        "ruff": {
            "executable": _label(RUFF_EXECUTABLE),
            "version": _text(ruff_version) if ruff_version is not None else None,
        },
        "pixi": {
            "available": bool(pixi_path),
            "path": pixi_path,
            "note": (
                "Pixi CLI unavailable; no Pixi validation was performed." if not pixi_path else None
            ),
        },
        "git": _git_metadata(),
    }


def require_pinned_environment(environment: dict) -> None:
    """Fail fast when the pinned toolchain is not active."""
    if not MOJO_EXECUTABLE.exists():
        raise SystemExit(f"missing pinned Mojo executable: {MOJO_EXECUTABLE}")
    if not CPYTHON_ORACLE.exists():
        raise SystemExit(f"missing CPython oracle: {CPYTHON_ORACLE}")
    mojo_version = environment["mojo"]["version_text"]
    if PINNED_MOJO_VERSION not in mojo_version or PINNED_MOJO_BUILD not in mojo_version:
        raise SystemExit(
            "unexpected Mojo version: expected "
            f"{PINNED_MOJO_VERSION} ({PINNED_MOJO_BUILD}), got: {mojo_version}"
        )
    cpython_version = environment["cpython"]["version"]
    if cpython_version != PINNED_CPYTHON:
        raise SystemExit(
            f"unexpected CPython version: expected {PINNED_CPYTHON}, got: {cpython_version}"
        )


def build_mojo_binary(binary: Path) -> tuple[list[str], float]:
    binary.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(MOJO_EXECUTABLE),
        "build",
        str(MOJO_SOURCE),
        "-I",
        str(MOJO_PACKAGE_DIR),
        "-o",
        str(binary),
    ]
    start = time.perf_counter()
    _capture(command, env=_mojo_env())
    elapsed = time.perf_counter() - start
    return command, elapsed


def parse_validation(data: bytes) -> dict:
    if data[:8] != VALIDATION_MAGIC:
        raise ValueError("validation output has bad magic")
    if len(data) < 12:
        raise ValueError("validation output is truncated")
    offset = 8
    (count,) = struct.unpack_from(">I", data, offset)
    offset += 4
    frames: list[tuple[str, bytes]] = []
    for _ in range(count):
        if offset > len(data) or len(data) - offset < 4:
            raise ValueError("validation output is truncated")
        (identifier_len,) = struct.unpack_from(">I", data, offset)
        offset += 4
        if offset + identifier_len + 4 > len(data):
            raise ValueError("validation output is truncated")
        identifier = data[offset : offset + identifier_len].decode("utf-8")
        offset += identifier_len
        (digest_len,) = struct.unpack_from(">I", data, offset)
        offset += 4
        if offset + digest_len > len(data):
            raise ValueError("validation output is truncated")
        digest = data[offset : offset + digest_len]
        offset += digest_len
        frames.append((identifier, digest))
    if offset != len(data):
        raise ValueError("validation output has trailing bytes")
    return {"count": count, "frames": frames}


def run_validation(
    mojo_binary: Path, dataset_bytes: bytes, workloads: list[W.Workload]
) -> tuple[dict, dict[str, int]]:
    mojo_output = _capture([str(mojo_binary), "--validate"], input_bytes=dataset_bytes).stdout
    cpython_output = _capture(
        [str(CPYTHON_ORACLE), str(PYTHON_DRIVER), "--validate"],
        input_bytes=dataset_bytes,
    ).stdout
    mojo_parsed = parse_validation(mojo_output)
    cpython_parsed = parse_validation(cpython_output)

    expected_ids = [workload.id for workload in workloads]
    mojo_ids = [frame[0] for frame in mojo_parsed["frames"]]
    cpython_ids = [frame[0] for frame in cpython_parsed["frames"]]
    order_matches = mojo_ids == expected_ids and cpython_ids == expected_ids

    mojo_frames = dict(mojo_parsed["frames"])
    cpython_frames = dict(cpython_parsed["frames"])
    failures: list[dict] = []
    for identifier in expected_ids:
        mojo_digest = mojo_frames.get(identifier)
        cpython_digest = cpython_frames.get(identifier)
        if mojo_digest is None or cpython_digest is None:
            failures.append(
                {
                    "id": identifier,
                    "issue": "missing validation frame",
                    "mojo_present": mojo_digest is not None,
                    "cpython_present": cpython_digest is not None,
                }
            )
            continue
        if mojo_digest != cpython_digest:
            failures.append(
                {
                    "id": identifier,
                    "issue": "digest mismatch",
                    "mojo_length": len(mojo_digest),
                    "cpython_length": len(cpython_digest),
                    "mojo_prefix_hex": mojo_digest[:16].hex(),
                    "cpython_prefix_hex": cpython_digest[:16].hex(),
                }
            )

    validation = {
        "matched": mojo_output == cpython_output and not failures and order_matches,
        "workload_count": len(workloads),
        "mojo_frame_count": mojo_parsed["count"],
        "cpython_frame_count": cpython_parsed["count"],
        "order_matches": order_matches,
        "mojo_sha256": hashlib.sha256(mojo_output).hexdigest(),
        "cpython_sha256": hashlib.sha256(cpython_output).hexdigest(),
        "validation_artifact_bytes": len(mojo_output),
        "failure_count": len(failures),
        "failures": failures[:50],
    }
    expected_lengths = {identifier: len(digest) for identifier, digest in mojo_parsed["frames"]}
    return validation, expected_lengths


def parse_timing_output(stdout: bytes) -> dict:
    lines = [line for line in stdout.decode("utf-8").splitlines() if line.strip()]
    if len(lines) < 3:
        raise ValueError("timing output is too short")
    if not lines[0].startswith("IMPL ") or not lines[1].startswith("VERSION "):
        raise ValueError("timing output has invalid header")
    if lines[-1] != "END":
        raise ValueError("timing output has no END marker")

    impl = lines[0].split(" ", 1)[1]
    version = lines[1].split(" ", 1)[1]
    workloads: dict[str, dict] = {}
    for line in lines[2:-1]:
        parts = line.split(" ")
        if parts[0] != "WORKLOAD" or len(parts) < 7:
            raise ValueError(f"invalid timing line: {line[:80]}")
        identifier = parts[1]
        out_len = int(parts[2])
        checksum = int(parts[3])
        sample_count = int(parts[4])
        sample_start = 5
        sample_end = sample_start + sample_count
        if sample_end >= len(parts):
            raise ValueError(f"truncated samples for {identifier}")
        samples = [int(value) for value in parts[sample_start:sample_end]]
        latency_count = int(parts[sample_end])
        latency_start = sample_end + 1
        latency_end = latency_start + latency_count
        if latency_end != len(parts):
            raise ValueError(f"invalid latency count for {identifier}")
        latencies = [int(value) for value in parts[latency_start:latency_end]]
        if identifier in workloads:
            raise ValueError(f"duplicate workload line: {identifier}")
        workloads[identifier] = {
            "out_len": out_len,
            "checksum": checksum,
            "samples_ns": samples,
            "latencies_ns": latencies,
        }
    return {"impl": impl, "version": version, "workloads": workloads}


def _timing_out_len(workload: W.Workload, validation_length: int) -> int:
    """Timing output length for a workload; construction/copy emit no digest."""
    if workload.category in (W.CAT_CONSTRUCT_EMPTY, W.CAT_COPY):
        return 0
    return validation_length


def verify_timing(
    runs_by_impl: dict[str, list[dict]],
    workloads: list[W.Workload],
    expected_lengths: dict[str, int],
) -> dict:
    passed = 0
    failed = 0
    out_len_matches = 0
    sample_count_matches = 0
    checksum_matches = 0
    failures: list[dict] = []

    for workload in workloads:
        identifier = workload.id
        expected_length = _timing_out_len(workload, expected_lengths[identifier])
        out_len_ok = True
        counts_ok = True
        checksums: set[int] = set()
        missing = False
        for impl in ("mojo", "cpython"):
            for run in runs_by_impl[impl]:
                entry = run["parsed"]["workloads"].get(identifier)
                if entry is None:
                    missing = True
                    failures.append(
                        {
                            "id": identifier,
                            "impl": impl,
                            "run": run["run"],
                            "issue": "missing workload measurement",
                        }
                    )
                    continue
                if entry["out_len"] != expected_length:
                    out_len_ok = False
                    failures.append(
                        {
                            "id": identifier,
                            "impl": impl,
                            "run": run["run"],
                            "issue": "output length mismatch",
                            "expected": expected_length,
                            "observed": entry["out_len"],
                        }
                    )
                if len(entry["samples_ns"]) != workload.samples:
                    counts_ok = False
                    failures.append(
                        {
                            "id": identifier,
                            "impl": impl,
                            "run": run["run"],
                            "issue": "batch sample count mismatch",
                            "expected": workload.samples,
                            "observed": len(entry["samples_ns"]),
                        }
                    )
                if len(entry["latencies_ns"]) != workload.latency_samples:
                    counts_ok = False
                    failures.append(
                        {
                            "id": identifier,
                            "impl": impl,
                            "run": run["run"],
                            "issue": "latency sample count mismatch",
                            "expected": workload.latency_samples,
                            "observed": len(entry["latencies_ns"]),
                        }
                    )
                checksums.add(entry["checksum"])
        checksum_ok = len(checksums) == 1
        if len(checksums) > 1:
            failures.append(
                {
                    "id": identifier,
                    "issue": "checksum mismatch across runs/implementations",
                    "checksums": sorted(checksums),
                }
            )
        if out_len_ok:
            out_len_matches += 1
        if counts_ok:
            sample_count_matches += 1
        if checksum_ok and not missing:
            checksum_matches += 1
        if out_len_ok and counts_ok and checksum_ok and not missing:
            passed += 1
        else:
            failed += 1

    return {
        "passed": passed,
        "failed": failed,
        "out_len_matches": out_len_matches,
        "checksum_matches": checksum_matches,
        "sample_count_matches": sample_count_matches,
        "failure_count": len(failures),
        "failures": failures[:50],
    }


def _statistics(values: list[float]) -> dict | None:
    if not values:
        return None
    return {
        "count": len(values),
        "min_ns": round(min(values), 3),
        "median_ns": round(statistics.median(values), 3),
        "mean_ns": round(statistics.fmean(values), 3),
        "stdev_ns": round(statistics.pstdev(values), 3),
        "max_ns": round(max(values), 3),
    }


def _throughput_mb_s(byte_count: int | None, nanoseconds: float) -> float | None:
    if not byte_count or nanoseconds <= 0:
        return None
    return round(byte_count * 1000.0 / nanoseconds, 3)


def _implementation_entry(workload: W.Workload, runs: list[dict], category: str) -> dict:
    per_run: list[dict] = []
    batch_samples: list[int] = []
    latency_samples: list[int] = []
    checksum = 0
    for run in runs:
        measurement = run["parsed"]["workloads"][workload.id]
        per_run.append(
            {
                "run": run["run"],
                "samples_ns": measurement["samples_ns"],
                "latencies_ns": measurement["latencies_ns"],
            }
        )
        batch_samples.extend(measurement["samples_ns"])
        latency_samples.extend(measurement["latencies_ns"])
        checksum = measurement["checksum"]

    normalized_batch = [value / workload.reps for value in batch_samples]
    per_operation = normalized_batch + [float(value) for value in latency_samples]
    statistics_entry = _statistics(per_operation)
    median_per_operation_ns = (
        statistics_entry["median_ns"] if statistics_entry is not None else None
    )

    input_bytes = workload.input_size if category in INPUT_THROUGHPUT_CATEGORIES else None
    output_bytes = workload.output_length if category == "shake_output" else None
    return {
        "runs": per_run,
        "batch_statistics": _statistics([float(value) for value in batch_samples]),
        "per_operation_statistics": statistics_entry,
        "single_operation_statistics": _statistics([float(value) for value in latency_samples]),
        "median_per_operation_ns": median_per_operation_ns,
        "input_bytes_per_operation": input_bytes,
        "output_bytes_per_operation": output_bytes,
        "input_throughput_mb_s": (
            _throughput_mb_s(input_bytes, median_per_operation_ns)
            if input_bytes is not None and median_per_operation_ns is not None
            else None
        ),
        "output_throughput_mb_s": (
            _throughput_mb_s(output_bytes, median_per_operation_ns)
            if output_bytes is not None and median_per_operation_ns is not None
            else None
        ),
        "checksum": checksum,
    }


def _workload_entry(
    workload: W.Workload,
    runs_by_impl: dict[str, list[dict]],
    expected_lengths: dict[str, int],
    validation_matched: bool,
) -> dict:
    category = W.CATEGORY_NAMES[workload.category]
    expected_length = expected_lengths[workload.id]
    timing_length = _timing_out_len(workload, expected_length)
    mojo = _implementation_entry(workload, runs_by_impl["mojo"], category)
    cpython = _implementation_entry(workload, runs_by_impl["cpython"], category)

    mojo_median = mojo["median_per_operation_ns"]
    cpython_median = cpython["median_per_operation_ns"]
    speedup = (
        cpython_median / mojo_median if mojo_median and cpython_median and mojo_median > 0 else None
    )
    mojo_input = mojo["input_throughput_mb_s"]
    cpython_input = cpython["input_throughput_mb_s"]
    input_ratio = mojo_input / cpython_input if mojo_input is not None and cpython_input else None
    mojo_output = mojo["output_throughput_mb_s"]
    cpython_output = cpython["output_throughput_mb_s"]
    output_ratio = (
        mojo_output / cpython_output if mojo_output is not None and cpython_output else None
    )

    observed_checksums = {
        entry["parsed"]["workloads"][workload.id]["checksum"]
        for impl in ("mojo", "cpython")
        for entry in runs_by_impl[impl]
    }
    out_lens = {
        entry["parsed"]["workloads"][workload.id]["out_len"]
        for impl in ("mojo", "cpython")
        for entry in runs_by_impl[impl]
    }
    sample_counts_ok = all(
        len(entry["parsed"]["workloads"][workload.id]["samples_ns"]) == workload.samples
        and len(entry["parsed"]["workloads"][workload.id]["latencies_ns"])
        == workload.latency_samples
        for impl in ("mojo", "cpython")
        for entry in runs_by_impl[impl]
    )

    return {
        "id": workload.id,
        "category": category,
        "category_id": workload.category,
        "algorithm": workload.algorithm,
        "config_id": workload.config_id,
        "config_name": (
            W.BLAKE2_CONFIG_NAMES.get(workload.config_id)
            if workload.category in (W.CAT_BLAKE2_CONFIG, W.CAT_BLAKE2_INCREMENTAL)
            else None
        ),
        "input_size": workload.input_size,
        "chunk_size": workload.chunk_size,
        "output_length": workload.output_length,
        "output_size": expected_length,
        "reps": workload.reps,
        "warmups": workload.warmups,
        "samples": workload.samples,
        "latency_samples": workload.latency_samples,
        "correctness": {
            "validation_digest_matched": validation_matched,
            "out_len_matched": out_lens == {timing_length},
            "checksum_matched": len(observed_checksums) == 1,
            "sample_counts_matched": sample_counts_ok,
            "checksum": next(iter(observed_checksums)) if len(observed_checksums) == 1 else None,
        },
        "implementations": {"mojo": mojo, "cpython": cpython},
        "comparison": {
            "speedup_cpython_over_mojo": (round(speedup, 4) if speedup is not None else None),
            "input_throughput_ratio_mojo_over_cpython": (
                round(input_ratio, 4) if input_ratio is not None else None
            ),
            "output_throughput_ratio_mojo_over_cpython": (
                round(output_ratio, 4) if output_ratio is not None else None
            ),
        },
    }


def run_driver_once(
    label: str,
    command: list[str],
    dataset_bytes: bytes,
    raw_dir: Path,
    run_index: int,
    timeout: float,
) -> dict:
    start = time.perf_counter()
    result = _capture(command, input_bytes=dataset_bytes, timeout=timeout)
    wall_seconds = time.perf_counter() - start
    raw_log = raw_dir / f"{label}_run{run_index}.txt"
    raw_log.write_bytes(result.stdout)
    parsed = parse_timing_output(result.stdout)
    return {
        "run": run_index,
        "wall_seconds": round(wall_seconds, 3),
        "raw_log": _label(raw_log),
        "parsed": parsed,
    }


def run_benchmarks(args: argparse.Namespace) -> int:
    all_workloads = W.make_workloads()
    try:
        workloads = W.filter_workloads(all_workloads, args.only)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if args.list:
        for workload in workloads:
            print(workload.id)
        return 0

    out_dir: Path = args.out_dir
    raw_dir = out_dir / "raw"
    binary = out_dir / "bin" / "benchmark_hashlib"
    dataset_path = out_dir / "workloads.bin"
    raw_results_path = out_dir / "raw_results.json"
    summary_path = out_dir / "summary.json"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)

    environment = collect_environment()
    require_pinned_environment(environment)

    W.write_dataset(dataset_path, workloads)
    dataset_bytes = dataset_path.read_bytes()

    build_command: list[str] | None = None
    build_seconds: float | None = None
    if args.skip_build and binary.exists():
        pass
    else:
        print(
            f"building native benchmark executable for {len(workloads)} workloads...",
            flush=True,
        )
        build_command, build_seconds = build_mojo_binary(binary)
        print(f"build complete in {build_seconds:.2f}s", flush=True)

    print("running exact-byte digest validation...", flush=True)
    validation, expected_lengths = run_validation(binary, dataset_bytes, workloads)
    print(
        f"validation: matched={validation['matched']} "
        f"workloads={validation['workload_count']} "
        f"failures={validation['failure_count']}",
        flush=True,
    )
    if not validation["matched"]:
        raw = {
            "schema": "pyromojo-hashlib-benchmark-raw-v1",
            "generated_utc": environment["timestamp_utc"],
            "status": "validation_failed",
            "environment": environment,
            "configuration": {
                "runs": args.runs,
                "workload_count": len(workloads),
                "dataset_path": _label(dataset_path),
                "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
            },
            "validation": validation,
        }
        raw_results_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {raw_results_path}", file=sys.stderr)
        return 2

    if args.validate_only:
        print("validation-only run complete")
        return 0

    runs_by_impl: dict[str, list[dict]] = {"mojo": [], "cpython": []}
    command_by_impl = {
        "mojo": [str(binary)],
        "cpython": [str(CPYTHON_ORACLE), str(PYTHON_DRIVER)],
    }
    for run_index in range(1, args.runs + 1):
        for impl in ("mojo", "cpython"):
            print(
                f"timing {impl} run {run_index}/{args.runs}...",
                flush=True,
            )
            runs_by_impl[impl].append(
                run_driver_once(
                    impl,
                    command_by_impl[impl],
                    dataset_bytes,
                    raw_dir,
                    run_index,
                    args.timeout,
                )
            )

    verification = verify_timing(runs_by_impl, workloads, expected_lengths)
    print(
        f"verification: passed={verification['passed']} "
        f"failed={verification['failed']} "
        f"failures={verification['failure_count']}",
        flush=True,
    )

    entries = [
        _workload_entry(
            workload,
            runs_by_impl,
            expected_lengths,
            validation["matched"],
        )
        for workload in workloads
    ]

    raw = {
        "schema": "pyromojo-hashlib-benchmark-raw-v1",
        "generated_utc": environment["timestamp_utc"],
        "status": "ok" if verification["failed"] == 0 else "verification_failed",
        "environment": environment,
        "configuration": {
            "runs": args.runs,
            "workload_count": len(workloads),
            "dataset_path": _label(dataset_path),
            "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
            "workloads_source": _label(BENCHMARK_ROOT / "workloads.py"),
            "mojo_source": _label(MOJO_SOURCE),
            "mojo_binary": _label(binary),
            "mojo_build_command": build_command,
            "mojo_build_seconds": (round(build_seconds, 3) if build_seconds is not None else None),
            "mojo_build_note": (
                "mojo build default optimization level 3; compilation excluded "
                "from all timing measurements."
            ),
            "mojo_command": command_by_impl["mojo"],
            "cpython_driver": _label(PYTHON_DRIVER),
            "cpython_command": command_by_impl["cpython"],
            "pinned_toolchain": {
                "mojo": f"{PINNED_MOJO_VERSION} ({PINNED_MOJO_BUILD})",
                "cpython": PINNED_CPYTHON,
            },
            "statistics_convention": {
                "stdev": "population standard deviation (statistics.pstdev)",
                "per_operation": (
                    "batch samples divided by reps, combined with single-operation latency samples"
                ),
                "throughput": (
                    "decimal MB/s computed from median per-operation latency; "
                    "SHAKE output throughput uses output length"
                ),
            },
        },
        "validation": validation,
        "verification": verification,
        "runs": {
            "mojo": [
                {
                    "run": run["run"],
                    "wall_seconds": run["wall_seconds"],
                    "raw_log": run["raw_log"],
                }
                for run in runs_by_impl["mojo"]
            ],
            "cpython": [
                {
                    "run": run["run"],
                    "wall_seconds": run["wall_seconds"],
                    "raw_log": run["raw_log"],
                }
                for run in runs_by_impl["cpython"]
            ],
        },
        "workloads": entries,
    }
    raw_results_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {raw_results_path}", flush=True)

    if verification["failed"] != 0:
        print(
            f"error: {verification['failed']} workload verification failures; "
            "summary not generated",
            file=sys.stderr,
        )
        return 2

    summary = summarize(raw)
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {summary_path}", flush=True)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runs",
        type=int,
        default=3,
        help="number of independent timing runs per implementation (default: 3)",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=None,
        metavar="GLOB",
        help="restrict to workload ids matching this glob; may be repeated",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list selected workload ids and exit",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=RESULTS_DIR,
        help="results directory (default: %(default)s)",
    )
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="reuse an existing benchmark binary if present",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="build and validate digests without timing",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=1800.0,
        help="per-driver-run timeout in seconds (default: 1800)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.runs < 1:
        print("error: --runs must be >= 1", file=sys.stderr)
        return 1
    return run_benchmarks(args)


if __name__ == "__main__":
    raise SystemExit(main())
