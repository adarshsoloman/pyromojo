# `mojo_re` v0.1.0 benchmark harness

This directory contains the Phase 5 performance benchmark infrastructure for
the native Mojo regex engine (`../mojo/mojo_re/`). It compares native Mojo
against CPython 3.12.3 `re` on equivalent workloads after first requiring
byte-for-byte identical observable results.

It is development/testing infrastructure, not part of the public `mojo_re`
API. See [`../docs/PERFORMANCE.md`](../docs/PERFORMANCE.md) for the measured
results, methodology, bottleneck analysis, and limitations, and
[`../docs/PHASE_5_REPORT.md`](../docs/PHASE_5_REPORT.md) for the phase report.

## Layout

| Path | Purpose |
|---|---|
| `workloads.py` | Deterministic workload definitions, input generators, schedule selection, `PMR5DS01` dataset encoder/decoder, memory cases, manifest metadata. |
| `generators/generate_datasets.py` | Builds a deterministic timing or memory dataset plus manifest under CPython 3.12.3. |
| `mojo/regex_benchmark.mojo` | Native Mojo driver for all operations and `--validate` canonical output. Built against `../mojo/`. |
| `python/benchmark_cpython.py` | CPython 3.12.3 driver with matching operations and `PMR5VAL1` validation output. |
| `runners/bench_common.py` | Pinned-toolchain checks, environment metadata, Mojo driver build, generator invocation, timing-output parser. |
| `runners/run_benchmarks.py` | Full timing campaign: generate dataset, validate both implementations byte-for-byte, run both drivers sequentially `--runs` times, compute statistics, write results JSON. |
| `runners/validate_results.py` | Validates result schema, environment/validation metadata, statistics, and speedup consistency; prints category summary. |
| `runners/compare_results.py` | Renders Markdown tables from a result JSON (optional `--memory` section). |
| `runners/compare_optimizations.py` | Renders before/after tables from two timing result files with the same dataset hash. |
| `runners/measure_memory.py` | Fresh-process peak RSS measurements (`ru_maxrss`) with repeated children, prepare-only baseline, and exact result validation. |
| `results/` | Recorded machine-readable results and generated Markdown tables. |

## Requirements

- Mojo 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` with
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; the system `mojo` is never
  used.
- CPython 3.12.3 at `/usr/bin/python3.12` for the oracle, dataset generation,
  and benchmark driver. Python 3.13 is used only by the orchestration scripts
  (`.venv/bin/python`) and is never the behavioral oracle.
- Ruff `.venv/bin/ruff` (0.17.4 in the recorded environment).
- Pixi CLI is not required for these scripts and was unavailable in the
  recorded environment.

Run commands from the repository root. Never combine timing runs with other
CPU-heavy processes; the campaign runs Mojo and CPython sequentially.

## Workloads

The timing set has **185 workloads** in 12 categories: compilation (34),
matching (13), quantifiers (8), alternation (5), captures (7), backreferences
(4), lookaround (6), unicode (12), replacement (6), splitting (4), scaling
(49), and backtracking (37). Input generators are deterministic (fixed
seeds/units); input kinds include prose, digits with separators, CSV, lines,
Unicode mixes, non-BMP strings, case pairs, `a`/`b` runs, and prose with
needle/capture suffixes.

The memory set has **11 fresh-process cases** (`mem_compile_small`,
`mem_compile_large`, `mem_single_match_10k`, `mem_single_match_1m`,
`mem_repeated_match_1k`, `mem_findall_1m`, `mem_finditer_1m`,
`mem_capture_heavy_1m`, `mem_replacement_1m`, `mem_split_1m`,
`mem_large_input_1m_nomatch`).

Backtracking workloads are deliberately small and bounded (for example
`(a|aa)+b` on 6–18 characters, `(a+)+b` on 4–10 characters) and do not reach
`MAX_MATCH_STEPS`. No benchmark disables the execution budget.

## Reproduction

```bash
# 1. Timing campaign (3 independent driver processes per implementation).
#    Generates a temporary dataset + manifest with CPython 3.12.3, builds the
#    Mojo driver, requires byte-for-byte validation equality, then times both.
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  libraries/re/benchmarks/runners/run_benchmarks.py \
  --runs 3 --label baseline \
  --output libraries/re/benchmarks/results/baseline.json --overwrite

# 2. Validate the result document and render tables.
/usr/bin/python3.12 libraries/re/benchmarks/runners/validate_results.py \
  libraries/re/benchmarks/results/baseline.json
/usr/bin/python3.12 libraries/re/benchmarks/runners/compare_results.py \
  libraries/re/benchmarks/results/baseline.json \
  --memory libraries/re/benchmarks/results/memory_optimized.json \
  --output libraries/re/benchmarks/results/optimized_tables.md

# 3. Focused fresh-process peak RSS measurement (default --repeats 3).
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  libraries/re/benchmarks/runners/measure_memory.py \
  --label optimized \
  --output libraries/re/benchmarks/results/memory_optimized.json --overwrite

# 4. Before/after comparison of two timing runs on the same dataset.
/usr/bin/python3.12 libraries/re/benchmarks/runners/compare_optimizations.py \
  libraries/re/benchmarks/results/baseline.json \
  libraries/re/benchmarks/results/optimized.json \
  --output libraries/re/benchmarks/results/optimized_vs_baseline_tables.md
```

`run_benchmarks.py` exits non-zero if validation streams differ, the checksum
or sample count changes across rounds/implementations, or any environment
requirement is not met. `measure_memory.py` exits non-zero if fresh-process
guard checksums change across repeats or differ between Mojo and CPython.

## Correctness gate

Before any timing, both drivers consume the same binary dataset
(`PMR5DS01`) and emit canonical validation streams (`PMR5VAL1`) for every
workload. The campaign requires the two streams to be byte-for-byte equal
(recorded result: 14,079,561 bytes, SHA-256
`b40fd1c8580cc68d586885906926ad6dcbb1d8c210129bb1b860f4646f215d80`, 185
results). Memory measurements additionally validate each operation's checksum
and require identical checksums across fresh processes. Documented Mojo API
adaptations (`endpos = -1` sentinel, uniform `findall` rows, eager `finditer`)
are applied identically by both benchmark adapters.

## Measurement conventions

- `speedup = cpython_median_ns / mojo_median_ns`: above `1.0x` means Mojo is
  faster; below `1.0x` means CPython is faster. Classification thresholds are
  `>1.05x` Mojo faster, `<0.95x` CPython faster, otherwise similar.
- Timing uses `perf_counter_ns` around repetitions after warm-up. Matching and
  replacement workloads time precompiled patterns; `compile` and
  `compile_search` include compilation (`re.purge()` runs before each timed
  cold compile outside the timed interval for CPython).
- Samples from all process runs are pooled for median/min/max/mean/stdev; each
  process run's median is also recorded. Per-operation latency divides the
  sample time by workload repetitions.
- Default schedule: 3 process runs; workload warm-ups and samples are selected
  by operation and input size in `workloads.py` (for example 51 samples for
  small compiles, 5–13 samples for large 1M-character operations).
- Memory: fresh child process per measurement, Linux `ru_maxrss` (KiB),
  prepare-only baseline per implementation, repeated children (median peak
  plus all samples and min/max), incremental = operation peak − prepare peak.
- Raw process peaks include each runtime's baseline and are not interchangeable
  across implementations; incremental values can be slightly negative from
  RSS noise. `MAX_OUTPUT_BYTES` is a logical output guard, not an RSS ceiling.

## Recorded results

| File | Description |
|---|---|
| `results/baseline.json` | Pre-optimization engine, 185 workloads × 3 process runs (full samples). |
| `results/optimized.json` | Final engine after Phase 5 VM scratch-buffer reuse, same dataset hash. |
| `results/memory.json` | Pre-optimization peak RSS measurements (11 cases × 3 repeats). |
| `results/memory_optimized.json` | Final engine peak RSS measurements (11 cases × 3 repeats). |
| `results/baseline_tables.md`, `results/optimized_tables.md` | Rendered CPython vs Mojo tables, including memory section. |
| `results/optimized_vs_baseline_tables.md` | Rendered before/after optimization comparison. |

Result files include the full environment metadata, dataset SHA-256, validation
metadata, methodology notes, per-workload configuration, pooled and per-run
statistics, and raw samples. Results are tied to the recorded environment and
dataset hash; do not mix results from different environments without labeling
them.

## Limitations

- Wall-clock measurements are single-host and sensitive to CPU frequency,
  turbo state, background load, and timer resolution (very small compile
  workloads show high coefficient of variation).
- No hardware performance counters or CPU profiling instrumentation were used;
  bottleneck findings distinguish measured workload patterns from hypotheses.
- Memory is process-level peak RSS, not internal allocator accounting; raw
  peaks include runtime baselines.
- The harness measures the approved v0.1.0 backtracking VM; it does not
  benchmark deferred syntax, callable replacements, or unbounded
  catastrophic-backtracking inputs.
