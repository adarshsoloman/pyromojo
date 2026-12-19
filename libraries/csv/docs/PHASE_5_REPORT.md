# Phase 5 report — `csv` v0.1.0 performance benchmarking & analysis

## 1. Benchmark environment

| Item | Verified value |
|---|---|
| Repository HEAD | `70ead0a` (`feat(csv): implement and validate native Mojo CSV v0.1.0 (phases 2-4)`) |
| Mojo | `.pixi/envs/default/bin/mojo` — **Mojo 1.2.0 (2016d0cd)** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` — **Python 3.12.3** |
| Orchestration driver | `.venv/bin/python` — Python 3.13.14 (never oracle/timing baseline) |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic`, x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H with Radeon Graphics, 16 logical CPUs; 15,528,956 KiB RAM |
| CPU governor / load | `powersave`; non-zero host load average recorded in result metadata |
| Pixi | unavailable (`pixi: not found`); no Pixi validation claimed |

Baseline correctness was re-verified before benchmarking: 24 native Mojo
tests, 23 Python tests, 874 golden cases with clean drift check.

## 2. Benchmark architecture

Created under `libraries/csv/benchmarks/`:

- `mojo/benchmark_csv.mojo`: native validation/self-timing driver
  (`perf_counter_ns`), reads the shared binary dataset from stdin, chooses
  validate or timing mode, prepares inputs outside timed regions.
- `python/benchmark_csv.py`: exact CPython 3.12.3 driver; refuses other Python
  versions; same dataset, sampling, validation/timing protocol.
- `scripts/workloads.py`: deterministic workload definitions, binary dataset
  codec, sampling profiles, fixed seeds.
- `scripts/generate_dataset.py`: exact CPython 3.12.3 dataset generator.
- `scripts/run_benchmarks.py`: builds Mojo driver, generates/reuses dataset,
  runs exact validation gate, runs timing runs, merges samples/checksums,
  computes statistics, writes JSON; protects existing result files unless
  `--overwrite`.
- `scripts/validate_results.py`: structural/statistical result validation.
- `scripts/compare_results.py`: JSON → Markdown tables.
- `scripts/measure_memory.py`: fresh-process peak RSS measurements.

Correctness gate: both drivers serialize canonical outputs for all workloads;
the orchestrator compares validation streams **byte-for-byte** before timing.
Full campaign validation stream: **129,076,169 bytes exact match** across 50
workloads. Timing-mode parse structural guard checksums matched between
implementations; write checksums stable per implementation across runs (exact
bytes certified by validation).

Methodology details: `docs/BENCHMARK_METHODOLOGY.md`.

## 3. Dataset descriptions

- 50 deterministic workloads (23 parse, 27 write); 129,535,095-byte generated
  dataset (`datasets/workloads.bin`, gitignored; definitions in
  `scripts/workloads.py`).
- Seeds: `0x5C510001` parse scaling, `0x5C510002` parse profiles/options,
  `0x5C520001` write scaling, `0x5C520002` write profiles/options.
- Parse scaling: mixed realistic profile at 10, 100, 1,000, 10,000, 50,000,
  100,000, 250,000, 500,000, 1,000,000 rows.
- Parse profiles/options: simple, numeric, wide (24 fields), narrow (1 field),
  long fields, quoted, escaped `QUOTE_NONE`, embedded newline, Unicode,
  `skipinitialspace`, strict, custom delimiter, Unicode delimiter/quotechar,
  field-size-limit 128.
- Write scaling: simple 3-field rows at 10 through 1,000,000 rows.
- Write profiles/options: delimiters, quotes, newlines/CRLF, Unicode, empty
  fields, wide rows, tricky mixed fields across minimal/all/doublequote-false/
  `QUOTE_NONE`/no-quotechar, escaped `QUOTE_NONE`, LF/multi-character
  lineterminators, space delimiter + `skipinitialspace`, Unicode controls.
- Sampling: per-workload reps/warmups/samples based on row count; 3 independent
  driver runs pooled (typically 21 samples; 9 for 500k/1m rows).

## 4. Parsing results

Final optimized campaign (parse code unchanged from baseline):

| Workload group | Result |
|---|---|
| Parse overall | Median speedup **0.80×**; Mojo faster 6/23, CPython faster 17/23 |
| Mixed scaling 10 → 10k rows | 1.03× at 10 rows, 0.85–0.89× at 100–10k rows; Mojo ~46–64 MiB/s |
| Mixed scaling 50k → 1M rows | **1.22×–2.22× faster**; Mojo ~63–65 MiB/s stable vs CPython falling 52 → 30 MiB/s |
| 1M rows (`parse-mixed-1000000`) | CPython 838.8 ms vs Mojo 398.8 ms (**2.10×**); memory 511.7 vs 183.8 MiB peak RSS |
| Medium profiles | CPython faster: `parse-simple` 0.75×, `parse-numeric` 0.73×, `parse-wide` 0.61×, `parse-long` 0.41×, `parse-quoted` 0.78×, `parse-escaped` 0.73×, `parse-embedded-newline` 0.71×, `parse-unicode` 0.78×; `parse-narrow` 0.99× |

Mojo parser throughput is roughly constant in MiB/s once input is large, but
medium-profile CPython C parser throughput is much higher for short/medium
workloads. At large row counts CPython slows and uses much more memory, while
Mojo remains steady.

## 5. Writing results

Final optimized campaign:

| Workload group | Result |
|---|---|
| Write overall | Median speedup **1.03×**; Mojo faster 15/27, CPython faster 12/27 |
| Simple scaling 10 → 1M rows | **1.06×–1.93× faster** at every size; ~1.07–1.14× at 4k–1M rows; Mojo ~74–84 MiB/s vs CPython ~70–73 MiB/s |
| Empty-field workloads | `write-empty-minimal` 1.50×, `write-empty-all` 1.15× |
| Space/`skipinitialspace` | `write-space-skipfinal` 1.18× |
| Delimiters / UTF-8 | `write-delimiters-minimal` 1.03×, `write-unicode-minimal` 1.02× |
| Quote/escape-heavy | `write-tricky-minimal` 0.88×, `write-tricky-all` 0.84×, `write-quotes-minimal` 0.78×, `write-tricky-dqfalse-esc` 0.90×, `write-tricky-qnone-esc` 0.91× |
| Custom lineterminators | LF `write-tricky-lf` 0.78×; multi-character `XYZ` `write-tricky-multi-lt` 0.72× |
| Unicode controls | `write-unicode-controls` 0.91×; wide rows `write-wide-minimal` 0.85× |

## 6. Scaling analysis

- **Parsing:** Mojo throughput stable ~62–65 MiB/s from 1k to 1M rows;
  CPython peaks ~72 MiB/s at 1k and declines to ~30 MiB/s at 500k–1M rows.
  Crossover between 10k and 50k rows; Mojo faster from 50k rows upward (up to
  2.22× at 500k). Both implementations scale linearly with input bytes
  (per-op time grows with rows); CPython’s per-byte cost increases at large
  row counts. No unexpected superlinear time behavior observed.
- **Writing:** after optimization Mojo throughput ~74–84 MiB/s across
  4k–1M rows, CPython ~69–74 MiB/s; per-op time scales linearly with rows.
  Small inputs (<1k rows) show larger Mojo speedups due to lower per-call
  wrapper/construction overhead (CPython `StringIO` + writer per operation).
- **Field size/count:** long-field and wide-row parsing are Mojo’s weakest
  parse cases (0.41× / 0.61×), consistent with per-code-point/per-field scalar
  state-machine and field-append costs. Wide-row writing is 0.85×.

## 7. Memory analysis

Process peak RSS (`ru_maxrss`, KiB) from fresh helper child per measurement;
baselines on empty dataset: Mojo 18,956 KiB, CPython 19,184 KiB.

| Workload | Input | Output | Mojo peak / Δ | CPython peak / Δ |
|---|---:|---:|---:|---:|
| `parse-mixed-1000000` | 25.30 MiB | 36.43 MiB | 183,756 / +161.0 MiB | 511,716 / +481.0 MiB |
| `parse-mixed-500000` | 12.54 MiB | 18.11 MiB | 99,404 / +78.6 MiB | 259,712 / +234.9 MiB |
| `parse-mixed-100000` | 2.34 MiB | 3.46 MiB | 31,160 / +11.9 MiB | 62,016 / +41.8 MiB |
| `write-simple-1000000` | 20.04 MiB | 23.85 MiB | 216,224 / +192.6 MiB | 358,260 / +331.1 MiB |
| `write-simple-500000` | 9.97 MiB | 11.87 MiB | 114,592 / +93.4 MiB | 185,692 / +162.6 MiB |
| `write-simple-100000` | 1.91 MiB | 2.29 MiB | 33,520 / +14.2 MiB | 48,544 / +28.7 MiB |
| Field sweep parse 256 chars × 5000 | 1.23 MiB | 1.26 MiB | 19,292 / +336 KiB | 24,144 / +4.96 MiB |
| Field sweep write 256 chars × 5000 | 1.22 MiB | 1.23 MiB | 18,836 / −120 KiB | 20,168 / +0.98 MiB |

Key observations: Mojo peak RSS at 1M rows is ~2.8× lower than CPython for
parsing and ~1.7× lower for writing, consistent with CPython’s declining
large-row parse throughput. Controlled field sweep adds measurable RSS for
CPython parse but only near-noise for Mojo; below ~1 MiB process baseline
noise (±~200 KiB) dominates. These are process high-water marks including
runtime, dataset buffer, prepared inputs, and output—not allocator counts.

## 8. CPython comparisons

Speedup = CPython median per-op ÷ Mojo median per-op (>1 = Mojo faster).
Final optimized results:

- **All 50:** median 0.90×; Q1/Q3 by op below; Mojo faster 21/50, CPython
  faster 29/50; range 0.41×–2.22×.
- **Parse 23:** median 0.80×; Mojo faster 6/23, CPython faster 17/23;
  min 0.41×, max 2.22×; Q1 0.75×, Q3 1.03×.
- **Write 27:** median 1.03×; Mojo faster 15/27, CPython faster 12/27;
  min 0.72×, max 1.93×; Q1 0.88×, Q3 1.14×.
- Baseline overall: median 0.83×, Mojo faster 8/50 (parse 6/23 median 0.79×;
  write 2/27 median 0.85×).

## 9. Workloads where Mojo is faster

- Large-row-count parsing: `parse-mixed-500000` 2.22×, `parse-mixed-1000000`
  2.10×, `parse-mixed-250000` 1.60×, `parse-mixed-100000` 1.40×,
  `parse-mixed-50000` 1.22×; tiny `parse-mixed-10` 1.03×.
- Writing after optimization: simple scaling at all sizes (1.06×–1.93×),
  `write-empty-minimal` 1.50×, `write-empty-all` 1.15×,
  `write-space-skipfinal` 1.18×, `write-delimiters-minimal` 1.03×,
  `write-unicode-minimal` 1.02×, `write-simple-noquote-qnone-esc` 1.06×.

## 10. Workloads where Mojo is slower

- Parsing medium profiles: `parse-long` 0.41×, `parse-wide` 0.61×,
  `parse-embedded-newline` 0.71×, `parse-numeric` 0.73×, `parse-escaped` 0.73×,
  `parse-simple` 0.75×, `parse-field-limit` 0.76×, `parse-quoted` 0.78×,
  `parse-strict` 0.78×, `parse-unicode` 0.78×, `parse-custom-delimiter` 0.79×,
  `parse-skipinitialspace` 0.80×, `parse-mixed` 100–10k rows 0.85–0.89×,
  `parse-unicode-delimiter` 0.90×, `parse-narrow` 0.99×.
- Writing quote/escape/custom-terminator-heavy profiles: `write-tricky-multi-lt`
  0.72×, `write-tricky-lf` 0.78×, `write-quotes-minimal` 0.78×,
  `write-tricky-all` 0.84×, `write-wide-minimal` 0.85×,
  `write-newlines-minimal` 0.85×, `write-tricky-minimal` 0.88×,
  `write-tricky-dqfalse-esc` 0.90×, `write-escaped-qnone-esc` 0.90×,
  `write-unicode-controls` 0.91×, `write-tricky-qnone-esc` 0.91×,
  `write-tricky-noquote-qnone-esc` 0.92×.

## 11. Bottleneck findings

Measured/code-supported:

1. **Parser scalar per-code-point/field work:** codepoint iteration, state
   dispatch, and `String.append(Codepoint)` dominate; long/wide fields show
   the largest CPython advantage. Throughput ~63–65 MiB/s vs CPython
   86–231 MiB/s on medium profiles. Not optimized in Phase 5; further gains
   would require broader parser restructuring/fast paths and are deferred.
2. **CPython large-row memory/allocation pressure:** CPython parse throughput
   degrades at 50k+ rows while Mojo stays flat; peak RSS is 2.8× lower in Mojo
   at 1M rows, supporting allocation-pressure explanation.
3. **Writer per-emission copies and lineterminator scans (fixed):**
   `String.copy()` for delimiter/quote/escape/lineterminator emission and
   per-character `_contains_codepoint(lineterminator, ...)` scans even for
   CR/LF-only terminators were material and removed.
4. **Remaining writer double field scan + quote/escape checking:** after
   optimization, quote/escape-heavy and custom-terminator workloads remain
   0.72–0.92×; eliminating double scans would require larger refactor and was
   not justified relative to complexity in Phase 5.
5. **Tiny-input wrapper overhead:** CPython creates `StringIO` and
   reader/writer per eager operation, benefiting Mojo on tiny rows; documented
   API difference.

## 12. Optimizations attempted

1. **Precomputed glyphs** (`experiment_writer_glyphs.json`):
   - Replaced `delimiter_text`/`quote_text`/`escape_text` fields and
     per-emission `.copy()` with `Codepoint` glyph fields; precomputed
     lineterminator glyph list; removed `_emit_text`.
   - Median Mojo per-op gain vs baseline: **1.05×** (up to 1.23× on
     delimiter/empty-heavy); CPython unchanged; all tests/validation passed.
2. **CR/LF-only lineterminator fast path** (`experiment_writer_lt_fastpath.json`):
   - Added `lineterminator_is_newline_only`; `_is_special` skips
     `_contains_codepoint` when all terminator codepoints are CR/LF (already
     checked as specials). Custom terminators unchanged.
   - Additional median Mojo gain over experiment 1: **1.13×** (up to 1.33×
     extra on delimiter/empty profiles); CPython unchanged; all tests passed.
3. **Parser optimization:** none attempted; parser code unchanged. Parse
   baseline vs optimized median shift (0.787× → 0.805×) is run noise, not a
   change.

Both writer changes were retained; they preserve public API, ownership,
checked accounting, and exact CPython compatibility.

## 13. Before/after performance results

27 write workloads, 3 runs each:

| State | Write median speedup | Mojo faster | Median Mojo per-op | Median CPython per-op |
|---|---:|---:|---:|---:|
| Baseline | 0.849× | 2/27 | 2,870.6 µs | 1,988.4 µs |
| + glyph precompute | 0.893× | 5/27 | 2,738.6 µs | 1,990.7 µs |
| + newline fast path | 1.023× | 14/27 | 2,550.0 µs | 2,000.4 µs |
| Final full optimized | **1.028×** | **15/27** | **2,553.1 µs** | 2,003.0 µs |

Combined Mojo writer gain vs baseline: **1.21× median per-op**; selected
workloads: `write-simple-1000000` 307.8 → 250.0 ms (1.23× gain, speedup
0.88× → 1.09×), `write-empty-minimal` 0.815 → 0.672 ms (1.21× gain,
1.24× → 1.50×), `write-space-skipfinal` 620 → 465 µs (1.33× gain,
0.88× → 1.18×), `write-quotes-minimal` 2.90 → 2.55 ms (1.14× gain,
0.69× → 0.78×), `write-unicode-controls` 1.40 → 1.10 ms (1.27× gain,
0.71× → 0.91×). Full selected table in `BENCHMARK_RESULTS.md` §8.2.

## 14. Correctness validation

After the production writer optimization, full correctness was re-run
successfully:

- Benchmark validation gate: **50/50 workloads exact byte match vs CPython
  3.12.3** (129,076,169-byte stream); experiment subsets 27/27 exact
  (51,582,084 bytes).
- Golden corpus drift check: **874 cases, drift check clean** (corpus
  unchanged).
- Native Mojo tests: **24 passed** (5 executables).
- Python tests: **23 passed** (6 smoke + 17 Phase 3 differential/randomized/
  metamorphic/adversarial; includes 4,654 differential requests baseline
  suites with zero mismatches).
- Ruff check/format, Python compileall, Markdown local links, whitespace, and
  `git diff --check`: run in final validation (see §15 commands/results).
- Pixi unavailable; no Pixi validation claimed.

## 15. Final validation commands and results

```text
.venv/bin/python libraries/csv/tests/run_tests.py
  -> 24 native Mojo tests passed
  -> 874 cases, drift check clean
  -> 23 Python tests passed
  -> csv: all tests passed

/usr/bin/python3.12 libraries/csv/benchmarks/scripts/validate_results.py \
  libraries/csv/benchmarks/results/optimized.json
  -> valid: optimized.json (50 workloads, 3 runs)
  (also valid for baseline and both experiment files)

.venv/bin/ruff check libraries shared scripts
  -> All checks passed!
.venv/bin/ruff format --check libraries shared scripts
  -> 370 files already formatted (count from final run)

.venv/bin/python -m compileall -q libraries/csv/tests
  -> exit 0

Markdown local-link validation -> 54 local links checked in 24 files, 0 broken
Whitespace validation -> clean
git --no-pager diff --check -> clean
```

## 16. Benchmark files created

- `libraries/csv/benchmarks/README.md`
- `libraries/csv/benchmarks/datasets/.gitignore`
- `libraries/csv/benchmarks/datasets/README.md`
- `libraries/csv/benchmarks/mojo/benchmark_csv.mojo`
- `libraries/csv/benchmarks/python/benchmark_csv.py`
- `libraries/csv/benchmarks/scripts/workloads.py`
- `libraries/csv/benchmarks/scripts/generate_dataset.py`
- `libraries/csv/benchmarks/scripts/run_benchmarks.py`
- `libraries/csv/benchmarks/scripts/validate_results.py`
- `libraries/csv/benchmarks/scripts/compare_results.py`
- `libraries/csv/benchmarks/scripts/measure_memory.py`
- `libraries/csv/benchmarks/results/README.md`
- `libraries/csv/benchmarks/results/baseline.json`
- `libraries/csv/benchmarks/results/baseline_tables.md`
- `libraries/csv/benchmarks/results/experiment_writer_glyphs.json`
- `libraries/csv/benchmarks/results/experiment_writer_glyphs_tables.md`
- `libraries/csv/benchmarks/results/experiment_writer_lt_fastpath.json`
- `libraries/csv/benchmarks/results/experiment_writer_lt_fastpath_tables.md`
- `libraries/csv/benchmarks/results/optimized.json`
- `libraries/csv/benchmarks/results/optimized_tables.md`
- `libraries/csv/benchmarks/results/memory.json`

Generated but gitignored: `libraries/csv/benchmarks/datasets/workloads.bin`
(129,535,095 bytes; regenerated deterministically by exact CPython 3.12.3).

## 17. Documentation created and production files modified

Documentation created:

- `libraries/csv/docs/BENCHMARK_METHODOLOGY.md`
- `libraries/csv/docs/BENCHMARK_RESULTS.md`
- `libraries/csv/docs/PHASE_5_REPORT.md`

Documentation updated:

- `libraries/csv/README.md` (status and benchmark/review document links)
- `libraries/csv/docs/ARCHITECTURE.md` (writer glyph/lineterminator
  precomputation note)

Production file modified:

- `libraries/csv/mojo/mojo_csv/writer.mojo` — precomputed delimiter/quote/
  escape glyphs and lineterminator glyph list; removed per-emission
  `String.copy()` and unused `_emit_text`; added CR/LF-only lineterminator
  fast path in `_is_special`. No public API, error, ownership, or accounting
  semantics changed.

No other production files were modified.

## 18. Git working-tree status

Final working tree contains the Phase 5 additions/edits (uncommitted; no
commit/push/tag/publication performed):

```text
 M libraries/csv/README.md
 M libraries/csv/docs/ARCHITECTURE.md
 M libraries/csv/mojo/mojo_csv/writer.mojo
?? libraries/csv/benchmarks/
?? libraries/csv/docs/BENCHMARK_METHODOLOGY.md
?? libraries/csv/docs/BENCHMARK_RESULTS.md
?? libraries/csv/docs/PHASE_5_REPORT.md
```

(`libraries/csv/benchmarks/datasets/workloads.bin` is ignored and not shown;
temporary/cache files were cleaned.)

## 19. Remaining performance limitations

- Shared laptop, `powersave` governor, background load: small differences
  under ~3–5% should not be treated as reliable; baseline/optimized parse
  median shifted ~2% without parse code changes.
- CPython equivalent includes per-operation `StringIO` and reader/writer
  construction; favored Mojo on tiny inputs.
- Parse performance remains slower on medium profiles (0.41–0.99×); parser
  restructuring/SIMD was not attempted and is deferred if ever justified.
- Writer quote/escape-heavy and custom non-newline lineterminator workloads
  remain slower (0.72–0.92×); remaining double field scan/custom scan is
  documented.
- Process RSS measured, not internal allocation counts; 1 GiB guard tested by
  arithmetic, not real allocation.
- Result JSON/experiment records are uncommitted Phase 5 artifacts until
  approval; Pixi/root integration unavailable.

**PHASE 5 COMPLETE — READY FOR PHASE 6**
