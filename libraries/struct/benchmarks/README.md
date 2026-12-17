# Struct benchmarking

Reproducible performance comparison between the native Mojo `struct`
implementation (Mojo 1.2.0, build `2016d0cd`) and CPython 3.12.3's
standard-library `struct` module.

The measured results and analysis are in
[`PERFORMANCE_REPORT.md`](PERFORMANCE_REPORT.md). Machine-readable results are in
[`results/baseline.json`](results/baseline.json); generated tables are in
[`results/baseline_tables.md`](results/baseline_tables.md); process-level peak
RSS is in [`results/memory.json`](results/memory.json).

## Layout

```text
benchmarks/
├── README.md
├── PERFORMANCE_REPORT.md
├── datasets/
│   ├── README.md          # deterministic binary dataset schema
│   └── .gitignore         # workloads.bin is regenerated, not committed
├── mojo/
│   └── benchmark_struct.mojo
├── python/
│   └── benchmark_struct.py
├── scripts/
│   ├── workloads.py       # workload matrix and dataset codec
│   ├── run_benchmarks.py  # validation gate + both drivers + baseline.json
│   ├── compare_results.py # baseline.json -> Markdown tables
│   ├── validate_results.py# structural checks on baseline/memory results
│   └── measure_memory.py  # process-level peak RSS probe
└── results/
    ├── README.md
    ├── baseline.json
    ├── baseline_tables.md
    └── memory.json
```

## Prerequisites

- Mojo **1.2.0 (`2016d0cd`)**. The orchestrator checks `MOJO`, then
  `.pixi/envs/default/bin/mojo`, then `mojo` on `PATH`, and verifies the version.
- CPython **3.12.3** at `/usr/bin/python3.12`. The benchmark oracle is pinned to
  that exact path and version; the CPython driver refuses to run on any other
  version.
- Pixi is **not** required. It was unavailable in the development shell, so no
  Pixi solve/install is claimed; the scripts invoke the pinned toolchain
  directly.
- If `MODULAR_HOME` is unset, the orchestrator derives it from the selected Mojo
  binary (`<env>/share/max`).

## Run the baseline

From the repository root:

```bash
export MODULAR_HOME="$PWD/.pixi/envs/default/share/max"
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  .venv/bin/python libraries/struct/benchmarks/scripts/run_benchmarks.py --runs 3
```

The orchestrator:

1. Builds 137 deterministic workloads and writes `datasets/workloads.bin`.
2. Runs both drivers with `--validate` and compares every workload's validation
   checksum against the exact CPython 3.12.3 oracle, failing on any mismatch.
3. Builds the Mojo timing driver and runs both timing drivers `--runs` times.
4. Pools samples, computes identical statistics for both implementations, and
   writes `results/baseline.json`.

Useful flags: `--filter <substring>` for a workload subset, `--runs 1` for a
smoke run, `--timeout <seconds>`, and `--skip-correctness` only while debugging
(never for a reported baseline).

Validate and render the result document:

```bash
/usr/bin/python3.12 libraries/struct/benchmarks/scripts/validate_results.py \
  libraries/struct/benchmarks/results/baseline.json
/usr/bin/python3.12 libraries/struct/benchmarks/scripts/compare_results.py \
  libraries/struct/benchmarks/results/baseline.json \
  --output libraries/struct/benchmarks/results/baseline_tables.md
```

Optional process-level memory probe (run each command in a fresh shell process
so `RUSAGE_CHILDREN` measures only that implementation's driver):

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build libraries/struct/benchmarks/mojo/benchmark_struct.mojo \
  -I libraries/struct/mojo -o /tmp/benchmark_struct_mojo
/usr/bin/python3.12 libraries/struct/benchmarks/scripts/measure_memory.py mojo \
  --binary /tmp/benchmark_struct_mojo \
  --dataset libraries/struct/benchmarks/datasets/workloads.bin
/usr/bin/python3.12 libraries/struct/benchmarks/scripts/measure_memory.py python \
  --oracle /usr/bin/python3.12 \
  --dataset libraries/struct/benchmarks/datasets/workloads.bin
```

## Workload matrix

`scripts/workloads.py` is the single source of truth for all inputs. It covers
137 workloads across 16 categories:

- **Scalar codec (`scalar_write`, `scalar_read`):** every width
  `u8/u16/u32/u64`, `i8/i16/i32/i64`, `f16/f32/f64`, and bool in both byte
  orders, plus a mixed 5-field record.
- **Typed `BinaryWriter`:** single scalar, repeated scalar, mixed sensor
  record, bulk byte writes (1 KiB and 64 KiB payloads), zero padding, and
  default-vs-capacity construction at small/medium/large record sizes.
- **Typed `BinaryReader`:** single/repeated scalars, mixed sensor records
  (100, 10,000, and 100,000 records; little and big endian), seek/reset cursor
  churn, and remaining/end-of-buffer checks with changing cursor positions.
- **Format API:** `calcsize`, `StructFormat` construction, module-level and
  reusable `pack`/`unpack`, `pack_into`/`unpack_from`, and eager `iter_unpack`.
- **Representative formats:** `>QffffB` (sensor, `>QffffB`), telemetry
  `>QhHff4s3p?xI`, large `>32d`, all-widths `>bBhHiIlLqQefd`, and string/Pascal/
  character/padding/mixed formats.
- **Sizes:** 100, 10,000, and 100,000 records for sensor workloads where the
  category is measured.

Both drivers read the same generated dataset; inputs are deterministic and no
random values are generated inside timed sections.

## Methodology

- **Shared inputs and separate processes.** `workloads.py` writes one binary
  dataset. The Mojo driver reads it from stdin and the CPython driver reads it
  by path; dataset I/O, process startup, and compilation are outside timed
  regions.
- **Self-timing.** Each driver times operations with a monotonic nanosecond
  clock (`perf_counter_ns` / `time.perf_counter_ns`). Every workload uses 5
  warm-up loops and 7 timed samples per run; the orchestrator runs both drivers
  3 times (21 pooled samples per workload).
- **Live timed loops.** Repeated scalar write/read workloads operate on
  sequential slots in a preallocated buffer, and `reader-remaining-end` steps
  through cursor positions, so the compiler cannot hoist or constant-fold the
  measured operation. Both implementations perform the same logical work and
  observe the same bytes/results inside the timed loop. Timed samples include
  the driver loop and observation overhead in both implementations.
- **Correctness before timing.** Before any timing run, both drivers execute
  every workload once in `--validate` mode. The orchestrator requires all 137
  workloads and exact agreement of the validation checksums (encoded bytes,
  decoded value bits, or sizes) with CPython 3.12.3. Timing guards are
  per-implementation observation sinks and are not compared across
  implementations.
- **Statistics.** Pooled median is the headline figure; min, max, quartiles,
  IQR/median, mean, standard deviation, CV, per-op/per-unit time, and throughput
  are stored in `baseline.json`. Speedup is CPython median ÷ Mojo median.
- **Per-unit normalization.** `per_unit_ns` divides pooled median time by
  `reps × units_per_call` (scalar, record, byte, iteration, or parse). The
  report tables show per-unit time and throughput.

## Known measurement limitations

- The host is a shared laptop without CPU pinning or frequency control. Many
  short workloads show between-run median spread above 1.5×; the generated
  tables list them and pooled medians are used for headline numbers.
- The 100,000-record "large" dataset is the largest measured size; a
  1,000,000-record stress dataset was not added because the existing
  large-workload timing campaign already takes ~40 s for three runs and a
  stress tier would substantially extend each run without new API coverage.
- Peak RSS is process-level for the full dataset, not per-workload allocation.
  Mojo and CPython process layouts and allocators differ, so the figures are not
  directly equivalent memory-allocator measurements.
- No reliable Mojo profiler was available; bottleneck analysis is based on
  operation-level measurements, scaling tables, and source inspection, not
  sampled profiles.
- Mojo was built with default `mojo build` flags (no extra optimization or
  debug flags).
