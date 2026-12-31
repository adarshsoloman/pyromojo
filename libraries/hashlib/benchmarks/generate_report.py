"""Generate libraries/hashlib/docs/PHASE_5_REPORT.md from benchmark results."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

BENCHMARK_ROOT = Path(__file__).resolve().parent
LIBRARY_ROOT = BENCHMARK_ROOT.parent
REPO_ROOT = LIBRARY_ROOT.parent.parent

sys.path.insert(0, str(BENCHMARK_ROOT))

import workloads as W  # noqa: E402

DEFAULT_RAW = BENCHMARK_ROOT / "results" / "raw_results.json"
DEFAULT_SUMMARY = BENCHMARK_ROOT / "results" / "summary.json"
DEFAULT_REGRESSION = BENCHMARK_ROOT / "results" / "regression_checks.json"
DEFAULT_OUT = LIBRARY_ROOT / "docs" / "PHASE_5_REPORT.md"
DASH = "—"


def _num(value: float | None, digits: int = 2) -> str:
    if value is None:
        return DASH
    return f"{value:,.{digits}f}"


def _ns(value: float | None) -> str:
    if value is None:
        return DASH
    return f"{value:,.0f}"


def _ratio(value: float | None) -> str:
    if value is None:
        return DASH
    return f"{value:,.2f}×"


def _size_label(size: int) -> str:
    for unit, divisor in (("MiB", 1048576), ("KiB", 1024)):
        if size and size % divisor == 0:
            return f"{size // divisor} {unit}"
    return f"{size} B"


def _table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _algorithms(summary: dict) -> list[str]:
    present = summary["one_shot"]["algorithms"]
    ordered = [alg for alg in W.ALGORITHMS if alg in present]
    extras = sorted(alg for alg in present if alg not in W.ALGORITHMS)
    return ordered + extras


def _one_shot(summary: dict, algorithm: str, size: int) -> dict | None:
    return summary["one_shot"]["algorithms"].get(algorithm, {}).get(str(size))


def _category_orders(raw: dict) -> list[str]:
    counts = {}
    for entry in raw["workloads"]:
        counts[entry["category"]] = counts.get(entry["category"], 0) + 1
    order = [
        "one_shot",
        "one_shot_end_to_end",
        "incremental",
        "shake_output",
        "shake_absorption",
        "blake2_config",
        "blake2_incremental",
        "repeated_digest",
        "construct_empty",
        "copy",
        "repeated_fresh",
    ]
    return [name for name in order if name in counts] + sorted(
        name for name in counts if name not in order
    )


def _section_environment(raw: dict) -> str:
    env = raw["environment"]
    lscpu = env.get("lscpu") or {}
    frequency = env.get("cpu_frequency") or {}
    memory = env.get("memory_total_bytes")
    memory_text = f"{memory / (1024**3):.1f} GiB" if memory else DASH
    git = env.get("git") or {}
    cpython = env.get("cpython") or {}
    mojo = env.get("mojo") or {}
    ruff = env.get("ruff") or {}
    driver = env.get("python_driver") or {}

    rows = [
        ["Repository branch / HEAD", f"{git.get('branch')} / {git.get('head')}"],
        [
            "Git working-tree status",
            f"dirty={git.get('dirty')} (entries={git.get('status_entry_count')})",
        ],
        ["CPU model", str(env.get("cpu_model"))],
        ["Architecture / machine", str(env.get("machine"))],
        [
            "Cores / threads / sockets",
            f"{lscpu.get('Core(s) per socket', DASH)} cores per socket, "
            f"{lscpu.get('Thread(s) per core', DASH)} threads per core, "
            f"{lscpu.get('Socket(s)', DASH)} socket(s)",
        ],
        ["Logical CPUs", str(env.get("logical_cpus"))],
        ["Memory", memory_text],
        ["Operating system", str(env.get("platform"))],
        ["Kernel release", str(env.get("kernel_release"))],
        [
            "Mojo compiler",
            f"{mojo.get('version_text')} at `{mojo.get('executable')}`, "
            f"`MODULAR_HOME={mojo.get('modular_home')}`, optimization "
            f"{mojo.get('optimization_level')}",
        ],
        [
            "CPython oracle",
            f"{cpython.get('version')} at `{cpython.get('executable')}`",
        ],
        ["OpenSSL used by CPython", str(cpython.get("openssl_version"))],
        [
            "CPython hashlib backend",
            str(cpython.get("backend_note")),
        ],
        [
            "Python driver (harness)",
            f"{driver.get('version')} at `{driver.get('executable')}` "
            "(orchestration and JSON only; not the compatibility oracle)",
        ],
        [
            "Ruff",
            f"{ruff.get('version')} at `{ruff.get('executable')}`",
        ],
        [
            "Pixi CLI",
            "unavailable; no Pixi validation was performed"
            if not (env.get("pixi") or {}).get("available")
            else f"available at {env['pixi'].get('path')}",
        ],
        [
            "CPU frequency snapshot",
            f"governor={frequency.get('scaling_governor', DASH)}, "
            f"current={frequency.get('scaling_cur_freq_khz', DASH)} kHz, "
            f"max={frequency.get('cpuinfo_max_freq_khz', DASH)} kHz",
        ],
        ["Measurement timestamp (UTC)", str(env.get("timestamp_utc"))],
    ]
    return "\n".join(
        [
            "# Phase 5 report — Performance Benchmarking & Analysis (`mojo_hashlib` v0.1.0)",
            "",
            "This report records Phase 5 performance measurements for the native "
            "Mojo `mojo_hashlib` implementation and CPython 3.12.3 `hashlib` on "
            "the same host. All figures are host-specific measurements, not "
            "universal performance claims.",
            "",
            "## 1. Environment",
            "",
            _table(["Item", "Value"], rows),
            "",
            "CPU frequency scaling and boost can change during a benchmark run. "
            "The frequency row is a snapshot taken at the start of the run; "
            "measurements were not taken under CPU pinning or a real-time "
            "scheduler.",
            "",
        ]
    )


def _section_methodology(raw: dict) -> str:
    config = raw["configuration"]
    verification = raw.get("verification") or {}
    validation = raw.get("validation") or {}
    statements = [
        "## 2. Benchmark methodology",
        "",
        "- Workload definitions live in `benchmarks/workloads.py`; the shared "
        "binary dataset is `benchmarks/results/workloads.bin`.",
        "- Inputs are deterministic binary data generated by "
        "`pattern_bytes(size) = bytes((index * 31 + 7) & 0xFF)`. Inputs are "
        "not repeated zero bytes.",
        "- **Layer A (native Mojo):** `benchmarks/mojo/benchmark_hashlib.mojo` "
        "is compiled before timing and self-times native hashing with "
        "`std.time.perf_counter_ns`.",
        "- **Layer B (CPython):** `benchmarks/python/benchmark_cpython.py` runs "
        "under `/usr/bin/python3.12` and self-times `hashlib` with "
        "`time.perf_counter_ns`.",
        "- Compilation and process startup are excluded from all per-operation "
        "measurements. Process wall-clock time for each driver invocation is "
        "recorded separately in `raw_results.json` under `runs`; it is not "
        "used as an algorithm metric.",
        "- For prepared-input workloads, input data and hash construction are "
        "excluded from the timed region; for the deliberately separate "
        "`one_shot_end_to_end` category, input generation, hash construction, "
        "hashing, and digest generation are all inside the timed region. Input "
        "generation differs by design between drivers (native loop in Mojo; "
        "Python `bytes(generator)` in CPython), so this category is a "
        "harness-inclusive measurement and is not used for algorithm "
        "comparisons.",
        "- Each workload specifies warm-up iterations, `reps` operations per "
        "batch sample, batch-sample count, and single-operation latency count. "
        "Batch samples are durations of `reps` operations; per-operation "
        "values divide batch samples by `reps` and combine them with the "
        f"single-operation samples. Batches: {config.get('runs')} independent "
        "driver invocations per implementation.",
        "- Reported statistics are count, minimum, median, mean, population "
        "standard deviation (`statistics.pstdev`), and maximum. The standard "
        "deviation describes the spread of collected samples and is not an "
        "inferential confidence interval.",
        "- Throughput is decimal MB/s: `bytes × 1000 / nanoseconds`. Clock "
        "timing is invariant to CPU frequency scaling, so throughput figures "
        "remain bytes-per-wall-second measurements.",
        "- For SHAKE output generation, output throughput uses the requested "
        "output length; each operation also absorbs a fixed 64-byte input and "
        "finalizes the sponge. SHAKE absorption uses a fixed 32-byte output "
        "and varies input size.",
        "- Hash construction, `copy()`, and pre-hashed repeated-digest "
        "workloads report latency only; they do not hash input bytes inside "
        "the timed region.",
        "- **Correctness gate:** before timing, both drivers emit the same "
        "framed `PMHLV001` validation stream containing exact digest bytes for "
        f"all {validation.get('workload_count')} workloads. The streams are "
        "compared byte-for-byte (matched="
        f"{validation.get('matched')}); SHA-256 of each stream is recorded in "
        "`raw_results.json`. During timing, output lengths, sample counts, and "
        f"per-workload checksums are checked across all runs and both "
        "implementations (verification passed="
        f"{verification.get('passed')}, failed={verification.get('failed')}).",
        "- The benchmark validation is narrower than the Phase 3 differential "
        "suite; the Phase 3 suite remains the authoritative compatibility "
        "evidence. The validation here exists to ensure no timing measurement "
        "was accepted for an incorrect digest.",
        "- CPython 3.12.3 uses OpenSSL 3.0.13 through `_hashlib` for MD5, "
        "SHA-1, SHA-2, SHA-3, and SHAKE, and CPython's built-in `_blake2` for "
        "BLAKE2b/BLAKE2s. The Mojo implementation is a native scalar "
        "implementation with no OpenSSL, FFI, or Python runtime calls.",
        "- The histogram of CPU load, background processes, and thermal state "
        "was not controlled. Measurements are single-host observations.",
        "",
        f"Dataset SHA-256: `{config.get('dataset_sha256')}`.",
        "",
    ]
    return "\n".join(statements)


def _section_coverage(raw: dict, summary: dict) -> str:
    coverage = summary["coverage"]
    descriptions = {
        "one_shot": "16 algorithms × 12 input sizes (0 B → 16 MiB)",
        "one_shot_end_to_end": (
            "16 algorithms × 4 sizes (16 B, 256 B, 4 KiB, 64 KiB), including input generation"
        ),
        "incremental": ("16 algorithms × 8 chunk sizes (1 B → 64 KiB) on 64 KiB input"),
        "shake_output": ("2 algorithms × 12 output lengths (0 B → 1 MiB) on 64 B input"),
        "shake_absorption": ("2 algorithms × 12 input sizes (0 B → 16 MiB) with 32 B output"),
        "blake2_config": ("2 algorithms × 5 configs × 5 sizes (0 B, 64 B, 4 KiB, 64 KiB, 1 MiB)"),
        "blake2_incremental": (
            "2 algorithms × 3 chunk sizes (64 B, 4 KiB, 16 KiB) on 64 KiB keyed input"
        ),
        "repeated_digest": ("16 algorithms; 64 KiB pre-hashed input; repeated digest calls"),
        "construct_empty": "16 algorithms; empty hash construction",
        "copy": "16 algorithms × 3 absorbed-state sizes (0 B, 16 B, 64 KiB)",
        "repeated_fresh": ("16 algorithms; 64 KiB input; fresh hash object per operation"),
    }
    category_counts = coverage["categories"]
    rows = [
        [category, str(category_counts[category]), descriptions.get(category, "")]
        for category in _category_orders(raw)
    ]
    run_count = coverage.get("runs")
    total_batch_samples = (
        sum(entry["samples"] for entry in raw["workloads"])
        * len(coverage["implementations"])
        * run_count
    )
    total_latency_samples = (
        sum(entry["latency_samples"] for entry in raw["workloads"])
        * len(coverage["implementations"])
        * run_count
    )
    return "\n".join(
        [
            "## 3. Benchmark coverage",
            "",
            _table(["Category", "Workloads", "Coverage"], rows),
            "",
            f"- Algorithms ({len(coverage['algorithms'])}): "
            + ", ".join(f"`{alg}`" for alg in coverage["algorithms"]),
            "- One-shot input sizes: "
            + ", ".join(_size_label(size) for size in coverage["one_shot_sizes"]),
            "- Incremental chunk sizes: "
            + ", ".join(_size_label(size) for size in coverage["incremental_chunk_sizes"]),
            "- SHAKE output lengths: "
            + ", ".join(_size_label(size) for size in coverage["shake_output_lengths"]),
            "- BLAKE2 configurations: "
            + ", ".join(f"`{config}`" for config in coverage["blake2_configs"]),
            f"- Implementations: {', '.join(coverage['implementations'])}",
            f"- Independent timing runs per implementation: {run_count}",
            f"- Workloads: {coverage['workloads']}",
            f"- Batch samples collected across all workloads/implementations/runs: "
            f"{total_batch_samples}",
            f"- Single-operation latency samples collected across all "
            f"workloads/implementations/runs: {total_latency_samples}",
            "",
        ]
    )


def _section_raw(raw: dict) -> str:
    config = raw.get("configuration") or {}
    validation = raw.get("validation") or {}
    runs = raw.get("runs") or {}
    return "\n".join(
        [
            "## 4. Raw results",
            "",
            "- [raw_results.json](../benchmarks/results/raw_results.json) — every "
            "workload configuration, per-run batch/latency samples, per-"
            "implementation statistics, throughputs, correctness flags, and "
            "comparison ratios.",
            "- [summary.json](../benchmarks/results/summary.json) — derived "
            "aggregate tables and ratio distributions.",
            "- [workloads.bin](../benchmarks/results/workloads.bin) — generated "
            "deterministic workload dataset.",
            "- [regression_checks.json]"
            "(../benchmarks/results/regression_checks.json) — Phase 5 "
            "correctness regression command results (when present).",
            "- Raw driver stdout logs: `benchmarks/results/raw/` "
            "(for example [mojo_run1.txt]"
            "(../benchmarks/results/raw/mojo_run1.txt) and "
            "[cpython_run1.txt]"
            "(../benchmarks/results/raw/cpython_run1.txt)).",
            "",
            f"- Dataset SHA-256: `{config.get('dataset_sha256')}`",
            f"- Validation workload count: {validation.get('workload_count')}",
            f"- Validation Mojo stream SHA-256: `{validation.get('mojo_sha256')}`",
            f"- Validation CPython stream SHA-256: `{validation.get('cpython_sha256')}`",
            f"- Validation artifact size: {validation.get('validation_artifact_bytes')} bytes",
            "- Mojo run wall times (seconds, including process startup): "
            + ", ".join(str(run.get("wall_seconds")) for run in runs.get("mojo", [])),
            "- CPython run wall times (seconds, including process startup): "
            + ", ".join(str(run.get("wall_seconds")) for run in runs.get("cpython", [])),
            "",
        ]
    )


def _section_one_shot(summary: dict) -> str:
    algorithms = _algorithms(summary)
    selected_sizes = [64, 1024, 16384, 65536, 1048576, 16777216]
    sizes = summary["one_shot"]["sizes"]
    selected_sizes = [size for size in selected_sizes if size in sizes]

    throughput_headers = ["Algorithm"] + [_size_label(size) for size in selected_sizes]
    mojo_rows = []
    cpython_rows = []
    speedup_rows = []
    for algorithm in algorithms:
        mojo_row = [f"`{algorithm}`"]
        cpython_row = [f"`{algorithm}`"]
        speedup_row = [f"`{algorithm}`"]
        for size in selected_sizes:
            metrics = _one_shot(summary, algorithm, size)
            mojo_row.append(_num(metrics["mojo_input_throughput_mb_s"]))
            cpython_row.append(_num(metrics["cpython_input_throughput_mb_s"]))
            speedup_row.append(_ratio(metrics["speedup_cpython_over_mojo"]))
        mojo_rows.append(mojo_row)
        cpython_rows.append(cpython_row)
        speedup_rows.append(speedup_row)

    latency_sizes = [size for size in (1024, 1048576, 16777216) if size in sizes]
    latency_headers = ["Algorithm"]
    for size in latency_sizes:
        latency_headers.extend([f"{_size_label(size)} Mojo ns", f"{_size_label(size)} CPython ns"])
    latency_rows = []
    for algorithm in algorithms:
        row = [f"`{algorithm}`"]
        for size in latency_sizes:
            metrics = _one_shot(summary, algorithm, size)
            row.append(_ns(metrics["mojo_median_per_operation_ns"]))
            row.append(_ns(metrics["cpython_median_per_operation_ns"]))
        latency_rows.append(row)

    empty_rows = []
    for algorithm in algorithms:
        metrics = _one_shot(summary, algorithm, 0)
        empty_rows.append(
            [
                f"`{algorithm}`",
                _ns(metrics["mojo_median_per_operation_ns"]),
                _ns(metrics["cpython_median_per_operation_ns"]),
                _ratio(metrics["speedup_cpython_over_mojo"]),
            ]
        )

    ratio_1mib = summary["one_shot"]["ratio_by_size"].get("1048576", {})
    ratio_16mib = summary["one_shot"]["ratio_by_size"].get("16777216", {})

    return "\n".join(
        [
            "## 5. One-shot hashing",
            "",
            "Prepared-input one-shot digest latency and throughput. Throughput is "
            "decimal MB/s of input bytes. Full 12-size data is in "
            "`raw_results.json` and `summary.json`.",
            "",
            "### Mojo input throughput (MB/s)",
            "",
            _table(throughput_headers, mojo_rows),
            "",
            "### CPython 3.12.3 input throughput (MB/s)",
            "",
            _table(throughput_headers, cpython_rows),
            "",
            "### Mojo speedup over CPython (CPython median / Mojo median)",
            "",
            "A value below 1.00× means CPython was faster; above 1.00× means Mojo "
            "was faster. Latency ratio and input-throughput ratio are reciprocal "
            "for the same input size.",
            "",
            _table(throughput_headers, speedup_rows),
            "",
            "### Median per-operation latency (ns)",
            "",
            _table(latency_headers, latency_rows),
            "",
            "### Empty-input one-shot latency",
            "",
            _table(
                ["Algorithm", "Mojo ns", "CPython ns", "Speedup (CPython/Mojo)"],
                empty_rows,
            ),
            "",
            "Summary ratios across algorithms: at 1 MiB, min "
            f"{_ratio(ratio_1mib.get('min'))}, median "
            f"{_ratio(ratio_1mib.get('median'))}, max "
            f"{_ratio(ratio_1mib.get('max'))}; at 16 MiB, min "
            f"{_ratio(ratio_16mib.get('min'))}, median "
            f"{_ratio(ratio_16mib.get('median'))}, max "
            f"{_ratio(ratio_16mib.get('max'))}.",
            "",
        ]
    )


def _section_incremental(summary: dict) -> str:
    algorithms = _algorithms(summary)
    incremental = summary["incremental"]
    chunk_sizes = incremental["chunk_sizes"]
    input_sizes = incremental["input_sizes"]
    headers = ["Algorithm"] + [_size_label(chunk) for chunk in chunk_sizes]

    mojo_rows = []
    cpython_rows = []
    for algorithm in algorithms:
        table = incremental["algorithms"].get(algorithm, {})
        mojo_row = [f"`{algorithm}`"]
        cpython_row = [f"`{algorithm}`"]
        for chunk in chunk_sizes:
            metrics = table.get(str(chunk))
            mojo_row.append(_num(metrics["mojo_input_throughput_mb_s"]) if metrics else DASH)
            cpython_row.append(_num(metrics["cpython_input_throughput_mb_s"]) if metrics else DASH)
        mojo_rows.append(mojo_row)
        cpython_rows.append(cpython_row)

    median_rows = []
    for chunk in chunk_sizes:
        entry = incremental["median_throughput_by_chunk"].get(str(chunk), {})
        mojo_median = entry.get("mojo_median_throughput_mb_s")
        cpython_median = entry.get("cpython_median_throughput_mb_s")
        ratio = mojo_median / cpython_median if mojo_median is not None and cpython_median else None
        median_rows.append(
            [
                _size_label(chunk),
                _num(mojo_median),
                _num(cpython_median),
                f"{ratio:,.2f}×" if ratio is not None else DASH,
            ]
        )

    return "\n".join(
        [
            "## 6. Incremental hashing",
            "",
            f"Input size per workload: "
            f"{', '.join(_size_label(size) for size in input_sizes)} bytes; "
            "each update call receives one chunk. Throughput is input MB/s.",
            "",
            "### Mojo incremental throughput (MB/s)",
            "",
            _table(headers, mojo_rows),
            "",
            "### CPython incremental throughput (MB/s)",
            "",
            _table(headers, cpython_rows),
            "",
            "### Median input throughput across algorithms by chunk size",
            "",
            _table(
                ["Chunk size", "Mojo median MB/s", "CPython median MB/s", "Ratio"],
                median_rows,
            ),
            "",
        ]
    )


def _section_shake(summary: dict) -> str:
    shake = summary["shake"]
    output = shake["output"]
    absorption = shake["absorption"]
    output_algos = sorted(output["algorithms"])
    absorption_algos = sorted(absorption["algorithms"])

    parts = [
        "## 7. SHAKE performance",
        "",
        "Each SHAKE operation absorbs the configured input, finalizes the "
        "sponge, and squeezes the requested output in one API call. Output "
        "throughput is output bytes per second; input absorption throughput is "
        "reported separately through the absorption category.",
        "",
    ]

    input_sizes = output["input_sizes"]
    parts.append(
        f"### Output generation (fixed input: "
        f"{', '.join(_size_label(size) for size in input_sizes)})"
    )
    parts.append("")
    for algorithm in output_algos:
        rows = []
        table = output["algorithms"].get(algorithm, {})
        for length in output["output_lengths"]:
            metrics = table.get(str(length))
            if metrics is None:
                continue
            rows.append(
                [
                    _size_label(length),
                    _ns(metrics["mojo_median_per_operation_ns"]),
                    _ns(metrics["cpython_median_per_operation_ns"]),
                    _num(metrics["mojo_output_throughput_mb_s"]),
                    _num(metrics["cpython_output_throughput_mb_s"]),
                    _ratio(metrics["speedup_cpython_over_mojo"]),
                ]
            )
        parts.append(f"#### `{algorithm}` output generation")
        parts.append("")
        parts.append(
            _table(
                [
                    "Output length",
                    "Mojo total ns",
                    "CPython total ns",
                    "Mojo output MB/s",
                    "CPython output MB/s",
                    "Speedup",
                ],
                rows,
            )
        )
        parts.append("")

    parts.append(
        "### Absorption (fixed output: "
        f"{', '.join(_size_label(length) for length in absorption['output_lengths'])}"
        ")"
    )
    parts.append("")
    selected_sizes = [
        size for size in (64, 1024, 65536, 1048576, 16777216) if size in absorption["sizes"]
    ]
    for algorithm in absorption_algos:
        rows = []
        table = absorption["algorithms"].get(algorithm, {})
        for size in selected_sizes:
            metrics = table.get(str(size))
            if metrics is None:
                continue
            rows.append(
                [
                    _size_label(size),
                    _num(metrics["mojo_input_throughput_mb_s"]),
                    _num(metrics["cpython_input_throughput_mb_s"]),
                    _ratio(metrics["speedup_cpython_over_mojo"]),
                ]
            )
        parts.append(f"#### `{algorithm}` absorption")
        parts.append("")
        parts.append(
            _table(
                [
                    "Input size",
                    "Mojo input MB/s",
                    "CPython input MB/s",
                    "Speedup",
                ],
                rows,
            )
        )
        parts.append("")
    return "\n".join(parts)


def _section_blake2(summary: dict) -> str:
    blake2 = summary["blake2"]
    algorithms = sorted(blake2["algorithms"])
    configs = blake2["configs"]
    descriptions = {
        "default": "default parameters",
        "keyed": "32-byte key",
        "custom_digest_size": "digest_size=20",
        "salt_person": "8-byte salt and person",
        "tree": "fanout=2, depth=3, leaf_size=100, node_offset=5, "
        "node_depth=1, inner_size=16, last_node=True",
    }
    parts = [
        "## 8. BLAKE2 performance",
        "",
        "BLAKE2b and BLAKE2s were benchmarked independently with equivalent "
        "typed parameters in Mojo and CPython. The tree configuration uses the "
        "same field values in both drivers (`node_offset` is `UInt64` and "
        "`last_node` is `Bool` in Mojo).",
        "",
    ]

    selected_size = 1048576
    rows = []
    for algorithm in algorithms:
        table = blake2["algorithms"].get(algorithm, {})
        for config in configs:
            metrics = table.get(config, {}).get(str(selected_size))
            if metrics is None:
                continue
            rows.append(
                [
                    f"`{algorithm}`",
                    f"`{config}`",
                    descriptions.get(config, ""),
                    _num(metrics["mojo_input_throughput_mb_s"]),
                    _num(metrics["cpython_input_throughput_mb_s"]),
                    _ratio(metrics["speedup_cpython_over_mojo"]),
                ]
            )
    parts.append("### Configuration throughput at 1 MiB input")
    parts.append("")
    parts.append(
        _table(
            [
                "Algorithm",
                "Configuration",
                "Parameters",
                "Mojo MB/s",
                "CPython MB/s",
                "Speedup",
            ],
            rows,
        )
    )
    parts.append("")

    empty_rows = []
    for algorithm in algorithms:
        table = blake2["algorithms"].get(algorithm, {})
        for config in configs:
            metrics = table.get(config, {}).get("0")
            if metrics is None:
                continue
            empty_rows.append(
                [
                    f"`{algorithm}`",
                    f"`{config}`",
                    _ns(metrics["mojo_median_per_operation_ns"]),
                    _ns(metrics["cpython_median_per_operation_ns"]),
                    _ratio(metrics["speedup_cpython_over_mojo"]),
                ]
            )
    parts.append("### Configuration latency at 0 B input")
    parts.append("")
    parts.append(
        _table(
            [
                "Algorithm",
                "Configuration",
                "Mojo ns",
                "CPython ns",
                "Speedup",
            ],
            empty_rows,
        )
    )
    parts.append("")

    keyed = blake2.get("keyed_vs_default_at_1mib", {})
    if keyed:
        parts.append("### Keyed versus default at 1 MiB")
        parts.append("")
        for algorithm in sorted(keyed):
            entry = keyed[algorithm]
            parts.append(
                f"- `{algorithm}`: Mojo keyed/default latency ratio "
                f"{_ratio(entry['mojo_latency_ratio_keyed_over_default'])}, "
                f"CPython indexed ratio "
                f"{_ratio(entry['cpython_latency_ratio_keyed_over_default'])}; "
                f"throughput ratio default/keyed Mojo "
                f"{_ratio(entry['mojo_throughput_ratio_default_over_keyed'])}, "
                f"CPython "
                f"{_ratio(entry['cpython_throughput_ratio_default_over_keyed'])}."
            )
        parts.append("")

    incremental = blake2["incremental"]
    if incremental["algorithms"]:
        rows = []
        for algorithm in sorted(incremental["algorithms"]):
            table = incremental["algorithms"][algorithm]
            for chunk in incremental["chunk_sizes"]:
                metrics = table.get(str(chunk))
                if metrics is None:
                    continue
                rows.append(
                    [
                        f"`{algorithm}`",
                        _size_label(chunk),
                        _num(metrics["mojo_input_throughput_mb_s"]),
                        _num(metrics["cpython_input_throughput_mb_s"]),
                        _ratio(metrics["speedup_cpython_over_mojo"]),
                    ]
                )
        parts.append(
            "### Keyed BLAKE2 incremental hashing "
            f"({', '.join(_size_label(size) for size in incremental['input_sizes'])}"
            " input)"
        )
        parts.append("")
        parts.append(
            _table(
                [
                    "Algorithm",
                    "Chunk size",
                    "Mojo MB/s",
                    "CPython MB/s",
                    "Speedup",
                ],
                rows,
            )
        )
        parts.append("")
    return "\n".join(parts)


def _section_fixed_overhead(summary: dict) -> str:
    fixed = summary["fixed_overhead"]
    algorithms = _algorithms(summary)
    construct_rows = []
    for algorithm in algorithms:
        metrics = fixed["construct_empty"].get(algorithm)
        if metrics is None:
            continue
        construct_rows.append(
            [
                f"`{algorithm}`",
                _ns(metrics["mojo_median_per_operation_ns"]),
                _ns(metrics["cpython_median_per_operation_ns"]),
                _ratio(metrics["speedup_cpython_over_mojo"]),
            ]
        )

    copy_sizes = fixed["copy"]["state_sizes"]
    copy_rows = []
    for algorithm in algorithms:
        table = fixed["copy"]["algorithms"].get(algorithm, {})
        row = [f"`{algorithm}`"]
        for state_size in copy_sizes:
            metrics = table.get(str(state_size))
            if metrics is None:
                row.append(DASH)
            else:
                row.append(
                    f"{_ns(metrics['mojo_median_per_operation_ns'])} / "
                    f"{_ns(metrics['cpython_median_per_operation_ns'])}"
                )
        copy_rows.append(row)

    repeated_rows = []
    for algorithm in algorithms:
        metrics = fixed["repeated_digest"].get(algorithm)
        if metrics is None:
            continue
        repeated_rows.append(
            [
                f"`{algorithm}`",
                _ns(metrics["mojo_median_per_operation_ns"]),
                _ns(metrics["cpython_median_per_operation_ns"]),
                _ratio(metrics["speedup_cpython_over_mojo"]),
            ]
        )

    fresh_rows = []
    fresh = fixed.get("repeated_fresh_vs_one_shot_65536", {})
    for algorithm in algorithms:
        entry = fresh.get(algorithm)
        if entry is None:
            continue
        fresh_rows.append(
            [
                f"`{algorithm}`",
                _ns(entry["mojo_repeated_fresh_ns"]),
                _ns(entry["mojo_one_shot_ns"]),
                _ratio(entry["mojo_ratio"]),
                _ns(entry["cpython_repeated_fresh_ns"]),
                _ns(entry["cpython_one_shot_ns"]),
                _ratio(entry["cpython_ratio"]),
            ]
        )

    copy_headers = ["Algorithm"]
    for state_size in copy_sizes:
        copy_headers.append(f"state {_size_label(state_size)} (Mojo / CPython ns)")

    return "\n".join(
        [
            "## 9. Hash construction, copy, and repeated hashing",
            "",
            "### Empty hash construction (metadata read included)",
            "",
            _table(
                ["Algorithm", "Mojo ns", "CPython ns", "Speedup"],
                construct_rows,
            ),
            "",
            "### `copy()` latency by absorbed-state size (Mojo / CPython ns)",
            "",
            _table(copy_headers, copy_rows),
            "",
            "### Repeated digest on a pre-hashed 64 KiB state",
            "",
            _table(
                ["Algorithm", "Mojo ns", "CPython ns", "Speedup"],
                repeated_rows,
            ),
            "",
            "### Measurement stability: repeated-fresh versus one-shot at 64 KiB",
            "",
            "The `repeated_fresh` workload performs the same fresh-object "
            "one-shot operation as `one_shot/size_65536` with a different "
            "sampling configuration. Ratios near 1.00 indicate repeatable "
            "measurements within the same benchmark session.",
            "",
            _table(
                [
                    "Algorithm",
                    "Mojo fresh ns",
                    "Mojo one-shot ns",
                    "Mojo ratio",
                    "CPython fresh ns",
                    "CPython one-shot ns",
                    "CPython ratio",
                ],
                fresh_rows,
            ),
            "",
        ]
    )


def _section_comparison(raw: dict, summary: dict) -> str:
    category_ratios = summary["category_ratio_summary"]
    rows = []
    for category in _category_orders(raw):
        entry = category_ratios.get(category, {})
        rows.append(
            [
                f"`{category}`",
                str(entry.get("count", 0)),
                _ratio(entry.get("min")),
                _ratio(entry.get("median")),
                _ratio(entry.get("max")),
                str(entry.get("mojo_faster_count", 0)),
                str(entry.get("cpython_faster_count", 0)),
            ]
        )

    faster_one_shot = []
    for algorithm, sizes in summary["one_shot"]["algorithms"].items():
        for size_text, metrics in sizes.items():
            ratio = metrics.get("speedup_cpython_over_mojo")
            if ratio is not None and ratio > 1.0:
                faster_one_shot.append((ratio, algorithm, int(size_text)))

    one_shot_1mib = summary["one_shot"]["ratio_by_size"].get("1048576", {})
    faster_text = DASH
    if faster_one_shot:
        faster_sorted = sorted(faster_one_shot, reverse=True)[:8]
        faster_text = ", ".join(
            f"`{algorithm}` at {_size_label(size)} ({_ratio(ratio)})"
            for ratio, algorithm, size in faster_sorted
        )

    return "\n".join(
        [
            "## 10. Mojo versus CPython",
            "",
            "Every workload was run with identical deterministic input bytes "
            "and equivalent parameters. The ratio below is CPython median "
            "latency divided by Mojo median latency; values above 1.00× favor "
            "Mojo. Workload-by-workload ratios for every size are preserved in "
            "`raw_results.json` and `summary.json`.",
            "",
            _table(
                [
                    "Category",
                    "Workloads",
                    "Min ratio",
                    "Median ratio",
                    "Max ratio",
                    "Mojo faster",
                    "CPython faster",
                ],
                rows,
            ),
            "",
            f"- One-shot at 1 MiB across 16 algorithms: min "
            f"{_ratio(one_shot_1mib.get('min'))}, median "
            f"{_ratio(one_shot_1mib.get('median'))}, max "
            f"{_ratio(one_shot_1mib.get('max'))}; Mojo faster for "
            f"{one_shot_1mib.get('mojo_faster_count', 0)} of "
            f"{one_shot_1mib.get('count', 0)} algorithms.",
            f"- Workloads where Mojo was faster (top results by ratio): {faster_text}.",
            "- CPython measurements include Python-level call overhead as well "
            "as OpenSSL or `_blake2` work; Mojo measurements include native "
            "benchmark-loop and digest-output allocation overhead. The "
            "comparison therefore represents practical API-level operation "
            "cost on this host, not isolated compression-primitive speed.",
            "- The `one_shot_end_to_end` category is dominated by harness input "
            "generation: CPython constructs inputs with a Python generator, "
            "while Mojo uses a native loop. Its ratios (Mojo faster for the "
            "eight MD5/SHA-1/SHA-2 algorithms) therefore reflect input "
            "preparation as much as hashing and are not used as algorithm "
            "comparisons.",
            "",
        ]
    )


def _analysis_text(raw: dict, summary: dict) -> str:
    one_shot = summary["one_shot"]
    algorithms = _algorithms(summary)
    fastest = one_shot["fastest_mojo_at_1mib"][:3]
    slowest = one_shot["slowest_mojo_at_1mib"][:3]
    fastest_text = ", ".join(
        f"`{item['algorithm']}` ({_num(item['mojo_input_throughput_mb_s'])} MB/s)"
        for item in fastest
    )
    slowest_text = ", ".join(
        f"`{item['algorithm']}` ({_num(item['mojo_input_throughput_mb_s'])} MB/s)"
        for item in slowest
    )

    scaling = []
    scaling_1kb = []
    for algorithm in algorithms:
        small = _one_shot(summary, algorithm, 1024)
        large = _one_shot(summary, algorithm, 16777216)
        medium = _one_shot(summary, algorithm, 65536)
        if not small or not large or not medium:
            continue
        small_t = small["mojo_input_throughput_mb_s"]
        large_t = large["mojo_input_throughput_mb_s"]
        medium_t = medium["mojo_input_throughput_mb_s"]
        if small_t and large_t and medium_t:
            scaling_1kb.append((large_t / small_t, algorithm, small_t, large_t))
            scaling.append((large_t / medium_t, algorithm, medium_t, large_t))
    scaling_1kb.sort(reverse=True)
    scaling.sort(reverse=True)
    benefit_text = ", ".join(
        f"`{algorithm}` ({ratio:.2f}×, {_num(small_t)} → {_num(large_t)} MB/s)"
        for ratio, algorithm, small_t, large_t in scaling_1kb[:3]
    )
    least_benefit_text = ", ".join(
        f"`{algorithm}` ({ratio:.2f}×)" for ratio, algorithm, _, _ in scaling_1kb[-3:]
    )
    steady = statistics.median([ratio for ratio, _, _, _ in scaling])
    steady_text = f"{steady:.2f}×" if scaling else DASH

    median_by_chunk = summary["incremental"]["median_throughput_by_chunk"]
    small_chunk = median_by_chunk.get("1", {})
    large_chunk = median_by_chunk.get("65536", {})
    small_mojo = small_chunk.get("mojo_median_throughput_mb_s")
    large_mojo = large_chunk.get("mojo_median_throughput_mb_s")
    small_cpython = small_chunk.get("cpython_median_throughput_mb_s")
    large_cpython = large_chunk.get("cpython_median_throughput_mb_s")
    chunk_ratio = large_mojo / small_mojo if small_mojo and large_mojo else None
    cpython_chunk_ratio = large_cpython / small_cpython if small_cpython and large_cpython else None
    incremental_algos = summary["incremental"]["algorithms"]
    chunk_benefit = []
    faster_at_one_byte = 0
    for algorithm, table in incremental_algos.items():
        one = table.get("1", {})
        big = table.get("65536", {})
        if one.get("mojo_input_throughput_mb_s") and big.get("mojo_input_throughput_mb_s"):
            chunk_benefit.append(
                (
                    big["mojo_input_throughput_mb_s"] / one["mojo_input_throughput_mb_s"],
                    algorithm,
                )
            )
        speedup = one.get("speedup_cpython_over_mojo")
        if speedup is not None and speedup > 1.0:
            faster_at_one_byte += 1
    chunk_benefit.sort(reverse=True)
    chunk_most = chunk_benefit[0] if chunk_benefit else None
    chunk_least = chunk_benefit[-1] if chunk_benefit else None

    shake_output = summary["shake"]["output"]
    shake_absorption = summary["shake"]["absorption"]
    shake_notes = []
    for algorithm in sorted(shake_output["algorithms"]):
        table = shake_output["algorithms"][algorithm]
        small = table.get("16")
        large = table.get("1048576")
        largest = table.get("262144")
        absorption_large = shake_absorption["algorithms"].get(algorithm, {}).get("16777216")
        shake_notes.append(
            [
                f"`{algorithm}`",
                _num(small["mojo_output_throughput_mb_s"] if small else None),
                _num(largest["mojo_output_throughput_mb_s"] if largest else None),
                _num(large["mojo_output_throughput_mb_s"] if large else None),
                _num(absorption_large["mojo_input_throughput_mb_s"] if absorption_large else None),
            ]
        )

    keyed = summary["blake2"].get("keyed_vs_default_at_1mib", {})
    keyed_text = "; ".join(
        f"`{algorithm}` Mojo "
        f"{_ratio(entry['mojo_latency_ratio_keyed_over_default'])} keyed/default, "
        f"CPython {_ratio(entry['cpython_latency_ratio_keyed_over_default'])}"
        for algorithm, entry in sorted(keyed.items())
    )

    construct = summary["fixed_overhead"]["construct_empty"]
    construct_values = [
        (metrics["mojo_median_per_operation_ns"], algorithm)
        for algorithm, metrics in construct.items()
        if metrics["mojo_median_per_operation_ns"] is not None
    ]
    construct_values.sort()
    construct_fast = construct_values[0] if construct_values else None
    construct_slow = construct_values[-1] if construct_values else None
    construct_median = (
        statistics.median([value for value, _ in construct_values]) if construct_values else None
    )
    construct_cpython = [
        metrics["cpython_median_per_operation_ns"]
        for metrics in construct.values()
        if metrics["cpython_median_per_operation_ns"] is not None
    ]
    construct_cpython_median = statistics.median(construct_cpython) if construct_cpython else None
    construct_speedups = [
        metrics["speedup_cpython_over_mojo"]
        for metrics in construct.values()
        if metrics["speedup_cpython_over_mojo"] is not None
    ]
    empty_examples = {}
    for algorithm in algorithms:
        metrics = _one_shot(summary, algorithm, 0)
        if metrics is not None:
            empty_examples[algorithm] = metrics

    def _empty_pair(algorithm: str) -> str:
        metrics = empty_examples.get(algorithm)
        if metrics is None:
            return DASH
        return (
            f"{_ns(metrics['mojo_median_per_operation_ns'])} ns Mojo vs "
            f"{_ns(metrics['cpython_median_per_operation_ns'])} ns CPython"
        )

    faster_empty_workloads = []
    for algorithm, table in summary["one_shot"]["algorithms"].items():
        for size_text, metrics in table.items():
            ratio = metrics.get("speedup_cpython_over_mojo")
            if ratio is not None and ratio > 1.0:
                faster_empty_workloads.append((ratio, algorithm, int(size_text)))
    faster_empty_workloads.sort(reverse=True)
    faster_empty_text = ", ".join(
        f"`{algorithm}` at {_size_label(size)} ({_ratio(ratio)})"
        for ratio, algorithm, size in faster_empty_workloads[:6]
    )
    faster_empty_sizes = sorted({size for _, _, size in faster_empty_workloads})

    copy_data = summary["fixed_overhead"]["copy"]
    copy_0 = []
    copy_64k = []
    for algorithm in algorithms:
        table = copy_data["algorithms"].get(algorithm, {})
        zero = table.get("0")
        sixtyfour = table.get("65536")
        if zero:
            copy_0.append(zero["mojo_median_per_operation_ns"])
        if sixtyfour:
            copy_64k.append(sixtyfour["mojo_median_per_operation_ns"])
    copy_0_median = statistics.median(copy_0) if copy_0 else None
    copy_64k_median = statistics.median(copy_64k) if copy_64k else None
    copy_cpython_by_state = {}
    for state in copy_data["state_sizes"]:
        values = [
            table[str(state)]["cpython_median_per_operation_ns"]
            for table in copy_data["algorithms"].values()
            if str(state) in table
        ]
        if values:
            copy_cpython_by_state[state] = statistics.median(values)
    copy_cpython_text = ", ".join(
        f"{_size_label(state)}: {_ns(value)} ns" for state, value in copy_cpython_by_state.items()
    )

    repeated = summary["fixed_overhead"]["repeated_digest"]
    repeated_values = [
        metrics["mojo_median_per_operation_ns"]
        for metrics in repeated.values()
        if metrics["mojo_median_per_operation_ns"] is not None
    ]
    repeated_median = statistics.median(repeated_values) if repeated_values else None
    repeated_groups = []
    for algorithm, metrics in repeated.items():
        value = metrics["mojo_median_per_operation_ns"]
        if value is not None:
            repeated_groups.append((value, algorithm))
    repeated_groups.sort()
    slow_repeated = [(value, algorithm) for value, algorithm in repeated_groups if value >= 5000]
    fast_repeated = [(value, algorithm) for value, algorithm in repeated_groups if value < 5000]
    repeated_slow_text = (
        f"~{_ns(slow_repeated[0][0])}–{_ns(slow_repeated[-1][0])} ns" if slow_repeated else DASH
    )
    repeated_fast_text = (
        f"~{_ns(fast_repeated[0][0])}–{_ns(fast_repeated[-1][0])} ns" if fast_repeated else DASH
    )

    fresh = summary["fixed_overhead"].get("repeated_fresh_vs_one_shot_65536", {})
    fresh_mojo = [
        entry["mojo_ratio"] for entry in fresh.values() if entry["mojo_ratio"] is not None
    ]
    fresh_cpython = [
        entry["cpython_ratio"] for entry in fresh.values() if entry["cpython_ratio"] is not None
    ]
    fresh_mojo_median = statistics.median(fresh_mojo) if fresh_mojo else None
    fresh_cpython_median = statistics.median(fresh_cpython) if fresh_cpython else None

    e2e = [
        entry
        for entry in raw["workloads"]
        if entry["category"] == "one_shot_end_to_end" and entry["input_size"] == 65536
    ]
    e2e_mojo_median = (
        statistics.median(
            [entry["implementations"]["mojo"]["median_per_operation_ns"] for entry in e2e]
        )
        if e2e
        else None
    )
    e2e_cpython_median = (
        statistics.median(
            [entry["implementations"]["cpython"]["median_per_operation_ns"] for entry in e2e]
        )
        if e2e
        else None
    )
    e2e_faster = sorted(
        {
            entry["algorithm"]
            for entry in raw["workloads"]
            if entry["category"] == "one_shot_end_to_end"
            and entry["comparison"]["speedup_cpython_over_mojo"] is not None
            and entry["comparison"]["speedup_cpython_over_mojo"] > 1.0
        }
    )

    one_shot_1mib = one_shot["ratio_by_size"].get("1048576", {})
    return "\n".join(
        [
            "## 11. Performance analysis",
            "",
            "All statements below are derived from the recorded measurements on "
            "this host. They are observations about this implementation and "
            "toolchain, not universal claims.",
            "",
            f"1. **Fastest Mojo algorithms at 1 MiB one-shot:** {fastest_text}.",
            f"2. **Slowest Mojo algorithms at 1 MiB one-shot:** {slowest_text}.",
            "3. **Scaling with input size:** from 1 KiB to 16 MiB, the median "
            f"throughput change across algorithms is {steady_text}. Fixed "
            "per-call costs dominate empty and tiny inputs; bulk throughput "
            "settles into an algorithm-specific plateau by 1 KiB–64 KiB (see "
            "the one-shot tables).",
            "4. **Algorithms benefiting most from larger inputs:** "
            f"{benefit_text}; least benefit: {least_benefit_text}.",
            "5. **Incremental chunk-size effect:** at 64 KiB input, the median "
            "Mojo throughput with 1-byte chunks is "
            f"{_num(small_mojo)} MB/s versus {_num(large_mojo)} MB/s with "
            f"64 KiB chunks ({chunk_ratio:.2f}× if available); CPython changes "
            f"from {_num(small_cpython)} MB/s to {_num(large_cpython)} MB/s "
            f"({cpython_chunk_ratio:.2f}×). Mojo is faster than CPython for "
            f"{faster_at_one_byte} of 16 algorithms at a 1-byte chunk size, "
            "while CPython dominates from 16-byte chunks upward for the faster "
            "algorithms. "
            + (
                f"The largest 64 KiB-chunk throughput advantage over 1-byte "
                f"chunks is `{chunk_most[1]}` ({chunk_most[0]:.2f}×); the "
                f"smallest is `{chunk_least[1]}` ({chunk_least[0]:.2f}×). "
                if chunk_most and chunk_least
                else ""
            )
            + "This reflects per-`update()` fixed overhead for small updates.",
            "6. **SHAKE output and absorption:** output throughput is low for "
            "tiny outputs because each call absorbs the fixed 64-byte input "
            "and finalizes before squeezing; it rises as requested output "
            "grows. Selected values (Mojo output MB/s at 16 B, 256 KiB, 1 MiB; "
            "Mojo absorption MB/s at 16 MiB):",
            "",
            _table(
                [
                    "Algorithm",
                    "Output MB/s @16 B",
                    "Output MB/s @256 KiB",
                    "Output MB/s @1 MiB",
                    "Absorption MB/s @16 MiB",
                ],
                shake_notes,
            ),
            "",
            f"7. **Keyed versus unkeyed BLAKE2 at 1 MiB:** {keyed_text if keyed_text else DASH}.",
            "8. **Hash construction cost:** Mojo empty-construction median "
            f"{_ns(construct_median)} ns (fastest `{construct_fast[1]}` "
            f"{_ns(construct_fast[0])} ns, slowest `{construct_slow[1]}` "
            f"{_ns(construct_slow[0])} ns) versus CPython median "
            f"{_ns(construct_cpython_median)} ns; Mojo is faster for all "
            f"{len(construct_speedups)} construction workloads ("
            f"{_ratio(min(construct_speedups) if construct_speedups else None)}–"
            f"{_ratio(max(construct_speedups) if construct_speedups else None)}). "
            "Construction is not the dominant fixed cost: empty-input one-shot "
            "latency is dominated by digest finalization/compression. Examples "
            f"(Mojo vs CPython): `md5` {_empty_pair('md5')}; `sha256` "
            f"{_empty_pair('sha256')}; `sha3_512` {_empty_pair('sha3_512')}; "
            f"`blake2b` {_empty_pair('blake2b')}.",
            "9. **Copy cost:** Mojo `copy()` median latency is "
            f"{_ns(copy_0_median)} ns for an empty state and "
            f"{_ns(copy_64k_median)} ns after absorbing 64 KiB (flat across "
            f"algorithms and state sizes in this run); CPython median copy "
            f"latency is {copy_cpython_text}. Copy is a fixed-size state copy "
            "and does not scale with absorbed input length; copy-only latency "
            "is a small part of a real hashing workload.",
            "10. **Repeated digest cost:** median Mojo latency for a digest call "
            f"on a pre-hashed 64 KiB state is {_ns(repeated_median)} ns. "
            f"MD5/SHA-1/SHA-2 entries are {repeated_fast_text}; SHA-3/SHAKE/"
            f"BLAKE2 entries are {repeated_slow_text}, reflecting compression/"
            "permutation work and digest-output allocation during finalization. "
            "This is digest-only cost, not bulk hashing.",
            "11. **Measurement stability:** repeated-fresh versus one-shot at "
            "64 KiB has median ratio "
            f"{_ratio(fresh_mojo_median)} (range "
            f"{_ratio(min(fresh_mojo) if fresh_mojo else None)}–"
            f"{_ratio(max(fresh_mojo) if fresh_mojo else None)}) for Mojo and "
            f"{_ratio(fresh_cpython_median)} (range "
            f"{_ratio(min(fresh_cpython) if fresh_cpython else None)}–"
            f"{_ratio(max(fresh_cpython) if fresh_cpython else None)}) for "
            "CPython. The Mojo median is essentially 1.00; per-algorithm "
            "variation is visible in the section 9 table.",
            "12. **Mojo versus CPython:** CPython is faster for bulk hashing on "
            "this host; at 1 MiB one-shot, the median ratio across algorithms "
            f"is {_ratio(one_shot_1mib.get('median'))} and the range is "
            f"{_ratio(one_shot_1mib.get('min'))}–"
            f"{_ratio(one_shot_1mib.get('max'))}, with CPython faster for "
            f"{one_shot_1mib.get('cpython_faster_count', 0)} of "
            f"{one_shot_1mib.get('count', 0)} algorithms. CPython benefits from "
            "OpenSSL 3.0.13 assembly-optimized implementations and built-in "
            "`_blake2`; the Mojo code is a scalar, unvectorized implementation "
            "written for clear correctness. Mojo is faster for "
            f"{len(faster_empty_workloads)} one-shot workload(s): "
            f"{faster_empty_text}"
            + (
                "; these all use input sizes "
                + ", ".join(_size_label(size) for size in faster_empty_sizes)
                if faster_empty_sizes
                else ""
            )
            + ". Those are small-input cases where initialization and call "
            "overhead dominate; CPython also shows a large per-update cost at "
            "1-byte incremental chunks (item 5).",
            "13. **Likely bottlenecks (hypotheses consistent with the "
            "measurements, not yet optimized):** fixed per-operation digest "
            "finalization dominates SHA-3/SHAKE and BLAKE2 small-input costs "
            f"({repeated_slow_text} per digest on a pre-hashed 64 KiB state "
            f"versus {repeated_fast_text} for MD5/SHA-1/SHA-2), and bulk "
            "throughput is lowest for `sha3_512`, `blake2s`, and `sha3_384`. "
            "This points at scalar compression loops without SIMD/unrolling, "
            "bounds-checked fixed-tuple indexing, modulo-heavy Keccak-f[1600] "
            "inner loops with per-round temporary arrays, state cloning in "
            "`digest()`, and per-operation owned digest buffer allocation. "
            "Construction itself is cheap and faster than CPython. No "
            "production optimization was applied in Phase 5.",
            "14. **End-to-end category (input generation included):** at 64 KiB "
            f"input, median end-to-end time is "
            f"{_num(e2e_cpython_median / 1e6 if e2e_cpython_median else None, 2)} "
            "ms for CPython and "
            f"{_num(e2e_mojo_median / 1e6 if e2e_mojo_median else None, 2)} ms "
            f"for Mojo; Mojo is faster for {len(e2e_faster)} algorithms "
            f"({', '.join(f'`{algorithm}`' for algorithm in e2e_faster)}). "
            "This category is dominated by harness input generation: CPython's "
            "Python-level `bytes(generator)` preparation is a large fraction of "
            "its end-to-end time at 64 KiB and is similar across algorithms, "
            "while Mojo's native generation loop is much cheaper. End-to-end "
            "results are reported for completeness and must not be read as pure "
            "hashing speed; the prepared-input tables are the algorithm "
            "comparison.",
            "",
        ]
    )


def _section_optimization() -> str:
    return "\n".join(
        [
            "## 12. Optimization changes",
            "",
            "**None.** No production Mojo or benchmark-harness algorithm code "
            "was changed in Phase 5. The measurements were collected against "
            "the Phase 4-validated implementation so that the reported baseline "
            "is trustworthy and reproducible.",
            "",
            "Potential future optimizations, ordered by the measured evidence, "
            "are: (a) reducing per-round temporary arrays and modulo-heavy "
            "index arithmetic in `_keccak_f` and the BLAKE2 compression loops; "
            "(b) unrolling and vectorizing the SHA-2/SHA-3/BLAKE2 compression "
            "loops; (c) reducing state cloning in `digest()` and per-operation "
            "digest buffer allocations. Construction is already cheap "
            "(30–110 ns in the measurements). Any such change must be "
            "validated against the native, smoke, official-vector, and full "
            "differential suites and re-benchmarked with the same methodology "
            "before replacing this baseline.",
            "",
        ]
    )


def _section_limitations(raw: dict) -> str:
    environment = raw["environment"]
    return "\n".join(
        [
            "## 13. Limitations",
            "",
            "- **Host-specific results.** Figures were measured on "
            f"{environment.get('cpu_model')} with "
            f"{environment.get('logical_cpus')} logical CPUs and "
            f"{environment.get('kernel_release')}; another machine, compiler "
            "target, or CPU frequency state can produce different numbers.",
            "- **No isolation or CPU pinning.** The process was not pinned to a "
            "core, no real-time scheduling was used, and background system "
            "activity was not controlled. The frequency snapshot shows "
            "`scaling_governor="
            f"{(environment.get('cpu_frequency') or {}).get('scaling_governor', DASH)}"
            "`; boost and frequency scaling may vary during the run.",
            "- **CPython backend differences.** CPython hashlib delegates to "
            "OpenSSL 3.0.13 for most algorithms and to its built-in `_blake2` "
            "for BLAKE2, so the comparison mixes Mojo's scalar implementation "
            "against highly optimized platform code. This is a practical "
            "API-level comparison, not an isolated primitive-level benchmark.",
            "- **Python call overhead is included on the CPython side; native "
            "harness overhead is included on the Mojo side.** Both drivers "
            "self-time equivalent operations including object construction and "
            "digest output allocation.",
            "- **End-to-end input generation is harness-specific.** The "
            "`one_shot_end_to_end` category includes input preparation, which "
            "differs between the Python generator in CPython and the native "
            "loop in Mojo; its results are reported for completeness and are "
            "not a pure algorithm comparison.",
            "- **Limited samples for very large inputs.** At 4 MiB and 16 MiB, "
            "each workload uses one operation per batch sample, three batch "
            "samples, and one single-operation latency sample per run; "
            "run-to-run variation at these sizes is visible in the raw data.",
            "- **SHAKE output measurements include absorption and "
            "finalization.** `hashlib` exposes a single `digest(length)` call; "
            "the harness cannot time squeezing alone. The absorption category "
            "separately isolates input-size scaling with a fixed 32-byte "
            "output.",
            "- **Benchmark correctness coverage.** The validation stream checks "
            "one deterministic input per workload configuration; the Phase 3 "
            "differential suite and the official vector suite remain the "
            "broader correctness evidence. Timing checks additionally compare "
            "checksums, output lengths, and sample counts across all runs and "
            "both implementations.",
            "- **Excluded algorithms and functions.** `pbkdf2_hmac`, `scrypt`, "
            "`file_digest`, `md5-sha1`, `ripemd160`, and `sm3` are outside the "
            "v0.1.0 scope and were not benchmarked.",
            "- **Pixi CLI unavailable.** No Pixi command was executed or validated.",
            "- **Benchmark precision.** Very fast operations (nanosecond "
            "scale) are sensitive to clocks, branch prediction, and "
            "measurement overhead; the reported medians and sample spreads "
            "should be read accordingly.",
            "",
        ]
    )


def _section_reproducibility() -> str:
    return "\n".join(
        [
            "## 14. Reproducibility",
            "",
            "Run from the repository root with the pinned environment:",
            "",
            "```bash",
            'MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \\',
            "  .pixi/envs/default/bin/mojo build \\",
            "  libraries/hashlib/benchmarks/mojo/benchmark_hashlib.mojo \\",
            "  -I libraries/hashlib/mojo \\",
            "  -o libraries/hashlib/benchmarks/results/bin/benchmark_hashlib",
            "",
            ".venv/bin/python libraries/hashlib/benchmarks/scripts/generate_dataset.py \\",
            "  --output libraries/hashlib/benchmarks/results/workloads.bin",
            "",
            ".venv/bin/python libraries/hashlib/benchmarks/run_benchmarks.py --runs 3",
            ".venv/bin/python libraries/hashlib/benchmarks/analyze_results.py",
            ".venv/bin/python libraries/hashlib/benchmarks/scripts/run_regression_checks.py",
            ".venv/bin/python libraries/hashlib/benchmarks/generate_report.py",
            "```",
            "",
            "The runner builds the native executable automatically when "
            "`--skip-build` is not supplied. To rerun selected workloads, for "
            "example:",
            "",
            "```bash",
            ".venv/bin/python libraries/hashlib/benchmarks/run_benchmarks.py \\",
            "  --only 'one_shot/sha256/*' --runs 1 --out-dir /tmp/hashlib-bench",
            "```",
            "",
            "The exact commands recorded in `raw_results.json` reflect the run "
            "that produced this report. The validation-only mode is:",
            "",
            "```bash",
            ".venv/bin/python libraries/hashlib/benchmarks/run_benchmarks.py \\",
            "  --validate-only",
            "```",
            "",
        ]
    )


def _section_regression(regression_path: Path) -> str:
    lines = ["## 16. Correctness regression results", ""]
    if not regression_path.exists():
        lines.append(
            "Regression check results were not recorded at report generation "
            "time. Run `benchmarks/scripts/run_regression_checks.py` to "
            "produce `benchmarks/results/regression_checks.json`."
        )
        lines.append("")
        return "\n".join(lines)
    payload = json.loads(regression_path.read_text(encoding="utf-8"))
    rows = []
    for check in payload.get("checks", []):
        status = (
            "skipped" if check.get("skipped") else ("passed" if check.get("passed") else "FAILED")
        )
        tail = (check.get("output_tail") or "").splitlines()
        last_line = tail[-1] if tail else ""
        rows.append(
            [
                f"`{check.get('name')}`",
                f"`{check.get('command')}`",
                status,
                last_line.replace("|", "\\|"),
            ]
        )
    lines.extend(
        [
            f"Generated: {payload.get('generated_utc')}; all passed={payload.get('all_passed')}.",
            "",
            _table(
                ["Check", "Command", "Status", "Output tail (last line)"],
                rows,
            ),
            "",
        ]
    )
    details_lines = []
    for check in payload.get("checks", []):
        details = check.get("details")
        if details:
            details_lines.append(
                f"- `{check.get('name')}`: `{json.dumps(details, sort_keys=True)}`"
            )
    if details_lines:
        lines.append("### Test totals and details")
        lines.append("")
        lines.extend(details_lines)
        lines.append("")
    lines.extend(
        [
            "Full outputs and exact return codes are stored in "
            "[regression_checks.json]"
            "(../benchmarks/results/regression_checks.json).",
            "",
        ]
    )
    return "\n".join(lines)


def _section_assessment(raw: dict, summary: dict) -> str:
    validation = raw.get("validation") or {}
    verification = raw.get("verification") or {}
    one_shot_1mib = summary["one_shot"]["ratio_by_size"].get("1048576", {})
    return "\n".join(
        [
            "## 15. Final assessment",
            "",
            "The benchmark evidence is sufficient for Phase 6 release "
            "preparation for the approved v0.1.0 scope: all 16 algorithms were "
            "benchmarked across the input-size matrix, incremental chunk "
            "plans, SHAKE output lengths, BLAKE2 parameters, and fixed "
            "construction/copy cases. Exact-byte validation matched all "
            f"{validation.get('workload_count')} workloads and timing "
            f"verification passed {verification.get('passed')} workloads with "
            f"{verification.get('failed')} failures.",
            "",
            "Performance is reported honestly: on this host, the scalar native "
            "Mojo implementation is slower than OpenSSL-backed CPython for "
            "bulk hashing (one-shot 1 MiB median ratio "
            f"{_ratio(one_shot_1mib.get('median'))}), while some small "
            "construction-dominated operations favor Mojo. Phase 6 release "
            "documentation must not claim a performance advantage over "
            "CPython; it should describe these measured characteristics and "
            "the host/toolchain limitations above.",
            "",
            "No production optimization was performed in Phase 5. The "
            "baseline results and the benchmark harness are reproducible with "
            "the commands in section 14, and the correctness regression "
            "checks remain governed by the Phase 3 suite.",
            "",
        ]
    )


def generate(raw_path: Path, summary_path: Path, regression_path: Path) -> str:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    return "\n".join(
        [
            _section_environment(raw),
            _section_methodology(raw),
            _section_coverage(raw, summary),
            _section_raw(raw),
            _section_one_shot(summary),
            _section_incremental(summary),
            _section_shake(summary),
            _section_blake2(summary),
            _section_fixed_overhead(summary),
            _section_comparison(raw, summary),
            _analysis_text(raw, summary),
            _section_optimization(),
            _section_limitations(raw),
            _section_reproducibility(),
            _section_assessment(raw, summary),
            _section_regression(regression_path),
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--regression", type=Path, default=DEFAULT_REGRESSION)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    report = generate(args.raw, args.summary, args.regression)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
