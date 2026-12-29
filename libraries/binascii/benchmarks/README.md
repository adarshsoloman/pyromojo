# Binascii benchmarking

Reproducible performance comparison between the native Mojo `mojo_binascii`
implementation (Mojo 1.2.0) and CPython 3.12.3's standard-library `binascii`.

The analysis is in [`../docs/PERFORMANCE.md`](../docs/PERFORMANCE.md), the
optimization investigation in
[`../docs/OPTIMIZATION_REPORT.md`](../docs/OPTIMIZATION_REPORT.md), and the
phase report in [`../docs/PHASE_5_REPORT.md`](../docs/PHASE_5_REPORT.md).
Machine-readable results are under [`results/`](results/README.md); generated
tables are in `results/baseline_tables.md` and `results/optimized_tables.md`.

## Layout

```text
benchmarks/
├── README.md
├── datasets/
│   ├── README.md              # deterministic binary format and sampling profile
│   └── .gitignore             # workloads.bin is regenerated, not committed
├── mojo/
│   └── benchmark_binascii.mojo  # native validation/timing driver
├── python/
│   └── benchmark_binascii.py    # CPython 3.12.3 validation/timing driver
├── scripts/
│   ├── workloads.py             # deterministic workload matrix + dataset codec
│   ├── generate_dataset.py      # runs under exact CPython 3.12.3 to build dataset
│   ├── run_benchmarks.py        # dataset -> correctness gate -> timing -> JSON
│   ├── compare_results.py       # JSON -> Markdown tables
│   ├── compare_baseline_optimized.py  # before/after CRC-32 evidence
│   └── validate_results.py      # structural result validation
└── results/
    ├── README.md
    ├── baseline.json / baseline_tables.md
    ├── optimized.json / optimized_tables.md
    └── optimization_comparison.json
```

## Prerequisites

- Mojo **1.2.0 (`2016d0cd`)** at `.pixi/envs/default/bin/mojo` (or `MOJO`).
  The orchestrator verifies the version starts with `Mojo 1.2.0`.
- CPython **3.12.3** at `/usr/bin/python3.12`, or set
  `PYROMOJO_BINASCII_ORACLE` to an exact 3.12.3 interpreter. The dataset
  generator, validation oracle, and CPython timing driver refuse any other
  version.
- The repository Python driver `.venv/bin/python` (3.13.14) is used only to
  orchestrate the scripts; it is never used as the compatibility oracle or for
  expected outputs.
- Pixi is **not** required. The Pixi CLI was unavailable in the development
  shell, so no Pixi solve/install is claimed; the orchestrator invokes the pinned
  toolchain directly.
- If `MODULAR_HOME` is unset, the orchestrator derives it from the selected Mojo
  binary (`<env>/share/max`).

## Run the baseline / optimized campaign

From the repository root:

```bash
export MODULAR_HOME="$PWD/.pixi/envs/default/share/max"

# Full baseline (pre-optimization; stored as results/baseline.json)
.venv/bin/python libraries/binascii/benchmarks/scripts/run_benchmarks.py \
  --regenerate-dataset --runs 5 \
  --output libraries/binascii/benchmarks/results/baseline.json

# Final implementation (post CRC-32 static-table optimization)
.venv/bin/python libraries/binascii/benchmarks/scripts/run_benchmarks.py \
  --runs 5 --output libraries/binascii/benchmarks/results/optimized.json
```

The orchestrator:

1. Generates the deterministic 152-workload dataset with exact CPython 3.12.3
   (`scripts/generate_dataset.py`) and writes `datasets/workloads.bin`.
2. Builds the Mojo validation/timing driver with the pinned compiler.
3. Runs both drivers in `--validate` mode and compares their binary output
   streams **byte-for-byte** against CPython 3.12.3 before any timing.
4. Runs both timing drivers `--runs 5` times on the same dataset.
5. Verifies timing guard checksums and output lengths agree, pools samples,
   computes identical statistics, and writes the JSON result document.

Useful flags: `--filter <substring>` for a subset (the filtered workload list is
serialized to a temporary dataset), `--runs 1` for a fast smoke run,
`--skip-correctness` only while debugging (never for a reported baseline), and
`--regenerate-dataset` to force a fresh oracle dataset.

## Validation-only smoke

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .pixi/envs/default/bin/mojo build \
  libraries/binascii/benchmarks/mojo/benchmark_binascii.mojo \
  -I libraries/binascii/mojo -o /tmp/benchmark_binascii

/usr/bin/python3.12 libraries/binascii/benchmarks/python/benchmark_binascii.py \
  libraries/binascii/benchmarks/datasets/workloads.bin --validate > /tmp/py.bin
/tmp/benchmark_binascii --validate \
  < libraries/binascii/benchmarks/datasets/workloads.bin > /tmp/mojo.bin
cmp /tmp/py.bin /tmp/mojo.bin
```

## Generate tables and validate results

```bash
.venv/bin/python libraries/binascii/benchmarks/scripts/compare_results.py \
  libraries/binascii/benchmarks/results/optimized.json \
  --output libraries/binascii/benchmarks/results/optimized_tables.md

/usr/bin/python3.12 libraries/binascii/benchmarks/scripts/validate_results.py \
  libraries/binascii/benchmarks/results/optimized.json

.venv/bin/python libraries/binascii/benchmarks/scripts/compare_baseline_optimized.py \
  libraries/binascii/benchmarks/results/baseline.json \
  libraries/binascii/benchmarks/results/optimized.json \
  --output libraries/binascii/benchmarks/results/optimization_comparison.json
```

## Methodology

- **Shared inputs.** `scripts/generate_dataset.py` (CPython 3.12.3) generates
  the payload table and all decoder operands once; both drivers read the same
  binary dataset. Payloads are deduplicated.
- **Self-timing.** Each driver times operations with a monotonic nanosecond
  clock (`perf_counter_ns`). Dataset I/O, parsing, process startup, and
  validation I/O are outside timed regions. Warm-ups and timed samples use the
  same per-workload repetition counts for both implementations.
- **Workloads.** 152 workloads: 15 standard core operations at five operand
  sizes (16 B, 256 B, 4 KiB, 64 KiB, 1 MiB) with random payloads; UU encode at
  16 B and 45 B payloads and UU decode at corresponding 26 B/62 B encoded lines
  (the API limit is 45 payload bytes); four additional payload patterns
  (`ascii`, `utf8`, `nonprintable`, `escaping`) at 4 KiB (UU at its 45-byte
  maximum); and five option/variant workloads (Base64 no-newline, UU backtick,
  QP header+binary+quotetabs, CRC-32 and CRC-HQX maximum initial values).
- **Batch sampling.** Per-workload profile based on operand size (4096 reps
  for ≤16 B, 512 for ≤256 B, 64 for ≤4 KiB, 4 for ≤64 KiB, 1 for 1 MiB; 7
  samples/run for ≤64 KiB and 5 for 1 MiB; 5 runs pooled). Reported statistics:
  median (primary), min, max, mean, std, CV, quartiles/IQR; per-operation batch
  latency is `median_ns / reps`; throughput is operand input bytes MiB/s
  (`throughput_mib_s`) and output bytes MiB/s (`output_mib_s`).
- **Single-call latency.** A separate pass times individual operation calls
  (`perf_counter_ns` around one call, 31 samples/run, 155 pooled across 5 runs).
  Timer and language call overhead are included; tiny-input latencies are
  interpreted with that limitation.
- **Correctness gate.** Every workload's exact output bytes are validated
  against CPython 3.12.3 before timing. During timing, the guard sums output
  lengths (byte codecs) or returned checksum values (CRC) and reports last output
  length; these guards and output lengths must agree between drivers. Exact
  content is covered by the separate validation stream.
- **Fairness.** Python runs the actual standard-library `binascii` module under
  `/usr/bin/python3.12`; Mojo runs the native `mojo_binascii` package with the
  same input bytes, options, repetitions, and sampling profile. Python callables
  are bound with `functools.partial` outside the timed loop to avoid per-call
  dispatch overhead; CPython timings still include Python-level loop/call and
  timer overhead, which is most visible at tiny sizes.
- **Speedup convention.** `speedup = CPython median / Mojo median` for the same
  workload: above 1.0 means Mojo faster, below 1.0 means CPython faster.

## Results summary (optimized implementation)

- Correctness: 152/152 workloads validated byte-exact against CPython 3.12.3;
  timing guard checksums and output lengths matched; 0 mismatches.
- Family median speedups (CPython/Mojo, >1 = Mojo faster): hex 0.33×, base64
  0.31×, UU 3.20×, quoted-printable 0.78×, checksum 1.00×.
- Mojo wins at 16-byte inputs for all core operations except none (all sampled
  16 B workloads >1×); CPython is faster for bulk hex/base64/CRC-32 at ≥256 B;
  CRC-HQX and QP encode are near parity; UU encode is 3.2–4.3× faster in Mojo.
- CRC-32 static-table optimization improved Mojo 16 B throughput from 0.56× to
  6.91× vs CPython and reduced 16 B batch latency from 160.8 ns to 12.9 ns
  (12.4× faster Mojo), with ~1.01–1.04× gains at large sizes.

Full tables and limitations are in [`results/optimized_tables.md`](results/optimized_tables.md)
and [`../docs/PERFORMANCE.md`](../docs/PERFORMANCE.md).

## Known measurement limitations

- The host is a laptop; CPU-frequency and scheduling variation affected some
  per-run medians (11 of 304 implementation/workload pairs showed >1.5× spread
  between run medians; pooled medians are used for headline numbers and the
  tables list unstable workloads).
- Python timings include Python-level loop/call and `perf_counter_ns` overhead;
  Mojo timings include native call/loop and timer overhead. At 16 B these fixed
  costs are a significant fraction of total time, so tiny-input speedups are
  call-inclusive comparisons rather than pure algorithm ratios. Single-call
  latency samples include timer overhead too; batch throughput is the more
  stable descriptor for larger operands.
- Exact allocation counts are not instrumented; process-level peak RSS is not
  measured in this phase.
- `MAX_OUTPUT_BYTES` is a logical output guard, not an RSS limit; no fixed
  memory ceiling is claimed.
- The full 16.7M three-byte differential input space remains unexhausted in
  Phase 3; benchmark correctness validates 152 specific workloads byte-for-byte
  plus timing guards.
- Pixi CLI is unavailable; no Pixi-based validation is claimed.
