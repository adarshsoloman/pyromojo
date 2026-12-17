# PyroMojo `struct` v0.1.0 — Performance Report

## 1. Executive summary

This report measures the native Mojo `struct` implementation against CPython
3.12.3's standard-library `struct` on identical deterministic inputs. All 137
benchmarked workloads were validated against the exact CPython 3.12.3 oracle
before timing; validation passed with 137/137 checksum agreement.

Headline findings:

- **Typed/scalar APIs are substantially faster in Mojo.** Stateless scalar
  writes are 8.8–83.0× faster (median 18.98×) and scalar reads 10.5–58.6× faster
  (median 22.95×). `BinaryWriter` workloads are 3.2–93.1× faster on scalar and
  record construction (median 10.60×), except byte-at-a-time bulk writes;
  `BinaryReader` workloads are 11.3–26.0× faster (median 16.98×).
- **Format-driven `pack`/`unpack` is closer to parity or slower.** Reusable
  `StructFormat.pack` ranges from 0.03× to 3.08× (median 0.98×); reusable
  `unpack` ranges from 0.03× to 1.52× (median 0.69×). Module-level functions,
  which parse the format on every call, are slower than CPython (median 0.52×
  for `pack`, 0.37× for `unpack`). Reusable `StructFormat.pack_into` is
  1.40–1.93× faster than CPython.
- **Two byte-copy paths are clear regressions.** Bulk `BinaryWriter.write_bytes`
  is slower than CPython slice assignment (1.37 GB/s vs 4.54 GB/s at 1 KiB;
  1.75 GB/s vs 21.55 GB/s at 64 KiB), and large `s` fields (`>4096s`) pack/unpack
  at ~0.03× CPython speed due to byte-by-byte field copies.
- **Overall:** Mojo is faster on 90 of 137 workloads; CPython is faster on 47,
  concentrated in module-level format parsing, reusable format `pack`/`unpack`
  on numeric records, bulk byte copies, and 4096-byte string fields.

No native library optimization was made in Phase 5. The only Phase 5 code
changes corrected benchmark-harness measurement quality (see §11) and added
the benchmark/orchestration scripts; the library implementation was not
modified.

## 2. Hardware and software environment

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 (8 cores × 2 threads) |
| Memory | 15,528,940 KiB (14.8 GiB) |
| OS | Linux-7.0.0-28-generic-x86_64-with-glibc2.39 |
| Kernel | 7.0.0-28-generic |
| Architecture | x86-64 |
| Mojo | 1.2.0 (`2016d0cd`), `.pixi/envs/default/bin/mojo` |
| Mojo build flags | `mojo build` defaults, no extra optimization/debug flags |
| CPython oracle | `/usr/bin/python3.12` → Python 3.12.3 |
| Pixi | unavailable in the benchmark shell; no solve/install performed |
| Timestamp (UTC) | 2026-12-17T18:36:18Z |

The host has no CPU pinning or frequency control applied. It is a shared
laptop environment; measurement noise is discussed in §12.

## 3. Methodology

- **Deterministic shared dataset.** `scripts/workloads.py` builds all 137
  workloads and serializes them to one binary file (`PMSBEN01` format; see
  `datasets/README.md`). Both drivers decode the same file; generation and I/O
  are outside timed regions.
- **Independent processes.** The Mojo binary reads the dataset from stdin; the
  CPython driver reads it by path. Process startup, dataset parsing, and
  compilation are excluded from timed samples.
- **Self-timing.** Each driver calls a monotonic nanosecond clock
  (`perf_counter_ns` in Mojo, `time.perf_counter_ns()` in CPython) around
  repeated operation batches. Warm-up loops use the same repetition counts as
  timed loops.
- **Sampling.** 5 warm-ups, 7 samples per driver run, 3 independent runs of
  each driver = 21 pooled samples per workload. Driver wall time: 18.9 s Mojo,
  21.5 s CPython (40.5 s total).
- **Correctness gate.** Before timing, `run_benchmarks.py` runs both drivers in
  `--validate` mode and requires all 137 workload IDs and exact validation
  checksum agreement. Validation covers encoded bytes, decoded value bits, and
  `calcsize` results. Timing-run guards are observation sinks and are checked
  for stability between runs of the same implementation, not compared across
  implementations.
- **Live timed loops.** Repeated scalar write/read workloads write/read
  sequential slots in a preallocated buffer, mixed records use sequential
  record slots, and `reader-remaining-end` steps through cursor positions
  including end-of-buffer. This prevents loop-invariant code motion and
  constant folding from hiding the measured operation (see §11).
- **Statistics.** Pooled median is the headline metric; min, max, quartiles,
  IQR/median, mean, standard deviation, CV, per-op time, per-unit time, and
  throughput are stored in `results/baseline.json`. `per_unit_ns` divides the
  pooled median by `reps × units_per_call` (units are scalar, record, byte,
  iteration, or parse). Speedup is CPython median ÷ Mojo median for the same
  workload.
- **Workload overhead is included.** Both drivers include their loop and
  observation overhead inside timed samples. This matters most for the fastest
  scalar operations; the measurements are end-to-end driver-loop comparisons,
  not isolated single-instruction timings.

## 4. Workload matrix

| Category | Workloads | What is measured |
|---|---:|---|
| `scalar_write` | 26 | `write_*_at` for every width/important type in both endian orders + mixed 5-field record |
| `scalar_read` | 26 | `read_*_at` for the same types/endians + mixed 5-field record |
| `writer` | 15 | `BinaryWriter` single/repeated/mixed scalar writes, bulk bytes (1 KiB, 64 KiB), zero padding, default/capacity construction (small/medium/large) |
| `reader` | 10 | `BinaryReader` single/repeated/mixed records (small/medium/large, both endians), cursor seek/reset, remaining/end checks |
| `calcsize` | 3 | `calcsize` on sensor, telemetry, and `>32d` formats |
| `format_construct` | 3 | `StructFormat` construction for the same formats |
| `module_pack` | 6 | Module `pack` (parses each call) on sensor small/medium/large, telemetry, large-record, all-widths |
| `format_pack` | 12 | Reusable `StructFormat.pack` on the same record formats + string/Pascal/char/padding/mixed formats |
| `module_unpack` | 6 | Module `unpack` (parses each call) |
| `format_unpack` | 12 | Reusable `StructFormat.unpack` |
| `module_pack_into` / `format_pack_into` | 3 + 3 | `pack_into` into an existing buffer at nonzero offset (sensor small/medium/large) |
| `module_unpack_from` / `format_unpack_from` | 3 + 3 | `unpack_from` at nonzero offset |
| `module_iter_unpack` / `format_iter_unpack` | 3 + 3 | Eager repeated-record iteration (sensor small/medium/large) |

Formats include `>QffffB` (sensor, 22 bytes), `>QhHff4s3p?xI` (telemetry),
`>32d` (large record), `>bBhHiIlLqQefd` (all widths), `>4s`, `>4096s`, `>8p`,
`>3c`, `>x3xi2h`, and `>2h4s3p?xI`. Dataset sizes for scaling are 100,
10,000, and 100,000 sensor records. No 1,000,000-record stress tier was run;
see §12.

## 5. Correctness validation

Before timing, both drivers completed `--validate` for all 137 workloads and the
orchestrator compared the two checksum pairs for each workload. Result:
**137/137 checksums matched**; no workload was excluded or skipped. Timing-run
sample counts were 21 per workload and per-run timing guards were identical
within each implementation (guards differ by design between implementations
where the observation sink hashes raw bits versus Python numeric values; they
are not a correctness contract).

## 6. Performance results

Full per-workload tables, IQRs, parse-vs-reuse comparisons, scaling tables, and
stability tables are in [`results/baseline_tables.md`](results/baseline_tables.md).
Raw samples and stats are in [`results/baseline.json`](results/baseline.json).

### 6.1 Category summary

| Category | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster |
|---|---:|---:|---:|---:|---:|---:|
| `scalar_write` | 26 | 18.98× | 8.82× | 82.99× | 26 | 0 |
| `scalar_read` | 26 | 22.95× | 10.46× | 58.56× | 26 | 0 |
| `writer` | 15 | 10.60× | 0.08× | 93.14× | 13 | 2 |
| `reader` | 10 | 16.98× | 11.32× | 26.03× | 10 | 0 |
| `calcsize` | 3 | 0.59× | 0.29× | 1.60× | 1 | 2 |
| `format_construct` | 3 | 1.35× | 1.35× | 3.73× | 3 | 0 |
| `module_pack` | 6 | 0.52× | 0.41× | 0.58× | 0 | 6 |
| `format_pack` | 12 | 0.98× | 0.03× | 3.08× | 6 | 6 |
| `module_unpack` | 6 | 0.37× | 0.32× | 0.60× | 0 | 6 |
| `format_unpack` | 12 | 0.69× | 0.03× | 1.52× | 2 | 10 |
| `module_pack_into` | 3 | 0.85× | 0.66× | 0.86× | 0 | 3 |
| `format_pack_into` | 3 | 1.89× | 1.40× | 1.93× | 3 | 0 |
| `module_unpack_from` | 3 | 0.60× | 0.47× | 0.61× | 0 | 3 |
| `format_unpack_from` | 3 | 0.88× | 0.80× | 0.92× | 0 | 3 |
| `module_iter_unpack` | 3 | 0.62× | 0.55× | 0.91× | 0 | 3 |
| `format_iter_unpack` | 3 | 0.44× | 0.36× | 1.00× | 0 | 3 |

Across all 137 workloads: 90 Mojo-faster, 47 CPython-faster, 0 ties.

### 6.2 Scalar codec and typed I/O highlights

Selected per-unit times (pooled median / unit; speedup = CPython ÷ Mojo):

| Workload | CPython | Mojo | Speedup |
|---|---:|---:|---:|
| `scalar-write-u8-little` | 174.6 ns/scalar | 2.4 ns/scalar | 74.00× |
| `scalar-write-u16-little` | 156.4 ns/scalar | 7.1 ns/scalar | 21.95× |
| `scalar-write-u32-little` | 169.3 ns/scalar | 12.2 ns/scalar | 13.93× |
| `scalar-write-u64-little` | 167.1 ns/scalar | 16.4 ns/scalar | 10.20× |
| `scalar-write-f16-little` | 147.1 ns/scalar | 7.2 ns/scalar | 20.30× |
| `scalar-write-f32-little` | 148.7 ns/scalar | 10.3 ns/scalar | 14.40× |
| `scalar-write-f64-little` | 158.6 ns/scalar | 16.7 ns/scalar | 9.52× |
| `scalar-write-bool-little` | 155.6 ns/scalar | 2.4 ns/scalar | 63.71× |
| `scalar-read-u8-little` | 146.9 ns/scalar | 2.9 ns/scalar | 50.93× |
| `scalar-read-u64-little` | 198.7 ns/scalar | 17.7 ns/scalar | 11.25× |
| `scalar-read-f64-little` | 164.1 ns/scalar | 11.6 ns/scalar | 14.16× |
| `scalar-write-mixed-little` | 574.1 ns/record | 61.2 ns/record | 9.38× |
| `scalar-read-mixed-little` | 929.3 ns/record | 46.9 ns/record | 19.81× |
| `writer-single-u32-little` | 272.9 ns/scalar | 2.9 ns/scalar | 93.14× |
| `writer-repeated-u16-little` | 81.7 ns/scalar | 1.2 ns/scalar | 66.05× |
| `writer-mixed-sensor-little` | 608.8 ns/record | 35.9 ns/record | 16.94× |
| `reader-single-u32-little` | 215.5 ns/scalar | 8.3 ns/scalar | 26.03× |
| `reader-mixed-sensor-small` | 1.00 µs/record | 67.3 ns/record | 14.92× |
| `reader-mixed-sensor-medium` | 1.14 µs/record | 74.9 ns/record | 15.26× |
| `reader-mixed-sensor-large` | 1.13 µs/record | 85.4 ns/record | 13.28× |
| `reader-cursor-seek-reset` | 100.6 ns/iter | 8.9 ns/iter | 11.32× |
| `reader-remaining-end` | 77.1 ns/iter | 3.9 ns/iter | 19.71× |
| `writer-bulk-bytes-1k` | 0.22 ns/byte (4.54 GB/s) | 0.73 ns/byte (1.37 GB/s) | 0.30× |
| `writer-bulk-bytes-64k` | 0.05 ns/byte (21.55 GB/s) | 0.57 ns/byte (1.75 GB/s) | 0.08× |
| `writer-zeros-1k` | 0.20 ns/byte (4.90 GB/s) | 0.014 ns/byte (73.09 GB/s) | 14.91× |

`BinaryWriter` construction benefits from capacity preallocation in Mojo:
small-record construction is 191.5 ns/record default vs 59.6 ns/record with
capacity (CPython 621.8 vs 632.4 ns); medium is 359.4 ns vs 182.7 ns; large is
925.2 ns vs 663.8 ns. All construction workloads are faster than CPython
(3.25–10.60×).

### 6.3 Format API highlights

| Workload | CPython | Mojo | Speedup |
|---|---:|---:|---:|
| `calcsize-sensor` | 103.4 ns/parse | 174.8 ns/parse | 0.59× |
| `calcsize-telemetry` | 67.6 ns/parse | 231.4 ns/parse | 0.29× |
| `calcsize-large-record` | 72.8 ns/parse | 45.5 ns/parse | 1.60× |
| `format-construct-sensor` | 246.6 ns/parse | 182.3 ns/parse | 1.35× |
| `format-construct-large-record` | 186.8 ns/parse | 50.1 ns/parse | 3.73× |
| `record-sensor-module-pack-large` | 239.3 ns/record | 448.5 ns/record | 0.53× |
| `record-sensor-format-pack-medium` | 223.1 ns/record | 219.0 ns/record | 1.02× |
| `record-sensor-format-pack-large` | 222.5 ns/record | 237.5 ns/record | 0.94× |
| `record-telemetry-format-pack-medium` | 242.4 ns/record | 309.1 ns/record | 0.78× |
| `record-large-record-format-pack-medium` | 441.5 ns/record | 799.2 ns/record | 0.55× |
| `record-all-widths-format-pack-small` | 273.9 ns/record | 407.6 ns/record | 0.67× |
| `record-sensor-module-unpack-large` | 174.8 ns/record | 462.1 ns/record | 0.38× |
| `record-sensor-format-unpack-medium` | 155.2 ns/record | 218.9 ns/record | 0.71× |
| `record-sensor-format-unpack-large` | 169.3 ns/record | 249.1 ns/record | 0.68× |
| `record-sensor-format-pack-into-large` | 400.5 ns/record | 207.5 ns/record | 1.93× |
| `record-sensor-format-unpack-from-large` | 246.4 ns/record | 267.7 ns/record | 0.92× |
| `record-sensor-format-iter-unpack-large` | 397.0 ns/record | 398.8 ns/record | 1.00× |
| `strings-fixed-pack` (`>4s`) | 163.9 ns/record | 53.2 ns/record | 3.08× |
| `strings-fixed-unpack` (`>4s`) | 135.7 ns/record | 97.7 ns/record | 1.39× |
| `strings-pascal-pack` (`>8p`) | 152.4 ns/record | 66.1 ns/record | 2.30× |
| `strings-pascal-unpack` (`>8p`) | 124.2 ns/record | 81.8 ns/record | 1.52× |
| `strings-large-pack` (`>4096s`) | 387.2 ns/record | 12.1 µs/record | 0.03× |
| `strings-large-unpack` (`>4096s`) | 179.9 ns/record | 6.1 µs/record | 0.03× |
| `strings-chars-pack` (`>3c`) | 170.2 ns/record | 67.1 ns/record | 2.53× |
| `strings-chars-unpack` (`>3c`) | 117.5 ns/record | 190.0 ns/record | 0.62× |
| `strings-padding-pack` (`>x3xi2h`) | 231.1 ns/record | 120.4 ns/record | 1.92× |
| `strings-padding-unpack` (`>x3xi2h`) | 121.6 ns/record | 158.6 ns/record | 0.77× |
| `strings-mixed-pack` (`>2h4s3p?xI`) | 223.2 ns/record | 165.3 ns/record | 1.35× |
| `strings-mixed-unpack` (`>2h4s3p?xI`) | 183.2 ns/record | 285.4 ns/record | 0.64× |

Parse-vs-reusable ratios from the matched numeric record workloads show that
Mojo's module-level calls take **1.65–2.11×** the time of reusable
`StructFormat` calls (for `pack`, `unpack`, `pack_into`, and `unpack_from`),
whereas CPython's module/reusable ratios are **0.89–1.41×**. The measured
`calcsize`/construction costs (45–231 ns/parse in Mojo) are consistent with
this overhead; see the full table in `results/baseline_tables.md`.

## 7. Scaling analysis

Sensor record `>QffffB` (22 bytes), per record:

| Operation | 100 records CPython / Mojo | 10,000 records | 100,000 records |
|---|---:|---:|---:|
| `module_pack` | 198.0 / 385.2 ns | 248.2 / 448.7 ns | 239.3 / 448.5 ns |
| `format_pack` | 181.8 / 233.4 ns | 223.1 / 219.0 ns | 222.5 / 237.5 ns |
| `format_pack_into` | 337.2 / 240.2 ns | 361.9 / 191.5 ns | 400.5 / 207.5 ns |
| `module_unpack` | 162.2 / 470.4 ns | 157.8 / 445.8 ns | 174.8 / 462.1 ns |
| `format_unpack` | 153.3 / 257.4 ns | 155.2 / 218.9 ns | 169.3 / 249.1 ns |
| `format_unpack_from` | 186.0 / 211.2 ns | 203.4 / 255.5 ns | 246.4 / 267.7 ns |
| `module_iter_unpack` | 153.1 / 277.6 ns | 250.0 / 402.9 ns | 381.7 / 418.5 ns |
| `format_iter_unpack` | 101.7 / 283.1 ns | 211.9 / 477.9 ns | 397.0 / 398.8 ns |

Mojo's per-record times for reusable `pack`/`unpack` and `pack_into` are
essentially flat from 100 to 100,000 records (growth 0.80–1.14×), indicating
records are processed at a stable per-record cost with no obvious super-linear
scaling in this range. `BinaryReader` mixed sensor throughput is 67.3, 74.9, and
85.4 ns/record for 100, 10k, and 100k records, a modest ~27% increase across the
range; CPython remains near 1.0–1.14 µs/record (13.28–15.26× speedup for Mojo).
The `iter_unpack` workloads show both high run-to-run noise and growth in
CPython's per-record cost as dataset size increases; Mojo's large-dataset
per-record time is ~399–419 ns, roughly matching CPython at 100k records.

## 8. Memory analysis

Process-level peak RSS from `results/memory.json`, each measured as the sole
child of a fresh `measure_memory.py` process over the full timing dataset:

| Implementation | Peak RSS |
|---|---:|
| Mojo driver | 69,200 KiB (67.6 MiB) |
| CPython driver | 70,312 KiB (68.7 MiB) |

These are whole-process high-water marks, not per-workload or per-allocation
measurements. The Mojo binary and CPython interpreter have different baseline
layouts and allocators; the ~1.1 MiB difference should not be interpreted as a
general memory-efficiency ratio. The eager `iter_unpack` allocation behavior
and per-call `StructValue`/list allocations were not isolated by this
process-level probe; allocator-level instrumentation is a future improvement.

## 9. Bottleneck analysis

The analysis is operation-level and scaling-based plus source inspection; no
profiler was available and no sampled-profile claims are made.

1. **Module-level format parsing.** Module `pack`/`unpack` are consistently
   slower than CPython in Mojo (median 0.52× and 0.37×) and 1.65–2.11× slower
   than reusable `StructFormat` calls on the matched numeric record workloads. The measured
   per-parse costs (`calcsize-sensor` 174.8 ns/parse, `format-construct-sensor`
   182.3 ns/parse; telemetry 231.4 ns/parse / 219.0 ns/parse) account for a
   large share of the ~200–400 ns difference between module and reusable
   formats.
2. **Reusable `pack`/`unpack` overhead.** Reusable `pack` is near CPython on
   6-field sensor records but slower on larger/more complex records
   (`>32d`: 799.2 vs 441.5 ns/record; telemetry: 309.1 vs 242.4 ns; all-widths:
   407.6 vs 273.9 ns). Reusable `unpack` is slower on all numeric record
   formats (0.53–0.79×). Source inspection shows per-field dispatch and
   `List[StructValue]` allocation/append in `format.mojo`; the measurements
   are consistent with per-field allocation and `StructValue` handling cost,
   though they do not by themselves isolate allocation from dispatch.
3. **Byte-at-a-time copies.** `BinaryWriter.write_bytes` appends one byte per
   loop iteration (`writer.mojo`), while CPython uses slice assignment. This
   matches the measured 1.37–1.75 GB/s Mojo throughput versus 4.54–21.55 GB/s
   CPython for bulk byte writes. Similarly, `s`/`p` pack and `read_bytes_at`
   unpack copy bytes in per-byte loops (`format.mojo`, `reader.mojo`), matching
   the 0.03× speedup and linear-cost behavior for `>4096s` (12.1 µs pack /
   6.1 µs unpack per record vs 387 ns / 180 ns in CPython).
4. **`pack_into` advantage.** Reusable `pack_into` is 1.40–1.93× faster than
   CPython (207.5 vs 400.5 ns/record at 100k records). The Mojo path writes
   into an existing `Span` without allocating an output `List[UInt8]`; source
   inspection confirms `pack_into` validates and writes directly to the
   supplied buffer, while CPython's `pack_into` retains Python argument-call
   overhead.
5. **Where the typed layer wins.** Scalar times increase with width
   (u8 2.4 ns → u64 16.4 ns) and reflect direct byte-level codec work with
   bounds checks rather than Python object handling. `BinaryReader` mixed
   records are 13–15× faster than CPython; `remaining`/cursor operations are
   11–20× faster. These are the strongest native-appropriate operations in the
   current design.

## 10. Memory/allocation limitations

- The memory probe measures peak RSS of the complete driver process across all
  137 workloads. It cannot attribute memory to a single workload, `StructValue`
  creation, eager `iter_unpack` lists, or output buffers.
- Python's interpreter allocator and Mojo's native/allocator layout differ;
  process RSS is not a direct allocator comparison.
- No Mojo allocation-count instrumentation was verified, so allocation counts
  are not reported.

## 11. Optimization decisions and harness correction

**Library implementation:** No native library optimization was applied in
Phase 5. The measured evidence identifies clear future candidates (bulk byte
copying in `write_bytes`/`read_bytes_at`/`_pack_field`/`_unpack_field`, reducing
per-field dispatch and `StructValue`/list allocation in `format.mojo`), but
those would change implementation internals and require a dedicated change
with correctness regression tests and re-benchmarking; they are proposals for
future versions, not Phase 5 changes.

**Benchmark harness correction (not a library change):** An initial smoke run
showed `scalar-write-u8-little` timing ~30 ns total for 10,000 repetitions and
`reader-remaining-end` timing ~30 ns for 20,000 checks — below plausible
operation cost. The Mojo compiler had hoisted/eliminated loop-invariant
operations. Both drivers were corrected to:
- write/read scalar repetitions into sequential slots of a preallocated buffer
  instead of the same offset/value;
- perform mixed-record scalar repetitions on sequential record slots;
- step the reader cursor through positions in `reader-remaining-end` with
  `seek`/position validation instead of checking an unchanging position.

After the correction, scalar-write/read and remaining checks have plausible
nanosecond-scale timings and still pass the 137/137 validation comparisons.
The corrected benchmark run is the baseline reported here. No library source
was modified for performance in Phase 5.

## 12. Limitations and remaining risks

- **Measurement noise:** 67 of 137 workloads had at least one implementation
  whose per-run median varied by more than 1.5× (82 implementation/workload
  pairs); the complete list is in `results/baseline_tables.md` (§ Measurement
  stability). Pooled medians are used; headline ratios for short, noisy
  workloads should be treated as approximate. No CPU pinning/frequency control
  was applied.
- **Largest dataset:** sensor workloads cover 100, 10,000, and 100,000 records;
  no 1,000,000-record stress tier was run. The large sensor workloads already
  dominate driver wall time (~40 s total for three runs).
- **Driver-loop overhead:** scalar timings include each driver's loop and
  observation overhead. They measure API-in-a-loop throughput, not isolated
  single-call latency or instruction-level costs.
- **No profiler:** bottleneck statements are based on measurements, scaling,
  and source inspection; they are not profiler-sampled attribution.
- **Memory:** only process-level peak RSS was measured; per-workload and
  per-allocation memory are unknown.
- **Environment:** Pixi is unavailable; no dependency solve, lockfile, or root
  Pixi orchestration was validated in the benchmark environment. Measurements
  use the pinned Mojo 1.2.0 binary and `/usr/bin/python3.12` directly.
- **Correctness scope:** Phase 5 reused the existing correctness baseline; it
  did not add differential cases or alter the documented v0.1.0 compatibility
  deviations. Benchmark validation checks all 137 workload operations but is
  not a replacement for the Phase 3 differential suite or Phase 4 review.

## 13. Recommendations for future versions

1. **Bulk byte copy fast paths:** replace per-byte loops in `write_bytes`,
   `read_bytes_at`, and `s`/`p` field pack/unpack with span/slice copies or
   word-sized copies, then rerun the `writer-bulk-bytes-*` and `strings-large-*`
   workloads. Target: reduce the 0.03× `>4096s` gap and the 0.08–0.30× bulk
   write gap.
2. **Reduce format-layer per-field overhead:** measure and, if safe, streamline
   `StructFormat.pack`/`unpack` dispatch and `StructValue` allocation/append;
   preserve the public API and differential correctness.
3. **Improve parse overhead:** investigate `StructFormat` parsing and
   `calcsize` costs for mixed string formats; keep format reuse as the
   recommended usage for repeated work.
4. **Benchmark coverage:** add a dedicated 1M-record stress tier if runtime
   budget allows, add allocator/allocation probes where possible, and consider
   CPU pinning or more samples for high-variance workloads.
5. **Profiling:** use a verified Mojo profiler (if available in the target
   toolchain) to confirm whether `format_unpack` cost is dominated by
   `StructValue` allocation, field dispatch, or bounds checks before changing
   the implementation.

## 14. Reproduction commands

```bash
cd "/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo"

env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python libraries/struct/benchmarks/scripts/run_benchmarks.py --runs 3

.venv/bin/python libraries/struct/benchmarks/scripts/validate_results.py \
  libraries/struct/benchmarks/results/baseline.json

/usr/bin/python3.12 libraries/struct/benchmarks/scripts/compare_results.py \
  libraries/struct/benchmarks/results/baseline.json \
  --output libraries/struct/benchmarks/results/baseline_tables.md

# Memory probe (fresh process per invocation; see benchmarks/README.md for combine step)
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
