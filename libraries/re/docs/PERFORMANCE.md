# `mojo_re` v0.1.0 — Performance Report

This document records the Phase 5 performance measurements for the native Mojo
regex engine (`libraries/re/mojo/mojo_re/`) compared with CPython 3.12.3 `re`.
It reports what was measured, how it was measured, what the results support,
and where the engine is currently slow. It does not claim universal speedups
or ReDoS immunity.

- Benchmark harness: [`../benchmarks/README.md`](../benchmarks/README.md)
- Final rendered tables: [`../benchmarks/results/optimized_tables.md`](../benchmarks/results/optimized_tables.md)
- Pre-optimization tables: [`../benchmarks/results/baseline_tables.md`](../benchmarks/results/baseline_tables.md)
- Before/after comparison: [`../benchmarks/results/optimized_vs_baseline_tables.md`](../benchmarks/results/optimized_vs_baseline_tables.md)

## 1. Environment

Recorded in `optimized.json` / `memory_optimized.json`:

| Field | Value |
|---|---|
| Operating system | Ubuntu 24.04.5 LTS (`24.04`), kernel `7.0.0-28-generic`, `x86_64` (glibc 2.39) |
| CPU | AMD Ryzen 7 6800H with Radeon Graphics; 8 physical / 16 logical cores, 1 socket, 2 threads/core |
| Memory | 15,901,642,752 bytes total (~14.8 GiB); ~6.25 GB available at timing start, ~6.28 GB at memory start |
| Mojo | `Mojo 1.2.0 (2016d0cd)` at `.pixi/envs/default/bin/mojo`, `MODULAR_HOME=$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12`, version `3.12.3` |
| Python driver | `.venv/bin/python`, version `3.13.14` (orchestration only; never the oracle) |
| Ruff | `ruff 0.17.4` |
| Benchmark runner | `1.0` |

Pixi CLI was unavailable in the recorded environment (`pixi: not found`); no
Pixi task or lockfile validation is claimed. The system `mojo` was never used.

## 2. Methodology

### Correctness before timing

Both implementations consume the same deterministic binary dataset
(`PMR5DS01`; 185 timing workloads, 8,385,194 bytes, SHA-256
`daf11a0bbe2959aee19e0eb415da529798bc0304ad3348e96ee601bd2dd52838`) and emit
canonical validation streams (`PMR5VAL1`). Timing is accepted only when the
two streams are byte-for-byte identical: recorded result 14,079,561 bytes,
SHA-256 `b40fd1c8580cc68d586885906926ad6dcbb1d8c210129bb1b860f4646f215d80`
for all 185 workloads. Documented Mojo API adaptations (`endpos = -1`,
uniform `findall` rows, eager `finditer`) are applied identically in both
benchmark adapters.

### Timing protocol

- Three independent driver processes (`--runs 3`) per implementation, run
  sequentially (`Mojo` then `CPython`) to avoid cross-process contention.
- Warm-up iterations precede timed samples; timed intervals use
  `perf_counter_ns`.
- Matching, iteration, splitting, replacement, and escape workloads time
  already-compiled patterns for both implementations. `compile` times cold
  compilation: CPython calls `re.purge()` before each timed compile outside
  the timed interval; Mojo compiles a fresh `Pattern` inside the interval.
  `compile_search` includes both compilation and the operation.
- Samples are pooled across process runs; reported `median_ns` is the raw
  sample median, and `median_latency_ns_per_operation = median_ns / reps`.
- Speedup is `cpython_median_ns / mojo_median_ns`: `>1.0x` means Mojo faster,
  `<1.0x` means CPython faster. `>1.05x` / `<0.95x` classify faster/slower;
  otherwise similar.
- The `--validate` pass is a separate gate and does not contribute to timing.

### Memory protocol

`measure_memory.py` launches a fresh helper process per measurement; the
helper launches one driver child and records `getrusage(RUSAGE_CHILDREN).ru_maxrss`
(Linux KiB). Each case is measured with `--repeats 3` (median peak plus all
samples/min/max), with a prepare-only baseline (dataset loaded, pattern
compiled-only workload skipped) for the same implementation. Incremental peak
= operation peak − prepare peak. Guard checksums must be identical across
fresh processes and across implementations.

## 3. Workload inventory

185 timing workloads across 12 categories:

| Category | Count | Examples |
|---|---:|---|
| Compilation | 34 | literals 6–131,072 codepoints, classes/ranges, alternation, captures, groups 2–512, named/nested/quantifiers/lazy/backref/lookaround/lookbehind/unicode/verbose, plus 3 `compile_search` |
| Matching | 13 | literal prefix/search, empty search, class/digit/word search, fullmatch, escape small/large |
| Quantifiers | 8 | greedy/lazy/braced/empty-match repetition and backtracking |
| Alternation | 5 | multi-alternative, shared prefix, long alternatives early/late, empty alternative |
| Captures | 7 | single/multi/nested/named/repeated capture search, findall, finditer |
| Backreferences | 4 | exact success/failure, repeated content, case-insensitive |
| Lookaround | 6 | positive/negative lookahead and fixed-width lookbehind, nested/capturing assertions |
| Unicode | 12 | ASCII search/case, Unicode word/digit/space, Greek IGNORECASE, case-fold, non-BMP, DOTALL/MULTILINE, newline |
| Replacement | 6 | simple/capture/named/Unicode sub, subn, large output |
| Splitting | 4 | simple, many separators, capturing separators, maxsplit |
| Scaling | 49 | 9 operation families × input sizes 100, 1,000, 10,000, 100,000, 1,000,000, plus `subn` 100–100,000 |
| Backtracking | 37 | greedy/lazy success/late (100–100,000), backref scale, assertion scale, late failure, ambiguous alternation (6–18), nested quantifier (4–10), nested assertion |

The memory set adds 11 fresh-process cases at 10k and 1M input sizes
(compilation small/large, single match, repeated match, findall, finditer,
capture-heavy search, replacement, split, large-input no-match). All timing
backtracking workloads are deliberately bounded and stay within
`MAX_MATCH_STEPS`; no workload disables the budget. None reached budget
exhaustion.

## 4. Compilation results

Compilation is the engine's strongest area: **31 of 34** compilation
workloads are Mojo-faster, with speedups from **6.21x** to **20.11x** in the
final run.

| Workload | Pattern codepoints | Groups | Mojo | CPython | Speedup |
|---|---:|---:|---:|---:|---:|
| `comp_literal_small` | 6 | 0 | 1.03 us | 11.99 us | 11.62x |
| `comp_literal_131072` | 131,072 | 0 | 13.522 ms | 84.026 ms | 6.21x |
| `comp_groups_2` | 6 | 2 | 1.23 us | 19.42 us | 15.76x |
| `comp_groups_512` | 1,536 | 512 | 101.68 us | 2.045 ms | 20.11x |
| `comp_class_ranges_16385` | 16,385 | 0 | 303.91 us | 3.995 ms | 13.14x |
| `comp_alternation_12287` | 12,287 | 0 | 860.01 us | 9.832 ms | 11.43x |
| `comp_lookahead_small` | 11 | 1 | 1.60 us | 25.14 us | 15.68x |
| `comp_unicode_small` | 12 | 0 | 1.74 us | 26.10 us | 14.97x |

Small-pattern compiles show high coefficient of variation in some workloads
(up to ~530% for the sub-microsecond `comp_class_small` because of wall-clock
timer resolution), so small absolute differences should be treated as noisy;
the large-pattern results (e.g. 131,072 codepoints, 16,385-codepoint class)
are stable and consistent.

Combined `compile_search` includes input decoding and searching, so it is not
a pure comparison of compilation:

| Workload | Input codepoints | Mojo | CPython | Speedup |
|---|---:|---:|---:|---:|
| `compile_search_small` (`needle`) | 1,000 | 18.615 us | 12.553 us | 0.67x |
| `compile_search_medium` (`(?P<word>[a-z]+)`) | 10,000 | 48.321 us | 26.229 us | 0.54x |
| `compile_search_large` (`needle`) | 100,000 | 1.719961 ms | 37.602 us | 0.022x |

## 5. Matching and feature results

Overall in the optimized run, **37 workloads** are Mojo-faster, **148** are
CPython-faster, and **0** are classified similar (using the 1.05x/0.95x
thresholds). The median workload speedup is `0.105x` and the geometric mean is
`0.131x`; this reflects the large number of input-scaling matching workloads
where CPython's C engine is much faster. Do not read this as a single
"engine speedup": compilation and some backreference workloads favor Mojo,
while most matching, capture, Unicode, replacement, and scaling workloads
favor CPython.

### Feature category medians (CPython median / Mojo median)

| Category | Workloads | Mojo faster | CPython faster | Median speedup at baseline | Median speedup after optimization |
|---|---:|---:|---:|---:|---:|
| alternation | 5 | 0 | 5 | 0.010x | 0.010x |
| backreferences | 4 | 1 | 3 | 0.026x | 0.074x |
| backtracking | 37 | 3 | 34 | 0.161x | 0.150x |
| captures | 7 | 0 | 7 | 0.015x | 0.016x |
| compilation | 34 | 31 | 3 | 11.63x | 11.70x |
| lookaround | 6 | 0 | 6 | 0.0083x | 0.0082x |
| matching | 13 | 2 | 11 | 0.0078x | 0.015x |
| quantifiers | 8 | 0 | 8 | 0.064x | 0.102x |
| replacement | 6 | 0 | 6 | 0.060x | 0.118x |
| scaling | 49 | 0 | 49 | 0.047x | 0.060x |
| splitting | 4 | 0 | 4 | 0.035x | 0.059x |
| unicode | 12 | 0 | 12 | 0.015x | 0.014x |

Representative final results (medians per operation):

| Workload | Op | Input | Mojo | CPython | Speedup |
|---|---|---:|---:|---:|---:|
| `match_literal_prefix` | match | 10,000 | 44.81 us | 355.8 ns | 0.0079x |
| `match_literal_search_none` | search | 10,000 | 299.40 us | 5.30 us | 0.018x |
| `match_empty_search` | search | 10,000 | 45.47 us | 320.6 ns | 0.0071x |
| `match_escape_small` | escape | — | 43.7 ns | 460.2 ns | 10.52x |
| `match_escape_large` | escape | — | 6.70 us | 55.21 us | 8.24x |
| `cap_finditer_multi` | finditer | 1,000 | 202.05 us | 30.00 us | 0.148x |
| `cap_multi_search` | search | 10,000 | 50.86 us | 799.0 ns | 0.016x |
| `ref_success_search` | search | 10,000 | 46.23 us | 371.9 ns | 0.0080x |
| `ref_repeated_content` | search | 10,000 | 499.94 us | 5.697 ms | 11.40x |
| `lookahead_positive` | search | 10,000 | 45.17 us | 369.4 ns | 0.0082x |
| `lookbehind_positive` | search | 10,000 | 45.55 us | 394.5 ns | 0.0087x |
| `quant_plus_greedy` | search | 10,000 | 327.23 us | 4.90 us | 0.015x |
| `alt_multi_search` | search | 10,000 | 45.94 us | 350.6 ns | 0.0076x |
| `uni_digit_findall` | findall | 1,000 | 86.76 us | 12.55 us | 0.145x |
| `rep_simple_sub` | sub | 10,000 | 492.42 us | 24.34 us | 0.049x |
| `split_simple` | split | 10,000 | 615.07 us | 36.53 us | 0.059x |

The `match_*`/`search` rows on 10,000-codepoint input are dominated by the
eager full-input decode (Section 8), even when the match occurs at position 0.
`escape` favors Mojo because it is a simple native codepoint loop against
CPython's Python-level wrapper in this comparison.

Backreference behavior is pattern-dependent: `(a+)\1` on a 100,000-character
`a` run is **108.7x faster in Mojo** (5.191 ms vs 564.188 ms) and on 10,000
characters **11.32x faster** (502.99 us vs 5.696 ms), while exact/failed short
backreference searches on 10,000-codepoint prose are CPython-faster.

## 6. Scaling results

The scaling workloads run identical operations at input lengths 100 through
1,000,000. Final 1,000,000-codepoint results:

| Workload | Op | Mojo | CPython | Speedup | Mojo ops/s | Mojo codepoints/s |
|---|---|---:|---:|---:|---:|---:|
| `scale_search_mid_1000000` | search | 17.914 ms | 258.54 us | 0.014x | 55.8 | 55.8 M/s |
| `scale_search_nomatch_1000000` | search | 30.513 ms | 516.74 us | 0.017x | 32.8 | 32.8 M/s |
| `scale_match_start_1000000` | match | 5.517 ms | 521.0 ns | 0.0001x | 181.3 | 181.3 M/s |
| `scale_fullmatch_1000000` | fullmatch | 45.830 ms | 449.19 us | 0.0098x | 21.8 | 21.8 M/s |
| `scale_findall_digits_1000000` | findall | 154.171 ms | 30.108 ms | 0.195x | 6.49 | 6.49 M/s |
| `scale_finditer_literal_1000000` | finditer | 30.750 ms | 527.59 us | 0.017x | 32.5 | 32.5 M/s |
| `scale_split_1000000` | split | 63.450 ms | 6.453 ms | 0.102x | 15.8 | 15.8 M/s |
| `scale_sub_1000000` | sub | 226.833 ms | 12.237 ms | 0.054x | 4.41 | 4.41 M/s |
| `scale_capture_1000000` | search | 286.693 ms | 33.533 ms | 0.117x | 3.49 | 3.49 M/s |

(Operations/second are per whole-input operation; codepoints/second divide by
1,000,000 input codepoints. Full values for every size are in
`benchmarks/results/optimized_tables.md`.)

Scaling observations:

- All operations scale approximately linearly with input length (e.g.
  `scale_search_mid` 171.28 us at 10k → 1.700 ms at 100k → 17.914 ms at 1M;
  `scale_findall_digits` 1.487 ms → 15.314 ms → 154.171 ms).
- The `match` at position 0 cost grows with input length (45.20 us at 10k,
  432.71 us at 100k, 5.517 ms at 1M) despite matching only 6 codepoints,
  because `DecodedText` eagerly scans and stores the complete input.
- CPython's C-level scanning is much less sensitive to input length for
  prefix/anchor searches; the Mojo/CPython ratio therefore gets worse as input
  size grows for decode-dominated operations.

## 7. Backtracking results

All backtracking workloads are small, controlled, and remain within
`MAX_MATCH_STEPS`; no workload exhausted the budget. Results are mixed:

| Workload | Pattern | Input | Mojo | CPython | Speedup |
|---|---|---:|---:|---:|---:|
| `bt_greedy_late_100000` | `.*needle` | 100,000 | 3.402 ms | 23.05 us | 0.0068x |
| `bt_lazy_late_100000` | `.*?needle` | 100,000 | 3.817 ms | 557.91 us | 0.146x |
| `bt_greedy_success_100000` | `a+ab` | 100,000 | 3.347 ms | 45.34 us | 0.014x |
| `bt_late_failure_100000` | `a+b` (fullmatch) | 100,000 | 4.664 ms | 89.94 us | 0.019x |
| `bt_assertion_scale_100000` | `(?=(a+))a+` | 100,000 | 6.199 ms | 90.68 us | 0.015x |
| `bt_backref_scale_100000` | `(a+)\1` | 100,000 | 5.191 ms | 564.188 ms | 108.7x |
| `bt_ambiguous_alt_18` | `(a\|aa)+b` | 18 | 2.535 ms | 881.93 us | 0.348x |
| `bt_ambiguous_alt_10` | `(a\|aa)+b` | 10 | 53.63 us | 19.03 us | 0.355x |
| `bt_nested_quantifier_10` | `(a+)+b` | 10 | 325.39 us | 67.02 us | 0.206x |
| `bt_nested_assertion` | `(?=(?=a))a+` | 10,000 | 324.06 us | 4.93 us | 0.015x |

The engine's explicit backtracking frames and undo log behave deterministically
at these sizes, and the backreference case is much faster than CPython in
this workload. Ambiguous-overlap and nested-quantifier failures are within
~3–5x of CPython at tiny input sizes and remain bounded by the step budget.
No claim of ReDoS immunity is made; the budget is a mitigation, not a
complexity guarantee, and unbounded adversarial inputs were intentionally not
benchmarked here (Phase 3 adversarial tests validate budget exhaustion
separately).

## 8. Memory results

Fresh-process peak RSS (`ru_maxrss`, KiB) on Linux; prepare-only baseline
subtracted for incremental values. Empty-driver process peaks: Mojo 22,072
KiB, CPython 22,028 KiB. Values are medians of 3 fresh processes; negative
small deltas are RSS measurement noise. Case details and all samples are in
`benchmarks/results/memory_optimized.json`.

| Case | Op | Input | Mojo op peak | Mojo incremental | CPython op peak | CPython incremental |
|---|---|---|---:|---:|---:|---:|
| `mem_compile_small` | compile | 100 cp | 22,004 KiB | -176 KiB | 21,788 KiB | -440 KiB |
| `mem_compile_large` | compile | 65,536 cp | 36,460 KiB | 14,476 KiB | 26,412 KiB | 4,324 KiB |
| `mem_single_match_10k` | search | 10,000 cp | 21,988 KiB | -108 KiB | 22,212 KiB | 80 KiB |
| `mem_single_match_1m` | search | 1,000,000 cp | 41,036 KiB | 18,904 KiB | 22,140 KiB | -84 KiB |
| `mem_repeated_match_1k` | search ×1000 | 1,000 cp | 22,288 KiB | 124 KiB | 21,888 KiB | -400 KiB |
| `mem_findall_1m` | findall | 1,000,000 cp | 56,380 KiB | 34,260 KiB | 33,516 KiB | 11,308 KiB |
| `mem_finditer_1m` | finditer | 1,000,000 cp | 129,720 KiB | 107,532 KiB | 58,320 KiB | 36,352 KiB |
| `mem_capture_heavy_1m` | search (4 groups) | 1,000,000 cp | 102,908 KiB | 80,852 KiB | 21,920 KiB | -36 KiB |
| `mem_replacement_1m` | sub | 1,000,000 cp | 41,700 KiB | 19,816 KiB | 30,188 KiB | 8,172 KiB |
| `mem_split_1m` | split | 1,000,000 cp | 46,340 KiB | 24,224 KiB | 27,360 KiB | 5,160 KiB |
| `mem_large_input_1m_nomatch` | search | 1,000,000 cp | 41,168 KiB | 19,064 KiB | 21,920 KiB | -188 KiB |

Interpretation:

- A 1M-codepoint single match adds ~18.9 MB of process RSS for Mojo, closely
  matching the two `List[Int]` arrays (codepoints + byte offsets, 8 bytes per
  entry plus list capacity) created by `DecodedText`. CPython shows no
  comparable delta for a `search` because it does not materialize a decoded
  codepoint/offset array in the same way.
- `finditer` 1M adds ~107.5 MB for Mojo because `finditer` is intentionally an
  eager `List[Match]` of owned `Match` objects with copied group/whole-match
  strings (documented API adaptation); CPython's iterator is lazy.
- Capture-heavy search adds ~80.9 MB: owned capture strings and match data;
  CPython's lazy match objects do not copy all group text up front.
- Replacement and split add ~19.8 MB and ~24.2 MB respectively (output string
  plus owned match data), while CPython adds ~8.2 MB and ~5.2 MB.
- `MAX_OUTPUT_BYTES` is a logical output guard, not a process RSS ceiling;
  these measurements include runtime baselines and are not internal
  allocator counts. Raw peaks are not interchangeable across implementations.

## 9. Bottleneck findings (measured vs hypotheses)

Measured observations from the workload results:

1. **Eager input decoding (`DecodedText`) dominates decode-sensitive
   operations.** `scale_match_start_1000000` takes 5.517 ms even though it
   matches 6 codepoints at position 0, and its cost grows linearly with input
   length (45.20 us at 10k, 432.71 us at 100k, 5.517 ms at 1M). The 1M single
   match adds ~18.9 MB RSS, consistent with constructing two `List[Int]`
   arrays for codepoints and byte offsets. `match_literal_prefix` on 10k input
   is 44.81 us versus CPython 355.8 ns.
2. **Per-instruction VM dispatch overhead dominates character-by-character
   work.** `scale_fullmatch_1000000` (`a+`) takes 45.830 ms versus 449.19 us
   in CPython; `scale_findall_digits_1000000` takes 154.171 ms versus 30.108
   ms; `scale_sub_1000000` takes 226.833 ms versus 12.237 ms. For fullmatch,
   ~5.5 ms is attributable to decoding based on the match-start measurement,
   with the remainder in the VM loop and result construction.
3. **Per-match result materialization drives iteration/findall/sub costs.**
   `scale_finditer_literal_1000000` is 30.750 ms and adds 107.5 MB RSS for
   eager owned `Match` results; `scale_findall_digits_1000000` is 154.171 ms
   with uniform `List[List[String]]` rows; `sub`/`split` copy captured text
   and build output strings.
4. **Greedy-repeat backtracking with large captures is expensive.**
   `scale_capture_1000000` (`([a-z]+) needle` on prose ending with a suffix)
   takes 286.693 ms versus CPython 33.533 ms; its cost grew from 734.617 ms
   before the scratch-buffer optimization (Section 10), showing allocation and
   slot-copy overhead was significant.
5. **Search-start scanning allocation overhead was significant.** Baseline
   `scale_search_nomatch_1000000` was 74.263 ms; after scratch-buffer reuse it
   is 30.513 ms (2.43x faster for Mojo), even though CPython remains ~59x
   faster overall. The remaining ~25 ms above the ~5.5 ms decode estimate is
   inside the VM/search loop (per-attempt reset and instruction dispatch).
6. **Unicode classification has an observable cost.** `uni_digit_findall`
   (1,000 codepoints) is 86.76 us versus CPython 12.55 us;
   `uni_ascii_digit_search` on 10k is 674.90 us versus 89.56 us;
   `uni_nonbmp_search` is 65.58 us versus 284.4 ns. These are measured
   composite results; separating table lookup from VM/decode was not profiled
   with hardware counters.
7. **Compilation is already efficient.** 31/34 compile workloads favor Mojo
   (6.21x–20.11x), including large patterns (131,072 codepoints: 13.522 ms vs
   84.026 ms).

Hypotheses not directly proven by counters (no CPU profiler was used):

- Unicode range-table binary searches and per-codepoint predicate calls
  contribute to the Unicode category gap, in addition to decode overhead.
- Repeated string copies in `copy_string`, `Match` materialization, and
  `append_output` contribute to findall/finditer/sub/split costs.
- The small regressions on some backtracking workloads after the optimization
  are likely hot-loop code-layout/reset-check effects; they are measured as
  runtime changes, but the cause was not isolated with a profiler.
- An ASCII fast path (representing pure ASCII input without full codepoint
  arrays) and lazy decode/byte-offset construction are promising next steps,
  but were not implemented in Phase 5.

## 10. Optimization experiment

One focused production optimization was performed, justified by the measured
per-position allocation cost in search/scaling workloads. No engine
architecture change, no NFA/DFA, no SIMD, and no compatibility-scope change
were made.

### Change

- **Files:** `libraries/re/mojo/mojo_re/engine.mojo` and
  `libraries/re/mojo/mojo_re/pattern.mojo`.
- Added `VMScratch`: an owned bundle of reusable `slots`, `frames_pc`,
  `frames_pos`, `frames_undo`, `undo_idx`, `undo_val`, and `initial_slots`
  buffers created once per `Pattern` operation.
- `_run_vm` now resets the reusable buffers in place (index overwrite for
  slots, `List.clear()` for non-empty frame/undo buffers). On a successful
  match it leaves capture slots in `VMScratch` and returns only `end_pos`, so
  `match_at_scratch`/`search_first_scratch` read capture spans directly
  instead of copying the slot vector into a result object.
- `Pattern` passes the scratch through all start positions and repeated
  matches in `search`, `match`, `fullmatch`, `finditer`, `findall`, `split`,
  `sub`, and `subn`.
- Existing `match_at`/`search_first` signatures are retained as thin wrappers
  that allocate a local `VMScratch`, preserving the internal contract used by
  native tests; the new scratch-taking entry points are
  `match_at_scratch`/`search_first_scratch`.
- Nested lookaround subprograms still use separate local buffers and the
  shared `MatchBudget`; capture commit/rollback semantics are unchanged.

### Experiment history (measured)

1. Baseline engine: Mojo campaign wall 20.13–20.62 s across 3 process runs.
2. First attempt kept buffers but reset non-empty frame/undo lists by
   assigning fresh `List[Int]()`; total Mojo campaign time worsened to
   16.30–16.64 s because repeated matches reallocated small buffers. Rejected.
3. Current final approach uses `List.clear()` for non-empty frame/undo buffers
   and in-place slot overwrite; Mojo campaign wall improved to 12.28–12.79 s.
   No semantic changes were accepted: the Phase 3 validation suite and the
   full compatibility test suite were rerun and passed.

### Before/after result

Using the same 185-workload dataset and 3 process runs:

| Metric | Baseline | Optimized |
|---|---:|---:|
| Mojo campaign wall seconds (3 runs) | 20.62 / 20.13 / 20.41 | 12.28 / 12.76 / 12.79 |
| CPython campaign wall seconds (3 runs) | 13.18 / 13.00 / 13.12 | 12.94 / 12.87 / 12.99 |
| Per-workload median ratio | 1.000x | 1.019x (median), 1.303x (geomean) |
| Workloads improved >1.05x | — | 74 |
| Workloads regressed <0.95x | — | 44 |
| Workloads similar | — | 67 |

Selected before/after Mojo latencies (same workload, same dataset):

| Workload | Baseline | Optimized | Ratio |
|---|---:|---:|---:|
| `uni_ascii_digit_search` | 2.900 ms | 674.90 us | 4.30x faster |
| `match_class_search` | 3.443 ms | 844.65 us | 4.08x faster |
| `alt_late` | 1.462 ms | 389.09 us | 3.76x faster |
| `uni_digit_findall` | 304.02 us | 86.76 us | 3.50x faster |
| `ref_fail_search` | 5.908 ms | 1.900 ms | 3.11x faster |
| `scale_capture_1000000` | 734.617 ms | 286.693 ms | 2.56x faster |
| `scale_findall_digits_1000000` | 340.734 ms | 154.171 ms | 2.21x faster |
| `scale_finditer_literal_1000000` | 73.001 ms | 30.750 ms | 2.37x faster |
| `scale_search_nomatch_1000000` | 74.263 ms | 30.513 ms | 2.43x faster |
| `scale_split_1000000` | 107.610 ms | 63.450 ms | 1.70x faster |
| `scale_sub_1000000` | 259.618 ms | 226.833 ms | 1.15x faster |
| `bt_ambiguous_alt_18` | 2.017 ms | 2.535 ms | 0.80x slower |
| `bt_late_failure_100000` | 4.064 ms | 4.664 ms | 0.87x slower |

The optimization trades modest slowdowns on some deep-backtracking workloads
(worst measured 0.80x on a 18-character ambiguous-alternation failure) for
large gains on search/findall/finditer/split/sub/capture scaling. No
performance claim is made for workloads not in the recorded dataset; the
slower workloads are listed explicitly in
`benchmarks/results/optimized_vs_baseline_tables.md`.

## 11. Correctness validation

After the final production change:

- Timing validation streams: byte-for-byte identical on all 185 workloads
  (14,079,561 bytes; SHA-256
  `b40fd1c8580cc68d586885906926ad6dcbb1d8c210129bb1b860f4646f215d80`).
- Memory guard checksums: identical across implementations and fresh-process
  repeats for all 11 memory cases.
- Full compatibility suite: native 44/44, golden 1,306/1,306, differential
  392/392, Unicode matrix 19,232/19,232, randomized 4,134/4,134, metamorphic
  730/730, adversarial 57/57, Unicode table drift OK, Python pytest 16/16.
- No benchmark correctness mismatch was observed; no benchmark result was
  discarded for incorrect output.

## 12. Known measurement limitations

- Single Linux host, single CPU model; results are tied to the recorded
  environment and dataset hash and may differ on other hardware.
- Wall-clock timing only; no `perf`/CPU-counter profiling or sampling
  profiler was used. Bottleneck causes that require counters are labeled as
  hypotheses.
- Very small compile measurements can be below timer resolution; some show
  high coefficient of variation. Prefer large-pattern results for conclusions.
- Memory uses process-level `ru_maxrss` from fresh children, not internal
  allocation counts; raw peaks include each runtime's baseline, and small
  negative incremental deltas are RSS noise.
- Benchmarks compare compiled-pattern execution for matching operations and
  include compilation only for `compile`/`compile_search`. They use documented
  API adaptations, not undocumented Python API behavior.
- Backtracking workloads are deliberately bounded; budget exhaustion is tested
  in the Phase 3 adversarial suite, not in timing workloads. The engine is not
  claimed to be ReDoS-immune.
- Deferred v0.1.0 features, callable replacements, and unbounded adversarial
  patterns are out of benchmark scope.

## 13. Reproduction

From the repository root, using the pinned toolchain:

```bash
# Timing campaign (writes machine-readable results; reruns validation gate)
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  libraries/re/benchmarks/runners/run_benchmarks.py \
  --runs 3 --label baseline \
  --output libraries/re/benchmarks/results/baseline.json --overwrite

# Validate and render tables
/usr/bin/python3.12 libraries/re/benchmarks/runners/validate_results.py \
  libraries/re/benchmarks/results/baseline.json
/usr/bin/python3.12 libraries/re/benchmarks/runners/compare_results.py \
  libraries/re/benchmarks/results/baseline.json \
  --memory libraries/re/benchmarks/results/memory_optimized.json \
  --output libraries/re/benchmarks/results/optimized_tables.md

# Memory measurement (fresh processes; default 3 repeats)
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  libraries/re/benchmarks/runners/measure_memory.py \
  --label optimized \
  --output libraries/re/benchmarks/results/memory_optimized.json --overwrite

# Before/after comparison (requires matching dataset hashes)
/usr/bin/python3.12 libraries/re/benchmarks/runners/compare_optimizations.py \
  libraries/re/benchmarks/results/baseline.json \
  libraries/re/benchmarks/results/optimized.json \
  --output libraries/re/benchmarks/results/optimized_vs_baseline_tables.md
```

See [`../benchmarks/README.md`](../benchmarks/README.md) for layout, flags,
formats, scheduling, and result provenance.
