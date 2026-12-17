# Benchmark design

This file records the Phase 1 benchmark design. The implemented Phase 5 suite
and its measured results are documented in [`../benchmarks/README.md`](../benchmarks/README.md)
and [`../benchmarks/PERFORMANCE_REPORT.md`](../benchmarks/PERFORMANCE_REPORT.md).

## 1. Objectives and fairness principles

Compare native Mojo `struct` against CPython 3.12.3 `struct` on identical,
deterministic inputs and equivalent operations. Do not assume Mojo is faster;
report workload-scoped measurements only.

Fairness requirements:

- Generate each dataset once before timing; keep generation outside timed
  regions.
- Keep serialization, subprocess communication, and process startup outside
  timed regions.
- Compile Mojo binaries before timing; exclude compilation time and, when
  useful, report startup separately.
- Perform equivalent work in both implementations; avoid artificial Python
  loops or wrapper overhead that penalizes one side.
- Validate correctness (encoded bytes, decoded values, `calcsize`) against
  CPython before timing each workload; reject a workload if validation fails.
- Use fixed random seeds and record every seed/dataset configuration.

## 2. Environment metadata to record

For the benchmark report, capture at least:

- CPU model, core/thread count, architecture, endianness (host verified:
  AMD Ryzen 7 6800H, 16 logical CPUs, x86-64 little-endian; re-check at
  benchmark time).
- RAM total/available (~14.8 GiB at Phase 1 audit).
- OS and kernel (`uname -a`), compiler/toolchain versions:
  - Mojo `1.2.0 (2016d0cd)` at the pinned binary path.
  - CPython `3.12.3` at `/usr/bin/python3.12`.
- Pixi availability/status (unavailable in Phase 1; do not claim Pixi
  validation unless actually run).
- Compilation/execution flags (optimization/debug flags, CLI invocation).

## 3. Workload matrix

Workloads must be realistic and cover both layers:

### Scalar operations

1. Single integer pack/unpack (`u16`, `u32`, `i64`) — little-endian and
   big-endian.
2. Single floating-point pack/unpack (`f32`, `f64`, and `f16` if included) —
   both endians.
3. Boolean/byte/string field pack/unpack.

### Records and layout

4. Small fixed-size mixed record (e.g., `<iHq` or `>bBhI`) pack and unpack.
5. Medium mixed record with strings (`s`, `p`, `c`) and padding (`x`).
6. Large repeated records: pack and unpack `N` records via reusable
   `StructFormat` and via module-level format string; measure repeated-record
   `iter_unpack` (eager) vs manual loop of `unpack_from`.
7. Long format strings with many fields / varied widths.

### API and reuse patterns

8. Cold construction: construct/parse a format and perform one operation
   (includes parse cost).
9. Reuse: construct `StructFormat` once, repeatedly pack/unpack different
   values; repeated calls against an unchanged format to measure parse
   amortization.
10. Existing-buffer writes (`pack_into`) vs allocating `pack`.
11. Offset reads (`unpack_from`) at offset 0 and nonzero offset.
12. Typed API (`BinaryWriter`/`BinaryReader`, `*_at`) vs format-driven API
    (where both exist) on equivalent records.

### Data characteristics and scaling

- Sizes: small (~16–128 bytes / 1–8 fields), medium (~1–64 KiB / hundreds of
  fields or records), large (~1–16 MiB / thousands of records), subject to
  practical time/memory limits.
- Patterns: mixed signed/unsigned, boundary values (min/max), floats
  (finite/special), strings with truncation/padding, repetitive records,
  high-entropy bytes.
- Both byte orders; alignment-free standard modes only (native mode deferred).

For `get_close_matches`-like APIs not applicable; for `struct` the analogue is
varying format complexity, field count, record count, and candidate value
distribution.

## 4. Measurement procedure

- Warm-up: at least 3 warm-up iterations per workload before sampling.
- Samples: at least 7 independent timing samples per implementation/workload
  (more if noise is high; repeat noisy measurements).
- Clock: monotonic high-resolution clock; ensure batch repetitions are large
  enough that timer resolution is negligible, but identical repetition counts
  for both implementations.
- Statistics: median, IQR (or coefficient of variation), minimum, maximum.
  Clearly state units (µs/ms/s) and whether numbers are per operation or per
  batch.
- Throughput: operations/second, records/second, bytes processed/second where
  meaningful.
- Memory: if reliable process-level peak RSS measurement is available, record
  for both implementations at several input sizes; clearly label as
  process-level and do not present unreliable allocator measurements as
  definitive. Distinguish output allocation from input buffers.

## 5. Separation of costs

Keep separate and reported distinctly:

1. **Native kernel execution** — in-process repeated calls to the core API.
2. **Parse/construction** — format parsing and layout construction.
3. **Python orchestration** — CPython timing loop and data generation.
4. **CLI/process overhead** — separate processes/framing; exclude from kernel
   timings and report separately if measured.
5. **Compilation time** — excluded from runtime measurements; report separately
   if useful.

Drive both implementations with persistent/batched loops where appropriate;
do not compare one native call against a Python loop with a different amount
of work.

## 6. Correctness gate

Before timing any workload:

1. Run the native implementation on workload inputs.
2. Run CPython 3.12.3 independently on the same inputs.
3. Compare:
   - `calcsize` values;
   - encoded bytes byte-for-byte;
   - decoded values exactly (with documented NaN payload caveat);
   - buffer offsets and errors for invalid cases where benchmarked.
4. Reject the workload result if validation fails. Re-run correctness after
   any optimization.

## 7. Benchmark suite layout (planned)

Mirror existing library benchmark layout:

```text
libraries/struct/benchmarks/
├── README.md
├── mojo/
│   └── benchmark_struct.mojo
├── python/
│   └── benchmark_struct.py
├── scripts/
│   ├── workloads.py       # deterministic dataset/workload definitions
│   ├── run_benchmarks.py  # correctness gate + drivers + results
│   └── compare_results.py # JSON -> Markdown tables
└── results/
    ├── baseline.json
    └── report.md
```

- Machine-readable results include environment metadata, workload IDs,
  sizes, seeds, sample timings, medians, dispersion, and correctness status.
- Generated binary datasets (if any) are regenerable and ignored rather than
  committed, consistent with existing library conventions.
- Report performance only for measured workloads and conditions; do not make
  universal "Mojo is N× faster" claims.

## 8. Profiling limitations

No reliable Mojo profiler was verified in Phase 1. Phase 5 should:

- Use available OS/CPU profiling tools only if actually available, documenting
  exact tool and methodology; do not invent profiler findings.
- Otherwise use operation-level microbenchmarks to isolate codec, parser,
  allocation, and formatting costs, and clearly label hypotheses versus
  measured results.
- Investigate the relative cost of format parsing vs scalar codec vs
  `StructValue`/list allocation; do not optimize without measurements.
