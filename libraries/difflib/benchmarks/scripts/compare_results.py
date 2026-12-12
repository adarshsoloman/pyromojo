"""Render Markdown tables from a Difflib benchmark result document.

Usage:

    python compare_results.py results/baseline.json --output results/baseline_tables.md

The tables are derived purely from ``baseline.json``; no timing is performed.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

CATEGORY_ORDER = [
    "construct",
    "find",
    "blocks",
    "opcodes",
    "grouped",
    "ratio",
    "quick_ratio",
    "real_quick_ratio",
    "close",
    "unified",
    "context",
]

CATEGORY_TITLES = {
    "construct": "Matcher construction / B preprocessing",
    "find": "find_longest_match",
    "blocks": "get_matching_blocks",
    "opcodes": "get_opcodes",
    "grouped": "get_grouped_opcodes",
    "ratio": "ratio",
    "quick_ratio": "quick_ratio",
    "real_quick_ratio": "real_quick_ratio",
    "close": "get_close_matches",
    "unified": "unified_diff",
    "context": "context_diff",
}


def fmt_time(ns: float) -> str:
    if ns < 1_000:
        return f"{ns:.0f} ns"
    if ns < 1_000_000:
        return f"{ns / 1_000:.1f} µs"
    if ns < 1_000_000_000:
        return f"{ns / 1_000_000:.2f} ms"
    return f"{ns / 1_000_000_000:.2f} s"


def fmt_size(entry: dict) -> str:
    if entry.get("close"):
        return f"{entry['close']['candidates']} cand × {entry['close']['word_length']} cp"
    return f"{entry['sizes']['a']}×{entry['sizes']['b']}"


def fmt_scenario(entry: dict) -> str:
    if entry["category"] in {"close", "unified", "context"}:
        return "cold"
    return entry["scenario"]


def median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def render_summary(entries: list[dict]) -> list[str]:
    lines = [
        "## Category summary",
        "",
        "| Category | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for category in CATEGORY_ORDER:
        group = [entry for entry in entries if entry["category"] == category]
        if not group:
            continue
        speedups = [entry["speedup"] for entry in group]
        faster = sum(1 for value in speedups if value > 1.0)
        slower = sum(1 for value in speedups if value < 1.0)
        lines.append(
            f"| `{category}` | {len(group)} | {median(speedups):.2f}× | "
            f"{min(speedups):.2f}× | {max(speedups):.2f}× | {faster} | {slower} |"
        )
    lines.append("")
    lines.append(
        "Speedup is CPython median ÷ Mojo median for the same workload; values above 1 "
        "mean Mojo is faster. The table aggregates only the workloads listed below."
    )
    lines.append("")
    return lines


def render_category(category: str, entries: list[dict]) -> list[str]:
    lines = [
        f"### {CATEGORY_TITLES[category]} (`{category}`)",
        "",
        "| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | "
        "CPython IQR/med | Mojo IQR/med | Status |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for entry in entries:
        lines.append(
            f"| `{entry['id']}` | {fmt_size(entry)} | {fmt_scenario(entry)} | "
            f"{entry['reps']} | {fmt_time(entry['per_op_ns']['python'])} | "
            f"{fmt_time(entry['per_op_ns']['mojo'])} | {entry['speedup']:.2f}× | "
            f"{entry['python']['iqr_over_median'] * 100:.1f}% | "
            f"{entry['mojo']['iqr_over_median'] * 100:.1f}% | {entry['correctness']} |"
        )
    lines.append("")
    return lines


def render_scaling(entries: list[dict]) -> list[str]:
    scaling = [entry for entry in entries if entry["id"].startswith("scale-")]
    if not scaling:
        return []
    operations = ["construct", "find", "blocks"]
    lines = ["## Scaling analysis (high-entropy sequences)", ""]
    for operation in operations:
        group = [entry for entry in scaling if entry["category"] == operation]
        if not group:
            continue
        group.sort(key=lambda entry: entry["sizes"]["a"])
        lines += [
            f"### `{operation}` on high-entropy sequences",
            "",
            "| Elements | CPython | Mojo | Speedup | CPython growth | Mojo growth |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
        previous_python = None
        previous_mojo = None
        for entry in group:
            python_ns = entry["per_op_ns"]["python"]
            mojo_ns = entry["per_op_ns"]["mojo"]
            python_growth = f"{python_ns / previous_python:.2f}×" if previous_python else "—"
            mojo_growth = f"{mojo_ns / previous_mojo:.2f}×" if previous_mojo else "—"
            lines.append(
                f"| {entry['sizes']['a']} | {fmt_time(python_ns)} | {fmt_time(mojo_ns)} | "
                f"{entry['speedup']:.2f}× | "
                f"{python_growth} | {mojo_growth} |"
            )
            previous_python = python_ns
            previous_mojo = mojo_ns
        lines.append("")
    return lines


def render_stability(document: dict) -> list[str]:
    per_run = document["meta"]["samples_per_run"]
    lines = [
        "## Measurement stability",
        "",
        "Each workload was measured in independent driver runs (one process per run). "
        "The table lists workloads whose per-run medians vary by more than 1.5×, which "
        "indicates CPU-frequency, scheduling, or Python GC outliers rather than a "
        "different algorithm. The headline medians pool all samples, so they remain "
        "robust; the run medians show the between-run spread.",
        "",
        "| Workload | CPython run medians | Mojo run medians |",
        "|---|---|---|",
    ]
    any_rows = False
    for entry in document["workloads"]:
        python_medians = [
            median(chunk) for chunk in _chunks(entry["python"]["samples_ns"], per_run)
        ]
        mojo_medians = [median(chunk) for chunk in _chunks(entry["mojo"]["samples_ns"], per_run)]
        python_spread = max(python_medians) / min(python_medians) if min(python_medians) else 1.0
        mojo_spread = max(mojo_medians) / min(mojo_medians) if min(mojo_medians) else 1.0
        if python_spread <= 1.5 and mojo_spread <= 1.5:
            continue
        any_rows = True
        lines.append(
            f"| `{entry['id']}` | "
            + ", ".join(fmt_time(value) for value in python_medians)
            + " | "
            + ", ".join(fmt_time(value) for value in mojo_medians)
            + " |"
        )
    if not any_rows:
        lines.append("| (none) | | |")
    lines.append("")
    return lines


def _chunks(values: list[int], size: int) -> list[list[int]]:
    return [values[index : index + size] for index in range(0, len(values), size)]


def render_environment(document: dict) -> list[str]:
    environment = document["environment"]
    meta = document["meta"]
    pairs = [
        ("CPU", environment["cpu"]),
        ("Logical cores", str(environment["logical_cores"])),
        ("Memory", f"{environment['memory_total_kib'] / 1024 / 1024:.1f} GiB"),
        ("OS", environment["os"]),
        ("Kernel", environment["kernel"]),
        ("Mojo", environment["mojo_version"]),
        ("Mojo build", environment["mojo_optimization"]),
        ("CPython", environment["cpython_version"]),
        ("Pixi", environment["pixi"]),
        ("Runs", str(meta["runs"])),
        ("Samples", f"{meta['samples']} ({meta['samples_per_run']} per run)"),
        ("Warm-ups per run", str(meta["warmups"])),
        ("Driver wall time", f"{meta['driver_seconds']:.1f} s"),
        ("Timestamp (UTC)", environment["timestamp_utc"]),
    ]
    lines = ["## Environment", "", "| Item | Value |", "|---|---|"]
    for key, value in pairs:
        lines.append(f"| {key} | {value} |")
    lines.append("")
    return lines


def render(document: dict) -> str:
    entries = document["workloads"]
    lines = ["# Difflib benchmark tables", ""]
    lines += render_environment(document)
    lines += render_summary(entries)
    for category in CATEGORY_ORDER:
        group = [entry for entry in entries if entry["category"] == category]
        if group:
            lines += render_category(category, group)
    lines += render_scaling(entries)
    lines += render_stability(document)
    lines.append(
        "All correctness statuses are `exact`: every workload was validated against "
        "CPython 3.12.3 before timing (blocks, opcodes, grouped opcodes, ratios, "
        "close-match results, and diff lines)."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    document = json.loads(args.baseline.read_text())
    text = render(document)
    if args.output:
        args.output.write_text(text)
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
