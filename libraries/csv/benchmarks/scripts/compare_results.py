#!/usr/bin/env python3
"""Render Markdown tables from a CSV benchmark result document.

Usage:

    python compare_results.py results/baseline.json --output results/baseline_tables.md

The tables are derived purely from the JSON result document; no timing is
performed. Speedup is CPython median time / Mojo median time; >1 means Mojo is
faster.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def fmt_time(ns: float) -> str:
    if ns < 1_000:
        return f"{ns:.0f} ns"
    if ns < 1_000_000:
        return f"{ns / 1_000:.1f} µs"
    if ns < 1_000_000_000:
        return f"{ns / 1_000_000:.2f} ms"
    return f"{ns / 1_000_000_000:.3f} s"


def fmt_size(value: int) -> str:
    if value >= 1048576:
        return f"{value / 1048576:.2f} MiB"
    if value >= 1024:
        return f"{value / 1024:.1f} KiB"
    return f"{value} B"


def median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def _speedup_summary(entries: list[dict]) -> list[str]:
    lines = [
        "| Operation | Workloads | Median | Min | Max | Mojo faster | CPython faster | Equal |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]

    def row(label: str, group: list[dict]) -> str:
        if not group:
            return f"| {label} | 0 | — | — | — | 0 | 0 | 0 |"
        values = sorted(entry["speedup"] for entry in group)
        faster = sum(1 for value in values if value > 1.0)
        slower = sum(1 for value in values if value < 1.0)
        equal = len(values) - faster - slower
        return (
            f"| {label} | {len(values)} | {median(values):.2f}× | "
            f"{values[0]:.2f}× | {values[-1]:.2f}× | {faster} | {slower} | {equal} |"
        )

    parse_group = [entry for entry in entries if entry["operation"] == "parse_csv"]
    write_group = [entry for entry in entries if entry["operation"] == "write_csv"]
    lines.append(row("parse_csv", parse_group))
    lines.append(row("write_csv", write_group))
    all_values = sorted(entry["speedup"] for entry in entries)
    faster = sum(1 for value in all_values if value > 1.0)
    slower = sum(1 for value in all_values if value < 1.0)
    equal = len(all_values) - faster - slower
    lines.append(
        f"| **all** | **{len(all_values)}** | **{median(all_values):.2f}×** | "
        f"**{all_values[0]:.2f}×** | **{all_values[-1]:.2f}×** | **{faster}** | "
        f"**{slower}** | **{equal}** |"
    )
    lines.append("")
    return lines


def _scaling_table(entries: list[dict], prefix: str) -> list[str]:
    group = sorted(
        [entry for entry in entries if entry["id"].startswith(prefix)],
        key=lambda entry: entry["row_count"],
    )
    lines = [
        "| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for entry in group:
        lines.append(
            f"| {entry['row_count']:,} | {fmt_size(entry['input_bytes'])} | "
            f"{fmt_time(entry['per_op_ns']['python'])} | "
            f"{fmt_time(entry['per_op_ns']['mojo'])} | "
            f"{entry['throughput_mib_s']['python']:.2f} | "
            f"{entry['throughput_mib_s']['mojo']:.2f} | "
            f"{entry['speedup']:.2f}× |"
        )
    return lines + [""]


def _workload_table(entries: list[dict], operation: str) -> list[str]:
    group = sorted(
        [entry for entry in entries if entry["operation"] == operation],
        key=lambda entry: entry["id"],
    )
    lines = [
        "| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for entry in group:
        lines.append(
            f"| `{entry['id']}` | {entry['row_count']:,} | "
            f"{fmt_size(entry['input_bytes'])} | "
            f"{fmt_time(entry['per_op_ns']['python'])} | "
            f"{fmt_time(entry['per_op_ns']['mojo'])} | "
            f"{entry['throughput_mib_s']['python']:.2f} | "
            f"{entry['throughput_mib_s']['mojo']:.2f} | "
            f"{entry['speedup']:.2f}× |"
        )
    return lines + [""]


def render(document: dict) -> str:
    meta = document["meta"]
    env = document["environment"]
    entries = document["workloads"]
    lines = [
        f"# CSV benchmark tables — {meta.get('label', '')}",
        "",
        "Speedup = CPython median per-operation time ÷ Mojo median per-operation time; "
        "values >1 mean Mojo is faster. Per-operation time is pooled median batch time ÷ reps.",
        "",
        "## Environment",
        "",
        "| Item | Value |",
        "|---|---|",
        f"| CPU | {env['cpu']} |",
        f"| Logical cores | {env['logical_cores']} |",
        f"| RAM | {env['memory_total_kib'] / 1024 / 1024:.2f} GiB |",
        f"| OS | {env['os']} |",
        f"| Kernel | {env['kernel']} |",
        f"| Mojo | {env['mojo_version']} |",
        f"| CPython oracle | {env['cpython_version']} at `{env['cpython_path']}` |",
        f"| Pixi | {env['pixi']} |",
        f"| Workloads / runs | {meta['workloads']} / {meta['runs']} |",
        f"| Validation stream | {meta.get('validation_stream_bytes', 0)} bytes exact match |",
        f"| Driver seconds | {meta['driver_seconds']} |",
        f"| Timestamp (UTC) | {env['timestamp_utc']} |",
        "",
        "## Speedup summary",
        "",
        *_speedup_summary(entries),
        "## Parsing scaling (`parse-mixed-*`)",
        "",
        *_scaling_table(entries, "parse-mixed-"),
        "## Writing scaling (`write-simple-*`)",
        "",
        *_scaling_table(entries, "write-simple-"),
        "## Parsing workloads",
        "",
        *_workload_table(entries, "parse_csv"),
        "## Writing workloads",
        "",
        *_workload_table(entries, "write_csv"),
    ]
    top_faster = sorted(entries, key=lambda entry: entry["speedup"], reverse=True)[:8]
    top_slower = sorted(entries, key=lambda entry: entry["speedup"])[:8]
    lines += [
        "## Largest speedups (Mojo faster)",
        "",
        "| Workload | Speedup | Py per op | Mojo per op |",
        "|---|---:|---:|---:|",
    ]
    for entry in top_faster:
        lines.append(
            f"| `{entry['id']}` | {entry['speedup']:.2f}× | "
            f"{fmt_time(entry['per_op_ns']['python'])} | "
            f"{fmt_time(entry['per_op_ns']['mojo'])} |"
        )
    lines += [
        "",
        "## Largest slowdowns (CPython faster)",
        "",
        "| Workload | Speedup | Py per op | Mojo per op |",
        "|---|---:|---:|---:|",
    ]
    for entry in top_slower:
        lines.append(
            f"| `{entry['id']}` | {entry['speedup']:.2f}× | "
            f"{fmt_time(entry['per_op_ns']['python'])} | "
            f"{fmt_time(entry['per_op_ns']['mojo'])} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("result", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    document = json.loads(args.result.read_text(encoding="utf-8"))
    rendered = render(document)
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
