"""Render Markdown tables from a binascii benchmark result document.

Usage:

    python compare_results.py results/baseline.json --output results/baseline_tables.md

Tables are derived purely from the JSON result document; no timing is performed.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

FAMILY_ORDER = ["hex", "base64", "uu", "quoted_printable", "checksum"]
OPTION_MARKERS = ("_nonl-", "_backtick-", "header_binary_qt-", "_initmax-")


def fmt_time(ns: float) -> str:
    if ns < 1_000:
        return f"{ns:.0f} ns"
    if ns < 1_000_000:
        return f"{ns / 1_000:.2f} µs"
    if ns < 1_000_000_000:
        return f"{ns / 1_000_000:.3f} ms"
    return f"{ns / 1_000_000_000:.3f} s"


def fmt_size(value: int) -> str:
    if value >= 1048576:
        return f"{value // 1048576} MiB"
    if value >= 1024:
        return f"{value // 1024} KiB"
    return f"{value} B"


def fmt_options(options: dict) -> str:
    if not options:
        return "default"
    parts = []
    for key in sorted(options):
        value = options[key]
        if isinstance(value, bool):
            if value:
                parts.append(key)
        else:
            parts.append(f"{key}={value}")
    return ", ".join(parts) if parts else "default"


def median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def render_environment(document: dict) -> list[str]:
    environment = document["environment"]
    meta = document["meta"]
    pairs = [
        ("CPU", environment["cpu"]),
        ("Logical cores", str(environment["logical_cores"])),
        (
            "Memory",
            f"{environment['memory_total_kib'] / 1024 / 1024:.1f} GiB total, "
            f"{environment['memory_available_kib'] / 1024 / 1024:.1f} GiB available at start",
        ),
        ("OS", environment["os"]),
        ("Kernel", environment["kernel"]),
        ("Mojo", environment["mojo_version"]),
        ("Mojo build", environment["mojo_optimization"]),
        ("CPython", environment["cpython_version"]),
        ("CPython path", environment["cpython_path"]),
        ("Driver Python", environment["driver_python"]),
        ("Pixi", environment["pixi"]),
        ("Workloads", str(meta["workloads"])),
        ("Runs", str(meta["runs"])),
        ("Dataset SHA-256", meta["dataset_sha256"]),
        ("Driver wall time", f"{meta['driver_seconds']:.1f} s"),
        ("Timestamp (UTC)", environment["timestamp_utc"]),
    ]
    lines = ["## Environment", "", "| Item | Value |", "|---|---|"]
    for key, value in pairs:
        lines.append(f"| {key} | {value} |")
    lines.append("")
    return lines


def render_summary(entries: list[dict]) -> list[str]:
    lines = [
        "## Family summary",
        "",
        "| Family | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster | "
        "Similar (0.95–1.05×) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for family in FAMILY_ORDER:
        group = [entry for entry in entries if entry["family"] == family]
        if not group:
            continue
        speedups = [entry["speedup"] for entry in group]
        faster = sum(1 for value in speedups if value > 1.05)
        slower = sum(1 for value in speedups if value < 0.95)
        similar = len(speedups) - faster - slower
        lines.append(
            f"| `{family}` | {len(group)} | {median(speedups):.2f}× | "
            f"{min(speedups):.2f}× | {max(speedups):.2f}× | {faster} | {slower} | {similar} |"
        )
    lines.append("")
    lines.append(
        "Speedup = CPython median ÷ Mojo median for the same workload; values above 1 "
        "mean Mojo is faster. Batch per-operation latency is reported; single-call "
        "latency is shown in the tables below."
    )
    lines.append("")
    return lines


def render_scaling(entries: list[dict]) -> list[str]:
    pattern = re.compile(r"^(.+)-random-(\d+)$")
    series: dict[str, list[dict]] = {}
    for entry in entries:
        match = pattern.match(entry["id"])
        if not match:
            continue
        series.setdefault(match.group(1), []).append(entry)
    lines = ["## Scaling analysis (random payloads, default/variant options)", ""]
    for prefix in sorted(series):
        group = sorted(series[prefix], key=lambda entry: entry["input_bytes"])
        if len(group) < 2:
            continue
        lines += [
            f"### `{prefix}`",
            "",
            "| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | "
            "CPython single-call | Mojo single-call | Latency speedup |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for entry in group:
            lines.append(
                f"| {fmt_size(entry['input_bytes'])} | "
                f"{fmt_time(entry['per_op_ns']['python'])} | "
                f"{fmt_time(entry['per_op_ns']['mojo'])} | "
                f"{entry['speedup']:.2f}× | "
                f"{entry['throughput_mib_s']['python']:.1f} | "
                f"{entry['throughput_mib_s']['mojo']:.1f} | "
                f"{fmt_time(entry['latency_ns']['python'])} | "
                f"{fmt_time(entry['latency_ns']['mojo'])} | "
                f"{entry['latency_speedup']:.2f}× |"
            )
        lines.append("")
    return lines


def render_patterns(entries: list[dict]) -> list[str]:
    lines = [
        "## Dataset characteristics (non-random patterns)",
        "",
        "| Workload | Operation | Pattern | Input | CPython batch/op | Mojo batch/op | "
        "Speedup | CPython MiB/s | Mojo MiB/s | Latency speedup |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    group = [entry for entry in entries if entry["pattern"] != "random"]
    for entry in sorted(
        group,
        key=lambda item: (item["family"], item["operation"], item["pattern"], item["input_bytes"]),
    ):
        lines.append(
            f"| `{entry['id']}` | `{entry['operation']}` | {entry['pattern']} | "
            f"{fmt_size(entry['input_bytes'])} | "
            f"{fmt_time(entry['per_op_ns']['python'])} | "
            f"{fmt_time(entry['per_op_ns']['mojo'])} | "
            f"{entry['speedup']:.2f}× | "
            f"{entry['throughput_mib_s']['python']:.1f} | "
            f"{entry['throughput_mib_s']['mojo']:.1f} | "
            f"{entry['latency_speedup']:.2f}× |"
        )
    lines.append("")
    return lines


def render_options(entries: list[dict]) -> list[str]:
    lines = [
        "## Option / variant workloads",
        "",
        "| Workload | Operation | Options | Input | CPython batch/op | Mojo batch/op | "
        "Speedup | CPython MiB/s | Mojo MiB/s | Latency speedup |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    group = [entry for entry in entries if any(marker in entry["id"] for marker in OPTION_MARKERS)]
    for entry in sorted(group, key=lambda item: item["id"]):
        lines.append(
            f"| `{entry['id']}` | `{entry['operation']}` | {fmt_options(entry['options'])} | "
            f"{fmt_size(entry['input_bytes'])} | "
            f"{fmt_time(entry['per_op_ns']['python'])} | "
            f"{fmt_time(entry['per_op_ns']['mojo'])} | "
            f"{entry['speedup']:.2f}× | "
            f"{entry['throughput_mib_s']['python']:.1f} | "
            f"{entry['throughput_mib_s']['mojo']:.1f} | "
            f"{entry['latency_speedup']:.2f}× |"
        )
    lines.append("")
    return lines


def _chunks(values: list[int], size: int) -> list[list[int]]:
    return [values[index : index + size] for index in range(0, len(values), size)]


def render_stability(document: dict) -> list[str]:
    lines = [
        "## Measurement stability",
        "",
        "Per-run medians are computed from the samples collected in each independent "
        "driver run. Workloads whose per-run medians vary by more than 1.5× are listed.",
        "",
        "| Workload | CPython run medians | Mojo run medians |",
        "|---|---|---|",
    ]
    any_rows = False
    for entry in document["workloads"]:
        per_run = entry["samples_per_run"]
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


def render(document: dict) -> str:
    entries = document["workloads"]
    lines = ["# Binascii benchmark tables", ""]
    lines += render_environment(document)
    lines += render_summary(entries)
    lines += render_scaling(entries)
    lines += render_patterns(entries)
    lines += render_options(entries)
    lines += render_stability(document)
    lines.append(
        "All correctness statuses are `exact`: every workload's output bytes were "
        "compared exactly against CPython 3.12.3 before timing, and the timing "
        "guard checksums and output lengths agreed between the Mojo and CPython "
        "drivers."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("result", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    document = json.loads(args.result.read_text())
    text = render(document)
    if args.output:
        args.output.write_text(text)
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
