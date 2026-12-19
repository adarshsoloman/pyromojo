# Benchmark results — `csv` v0.1.0 (Phase 5)

Primary artifacts:

- `benchmarks/results/baseline.json` — pre-optimization scalar implementation
  (writer baseline), 50 workloads × 3 runs.
- `benchmarks/results/optimized.json` — final implementation with the
  retained writer optimization, 50 workloads × 3 runs.
- `benchmarks/results/experiment_writer_glyphs.json` — experiment 1
  (glyph precompute, removes per-emission `String.copy()`), 27 write workloads.
- `benchmarks/results/experiment_writer_lt_fastpath.json` — experiment 2
  (glyph precompute + CR/LF-only lineterminator fast path), 27 write workloads.
- `benchmarks/results/memory.json` — process peak RSS measurements.
- Rendered tables: `benchmarks/results/baseline_tables.md`,
  `optimized_tables.md`, and experiment table files.

All validation streams matched CPython 3.12.3 byte-for-byte before timing:
129,076,169 bytes for the full 50-workload campaign. Full raw samples,
per-workload statistics, environment, and dialect/options are in the JSON
files.

## 1. Environment summary

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| RAM | 15,528,956 KiB (~14.81 GiB) |
| OS / kernel | Ubuntu 24.04.5 LTS; Linux `7.0.0-28-generic` x86_64 |
| Mojo | `.pixi/envs/default/bin/mojo` — **Mojo 1.2.0 (`2016d0cd`)** |
| CPython oracle | `/usr/bin/python3.12` — **Python 3.12.3** |
| Pytest driver Python | `.venv/bin/python` — 3.13.14 (orchestration only) |
| Ruff | 0.17.4 |
| CPU governor / load | `powersave`; loadavg recorded per result JSON |
| Pixi | unavailable (`pixi: not found`); no Pixi validation claimed |

Both full campaigns ran 3 independent timing runs per implementation over the
same 129.5 MB dataset. Driver wall time: baseline 78.4 s, optimized 77.5 s
(excluding validation/build overhead).

## 2. Headline comparison (final optimized implementation)

Speedup = CPython median per-operation time ÷ Mojo median per-operation time;
values >1 mean Mojo is faster.

| Operation | Workloads | Median speedup | Q1 | Q3 | Min | Max | Mojo faster | CPython faster |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `parse_csv` | 23 | **0.80×** | 0.75× | 1.03× | 0.41× | 2.22× | 6 | 17 |
| `write_csv` | 27 | **1.03×** | 0.88× | 1.14× | 0.72× | 1.93× | 15 | 12 |
| **All** | **50** | **0.90×** | — | — | **0.41×** | **2.22×** | **21** | **29** |

Baseline for comparison: overall median 0.83×, Mojo faster on 8/50 workloads
(parse 6/23 median 0.79×; write 2/27 median 0.85×). The writer optimization
moved writer median from 0.85× to 1.03× and Mojo-faster write workloads from
2/27 to 15/27; parsing code was unchanged.

There is no single aggregate speedup that represents CSV performance: Mojo is
faster on large-row-count parsing and most writing workloads at scale after
optimization, but CPython is faster on medium-size per-profile parsing and on
quote/escape-heavy writing and non-newline custom lineterminators.

## 3. Parsing performance

Local equivalent: `parse_csv` vs
`list(csv.reader(io.StringIO(text, newline=""), **kwargs))`.

### 3.1 Parsing scaling (`mixed` profile)

| Rows | Input | CPython per op | Mojo per op | CPython MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 168 B | 3.7 µs | 3.6 µs | 43.65 | 45.00 | 1.03× |
| 100 | 1.8 KiB | 25.9 µs | 30.5 µs | 67.98 | 57.72 | 0.85× |
| 1,000 | 20.1 KiB | 273.8 µs | 317.5 µs | 71.61 | 61.75 | 0.86× |
| 10,000 | 220.4 KiB | 3.02 ms | 3.39 ms | 71.16 | 63.51 | 0.89× |
| 50,000 | 1.16 MiB | 22.33 ms | 18.35 ms | 51.96 | 63.25 | **1.22×** |
| 100,000 | 2.34 MiB | 52.07 ms | 37.09 ms | 44.98 | 63.14 | **1.40×** |
| 250,000 | 6.17 MiB | 152.51 ms | 95.25 ms | 40.44 | 64.75 | **1.60×** |
| 500,000 | 12.54 MiB | 424.84 ms | 191.65 ms | 29.52 | 65.45 | **2.22×** |
| 1,000,000 | 25.30 MiB | 838.79 ms | 398.81 ms | 30.16 | 63.43 | **2.10×** |

Mojo parsing throughput stays roughly flat at **62–65 MiB/s** across medium
and large inputs (aside from per-call overhead at tiny sizes). CPython peaks
near 72 MiB/s at 1k rows and falls to ~30 MiB/s at 500k–1M rows on this host.
The crossover is between 10k and 50k rows; at 1M rows Mojo is ~2.1× faster.
The measured memory profile (§7) is consistent with CPython’s growing
per-row/per-field allocation footprint, though timing alone does not prove the
cause.

### 3.2 Parsing workload profiles (optimized)

| Workload | Rows | Input | CPython / Mojo per op | CPython / Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|
| `parse-simple` | 10,000 | 272.4 KiB | 3.08 ms / 4.08 ms | 86.27 / 65.12 | 0.75× |
| `parse-numeric` | 10,000 | 348.3 KiB | 4.09 ms / 5.60 ms | 83.25 / 60.72 | 0.73× |
| `parse-wide` (24 fields) | 2,000 | 305.6 KiB | 2.58 ms / 4.25 ms | 115.82 / 70.27 | 0.61× |
| `parse-narrow` (1 field) | 20,000 | 455.7 KiB | 5.12 ms / 5.18 ms | 86.87 / 86.00 | 0.99× |
| `parse-long` (~160/80 chars) | 2,000 | 603.3 KiB | 2.55 ms / 6.16 ms | 230.81 / 95.70 | **0.41×** |
| `parse-quoted` | 5,000 | 262.3 KiB | 2.23 ms / 2.87 ms | 114.71 / 89.35 | 0.78× |
| `parse-escaped` (`QUOTE_NONE`+escape) | 5,000 | 254.5 KiB | 2.18 ms / 2.99 ms | 113.88 / 83.10 | 0.73× |
| `parse-embedded-newline` | 4,000 | 274.7 KiB | 2.24 ms / 3.15 ms | 119.55 / 85.13 | 0.71× |
| `parse-unicode` | 8,000 | 394.1 KiB | 3.09 ms / 3.93 ms | 124.69 / 97.85 | 0.78× |
| `parse-skipinitialspace` | 5,000 | 115.0 KiB | 1.42 ms / 1.77 ms | 78.87 / 63.45 | 0.80× |
| `parse-strict` | 5,000 | 262.3 KiB | 2.24 ms / 2.89 ms | 114.19 / 88.74 | 0.78× |
| `parse-custom-delimiter` (`;`) | 5,000 | 119.0 KiB | 1.42 ms / 1.81 ms | 81.58 / 64.11 | 0.79× |
| `parse-unicode-delimiter` (`§`,`«`) | 3,000 | 113.8 KiB | 910.8 µs / 1.02 ms | 122.07 / 109.39 | 0.90× |
| `parse-field-limit` (limit 128) | 5,000 | 135.6 KiB | 1.56 ms / 2.05 ms | 84.75 / 64.60 | 0.76× |

### 3.3 Parsing observations

- CPython’s C `_csv` parser is faster for medium-size workloads with ordinary
  field counts and especially long fields (`parse-long` 0.41×) and wide rows
  (`parse-wide` 0.61×). Mojo’s per-code-point state dispatch and
  `String.append(Codepoint)` field construction dominate there.
- Narrow rows are nearly at parity (0.99×); per-row overhead is not the only
  issue — per-codepoint/per-field work matters.
- Unicode content is slower in CPython and Mojo MiB/s rises because each
  code point occupies more input bytes; per-code-point cost still dominates
  Mojo’s parser (0.78× on `parse-unicode`).
- Quoted/escaped/embedded-newline parsing incurs a measurable overhead in both
  implementations; Mojo is 0.71–0.78× on those medium profiles, but quoting
  does not exhibit catastrophic slowdown.
- Mojo wins at large row counts because its throughput remains stable while
  CPython’s drops substantially; the largest measured parse speedups are
  `parse-mixed-500000` (2.22×) and `parse-mixed-1000000` (2.10×).

## 4. Writing performance

Local equivalent: `write_csv` vs
`io.StringIO(newline="")` + `csv.writer(...).writerows(rows)` +
`getvalue()`.

### 4.1 Writing scaling (optimized, simple rows)

| Rows | Input | CPython per op | Mojo per op | CPython MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 150 B | 3.6 µs | 1.9 µs | 40.06 | 77.16 | **1.93×** |
| 100 | 1.7 KiB | 25.5 µs | 19.1 µs | 63.53 | 84.60 | **1.33×** |
| 1,000 | 17.6 KiB | 244.8 µs | 209.3 µs | 70.15 | 82.07 | **1.17×** |
| 4,000 | 73.6 KiB | 1.03 ms | 970.8 µs | 69.87 | 74.06 | **1.06×** |
| 10,000 | 185.7 KiB | 2.51 ms | 2.21 ms | 72.13 | 82.19 | **1.14×** |
| 50,000 | 971.9 KiB | 13.14 ms | 11.85 ms | 72.23 | 80.13 | **1.11×** |
| 100,000 | 1.91 MiB | 26.32 ms | 23.81 ms | 72.51 | 80.17 | **1.11×** |
| 250,000 | 4.93 MiB | 67.18 ms | 62.63 ms | 73.40 | 78.74 | **1.07×** |
| 500,000 | 9.97 MiB | 136.11 ms | 119.17 ms | 73.24 | 83.65 | **1.14×** |
| 1,000,000 | 20.04 MiB | 272.93 ms | 249.98 ms | 73.44 | 80.18 | **1.09×** |

After optimization Mojo writing is faster than CPython across the simple
scaling series: ~1.07–1.14× at 4k–1M rows, with larger gains at tiny row counts
where CPython’s per-call `StringIO`/writer setup matters most.

### 4.2 Writing profiles and options (optimized)

| Workload | Rows | Input | CPython / Mojo per op | CPython / Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|
| `write-empty-minimal` | 6,000 | 38.4 KiB | 1.01 ms / 671.7 µs | 37.17 / 55.89 | **1.50×** |
| `write-empty-all` | 6,000 | 38.4 KiB | 1.08 ms / 937.5 µs | 34.87 / 40.04 | **1.15×** |
| `write-space-skipfinal` (`QUOTE_ALL`) | 3,000 | 18.6 KiB | 546.3 µs / 464.9 µs | 33.23 / 39.05 | **1.18×** |
| `write-delimiters-minimal` | 6,000 | 115.6 KiB | 1.47 ms / 1.43 ms | 76.68 / 78.86 | **1.03×** |
| `write-unicode-minimal` | 8,000 | 316.0 KiB | 2.67 ms / 2.63 ms | 115.36 / 117.46 | **1.02×** |
| `write-simple-noquote-qnone-esc` | 4,000 | 73.6 KiB | 1.03 ms / 970.8 µs | 69.87 / 74.06 | **1.06×** |
| `write-unicode-controls` | 3,000 | 115.8 KiB | 1.00 ms / 1.10 ms | 112.81 / 102.38 | 0.91× |
| `write-tricky-minimal` | 4,000 | 230.9 KiB | 2.61 ms / 2.95 ms | 86.53 / 76.39 | 0.88× |
| `write-tricky-all` | 4,000 | 230.9 KiB | 2.62 ms / 3.14 ms | 86.00 / 71.91 | 0.84× |
| `write-tricky-dqfalse-esc` | 4,000 | 230.9 KiB | 2.69 ms / 3.00 ms | 83.90 / 75.22 | 0.90× |
| `write-tricky-qnone-esc` | 4,000 | 230.9 KiB | 2.67 ms / 2.92 ms | 84.51 / 77.13 | 0.91× |
| `write-tricky-noquote-qnone-esc` | 4,000 | 230.9 KiB | 2.62 ms / 2.85 ms | 86.03 / 79.07 | 0.92× |
| `write-escaped-qnone-esc` | 4,000 | 167.5 KiB | 1.91 ms / 2.12 ms | 85.72 / 77.25 | 0.90× |
| `write-quotes-minimal` | 6,000 | 178.4 KiB | 1.99 ms / 2.55 ms | 87.63 / 68.23 | 0.78× |
| `write-newlines-minimal` | 3,000 | 125.7 KiB | 1.36 ms / 1.60 ms | 90.17 / 76.59 | 0.85× |
| `write-wide-minimal` | 2,000 | 434.0 KiB | 4.40 ms / 5.18 ms | 96.35 / 81.82 | 0.85× |
| `write-tricky-lf` | 3,000 | 171.7 KiB | 1.71 ms / 2.20 ms | 97.96 / 76.12 | 0.78× |
| `write-tricky-multi-lt` (`XYZ`) | 3,000 | 171.7 KiB | 2.00 ms / 2.77 ms | 83.70 / 60.59 | 0.72× |

### 4.3 Writing observations

- Optimization flipped most simple/empty/space/unicode workloads to Mojo
  faster (15/27 total). Empty-field and sparse-row writing benefit most
  (1.15–1.50×) because per-field/per-delimiter overhead was reduced.
- Quote-heavy (`write-quotes-minimal` 0.78×) and mixed tricky fields remain
  slower in Mojo; the writer still performs two field scans (validation/quote
  decision then emission) and per-codepoint UTF-8 accounting.
- Non-newline custom lineterminators (`write-tricky-lf` 0.78×,
  `write-tricky-multi-lt` 0.72×) still require a per-character lineterminator
  membership scan in `_is_special`; the newline-only fast path does not cover
  them.
- Escaping (`QUOTE_NONE`, `doublequote=False`) and multi-feature tricky rows
  are 0.84–0.92×, substantially improved from baseline 0.68–0.77×.

## 5. CPython comparison and speedup distribution (final optimized)

- **All workloads:** median 0.90×; Mojo faster on 21/50, CPython faster on
  29/50; range 0.41×–2.22×. No equal medians.
- **Parse (23):** median 0.80×; faster 6/23 (10-row tiny and 50k–1M mixed
  scaling); slower 17/23 (most medium profiles). Q1 0.75×, Q3 1.03×.
- **Write (27):** median 1.03×; faster 15/27; slower 12/27. Q1 0.88×,
  Q3 1.14×.
- **Largest Mojo wins:** `parse-mixed-500000` 2.22×, `parse-mixed-1000000`
  2.10×, `write-simple-10` 1.93×, `parse-mixed-250000` 1.60×,
  `write-empty-minimal` 1.50×.
- **Largest CPython wins:** `parse-long` 0.41×, `parse-wide` 0.61×,
  `parse-embedded-newline` 0.71×, `write-tricky-multi-lt` 0.72×,
  `parse-numeric` 0.73×, `parse-escaped` 0.73×.

## 6. Bottleneck analysis

Evidence-backed observations (measured plus code inspection):

1. **Parser per-code-point work / field building** — Mojo parser throughput is
   roughly flat (~62–65 MiB/s on mixed) while CPython C parser reaches
   86–231 MiB/s on medium profiles. Code inspection identifies
   `text.codepoints()` iteration, per-code-point state dispatch helper calls,
   and `String.append(Codepoint)` as the dominant work; `parse-long` (0.41×)
   and `parse-wide` (0.61×) show sensitivity to field length/count. No
   SIMD/unsafe byte-level rewrite was attempted; that would be a broad,
   higher-risk change outside Phase 5’s incremental optimization boundary.
2. **CPython large-row allocation/scaling cost** — CPython parse throughput
   falls from ~72 MiB/s (1k rows) to ~30 MiB/s (500k–1M rows), while Mojo stays
   ~63–65 MiB/s. Measured peak RSS at 1M rows is 511.7 MiB CPython vs
   183.8 MiB Mojo (parse) and 358.3 MiB vs 216.2 MiB (write), supporting the
   allocation-pressure explanation; timing alone cannot prove the exact cause.
3. **Writer per-emission copies and redundant lineterminator scanning** —
   Phase 4 identified `String.copy()` per delimiter/quote/escape/terminator
   emission and `_is_special` scanning `lineterminator` per field character
   even when it is only CR/LF. Experiments confirmed both costs are material
   and removable safely (below).
4. **Writer remaining double scan and quote/escape paths** — After
   optimization, quote-heavy/tricky/custom-lineterminator writes remain
   0.72–0.92×. `_field_quoted` and `_emit_field` still scan each field twice
   and `_is_special` checks multiple conditions per code point; custom
   lineterminators still invoke `_contains_codepoint`. Further optimization
   would require deeper writer restructuring for modest remaining gains and
   was not applied.
5. **Small-input wrapper overhead** — On tiny workloads (e.g. 10 rows), Mojo
   avoids CPython’s `StringIO`/`csv.reader`/`csv.writer` construction per call,
   producing 1.03× parse / 1.93× write advantages; this is partly an API-level
   eager-vs-wrapper difference, documented in methodology.

## 7. Memory analysis

Measured process peak RSS (`getrusage(RUSAGE_CHILDREN)` in fresh helper child,
run-once workload, KiB). Baselines on an empty dataset: Mojo 18,956 KiB,
CPython 19,184 KiB. Incremental RSS = peak − per-implementation baseline.

| Workload | Rows | Input | Output | Mojo peak / Δ | CPython peak / Δ |
|---|---:|---:|---:|---:|---:|
| `parse-mixed-10000` | 10,000 | 220.4 KiB | 334.4 KiB | 19,284 / +328 KiB | 18,960 / −224 KiB |
| `parse-mixed-100000` | 100,000 | 2.34 MiB | 3.46 MiB | 31,160 / +11.9 MiB | 62,016 / +41.8 MiB |
| `parse-mixed-500000` | 500,000 | 12.54 MiB | 18.11 MiB | 99,404 / +78.6 MiB | 259,712 / +234.9 MiB |
| `parse-mixed-1000000` | 1,000,000 | 25.30 MiB | 36.43 MiB | **183,756 / +161.0 MiB** | **511,716 / +481.0 MiB** |
| `write-simple-10000` | 10,000 | 185.7 KiB | 224.8 KiB | 19,292 / +328 KiB | 19,296 / +112 KiB |
| `write-simple-100000` | 100,000 | 1.91 MiB | 2.29 MiB | 33,520 / +14.2 MiB | 48,544 / +28.7 MiB |
| `write-simple-500000` | 500,000 | 9.97 MiB | 11.87 MiB | 114,592 / +93.4 MiB | 185,692 / +162.6 MiB |
| `write-simple-1000000` | 1,000,000 | 20.04 MiB | 23.85 MiB | **216,224 / +192.6 MiB** | **358,260 / +331.1 MiB** |
| `parse-long` | 2,000 | 603.3 KiB | 620.9 KiB | 19,000 / +44 KiB | 19,132 / −52 KiB |
| `parse-wide` | 2,000 | 305.6 KiB | 452.1 KiB | 19,012 / +56 KiB | 19,188 / +4 KiB |
| `parse-narrow` | 20,000 | 455.7 KiB | 572.9 KiB | 19,144 / +188 KiB | 20,068 / +884 KiB |
| `write-wide-minimal` | 2,000 | 434.0 KiB | 482.8 KiB | 18,884 / −72 KiB | 19,560 / +376 KiB |

Controlled field-size sweep (5,000 single-field rows, exact validation gate):

| Workload | Field chars | Input | Output | Mojo peak / Δ | CPython peak / Δ |
|---|---:|---:|---:|---:|---:|
| `memory-parse-field-16` | 16 | 87.9 KiB | 117.2 KiB | 18,812 / −144 KiB | 18,976 / −208 KiB |
| `memory-parse-field-256` | 256 | 1.23 MiB | 1.26 MiB | 19,292 / +336 KiB | 24,144 / +4.96 MiB |
| `memory-write-field-16` | 16 | 78.1 KiB | 87.9 KiB | 19,184 / +228 KiB | 19,096 / −88 KiB |
| `memory-write-field-256` | 256 | 1.22 MiB | 1.23 MiB | 18,836 / −120 KiB | 20,168 / +0.98 MiB |

Observations:

- At 1M rows Mojo uses ~2.8× less peak RSS than CPython for parsing and ~1.7×
  less for writing (input rows plus output). Growth is roughly linear with row
  count in both, with CPython’s slope much steeper for parsed nested lists.
- Field-size sweep: large single fields add measurable RSS for CPython
  (especially parse: ~5 MiB incremental vs near-noise for Mojo); results below
  ~1 MiB are close to process baseline noise (±~200 KiB).
- These are process high-water marks including runtime/dataset/input/output;
  they are not allocator byte counts. No 1 GiB allocation was performed.

## 8. Optimization experiments (baseline → final)

Implementation edits in `libraries/csv/mojo/mojo_csv/writer.mojo`:

1. **Glyph precompute (experiment 1).** Replaced stored delimiter/quote/escape
   `String` fields and per-emission `.copy()` calls with precomputed
   `Codepoint` glyphs; precomputed the lineterminator glyph list. Removed
   `_emit_text`. Public API, ownership, output accounting, and semantics
   unchanged.
2. **Newline-only lineterminator fast path (experiment 2).** Recorded at
   construction whether every lineterminator code point is CR or LF; when true,
   `_is_special` returns false after the existing CR/LF/control checks instead
   of scanning the lineterminator string for every field code point. Empty and
   CR/LF-only terminators (including the default `\r\n`) use the fast path;
   custom terminators retain the original scan.

All 24 native tests, 23 Python tests, 874 golden cases/drift check, randomized,
metamorphic, adversarial, and benchmark validation gates passed after each
retained change. No production compatibility change occurred.

### 8.1 Experiment results (27 write workloads, 3 runs each)

| State | Write median speedup | Mojo faster | Median Mojo per-op | Median CPython per-op |
|---|---:|---:|---:|---:|
| Baseline | 0.849× | 2/27 | 2,870.6 µs | 1,988.4 µs |
| Glyph precompute | 0.893× | 5/27 | 2,738.6 µs | 1,990.7 µs |
| Glyph + newline fast path | 1.023× | 14/27 | 2,550.0 µs | 2,000.4 µs |
| Final full run (`optimized.json`) | 1.028× | 15/27 | 2,553.1 µs | 2,003.0 µs |

- Experiment 1 (glyph): median Mojo per-op gain **1.05×** over baseline
  (up to 1.23× on empty/delimiter-heavy workloads); CPython median unchanged.
- Experiment 2 (newline fast path): additional median Mojo gain **1.13×**
  over experiment 1 (up to 1.33× on simple rows); CPython unchanged.
- Combined Mojo writer median gain vs baseline: **1.21×**; write median
  speedup vs CPython improved from 0.849× to 1.028×.

### 8.2 Selected before/after (per-op ms; speedup CPython/Mojo)

| Workload | Baseline Py / Mojo | Optimized Py / Mojo | Baseline → Optimized speedup | Mojo gain |
|---|---|---|---|---:|
| `write-simple-10` | 3.5 / 2.3 µs | 3.6 / 1.9 µs | 1.51× → 1.93× | 1.26× |
| `write-simple-1000` | 243.0 / 264.7 µs | 244.8 / 209.3 µs | 0.92× → 1.17× | 1.26× |
| `write-simple-10000` | 2.50 / 2.84 ms | 2.51 / 2.21 ms | 0.88× → 1.14× | 1.28× |
| `write-simple-100000` | 25.97 / 29.15 ms | 26.33 / 23.81 ms | 0.89× → 1.11× | 1.22× |
| `write-simple-1000000` | 269.6 / 307.8 ms | 272.9 / 250.0 ms | 0.88× → 1.09× | 1.23× |
| `write-empty-minimal` | 1.01 / 0.815 ms | 1.01 / 0.672 ms | 1.24× → 1.50× | 1.21× |
| `write-empty-all` | 1.07 / 1.23 ms | 1.08 / 0.938 ms | 0.87× → 1.15× | 1.32× |
| `write-space-skipfinal` | 548 / 620 µs | 546 / 465 µs | 0.88× → 1.18× | 1.33× |
| `write-tricky-minimal` | 2.62 / 3.49 ms | 2.61 / 2.95 ms | 0.75× → 0.88× | 1.18× |
| `write-tricky-all` | 2.62 / 3.72 ms | 2.62 / 3.14 ms | 0.71× → 0.84× | 1.19× |
| `write-quotes-minimal` | 1.99 / 2.90 ms | 1.99 / 2.55 ms | 0.69× → 0.78× | 1.14× |
| `write-unicode-controls` | 1.00 / 1.40 ms | 1.00 / 1.10 ms | 0.71× → 0.91× | 1.27× |
| `write-tricky-multi-lt` | 1.94 / 2.87 ms | 2.00 / 2.77 ms | 0.68× → 0.72× | 1.04× |

A parse-side optimization was not applied: parse code was unchanged and the
baseline/optimized full campaigns showed parse median 0.787× vs 0.805×, within
observed run-to-run noise (~2% shift on matching workloads). Large parser
speedups at 50k+ rows come from baseline behavior, not an optimization.

## 9. Statistical limitations and caveats

- Pooled medians across 3 runs are primary; CV medians were ~5.4% CPython and
  ~1.2% Mojo for parse, ~1.3% CPython and ~0.7% Mojo for write in baseline,
  with individual max CVs up to 16% (CPython parse) and 32% (Mojo write).
  Shared laptop with `powersave` governor and non-zero background load; small
  differences under ~3–5% are not treated as reliable.
- Baseline and optimized full campaigns ran in separate wall-clock windows;
  CPython writer median was stable (1,988 → 2,003 µs/op, ~0.7%), while parse
  median shifted ~2% despite unchanged parse code, confirming noise scale.
- The writer optimization gain (~21% median Mojo per-op over baseline,
  corroborated across 27 workloads and 3 runs) is far above this noise floor.
- Baseline `write` speedup was 0.85×; optimized 1.03×. Do not interpret the
  0.90× overall median as a universal ratio: performance depends strongly on
  row count, field shape, quoting/escaping, and lineterminator.

## 10. Assessment

- **Mojo parsing** is competitive on narrow/small workloads and clearly faster
  at large row counts (up to 2.22×), with substantially lower peak memory; it
  is slower on medium-size per-profile parsing (0.41–0.99×), especially long
  and wide fields.
- **Mojo writing** after the evidence-based optimization is faster than CPython
  across simple scaling (1.07–1.14× at scale) and on 15/27 workloads overall
  (median 1.03×), while quote/escape-heavy tricky workloads and custom
  non-newline lineterminators remain slower (0.72–0.92×).
- The retained optimization is small, ownership-safe, preserves exact output
  and checked accounting, and passes all compatibility tests.
