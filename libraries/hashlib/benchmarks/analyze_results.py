"""Derive summary metrics from hashlib benchmark raw results."""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

BENCHMARK_ROOT = Path(__file__).resolve().parent
RESULTS_DIR = BENCHMARK_ROOT / "results"
DEFAULT_RAW = RESULTS_DIR / "raw_results.json"
DEFAULT_SUMMARY = RESULTS_DIR / "summary.json"


def _round(value: float | None, digits: int) -> float | None:
    if value is None:
        return None
    return round(float(value), digits)


def _pair(entry: dict) -> dict:
    mojo = entry["implementations"]["mojo"]
    cpython = entry["implementations"]["cpython"]
    return {
        "mojo_median_per_operation_ns": _round(mojo["median_per_operation_ns"], 3),
        "cpython_median_per_operation_ns": _round(cpython["median_per_operation_ns"], 3),
        "mojo_input_throughput_mb_s": _round(mojo["input_throughput_mb_s"], 3),
        "cpython_input_throughput_mb_s": _round(cpython["input_throughput_mb_s"], 3),
        "mojo_output_throughput_mb_s": _round(mojo["output_throughput_mb_s"], 3),
        "cpython_output_throughput_mb_s": _round(cpython["output_throughput_mb_s"], 3),
        "speedup_cpython_over_mojo": _round(entry["comparison"]["speedup_cpython_over_mojo"], 4),
        "input_throughput_ratio_mojo_over_cpython": _round(
            entry["comparison"]["input_throughput_ratio_mojo_over_cpython"], 4
        ),
        "output_throughput_ratio_mojo_over_cpython": _round(
            entry["comparison"]["output_throughput_ratio_mojo_over_cpython"],
            4,
        ),
    }


def _group_category(raw: dict, category_name: str) -> list[dict]:
    return [entry for entry in raw["workloads"] if entry["category"] == category_name]


def _ratio_distribution(entries: list[dict]) -> dict:
    ratios = [
        entry["comparison"]["speedup_cpython_over_mojo"]
        for entry in entries
        if entry["comparison"]["speedup_cpython_over_mojo"] is not None
    ]
    if not ratios:
        return {
            "count": 0,
            "min": None,
            "median": None,
            "max": None,
            "mojo_faster_count": 0,
            "cpython_faster_count": 0,
            "equal_count": 0,
        }
    return {
        "count": len(ratios),
        "min": _round(min(ratios), 4),
        "median": _round(statistics.median(ratios), 4),
        "max": _round(max(ratios), 4),
        "mojo_faster_count": sum(1 for ratio in ratios if ratio > 1.0),
        "cpython_faster_count": sum(1 for ratio in ratios if ratio < 1.0),
        "equal_count": sum(1 for ratio in ratios if ratio == 1.0),
    }


def _one_shot_summary(raw: dict) -> dict:
    entries = _group_category(raw, "one_shot")
    sizes = sorted({entry["input_size"] for entry in entries})
    algorithms: dict[str, dict[str, dict]] = {}
    for entry in entries:
        algorithms.setdefault(entry["algorithm"], {})[str(entry["input_size"])] = _pair(entry)

    ratios_by_size: dict[str, dict] = {}
    for size in sizes:
        ratios = {
            algorithm: table[str(size)]["speedup_cpython_over_mojo"]
            for algorithm, table in algorithms.items()
            if str(size) in table and table[str(size)]["speedup_cpython_over_mojo"] is not None
        }
        ratios_by_size[str(size)] = _ratio_distribution(
            [{"comparison": {"speedup_cpython_over_mojo": value}} for value in ratios.values()]
        )
        ratios_by_size[str(size)]["per_algorithm"] = ratios

    def _rank(size: int, key: str, reverse: bool) -> list[dict]:
        rows = []
        for algorithm, table in algorithms.items():
            metrics = table.get(str(size))
            if metrics is None:
                continue
            value = metrics[key]
            if value is None:
                continue
            rows.append({"algorithm": algorithm, key: value})
        rows.sort(key=lambda row: row[key], reverse=reverse)
        return rows

    return {
        "sizes": sizes,
        "algorithms": algorithms,
        "ratio_by_size": ratios_by_size,
        "fastest_mojo_at_1mib": _rank(1048576, "mojo_input_throughput_mb_s", True),
        "slowest_mojo_at_1mib": _rank(1048576, "mojo_input_throughput_mb_s", False),
        "fastest_cpython_at_1mib": _rank(1048576, "cpython_input_throughput_mb_s", True),
        "slowest_cpython_at_1mib": _rank(1048576, "cpython_input_throughput_mb_s", False),
    }


def _incremental_summary(raw: dict) -> dict:
    entries = _group_category(raw, "incremental")
    chunk_sizes = sorted({entry["chunk_size"] for entry in entries})
    input_sizes = sorted({entry["input_size"] for entry in entries})
    algorithms: dict[str, dict[str, dict]] = {}
    for entry in entries:
        algorithms.setdefault(entry["algorithm"], {})[str(entry["chunk_size"])] = _pair(entry)

    median_by_chunk = {}
    for chunk_size in chunk_sizes:
        mojo_values = [
            table[str(chunk_size)]["mojo_input_throughput_mb_s"]
            for table in algorithms.values()
            if str(chunk_size) in table
            and table[str(chunk_size)]["mojo_input_throughput_mb_s"] is not None
        ]
        cpython_values = [
            table[str(chunk_size)]["cpython_input_throughput_mb_s"]
            for table in algorithms.values()
            if str(chunk_size) in table
            and table[str(chunk_size)]["cpython_input_throughput_mb_s"] is not None
        ]
        median_by_chunk[str(chunk_size)] = {
            "mojo_median_throughput_mb_s": _round(statistics.median(mojo_values), 3)
            if mojo_values
            else None,
            "cpython_median_throughput_mb_s": _round(statistics.median(cpython_values), 3)
            if cpython_values
            else None,
        }

    return {
        "input_sizes": input_sizes,
        "chunk_sizes": chunk_sizes,
        "algorithms": algorithms,
        "median_throughput_by_chunk": median_by_chunk,
    }


def _shake_summary(raw: dict) -> dict:
    output_entries = _group_category(raw, "shake_output")
    output_lengths = sorted({entry["output_length"] for entry in output_entries})
    output_input_sizes = sorted({entry["input_size"] for entry in output_entries})
    output: dict[str, dict[str, dict]] = {}
    for entry in output_entries:
        output.setdefault(entry["algorithm"], {})[str(entry["output_length"])] = _pair(entry)

    absorption_entries = _group_category(raw, "shake_absorption")
    absorption_sizes = sorted({entry["input_size"] for entry in absorption_entries})
    absorption: dict[str, dict[str, dict]] = {}
    for entry in absorption_entries:
        absorption.setdefault(entry["algorithm"], {})[str(entry["input_size"])] = _pair(entry)

    return {
        "output": {
            "input_sizes": output_input_sizes,
            "output_lengths": output_lengths,
            "algorithms": output,
        },
        "absorption": {
            "sizes": absorption_sizes,
            "output_lengths": sorted({entry["output_length"] for entry in absorption_entries}),
            "algorithms": absorption,
        },
    }


def _blake2_summary(raw: dict) -> dict:
    entries = _group_category(raw, "blake2_config")
    sizes = sorted({entry["input_size"] for entry in entries})
    configs = sorted(
        {entry["config_name"] for entry in entries},
        key=lambda name: [
            "default",
            "keyed",
            "custom_digest_size",
            "salt_person",
            "tree",
        ].index(name),
    )
    algorithms: dict[str, dict[str, dict[str, dict]]] = {}
    for entry in entries:
        algorithms.setdefault(entry["algorithm"], {}).setdefault(entry["config_name"], {})[
            str(entry["input_size"])
        ] = _pair(entry)

    keyed_vs_default = {}
    for algorithm, config_table in algorithms.items():
        if "default" not in config_table or "keyed" not in config_table:
            continue
        key = "1048576"
        default = config_table["default"].get(key)
        keyed = config_table["keyed"].get(key)
        if not default or not keyed:
            continue
        keyed_vs_default[algorithm] = {
            "mojo_latency_ratio_keyed_over_default": _round(
                keyed["mojo_median_per_operation_ns"] / default["mojo_median_per_operation_ns"],
                4,
            ),
            "cpython_latency_ratio_keyed_over_default": _round(
                keyed["cpython_median_per_operation_ns"]
                / default["cpython_median_per_operation_ns"],
                4,
            ),
            "mojo_throughput_ratio_default_over_keyed": _round(
                default["mojo_input_throughput_mb_s"] / keyed["mojo_input_throughput_mb_s"],
                4,
            ),
            "cpython_throughput_ratio_default_over_keyed": _round(
                default["cpython_input_throughput_mb_s"] / keyed["cpython_input_throughput_mb_s"],
                4,
            ),
        }

    incremental_entries = _group_category(raw, "blake2_incremental")
    incremental: dict[str, dict[str, dict]] = {}
    for entry in incremental_entries:
        incremental.setdefault(entry["algorithm"], {})[str(entry["chunk_size"])] = _pair(entry)

    return {
        "sizes": sizes,
        "configs": configs,
        "algorithms": algorithms,
        "keyed_vs_default_at_1mib": keyed_vs_default,
        "incremental": {
            "input_sizes": sorted({entry["input_size"] for entry in incremental_entries}),
            "chunk_sizes": sorted({entry["chunk_size"] for entry in incremental_entries}),
            "algorithms": incremental,
        },
    }


def _fixed_overhead_summary(raw: dict) -> dict:
    construct_entries = _group_category(raw, "construct_empty")
    construct = {entry["algorithm"]: _pair(entry) for entry in construct_entries}

    copy_entries = _group_category(raw, "copy")
    copy_sizes = sorted({entry["input_size"] for entry in copy_entries})
    copy: dict[str, dict[str, dict]] = {}
    for entry in copy_entries:
        copy.setdefault(entry["algorithm"], {})[str(entry["input_size"])] = _pair(entry)

    repeated_entries = _group_category(raw, "repeated_digest")
    repeated = {entry["algorithm"]: _pair(entry) for entry in repeated_entries}

    fresh_entries = _group_category(raw, "repeated_fresh")
    fresh = {entry["algorithm"]: _pair(entry) for entry in fresh_entries}

    one_shot_entries = {
        entry["algorithm"]: entry
        for entry in _group_category(raw, "one_shot")
        if entry["input_size"] == 65536
    }
    fresh_vs_one_shot = {}
    for algorithm, fresh_pair in fresh.items():
        one_shot_entry = one_shot_entries.get(algorithm)
        if one_shot_entry is None:
            continue
        one_shot_pair = _pair(one_shot_entry)
        mojo_one = one_shot_pair["mojo_median_per_operation_ns"]
        mojo_fresh = fresh_pair["mojo_median_per_operation_ns"]
        cpython_one = one_shot_pair["cpython_median_per_operation_ns"]
        cpython_fresh = fresh_pair["cpython_median_per_operation_ns"]
        fresh_vs_one_shot[algorithm] = {
            "mojo_repeated_fresh_ns": mojo_fresh,
            "mojo_one_shot_ns": mojo_one,
            "mojo_ratio": _round(mojo_fresh / mojo_one, 4),
            "cpython_repeated_fresh_ns": cpython_fresh,
            "cpython_one_shot_ns": cpython_one,
            "cpython_ratio": _round(cpython_fresh / cpython_one, 4),
        }

    return {
        "construct_empty": construct,
        "copy": {"state_sizes": copy_sizes, "algorithms": copy},
        "repeated_digest": repeated,
        "repeated_fresh": fresh,
        "repeated_fresh_vs_one_shot_65536": fresh_vs_one_shot,
    }


def summarize(raw: dict) -> dict:
    """Build derived aggregate metrics from raw benchmark results."""
    categories: dict[str, int] = {}
    for entry in raw["workloads"]:
        categories[entry["category"]] = categories.get(entry["category"], 0) + 1

    category_ratios = {}
    for category in sorted(categories):
        entries = [entry for entry in raw["workloads"] if entry["category"] == category]
        category_ratios[category] = _ratio_distribution(entries)

    one_shot = _one_shot_summary(raw)
    incremental = _incremental_summary(raw)
    shake = _shake_summary(raw)
    blake2 = _blake2_summary(raw)
    fixed = _fixed_overhead_summary(raw)

    validation = raw.get("validation", {})
    timing_checks = raw.get("verification", {})

    return {
        "schema": "pyromojo-hashlib-benchmark-summary-v1",
        "source": {
            "raw_results": "benchmarks/results/raw_results.json",
            "generated_utc": raw.get("generated_utc"),
            "status": raw.get("status"),
            "runs": raw.get("configuration", {}).get("runs"),
        },
        "environment_summary": {
            "cpu_model": raw.get("environment", {}).get("cpu_model"),
            "logical_cpus": raw.get("environment", {}).get("logical_cpus"),
            "memory_total_bytes": raw.get("environment", {}).get("memory_total_bytes"),
            "kernel_release": raw.get("environment", {}).get("kernel_release"),
            "mojo_version_text": raw.get("environment", {}).get("mojo", {}).get("version_text"),
            "cpython_version": raw.get("environment", {}).get("cpython", {}).get("version"),
            "cpython_openssl_version": raw.get("environment", {})
            .get("cpython", {})
            .get("openssl_version"),
            "pixi_available": raw.get("environment", {}).get("pixi", {}).get("available"),
        },
        "coverage": {
            "workloads": len(raw["workloads"]),
            "categories": categories,
            "algorithms": sorted({entry["algorithm"] for entry in raw["workloads"]}),
            "one_shot_sizes": one_shot["sizes"],
            "incremental_chunk_sizes": incremental["chunk_sizes"],
            "shake_output_lengths": shake["output"]["output_lengths"],
            "blake2_configs": blake2["configs"],
            "runs": raw.get("configuration", {}).get("runs"),
            "implementations": ["cpython", "mojo"],
        },
        "correctness": {
            "validation_digest_match": validation.get("matched"),
            "validated_workloads": validation.get("workload_count"),
            "timing_checks_passed": timing_checks.get("passed"),
            "timing_checks_failed": timing_checks.get("failed"),
            "out_len_matches": timing_checks.get("out_len_matches"),
            "checksum_matches": timing_checks.get("checksum_matches"),
            "sample_count_matches": timing_checks.get("sample_count_matches"),
        },
        "one_shot": one_shot,
        "incremental": incremental,
        "shake": shake,
        "blake2": blake2,
        "fixed_overhead": fixed,
        "category_ratio_summary": category_ratios,
    }


def write_summary(raw_path: Path, summary_path: Path) -> dict:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    summary = summarize(raw)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--out", type=Path, default=DEFAULT_SUMMARY)
    args = parser.parse_args(argv)
    write_summary(args.raw, args.out)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
