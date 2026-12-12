# Difflib benchmarking

Reproducible performance comparison between the native Mojo Difflib
implementation (Mojo 1.2.0) and CPython 3.12.3's standard-library `difflib`.

The measured results and analysis are in
[`PERFORMANCE_REPORT.md`](PERFORMANCE_REPORT.md). Machine-readable results are in
[`results/baseline.json`](results/baseline.json); the generated tables are in
[`results/baseline_tables.md`](results/baseline_tables.md).

## Layout

```text
benchmarks/
├── README.md
├── PERFORMANCE_REPORT.md
├── datasets/
│   ├── README.md          # deterministic binary format
│   └── .gitignore         # workloads.bin is regenerated, not committed
├── mojo/
│   └── benchmark_difflib.mojo
├── python/
│   └── benchmark_difflib.py
├── scripts/
│   ├── workloads.py       # workload matrix, generator, dataset format
│   ├── run_benchmarks.py  # validation + both drivers + baseline.json
│   ├── compare_results.py # baseline.json -> Markdown tables
│   └── measure_memory.py  # process-level peak RSS probe
└── results/
    ├── baseline.json
    └── baseline_tables.md
```

## Prerequisites

- Mojo **1.2.0 (`2016d0cd`)**. The orchestrator finds `MOJO`, then
  `.pixi/envs/default/bin/mojo`, then `mojo` on `PATH`, and verifies the version.
- CPython **3.12.3** at `/usr/bin/python3.12`, or set
  `PYROMOJO_DIFFLIB_ORACLE` to an exact 3.12.3 interpreter. The CPython timing
  driver refuses to run on any other version.
- Pixi is **not** required. It was unavailable in the development shell, so no
  Pixi solve/install is claimed; the orchestrator invokes the toolchain directly.
- If `MODULAR_HOME` is unset, the orchestrator derives it from the selected Mojo
  binary (`<env>/share/max`).

## Run the baseline

From the repository root:

```bash
export MODULAR_HOME="$PWD/.pixi/envs/default/share/max"
python libraries/difflib/benchmarks/scripts/run_benchmarks.py --runs 3
```

The orchestrator:

1. Builds the 81 deterministic workloads and writes `datasets/workloads.bin`.
2. Builds the two differential CLIs and validates every workload's result
   against the exact CPython 3.12.3 oracle.
3. Builds the Mojo timing driver and runs both drivers `--runs` times.
4. Writes `results/baseline.json`.

Useful flags: `--filter <substring>` for a quick subset, `--runs 1` for a fast
smoke run, `--skip-correctness` only while debugging (never for a reported
baseline), and `--timeout <seconds>`.

Regenerate the Markdown tables:

```bash
/usr/bin/python3.12 libraries/difflib/benchmarks/scripts/compare_results.py \
  libraries/difflib/benchmarks/results/baseline.json \
  --output libraries/difflib/benchmarks/results/baseline_tables.md
```

Optional process-level memory probe (run each command in a fresh shell process):

```bash
mojo build libraries/difflib/benchmarks/mojo/benchmark_difflib.mojo \
  -I libraries/difflib/mojo -I libraries/difflib/tests/python_compat \
  -o /tmp/benchmark_difflib
/usr/bin/python3.12 libraries/difflib/benchmarks/scripts/measure_memory.py mojo \
  --binary /tmp/benchmark_difflib --dataset libraries/difflib/benchmarks/datasets/workloads.bin
/usr/bin/python3.12 libraries/difflib/benchmarks/scripts/measure_memory.py python \
  --oracle /usr/bin/python3.12 --dataset libraries/difflib/benchmarks/datasets/workloads.bin
```

## Methodology

- **Shared inputs.** Python generates each dataset once; both drivers read the
  same binary file. Dataset generation, process startup, and I/O are outside the
  timed region.
- **Self-timing.** Each driver times the operation with a monotonic nanosecond
  clock (`perf_counter_ns`). Warm-ups and timed samples use the same repetition
  count for both implementations.
- **Scenarios.** `cold` constructs a matcher and includes `b` preprocessing per
  operation; `reuse` constructs once and alternates `set_seq1` between two
  prebuilt `a` sequences per comparison; `cached` primes the cache and times
  repeated calls with no change. Text and close-match APIs are `cold` only.
- **Sampling.** 5 warm-up loops, then 7 samples per run; the orchestrator runs
  the drivers 3 times (21 samples per workload). It reports the pooled median,
  min, max, quartiles/IQR, and coefficient of variation.
- **Correctness.** Every workload is validated exactly against CPython 3.12.3
  (blocks, opcodes, grouped opcodes, ratios, close-match results, and diff
  lines) before timing. Checksums must also agree between the two drivers.
- **Fairness.** Python generators (`get_grouped_opcodes`, `unified_diff`,
  `context_diff`) are materialized to lists, matching the native eager-list API.
  The `reuse` scenario alternates two distinct `a` objects so CPython's
  `set_seq1` identity short-circuit does not skip recomputation.

## Known measurement limitations

- The host is a laptop; a few runs land in a slower CPU-frequency/scheduling
  mode. The stability table in the generated tables lists workloads whose
  per-run medians vary by more than 1.5×. Pooled medians are used for the
  headline numbers.
- Peak RSS is process-level for the full dataset (largest workload: 20,000
  elements), not per-workload.
- The native implementation's linear keyed lookups make high-distinct inputs
  quadratic; this dominates several categories. See the report for the scaling
  evidence.
