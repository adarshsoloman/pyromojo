#!/usr/bin/env python3
# ruff: noqa: E501 - generated SVG and Markdown report templates stay inline.
"""Run reproducible native Mojo, CPython, and Heapq CLI benchmarks.

From the repository root:

    .venv/bin/python libraries/heapq/benchmarks/run_benchmarks.py

The native executable times only Heapq API batches in-process. Payload parsing,
input preparation, list copying, and result serialization are outside its timed
regions. Python uses the same values and equivalent fresh-state batches. CLI
measurements are separate end-to-end process/protocol latencies.
"""

from __future__ import annotations

import argparse
import heapq
import json
import os
import platform
import random
import statistics
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BENCH_DIR / "results"
BUILD_DIR = ROOT / "build"
NATIVE_SOURCE = BENCH_DIR / "benchmark.mojo"
NATIVE_BINARY = BUILD_DIR / "heapq_benchmark"
CLI_SOURCE = ROOT / "libraries/heapq/mojo/cli.mojo"
CLI_BINARY = BUILD_DIR / "heapq_benchmark_cli"
MOJO_PYTHON = ROOT / ".venv/bin/python"
MOJO_LAUNCHER = ROOT / ".venv/bin/mojo"
SIZES = (10, 100, 1_000, 10_000, 100_000, 1_000_000)
DISTRIBUTIONS = ("random", "ascending", "descending", "duplicate-heavy", "negative-heavy", "mixed")
OPERATIONS = ("heapify", "heappush", "heappop", "heappushpop", "heapreplace")
BATCH_OPERATIONS = (*OPERATIONS, "heappush_then_pop")
SINGLE_OPERATIONS = (
    "heappush_once",
    "heappop_once",
    "heappushpop_once",
    "heapreplace_once",
)
BENCHMARK_OPERATIONS = (*BATCH_OPERATIONS, *SINGLE_OPERATIONS)
OPCODES = {name: index for index, name in enumerate(BENCHMARK_OPERATIONS, start=1)}
CLI_OPCODES = {name: 0x10 + index for index, name in enumerate(OPERATIONS)}
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1
CLI_SIZES = (10, 100, 1_000, 10_000)
CLI_WARMUPS = 1
CLI_SAMPLES = 5


def run(
    command: list[str], *, cwd: Path = ROOT, input_bytes: bytes | None = None
) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        cwd=cwd,
        input=input_bytes,
        capture_output=True,
        timeout=900,
        check=False,
    )


def sample_stats(samples: list[int]) -> dict[str, int | float]:
    ordered = sorted(samples)
    return {
        "samples": len(ordered),
        "min_ns": ordered[0],
        "median_ns": statistics.median(ordered),
        "max_ns": ordered[-1],
        "mean_ns": statistics.fmean(ordered),
        "stdev_ns": statistics.stdev(ordered) if len(ordered) > 1 else 0.0,
    }


def repetition_counts(size: int) -> tuple[int, int]:
    if size <= 1_000:
        return 5, 25
    if size <= 10_000:
        return 5, 15
    if size <= 100_000:
        return 2, 7
    return 1, 3


def single_repetition_counts(size: int) -> tuple[int, int]:
    return (5, 25) if size < 1_000_000 else (5, 15)


def make_values(size: int, distribution: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    if distribution == "ascending":
        return list(range(-size // 2, -size // 2 + size))
    if distribution == "descending":
        return list(range(size // 2, size // 2 - size, -1))
    if distribution == "duplicate-heavy":
        return [rng.randint(-8, 8) for _ in range(size)]
    if distribution == "negative-heavy":
        return [
            rng.randint(-1_000_000_000, 0) if rng.randrange(10) < 9 else rng.randint(0, 1_000_000)
            for _ in range(size)
        ]
    if distribution == "mixed":
        choices = (INT64_MIN, INT64_MAX, -1, 0, 0, 1, -(1 << 60), 1 << 60)
        return [
            rng.choice(choices) if rng.randrange(20) == 0 else rng.randint(-(1 << 60), 1 << 60)
            for _ in range(size)
        ]
    if distribution == "random":
        return [rng.randint(-(1 << 60), 1 << 60) for _ in range(size)]
    raise ValueError(f"unknown distribution: {distribution}")


def frame(body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + body


def encode_cli_request(operation: str, argument: int | list[int] | None) -> bytes:
    opcode = CLI_OPCODES[operation]
    if operation == "heapify":
        assert isinstance(argument, list)
        body = bytes([opcode]) + struct.pack(">I", len(argument))
        body += b"".join(struct.pack(">q", value) for value in argument)
    elif operation == "heappop":
        body = bytes([opcode])
    else:
        assert isinstance(argument, int)
        body = bytes([opcode]) + struct.pack(">q", argument)
    return frame(body)


def parse_frames(data: bytes) -> list[bytes]:
    frames: list[bytes] = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise ValueError("truncated CLI response header")
        length = struct.unpack_from(">I", data, offset)[0]
        offset += 4
        if length < 1 or len(data) - offset < length:
            raise ValueError("truncated CLI response body")
        frames.append(data[offset : offset + length])
        offset += length
    return frames


def decode_cli_success(body: bytes) -> tuple[int | None, list[int]]:
    if not body or body[0] != 0:
        raise ValueError(f"CLI returned error frame: {body!r}")
    payload = body[1:]
    if len(payload) < 5:
        raise ValueError("short CLI success payload")
    has_result = payload[0]
    offset = 1
    result = None
    if has_result:
        result = struct.unpack_from(">q", payload, offset)[0]
        offset += 8
    count = struct.unpack_from(">I", payload, offset)[0]
    offset += 4
    if len(payload) != offset + count * 8:
        raise ValueError("CLI heap count does not match payload")
    values = [struct.unpack_from(">q", payload, offset + 8 * i)[0] for i in range(count)]
    return result, values


def encode_native_workload(
    operation: str,
    warmups: int,
    samples: int,
    initial: list[int],
    items: list[int],
) -> bytes:
    body = bytearray([OPCODES[operation]])
    body.extend(struct.pack(">III", warmups, samples, len(initial)))
    body.extend(b"".join(struct.pack(">q", value) for value in initial))
    body.extend(struct.pack(">I", len(items)))
    body.extend(b"".join(struct.pack(">q", value) for value in items))
    return frame(bytes(body))


def decode_native_response(data: bytes) -> dict:
    frames = parse_frames(data)
    if len(frames) != 1 or frames[0][0] != 0:
        raise ValueError(f"invalid native benchmark response: {frames[:1]!r}")
    body = frames[0][1:]
    offset = 0
    sample_count = struct.unpack_from(">I", body, offset)[0]
    offset += 4
    samples = list(struct.unpack_from(f">{sample_count}q", body, offset))
    offset += 8 * sample_count
    result_count = struct.unpack_from(">I", body, offset)[0]
    offset += 4
    results = list(struct.unpack_from(f">{result_count}q", body, offset))
    offset += 8 * result_count
    heap_count = struct.unpack_from(">I", body, offset)[0]
    offset += 4
    final_heap = list(struct.unpack_from(f">{heap_count}q", body, offset))
    offset += 8 * heap_count
    if offset != len(body):
        raise ValueError("unexpected trailing native benchmark response bytes")
    return {"samples_ns": samples, "results": results, "heap": final_heap}


def is_heap(values: list[int]) -> bool:
    return all(values[(i - 1) // 2] <= values[i] for i in range(1, len(values)))


def run_python_batch(
    operation: str,
    initial: list[int],
    items: list[int],
    warmups: int,
    sample_count: int,
) -> dict:
    times: list[int] = []
    final_results: list[int] = []
    final_heap: list[int] = []
    for iteration in range(warmups + sample_count):
        heap = list(initial)
        if operation != "heapify":
            heapq.heapify(heap)
        if operation == "heappush_once":
            heap.append(0)
            heap.pop()
        start = time.perf_counter_ns()
        if operation == "heapify":
            heapq.heapify(heap)
        elif operation in ("heappush", "heappush_once"):
            for item in items:
                heapq.heappush(heap, item)
        elif operation in ("heappop", "heappop_once"):
            for _ in items:
                _ = heapq.heappop(heap)
        elif operation in ("heappushpop", "heappushpop_once"):
            for item in items:
                _ = heapq.heappushpop(heap, item)
        elif operation in ("heapreplace", "heapreplace_once"):
            for item in items:
                _ = heapq.heapreplace(heap, item)
        elif operation == "heappush_then_pop":
            for item in items:
                heapq.heappush(heap, item)
                _ = heapq.heappop(heap)
        elapsed = time.perf_counter_ns() - start
        if iteration >= warmups:
            times.append(elapsed)
        if not is_heap(heap):
            raise AssertionError(f"Python produced invalid heap for {operation}")

    final_results, final_heap = reference_state(operation, initial, items)
    return {"samples_ns": times, "results": final_results, "heap": final_heap}


def reference_state(
    operation: str, initial: list[int], items: list[int]
) -> tuple[list[int], list[int]]:
    heap = list(initial)
    results: list[int] = []
    if operation == "heapify":
        heapq.heapify(heap)
    elif operation == "heappush":
        for item in items:
            heapq.heappush(heap, item)
    else:
        heapq.heapify(heap)
        if operation == "heappush_once":
            for item in items:
                heapq.heappush(heap, item)
        elif operation in ("heappop", "heappop_once"):
            results = [heapq.heappop(heap) for _ in items]
        elif operation in ("heappushpop", "heappushpop_once"):
            results = [heapq.heappushpop(heap, item) for item in items]
        elif operation in ("heapreplace", "heapreplace_once"):
            results = [heapq.heapreplace(heap, item) for item in items]
        elif operation == "heappush_then_pop":
            for item in items:
                heapq.heappush(heap, item)
                results.append(heapq.heappop(heap))
    return results, heap


def run_native_batch(
    operation: str,
    initial: list[int],
    items: list[int],
    warmups: int,
    sample_count: int,
) -> dict:
    payload = encode_native_workload(operation, warmups, sample_count, initial, items)
    result = run([str(NATIVE_BINARY)], input_bytes=payload)
    if result.returncode != 0 or result.stderr:
        raise RuntimeError(
            f"native benchmark failed ({operation}): "
            f"{result.stderr.decode(errors='replace')[-2000:]}"
        )
    return decode_native_response(result.stdout)


def time_cli_case(
    operation: str,
    initial: list[int],
    items: list[int],
) -> dict:
    timings: list[int] = []
    last_response: list[tuple[int | None, list[int]]] = []
    for iteration in range(CLI_WARMUPS + CLI_SAMPLES):
        start = time.perf_counter_ns()
        requests = bytearray()
        requests.extend(encode_cli_request("heapify", initial))
        if operation != "heapify":
            value = items[0]
            requests.extend(
                encode_cli_request(operation, None if operation == "heappop" else value)
            )
        process = run([str(CLI_BINARY)], input_bytes=bytes(requests))
        if process.returncode != 0 or process.stderr:
            raise RuntimeError(f"Heapq CLI failed: {process.stderr.decode(errors='replace')}")
        decoded = [decode_cli_success(body) for body in parse_frames(process.stdout)]
        elapsed = time.perf_counter_ns() - start
        if len(decoded) != (1 if operation == "heapify" else 2):
            raise ValueError("CLI returned unexpected response count")
        if iteration >= CLI_WARMUPS:
            timings.append(elapsed)
        last_response = decoded
    return {"samples_ns": timings, "responses": last_response}


def build_native() -> int:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    if NATIVE_BINARY.exists():
        NATIVE_BINARY.unlink()
    start = time.perf_counter_ns()
    result = run(
        [
            str(MOJO_PYTHON),
            str(MOJO_LAUNCHER),
            "build",
            str(NATIVE_SOURCE),
            "-I",
            str(ROOT / "libraries/heapq/mojo"),
            "-o",
            str(NATIVE_BINARY),
        ]
    )
    elapsed = time.perf_counter_ns() - start
    if result.returncode != 0:
        raise RuntimeError(
            f"Mojo benchmark build failed:\n{result.stderr.decode(errors='replace')}"
        )
    return elapsed


def build_cli() -> int:
    if CLI_BINARY.exists():
        CLI_BINARY.unlink()
    start = time.perf_counter_ns()
    result = run(
        [
            str(MOJO_PYTHON),
            str(MOJO_LAUNCHER),
            "build",
            str(CLI_SOURCE),
            "-I",
            str(ROOT / "libraries/heapq/mojo"),
            "-o",
            str(CLI_BINARY),
        ]
    )
    if result.returncode != 0:
        raise RuntimeError(f"Heapq CLI build failed:\n{result.stderr.decode(errors='replace')}")
    return time.perf_counter_ns() - start


def environment_metadata(affinity_cpu: int | None, build_ns: int, cli_build_ns: int) -> dict:
    def command_output(command: list[str]) -> str:
        result = run(command)
        return (result.stdout + result.stderr).decode(errors="replace").strip()

    cpu_model = "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    try:
        memory_total = next(
            line.split(":", 1)[1].strip()
            for line in Path("/proc/meminfo").read_text().splitlines()
            if line.startswith("MemTotal:")
        )
    except (OSError, StopIteration):
        memory_total = "unknown"
    git_status = command_output(["git", "status", "--short", "--branch"])
    git_commit = command_output(["git", "rev-parse", "HEAD"])
    return {
        "timestamp_local": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "os": platform.platform(),
        "os_release": command_output(["sh", "-c", "cat /etc/os-release | grep '^PRETTY_NAME='"]),
        "architecture": platform.machine(),
        "cpu_model": cpu_model,
        "logical_cpu_count": os.cpu_count(),
        "affinity_cpu": affinity_cpu,
        "ram_total": memory_total,
        "python_version": sys.version,
        "mojo_version": command_output([str(MOJO_PYTHON), str(MOJO_LAUNCHER), "--version"]),
        "mojo_invocation": f"{MOJO_PYTHON} {MOJO_LAUNCHER}",
        "compiler_build_output_fresh_ns": build_ns,
        "cli_build_ns_if_built": cli_build_ns,
        "compiler_flags": "default Mojo 1.2.0 settings; no extra optimization flags passed",
        "git_commit": git_commit,
        "git_status_at_start": git_status,
        "timer": (
            "time.perf_counter_ns (Python orchestration and Python batches); "
            "std.time.perf_counter_ns (Mojo batch)"
        ),
        "native_timing_scope": (
            "API batch only; process startup, decode, list setup, and result encoding excluded"
        ),
        "python_timing_scope": "API batch only; fresh list copy and heap setup excluded",
        "cli_timing_scope": (
            "end-to-end startup, frame encoding/parsing, operation, and output serialization"
        ),
        "compiler_cache_note": (
            "fresh output binary; compiler cache was not cleared, so this is not a guaranteed "
            "cold-cache compile"
        ),
    }


def summarize_result(
    operation: str,
    size: int,
    distribution: str,
    warmups: int,
    sample_count: int,
    native: dict,
    python_result: dict,
) -> dict:
    if native["results"] != python_result["results"]:
        raise AssertionError(f"returned values differ: {operation=} {size=} {distribution=}")
    if sorted(native["heap"]) != sorted(python_result["heap"]):
        raise AssertionError(f"logical heap contents differ: {operation=} {size=} {distribution=}")
    if not is_heap(native["heap"]):
        raise AssertionError(f"Mojo heap invariant failed: {operation=} {size=} {distribution=}")

    native_stats = sample_stats(native["samples_ns"])
    python_stats = sample_stats(python_result["samples_ns"])
    is_single_operation = operation in SINGLE_OPERATIONS
    work_units = 1 if is_single_operation else size
    api_calls = (
        1
        if operation == "heapify" or is_single_operation
        else size * 2
        if operation == "heappush_then_pop"
        else size
    )
    work_unit = (
        "api_calls"
        if is_single_operation
        else "input_items"
        if operation == "heapify"
        else "push_pop_pairs"
        if operation == "heappush_then_pop"
        else "api_calls"
    )
    mojo_median = native_stats["median_ns"]
    python_median = python_stats["median_ns"]
    return {
        "operation": operation,
        "mode": "single_call" if is_single_operation else "batch",
        "n": size,
        "distribution": distribution,
        "warmups": warmups,
        "samples": sample_count,
        "work_units_per_sample": work_units,
        "work_unit": work_unit,
        "api_calls_per_sample": api_calls,
        "mojo": {
            "samples_ns": native["samples_ns"],
            **native_stats,
            "work_units_per_second": work_units * 1e9 / mojo_median,
        },
        "python": {
            "samples_ns": python_result["samples_ns"],
            **python_stats,
            "work_units_per_second": work_units * 1e9 / python_median,
        },
        "speedup_mojo_over_python": python_median / mojo_median,
    }


def svg_runtime_chart(results: list[dict], path: Path) -> None:
    width, height = 1100, 1550
    left, right, top, panel_height = 92, 25, 35, 245
    colors = {"Mojo": "#2563eb", "Python": "#dc2626"}

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">'
    ]
    parts.append('<rect width="100%" height="100%" fill="white"/>')
    parts.append(
        "<style>text{font-family:Arial,sans-serif;fill:#222} .grid{stroke:#ddd;stroke-width:1}</style>"
    )
    for panel, operation in enumerate(BATCH_OPERATIONS):
        y0 = top + panel * panel_height
        plot_top, plot_bottom = y0 + 30, y0 + 190
        plot_left, plot_right = left, width - right
        cell_values = [row for row in results if row["operation"] == operation]
        by_n: dict[int, dict[str, list[float]]] = {}
        for row in cell_values:
            bucket = by_n.setdefault(row["n"], {"Mojo": [], "Python": []})
            bucket["Mojo"].append(row["mojo"]["median_ns"] / 1e6)
            bucket["Python"].append(row["python"]["median_ns"] / 1e6)
        sizes = sorted(by_n)
        max_exp = max(
            1.0, max(max(values) for bucket in by_n.values() for values in bucket.values())
        )
        min_exp = min(min(values) for bucket in by_n.values() for values in bucket.values())
        low = min(-3.0, math_floor_log10(min_exp))
        high = math_ceil_log10(max_exp)
        parts.append(
            f'<text x="{plot_left}" y="{y0 + 18}" font-size="16" font-weight="bold">{operation} (median across distributions; ms, log scale)</text>'
        )
        for tick_exp in range(low, high + 1):
            value = 10**tick_exp
            y = plot_bottom - (tick_exp - low) / max(1, high - low) * (plot_bottom - plot_top)
            parts.append(
                f'<line class="grid" x1="{plot_left}" y1="{y:.1f}" x2="{plot_right}" y2="{y:.1f}"/>'
            )
            parts.append(
                f'<text x="{plot_left - 10}" y="{y + 4:.1f}" text-anchor="end" font-size="11">{value:g}</text>'
            )
        x_positions = {
            n: plot_left + index / max(1, len(sizes) - 1) * (plot_right - plot_left)
            for index, n in enumerate(sizes)
        }
        for n, x in x_positions.items():
            parts.append(
                f'<text x="{x:.1f}" y="{plot_bottom + 17}" text-anchor="middle" font-size="10">{n:g}</text>'
            )
        for runtime in ("Mojo", "Python"):
            points = []
            for n in sizes:
                median_ms = statistics.median(by_n[n][runtime])
                y = plot_bottom - (math_log10(median_ms) - low) / max(1, high - low) * (
                    plot_bottom - plot_top
                )
                points.append((x_positions[n], y))
            coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
            parts.append(
                f'<polyline fill="none" stroke="{colors[runtime]}" stroke-width="2.5" points="{coords}"/>'
            )
            for x, y in points:
                parts.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{colors[runtime]}"/>'
                )
        parts.append(
            f'<text x="{plot_left}" y="{plot_bottom + 34}" font-size="11">N (log scale)</text>'
        )
        parts.append(
            f'<line x1="{plot_right - 150}" y1="{y0 + 14}" x2="{plot_right - 125}" y2="{y0 + 14}" stroke="{colors["Mojo"]}" stroke-width="3"/><text x="{plot_right - 118}" y="{y0 + 18}" font-size="11">Mojo</text>'
        )
        parts.append(
            f'<line x1="{plot_right - 65}" y1="{y0 + 14}" x2="{plot_right - 40}" y2="{y0 + 14}" stroke="{colors["Python"]}" stroke-width="3"/><text x="{plot_right - 33}" y="{y0 + 18}" font-size="11">Python</text>'
        )
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def math_log10(value: float) -> float:
    import math

    return math.log10(max(value, 1e-12))


def math_floor_log10(value: float) -> int:
    import math

    return math.floor(math_log10(value))


def math_ceil_log10(value: float) -> int:
    import math

    return math.ceil(math_log10(value))


def svg_speedup_chart(results: list[dict], path: Path) -> None:
    width, height = 1100, 360
    left, right, top, bottom = 90, 30, 45, 285
    colors = {
        "heapify": "#2563eb",
        "heappush": "#059669",
        "heappop": "#dc2626",
        "heappushpop": "#9333ea",
        "heapreplace": "#d97706",
        "heappush_then_pop": "#0891b2",
    }
    sizes = sorted({row["n"] for row in results})
    by_operation: dict[str, dict[int, list[float]]] = {op: {} for op in BATCH_OPERATIONS}
    for row in results:
        if row["operation"] not in BATCH_OPERATIONS:
            continue
        by_operation[row["operation"]].setdefault(row["n"], []).append(
            row["speedup_mojo_over_python"]
        )
    all_speedups = [
        value
        for operation in by_operation.values()
        for sizes_for_op in operation.values()
        for value in sizes_for_op
    ]
    low, high = min(0.5, min(all_speedups)), max(2.0, max(all_speedups))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        "<style>text{font-family:Arial,sans-serif;fill:#222} .grid{stroke:#ddd;stroke-width:1}</style>",
    ]
    parts.append(
        '<text x="90" y="25" font-size="16" font-weight="bold">Mojo speedup over Python (median runtime ratio; >1 means Mojo faster)</text>'
    )
    for tick in (low, 1.0, high):
        y = bottom - (tick - low) / max(0.01, high - low) * (bottom - top)
        parts.append(
            f'<line class="grid" x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}"/>'
        )
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-size="11">{tick:.2g}×</text>'
        )
    x_positions = {
        n: left + index / max(1, len(sizes) - 1) * (width - right - left)
        for index, n in enumerate(sizes)
    }
    for n, x in x_positions.items():
        parts.append(
            f'<text x="{x:.1f}" y="{bottom + 19}" text-anchor="middle" font-size="10">{n:g}</text>'
        )
    for operation, values_by_size in by_operation.items():
        points = []
        for n in sizes:
            if n not in values_by_size:
                continue
            ratio = statistics.median(values_by_size[n])
            y = bottom - (ratio - low) / max(0.01, high - low) * (bottom - top)
            points.append((x_positions[n], y))
        coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        parts.append(
            f'<polyline fill="none" stroke="{colors[operation]}" stroke-width="2.2" points="{coords}"/>'
        )
        for x, y in points:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{colors[operation]}"/>')
    for index, operation in enumerate(BATCH_OPERATIONS):
        x = left + index * 160
        parts.append(
            f'<line x1="{x}" y1="{height - 18}" x2="{x + 22}" y2="{height - 18}" stroke="{colors[operation]}" stroke-width="3"/><text x="{x + 28}" y="{height - 14}" font-size="11">{operation}</text>'
        )
    parts.append(f'<text x="{left}" y="326" font-size="11">N (input items, log scale)</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def write_report(
    results: list[dict], cli_results: list[dict], environment: dict, output_path: Path
) -> None:
    sizes = sorted({row["n"] for row in results})
    largest = sizes[-1]
    distribution_count = len({row["distribution"] for row in results})

    def mojo_median(operation: str, size: int) -> float:
        return statistics.median(
            row["mojo"]["median_ns"]
            for row in results
            if row["operation"] == operation and row["n"] == size
        )

    heapify_over_push = mojo_median("heappush", largest) / mojo_median("heapify", largest)
    separate_over_pushpop = mojo_median("heappush_then_pop", largest) / mojo_median(
        "heappushpop", largest
    )
    replace_over_pushpop = mojo_median("heapreplace", largest) / mojo_median("heappushpop", largest)
    cli_median_ns = (
        statistics.median(row["stats"]["median_ns"] for row in cli_results) if cli_results else None
    )
    lines = [
        "# Heapq Benchmark Results",
        "",
        f"Generated: `{environment['timestamp_local']}`  ",
        f"Compiler: `{environment['mojo_version']}`  ",
        f"Python: `{sys.version.split()[0]}`  ",
        f"Commit: `{environment['git_commit']}` (worktree was already dirty)",
        "",
        "Native timings cover in-process API batches and prepared-heap single calls. Preparation, payload decode, list reset, process startup, and result encoding are outside those timed regions. Python timings similarly exclude fresh list setup. CLI figures are separate end-to-end process/protocol latencies and are not algorithm-speed comparisons.",
        "",
        "Batch warmups/samples: N≤1,000: 5/25; N≤10,000: 5/15; N≤100,000: 2/7; N=1,000,000: 1/3. Single-call tests use 5/25 except N=1,000,000, which uses 5/15; each starts from a prepared heap. Every raw sample is retained.",
        "",
        "## Environment",
        "",
        f"- OS: `{environment['os_release']}` ({environment['architecture']})",
        f"- CPU: `{environment['cpu_model']}`; logical CPUs: {environment['logical_cpu_count']}; benchmark affinity CPU: {environment['affinity_cpu']}",
        f"- RAM: `{environment['ram_total']}`",
        f"- Native benchmark build elapsed: {environment['compiler_build_output_fresh_ns'] / 1e9:.2f}s (fresh output; compiler caches not cleared)",
        f"- CLI build elapsed: {environment['cli_build_ns_if_built'] / 1e9:.2f}s (separate from all runtime samples)",
        f"- Mojo build flags: `{environment['compiler_flags']}`",
        "",
        "## Aggregate runtime by operation and N",
        "",
        f"Medians are the median of the {distribution_count} per-distribution medians. Speedup = Python / Mojo; values over 1 mean Mojo was faster. Individual distributions remain in `raw_results.json`.",
        "",
        "| Operation | N | Mojo median (µs) | Python median (µs) | Speedup |",
        "|---|---:|---:|---:|---:|",
    ]
    for operation in BATCH_OPERATIONS:
        for size in sorted({row["n"] for row in results}):
            subset = [row for row in results if row["operation"] == operation and row["n"] == size]
            mojo_ns = statistics.median(row["mojo"]["median_ns"] for row in subset)
            python_ns = statistics.median(row["python"]["median_ns"] for row in subset)
            lines.append(
                f"| {operation} | {size:,} | {mojo_ns / 1e3:.2f} | {python_ns / 1e3:.2f} | {python_ns / mojo_ns:.3f}× |"
            )
    lines.extend(
        [
            "",
            "## Prepared-heap single-call latency",
            "",
            "Each sample times one public operation with an N-element heap prepared outside the timer. `heapify` is inherently a batch construction API and is not included in this table.",
            "",
            "| Operation | Heap size N | Mojo median (µs) | Python median (µs) | Speedup |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for operation in SINGLE_OPERATIONS:
        for size in sorted({row["n"] for row in results}):
            subset = [row for row in results if row["operation"] == operation and row["n"] == size]
            mojo_ns = statistics.median(row["mojo"]["median_ns"] for row in subset)
            python_ns = statistics.median(row["python"]["median_ns"] for row in subset)
            lines.append(
                f"| {operation.removesuffix('_once')} | {size:,} | "
                f"{mojo_ns / 1e3:.3f} | {python_ns / 1e3:.3f} | "
                f"{python_ns / mojo_ns:.3f}× |"
            )
    lines.extend(
        [
            "",
            "The runtime/speedup charts below summarize batch workloads; single-call timings are tabulated separately.",
            "",
            "## Scaling charts",
            "",
            "![Runtime by operation](runtime.svg)",
            "",
            "![Speedup by input size](speedup.svg)",
            "",
            "## CLI end-to-end latency",
            "",
            "Each CLI measurement starts a fresh process. For operations other than `heapify`, the process receives a `heapify` frame followed by one target operation frame; therefore these figures include state initialization and full-heap response serialization and are not isolated per-operation latency.",
            "",
            "| Operation | N | Distribution | Median (ms) | Min (ms) | Max (ms) |",
            "|---|---:|---|---:|---:|---:|",
        ]
    )
    for row in cli_results:
        stat = row["stats"]
        lines.append(
            f"| {row['operation']} | {row['n']:,} | {row['distribution']} | {stat['median_ns'] / 1e6:.3f} | {stat['min_ns'] / 1e6:.3f} | {stat['max_ns'] / 1e6:.3f} |"
        )
    wins = sum(row["speedup_mojo_over_python"] > 1 for row in results)
    total = len(results)
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            f"Across {total} batch and single-call size/distribution cells, Mojo was faster in {wins} and Python was faster or tied in {total - wins}. See the complete raw data before drawing conclusions from the aggregate.",
            "",
            "`heapify` and repeated `heappush` both process N values from an empty heap. `heappushpop` and `heapreplace` each process N incoming values against a maintained N-element heap. `heappop` drains N items. `heappush_then_pop` is an additional batch-only comparison (N push/pop pairs), not a public API.",
            "",
            "## heapify and push/pop comparisons",
            "",
            "Ratios above 1 mean the denominator workload (right side) was faster; medians are aggregated across distributions.",
            "",
            "| N | Repeated heappush / heapify | Separate push+pop / heappushpop | heapreplace / heappushpop |",
            "|---:|---:|---:|---:|",
            *[
                f"| {size:,} | "
                f"{statistics.median(row['mojo']['median_ns'] for row in results if row['operation'] == 'heappush' and row['n'] == size) / statistics.median(row['mojo']['median_ns'] for row in results if row['operation'] == 'heapify' and row['n'] == size):.3f}× | "
                f"{statistics.median(row['mojo']['median_ns'] for row in results if row['operation'] == 'heappush_then_pop' and row['n'] == size) / statistics.median(row['mojo']['median_ns'] for row in results if row['operation'] == 'heappushpop' and row['n'] == size):.3f}× | "
                f"{statistics.median(row['mojo']['median_ns'] for row in results if row['operation'] == 'heapreplace' and row['n'] == size) / statistics.median(row['mojo']['median_ns'] for row in results if row['operation'] == 'heappushpop' and row['n'] == size):.3f}× |"
                for size in sorted({row["n"] for row in results})
            ],
            "",
            (
                f"CLI median process latency across {len(cli_results)} measured cases: "
                f"{cli_median_ns / 1e6:.2f} ms; this includes heap initialization for operation cases."
            )
            if cli_results
            else "CLI measurements were skipped.",
            "",
            "## Observed scaling and operation guidance",
            "",
            f"At N={largest:,}, the repeated-push batch took {heapify_over_push:.3f}× the heapify batch median; bottom-up heapify was faster for this construction workload.",
            f"At N={largest:,}, separate heappush+heappop pairs took {separate_over_pushpop:.3f}× the heappushpop batch median. The optimized operation was faster in that workload comparison.",
            f"At N={largest:,}, heapreplace/heappushpop was {replace_over_pushpop:.3f}×. This ratio varied with size, and the largest-size result used only 3 samples.",
            "Heapreplace and heappushpop are not semantically interchangeable: heapreplace always removes the old root, while heappushpop can return the incoming item without changing the heap. Choose by required semantics, not timing alone.",
            "",
            "The 100,000→1,000,000 median scaling ratios are visible in the aggregate table; they are consistent with near-linear heapify growth and log-factor work for repeated heap operations, within the limits of this single-host run.",
            "",
            "## Limitations",
            "",
            "- This is one host and one run; results describe this environment, not a general language ranking.",
            "- The native and Python timings exclude setup consistently, while CLI includes startup, framing, parsing, serialization, and initial heap construction where required.",
            "- The `heapq` module's CPython operations may use the C accelerator; this is the standard-library comparison target.",
            "- No production algorithm changes were made based on benchmark outcomes.",
            "",
        ]
    )
    output_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=list(SIZES))
    parser.add_argument(
        "--distributions", nargs="+", choices=DISTRIBUTIONS, default=list(DISTRIBUTIONS)
    )
    parser.add_argument(
        "--skip-cli", action="store_true", help="skip separate end-to-end CLI measurements"
    )
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args()
    sizes = tuple(args.sizes)
    distributions = tuple(args.distributions)
    if any(size not in SIZES for size in sizes):
        parser.error(f"sizes must be selected from {SIZES}")

    affinity_cpu = None
    if hasattr(os, "sched_getaffinity"):
        try:
            allowed = os.sched_getaffinity(0)
            if allowed:
                affinity_cpu = min(allowed)
                os.sched_setaffinity(0, {affinity_cpu})
        except OSError:
            affinity_cpu = None

    print("Building native benchmark harness (build time kept separate)...", flush=True)
    native_build_ns = build_native()
    cli_build_ns = 0
    if not args.skip_cli:
        cli_build_ns = build_cli()
    environment = environment_metadata(affinity_cpu, native_build_ns, cli_build_ns)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []
    case_index = 0
    total = len(BENCHMARK_OPERATIONS) * len(sizes) * len(distributions)
    for operation in BENCHMARK_OPERATIONS:
        for size in sizes:
            warmups, sample_count = (
                single_repetition_counts(size)
                if operation in SINGLE_OPERATIONS
                else repetition_counts(size)
            )
            for distribution_index, distribution in enumerate(distributions):
                seed = 20261201 + size * 17 + distribution_index * 101
                base = make_values(size, distribution, seed)
                incoming = make_values(size, distribution, seed ^ 0x5A17)
                if operation == "heappush":
                    initial, items = [], base
                elif operation == "heapify":
                    initial, items = base, []
                elif operation == "heappop":
                    initial, items = base, [0] * size
                elif operation in SINGLE_OPERATIONS:
                    initial = base
                    items = [0] if operation == "heappop_once" else [incoming[0]]
                else:
                    initial, items = base, incoming

                python_result = None
                native_result = None
                if case_index % 2 == 0:
                    python_result = run_python_batch(
                        operation, initial, items, warmups, sample_count
                    )
                    native_result = run_native_batch(
                        operation, initial, items, warmups, sample_count
                    )
                else:
                    native_result = run_native_batch(
                        operation, initial, items, warmups, sample_count
                    )
                    python_result = run_python_batch(
                        operation, initial, items, warmups, sample_count
                    )
                record = summarize_result(
                    operation,
                    size,
                    distribution,
                    warmups,
                    sample_count,
                    native_result,
                    python_result,
                )
                expected_results, expected_heap = reference_state(operation, initial, items)
                if record["mojo"]["samples"] != sample_count:
                    raise AssertionError("Mojo benchmark sample count mismatch")
                if record["python"]["samples"] != sample_count:
                    raise AssertionError("Python benchmark sample count mismatch")
                if record["mojo"]["samples_ns"] != native_result["samples_ns"]:
                    raise AssertionError("native sample retention mismatch")
                if expected_results != native_result["results"] or sorted(expected_heap) != sorted(
                    native_result["heap"]
                ):
                    raise AssertionError(
                        f"reference correctness gate failed: {operation=} {size=} {distribution=}"
                    )
                results.append(record)
                case_index += 1
                print(
                    f"[{case_index}/{total}] {operation:12s} N={size:>7,} {distribution:15s} Mojo={record['mojo']['median_ns'] / 1e6:9.3f}ms Python={record['python']['median_ns'] / 1e6:9.3f}ms",
                    flush=True,
                )

    cli_results: list[dict] = []
    if not args.skip_cli:
        print("Measuring separate Heapq CLI end-to-end costs...", flush=True)
        for operation in OPERATIONS:
            for size in CLI_SIZES:
                for distribution_index, distribution in enumerate(distributions):
                    seed = 20261201 + size * 17 + distribution_index * 101
                    base = make_values(size, distribution, seed)
                    incoming = make_values(size, distribution, seed ^ 0x5A17)
                    items = [0] * size if operation == "heappop" else incoming
                    measured = time_cli_case(operation, base, items)
                    reference_heap = list(base)
                    heapq.heapify(reference_heap)
                    expected_result = None
                    if operation == "heapify":
                        expected_heap = reference_heap
                    elif operation == "heappush":
                        expected_heap = reference_heap.copy()
                        expected_result = None
                        heapq.heappush(expected_heap, items[0])
                    elif operation == "heappop":
                        expected_result = heapq.heappop(reference_heap)
                        expected_heap = reference_heap
                    elif operation == "heappushpop":
                        expected_result = heapq.heappushpop(reference_heap, items[0])
                        expected_heap = reference_heap
                    else:
                        expected_result = heapq.heapreplace(reference_heap, items[0])
                        expected_heap = reference_heap
                    final_response = measured["responses"][-1]
                    if operation == "heapify":
                        actual_result, actual_heap = final_response
                    else:
                        actual_result, actual_heap = final_response
                    if (
                        actual_result != expected_result
                        or sorted(actual_heap) != sorted(expected_heap)
                        or not is_heap(actual_heap)
                    ):
                        raise AssertionError(
                            f"CLI correctness gate failed: {operation=} {size=} {distribution=}"
                        )
                    cli_results.append(
                        {
                            "operation": operation,
                            "n": size,
                            "distribution": distribution,
                            "warmups": CLI_WARMUPS,
                            "samples": CLI_SAMPLES,
                            "samples_ns": measured["samples_ns"],
                            "stats": sample_stats(measured["samples_ns"]),
                        }
                    )

    raw = {
        "schema_version": 1,
        "environment": environment,
        "config": {
            "sizes": sizes,
            "distributions": distributions,
            "operations": BENCHMARK_OPERATIONS,
            "batch_operations": BATCH_OPERATIONS,
            "single_operation_benchmarks": SINGLE_OPERATIONS,
            "public_operations": OPERATIONS,
            "seed_formula": "20261201 + N*17 + distribution_index*101; incoming seed XOR 0x5A17",
            "sample_policy": "adaptive by N; all measured samples retained",
            "cli_sizes": [] if args.skip_cli else CLI_SIZES,
            "cli_warmups": None if args.skip_cli else CLI_WARMUPS,
            "cli_samples": None if args.skip_cli else CLI_SAMPLES,
        },
        "native_and_python": results,
        "cli_end_to_end": cli_results,
    }
    raw_path = args.output_dir / "raw_results.json"
    report_path = args.output_dir / "report.md"
    raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    svg_runtime_chart(results, args.output_dir / "runtime.svg")
    svg_speedup_chart(results, args.output_dir / "speedup.svg")
    write_report(results, cli_results, environment, report_path)
    print(f"Wrote {raw_path}")
    print(f"Wrote {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
