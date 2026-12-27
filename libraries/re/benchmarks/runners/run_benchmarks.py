#!/usr/bin/env python3
"""Run the mojo_re benchmark campaign against CPython 3.12.3.

Pipeline:
1. Generate the deterministic dataset and manifest with CPython 3.12.3.
2. Build the native Mojo benchmark driver with pinned Mojo 1.2.0.
3. Run both drivers in validation mode and require identical canonical output.
4. Run both timing drivers ``--runs`` times sequentially (no overlap).
5. Require identical guard checksums and sample counts, compute identical
   statistics, and write a machine-readable result document.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import struct
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bench_common as C  # noqa: E402

DEFAULT_OUTPUT = C.BENCH / "results" / "baseline.json"
VALIDATION_MAGIC = b"PMR5VAL1"


def _parse_validation(data: bytes) -> list[tuple[str, bytes]]:
    if len(data) < 16 or data[:8] != VALIDATION_MAGIC:
        raise SystemExit("validation stream: bad magic or truncated header")
    offset = 8
    count = struct.unpack_from(">q", data, offset)[0]
    offset += 8
    if count < 0:
        raise SystemExit("validation stream: negative workload count")
    records: list[tuple[str, bytes]] = []
    for _ in range(count):
        if offset + 8 > len(data):
            raise SystemExit("validation stream: truncated id length")
        id_len = struct.unpack_from(">q", data, offset)[0]
        offset += 8
        if id_len < 0 or offset + id_len > len(data):
            raise SystemExit("validation stream: truncated id")
        identifier = data[offset : offset + id_len].decode("utf-8")
        offset += id_len
        if offset + 8 > len(data):
            raise SystemExit("validation stream: truncated result length")
        result_len = struct.unpack_from(">q", data, offset)[0]
        offset += 8
        if result_len < 0 or offset + result_len > len(data):
            raise SystemExit("validation stream: truncated result")
        payload = data[offset : offset + result_len]
        offset += result_len
        records.append((identifier, payload))
    if offset != len(data):
        raise SystemExit("validation stream: trailing bytes")
    return records


def _run_validation(
    driver: Path,
    dataset_path: Path,
    dataset_bytes: bytes,
    temp: Path,
) -> tuple[bytes, dict[str, Any]]:
    mojo_result = subprocess.run(
        [str(driver), "--validate"],
        input=dataset_bytes,
        capture_output=True,
        timeout=1200,
    )
    if mojo_result.returncode != 0:
        raise SystemExit(
            f"Mojo validation failed ({mojo_result.returncode}):\n"
            f"{mojo_result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    python_result = subprocess.run(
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
    if python_result.returncode != 0:
        raise SystemExit(
            f"CPython validation failed ({python_result.returncode}):\n"
            f"{python_result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    mojo_bytes = mojo_result.stdout
    python_bytes = python_result.stdout
    if mojo_bytes != python_bytes:
        limit = min(len(mojo_bytes), len(python_bytes))
        first = next(
            (index for index in range(limit) if mojo_bytes[index] != python_bytes[index]),
            limit,
        )
        raise SystemExit(
            "validation mismatch: "
            f"mojo={len(mojo_bytes)} bytes, cpython={len(python_bytes)} bytes, "
            f"first difference at byte {first}"
        )
    records = _parse_validation(mojo_bytes)
    ids = [identifier for identifier, _ in records]
    if len(ids) != len(set(ids)):
        raise SystemExit("validation stream: duplicate workload id")
    info = {
        "matched": True,
        "workload_count": len(records),
        "bytes": len(mojo_bytes),
        "sha256": hashlib.sha256(mojo_bytes).hexdigest(),
        "mojo_bytes": len(mojo_bytes),
        "cpython_bytes": len(python_bytes),
    }
    return mojo_bytes, info


def _run_driver(
    implementation: str,
    driver: Path,
    dataset_path: Path,
    dataset_bytes: bytes,
) -> tuple[dict[str, Any], float]:
    start = time.perf_counter()
    if implementation == "mojo":
        result = subprocess.run(
            [str(driver)],
            input=dataset_bytes,
            capture_output=True,
            timeout=1800,
        )
        stdout = result.stdout.decode("utf-8", "replace")
    else:
        result = subprocess.run(
            [
                str(C.ORACLE_PYTHON),
                "-B",
                str(C.PYTHON_DRIVER),
                str(dataset_path),
            ],
            capture_output=True,
            timeout=1800,
        )
        stdout = result.stdout.decode("utf-8", "replace")
    elapsed = time.perf_counter() - start
    if result.returncode != 0:
        raise SystemExit(
            f"{implementation} timing driver failed ({result.returncode}):\n"
            f"{stdout[-2000:]}\n"
            f"{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    _, parsed = C.parse_timing_text(stdout, implementation)
    return parsed, elapsed


def _stats(
    all_samples: list[int],
    per_run_samples: list[list[int]],
    *,
    reps: int,
    input_bytes: int | None,
    input_codepoints: int | None,
    operation: str,
) -> dict[str, Any]:
    if not all_samples:
        raise SystemExit("no timing samples")
    median_ns = statistics.median(all_samples)
    mean_ns = statistics.fmean(all_samples)
    stdev_ns = statistics.stdev(all_samples) if len(all_samples) > 1 else 0.0
    per_run_medians = [statistics.median(run) for run in per_run_samples]
    latency_per_op = median_ns / reps if reps > 0 else None
    ops_per_second = (reps * 1_000_000_000.0 / median_ns) if reps > 0 and median_ns > 0 else None
    bytes_per_second = None
    chars_per_second = None
    if (
        ops_per_second is not None
        and input_bytes is not None
        and operation not in {"compile", "escape", "prepare_only", "compile_search"}
    ):
        bytes_per_second = input_bytes * ops_per_second
    if (
        ops_per_second is not None
        and input_codepoints is not None
        and operation not in {"compile", "escape", "prepare_only", "compile_search"}
    ):
        chars_per_second = input_codepoints * ops_per_second
    return {
        "samples_ns": all_samples,
        "per_run_samples_ns": per_run_samples,
        "per_run_median_ns": per_run_medians,
        "median_ns": median_ns,
        "min_ns": min(all_samples),
        "max_ns": max(all_samples),
        "mean_ns": mean_ns,
        "stdev_ns": stdev_ns,
        "coefficient_of_variation": (stdev_ns / mean_ns if mean_ns > 0 else None),
        "median_latency_ns_per_operation": latency_per_op,
        "operations_per_second": ops_per_second,
        "input_bytes_per_second": bytes_per_second,
        "input_codepoints_per_second": chars_per_second,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--label", default="baseline")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--set", dest="set_name", choices=["timing"], default="timing")
    args = parser.parse_args()
    if args.runs < 1:
        raise SystemExit("--runs must be >= 1")
    output = Path(args.output)
    if output.exists() and not args.overwrite:
        raise SystemExit(f"refusing to overwrite existing result {output}; pass --overwrite")

    environment = C.environment_info()
    if not environment["mojo_version"] or not environment["cpython_version"]:
        raise SystemExit("pinned toolchain verification failed")

    with tempfile.TemporaryDirectory(prefix="mojo-re-bench-") as temp_name:
        temp = Path(temp_name)
        driver = C.build_mojo_driver(temp / "regex_benchmark")
        dataset_path = temp / "dataset.bin"
        manifest_path = temp / "manifest.json"
        manifest = C.run_generator(args.set_name, dataset_path, manifest_path)
        dataset_bytes = dataset_path.read_bytes()
        if manifest["dataset_sha256"] != hashlib.sha256(dataset_bytes).hexdigest():
            raise SystemExit("dataset sha256 mismatch against manifest")
        workload_metadata = {item["id"]: item for item in manifest["workloads"]}
        expected_ids = [item["id"] for item in manifest["workloads"]]
        if len(expected_ids) != len(set(expected_ids)):
            raise SystemExit("manifest contains duplicate workload ids")

        _, validation_info = _run_validation(driver, dataset_path, dataset_bytes, temp)
        if validation_info["workload_count"] != len(expected_ids):
            raise SystemExit(
                "validation workload count does not match manifest: "
                f"{validation_info['workload_count']} != {len(expected_ids)}"
            )

        mojo_runs: list[dict[str, Any]] = []
        cpython_runs: list[dict[str, Any]] = []
        mojo_wall: list[float] = []
        cpython_wall: list[float] = []
        checksums: dict[str, int] = {}
        for run_index in range(args.runs):
            mojo_result, mojo_elapsed = _run_driver("mojo", driver, dataset_path, dataset_bytes)
            cpython_result, cpython_elapsed = _run_driver(
                "cpython", driver, dataset_path, dataset_bytes
            )
            mojo_wall.append(mojo_elapsed)
            cpython_wall.append(cpython_elapsed)
            if set(mojo_result) != set(expected_ids):
                raise SystemExit(f"mojo run {run_index + 1}: workload id set mismatch")
            if set(cpython_result) != set(expected_ids):
                raise SystemExit(f"cpython run {run_index + 1}: workload id set mismatch")
            for identifier in expected_ids:
                meta = workload_metadata[identifier]
                expected_samples = int(meta["samples"])
                if len(mojo_result[identifier]["samples"]) != expected_samples:
                    raise SystemExit(
                        f"{identifier}: mojo sample count mismatch in run {run_index + 1}"
                    )
                if len(cpython_result[identifier]["samples"]) != expected_samples:
                    raise SystemExit(
                        f"{identifier}: cpython sample count mismatch in run {run_index + 1}"
                    )
                mojo_checksum = mojo_result[identifier]["checksum"]
                python_checksum = cpython_result[identifier]["checksum"]
                if mojo_checksum != python_checksum:
                    raise SystemExit(
                        f"{identifier}: checksum mismatch in run {run_index + 1}: "
                        f"mojo={mojo_checksum} cpython={python_checksum}"
                    )
                if identifier in checksums and checksums[identifier] != mojo_checksum:
                    raise SystemExit(f"{identifier}: checksum changed across runs")
                checksums[identifier] = mojo_checksum
            mojo_runs.append(mojo_result)
            cpython_runs.append(cpython_result)
            print(
                f"run {run_index + 1}/{args.runs}: "
                f"mojo={mojo_elapsed:.2f}s cpython={cpython_elapsed:.2f}s"
            )

        results: dict[str, Any] = {}
        for identifier in expected_ids:
            meta = workload_metadata[identifier]
            mojo_per_run = [run[identifier]["samples"] for run in mojo_runs]
            cpython_per_run = [run[identifier]["samples"] for run in cpython_runs]
            mojo_all = [value for run in mojo_per_run for value in run]
            cpython_all = [value for run in cpython_per_run for value in run]
            mojo_stats = _stats(
                mojo_all,
                mojo_per_run,
                reps=int(meta["reps"]),
                input_bytes=meta.get("input_bytes"),
                input_codepoints=meta.get("input_codepoints"),
                operation=meta["operation"],
            )
            cpython_stats = _stats(
                cpython_all,
                cpython_per_run,
                reps=int(meta["reps"]),
                input_bytes=meta.get("input_bytes"),
                input_codepoints=meta.get("input_codepoints"),
                operation=meta["operation"],
            )
            if mojo_stats["median_ns"] <= 0 or cpython_stats["median_ns"] <= 0:
                raise SystemExit(f"{identifier}: non-positive median timing")
            speedup = cpython_stats["median_ns"] / mojo_stats["median_ns"]
            if speedup > 1.05:
                relative = "mojo_faster"
            elif speedup < 0.95:
                relative = "cpython_faster"
            else:
                relative = "similar"
            results[identifier] = {
                "id": identifier,
                "category": meta["category"],
                "operation": meta["operation"],
                "tags": meta["tags"],
                "correctness_validated": True,
                "guard_checksum": checksums[identifier],
                "mojo": mojo_stats,
                "cpython": cpython_stats,
                "speedup_cpython_over_mojo": speedup,
                "relative": relative,
            }

    document: dict[str, Any] = {
        "format": "pyromojo-re-bench-v1",
        "label": args.label,
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "environment": environment,
        "dataset": {
            "set": args.set_name,
            "sha256": manifest["dataset_sha256"],
            "bytes": len(dataset_bytes),
            "workload_count": len(expected_ids),
            "manifest_format": manifest["format"],
            "manifest_oracle_version": manifest["oracle_version"],
            "validation": validation_info,
        },
        "methodology": {
            "speedup_ratio": "cpython_median_ns / mojo_median_ns",
            "speedup_interpretation": ">1.0 Mojo faster; <1.0 CPython faster",
            "process_runs": args.runs,
            "runs_campaign_wall_seconds": {
                "mojo": mojo_wall,
                "cpython": cpython_wall,
            },
            "timing_scope": (
                "Driver-internal perf_counter_ns around operation repetitions "
                "after warm-up; input preparation and pattern compilation are "
                "excluded for matching workloads and included in compile/compile_search "
                "workloads; validation streams are exact-match gates before timing."
            ),
            "cpython_compile_cache_policy": (
                "re.purge() before each timed cold compile/compile_search call "
                "outside the timed interval; warm-up compiles are discarded."
            ),
            "statistics": (
                "Samples from all process runs are pooled; median/min/max/mean/"
                "sample stdev are computed over pooled samples; per-run medians "
                "are recorded separately."
            ),
        },
        "workloads": manifest["workloads"],
        "results": results,
    }
    payload = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(payload, encoding="utf-8")
    counts = {"mojo_faster": 0, "cpython_faster": 0, "similar": 0}
    for item in results.values():
        counts[item["relative"]] += 1
    print(
        f"wrote {output} ({len(results)} workloads, {args.runs} process runs); "
        f"validation matched ({validation_info['bytes']} bytes); "
        f"wins mojo={counts['mojo_faster']} cpython={counts['cpython_faster']} "
        f"similar={counts['similar']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
