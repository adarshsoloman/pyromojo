#!/usr/bin/env python3
"""Render Markdown analysis tables from mojo_re benchmark results."""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any


def fmt_ns(value: float | None) -> str:
    if value is None:
        return "—"
    if value < 1_000:
        return f"{value:.1f} ns"
    if value < 1_000_000:
        return f"{value / 1_000:.2f} us"
    if value < 1_000_000_000:
        return f"{value / 1_000_000:.3f} ms"
    return f"{value / 1_000_000_000:.3f} s"


def fmt_speedup(value: float | None) -> str:
    if value is None:
        return "—"
    if value >= 100:
        return f"{value:.1f}x"
    if value >= 10:
        return f"{value:.2f}x"
    if value >= 1:
        return f"{value:.3f}x"
    if value >= 0.01:
        return f"{value:.3f}x"
    return f"{value:.4f}x"


def fmt_rate(value: float | None, unit: str = "ops") -> str:
    if value is None:
        return "—"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f} M{unit}/s"
    if value >= 1_000:
        return f"{value / 1_000:.1f} k{unit}/s"
    return f"{value:.1f} {unit}/s"


def fmt_int(value: int | None) -> str:
    if value is None:
        return "—"
    return f"{value:,}"


def fmt_pct(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.1f}%"


def fmt_kib(value: int | None) -> str:
    if value is None:
        return "—"
    return f"{value:,} KiB"


def _row(identifier: str, item: dict[str, Any], meta: dict[str, Any]) -> str:
    mojo = item["mojo"]
    cpython = item["cpython"]
    speedup = item["speedup_cpython_over_mojo"]
    return (
        f"| `{identifier}` | {item['operation']} | "
        f"{fmt_int(meta.get('input_codepoints'))} | {meta.get('reps')} | "
        f"{fmt_ns(mojo.get('median_latency_ns_per_operation'))} | "
        f"{fmt_ns(cpython.get('median_latency_ns_per_operation'))} | "
        f"{fmt_speedup(speedup)} | "
        f"{fmt_pct(mojo.get('coefficient_of_variation'))} | "
        f"{fmt_pct(cpython.get('coefficient_of_variation'))} |"
    )


def _section(
    lines: list[str],
    title: str,
    ids: list[str],
    metadata: dict[str, Any],
    results: dict[str, Any],
    *,
    include_throughput: bool = False,
    include_pattern: bool = False,
) -> None:
    if not ids:
        return
    lines.append(f"### {title}")
    lines.append("")
    header = (
        "| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | "
        "Speedup | Mojo CV | CPython CV |"
    )
    separator = "|---|---|---:|---:|---:|---:|---:|---:|---:|"
    if include_throughput:
        header = (
            "| Workload | Op | Input cp | Input bytes | Reps | Mojo med/op | "
            "CPython med/op | Speedup | Mojo ops/s | CPython ops/s | Mojo CV | CPython CV |"
        )
        separator = "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    elif include_pattern:
        header = (
            "| Workload | Op | Pattern cp | Groups | Reps | Mojo med/op | "
            "CPython med/op | Speedup | Mojo CV | CPython CV |"
        )
        separator = "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"
    lines.append(header)
    lines.append(separator)
    for identifier in ids:
        item = results[identifier]
        meta = metadata[identifier]
        mojo = item["mojo"]
        cpython = item["cpython"]
        base = f"| `{identifier}` | {item['operation']} | "
        if include_throughput:
            row = (
                base
                + f"{fmt_int(meta.get('input_codepoints'))} | "
                + f"{fmt_int(meta.get('input_bytes'))} | {meta.get('reps')} | "
                + f"{fmt_ns(mojo.get('median_latency_ns_per_operation'))} | "
                + f"{fmt_ns(cpython.get('median_latency_ns_per_operation'))} | "
                + f"{fmt_speedup(item['speedup_cpython_over_mojo'])} | "
                + f"{fmt_rate(mojo.get('operations_per_second'))} | "
                + f"{fmt_rate(cpython.get('operations_per_second'))} | "
                + f"{fmt_pct(mojo.get('coefficient_of_variation'))} | "
                + f"{fmt_pct(cpython.get('coefficient_of_variation'))} |"
            )
        elif include_pattern:
            row = (
                base
                + f"{fmt_int(meta.get('pattern_codepoints'))} | "
                + f"{fmt_int(meta.get('pattern_groups'))} | {meta.get('reps')} | "
                + f"{fmt_ns(mojo.get('median_latency_ns_per_operation'))} | "
                + f"{fmt_ns(cpython.get('median_latency_ns_per_operation'))} | "
                + f"{fmt_speedup(item['speedup_cpython_over_mojo'])} | "
                + f"{fmt_pct(mojo.get('coefficient_of_variation'))} | "
                + f"{fmt_pct(cpython.get('coefficient_of_variation'))} |"
            )
        else:
            row = _row(identifier, item, meta)
        lines.append(row)
    lines.append("")


def _memory_section(lines: list[str], memory: dict[str, Any]) -> None:
    lines.append("## Memory results (fresh-process peak RSS)")
    lines.append("")
    baseline = memory.get("empty_process_baseline", {})
    lines.append(
        "Empty-dataset driver process peak RSS: "
        f"Mojo `{fmt_kib(baseline.get('mojo', {}).get('peak_rss_kib'))}`, "
        f"CPython `{fmt_kib(baseline.get('cpython', {}).get('peak_rss_kib'))}`. "
        "Measurements are Linux `ru_maxrss` values (KiB) from fresh child "
        "processes; incremental = operation peak − prepare-only peak for the "
        "same implementation."
    )
    lines.append("")
    lines.append(
        "| Case | Op | Input bytes | Input cp | Pattern cp | Groups | Reps | "
        "Mojo prep | Mojo op | Mojo delta | CPython prep | CPython op | CPython delta |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for case in memory.get("cases", []):
        mojo = case["mojo"]
        cpython = case["cpython"]
        lines.append(
            f"| `{case['id']}` | {case['operation']} | "
            f"{fmt_int(case.get('input_bytes'))} | {fmt_int(case.get('input_codepoints'))} | "
            f"{fmt_int(case.get('pattern_codepoints'))} | {fmt_int(case.get('pattern_groups'))} | "
            f"{case.get('reps')} | {fmt_kib(mojo.get('prepare_peak_rss_kib'))} | "
            f"{fmt_kib(mojo.get('operation_peak_rss_kib'))} | "
            f"{fmt_kib(mojo.get('incremental_peak_rss_kib'))} | "
            f"{fmt_kib(cpython.get('prepare_peak_rss_kib'))} | "
            f"{fmt_kib(cpython.get('operation_peak_rss_kib'))} | "
            f"{fmt_kib(cpython.get('incremental_peak_rss_kib'))} |"
        )
    lines.append("")


def render(document: dict[str, Any], memory: dict[str, Any] | None) -> str:
    lines: list[str] = []
    label = document.get("label", "benchmark")
    lines.append(f"# mojo_re v0.1.0 benchmark tables — {label}")
    lines.append("")
    env = document["environment"]
    lines.append("## Environment and dataset")
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("|---|---|")
    for key in (
        "os",
        "kernel",
        "architecture",
        "cpu_model",
        "physical_cores",
        "logical_cores",
        "total_ram_bytes",
        "available_ram_bytes_at_start",
        "mojo_version",
        "cpython_version",
        "driver_python_version",
        "ruff_version",
        "benchmark_runner_version",
    ):
        lines.append(f"| {key} | {env.get(key)} |")
    dataset = document["dataset"]
    validation = dataset["validation"]
    lines.append(
        f"| dataset | {dataset.get('set')} ({dataset.get('workload_count')} workloads, "
        f"{dataset.get('bytes')} bytes, sha256 `{dataset.get('sha256')}`) |"
    )
    lines.append(
        f"| validation | matched={validation.get('matched')}, "
        f"{validation.get('workload_count')} results, "
        f"{validation.get('bytes')} bytes, sha256 `{validation.get('sha256')}` |"
    )
    runs = document["methodology"].get("process_runs")
    lines.append(f"| process runs | {runs} |")
    lines.append("")
    lines.append(
        "Speedup = CPython median / Mojo median (>1.0 means Mojo faster; "
        "<1.0 means CPython faster). Med/op is the median sample time divided "
        "by repetitions per sample."
    )
    lines.append("")

    metadata = {item["id"]: item for item in document["workloads"]}
    results = document["results"]
    lines.append("## Category summary")
    lines.append("")
    lines.append(
        "| Category | Workloads | Mojo faster | CPython faster | Similar | "
        "Median speedup | Min speedup | Max speedup |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    categories: dict[str, list[str]] = {}
    for identifier, item in results.items():
        categories.setdefault(item["category"], []).append(identifier)
    for category in sorted(categories):
        ids = categories[category]
        speedups = [results[i]["speedup_cpython_over_mojo"] for i in ids]
        wins = sum(1 for item in ids if results[item]["relative"] == "mojo_faster")
        losses = sum(1 for item in ids if results[item]["relative"] == "cpython_faster")
        similar = len(ids) - wins - losses
        lines.append(
            f"| {category} | {len(ids)} | {wins} | {losses} | {similar} | "
            f"{fmt_speedup(statistics.median(speedups))} | "
            f"{fmt_speedup(min(speedups))} | {fmt_speedup(max(speedups))} |"
        )
    lines.append("")

    compile_ids = [
        identifier
        for identifier in sorted(results)
        if metadata[identifier]["operation"] == "compile"
    ]
    _section(
        lines,
        "Compilation workloads",
        compile_ids,
        metadata,
        results,
        include_pattern=True,
    )
    combined_ids = [
        identifier
        for identifier in sorted(results)
        if metadata[identifier]["operation"] == "compile_search"
    ]
    _section(
        lines,
        "Combined compile + search workloads",
        combined_ids,
        metadata,
        results,
    )
    for category in sorted(categories):
        if category in ("compilation", "scaling", "backtracking", "memory"):
            continue
        ids = sorted(categories[category])
        _section(lines, f"Feature category: {category}", ids, metadata, results)

    scaling_ids = sorted(categories.get("scaling", []))
    _section(
        lines,
        "Scaling workloads",
        scaling_ids,
        metadata,
        results,
        include_throughput=True,
    )
    backtracking_ids = sorted(categories.get("backtracking", []))
    _section(
        lines,
        "Backtracking workloads",
        backtracking_ids,
        metadata,
        results,
        include_throughput=False,
    )

    lines.append("## Largest speedups and regressions")
    lines.append("")
    ranked = sorted(results.items(), key=lambda pair: pair[1]["speedup_cpython_over_mojo"])
    lines.append("### Highest Mojo speedups (CPython-faster direction lowest)")
    lines.append("")
    lines.append("| Workload | Category | Op | Speedup | Mojo med/op | CPython med/op |")
    lines.append("|---|---|---|---:|---:|---:|")
    for identifier, item in reversed(ranked[-15:]):
        lines.append(
            f"| `{identifier}` | {item['category']} | {item['operation']} | "
            f"{fmt_speedup(item['speedup_cpython_over_mojo'])} | "
            f"{fmt_ns(item['mojo']['median_latency_ns_per_operation'])} | "
            f"{fmt_ns(item['cpython']['median_latency_ns_per_operation'])} |"
        )
    lines.append("")
    lines.append("### Largest CPython speedups / Mojo regressions")
    lines.append("")
    lines.append("| Workload | Category | Op | Speedup | Mojo med/op | CPython med/op |")
    lines.append("|---|---|---|---:|---:|---:|")
    for identifier, item in ranked[:15]:
        lines.append(
            f"| `{identifier}` | {item['category']} | {item['operation']} | "
            f"{fmt_speedup(item['speedup_cpython_over_mojo'])} | "
            f"{fmt_ns(item['mojo']['median_latency_ns_per_operation'])} | "
            f"{fmt_ns(item['cpython']['median_latency_ns_per_operation'])} |"
        )
    lines.append("")
    if memory is not None:
        _memory_section(lines, memory)
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("result", help="benchmark result JSON")
    parser.add_argument("--output", default="")
    parser.add_argument("--memory", default="")
    args = parser.parse_args()
    document = json.loads(Path(args.result).read_text(encoding="utf-8"))
    memory = None
    if args.memory:
        memory = json.loads(Path(args.memory).read_text(encoding="utf-8"))
    text = render(document, memory)
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
        print(f"wrote {output}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
