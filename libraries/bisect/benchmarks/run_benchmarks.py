#!/usr/bin/env python3
"""Compare in-process Mojo Bisect with CPython 3.12.3's _bisect accelerator."""

from __future__ import annotations

import _bisect
import argparse
import bisect as cpython_bisect
import json
import platform
import random
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH_DIR = Path(__file__).resolve().parent
MOJO_SOURCE = BENCH_DIR / "benchmark.mojo"
MOJO_INCLUDE = ROOT / "libraries/bisect/mojo"
DEFAULT_OUTPUT = BENCH_DIR / "results/bisect_benchmarks.json"
STATUS_OK = 0
OPCODES = {
    "bisect_left": 0x31,
    "bisect_right": 0x32,
    "insort_left_single": 0x33,
    "insort_right_single": 0x34,
    "insort_left_repeated": 0x35,
    "insort_right_repeated": 0x36,
}
SEARCH_SIZES = (10, 1_000, 100_000)
INSERT_SIZES = (10, 1_000, 10_000)
DISTRIBUTIONS = ("beginning", "middle", "end", "random", "duplicate-heavy")
WARMUPS = 3
SAMPLES = 15
SEARCH_QUERY_COUNT = 512
INSERT_QUERY_COUNT = 128
RANDOM_SEED = 20261207


def _frame(body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + body


def _request(opcode: int, initial: list[int], queries: list[int]) -> bytes:
    body = struct.pack(">BIIII", opcode, WARMUPS, SAMPLES, len(initial), len(queries))
    body += b"".join(struct.pack(">q", value) for value in initial)
    body += b"".join(struct.pack(">q", value) for value in queries)
    return _frame(body)


def _parse_response(data: bytes) -> tuple[list[int], list[int], list[int]]:
    if len(data) < 5:
        raise AssertionError("truncated Mojo benchmark response")
    (frame_size,) = struct.unpack_from(">I", data, 0)
    if frame_size != len(data) - 4:
        raise AssertionError("unexpected benchmark response framing")
    body = data[4:]
    if body[0] != STATUS_OK:
        raise RuntimeError(body[1:].decode("utf-8", "replace"))
    offset = 1
    (sample_count,) = struct.unpack_from(">I", body, offset)
    offset += 4
    timings: list[int] = []
    checksums: list[int] = []
    for _ in range(sample_count):
        timing, checksum = struct.unpack_from(">qq", body, offset)
        offset += 16
        timings.append(timing)
        checksums.append(checksum)
    (result_count,) = struct.unpack_from(">I", body, offset)
    offset += 4
    indices = [struct.unpack_from(">q", body, offset + i * 8)[0] for i in range(result_count)]
    offset += result_count * 8
    (final_count,) = struct.unpack_from(">I", body, offset)
    offset += 4
    final_values = [struct.unpack_from(">q", body, offset + i * 8)[0] for i in range(final_count)]
    offset += final_count * 8
    if offset != len(body):
        raise AssertionError("trailing bytes in benchmark response")
    return timings, checksums, [*indices, -1, *final_values]


def _sequence(size: int, duplicate_heavy: bool) -> list[int]:
    if duplicate_heavy:
        return [index // 4 - size // 8 for index in range(size)]
    return [index * 3 - size for index in range(size)]


def _queries(initial: list[int], distribution: str, count: int, seed: int) -> list[int]:
    rng = random.Random(seed)
    if not initial:
        return [0] * count
    low = initial[0]
    high = initial[-1]
    if distribution == "beginning":
        return [low - 1] * count
    if distribution == "middle":
        return [initial[len(initial) // 2]] * count
    if distribution == "end":
        return [high + 1] * count
    if distribution == "duplicate-heavy":
        return [initial[rng.randrange(len(initial))] for _ in range(count)]
    return [rng.randint(low - 1, high + 1) for _ in range(count)]


def _apply_python(
    operation: str, initial: list[int], queries: list[int], warmups: int
) -> tuple[list[int], list[int]]:
    values = list(initial)
    indices: list[int] = []
    if operation == "bisect_left":
        indices = [cpython_bisect.bisect_left(values, query) for query in queries]
    elif operation == "bisect_right":
        indices = [cpython_bisect.bisect_right(values, query) for query in queries]
    elif operation.endswith("_single"):
        query = queries[(warmups + SAMPLES - 1) % len(queries)]
        is_left = operation.startswith("insort_left")
        index = (
            cpython_bisect.bisect_left(values, query)
            if is_left
            else cpython_bisect.bisect_right(values, query)
        )
        indices.append(index)
        (cpython_bisect.insort_left if is_left else cpython_bisect.insort_right)(values, query)
    else:
        is_left = operation.startswith("insort_left")
        insert = cpython_bisect.insort_left if is_left else cpython_bisect.insort_right
        search = cpython_bisect.bisect_left if is_left else cpython_bisect.bisect_right
        for query in queries:
            indices.append(search(values, query))
            insert(values, query)
    return indices, values


def _python_measure(
    operation: str, initial: list[int], queries: list[int]
) -> tuple[list[int], list[int]]:
    timings: list[int] = []
    checksums: list[int] = []
    is_search = operation in ("bisect_left", "bisect_right")
    is_single = operation.endswith("_single")
    is_left = operation.startswith("bisect_left") or operation.startswith("insort_left")
    search = cpython_bisect.bisect_left if is_left else cpython_bisect.bisect_right
    insert = cpython_bisect.insort_left if is_left else cpython_bisect.insort_right

    for iteration in range(WARMUPS + SAMPLES):
        values = initial if is_search else list(initial)
        if is_search:
            started = time.perf_counter_ns()
            checksum = sum(search(values, query) for query in queries)
        elif is_single:
            query = queries[iteration % len(queries)]
            started = time.perf_counter_ns()
            insert(values, query)
            checksum = len(values)
        else:
            started = time.perf_counter_ns()
            for query in queries:
                insert(values, query)
            checksum = len(values)
        elapsed = time.perf_counter_ns() - started
        if iteration >= WARMUPS:
            timings.append(elapsed)
            checksums.append(checksum)
    return timings, checksums


def _cpu_model() -> str:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(errors="replace").splitlines():
            if line.lower().startswith(("model name", "hardware")) and ":" in line:
                return line.split(":", 1)[1].strip()
    return platform.processor() or "unknown"


def _run_case(
    binary: Path, operation: str, initial: list[int], queries: list[int]
) -> dict[str, object]:
    result = subprocess.run(
        [str(binary)],
        input=_request(OPCODES[operation], initial, queries),
        capture_output=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Mojo benchmark failed for {operation}: {result.stderr.decode('utf-8', 'replace')}"
        )
    if result.stderr:
        raise RuntimeError(result.stderr.decode("utf-8", "replace"))

    native_timings, native_checksums, packed_results = _parse_response(result.stdout)
    marker = packed_results.index(-1)
    native_indices = packed_results[:marker]
    native_values = packed_results[marker + 1 :]
    expected_indices, expected_values = _apply_python(operation, initial, queries, WARMUPS)
    if native_indices != expected_indices:
        raise AssertionError(
            f"index correctness gate failed: {operation=} "
            f"{expected_indices[:8]=} {native_indices[:8]=}"
        )
    if native_values != expected_values:
        raise AssertionError(f"mutation correctness gate failed: {operation=}")

    python_timings, python_checksums = _python_measure(operation, initial, queries)
    if native_checksums != python_checksums:
        raise AssertionError(
            f"timed checksum gate failed: {operation=} {python_checksums=} {native_checksums=}"
        )
    return {
        "operation": operation,
        "size": len(initial),
        "query_count": len(queries),
        "native_median_ns": int(statistics.median(native_timings)),
        "python_median_ns": int(statistics.median(python_timings)),
        "native_samples_ns": native_timings,
        "python_samples_ns": python_timings,
        "native_timing_checksum": native_checksums,
        "python_timing_checksum": python_checksums,
        "correctness_gate": "passed",
    }


def _operations(smoke: bool) -> list[tuple[str, int]]:
    search_sizes = (10, 1000) if smoke else SEARCH_SIZES
    insert_sizes = (10, 100) if smoke else INSERT_SIZES
    operations = [(name, size) for name in ("bisect_left", "bisect_right") for size in search_sizes]
    operations += [
        (f"insort_{side}_{mode}", size)
        for side in ("left", "right")
        for mode in ("single", "repeated")
        for size in insert_sizes
    ]
    return operations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--smoke", action="store_true", help="run a small correctness/timing smoke matrix"
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise SystemExit("Bisect benchmarks require CPython 3.12.3 in the active Pixi environment")
    if cpython_bisect.bisect_left is not _bisect.bisect_left:
        raise SystemExit("CPython bisect is not using the _bisect C accelerator")
    mojo = shutil.which("mojo")
    if mojo is None:
        raise SystemExit("Mojo compiler not found; run this through the Bisect Pixi environment")
    version = subprocess.run([mojo, "--version"], capture_output=True, text=True, check=True)
    mojo_version = (version.stdout + version.stderr).strip()
    if mojo_version != "Mojo 1.2.0 (2016d0cd)":
        raise SystemExit(f"benchmark requires Mojo 1.2.0 (2016d0cd), got {mojo_version}")

    with tempfile.TemporaryDirectory(prefix="pyromojo-bisect-bench-") as temp_dir:
        binary = Path(temp_dir) / "bisect_benchmark"
        build = subprocess.run(
            [mojo, "build", str(MOJO_SOURCE), "-I", str(MOJO_INCLUDE), "-o", str(binary)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if build.returncode != 0:
            raise RuntimeError(f"Mojo benchmark build failed:\n{build.stdout}\n{build.stderr}")

        records: list[dict[str, object]] = []
        for operation, size in _operations(args.smoke):
            is_search = operation in ("bisect_left", "bisect_right")
            query_count = 32 if args.smoke else SEARCH_QUERY_COUNT
            if operation.endswith("_repeated"):
                query_count = 16 if args.smoke else INSERT_QUERY_COUNT
            for distribution in DISTRIBUTIONS:
                duplicate_data = distribution == "duplicate-heavy"
                case_initial = _sequence(size, duplicate_data)
                seed = RANDOM_SEED + size + sum(distribution.encode()) + sum(operation.encode())
                queries = _queries(case_initial, distribution, query_count, seed)
                if not is_search and size > 10_000 and not args.smoke:
                    continue
                record = _run_case(binary, operation, case_initial, queries)
                record["distribution"] = distribution
                record["seed"] = seed
                records.append(record)
                print(
                    f"{operation:24s} n={size:6d} {distribution:16s} "
                    f"Mojo={record['native_median_ns']} ns CPython={record['python_median_ns']} ns",
                    flush=True,
                )

    output = {
        "environment": {
            "cpu": _cpu_model(),
            "os": platform.platform(),
            "python": sys.version,
            "mojo": mojo_version,
            "warmups": WARMUPS,
            "samples": SAMPLES,
            "seed_base": RANDOM_SEED,
            "timing": (
                "perf_counter_ns around API loop only; per-sample list setup/copies "
                "are outside timed regions"
            ),
            "search_and_insertion_reported_separately": True,
            "cpython_accelerator_verified": True,
            "process_startup_and_protocol_excluded_from_timing": True,
        },
        "records": records,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(f"wrote {len(records)} correctness-gated records to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
