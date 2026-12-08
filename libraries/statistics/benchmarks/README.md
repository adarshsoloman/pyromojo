# Statistics benchmarks

The benchmark harness compares the native Mojo Statistics functions with CPython 3.12.3's actual standard-library `statistics` module. It includes correctness gates, deterministic workloads, repeated batch timings, environment metadata, and raw JSON output.

## Run

From the repository root, use the per-library Pixi environment:

```bash
pixi run --manifest-path libraries/statistics/pixi.toml python libraries/statistics/benchmarks/run_benchmarks.py --runs 2 --samples 9 --output-dir /tmp/pyromojo-statistics-benchmark
```

The runner requires Mojo `1.2.0` revision `2016d0cd` and CPython `3.12.3`. It validates each Mojo result against CPython before timing and records input-mutation checks. The full run contains 260 workloads per run, two warm-up batches, and nine measured samples per workload. Batch repetitions are selected by workload size and complexity.

To regenerate the analysis from existing output without timing the workloads again:

```bash
pixi run --manifest-path libraries/statistics/pixi.toml python libraries/statistics/benchmarks/run_benchmarks.py --report-only --output-dir /tmp/pyromojo-statistics-benchmark
```

Expected output artifacts include `environment.json`, `run-1.json`, `run-2.json`, `run-comparison.json`, `performance-report.md`, and the console log captured by the caller. Raw measurements and console logs are temporary; do not commit them by default.

## Workloads and interpretation

Search/aggregation functions are covered with Int64 and Float64 inputs where supported, weighted cases where available, and representative positive, signed, mixed-scale, constant, sorted/reverse-sorted, duplicate-heavy, grouped-midpoint, and String-frequency datasets. Workload sizes vary from 32 to 1,000,000 elements; equality-scan `mode` and `multimode` cases are capped at 10,000 because the current Mojo implementation is O(n²).

The comparison reports batch durations. CPython calls a `functools.partial` in a Python loop and aggregates a checksum; Mojo runs a compiled loop with a dispatch helper and Float64 checksum. Caller-loop and aggregation overhead differ. Ratios must not be described as isolated function-call speedups. Input generation, protocol parsing, compilation, correctness probes, and final cross-language comparisons are excluded from timing; sorting/copying intrinsic to a public operation is included.

See the [full performance report](performance-report.md) for per-case medians, minima, maxima, coefficients of variation, both runs, repeatability analysis, and the explicit measurement limitations. Results are specific to the recorded host and do not imply a universal performance guarantee.
