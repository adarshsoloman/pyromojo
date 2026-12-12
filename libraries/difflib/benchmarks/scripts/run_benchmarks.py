"""Run the Difflib benchmark suite on CPython 3.12.3 and Mojo 1.2.0.

Pipeline:

1. Build the deterministic workloads and write the shared binary dataset.
2. Validate every workload's result against the exact CPython 3.12.3 oracle
   using the existing differential CLIs.
3. Build the Mojo timing driver and run both drivers on the same dataset.
4. Compute identical statistics for both and write ``results/baseline.json``.

The benchmark drivers self-time their operations; process startup and dataset
transfer are excluded from the measured samples.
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
BENCH = ROOT / "libraries/difflib/benchmarks"
SCRIPTS = BENCH / "scripts"
COMPAT = ROOT / "libraries/difflib/tests/python_compat"
MOJO_INCLUDE = ROOT / "libraries/difflib/mojo"
DATASET = BENCH / "datasets/workloads.bin"
RESULTS = BENCH / "results/baseline.json"
MOJO_DRIVER = BENCH / "mojo/benchmark_difflib.mojo"
PYTHON_DRIVER = BENCH / "python/benchmark_difflib.py"

sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(COMPAT))

import workloads as W  # noqa: E402
from difflib_support import (  # noqa: E402
    Case,
    find_oracle,
    format_mismatch,
    run_native,
    run_reference,
)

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


def build_env(mojo: Path) -> dict[str, str]:
    env = os.environ.copy()
    if "MODULAR_HOME" not in env:
        candidate = Path(mojo).resolve().parents[1] / "share/max"
        if candidate.exists():
            env["MODULAR_HOME"] = str(candidate)
    return env


def build_binary(mojo: Path, source: Path, output: Path, env: dict[str, str]) -> None:
    command = [str(mojo), "build", str(source), "-I", str(MOJO_INCLUDE), "-I", str(COMPAT)]
    command += ["-o", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, env=env, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(f"failed to build {source}:\n{result.stdout}\n{result.stderr}")


def _sequences(workload: W.Workload) -> tuple[list, list, list]:
    if workload.value_kind == "int":
        return workload.a, workload.b, workload.a2
    if workload.value_kind == "char":
        return W.format_char(workload.a), W.format_char(workload.b), W.format_char(workload.a2)
    crlf = bool(workload.flags & W.FLAG_CRLF)
    last = bool(workload.flags & W.FLAG_LAST_NO_NEWLINE)
    return (
        W.format_text(workload.a, crlf, last),
        W.format_text(workload.b, crlf, last),
        [],
    )


def _base_kwargs(workload: W.Workload) -> dict:
    use_junk = bool(workload.flags & W.FLAG_USE_JUNK)
    return {
        "kind": "int" if workload.value_kind == "int" else "string",
        "autojunk": bool(workload.flags & W.FLAG_AUTOJUNK),
        "use_junk": use_junk,
        "junk": W.ALPHABET[workload.junk] if use_junk else 0,
        "n": workload.n,
        "cutoff": workload.cutoff,
        "fromfile": workload.fromfile,
        "tofile": workload.tofile,
        "fromfiledate": workload.fromfiledate,
        "tofiledate": workload.tofiledate,
        "lineterm": workload.lineterm,
        "label": workload.id,
        "category": "benchmark",
    }


def _validation_op(workload: W.Workload) -> str:
    if workload.category == "construct":
        return "blocks"
    if workload.category in {"find", "blocks", "opcodes", "grouped"}:
        # The callback CLI returns blocks/opcodes/grouped/ratios only.
        if workload.category == "find" and workload.flags & W.FLAG_USE_JUNK:
            return "blocks"
        return workload.category
    if workload.category in {"ratio", "quick_ratio", "real_quick_ratio"}:
        return "ratios"
    return workload.category


def _primary_case(workload: W.Workload) -> Case:
    a, b, a2 = _sequences(workload)
    kwargs = _base_kwargs(workload)
    if workload.scenario == "reuse":
        a = a2
    if workload.category == "close":
        kwargs["a"] = [W.tokens_to_string(workload.word)]
        kwargs["b"] = []
        kwargs["possibilities"] = [
            W.tokens_to_string(candidate) for candidate in workload.possibilities
        ]
    else:
        kwargs["a"] = a
        kwargs["b"] = b
    kwargs["op"] = _validation_op(workload)
    return Case(**kwargs)


def _reuse_case(workload: W.Workload) -> Case:
    a, b, a2 = _sequences(workload)
    kwargs = _base_kwargs(workload)
    kwargs.update({"op": "set_seq1", "a": a, "b": b, "a2": a2})
    return Case(**kwargs)


def _split(cases: list[Case]) -> tuple[list[Case], list[Case]]:
    plain = [case for case in cases if not case.use_junk]
    junk = [case for case in cases if case.use_junk]
    return plain, junk


def _run_and_compare(
    label: str,
    cases: list[Case],
    plain_cli: Path,
    junk_cli: Path,
) -> None:
    if not cases:
        return
    plain, junk = _split(cases)
    for group, cli, callback in ((plain, plain_cli, False), (junk, junk_cli, True)):
        if not group:
            continue
        _, expected = run_reference(group)
        actual = run_native(cli, group, callback=callback)
        for case, want, got in zip(group, expected, actual, strict=True):
            if callback:
                if "error" in got:
                    raise SystemExit(f"{label}: native error: {got['error']}\n{case.describe()}")
                got = got[case.op]
            if want != got:
                raise SystemExit(format_mismatch(case, want, got))


def validate(workloads: list[W.Workload], env: dict[str, str], mojo: Path) -> None:
    primary = [_primary_case(workload) for workload in workloads]
    reuse = [_reuse_case(workload) for workload in workloads if workload.scenario == "reuse"]
    with tempfile.TemporaryDirectory(prefix="pyromojo-difflib-bench-cli-") as temp_dir:
        plain_cli = Path(temp_dir) / "difflib_cli"
        junk_cli = Path(temp_dir) / "difflib_junk_cli"
        build_binary(mojo, COMPAT / "difflib_cli.mojo", plain_cli, env)
        build_binary(mojo, COMPAT / "difflib_junk_cli.mojo", junk_cli, env)
        print(f"validating {len(primary)} primary and {len(reuse)} reuse cases", flush=True)
        _run_and_compare("primary", primary, plain_cli, junk_cli)
        _run_and_compare("reuse", reuse, plain_cli, junk_cli)
    print("correctness validation passed", flush=True)


def parse_driver(text: str) -> tuple[str, str, dict]:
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
            checksum = int(parts[2])
            count = int(parts[3])
            samples = [int(value) for value in parts[4 : 4 + count]]
            if len(samples) != count:
                raise SystemExit(f"truncated driver output for {identifier}")
            results[identifier] = {"checksum": checksum, "samples": samples}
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
                    "checksum": entry["checksum"],
                    "samples": list(entry["samples"]),
                }
                continue
            if merged[identifier]["checksum"] != entry["checksum"]:
                raise SystemExit(f"checksum changed between runs for {identifier}")
            merged[identifier]["samples"].extend(entry["samples"])
    return merged, version


def environment(mojo: Path, mojo_version: str, python_version: str) -> dict:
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
    return {
        "cpu": cpu,
        "logical_cores": os.cpu_count(),
        "memory_total_kib": memory_kib,
        "os": platform.platform(),
        "kernel": platform.release(),
        "mojo_path": str(mojo),
        "mojo_version": mojo_version,
        "mojo_optimization": "mojo build default (-O3), no extra flags",
        "cpython_version": python_version,
        "pixi": "unavailable in the benchmark shell; no solve/install performed",
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }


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

    workloads = W.build_workloads()
    if args.filter:
        workloads = [workload for workload in workloads if args.filter in workload.id]
        if not workloads:
            raise SystemExit(f"no workloads matched filter {args.filter!r}")
    W.write_dataset(workloads, DATASET)
    print(
        f"dataset: {len(workloads)} workloads, {DATASET.stat().st_size} bytes -> {DATASET}",
        flush=True,
    )

    if not args.skip_correctness:
        validate(workloads, env, mojo)

    with tempfile.TemporaryDirectory(prefix="pyromojo-difflib-bench-") as temp_dir:
        binary = Path(temp_dir) / "benchmark_difflib"
        build_binary(mojo, MOJO_DRIVER, binary, env)
        started = time.time()
        mojo_runs = []
        python_runs = []
        for run_index in range(args.runs):
            print(f"run {run_index + 1}/{args.runs}: Mojo driver", flush=True)
            mojo_run = subprocess.run(
                [str(binary)],
                input=DATASET.read_bytes(),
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
                [str(oracle), str(PYTHON_DRIVER), str(DATASET)],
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
                f"checksum mismatch for {workload.id}: "
                f"mojo={mojo_entry['checksum']} python={python_entry['checksum']}"
            )
        mojo_stats = stats(mojo_entry["samples"])
        python_stats = stats(python_entry["samples"])
        reps = workload.reps
        mojo_per_op = mojo_stats["median_ns"] / reps
        python_per_op = python_stats["median_ns"] / reps
        entries.append(
            {
                "id": workload.id,
                "category": workload.category,
                "pattern": workload.pattern,
                "size_label": workload.size_label,
                "scenario": workload.scenario,
                "value_kind": workload.value_kind,
                "n": workload.n,
                "reps": reps,
                "sizes": {"a": len(workload.a), "b": len(workload.b)},
                "close": (
                    {
                        "candidates": len(workload.possibilities),
                        "word_length": len(workload.word),
                    }
                    if workload.category == "close"
                    else None
                ),
                "cutoff": workload.cutoff,
                "flags": {
                    "autojunk": bool(workload.flags & W.FLAG_AUTOJUNK),
                    "use_junk": bool(workload.flags & W.FLAG_USE_JUNK),
                    "crlf": bool(workload.flags & W.FLAG_CRLF),
                    "last_no_newline": bool(workload.flags & W.FLAG_LAST_NO_NEWLINE),
                },
                "python": python_stats,
                "mojo": mojo_stats,
                "per_op_ns": {"python": python_per_op, "mojo": mojo_per_op},
                "speedup": python_per_op / mojo_per_op if mojo_per_op else None,
                "correctness": "exact",
            }
        )

    document = {
        "meta": {
            "report_version": 1,
            "dataset": str(DATASET.relative_to(ROOT)),
            "workloads": len(workloads),
            "runs": args.runs,
            "samples_per_run": SAMPLES,
            "samples": SAMPLES * args.runs,
            "warmups": WARMUPS,
            "driver_seconds": round(elapsed, 3),
            "cpython_driver": python_driver_version,
            "mojo_driver": mojo_driver_version,
        },
        "environment": environment(mojo, mojo_version_text, python_driver_version),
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
        print(f"  {category:18s} {median:8.2f}x  ({len(values)} workloads)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
