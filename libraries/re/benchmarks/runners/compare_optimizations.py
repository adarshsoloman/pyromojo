#!/usr/bin/env python3
"""Compare two timing benchmark result files (before/after optimization).

Speedup = baseline_mojo_median_ns / optimized_mojo_median_ns (>1 means the
optimized build is faster on the same workload). Raw benchmark units are
per-sample; latency per operation divides by the workload repetition count.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any


def _peek(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _format_ns(value: float) -> str:
    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.3f} s"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.3f} ms"
    if value >= 1_000:
        return f"{value / 1_000:.2f} us"
    return f"{value:.1f} ns"


def _latency(entry: dict[str, Any], reps: int) -> float:
    return float(entry["median_ns"]) / max(reps, 1)


def _main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("optimized", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--top", type=int, default=15)
    args = parser.parse_args()

    before = _peek(args.baseline)
    after = _peek(args.optimized)
    if before["dataset"]["sha256"] != after["dataset"]["sha256"]:
        raise SystemExit("datasets differ; before/after comparison is not valid")
    reps_by_id = {w["id"]: int(w["reps"]) for w in before["workloads"]}
    categories = {w["id"]: w["category"] for w in before["workloads"]}

    rows = []
    for identifier in sorted(before["results"]):
        old = before["results"][identifier]
        new = after["results"][identifier]
        reps = reps_by_id[identifier]
        old_ns = _latency(old["mojo"], reps)
        new_ns = _latency(new["mojo"], reps)
        ratio = old_ns / new_ns if new_ns > 0 else 0.0
        rows.append((ratio, identifier, categories[identifier], old_ns, new_ns))

    ratios = [row[0] for row in rows]
    improved = [row for row in rows if row[0] > 1.05]
    regressed = [row for row in rows if row[0] < 0.95]
    similar = len(rows) - len(improved) - len(regressed)

    lines = [
        "# Optimized vs baseline (native Mojo)",
        "",
        f"- Baseline: `{args.baseline.name}` (`{before.get('label', '')}`)",
        f"- Optimized: `{args.optimized.name}` (`{after.get('label', '')}`)",
        f"- Workloads: {len(rows)}",
        f"- Median ratio: {statistics.median(ratios):.3f}x",
        f"- Geometric mean ratio: {statistics.geometric_mean(ratios):.3f}x",
        (
            f"- Improved >1.05x: {len(improved)}; regressed <0.95x: "
            f"{len(regressed)}; similar: {similar}"
        ),
        f"- Mojo campaign wall seconds: baseline "
        f"{before['methodology']['runs_campaign_wall_seconds']['mojo']}, "
        f"optimized {after['methodology']['runs_campaign_wall_seconds']['mojo']}",
        "",
        "## Category medians",
        "",
        "| Category | Workloads | Median ratio | Min | Max |",
        "|---|---:|---:|---:|---:|",
    ]
    by_category: dict[str, list[float]] = {}
    for ratio, _, category, _, _ in rows:
        by_category.setdefault(category, []).append(ratio)
    for category in sorted(by_category):
        values = by_category[category]
        lines.append(
            f"| {category} | {len(values)} | {statistics.median(values):.2f}x | "
            f"{min(values):.2f}x | {max(values):.2f}x |"
        )
    lines += [
        "",
        f"## Largest improvements (top {args.top})",
        "",
        "| Workload | Operation | Baseline | Optimized | Speedup |",
        "|---|---|---:|---:|---:|",
    ]
    for ratio, identifier, _category, old_ns, new_ns in sorted(rows, reverse=True)[: args.top]:
        operation = before["results"][identifier]["operation"]
        lines.append(
            f"| `{identifier}` | {operation} | {_format_ns(old_ns)} | "
            f"{_format_ns(new_ns)} | {ratio:.2f}x |"
        )
    lines += [
        "",
        f"## Largest regressions (top {args.top})",
        "",
        "| Workload | Operation | Baseline | Optimized | Speedup |",
        "|---|---|---:|---:|---:|",
    ]
    for ratio, identifier, _category, old_ns, new_ns in sorted(rows)[: args.top]:
        operation = before["results"][identifier]["operation"]
        lines.append(
            f"| `{identifier}` | {operation} | {_format_ns(old_ns)} | "
            f"{_format_ns(new_ns)} | {ratio:.2f}x |"
        )
    text = "\n".join(lines) + "\n"
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
