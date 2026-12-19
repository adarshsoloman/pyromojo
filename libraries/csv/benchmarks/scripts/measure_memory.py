#!/usr/bin/env python3
"""Measure process-level peak RSS for selected CSV workloads.

Each measurement launches exactly one benchmark driver child in a fresh helper
process and reports that child's peak resident set size via
``getrusage(RUSAGE_CHILDREN).ru_maxrss`` (Linux: KiB). Run-once workloads
(reps=1, warmups=0, samples=1) are used so timing loops do not dominate memory.

Usage:
    .venv/bin/python libraries/csv/benchmarks/scripts/measure_memory.py \
        --output libraries/csv/benchmarks/results/memory.json

The script builds the pinned Mojo benchmark driver and invokes exact
CPython 3.12.3 for the comparison driver. Custom field-size cases are
validated byte-for-byte before measurement; row-growth cases come from the
already validated benchmark campaign.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BENCH = ROOT / "libraries/csv/benchmarks"
SCRIPTS = BENCH / "scripts"
DATASET = BENCH / "datasets/workloads.bin"
MOJO_INCLUDE = ROOT / "libraries/csv/mojo"
MOJO_DRIVER = BENCH / "mojo/benchmark_csv.mojo"
PYTHON_DRIVER = BENCH / "python/benchmark_csv.py"
ORACLE = Path("/usr/bin/python3.12")
DEFAULT_OUTPUT = BENCH / "results/memory.json"

sys.path.insert(0, str(SCRIPTS))

import workloads as W  # noqa: E402


def _find_mojo() -> Path:
    candidates = [ROOT / ".pixi/envs/default/bin/mojo", os.environ.get("MOJO")]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if not path.is_file():
            continue
        probe = subprocess.run([str(path), "--version"], capture_output=True, text=True, timeout=30)
        if probe.returncode == 0 and (probe.stdout + probe.stderr).strip() == (
            "Mojo 1.2.0 (2016d0cd)"
        ):
            return path
    raise SystemExit("pinned Mojo 1.2.0 (2016d0cd) not found")


def _build_binary(mojo: Path, output: Path) -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("MODULAR_HOME", str(Path(mojo).resolve().parents[1] / "share/max"))
    result = subprocess.run(
        [
            str(mojo),
            "build",
            str(MOJO_DRIVER),
            "-I",
            str(MOJO_INCLUDE),
            "-o",
            str(output),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
        timeout=1200,
    )
    if result.returncode != 0:
        raise SystemExit(
            f"failed to build benchmark driver:\n{result.stdout[-4000:]}\n{result.stderr[-4000:]}"
        )
    return env


def _driver_command(impl: str, binary: Path, dataset: Path) -> list[str]:
    if impl == "mojo":
        return [str(binary)]
    if impl == "python":
        return [str(ORACLE), str(PYTHON_DRIVER), str(dataset)]
    raise ValueError(impl)


def _measure_one(impl: str, binary: Path, dataset: Path, timeout: int) -> dict:
    """Run one measurement in a fresh wrapper process (single child child)."""
    helper = Path(__file__).resolve()
    result = subprocess.run(
        [
            sys.executable,
            str(helper),
            "--child",
            impl,
            "--binary",
            str(binary),
            "--dataset",
            str(dataset),
            "--timeout",
            str(timeout),
        ],
        capture_output=True,
        text=True,
        timeout=timeout + 60,
    )
    if result.returncode != 0:
        raise SystemExit(f"memory child failed ({result.returncode}):\n{result.stderr[-4000:]}")
    return json.loads(result.stdout.strip().splitlines()[-1])


def _child(impl: str, binary: Path, dataset: Path, timeout: int) -> int:
    command = _driver_command(impl, binary, dataset)
    with dataset.open("rb") as stream:
        result = subprocess.run(
            command,
            stdin=stream,
            capture_output=True,
            timeout=timeout,
        )
    if result.returncode != 0:
        sys.stderr.write(result.stderr.decode(errors="replace"))
        return result.returncode
    peak_kib = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    print(json.dumps({"impl": impl, "peak_rss_kib": peak_kib}))
    return 0


def _validation_result_length(dataset: Path, binary: Path, timeout: int) -> int:
    """Run both validators, require exact match, and return result byte length."""
    with dataset.open("rb") as stream:
        mojo_run = subprocess.run(
            [str(binary), "--validate"],
            stdin=stream,
            capture_output=True,
            timeout=timeout,
        )
    py_run = subprocess.run(
        [str(ORACLE), str(PYTHON_DRIVER), str(dataset), "--validate"],
        capture_output=True,
        timeout=timeout,
    )
    if mojo_run.returncode != 0 or py_run.returncode != 0:
        raise SystemExit(
            "custom memory workload validation failed: "
            f"mojo={mojo_run.returncode} python={py_run.returncode}\n"
            f"{mojo_run.stderr.decode(errors='replace')[-2000:]}\n"
            f"{py_run.stderr.decode(errors='replace')[-2000:]}"
        )
    if mojo_run.stdout != py_run.stdout:
        raise SystemExit("custom memory workload validation streams differ")
    data = py_run.stdout
    offset = 8  # magic
    count = int.from_bytes(data[offset : offset + 4], "big")
    offset += 4
    if count != 1:
        raise SystemExit("custom memory validation stream count != 1")
    id_len = int.from_bytes(data[offset : offset + 4], "big")
    offset += 4 + id_len
    return int.from_bytes(data[offset : offset + 4], "big")


def _encode_rows_for_memory(field_length: int, count: int) -> tuple[bytes, int]:
    field = "a" * field_length
    out = bytearray()
    out += count.to_bytes(4, "big")
    raw = field.encode("utf-8")
    for _ in range(count):
        out += (1).to_bytes(4, "big")
        out += len(raw).to_bytes(4, "big")
        out += raw
    return bytes(out), count * len(raw)


def _memory_field_workload(op: int, field_length: int, count: int) -> W.Workload:
    dialect = W.Dialect()
    identifier = f"memory-{'parse' if op == W.OP_PARSE else 'write'}-field-{field_length}"
    if op == W.OP_PARSE:
        field = "a" * field_length
        text = (field + "\r\n") * count
        payload = text.encode("utf-8")
        input_bytes = len(payload)
    else:
        payload, input_bytes = _encode_rows_for_memory(field_length, count)
    return W.Workload(
        id=identifier,
        profile=f"field-size-{field_length}",
        operation="parse_csv" if op == W.OP_PARSE else "write_csv",
        op=op,
        dialect=dialect,
        reps=1,
        warmups=0,
        samples=1,
        payload=payload,
        row_count=count,
        seed=0x5EED,
        input_bytes=input_bytes,
    )


def _write_single_dataset(workload: W.Workload, path: Path) -> None:
    W.write_dataset([workload], path)


def _load_result_lengths(results_path: Path, workloads: list[W.Workload]) -> dict[str, int]:
    if not results_path.is_file():
        return {}
    document = json.loads(results_path.read_text(encoding="utf-8"))
    return {
        entry["id"]: int(entry["output_bytes"])
        for entry in document.get("workloads", [])
        if entry["id"] in {workload.id for workload in workloads}
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.overwrite:
        raise SystemExit(f"output exists (pass --overwrite to replace): {args.output}")

    if not ORACLE.is_file():
        raise SystemExit("CPython 3.12.3 oracle not found at /usr/bin/python3.12")
    oracle_probe = subprocess.run(
        [str(ORACLE), "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if oracle_probe.stdout.strip() != "3.12.3":
        raise SystemExit(f"unexpected oracle version: {oracle_probe.stdout!r}")

    mojo = _find_mojo()
    all_workloads = W.read_dataset(DATASET)
    by_id = {workload.id: workload for workload in all_workloads}
    output_lengths = _load_result_lengths(BENCH / "results/optimized.json", all_workloads)

    selected_ids = [
        "parse-mixed-10000",
        "parse-mixed-100000",
        "parse-mixed-500000",
        "parse-mixed-1000000",
        "write-simple-10000",
        "write-simple-100000",
        "write-simple-500000",
        "write-simple-1000000",
        "parse-long",
        "parse-wide",
        "parse-narrow",
        "write-wide-minimal",
    ]
    missing = [identifier for identifier in selected_ids if identifier not in by_id]
    if missing:
        raise SystemExit(f"dataset missing memory workloads: {missing}")

    with tempfile.TemporaryDirectory(prefix="pyromojo-csv-memory-") as temp_name:
        temp_dir = Path(temp_name)
        binary = temp_dir / "benchmark_csv"
        env = _build_binary(mojo, binary)
        _ = env  # build environment already used; driver runs in child

        empty_workloads: list[W.Workload] = []
        empty_dataset = temp_dir / "empty.bin"
        W.write_dataset(empty_workloads, empty_dataset)
        baselines = {
            impl: _measure_one(impl, binary, empty_dataset, args.timeout)["peak_rss_kib"]
            for impl in ("mojo", "python")
        }

        measurements: list[dict] = []

        def record(workload: W.Workload, output_bytes: int, source: str) -> None:
            dataset = temp_dir / f"{workload.id}.bin"
            run_once = W.Workload(
                id=workload.id,
                profile=workload.profile,
                operation=workload.operation,
                op=workload.op,
                dialect=workload.dialect,
                reps=1,
                warmups=0,
                samples=1,
                payload=workload.payload,
                row_count=workload.row_count,
                seed=workload.seed,
                input_bytes=workload.input_bytes,
            )
            _write_single_dataset(run_once, dataset)
            peaks = {}
            for impl in ("mojo", "python"):
                peaks[impl] = _measure_one(impl, binary, dataset, args.timeout)["peak_rss_kib"]
            measurements.append(
                {
                    "id": workload.id,
                    "operation": workload.operation,
                    "profile": workload.profile,
                    "row_count": workload.row_count,
                    "input_bytes": workload.input_bytes,
                    "payload_bytes": workload.payload_bytes,
                    "output_bytes": output_bytes,
                    "peak_rss_kib": peaks,
                    "incremental_peak_rss_kib": {
                        impl: peaks[impl] - baselines[impl] for impl in peaks
                    },
                    "correctness": source,
                }
            )
            print(
                f"memory {workload.id}: mojo={peaks['mojo']} KiB python={peaks['python']} KiB",
                flush=True,
            )

        for identifier in selected_ids:
            workload = by_id[identifier]
            record(
                workload,
                output_lengths.get(identifier, 0),
                "validated benchmark campaign (optimized.json)",
            )

        # Controlled field-size sweep: 5,000 single-field rows, field len 16 vs 256.
        for op in (W.OP_PARSE, W.OP_WRITE):
            for field_length in (16, 256):
                workload = _memory_field_workload(op, field_length, 5000)
                dataset = temp_dir / f"{workload.id}.bin"
                _write_single_dataset(workload, dataset)
                output_bytes = _validation_result_length(dataset, binary, args.timeout)
                record(workload, output_bytes, "exact byte validation in measure_memory.py")

        result = {
            "meta": {
                "report_version": 1,
                "method": (
                    "Linux ru_maxrss KiB via getrusage(RUSAGE_CHILDREN) inside a "
                    "fresh helper process for exactly one driver child per "
                    "measurement; run-once workload (reps=1, warmups=0, samples=1); "
                    "process peak RSS includes interpreter/runtime, dataset buffer, "
                    "prepared inputs, and output"
                ),
                "baseline_dataset": "empty dataset (magic, zero payloads/workloads)",
                "timestamp_utc": datetime.now(UTC).isoformat(),
                "os": platform.platform(),
                "mojo_version": "Mojo 1.2.0 (2016d0cd)",
                "cpython_version": "Python 3.12.3 at /usr/bin/python3.12",
                "pixi": "unavailable in the benchmark shell; no solve/install performed",
            },
            "baseline_peak_rss_kib": baselines,
            "measurements": measurements,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.output}", flush=True)
    return 0


if __name__ == "__main__":
    if "--child" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--child", required=True, choices=["mojo", "python"])
        parser.add_argument("--binary", type=Path, required=True)
        parser.add_argument("--dataset", type=Path, required=True)
        parser.add_argument("--timeout", type=int, default=1200)
        child_args = parser.parse_args()
        raise SystemExit(
            _child(
                child_args.child,
                child_args.binary,
                child_args.dataset,
                child_args.timeout,
            )
        )
    raise SystemExit(main())
