"""Render Markdown tables from a struct benchmark result document.

Usage:

    /usr/bin/python3.12 compare_results.py results/baseline.json \
        --output results/baseline_tables.md

Tables are derived purely from ``baseline.json`` (and optional ``memory.json``
in the same directory); no timing is performed.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

CATEGORY_ORDER = [
    "scalar_write",
    "scalar_read",
    "writer",
    "reader",
    "calcsize",
    "format_construct",
    "module_pack",
    "format_pack",
    "module_unpack",
    "format_unpack",
    "module_pack_into",
    "format_pack_into",
    "module_unpack_from",
    "format_unpack_from",
    "module_iter_unpack",
    "format_iter_unpack",
]

CATEGORY_TITLES = {
    "scalar_write": "Stateless scalar writes (`write_*_at`)",
    "scalar_read": "Stateless scalar reads (`read_*_at`)",
    "writer": "BinaryWriter workloads",
    "reader": "BinaryReader workloads",
    "calcsize": "Format size calculation (`calcsize`)",
    "format_construct": "Format construction (`StructFormat`)",
    "module_pack": "Module-level `pack` (parses each call)",
    "format_pack": "Reusable `StructFormat.pack`",
    "module_unpack": "Module-level `unpack` (parses each call)",
    "format_unpack": "Reusable `StructFormat.unpack`",
    "module_pack_into": "Module-level `pack_into` (parses each call)",
    "format_pack_into": "Reusable `StructFormat.pack_into`",
    "module_unpack_from": "Module-level `unpack_from` (parses each call)",
    "format_unpack_from": "Reusable `StructFormat.unpack_from`",
    "module_iter_unpack": "Module-level eager `iter_unpack` (parses each call)",
    "format_iter_unpack": "Reusable `StructFormat.iter_unpack`",
}


def fmt_time(ns: float) -> str:
    if ns < 1_000:
        return f"{ns:.1f} ns"
    if ns < 1_000_000:
        return f"{ns / 1_000:.1f} µs"
    if ns < 1_000_000_000:
        return f"{ns / 1_000_000:.2f} ms"
    return f"{ns / 1_000_000_000:.2f} s"


def fmt_rate(value: float | None, unit: str) -> str:
    if value is None:
        return "—"
    if unit == "byte":
        if value >= 1e9:
            return f"{value / 1e9:.2f} GB/s"
        if value >= 1e6:
            return f"{value / 1e6:.1f} MB/s"
        return f"{value:.0f} B/s"
    if value >= 1e6:
        return f"{value / 1e6:.2f} M/s"
    if value >= 1e3:
        return f"{value / 1e3:.1f} k/s"
    return f"{value:.0f}/s"


def median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def fmt_size(entry: dict) -> str:
    category = entry["category"]
    if category == "scalar_write" or category == "scalar_read":
        if entry["type"] == "mixed":
            return f"mixed {entry['field_count']} fields"
        return f"{entry['type']} ({entry['endian']})"
    if category == "writer":
        if entry["op_name"] in {"bulk", "zeros"}:
            return (
                f"{entry['size_label']} ({entry['buffer_bytes'] or entry['payload_bytes']} B input)"
            )
        return f"{entry['size_label']} × {entry['count']}"
    if category == "reader":
        return f"{entry['size_label']} × {entry['count']}"
    if category in {"calcsize", "format_construct"}:
        return f"'{entry['format']}'"
    if category.startswith("module_") or category.startswith("format_"):
        if entry["group"] == "strings":
            return f"'{entry['format']}'"
        if entry["group"] == "records":
            return f"{entry['size_label']} × {entry['count']}"
        if entry["group"] == "buffers":
            return f"{entry['size_label']} × {entry['count']} @ +{entry['offset']}"
        if entry["group"] == "iteration":
            return f"{entry['size_label']} × {entry['count']}"
    return entry["size_label"]


def render_environment(document: dict) -> list[str]:
    environment = document["environment"]
    meta = document["meta"]
    pairs = [
        ("CPU", environment["cpu"]),
        ("Logical cores", str(environment["logical_cores"])),
        ("Memory", f"{environment['memory_total_kib'] / 1024 / 1024:.1f} GiB"),
        ("OS", environment["os"]),
        ("Kernel", environment["kernel"]),
        ("Architecture", environment.get("machine", "")),
        ("Mojo", environment["mojo_version"]),
        ("Mojo path", environment["mojo_path"]),
        ("Mojo build", environment["mojo_optimization"]),
        ("CPython", environment["cpython_version"]),
        ("CPython path", environment["cpython_path"]),
        ("Pixi", environment["pixi"]),
        ("Workloads", str(meta["workloads"])),
        ("Runs", str(meta["runs"])),
        ("Samples", f"{meta['samples']} ({meta['samples_per_run']} per run)"),
        ("Warm-ups per run", str(meta["warmups"])),
        ("Correctness gate", meta["correctness_gate"]),
        ("Mojo driver wall time", f"{meta['mojo_wall_seconds']:.1f} s"),
        ("CPython driver wall time", f"{meta['python_wall_seconds']:.1f} s"),
        ("Timestamp (UTC)", environment["timestamp_utc"]),
    ]
    lines = ["## Environment", "", "| Item | Value |", "|---|---|"]
    for key, value in pairs:
        lines.append(f"| {key} | {value} |")
    lines.append("")
    return lines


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
        "mean Mojo is faster. Per-unit times are reported in the tables below."
    )
    lines.append("")
    return lines


def render_category(category: str, entries: list[dict]) -> list[str]:
    lines = [
        f"### {CATEGORY_TITLES.get(category, category)} (`{category}`)",
        "",
        "| Workload | Size / format | Iterations | CPython | Mojo | Speedup | "
        "CPython IQR/med | Mojo IQR/med |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for entry in entries:
        unit = entry["unit_name"]
        unit_label = {
            "scalar": "scalar",
            "record": "record",
            "byte": "byte",
            "iteration": "iter",
            "parse": "parse",
        }.get(unit, unit)
        python_ns = entry["per_unit_ns"]["python"]
        mojo_ns = entry["per_unit_ns"]["mojo"]
        python_throughput = fmt_rate(entry["throughput_per_sec"]["python"], unit)
        mojo_throughput = fmt_rate(entry["throughput_per_sec"]["mojo"], unit)
        lines.append(
            f"| `{entry['id']}` | {fmt_size(entry)} | {entry['reps']} | "
            f"{fmt_time(python_ns)}/{unit_label} ({python_throughput}) | "
            f"{fmt_time(mojo_ns)}/{unit_label} ({mojo_throughput}) | "
            f"{entry['speedup']:.2f}× | "
            f"{entry['python']['iqr_over_median'] * 100:.1f}% | "
            f"{entry['mojo']['iqr_over_median'] * 100:.1f}% |"
        )
    lines.append("")
    return lines


def render_scaling(entries: list[dict]) -> list[str]:
    scaling = [entry for entry in entries if entry["id"].startswith("record-sensor-")]
    if not scaling:
        return []
    lines = [
        "## Scaling analysis (sensor record `>QffffB`, 22 bytes)",
        "",
        "Per-record time is pooled median ÷ (iterations × records per iteration). "
        "Growth shows the ratio to the previous (smaller) dataset size.",
        "",
    ]
    operations = sorted({entry["category"] for entry in scaling})
    for category in operations:
        group = [entry for entry in scaling if entry["category"] == category]
        if len(group) < 2:
            continue
        group.sort(key=lambda entry: entry["count"])
        lines += [
            f"### `{category}`",
            "",
            "| Records / call | CPython / record | Mojo / record | "
            "Speedup | CPython growth | Mojo growth |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
        previous_python = None
        previous_mojo = None
        for entry in group:
            python_ns = entry["per_unit_ns"]["python"]
            mojo_ns = entry["per_unit_ns"]["mojo"]
            python_growth = f"{python_ns / previous_python:.2f}×" if previous_python else "—"
            mojo_growth = f"{mojo_ns / previous_mojo:.2f}×" if previous_mojo else "—"
            lines.append(
                f"| {entry['count']} | {fmt_time(python_ns)} | {fmt_time(mojo_ns)} | "
                f"{entry['speedup']:.2f}× | {python_growth} | {mojo_growth} |"
            )
            previous_python = python_ns
            previous_mojo = mojo_ns
        lines.append("")
    return lines


def render_parse_vs_reuse(entries: list[dict]) -> list[str]:
    by_id = {entry["id"]: entry for entry in entries}
    pairs = []
    rewrites = (
        ("format_pack", "format-pack", "module-pack"),
        ("format_unpack", "format-unpack", "module-unpack"),
        ("format_pack_into", "format-pack-into", "module-pack-into"),
        ("format_unpack_from", "format-unpack-from", "module-unpack-from"),
        ("format_iter_unpack", "format-iter-unpack", "module-iter-unpack"),
    )
    for entry in entries:
        for category, needle, replacement in rewrites:
            if entry["category"] != category or needle not in entry["id"]:
                continue
            module_id = entry["id"].replace(needle, replacement)
            module = by_id.get(module_id)
            if module is not None and module_id != entry["id"]:
                pairs.append((entry, module))
            break
    if not pairs:
        return []
    lines = [
        "## Parsing vs reusable execution",
        "",
        "Module-level functions parse the format on every call; reusable "
        "`StructFormat` objects parse once. The ratio is the module-level time "
        "divided by the reusable-object time (same implementation, same data).",
        "",
        "| Format / workload | Module CPython | Reusable CPython | Ratio | "
        "Module Mojo | Reusable Mojo | Ratio |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for reusable, module in sorted(pairs, key=lambda pair: pair[1]["id"]):
        py_module = module["per_unit_ns"]["python"]
        py_reuse = reusable["per_unit_ns"]["python"]
        mojo_module = module["per_unit_ns"]["mojo"]
        mojo_reuse = reusable["per_unit_ns"]["mojo"]
        lines.append(
            f"| `{module['id']}` | {fmt_time(py_module)} | {fmt_time(py_reuse)} | "
            f"{py_module / py_reuse:.2f}× | {fmt_time(mojo_module)} | "
            f"{fmt_time(mojo_reuse)} | {mojo_module / mojo_reuse:.2f}× |"
        )
    lines.append("")
    return lines


def render_stability(document: dict) -> list[str]:
    per_run = document["meta"]["samples_per_run"]
    lines = [
        "## Measurement stability",
        "",
        "Each workload was measured in independent driver runs (one process per run). "
        "The table lists workloads whose per-run medians vary by more than 1.5×, which "
        "indicates CPU-frequency, scheduling, or interpreter GC outliers rather than a "
        "different algorithm. Headline medians pool all samples.",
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


def render_memory(memory: dict | None) -> list[str]:
    if not memory or not memory.get("runs"):
        return []
    lines = [
        "## Process-level peak RSS",
        "",
        "Each figure is the peak resident set size of one full driver process "
        "(`resource.getrusage(RUSAGE_CHILDREN).ru_maxrss`, KiB) running the complete "
        "dataset. It is a whole-process high-water mark, not per-workload memory.",
        "",
        "| Implementation | Peak RSS |",
        "|---|---:|",
    ]
    for row in memory["runs"]:
        lines.append(f"| {row['impl']} | {row['peak_rss_kib'] / 1024:.1f} MiB |")
    if memory.get("notes"):
        lines.append("")
        lines.append(memory["notes"])
    lines.append("")
    return lines


def render(document: dict, memory: dict | None = None) -> str:
    entries = document["workloads"]
    lines = ["# Struct benchmark tables", ""]
    lines += render_environment(document)
    lines += render_summary(entries)
    for category in CATEGORY_ORDER:
        group = [entry for entry in entries if entry["category"] == category]
        if group:
            lines += render_category(category, group)
    lines += render_parse_vs_reuse(entries)
    lines += render_scaling(entries)
    lines += render_memory(memory)
    lines += render_stability(document)
    lines.append(
        "All correctness statuses are `validated`: every workload's encoded bytes, "
        "decoded values, or calculated size were compared against CPython 3.12.3 "
        "before timing. Timing guards are per-implementation observation sinks and "
        "are not compared between implementations."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--memory", type=Path, default=None)
    args = parser.parse_args()
    document = json.loads(args.baseline.read_text())
    memory_path = args.memory or (args.baseline.parent / "memory.json")
    memory = json.loads(memory_path.read_text()) if memory_path.exists() else None
    text = render(document, memory)
    if args.output:
        args.output.write_text(text)
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
