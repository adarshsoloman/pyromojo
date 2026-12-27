#!/usr/bin/env python3
"""Measure fresh-process peak RSS for selected regex benchmark workloads.

Each measurement runs a helper process that launches exactly one benchmark
driver child and reads ``resource.getrusage(RUSAGE_CHILDREN).ru_maxrss``
(Linux: KiB). Prepare-only baselines omit pattern compilation and execution and
load the input string; incremental peak = operation peak - prepare peak for the
same implementation. Raw peaks include the driver runtime baseline (Python
interpreter or native binary) and are not a fixed memory limit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import resource
import statistics
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

import bench_common as C  # noqa: E402
import workloads as W  # noqa: E402

DEFAULT_OUTPUT = BENCH / "results" / "memory.json"
VALIDATION_MAGIC = b"PMR5VAL1"


def _child_command(impl: str, driver: Path, dataset: Path) -> list[str]:
    if impl == "mojo":
        return [str(driver)]
    if impl == "cpython":
        return [str(C.ORACLE_PYTHON), "-B", str(C.PYTHON_DRIVER), str(dataset)]
    raise ValueError(impl)


def _child(impl: str, driver: Path, dataset: Path) -> int:
    command = _child_command(impl, driver, dataset)
    if impl == "mojo":
        with dataset.open("rb") as stream:
            result = subprocess.run(
                command,
                stdin=stream,
                capture_output=True,
                timeout=1200,
            )
    else:
        result = subprocess.run(command, capture_output=True, timeout=1200)
    if result.returncode != 0:
        sys.stderr.write(result.stderr.decode("utf-8", "replace"))
        return result.returncode
    peak_kib = int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    stdout = result.stdout.decode("utf-8", "replace")
    _, parsed = C.parse_timing_text(stdout, impl)
    print(
        json.dumps(
            {
                "impl": impl,
                "peak_rss_kib": peak_kib,
                "results": parsed,
            },
            sort_keys=True,
        )
    )
    return 0


def _measure_one(impl: str, driver: Path, dataset: Path, timeout: int = 1200) -> dict[str, Any]:
    helper = Path(__file__).resolve()
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(helper),
            "--child",
            "--impl",
            impl,
            "--driver",
            str(driver),
            "--dataset",
            str(dataset),
        ],
        capture_output=True,
        text=True,
        timeout=timeout + 120,
    )
    if result.returncode != 0:
        raise SystemExit(
            f"memory helper failed for {impl} ({result.returncode}):\n{result.stderr[-3000:]}"
        )
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1])


def _measure_repeated(impl: str, driver: Path, dataset: Path, repeats: int) -> dict[str, Any]:
    peaks: list[int] = []
    results: dict[str, Any] = {}
    for _ in range(repeats):
        sample = _measure_one(impl, driver, dataset)
        peaks.append(int(sample["peak_rss_kib"]))
        current = {key: int(value["checksum"]) for key, value in sample["results"].items()}
        previous = {key: int(value["checksum"]) for key, value in results.items()}
        if results and current != previous:
            raise SystemExit(f"memory guard results changed across fresh processes for {impl}")
        results = sample["results"]
    median_peak = int(round(statistics.median(peaks)))
    return {
        "peak_rss_kib": median_peak,
        "peak_rss_kib_samples": peaks,
        "peak_rss_kib_min": min(peaks),
        "peak_rss_kib_max": max(peaks),
        "results": results,
    }


def _validation_compare(driver: Path, dataset_path: Path, dataset_bytes: bytes) -> dict[str, Any]:
    mojo_run = subprocess.run(
        [str(driver), "--validate"],
        input=dataset_bytes,
        capture_output=True,
        timeout=1200,
    )
    py_run = subprocess.run(
        [
            str(C.ORACLE_PYTHON),
            "-B",
            str(C.PYTHON_DRIVER),
            str(dataset_path),
            "--validate",
        ],
        capture_output=True,
        timeout=1200,
    )
    if mojo_run.returncode != 0:
        raise SystemExit(
            f"Mojo memory validation failed:\n{mojo_run.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    if py_run.returncode != 0:
        raise SystemExit(
            f"CPython memory validation failed:\n{py_run.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    if mojo_run.stdout != py_run.stdout:
        raise SystemExit(
            "memory dataset validation mismatch: "
            f"mojo={len(mojo_run.stdout)} cpython={len(py_run.stdout)} bytes"
        )
    return {
        "matched": True,
        "bytes": len(mojo_run.stdout),
        "sha256": hashlib.sha256(mojo_run.stdout).hexdigest(),
    }


def main() -> int:
    argv = sys.argv[1:]
    if argv and "--child" in argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--child", action="store_true")
        parser.add_argument("--impl", choices=["mojo", "cpython"], required=True)
        parser.add_argument("--driver", required=True)
        parser.add_argument("--dataset", required=True)
        args = parser.parse_args(argv)
        return _child(args.impl, Path(args.driver), Path(args.dataset))

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--label", default="baseline")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        raise SystemExit("--repeats must be >= 1")
    output = Path(args.output)
    if output.exists() and not args.overwrite:
        raise SystemExit(f"refusing to overwrite existing memory result {output}; pass --overwrite")
    environment = C.environment_info()
    if not environment["mojo_version"] or not environment["cpython_version"]:
        raise SystemExit("pinned toolchain verification failed")

    workloads = W.memory_workloads()
    by_id = {workload.id: workload for workload in workloads}

    with tempfile.TemporaryDirectory(prefix="mojo-re-mem-") as temp_name:
        temp = Path(temp_name)
        driver = C.build_mojo_driver(temp / "regex_benchmark")
        dataset_path = temp / "memory.bin"
        manifest_path = temp / "memory.manifest.json"
        manifest = C.run_generator("memory", dataset_path, manifest_path)
        dataset_bytes = dataset_path.read_bytes()
        if manifest["dataset_sha256"] != hashlib.sha256(dataset_bytes).hexdigest():
            raise SystemExit("memory dataset sha256 mismatch against manifest")
        validation = _validation_compare(driver, dataset_path, dataset_bytes)

        empty_path = temp / "empty.bin"
        W.write_dataset(empty_path, [])
        empty_baseline: dict[str, Any] = {}
        for impl in ("mojo", "cpython"):
            result = _measure_repeated(impl, driver, empty_path, args.repeats)
            if result["results"]:
                raise SystemExit("empty dataset produced workload results")
            empty_baseline[impl] = {
                "peak_rss_kib": result["peak_rss_kib"],
                "peak_rss_kib_samples": result["peak_rss_kib_samples"],
            }

        cases: list[dict[str, Any]] = []
        for meta in manifest["workloads"]:
            identifier = meta["id"]
            workload = by_id[identifier]
            prep_workload = W.prepare_only_workload(workload)
            prep_path = temp / f"{identifier}__prep.bin"
            op_path = temp / f"{identifier}__op.bin"
            W.write_dataset(prep_path, [prep_workload])
            W.write_dataset(op_path, [workload])
            measured: dict[str, Any] = {"mojo": {}, "cpython": {}}
            checksums: dict[str, int] = {}
            for impl in ("mojo", "cpython"):
                prep_result = _measure_repeated(impl, driver, prep_path, args.repeats)
                op_result = _measure_repeated(impl, driver, op_path, args.repeats)
                if len(op_result["results"]) != 1:
                    raise SystemExit(f"{identifier}/{impl}: expected one operation workload result")
                op_entry = op_result["results"][identifier]
                checksums[impl] = op_entry["checksum"]
                measured[impl] = {
                    "prepare_peak_rss_kib": prep_result["peak_rss_kib"],
                    "prepare_peak_rss_kib_samples": prep_result["peak_rss_kib_samples"],
                    "operation_peak_rss_kib": op_result["peak_rss_kib"],
                    "operation_peak_rss_kib_samples": op_result["peak_rss_kib_samples"],
                    "incremental_peak_rss_kib": (
                        op_result["peak_rss_kib"] - prep_result["peak_rss_kib"]
                    ),
                    "guard_checksum": op_entry["checksum"],
                }
            if checksums["mojo"] != checksums["cpython"]:
                raise SystemExit(
                    f"{identifier}: memory run checksum mismatch "
                    f"mojo={checksums['mojo']} cpython={checksums['cpython']}"
                )
            case = {
                "id": identifier,
                "operation": meta["operation"],
                "category": meta["category"],
                "input_codepoints": meta.get("input_codepoints"),
                "input_bytes": meta.get("input_bytes"),
                "pattern_codepoints": meta.get("pattern_codepoints"),
                "pattern_bytes": meta.get("pattern_bytes"),
                "pattern_groups": meta.get("pattern_groups"),
                "reps": meta.get("reps"),
                "notes": meta.get("notes", ""),
                "guard_checksum": checksums["mojo"],
                "mojo": measured["mojo"],
                "cpython": measured["cpython"],
            }
            if meta["operation"] == "sub":
                case["output_bytes"] = checksums["mojo"]
            cases.append(case)
            print(
                f"{identifier}: mojo {measured['mojo']['operation_peak_rss_kib']} KiB "
                f"(delta {measured['mojo']['incremental_peak_rss_kib']}), "
                f"cpython {measured['cpython']['operation_peak_rss_kib']} KiB "
                f"(delta {measured['cpython']['incremental_peak_rss_kib']})"
            )

    document = {
        "format": "pyromojo-re-bench-memory-v1",
        "label": args.label,
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "environment": environment,
        "dataset": {
            "set": "memory",
            "workload_count": len(cases),
            "sha256": manifest["dataset_sha256"],
            "bytes": len(dataset_bytes),
            "validation": validation,
        },
        "methodology": {
            "measurement": (
                "Linux resource.getrusage(RUSAGE_CHILDREN).ru_maxrss in a fresh "
                "helper process with exactly one driver child per sample; "
                "units KiB. Each peak is the median of repeated fresh-process "
                "measurements (default 3); all samples are recorded."
            ),
            "prepare_baseline": (
                "prepare_only driver workload loads the input string and pattern "
                "record but does not compile or execute; pattern strings are "
                "already present in the parsed dataset for both drivers."
            ),
            "incremental": (
                "operation_peak_rss_kib - prepare_peak_rss_kib for the same implementation."
            ),
            "limitations": (
                "Raw peaks include each runtime's process baseline (Python interpreter "
                "or native binary) and dataset loading; raw Mojo and CPython peaks are "
                "not directly interchangeable. Incremental peaks are approximate "
                "high-water differences from fresh processes and can be slightly "
                "negative for small allocations because of process RSS noise; they "
                "are not internal allocation counts. MAX_OUTPUT_BYTES is a logical "
                "guard, not an RSS ceiling."
            ),
        },
        "empty_process_baseline": empty_baseline,
        "cases": cases,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {output} ({len(cases)} memory cases)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
