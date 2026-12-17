# Base64 benchmarking

Reproducible performance comparison between the native Mojo base64
implementation (Mojo 1.2.0) and CPython 3.12.3's standard-library `base64`
module.

The measured results and analysis are in
[`../docs/PERFORMANCE_REPORT.md`](../docs/PERFORMANCE_REPORT.md), with the
verification checklist in
[`../docs/PERFORMANCE_CHECKLIST.md`](../docs/PERFORMANCE_CHECKLIST.md).
Machine-readable results are under [`results/`](results/README.md); generated
tables are in [`results/baseline_tables.md`](results/baseline_tables.md) and
[`results/optimized_tables.md`](results/optimized_tables.md).

## Layout

```text
benchmarks/
├── README.md
├── datasets/
│   ├── README.md              # deterministic binary format and sampling profile
│   └── .gitignore             # workloads.bin is regenerated, not committed
├── mojo/
│   └── benchmark_base64.mojo  # native validation/timing driver
├── python/
│   └── benchmark_base64.py    # CPython 3.12.3 validation/timing driver
├── scripts/
│   ├── workloads.py           # deterministic workload matrix + dataset codec
│   ├── generate_dataset.py    # runs under exact CPython 3.12.3 to build datasets
│   ├── run_benchmarks.py      # dataset -> correctness gate -> timing -> JSON
│   ├── compare_results.py     # JSON -> Markdown tables
│   ├── validate_results.py    # structural result validation
│   └── measure_memory.py      # process-level peak RSS probe
└── results/
    ├── README.md
    ├── baseline.json / baseline_tables.md
    ├── optimized.json / optimized_tables.md
    ├── memory.json
    └── experiment_*.json       # per-experiment before/after evidence
```

## Prerequisites

- Mojo **1.2.0 (`2016d0cd`)**. The orchestrator finds `MOJO`, then
  `.pixi/envs/default/bin/mojo`, then `mojo` on `PATH`, and verifies the
  version starts with `Mojo 1.2.0`.
- CPython **3.12.3** at `/usr/bin/python3.12`, or set
  `PYROMOJO_BASE64_ORACLE` to an exact 3.12.3 interpreter. The dataset
  generator, validation oracle, and CPython timing driver refuse any other
  version.
- The repository Python driver `.venv/bin/python` (3.13.14) is used only to
  orchestrate the scripts; it is never used as the compatibility oracle or for
  expected outputs.
- Pixi is **not** required. The Pixi CLI was unavailable in the development
  shell, so no Pixi solve/install is claimed; the orchestrator invokes the
  pinned toolchain directly.
- If `MODULAR_HOME` is unset, the orchestrator derives it from the selected Mojo
  binary (`<env>/share/max`).

## Run the baseline / optimized campaign

From the repository root:

```bash
export MODULAR_HOME="$PWD/.pixi/envs/default/share/max"

# Full baseline (scalar reference; already stored as results/baseline.json)
python libraries/base64/benchmarks/scripts/run_benchmarks.py \
  --regenerate-dataset --runs 3 \
  --output libraries/base64/benchmarks/results/baseline.json

# Final implementation
python libraries/base64/benchmarks/scripts/run_benchmarks.py \
  --runs 3 --output libraries/base64/benchmarks/results/optimized.json
```

The orchestrator:

1. Generates the deterministic 200-workload dataset with exact CPython 3.12.3
   (`scripts/generate_dataset.py`) and writes `datasets/workloads.bin`.
2. Builds the Mojo validation/timing driver with the pinned compiler.
3. Runs both drivers in `--validate` mode and compares their binary output
   streams **byte-for-byte** against CPython 3.12.3 before any timing.
4. Runs both timing drivers `--runs` times on the same dataset.
5. Verifies timing guard checksums and output lengths agree, pools samples,
   computes identical statistics, and writes the JSON result document.

Useful flags: `--filter <substring>` for a subset (the filtered workload list
is serialized to a temporary dataset; the full dataset is still read for
filtering), `--runs 1` for a fast smoke run, `--skip-correctness` only while
debugging (never for a reported baseline), `--regenerate-dataset` to force a
fresh oracle dataset, and `--timeout <seconds>`.

## Validation-only smoke

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .pixi/envs/default/bin/mojo build \
  libraries/base64/benchmarks/mojo/benchmark_base64.mojo \
  -I libraries/base64/mojo -o /tmp/benchmark_base64

/usr/bin/python3.12 libraries/base64/benchmarks/python/benchmark_base64.py \
  libraries/base64/benchmarks/datasets/workloads.bin --validate > /tmp/py.bin
/tmp/benchmark_base64 --validate < libraries/base64/benchmarks/datasets/workloads.bin > /tmp/mojo.bin
cmp /tmp/py.bin /tmp/mojo.bin
```

## Generate tables and validate results

```bash
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/compare_results.py \
  libraries/base64/benchmarks/results/optimized.json \
  --output libraries/base64/benchmarks/results/optimized_tables.md

/usr/bin/python3.12 libraries/base64/benchmarks/scripts/validate_results.py \
  libraries/base64/benchmarks/results/optimized.json
```

## Process-level memory probe

Run each command in a fresh shell process (the probe reports the child's peak
RSS via `getrusage(RUSAGE_CHILDREN)`):

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .pixi/envs/default/bin/mojo build \
  libraries/base64/benchmarks/mojo/benchmark_base64.mojo \
  -I libraries/base64/mojo -o /tmp/benchmark_base64

/usr/bin/python3.12 libraries/base64/benchmarks/scripts/measure_memory.py mojo \
  --binary /tmp/benchmark_base64 \
  --dataset libraries/base64/benchmarks/datasets/workloads.bin

/usr/bin/python3.12 libraries/base64/benchmarks/scripts/measure_memory.py python \
  --oracle /usr/bin/python3.12 \
  --dataset libraries/base64/benchmarks/datasets/workloads.bin
```

This is a process high-water mark for the full dataset (largest workload:
8 MiB; largest allocation: Base64/Base16 encoded outputs), not a per-workload
measurement.

## Methodology

- **Shared inputs.** `scripts/generate_dataset.py` (CPython 3.12.3) generates
  the payload table and all decoder inputs once; both drivers read the same
  binary dataset. Payloads are deduplicated in the dataset.
- **Self-timing.** Each driver times operations with a monotonic nanosecond
  clock (`perf_counter_ns`). Dataset I/O, parsing, process startup, and
  validation I/O are outside timed regions. Warm-ups and timed samples use the
  same per-workload repetition counts for both implementations.
- **Workloads.** 200 workloads: 18 core public operations at six random-payload
  sizes (16 B, 256 B, 4 KiB, 64 KiB, 1 MiB, 8 MiB), four additional payload
  patterns at 4 KiB, and 20 option/variant workloads at 4 KiB (casefold,
  `map01`, strict/validate, altchars, Base64 permissive whitespace, Base85/
  Ascii85 padding, wrapping, Adobe framing, foldspaces, custom ignorechars,
  Ascii85 whitespace). The two whitespace workloads use default options.
- **Sampling.** Per-workload profile in `scripts/workloads.py` (5 warm-ups /
  7 samples for ≤64 KiB; 2/5 for 1 MiB; 1/3 for 8 MiB), repeated in 3
  independent driver runs, pooled. Reported statistics: median (primary),
  min, max, mean, std, CV, quartiles/IQR; per-operation latency is
  `median_ns / reps`; throughput is raw payload MiB/s (`raw_bytes`).
- **Correctness gate.** Every workload's exact output bytes are validated
  against CPython 3.12.3 before timing; timing-mode guard checksums and output
  lengths must also agree between the drivers. Per-operation guard uses only
  length plus first/middle/last bytes to avoid adding hashing overhead to the
  timed region.
- **Fairness.** Python runs the actual standard-library `base64` module under
  `/usr/bin/python3.12`; Mojo runs the native `mojo_base64` package with the
  same input bytes, options, repetitions, and sampling profile. Options structs
  are constructed through the public API each call, matching normal usage.

## Correctness

- `baseline.json`: 200/200 workloads validated byte-exact vs CPython 3.12.3.
- `optimized.json`: 200/200 workloads validated byte-exact vs CPython 3.12.3.
- Every `experiment_*.json`: filtered subset validated byte-exact before timing;
  timing guard checksums matched between drivers.
- After production changes, the full base64 test suite (golden drift check,
  46 pytest tests, 24 native tests) was re-run and passed.

## Known measurement limitations

- The host is a laptop; CPU-frequency and scheduling variation affected some
  per-run medians (63/200 baseline workloads showed >1.5× spread between run
  medians; 3/200 in the optimized run). Pooled medians are used for headline
  numbers; `compare_results.py` lists the unstable workloads in its stability
  section.
- Process-level peak RSS is measured for the full dataset, not per workload.
  Exact allocation counts are not instrumented.
- `std.base64` is not benchmarked; it covers only Base16/Base64 with different
  semantics and is not a compatibility baseline.
- Pixi CLI is unavailable; no Pixi-based validation is claimed.
