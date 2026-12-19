# Benchmark methodology — `csv` v0.1.0 (Phase 5)

## 1. Objective and scope

Compare the native Mojo `mojo_csv` public API (`parse_csv`, `write_csv`) with
the equivalent eager use of CPython 3.12.3's standard-library `csv` module over
in-memory strings/rows. Only the approved v0.1.0 API surface is benchmarked:

- Parsing: `parse_csv(text, dialect, options)` vs
  `list(csv.reader(io.StringIO(text, newline=""), **kwargs))`.
- Writing: `write_csv(rows, dialect)` vs
  `io.StringIO(newline="")` + `csv.writer(...).writerows(rows)` +
  `getvalue().encode("utf-8")`.

No deferred feature, file I/O, network I/O, or public API change is introduced.
The eager CPython wrapper (`StringIO`/writer creation per operation) is part of
the normal equivalent operation and is included in CPython timing; this is
discussed under limitations.

## 2. Environment

Recorded in every result JSON and in `BENCHMARK_RESULTS.md`:

- CPU: AMD Ryzen 7 6800H with Radeon Graphics (16 logical CPUs)
- RAM: 15,528,956 KiB (~14.8 GiB reported by `/proc/meminfo`)
- OS/kernel: Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic`, x86_64
- Mojo: pinned `.pixi/envs/default/bin/mojo`, **Mojo 1.2.0 (`2016d0cd`)**,
  default `mojo build` optimization, no extra flags
- CPython reference: `/usr/bin/python3.12`, **Python 3.12.3**
- Orchestration/driver Python: `.venv/bin/python`, Python 3.13.14 (orchestrates
  tests/scripts only; never used as the CSV reference)
- Ruff: 0.17.4
- Pixi: unavailable (`pixi: not found`); no Pixi solve/install/task validation
  claimed
- CPU governor observed: `powersave`; host load average was non-zero during
  runs (recorded per result metadata)

## 3. Deterministic dataset and workloads

Dataset generation is performed by exact CPython 3.12.3 via
`scripts/generate_dataset.py` and stored in a binary data file under
`benchmarks/datasets/` (gitignored and regenerated deterministically).
Workload definitions and seeds live in `scripts/workloads.py`.

- **50 workloads** total: 23 `parse_csv`, 27 `write_csv`.
- **Binary format:** magic `PMC5SV01`, payload table, workload table with
  UTF-8 dialect controls, flags, quoting mode, field-size limit, repetitions,
  warmups, samples, payload index, row count, seed, and semantic input size.
- **Shared inputs:** both drivers read the same dataset file; parse payloads
  are UTF-8 CSV text generated once with CPython 3.12.3 using the same dialect;
  write payloads are canonical binary rows (row/field counts + UTF-8 fields).
- **Deduplication:** identical payloads (e.g. write profile reused across
  option variants) are stored once in the payload table.
- **Seeds:** fixed constant seeds per family are recorded in source and in
  every result entry (`seed`).
- **Dataset size:** 129,535,095 bytes on disk for all 50 workloads; largest
  parse payload ~25.3 MiB (1,000,000 rows); largest write row count 1,000,000.

### Workload families

- **Parsing scaling:** `mixed` profile at 10, 100, 1,000, 10,000, 50,000,
  100,000, 250,000, 500,000 and 1,000,000 rows. Mixed rows contain numeric
  IDs, names (including multibyte Unicode), occasional commas/quotes/embedded
  newlines/empty notes.
- **Parsing profiles:** simple, numeric text, wide (24 fields), narrow
  (1 field), long fields (~160/80 chars), quoted/escaped/embedded newline,
  Unicode, `skipinitialspace`, strict, custom ASCII delimiter, Unicode
  delimiter/quotechar with quoting ALL, and custom field-size-limit 128.
- **Writing scaling:** simple 3-field rows at 10, 100, 1,000, 4,000, 10,000,
  50,000, 100,000, 250,000, 500,000 and 1,000,000 rows (`write-simple-*`).
- **Writing profiles/options:** delimiter-containing fields, quote-containing
  fields, newline/CRLF fields, Unicode fields, empty fields, wide rows, tricky
  mixed fields under minimal/all/doublequote-false/QUOTE_NONE/no-quotechar,
  escaped QUOTE_NONE, LF/multi-character lineterminators, space delimiter +
  `skipinitialspace`, and Unicode delimiter/quote/escape controls.

## 4. Correctness gate before timing

Before any timing sample:

1. The Mojo driver runs `--validate` and serializes canonical output for every
   workload:
   - parse: deterministic binary rows (`u32 row_count`, then for each row
     `u32 field_count`, then each field as `u32 utf8_len + UTF-8 bytes`);
   - write: exact UTF-8 output bytes.
2. The CPython 3.12.3 driver independently produces the same canonical
   validation stream for the same dataset.
3. The orchestrator compares the complete validation streams **byte-for-byte**
   and aborts on any difference. Full baseline/optimized validation streams are
   129,076,169 bytes and matched exactly.
4. During timing runs:
   - parse uses a shared structural guard (row count, first/last row field
     counts) checked for stability across runs and equality between drivers;
   - write uses a cheap per-operation length guard (Mojo UTF-8 byte length;
     CPython code-point length); checksums must remain stable across runs.
     Exact write bytes are guaranteed by the pre-timing validation gate.
5. The dataset is never modified during timing; expected outputs are not
   generated during timed regions.

## 5. Timing methodology

- Each driver self-times with a monotonic nanosecond clock
  (`std.time.perf_counter_ns` in Mojo, `time.perf_counter_ns` in CPython).
- Protocol I/O, dataset file reading/decoding, workload parsing, input
  preparation (`String` creation for parse, row-list decoding for write), and
  validation serialization are outside timed regions.
- Per-workload sampling/profile (per run):
  - rows ≤20: reps 100, warmups 3, samples 7
  - rows ≤200: reps 50, warmups 3, samples 7
  - rows ≤2,000: reps 10, warmups 2, samples 7
  - rows ≤20,000: reps 3, warmups 2, samples 7
  - rows ≤100,000: reps 1, warmups 1, samples 7
  - rows ≤300,000: reps 1, warmups 1, samples 5
  - rows >300,000: reps 1, warmups 1, samples 3
- Each workload is run in **3 independent driver executions** per
  implementation; samples are pooled (5×3=15 for 250k rows; 3×3=9 for
  500k/1m; 7×3=21 for most workloads).
- Statistics computed identically by the orchestrator:
  - raw `samples_ns`; count/min/max/mean/std/CV; linear-interpolated Q1/Q3/IQR;
  - median batch time (primary), and **per-operation time**
    `median_batch_ns / reps`;
  - throughput MiB/s from semantic `input_bytes` (parse: UTF-8 CSV text bytes;
    write: UTF-8 field content bytes) and output MiB/s from canonical
    validation output bytes (parse: serialized rows; write: exact UTF-8 output);
  - `rows_per_s` from row count / per-op time;
  - speedup `= CPython per-op time / Mojo per-op time` (>1 means Mojo faster).
- Reference interleaving: for each run, the full Mojo driver then the full
  CPython driver execute in separate processes; this order is constant across
  runs and recorded.

## 6. Driver protocol and orchestration

- `benchmarks/mojo/benchmark_csv.mojo`: standalone native driver, built with
  pinned Mojo; reads dataset from stdin; validates or self-times; prints
  `WORKLOAD <id> <checksum> <count> <samples...>` lines framed by `IMPL/VERSION/END`.
- `benchmarks/python/benchmark_csv.py`: exact CPython 3.12.3 driver; refuses
  any other Python version; same timing/sample/validation protocol.
- `benchmarks/scripts/run_benchmarks.py`: builds the Mojo driver, generates or
  reuses the dataset, runs validation, runs `--runs` timing pairs, merges
  checksums/samples, computes statistics, writes JSON. Existing output files
  are protected unless `--overwrite` is explicitly passed; use `--output` for
  experiments/optimized runs so baselines are not overwritten.
- `benchmarks/scripts/validate_results.py`: structural/statistical consistency
  checks on result JSON (versions, workload uniqueness, sample counts, medians,
  IQR, throughput, speedup, correctness status).
- `benchmarks/scripts/compare_results.py`: renders Markdown tables from JSON
  (no re-timing).

## 7. Memory methodology

`benchmarks/scripts/measure_memory.py` measures process peak RSS separately
from the timing campaign:

- Each measurement runs exactly one driver child from a fresh helper process
  and reads `getrusage(RUSAGE_CHILDREN).ru_maxrss` (Linux KiB).
- Workloads run once (`reps=1`, `warmups=0`, `samples=1`) so repeated timing
  loops do not distort peak RSS.
- Empty-dataset driver baselines are measured to report incremental RSS over
  interpreter/runtime/dataset buffer overhead.
- Selected validated campaign workloads cover parse/write row-count growth
  (10k → 1m), profile shapes (long/wide/narrow), and a controlled 5,000-row
  field-length sweep (16 vs 256 chars) validated byte-for-byte within the
  script.
- Reported figures are **process peak RSS**, not allocator byte counts; they
  include runtime, dataset buffer, prepared inputs, and output. Allocations
  inside Mojo/CPython are not individually instrumented.

## 8. Optimization experiment methodology

1. Establish baseline with the unmodified implementation (`baseline.json`).
2. Measure one change at a time on the same dataset/validation gate:
   - `experiment_writer_glyphs.json`: precomputed single-codepoint glyphs and
     lineterminator glyph list to remove per-emission `String.copy()`;
   - `experiment_writer_lt_fastpath.json`: additionally skip the
     lineterminator-character scan when the terminator contains only CR/LF.
3. Run the full correctness suite after production edits before keeping them.
4. Compare per-workload per-op medians and speedups against preserved baseline;
   reject changes without meaningful benefit or with unacceptable complexity.
5. Run the final full campaign into a separate `optimized.json`; never
   overwrite `baseline.json`.

## 9. Reproducibility commands

From repository root:

```bash
# 0. Verify environment (never use system mojo 1.0.0)
.venv/bin/python libraries/csv/tests/run_tests.py

# 1. (Re)generate deterministic dataset with exact CPython 3.12.3
/usr/bin/python3.12 libraries/csv/benchmarks/scripts/generate_dataset.py \
  libraries/csv/benchmarks/datasets/workloads.bin

# 2. Full campaign (validation + 3 timing runs + JSON)
.venv/bin/python libraries/csv/benchmarks/scripts/run_benchmarks.py \
  --runs 3 --label optimized \
  --output libraries/csv/benchmarks/results/optimized.json --overwrite

# 3. Validate + render tables
/usr/bin/python3.12 libraries/csv/benchmarks/scripts/validate_results.py \
  libraries/csv/benchmarks/results/optimized.json
/usr/bin/python3.12 libraries/csv/benchmarks/scripts/compare_results.py \
  libraries/csv/benchmarks/results/optimized.json \
  --output libraries/csv/benchmarks/results/optimized_tables.md

# 4. Memory probe
.venv/bin/python libraries/csv/benchmarks/scripts/measure_memory.py \
  --output libraries/csv/benchmarks/results/memory.json --overwrite
```

To reproduce the baseline implementation, run the same campaign against the
committed pre-Phase-5 writer (git revision `70ead0a`) and write to a distinct
result path; do not overwrite existing baseline data.

## 10. Measurement limitations and fairness notes

- Shared laptop with `powersave` governor and non-zero background load;
  frequency scaling and scheduling add noise. Small differences (roughly under
  3–5%) should be treated as within measurement variability; medians over
  pooled samples are used.
- CPython's eager equivalent requires constructing `io.StringIO` (and
  `csv.reader`/`csv.writer`) per operation. This favors Mojo on very small
  workloads such as `write-simple-10`; the comparison still reflects normal
  eager use of CPython's streaming API.
- Native input preparation (`String` creation / row decoding) is excluded from
  timed regions just as CPython's dataset decoding is; timed regions measure
  the public codec operations on already-prepared inputs.
- Parse `output_bytes` is the canonical validation serialization length, not
  heap allocation; write `output_bytes` is exact UTF-8 output length.
- One operation runs at a time on one core; no parallel or file-I/O benchmark
  is included.
- The 1 GiB output guard is not exercised by allocating 1 GiB; it is validated
  by native arithmetic tests. Memory figures are process RSS, not internal
  allocation counts.
- Pixi is unavailable; no Pixi task validation is claimed. The benchmark
  drivers require the pinned Mojo compiler and exact CPython 3.12.3 oracle.
