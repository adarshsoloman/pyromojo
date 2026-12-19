# CSV benchmarking

Reproducible performance comparison between the native Mojo `mojo_csv`
implementation (Mojo 1.2.0) and CPython 3.12.3's standard-library `csv`
module for the approved v0.1.0 scope.

Methodology and analysis are in
[`../docs/BENCHMARK_METHODOLOGY.md`](../docs/BENCHMARK_METHODOLOGY.md) and
[`../docs/BENCHMARK_RESULTS.md`](../docs/BENCHMARK_RESULTS.md), with the Phase
5 execution summary in [`../docs/PHASE_5_REPORT.md`](../docs/PHASE_5_REPORT.md).
Machine-readable results are under [`results/`](results/README.md).

## Layout

```text
benchmarks/
├── README.md
├── datasets/
│   ├── .gitignore              # workloads.bin is regenerated, not committed
│   └── README.md               # binary format, workload families, seeds
├── mojo/
│   └── benchmark_csv.mojo      # native validation/timing driver
├── python/
│   └── benchmark_csv.py        # CPython 3.12.3 validation/timing driver
├── scripts/
│   ├── workloads.py            # deterministic workload matrix + dataset codec
│   ├── generate_dataset.py     # exact CPython 3.12.3 dataset generator
│   ├── run_benchmarks.py       # correctness gate + timing orchestration + JSON
│   ├── validate_results.py     # result JSON structural/statistical validator
│   ├── compare_results.py      # JSON -> Markdown tables
│   └── measure_memory.py       # process peak RSS probe
└── results/
    ├── README.md
    ├── baseline.json / baseline_tables.md
    ├── experiment_writer_glyphs.json / *_tables.md
    ├── experiment_writer_lt_fastpath.json / *_tables.md
    ├── optimized.json / optimized_tables.md
    └── memory.json
```

## Prerequisites

- Pinned Mojo **1.2.0 (`2016d0cd`)** at `.pixi/envs/default/bin/mojo` with
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`. The system `mojo`
  executable must not be used.
- Exact CPython **3.12.3** at `/usr/bin/python3.12` as oracle/dataset
  generator/timing reference. `.venv/bin/python` (3.13.14) orchestrates scripts
  only and is never used for expected behavior or CPython timing.
- Pixi CLI is unavailable in the development shell; no Pixi solve/install or
  task validation is claimed. Scripts invoke the pinned toolchain directly.

## Run the full benchmark campaign

From repository root:

```bash
# Generate/refresh deterministic dataset with exact CPython 3.12.3
/usr/bin/python3.12 libraries/csv/benchmarks/scripts/generate_dataset.py \
  libraries/csv/benchmarks/datasets/workloads.bin

# Full correctness gate (129,076,169-byte validation stream) + 3 timing runs
.venv/bin/python libraries/csv/benchmarks/scripts/run_benchmarks.py \
  --runs 3 --label optimized \
  --output libraries/csv/benchmarks/results/optimized.json --overwrite

# Validate JSON result structure/statistics and render Markdown tables
/usr/bin/python3.12 libraries/csv/benchmarks/scripts/validate_results.py \
  libraries/csv/benchmarks/results/optimized.json
/usr/bin/python3.12 libraries/csv/benchmarks/scripts/compare_results.py \
  libraries/csv/benchmarks/results/optimized.json \
  --output libraries/csv/benchmarks/results/optimized_tables.md
```

`run_benchmarks.py` refuses to overwrite an existing result file unless
`--overwrite` is supplied; use distinct `--output` paths to preserve baseline
and experiment results. Use `--filter <substring>` for a workload subset (the
orchestrator writes a temporary filtered dataset; validation + timing still
run on that subset).

## Baseline and experiments

- `results/baseline.json`: pre-optimization implementation (git `70ead0a`
  writer), 50 workloads × 3 runs.
- `results/experiment_writer_glyphs.json`: experiment 1 on 27 write workloads
  (precomputed glyphs remove per-emission `String.copy()`).
- `results/experiment_writer_lt_fastpath.json`: experiment 2 on 27 write
  workloads (adds CR/LF-only lineterminator fast path).
- `results/optimized.json`: final full 50-workload × 3-run campaign with both
  retained writer changes.

All campaigns passed exact byte-for-byte validation against CPython 3.12.3
before timing; timing guard checksums were stable across runs.

## Memory probe

```bash
.venv/bin/python libraries/csv/benchmarks/scripts/measure_memory.py \
  --output libraries/csv/benchmarks/results/memory.json --overwrite
```

The script builds the pinned Mojo driver, measures empty-dataset process
baselines, validated campaign workloads (10k–1M rows plus profile shapes), and
a controlled 5,000-row field-size sweep (16 vs 256 chars) validated
byte-for-byte. Each figure is a process peak RSS (`ru_maxrss`, KiB) from one
fresh helper process launching one driver child; it is not an internal
allocation count.

## Notes

- The eager CPython equivalent constructs `io.StringIO` and
  `csv.reader`/`csv.writer` per operation; this is the normal use of CPython's
  streaming API and is included in CPython timing.
- Dataset generation/loading, input preparation, validation serialization, and
  process startup are outside timed regions.
- Results are environment-specific (shared laptop, `powersave` governor);
  see `../docs/BENCHMARK_RESULTS.md` limitations.
