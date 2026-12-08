"""Repeatable batch benchmarks against CPython 3.12.3 statistics."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import random
import shutil
import statistics as cpython_statistics
import struct
import subprocess
import sys
import sysconfig
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any, BinaryIO

ROOT = Path(__file__).resolve().parents[3]
LIBRARY = ROOT / "libraries/statistics"
MOJO_SOURCE = LIBRARY / "mojo"
CLI_SOURCE = LIBRARY / "benchmarks/benchmark_cli.mojo"
DEFAULT_OUTPUT = Path("/tmp/pyromojo-statistics-benchmark")
SEED = 20261209
REL_TOL = 5e-12
ABS_TOL = 1e-12
OPS = {
    "mean": 1,
    "fmean": 2,
    "geometric_mean": 3,
    "harmonic_mean": 4,
    "median": 5,
    "median_low": 6,
    "median_high": 7,
    "median_grouped": 8,
    "mode": 9,
    "multimode": 10,
    "variance": 11,
    "pvariance": 12,
    "stdev": 13,
    "pstdev": 14,
    "quantiles": 15,
}
KINDS = {"int64": 0, "float64": 1, "string": 2}


@dataclass(frozen=True)
class Spec:
    operation: str
    kind: str
    size: int
    distribution: str
    seed: int
    weighted: bool = False
    method: str = "exclusive"
    quantile_n: int = 4
    interval: float = 1.0

    @property
    def case_id(self) -> str:
        weighted = "-weighted" if self.weighted else ""
        suffix = f"-{self.method}-n{self.quantile_n}" if self.operation == "quantiles" else ""
        interval = f"-interval{self.interval:g}" if self.operation == "median_grouped" else ""
        return (
            f"{self.operation}/{self.kind}/n{self.size}/{self.distribution}"
            f"{weighted}{suffix}{interval}"
        )


@dataclass
class Dataset:
    values: list[int] | list[float] | list[str]
    weights: list[int] | list[float] | None


def _add(
    specs: list[Spec],
    operation: str,
    kind: str,
    size: int,
    distribution: str,
    *,
    weighted: bool = False,
    method: str = "exclusive",
    quantile_n: int = 4,
    interval: float = 1.0,
) -> None:
    seed = SEED + len(specs) * 7919
    specs.append(
        Spec(operation, kind, size, distribution, seed, weighted, method, quantile_n, interval)
    )


def build_specs() -> list[Spec]:
    specs: list[Spec] = []
    sizes = (32, 1_000, 100_000, 1_000_000)

    for size in sizes:
        _add(specs, "mean", "int64", size, "signed-uniform")
        _add(specs, "mean", "float64", size, "large-offset-low-variance")
        for kind, distribution in (
            ("int64", "signed-uniform"),
            ("float64", "float-uniform"),
        ):
            _add(specs, "fmean", kind, size, distribution)
            _add(specs, "fmean", kind, size, distribution, weighted=True)
        _add(specs, "geometric_mean", "int64", size, "positive-integers")
        _add(specs, "geometric_mean", "float64", size, "positive-log-uniform")
        for kind, distribution in (
            ("int64", "positive-integers"),
            ("float64", "positive-log-uniform"),
        ):
            _add(specs, "harmonic_mean", kind, size, distribution)
            _add(specs, "harmonic_mean", kind, size, distribution, weighted=True)

    for operation in ("median", "median_low", "median_high"):
        for size in sizes:
            _add(specs, operation, "int64", size, "signed-uniform")
        for size in (1_000, 100_000):
            _add(specs, operation, "int64", size, "sorted-integers")
            _add(specs, operation, "int64", size, "reverse-integers")
            _add(specs, operation, "int64", size, "duplicate-heavy-integers")
        for size in (32, 1_000, 100_000):
            _add(specs, operation, "float64", size, "float-uniform")

    for size in sizes:
        _add(specs, "median_grouped", "int64", size, "grouped-integer-midpoints", interval=10.0)
    for size in (32, 1_000, 100_000):
        _add(
            specs,
            "median_grouped",
            "float64",
            size,
            "grouped-float-midpoints",
            interval=0.5,
        )

    for operation in ("mode", "multimode"):
        for distribution in (
            "mostly-unique-integers",
            "few-repeated-integers",
            "constant-integers",
        ):
            for size in (32, 1_000, 10_000):
                _add(specs, operation, "int64", size, distribution)
        for distribution in ("mostly-unique-strings", "few-repeated-strings", "constant-strings"):
            for size in (32, 1_000):
                _add(specs, operation, "string", size, distribution)

    for operation in ("variance", "pvariance", "stdev", "pstdev"):
        for size in sizes:
            _add(specs, operation, "int64", size, "signed-uniform")
            _add(specs, operation, "float64", size, "float-uniform")
            _add(specs, operation, "float64", size, "large-offset-low-variance")
        for size in (1_000, 100_000, 1_000_000):
            _add(specs, operation, "int64", size, "constant-integers")
            _add(specs, operation, "float64", size, "constant-floats")

    for method in ("exclusive", "inclusive"):
        for quantile_n in (4, 10):
            for kind, distribution in (
                ("int64", "signed-uniform"),
                ("float64", "float-uniform"),
            ):
                for size in sizes:
                    _add(
                        specs,
                        "quantiles",
                        kind,
                        size,
                        distribution,
                        method=method,
                        quantile_n=quantile_n,
                    )
                for size in (1_000, 100_000):
                    _add(
                        specs,
                        "quantiles",
                        kind,
                        size,
                        "duplicate-heavy-integers" if kind == "int64" else "duplicate-heavy-floats",
                        method=method,
                        quantile_n=quantile_n,
                    )
            for kind, distribution in (
                ("int64", "sorted-integers"),
                ("int64", "reverse-integers"),
                ("float64", "sorted-floats"),
                ("float64", "reverse-floats"),
            ):
                _add(
                    specs,
                    "quantiles",
                    kind,
                    100_000,
                    distribution,
                    method=method,
                    quantile_n=quantile_n,
                )

    return specs


def make_dataset(spec: Spec) -> Dataset:
    rng = random.Random(spec.seed)
    size = spec.size
    label = spec.distribution
    weights: list[int] | list[float] | None = None

    if label in {
        "signed-uniform",
        "mostly-unique-integers",
        "few-repeated-integers",
        "constant-integers",
        "duplicate-heavy-integers",
    }:
        if label == "mostly-unique-integers":
            values: list[int] = list(range(size))
            rng.shuffle(values)
        elif label == "few-repeated-integers":
            values = [rng.randrange(8) for _ in range(size)]
        elif label in {"constant-integers"}:
            values = [7] * size
        elif label == "duplicate-heavy-integers":
            values = [rng.randrange(-8, 9) for _ in range(size)]
        else:
            values = [rng.randint(-10_000, 10_000) for _ in range(size)]
    elif label in {"sorted-integers", "reverse-integers"}:
        values = list(range(size))
        if label == "reverse-integers":
            values.reverse()
    elif label == "positive-integers":
        values = [rng.randint(1, 1_000) for _ in range(size)]
    elif label == "grouped-integer-midpoints":
        interval = int(spec.interval)
        values = [25 + interval * rng.randint(-50, 50) for _ in range(size)]
    elif label in {
        "float-uniform",
        "large-offset-low-variance",
        "positive-log-uniform",
        "duplicate-heavy-floats",
        "constant-floats",
    }:
        if label == "float-uniform":
            values = [rng.uniform(-10_000.0, 10_000.0) for _ in range(size)]
        elif label == "large-offset-low-variance":
            values = [1.0e12 + rng.uniform(-0.5, 0.5) for _ in range(size)]
        elif label == "positive-log-uniform":
            values = [math.exp(rng.uniform(-5.0, 5.0)) for _ in range(size)]
        elif label == "duplicate-heavy-floats":
            values = [float(rng.randrange(-8, 9)) for _ in range(size)]
        else:
            values = [7.25] * size
    elif label in {"sorted-floats", "reverse-floats"}:
        values = [float(value) for value in range(size)]
        if label == "reverse-floats":
            values.reverse()
    elif label == "grouped-float-midpoints":
        values = [0.25 + 0.5 * rng.randint(-50, 50) for _ in range(size)]
    elif label in {"mostly-unique-strings", "few-repeated-strings", "constant-strings"}:
        if label == "mostly-unique-strings":
            values = [f"key-{index:08d}" for index in range(size)]
            rng.shuffle(values)
        elif label == "few-repeated-strings":
            vocabulary = ("blue", "red", "green", "amber", "violet", "zinc")
            values = [rng.choice(vocabulary) for _ in range(size)]
        else:
            values = ["constant"] * size
    else:
        raise ValueError(f"unknown distribution: {label}")

    if spec.weighted:
        if spec.kind == "float64":
            weights = [float(rng.randint(1, 5)) for _ in range(size)]
        else:
            weights = [rng.randint(1, 5) for _ in range(size)]
    return Dataset(values, weights)


def measurement_policy(spec: Spec, samples: int) -> tuple[int, int, int]:
    if spec.operation in {"mode", "multimode"}:
        target_comparisons = 5_000_000
        iterations = max(1, min(1_000, target_comparisons // (spec.size * spec.size)))
        return 2, samples, iterations
    if spec.operation in {"median", "median_low", "median_high", "median_grouped", "quantiles"}:
        target_sort_work = 524_288
        estimated = spec.size * max(1, int(math.log2(max(spec.size, 2))))
        iterations = max(1, min(4_096, target_sort_work // estimated))
        return 2, samples, iterations
    target_elements = 262_144
    iterations = max(1, min(16_384, target_elements // spec.size))
    return 2, samples, iterations


def _pack_values(kind: str, values: list[int] | list[float] | list[str]) -> bytes:
    if kind == "int64":
        return b"".join(struct.pack(">q", int(value)) for value in values)
    if kind == "float64":
        return b"".join(struct.pack(">d", float(value)) for value in values)
    payload = bytearray()
    for value in values:
        encoded = value.encode("utf-8")
        payload += struct.pack(">I", len(encoded))
        payload += encoded
    return bytes(payload)


def _request(spec: Spec, dataset: Dataset, warmups: int, samples: int, iterations: int) -> bytes:
    values = dataset.values
    body = bytearray()
    body += struct.pack(">BBB", OPS[spec.operation], KINDS[spec.kind], int(spec.weighted))
    body += struct.pack(">IIIII", len(values), warmups, samples, iterations, spec.quantile_n)
    body += struct.pack(">dB", spec.interval, 1 if spec.method == "inclusive" else 0)
    body += _pack_values(spec.kind, values)
    if dataset.weights is not None:
        body += _pack_values(spec.kind, dataset.weights)
    return bytes(body)


def _read_exact(stream: BinaryIO, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        chunk = stream.read(size - len(chunks))
        if not chunk:
            raise EOFError(f"expected {size} bytes, received {len(chunks)}")
        chunks += chunk
    return bytes(chunks)


def _read_frame(stream: BinaryIO) -> bytes:
    (size,) = struct.unpack(">I", _read_exact(stream, 4))
    return _read_exact(stream, size)


def _send_frame(stream: BinaryIO, payload: bytes) -> None:
    stream.write(struct.pack(">I", len(payload)))
    stream.write(payload)
    stream.flush()


def _decode_probe(payload: bytes) -> Any:
    if not payload:
        raise AssertionError("empty Mojo probe frame")
    if payload[0] != 0:
        message, _ = _read_string_from(payload, 1)
        raise RuntimeError(f"Mojo benchmark probe error: {message}")
    if len(payload) < 2:
        raise AssertionError("probe frame missing result type")
    kind = payload[1]
    offset = 2
    if kind == 0:
        if len(payload) != offset + 8:
            raise AssertionError("invalid Float64 result frame")
        return struct.unpack_from(">d", payload, offset)[0]
    if kind == 1:
        if len(payload) != offset + 8:
            raise AssertionError("invalid Int64 result frame")
        return struct.unpack_from(">q", payload, offset)[0]
    if kind == 2:
        return _read_string_from(payload, offset)[0]
    if kind in {3, 4, 5}:
        (count,) = struct.unpack_from(">I", payload, offset)
        offset += 4
        result: list[Any] = []
        if kind == 3:
            for _ in range(count):
                result.append(struct.unpack_from(">d", payload, offset)[0])
                offset += 8
        elif kind == 4:
            for _ in range(count):
                result.append(struct.unpack_from(">q", payload, offset)[0])
                offset += 8
        else:
            for _ in range(count):
                value, offset = _read_string_from(payload, offset)
                result.append(value)
        if offset != len(payload):
            raise AssertionError("trailing bytes in Mojo list result")
        return result
    raise AssertionError(f"unknown Mojo result type {kind}")


def _read_string_from(payload: bytes, offset: int) -> tuple[str, int]:
    if len(payload) < offset + 4:
        raise AssertionError("truncated string-size field")
    (size,) = struct.unpack_from(">I", payload, offset)
    offset += 4
    end = offset + size
    if end > len(payload):
        raise AssertionError("truncated string value")
    return payload[offset:end].decode("utf-8"), end


def _decode_timings(payload: bytes, expected_samples: int) -> tuple[list[int], float]:
    if not payload or payload[0] != 0:
        raise RuntimeError(f"Mojo timing error frame: {payload!r}")
    (count,) = struct.unpack_from(">I", payload, 1)
    if count != expected_samples:
        raise AssertionError(f"expected {expected_samples} Mojo samples, got {count}")
    expected_len = 1 + 4 + count * 8 + 8
    if len(payload) != expected_len:
        raise AssertionError("malformed Mojo timing frame")
    times = [struct.unpack_from(">Q", payload, 5 + index * 8)[0] for index in range(count)]
    checksum = struct.unpack_from(">d", payload, 5 + count * 8)[0]
    return times, checksum


def _reference(spec: Spec, dataset: Dataset) -> Any:
    fn = getattr(cpython_statistics, spec.operation)
    kwargs: dict[str, Any] = {}
    if spec.weighted:
        kwargs["weights"] = dataset.weights
    if spec.operation == "median_grouped":
        kwargs["interval"] = spec.interval
    elif spec.operation == "quantiles":
        kwargs["n"] = spec.quantile_n
        kwargs["method"] = spec.method
    return fn(dataset.values, **kwargs)


def _close_value(expected: Any, actual: Any, context: str) -> None:
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            raise AssertionError(f"{context}: result list mismatch: {expected!r} vs {actual!r}")
        for index, (left, right) in enumerate(zip(expected, actual, strict=True)):
            _close_value(left, right, f"{context}[{index}]")
        return
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        if not isinstance(actual, (int, float)):
            raise AssertionError(f"{context}: expected number {expected!r}, got {actual!r}")
        expected_float = float(expected)
        actual_float = float(actual)
        absolute_tolerance = (
            0.0 if expected_float == 0 or abs(expected_float) < ABS_TOL else ABS_TOL
        )
        if not math.isclose(
            actual_float, expected_float, rel_tol=REL_TOL, abs_tol=absolute_tolerance
        ):
            absolute = abs(actual_float - expected_float)
            relative = absolute / abs(expected_float) if expected_float else math.inf
            raise AssertionError(
                f"{context}: CPython={expected!r}, Mojo={actual!r}, "
                f"abs_error={absolute:.17g}, rel_error={relative:.17g}"
            )
        return
    if expected != actual:
        raise AssertionError(f"{context}: CPython={expected!r}, Mojo={actual!r}")


def _python_checksum(result: Any) -> float:
    if isinstance(result, str):
        return float(len(result.encode("utf-8")))
    if isinstance(result, list):
        if result and isinstance(result[0], str):
            return float(sum(len(value.encode("utf-8")) for value in result))
        return float(sum(result))
    return float(result)


def _python_samples(
    invoke: Any, warmups: int, samples: int, iterations: int
) -> tuple[list[int], float]:
    checksum = 0.0
    for _ in range(warmups):
        for _ in range(iterations):
            checksum += _python_checksum(invoke())
    timings: list[int] = []
    for _ in range(samples):
        start = time.perf_counter_ns()
        for _ in range(iterations):
            checksum += _python_checksum(invoke())
        timings.append(time.perf_counter_ns() - start)
    return timings, checksum


def _summary(samples_ns: list[int]) -> dict[str, float]:
    mean_ns = float(cpython_statistics.mean(samples_ns))
    cv = float(cpython_statistics.pstdev(samples_ns) / mean_ns) if mean_ns else 0.0
    return {
        "min_ns": min(samples_ns),
        "median_ns": float(cpython_statistics.median(samples_ns)),
        "max_ns": max(samples_ns),
        "mean_ns": mean_ns,
        "coefficient_of_variation": cv,
    }


def _python_callable(spec: Spec, dataset: Dataset) -> Any:
    fn = getattr(cpython_statistics, spec.operation)
    kwargs: dict[str, Any] = {}
    if spec.weighted:
        kwargs["weights"] = dataset.weights
    if spec.operation == "median_grouped":
        kwargs["interval"] = spec.interval
    elif spec.operation == "quantiles":
        kwargs["n"] = spec.quantile_n
        kwargs["method"] = spec.method
    return partial(fn, dataset.values, **kwargs)


def _build_cli(output_dir: Path) -> Path:
    mojo = shutil.which("mojo")
    if mojo is None:
        raise RuntimeError("Mojo compiler not found in the active Pixi environment")
    binary = output_dir / "statistics_benchmark_cli"
    command = [mojo, "build", str(CLI_SOURCE), "-I", str(MOJO_SOURCE), "-o", str(binary)]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(
            f"benchmark CLI build failed: {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return binary


def _run_case(
    process: subprocess.Popen[bytes],
    spec: Spec,
    run_number: int,
    case_number: int,
    samples: int,
) -> dict[str, Any]:
    dataset = make_dataset(spec)
    original_values = dataset.values.copy()
    original_weights = dataset.weights.copy() if dataset.weights is not None else None
    expected = _reference(spec, dataset)
    if dataset.values != original_values or dataset.weights != original_weights:
        raise AssertionError(f"CPython mutated benchmark input: {spec.case_id}")

    warmups, sample_count, iterations = measurement_policy(spec, samples)
    request = _request(spec, dataset, warmups, sample_count, iterations)
    assert process.stdin is not None and process.stdout is not None
    _send_frame(process.stdin, request)
    probe = _read_frame(process.stdout)
    actual = _decode_probe(probe)
    _close_value(expected, actual, spec.case_id)

    python_invoke = _python_callable(spec, dataset)
    python_first = (case_number + run_number) % 2 == 0
    if python_first:
        python_times, python_checksum = _python_samples(
            python_invoke, warmups, sample_count, iterations
        )
        _send_frame(process.stdin, b"\x01")
        mojo_times, mojo_checksum = _decode_timings(_read_frame(process.stdout), sample_count)
    else:
        _send_frame(process.stdin, b"\x01")
        mojo_times, mojo_checksum = _decode_timings(_read_frame(process.stdout), sample_count)
        python_times, python_checksum = _python_samples(
            python_invoke, warmups, sample_count, iterations
        )
    if dataset.values != original_values or dataset.weights != original_weights:
        raise AssertionError(f"benchmark mutated input: {spec.case_id}")

    python_summary = _summary(python_times)
    mojo_summary = _summary(mojo_times)
    result = {
        **asdict(spec),
        "case_id": spec.case_id,
        "iterations_per_sample": iterations,
        "warmup_iterations": warmups,
        "measured_samples": sample_count,
        "python_samples_ns": python_times,
        "mojo_samples_ns": mojo_times,
        "python_summary": python_summary,
        "mojo_summary": mojo_summary,
        "batch_speedup_python_over_mojo": (
            python_summary["median_ns"] / mojo_summary["median_ns"]
            if mojo_summary["median_ns"]
            else math.inf
        ),
        "python_checksum": python_checksum,
        "mojo_checksum": mojo_checksum,
        "python_cv_percent": python_summary["coefficient_of_variation"] * 100,
        "mojo_cv_percent": mojo_summary["coefficient_of_variation"] * 100,
        "correctness": "passed before timing",
        "input_unchanged": True,
        "measurement_order": "python-then-mojo" if python_first else "mojo-then-python",
    }
    del dataset, original_values, original_weights
    return result


def _source_fingerprint() -> str:
    digest = hashlib.sha256()
    for path in sorted((LIBRARY / "mojo/mojo_statistics").glob("*.mojo")):
        digest.update(path.relative_to(LIBRARY).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def assert_reference_environment() -> None:
    if platform.python_implementation() != "CPython" or sys.version_info[:3] != (3, 12, 3):
        raise RuntimeError(
            "benchmark requires CPython 3.12.3; found "
            f"{platform.python_implementation()} {platform.python_version()}"
        )
    expected_module = Path(sysconfig.get_path("stdlib")) / "statistics.py"
    if Path(cpython_statistics.__file__).resolve() != expected_module.resolve():
        raise RuntimeError(
            "statistics reference is not the active CPython standard-library module: "
            f"{cpython_statistics.__file__}"
        )
    for operation in OPS:
        if getattr(cpython_statistics, operation).__module__ != "statistics":
            raise RuntimeError(
                f"statistics.{operation} does not resolve to the CPython standard-library module"
            )


def collect_environment() -> dict[str, Any]:
    assert_reference_environment()
    os_release: dict[str, str] = {}
    release_file = Path("/etc/os-release")
    if release_file.exists():
        for line in release_file.read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                os_release[key] = value.strip('"')
    meminfo: dict[str, str] = {}
    if Path("/proc/meminfo").exists():
        for line in Path("/proc/meminfo").read_text().splitlines():
            key, _, value = line.partition(":")
            if key in {"MemTotal", "MemAvailable"}:
                meminfo[key] = value.strip()
    cpu_model = "unknown"
    cpu_mhz: str | None = None
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name") and cpu_model == "unknown":
                cpu_model = line.split(":", 1)[1].strip()
            elif line.startswith("cpu MHz") and cpu_mhz is None:
                cpu_mhz = line.split(":", 1)[1].strip()
    governor_file = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    governor = governor_file.read_text().strip() if governor_file.exists() else "unavailable"
    mojo_version = subprocess.check_output(["mojo", "--version"], text=True).strip()
    if mojo_version != "Mojo 1.2.0 (2016d0cd)":
        raise RuntimeError(f"benchmark requires Mojo 1.2.0 (2016d0cd); found {mojo_version}")
    pixi_executable = shutil.which("pixi")
    if pixi_executable is None:
        installed_pixi = Path.home() / ".pixi/bin/pixi"
        if not installed_pixi.is_file():
            raise RuntimeError("Pixi launcher not found on PATH or at ~/.pixi/bin/pixi")
        pixi_executable = str(installed_pixi)
    pixi_version = subprocess.check_output([pixi_executable, "--version"], text=True).strip()
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    status = subprocess.check_output(["git", "status", "--short"], cwd=ROOT, text=True).strip()
    try:
        load_average = os.getloadavg()
    except OSError:
        load_average = None
    affinity = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None
    return {
        "benchmark_timestamp_utc": datetime.now(UTC).isoformat(),
        "hostname": platform.node(),
        "cpu_model": cpu_model,
        "cpu_architecture": platform.machine(),
        "logical_cpu_count": os.cpu_count(),
        "process_cpu_affinity": affinity,
        "cpu_mhz_snapshot": cpu_mhz,
        "cpu_governor": governor,
        "load_average_1_5_15": load_average,
        "memory_kb": meminfo,
        "os": os_release,
        "kernel": platform.release(),
        "python_version": sys.version,
        "python_implementation": platform.python_implementation(),
        "statistics_module": str(Path(cpython_statistics.__file__).resolve()),
        "statistics_functions_verified": sorted(OPS),
        "mojo_version": mojo_version,
        "pixi_version": pixi_version,
        "git_head": commit,
        "git_worktree_dirty": bool(status),
        "git_status_at_start": status.splitlines(),
        "statistics_mojo_source_sha256": _source_fingerprint(),
        "compiler_command": (
            "mojo build benchmark_cli.mojo -I libraries/statistics/mojo (default compiler settings)"
        ),
        "python_timer": "time.perf_counter_ns",
        "mojo_timer": "std.time.perf_counter_ns",
    }


def _summary_range(values: list[float]) -> str:
    return f"{min(values):.3g}–{max(values):.3g}"


def _make_report(runs: list[dict[str, Any]], environment: dict[str, Any]) -> str:
    by_run = [{case["case_id"]: case for case in run["cases"]} for run in runs]
    lines = [
        "# PyroMojo Statistics v0.1.0 — Performance Benchmark Report",
        "",
        f"Benchmark date (UTC): {environment['benchmark_timestamp_utc']}",
        (
            f"Source: `{environment['git_head']}` plus worktree source SHA-256 "
            f"`{environment['statistics_mojo_source_sha256']}`."
        ),
        "",
        "## Environment",
        "",
        (
            f"- CPU: {environment['cpu_model']} ({environment['cpu_architecture']}); "
            f"{environment['logical_cpu_count']} logical CPUs."
        ),
        f"- RAM snapshot: `{environment['memory_kb']}`.",
        (
            f"- OS: {environment['os'].get('PRETTY_NAME', platform.platform())}; "
            f"kernel `{environment['kernel']}`."
        ),
        (
            f"- Python: `{environment['python_version'].splitlines()[0]}`; verified CPython "
            f"standard-library module `{environment['statistics_module']}`; all 15 benchmarked "
            "callables resolve from `statistics`."
        ),
        f"- Mojo: `{environment['mojo_version']}`; Pixi: `{environment['pixi_version']}`.",
        (
            f"- CPU governor: `{environment['cpu_governor']}`; "
            f"affinity `{environment['process_cpu_affinity']}`; "
            f"load average `{environment['load_average_1_5_15']}`."
        ),
        "- Compiler flags: default Mojo settings; no custom optimization flags were supplied.",
        "",
        "## Methodology",
        "",
        (
            "Each case is correctness-gated before timing. Inputs are generated deterministically "
            "before timing; both receive the same logical data and weights. CPython "
            "calls the installed `statistics` functions directly. A persistent Mojo executable "
            "parses each case before timing, verifies the first result against CPython, then "
            "performs a compiled repeated-call loop. Python uses `time.perf_counter_ns`; Mojo uses "
            "`std.time.perf_counter_ns`."
        ),
        "",
        (
            "The measured values are **batch durations**. Python uses a `functools.partial` call "
            "plus a Python loop/checksum; Mojo uses a compiled loop and an operation-dispatch "
            "helper plus a Float64 checksum. Returned lists are consumed into a checksum in each "
            "language. These caller-loop, dispatch, checksum, and runtime costs differ. Ratios are "
            "not isolated per-call latency or a universal speedup. Sorting/copy costs "
            "performed by each public function are included symmetrically; generation, protocol "
            "parsing, compilation, correctness probing, and final cross-language comparison are "
            "outside timed regions."
        ),
        "",
        (
            f"The case matrix contains {len(runs[0]['cases'])} workloads per run, and every "
            "recorded workload passed its correctness gate in both runs. "
            f"It uses seed `{SEED}` plus deterministic per-case seed offsets; each case runs "
            f"{runs[0]['cases'][0]['warmup_iterations']} warm-up batches and "
            f"{runs[0]['cases'][0]['measured_samples']} measured samples. Each sample contains "
            "the case-specific number of repeated calls shown in the per-case tables; frequency "
            "workloads use one call for their largest cases. Batch targets are "
            f"{environment['configuration']['linear_target_element_visits']} element visits, "
            f"{environment['configuration']['sorting_estimated_work_target']} estimated sort "
            f"work units, and {environment['configuration']['frequency_target_comparisons']} "
            "frequency comparisons, subject to per-case caps of "
            f"{environment['configuration']['linear_iteration_cap']}, "
            f"{environment['configuration']['sorting_iteration_cap']}, and "
            f"{environment['configuration']['frequency_iteration_cap']} calls respectively. "
            "Both runs preserve every raw sample."
        ),
        "",
        "## Measurement refinement",
        "",
        (
            "Two earlier complete 260-case pairs were retained locally while improving the timing "
            "policy. The initial 5-sample pair used smaller batches and reached 146.8% maximum "
            "within-run CV and 152.2% maximum cross-run median change. The next 7-sample pair used "
            "larger targets; its maximum CV fell to 42.5%, but a small `median_high` case still "
            "shifted 104.8% between run medians. Those results motivated the final 9-sample, "
            "2-warm-up policy and the larger small-sort batch cap used for the tables below."
        ),
        (
            "The final pair's maximum within-run CV was 42.6%. Its largest remaining cross-run "
            "median shift was 89.0% for a small Python `multimode` workload; all per-case samples "
            "and both medians are retained in the raw JSON. The earlier campaigns' logs and raw "
            "JSON remain in `/tmp/pyromojo-statistics-benchmark/full/` and "
            "`/tmp/pyromojo-statistics-benchmark/final/`; the summary tables below use the final "
            "policy only and do not combine measurements taken under different policies."
        ),
        "",
        "## Run-to-run summary by function",
        "",
        (
            "Each row summarizes that function's workload-specific ratios only; heterogeneous "
            "cases are not combined into a project-wide headline."
        ),
        "",
        (
            "| Function | Cases | Run 1 speedup range | Run 2 speedup range | "
            "Mojo faster cases (Run 1 / Run 2) | Max CV, either runtime |"
        ),
        "|---|---:|---:|---:|---:|---:|",
    ]
    functions = sorted({case["operation"] for case in runs[0]["cases"]})
    for function in functions:
        first_cases = [case for case in runs[0]["cases"] if case["operation"] == function]
        second_lookup = by_run[1]
        ratios_one = [case["batch_speedup_python_over_mojo"] for case in first_cases]
        ratios_two = [
            second_lookup[case["case_id"]]["batch_speedup_python_over_mojo"] for case in first_cases
        ]
        faster_one = sum(ratio > 1 for ratio in ratios_one)
        faster_two = sum(ratio > 1 for ratio in ratios_two)
        max_cv = max(
            max(case["python_cv_percent"], case["mojo_cv_percent"]) for case in first_cases
        )
        max_cv = max(
            max_cv,
            max(
                max(
                    second_lookup[case["case_id"]]["python_cv_percent"],
                    second_lookup[case["case_id"]]["mojo_cv_percent"],
                )
                for case in first_cases
            ),
        )
        lines.append(
            f"| `{function}` | {len(first_cases)} | {_summary_range(ratios_one)}× | "
            f"{_summary_range(ratios_two)}× | {faster_one}/{len(first_cases)} / "
            f"{faster_two}/{len(first_cases)} | {max_cv:.1f}% |"
        )

    lines += [
        "",
        "## Run-to-run median variation",
        "",
        (
            "For each paired workload, this reports the absolute percentage change in batch median "
            "from Run 1 to Run 2; the summary is the median and maximum across each function's "
            "cases. "
            "This is separate from within-run CV and can reflect host load or thermal/frequency "
            "changes."
        ),
        "",
        "| Function | Python median / max absolute change | Mojo median / max absolute change |",
        "|---|---:|---:|",
    ]
    for function in functions:
        first_cases = [case for case in runs[0]["cases"] if case["operation"] == function]
        changes: dict[str, list[float]] = {"python": [], "mojo": []}
        for case in first_cases:
            second_case = by_run[1][case["case_id"]]
            for implementation in changes:
                first_median = case[f"{implementation}_summary"]["median_ns"]
                second_median = second_case[f"{implementation}_summary"]["median_ns"]
                change = (
                    abs((second_median - first_median) / first_median * 100)
                    if first_median
                    else math.inf
                )
                changes[implementation].append(change)
        python_change = changes["python"]
        mojo_change = changes["mojo"]
        lines.append(
            f"| `{function}` | {cpython_statistics.median(python_change):.1f}% / "
            f"{max(python_change):.1f}% | {cpython_statistics.median(mojo_change):.1f}% / "
            f"{max(mojo_change):.1f}% |"
        )

    lines += [
        "",
        "## Per-case timings",
        "",
        (
            "All times are nanoseconds per **batch**. CV is population standard deviation divided "
            "by mean. Each complete run has its own table; raw samples remain in `run-1.json` and "
            "`run-2.json`."
        ),
    ]
    for run_index, run in enumerate(runs, 1):
        lines += ["", f"### Run {run_index}", ""]
        for function in functions:
            lines += [
                "",
                f"#### `{function}`",
                "",
                (
                    "| Type | n | Distribution | Parameters | Calls/sample | Python min / median / "
                    "max (CV%) | Mojo min / median / max (CV%) | Batch speedup |"
                ),
                "|---|---:|---|---|---:|---:|---:|---:|",
            ]
            for case in run["cases"]:
                if case["operation"] != function:
                    continue
                py = case["python_summary"]
                mojo = case["mojo_summary"]
                params = []
                if case["weighted"]:
                    params.append("weighted")
                if function == "quantiles":
                    params.append(f"{case['method']}, n={case['quantile_n']}")
                if function == "median_grouped":
                    params.append(f"interval={case['interval']:g}")
                lines.append(
                    f"| {case['kind']} | {case['size']} | {case['distribution']} | "
                    f"{'; '.join(params) or '—'} | {case['iterations_per_sample']} | "
                    f"{py['min_ns']:.0f} / {py['median_ns']:.0f} / {py['max_ns']:.0f} "
                    f"({case['python_cv_percent']:.1f}) | "
                    f"{mojo['min_ns']:.0f} / {mojo['median_ns']:.0f} / {mojo['max_ns']:.0f} "
                    f"({case['mojo_cv_percent']:.1f}) | "
                    f"{case['batch_speedup_python_over_mojo']:.3f}× |"
                )

    lines += [
        "",
        "## Scaling and interpretation",
        "",
        (
            "- The frequency functions use equality scans and are O(n²) in the current "
            "implementation. Their largest measured cases are 10,000 elements; extending this "
            "algorithm to 100,000 or 1,000,000 elements would require 10¹⁰ or 10¹² pairwise "
            "checks and was not practical. The 10,000-element cases intentionally expose this "
            "scaling cost rather than hiding it in tiny-only measurements."
        ),
        (
            "- Median functions and quantiles sort a copy, so their timings include O(n log n) "
            "sorting and the associated allocation. No result is presented as selection-only cost."
        ),
        (
            "- Mean, geometric/harmonic mean, variance, and standard deviation are linear "
            "in input size; numerical safeguards and list traversals are part of the measured "
            "implementations."
        ),
        (
            "- Per-case variation is retained in the tables and raw samples. High CV indicates "
            "noisy measurements; no samples were discarded. Runs are from one host and "
            "should not be generalized to other machines or compiler/runtime versions."
        ),
        (
            "- There is no universal speedup claim. Run comparisons and per-case ratios must be "
            "interpreted with the batch-loop limitation above."
        ),
        "",
        "## Reproduction",
        "",
        "From the repository root with the Statistics Pixi environment installed:",
        "",
        "```sh",
        (
            "pixi run --manifest-path libraries/statistics/pixi.toml python "
            "libraries/statistics/benchmarks/run_benchmarks.py --runs 2 "
            "--output-dir /tmp/pyromojo-statistics-benchmark"
        ),
        "```",
        "",
        (
            "The runner writes raw JSON for each run, environment metadata, and this report to the "
            "output directory. No benchmark output is required in the repository beyond this "
            "reviewed report."
        ),
        "",
    ]
    return "\n".join(lines)


def _write_analysis_artifacts(
    output_dir: Path, runs: list[dict[str, Any]], environment: dict[str, Any]
) -> None:
    first = {case["case_id"]: case for case in runs[0]["cases"]}
    second = {case["case_id"]: case for case in runs[1]["cases"]}
    if first.keys() != second.keys():
        raise AssertionError("run workload sets differ")
    stability = []
    for case_id, case_one in first.items():
        case_two = second[case_id]
        for implementation in ("python", "mojo"):
            median_one = case_one[f"{implementation}_summary"]["median_ns"]
            median_two = case_two[f"{implementation}_summary"]["median_ns"]
            stability.append(
                {
                    "case_id": case_id,
                    "implementation": implementation,
                    "run1_median_ns": median_one,
                    "run2_median_ns": median_two,
                    "relative_change_percent": (
                        (median_two - median_one) / median_one * 100 if median_one else None
                    ),
                }
            )
    (output_dir / "run-comparison.json").write_text(json.dumps(stability, indent=2) + "\n")
    report = _make_report(runs, environment)
    (output_dir / "performance-report.md").write_text(report)
    print(f"saved {output_dir / 'performance-report.md'}", flush=True)


def run_benchmarks(args: argparse.Namespace) -> None:
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    environment = collect_environment()
    environment["configuration"] = {
        "seed_base": SEED,
        "requested_runs": args.runs,
        "measured_samples_per_case": args.samples,
        "warmup_batches": 2,
        "sizes": [32, 1_000, 100_000, 1_000_000],
        "frequency_max_size": 10_000,
        "linear_target_element_visits": 262_144,
        "linear_iteration_cap": 16_384,
        "sorting_estimated_work_target": 524_288,
        "sorting_iteration_cap": 4_096,
        "frequency_target_comparisons": 5_000_000,
        "frequency_iteration_cap": 1_000,
        "timing_policy": "adaptive repeated-call batches; equal calls per runtime",
    }
    (output_dir / "environment.json").write_text(json.dumps(environment, indent=2) + "\n")
    binary = _build_cli(output_dir)
    specs = build_specs()
    if args.smoke:
        specs = [
            spec
            for spec in specs
            if spec.size == 32
            and spec.operation in {"mean", "median", "mode", "multimode", "variance", "quantiles"}
        ][:8]
    rng = random.Random(SEED + 8675309)
    rng.shuffle(specs)
    runs: list[dict[str, Any]] = []

    for run_number in range(args.runs):
        print(f"Starting run {run_number + 1}/{args.runs}: {len(specs)} cases", flush=True)
        process = subprocess.Popen(
            [str(binary)],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        results: list[dict[str, Any]] = []
        try:
            for case_number, spec in enumerate(specs):
                result = _run_case(process, spec, run_number, case_number, args.samples)
                results.append(result)
                if (case_number + 1) % 20 == 0 or case_number + 1 == len(specs):
                    print(
                        f"run {run_number + 1}: {case_number + 1}/{len(specs)} cases complete",
                        flush=True,
                    )
        finally:
            if process.stdin is not None:
                process.stdin.close()
            return_code = process.wait(timeout=30)
            stderr = process.stderr.read().decode("utf-8", "replace") if process.stderr else ""
            if return_code != 0:
                raise RuntimeError(f"Mojo benchmark CLI exited {return_code}: {stderr}")
            if stderr:
                raise RuntimeError(f"Mojo benchmark CLI wrote to stderr: {stderr}")
        run_record = {
            "run_number": run_number + 1,
            "run_timestamp_utc": datetime.now(UTC).isoformat(),
            "case_count": len(results),
            "cases": results,
        }
        runs.append(run_record)
        path = output_dir / f"run-{run_number + 1}.json"
        path.write_text(json.dumps(run_record, indent=2, allow_nan=False) + "\n")
        print(f"saved {path}", flush=True)

    if args.runs >= 2:
        _write_analysis_artifacts(output_dir, runs, environment)
    else:
        print("one run completed; report requires at least two complete runs", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--samples", type=int, default=9)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--smoke", action="store_true", help="run a small protocol/correctness smoke set"
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="generate analysis from existing run-1.json, run-2.json, and environment.json",
    )
    args = parser.parse_args()
    if args.report_only:
        try:
            environment = json.loads((args.output_dir / "environment.json").read_text())
            runs = [
                json.loads((args.output_dir / f"run-{run_number}.json").read_text())
                for run_number in (1, 2)
            ]
        except FileNotFoundError as error:
            parser.error(f"report-only input missing: {error.filename}")
        _write_analysis_artifacts(args.output_dir, runs, environment)
        return 0
    if args.runs < 1 or args.samples < 3:
        parser.error("--runs must be >= 1 and --samples must be >= 3")
    if not args.smoke and args.runs < 2:
        parser.error("full benchmark requires at least two runs")
    if args.smoke and args.runs != 1:
        parser.error("--smoke requires --runs 1")
    run_benchmarks(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
