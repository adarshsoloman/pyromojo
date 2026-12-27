# Phase 5 Report — Performance Benchmarking & Analysis

**Library:** `re` (`mojo_re`) v0.1.0 — `libraries/re/`
**Phase:** 5 — Performance Benchmarking & Analysis
**Target compiler:** Mojo 1.2.0 (`2016d0cd`)
**Behavioral reference:** CPython 3.12.3 `re` (`/usr/bin/python3.12`)

## 1. Executive summary

Phase 5 built a reproducible benchmark harness under `libraries/re/benchmarks/`
and measured the native Mojo regex engine against CPython 3.12.3 on 185
deterministic timing workloads (12 categories, 100–1,000,000 codepoint inputs)
and 11 fresh-process memory cases. Every timing result was gated on
byte-for-byte identical canonical output between Mojo and CPython
(14,079,561 bytes, SHA-256
`b40fd1c8580cc68d586885906926ad6dcbb1d8c210129bb1b860f4646f215d80`); memory
cases required identical guard checksums across implementations and repeated
fresh processes.

Key findings:

- **Compilation is Mojo's strongest area:** 31/34 compile workloads favor
  Mojo, by 6.21x–20.11x, including a 131,072-codepoint literal compiling in
  13.522 ms vs 84.026 ms for CPython and 512 capture groups in 101.68 us vs
  2.045 ms.
- **Most matching/feature workloads favor CPython** in this v0.1.0 native
  implementation: 37 Mojo-faster / 148 CPython-faster / 0 similar. Median
  per-workload speedup is 0.105x, geometric mean 0.131x (CPython/Mojo).
- **Notable Mojo wins:** `escape` (8.2x–10.5x), long backreference scaling
  (`(a+)\1` on 100k `a`s: 5.191 ms vs 564.188 ms, 108.7x), compilation, and
  several repeated-match workloads after the optimization.
- **Measured bottlenecks:** eager full-input decoding into codepoint and byte
  offset arrays (`DecodedText`), per-instruction bytecode VM dispatch,
  per-match owned result materialization (especially eager `finditer` and
  uniform `findall` rows), and range-table classification. No hardware
  profiler was used; composite timings and RSS deltas support the findings,
  and hypotheses are labeled as such.
- **One justified production optimization** (VM scratch-buffer reuse, no
  semantic change) reduced the 3-run Mojo benchmark campaign wall time from
  20.13–20.62 s to 12.28–12.79 s, with 74/185 workloads >1.05x faster and
  44/185 <0.95x slower (worst 0.80x on a small ambiguous-alternation
  backtracking workload). The complete Phase 3 compatibility suite and all
  native tests pass after the change.
- **Memory:** Mojo's eager decode adds ~18.9 MB for a 1M-codepoint single
  match; eager `finditer` adds ~107.5 MB for 1M matches. `MAX_OUTPUT_BYTES` is
  explicitly documented as a logical guard, not an RSS ceiling.
- All timing backtracking workloads stayed within `MAX_MATCH_STEPS`; none
  reached budget exhaustion, and no unbounded catastrophic-backtracking tests
  were run. No ReDoS-immunity claim is made.

Results are documented in [`PERFORMANCE.md`](PERFORMANCE.md); raw machine
readable results and tables are under
[`../benchmarks/results/`](../benchmarks/results/).

## 2. Environment verification

Verified before benchmarking:

| Component | Required | Observed |
|---|---|---|
| Mojo | 1.2.0 build `2016d0cd` at `.pixi/envs/default/bin/mojo` | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` | set in every Mojo invocation |
| CPython oracle | `/usr/bin/python3.12` version 3.12.3 | `3.12.3` (`re` 2.2.1, Unicode 15.0.0) |
| Python driver | `.venv/bin/python` | `Python 3.13.14` (orchestration only) |
| Ruff | `.venv/bin/ruff` | `ruff 0.17.4` |
| Pixi CLI | not assumed | unavailable (`pixi: not found`); no Pixi validation claimed |

Recorded host/benchmark metadata (`optimized.json`):

- OS: Ubuntu 24.04.5 LTS, kernel `7.0.0-28-generic`, `x86_64`, glibc 2.39.
- CPU: AMD Ryzen 7 6800H with Radeon Graphics; 8 physical, 16 logical cores,
  1 socket, 2 threads/core.
- RAM: 15,901,642,752 bytes total; ~6.25 GB available at timing start.
- Runner version `1.0`; `run_benchmarks.py` refused any unpinned toolchain.

Git state at Phase 5 start: branch `main`, HEAD `c4042e2` (Phase 3–4 commit,
`origin/main` synced), production package clean relative to HEAD; Phase 5
benchmark files were new/untracked. No commits, pushes, tags, or releases were
created in Phase 5.

## 3. Benchmark methodology

- **Correctness before timing:** both drivers decode the same `PMR5DS01`
  dataset and emit `PMR5VAL1` canonical output for every workload. The timing
  campaign requires exact byte equality; validation pass is separate from
  timing. Recorded validation: 185 results, 14,079,561 bytes, SHA-256
  `b40fd1c8580cc68d586885906926ad6dcbb1d8c210129bb1b860f4646f215d80`.
- **Datasets:** generated deterministically with CPython 3.12.3 via
  `generators/generate_datasets.py`. Timing dataset: 8,385,194 bytes,
  SHA-256 `daf11a0bbe2959aee19e0eb415da529798bc0304ad3348e96ee601bd2dd52838`.
  Memory dataset: 5,077,682 bytes, SHA-256
  `50afe3e0248f8d8802eadc93350e935cb277a8a0210911e44ee82c8b6ec91bf8`.
- **Compilation vs execution:** matching/iteration/splitting/replacement/escape
  workloads time precompiled patterns for both implementations. `compile`
  times cold compilation; CPython `re.purge()` runs before each timed compile
  outside the timed interval. `compile_search` includes compile + search.
- **Repetitions:** 3 independent driver processes per implementation, run
  sequentially (no concurrent CPU load); warm-ups before timed samples;
  pooled median/min/max/mean/stdev plus per-run medians and raw samples
  recorded. Schedule by op/size in `workloads.py` (e.g. 51 samples for small
  compiles, 5–13 for large 1M operations).
- **Ratio convention:** `speedup = CPython median_ns / Mojo median_ns` (>1 Mojo
  faster, <1 CPython faster); classification >1.05 Mojo faster, <0.95 CPython
  faster, else similar.
- **Time source:** driver-internal `perf_counter_ns` around operation
  repetitions; no external timing wrapper. Input preparation excluded for
  matching workloads; included in compile/compile_search.

## 4. Benchmark harness architecture

```text
workloads.py (definitions, input generators, schedules, PMR5DS01 codec)
        |
        +--> generators/generate_datasets.py  (CPython 3.12.3)
        |         -> dataset.bin + manifest.json (sha/metadata)
        |
        +--> mojo/regex_benchmark.mojo  (Mojo 1.2.0 driver)
        +--> python/benchmark_cpython.py (CPython 3.12.3 driver)
                    |
                    +--> --validate (byte-for-byte PMR5VAL1 gate)
                    +--> timing (perf_counter_ns samples)
        |
runners/run_benchmarks.py -> build Mojo driver, validate, run both drivers
        -> results JSON (pyromojo-re-bench-v1)
runners/validate_results.py -> schema/statistics/speedup validation
runners/compare_results.py -> CPython vs Mojo Markdown tables (+ memory)
runners/compare_optimizations.py -> baseline vs optimized Markdown tables
runners/measure_memory.py -> fresh helper processes + ru_maxrss (KiB)
```

Details and reproduction commands are in
[`../benchmarks/README.md`](../benchmarks/README.md). The harness reuses the
public `mojo_re` APIs and a private benchmark driver; production logic was not
duplicated. Both drivers implement the same documented API adaptations
(`endpos=-1`, uniform `findall` rows, eager `finditer`) for fair comparison.

## 5. Workload inventory

Timing set: **185 workloads**; dataset 8,385,194 bytes.

| Category | Workloads |
|---|---:|
| compilation | 34 (31 compile + 3 `compile_search`) |
| matching | 13 |
| quantifiers | 8 |
| alternation | 5 |
| captures | 7 |
| backreferences | 4 |
| lookaround | 6 |
| unicode | 12 |
| replacement | 6 |
| splitting | 4 |
| scaling | 49 (9 families × 5 input sizes + 4 `subn`) |
| backtracking | 37 |

Input kinds include prose with needle at start/mid/end/absent, capture suffix,
`a`/`b` runs, `a...b`, words, digits with separators, CSV, lines, mixed ASCII,
pairs, Unicode mixes, non-BMP, ASCII-case pairs, alt words, and small
overlap/ambiguous runs. Memory set: **11 cases** (compile small/large, single
match 10k/1M, repeated match 1k×1000, findall 1M, finditer 1M, capture-heavy
1M, replacement 1M, split 1M, large-input no-match 1M). Backtracking patterns
are deliberately bounded (`(a|aa)+b` 6–18 chars, `(a+)+b` 4–10 chars) and
stay under `MAX_MATCH_STEPS`; no workload disables the budget.

## 6. Compilation measurements

Final results (3 process runs; medians per operation):

- 31/34 compilation workloads Mojo-faster; speedups 6.21x–20.11x.
- Small: `comp_literal_small` 1.03 us vs 11.99 us (11.62x);
  `comp_groups_2` 1.23 us vs 19.42 us (15.76x).
- Large: `comp_literal_131072` 13.522 ms vs 84.026 ms (6.21x);
  `comp_literal_32768` 2.295 ms vs 19.164 ms (8.35x);
  `comp_class_ranges_16385` 303.91 us vs 3.995 ms (13.14x);
  `comp_alternation_12287` 860.01 us vs 9.832 ms (11.43x).
- Capture-heavy: `comp_groups_512` 101.68 us vs 2.045 ms (20.11x);
  `comp_groups_128` 26.14 us vs 495.70 us (18.96x).
- Feature compiles: named, nested, lookahead, lookbehind, lazy, quantifier,
  unicode, and verbose small patterns are all ~10–16x Mojo-faster.
- Combined `compile_search` (includes search/decode on the input) is
  CPython-faster: small 18.615 us vs 12.553 us (0.67x), medium 48.321 us vs
  26.229 us (0.54x), large 100k input 1.719961 ms vs 37.602 us (0.022x).
- Caveat: sub-microsecond small compiles show high CV (up to ~530% for
  `comp_class_small`) due to timer resolution/noise; large-pattern numbers are
  stable.

## 7. Matching measurements

Final overall classification: **37 Mojo faster / 148 CPython faster /
0 similar**; per-workload median ratio 0.105x, geometric mean 0.131x
(CPython/Mojo). Matching is measured with precompiled patterns.

Representative medians:

| Workload | Op | Input cp | Mojo | CPython | Speedup |
|---|---|---:|---:|---:|---:|
| `match_literal_prefix` | match | 10,000 | 44.81 us | 355.8 ns | 0.0079x |
| `match_literal_prefix_fail` | match | 10,000 | 45.34 us | 191.6 ns | 0.0042x |
| `match_literal_search_start` | search | 10,000 | 46.44 us | 298.1 ns | 0.0064x |
| `match_literal_search_mid` | search | 10,000 | 171.03 us | 2.88 us | 0.017x |
| `match_literal_search_end` | search | 10,000 | 298.86 us | 5.46 us | 0.018x |
| `match_literal_search_none` | search | 10,000 | 299.40 us | 5.30 us | 0.018x |
| `match_fullmatch_arun` | fullmatch | 10,000 | 320.86 us | 4.89 us | 0.015x |
| `match_digit_search` | search | 10,000 | 46.79 us | 372.0 ns | 0.0080x |
| `match_word_search` | search | 10,000 | 46.13 us | 464.6 ns | 0.010x |
| `match_empty_search` | search | 10,000 | 45.47 us | 320.6 ns | 0.0071x |
| `match_escape_small` | escape | — | 43.7 ns | 460.2 ns | 10.52x |
| `match_escape_large` | escape | — | 6.70 us | 55.21 us | 8.24x |

The ~45 us floor on 10,000-codepoint operations is consistent with the eager
decode cost; search that fails or matches late adds per-position VM scanning
(171–299 us).

## 8. Feature-specific measurements

Category medians (CPython/Mojo; final vs baseline):

| Category | Workloads | Final median | Baseline median | Notes |
|---|---:|---:|---:|---|
| alternation | 5 | 0.0098x | 0.0102x | CPython C literal/alternation search dominates |
| backreferences | 4 | 0.0741x | 0.0261x | mixed; long `(a+)\1` 11.4x–108.7x Mojo faster |
| backtracking | 37 | 0.150x | 0.161x | 3/37 Mojo faster; backref scale is the outlier |
| captures | 7 | 0.0162x | 0.015x | owned Match strings and findall/finditer shapes |
| compilation | 34 | 11.70x | 11.63x | 31/34 Mojo faster |
| lookaround | 6 | 0.0082x | 0.0083x | decode-dominated at 10k input |
| matching | 13 | 0.0153x | 0.0078x | escape wins; decode floor dominates |
| quantifiers | 8 | 0.102x | 0.064x | greedy/lazy empty-match iteration |
| replacement | 6 | 0.118x | 0.060x | improved ~2.1x median from optimization |
| scaling | 49 | 0.0597x | 0.0468x | improved ~2.2x median from optimization |
| splitting | 4 | 0.0588x | 0.0351x | improved ~1.7x median |
| unicode | 12 | 0.014x | 0.015x | range-table/decode costs; ASCII `\d` search 0.133x |

Notable feature details:

- Captures: `cap_multi_search` 50.86 us vs 799.0 ns (0.016x);
  `cap_repeated_search` 533.75 us vs 74.96 us (0.140x);
  `cap_finditer_multi` 202.05 us vs 30.00 us (0.148x).
- Lookaround: `lookahead_positive` 45.17 us vs 369.4 ns (0.0082x);
  `lookahead_negative` 46.90 us vs 388.2 ns (0.0083x);
  `lookbehind_positive` 45.55 us vs 394.5 ns (0.0087x);
  `lookbehind_negative` 45.98 us vs 450.9 ns (0.0098x); nested/capturing
  assertions are 45.5–46.9 us, dominated by input decode.
- Quantifiers: `quant_plus_greedy` 327.23 us vs 4.90 us (0.015x);
  `quant_lazy_backtrack` 371.76 us vs 54.82 us (0.147x);
  `quant_braces` 48.77 us vs 399.5 ns (0.0082x);
  `quant_empty_finditer` 227.72 us vs 102.30 us (0.449x).
- Alternation: `alt_late` 389.09 us vs 42.24 us (0.109x);
  `alt_long_reverse` 47.44 us vs 465.9 ns (0.0098x);
  `alt_empty_alternative` 260.61 us vs 52.46 us (0.201x).
- Unicode: `uni_digit_findall` 86.76 us vs 12.55 us (0.145x);
  `uni_space_findall` 151.98 us vs 25.98 us (0.171x);
  `uni_word_findall` 140.02 us vs 28.33 us (0.202x);
  `uni_greek_icase_search` 54.62 us vs 405.8 ns (0.0074x);
  `uni_casefold_search` 57.48 us vs 403.2 ns (0.0070x);
  `uni_nonbmp_search` 65.58 us vs 284.4 ns (0.0043x).
- Replacement: `rep_simple_sub` 492.42 us vs 24.34 us (0.049x);
  `rep_capture_sub` 2.105 ms vs 337.72 us (0.160x);
  `rep_named_sub` 2.146 ms vs 337.32 us (0.157x);
  `rep_large_output_sub` (100k input) 23.535 ms vs 1.400 ms (0.059x);
  `rep_subn_digits` 1.381 ms vs 251.99 us (0.183x);
  `rep_unicode_sub` 49.30 us vs 3.92 us (0.080x).
- Splitting: `split_simple` 615.07 us vs 36.53 us (0.059x);
  `split_capture` 988.00 us vs 120.33 us (0.122x);
  `split_many` (100k) 6.241 ms vs 363.51 us (0.058x);
  `split_maxsplit` 79.25 us vs 2.80 us (0.035x).

## 9. Backtracking analysis

All 37 backtracking workloads stayed within budget; none produced
`limit: match step budget exceeded`. Largest Mojo win is backreference
scaling; most others are CPython-faster in proportion to input/VM work:

- Greedy/lazy `.*needle` on 100k: greedy 3.402 ms vs 23.05 us (0.0068x);
  lazy 3.817 ms vs 557.91 us (0.146x).
- `a+ab` / `a+?b` on 100k: 3.347 ms vs 45.34 us (0.014x) /
  3.823 ms vs 610.30 us (0.160x).
- Late failure fullmatch `a+b` on 100k: 4.664 ms vs 89.94 us (0.019x).
- Assertion scale `(?=(a+))a+` on 100k: 6.199 ms vs 90.68 us (0.015x).
- Backreference `(a+)\1`: 100 chars 6.90 us vs 1.34 us (0.195x); 1k 50.25 us
  vs 62.27 us (1.24x); 10k 502.99 us vs 5.696 ms (11.32x); 100k 5.191 ms vs
  564.188 ms (108.7x).
- Ambiguous alternation `(a|aa)+b`: 10 chars 53.63 us vs 19.03 us (0.355x);
  14 chars 370.33 us vs 130.26 us (0.352x); 18 chars 2.535 ms vs 881.93 us
  (0.348x).
- Nested quantifier `(a+)+b`: 10 chars 325.39 us vs 67.02 us (0.206x).
- Nested assertion `(?=(?=a))a+` on 10k: 324.06 us vs 4.93 us (0.015x).

No unbounded catastrophic-backtracking patterns were run; the step budget is a
mitigation, not a complexity proof, and the engine is not claimed ReDoS-immune.

## 10. Scaling analysis

Approximate linear scaling with input length across 100 → 1,000,000
codepoints:

| Operation (1M input) | Mojo | CPython | Speedup | Mojo throughput |
|---|---:|---:|---:|---:|
| search mid (`needle`) | 17.914 ms | 258.54 us | 0.014x | 55.8 ops/s; 55.8 Mcp/s |
| search no-match (`needle`) | 30.513 ms | 516.74 us | 0.017x | 32.8 ops/s; 32.8 Mcp/s |
| match at start (`needle`) | 5.517 ms | 521.0 ns | 0.0001x | 181.3 ops/s; 181.3 Mcp/s |
| fullmatch (`a+`) | 45.830 ms | 449.19 us | 0.0098x | 21.8 ops/s; 21.8 Mcp/s |
| findall digits (`\d+`) | 154.171 ms | 30.108 ms | 0.195x | 6.49 ops/s; 6.49 Mcp/s |
| finditer literals (`needle`) | 30.750 ms | 527.59 us | 0.017x | 32.5 ops/s; 32.5 Mcp/s |
| split CSVs (`,`) | 63.450 ms | 6.453 ms | 0.102x | 15.8 ops/s; 15.8 Mcp/s |
| sub (`a`→`b`) | 226.833 ms | 12.237 ms | 0.054x | 4.41 ops/s; 4.41 Mcp/s |
| capture search (`([a-z]+) needle`) | 286.693 ms | 33.533 ms | 0.117x | 3.49 ops/s; 3.49 Mcp/s |

Notable scaling shape:

- `scale_match_start` grows 45.20 us (10k) → 432.71 us (100k) → 5.517 ms (1M)
  for a fixed 6-codepoint prefix match, proving upfront input decoding is the
  fixed overhead for every operation.
- `scale_search_mid` 171.28 us → 1.700 ms → 17.914 ms; `scale_findall_digits`
  1.487 ms → 15.314 ms → 154.171 ms; `scale_capture` 28.59 us (100) → 2.851 ms
  (10k) → 28.315 ms (100k) → 286.693 ms (1M): approximately linear in input.
- CPython's literal/anchor scans remain nearly constant-time for prefix matches
  and much lower constant factor for linear scans, so Mojo/CPython ratios
  worsen with input size for decode-dominated operations.

## 11. Memory measurements

Fresh-process Linux `ru_maxrss` (KiB), median of 3 fresh processes per case;
incremental = operation peak − prepare-only peak. Empty-driver peak: Mojo
22,072 KiB, CPython 22,028 KiB.

| Case | Mojo op peak | Mojo delta | CPython op peak | CPython delta |
|---|---:|---:|---:|---:|
| compile 100 cp | 22,004 KiB | -176 KiB | 21,788 KiB | -440 KiB |
| compile 65,536 cp | 36,460 KiB | 14,476 KiB | 26,412 KiB | 4,324 KiB |
| single match 10k | 21,988 KiB | -108 KiB | 22,212 KiB | 80 KiB |
| single match 1M | 41,036 KiB | 18,904 KiB | 22,140 KiB | -84 KiB |
| repeated match 1k×1000 | 22,288 KiB | 124 KiB | 21,888 KiB | -400 KiB |
| findall 1M | 56,380 KiB | 34,260 KiB | 33,516 KiB | 11,308 KiB |
| finditer 1M | 129,720 KiB | 107,532 KiB | 58,320 KiB | 36,352 KiB |
| capture-heavy 1M (4 groups) | 102,908 KiB | 80,852 KiB | 21,920 KiB | -36 KiB |
| replacement 1M | 41,700 KiB | 19,816 KiB | 30,188 KiB | 8,172 KiB |
| split 1M | 46,340 KiB | 24,224 KiB | 27,360 KiB | 5,160 KiB |
| large-input no-match 1M | 41,168 KiB | 19,064 KiB | 21,920 KiB | -188 KiB |

Limitations: raw RSS includes process/runtime baseline and cannot be
compared directly across implementations; incremental peaks are approximate
high-water differences and can be slightly negative for small/noisy changes.
These are not internal allocation counts. The ~18.9 MB Mojo delta for a 1M
single match is consistent with two `List[Int]` arrays in `DecodedText`;
eager `finditer` owns a `List[Match]` with copied strings (~107.5 MB for 1M
matches), and capture-heavy search owns copied capture strings (~80.9 MB).
`MAX_OUTPUT_BYTES` is a logical output guard, not a fixed total RSS ceiling.

## 12. Throughput measurements

Throughput is recorded per workload in results (`operations_per_second`,
`input_bytes_per_second`, `input_codepoints_per_second`). Examples for 1M
inputs:

| Workload | Mojo median latency | Mojo throughput | CPython throughput | Speedup |
|---|---:|---:|---:|---:|
| `scale_search_mid_1000000` | 17.914 ms | 55.8 ops/s; 55.8 Mcp/s | 3.87 kops/s; 3.87 Gcp/s | 0.014x |
| `scale_match_start_1000000` | 5.517 ms | 181.3 ops/s; 181.3 Mcp/s | 1.92 Mops/s; 1.92 Tcp/s | 0.0001x |
| `scale_findall_digits_1000000` | 154.171 ms | 6.49 ops/s; 6.49 Mcp/s | 33.2 ops/s; 33.2 Mcp/s | 0.195x |
| `scale_capture_1000000` | 286.693 ms | 3.49 ops/s; 3.49 Mcp/s | 29.8 ops/s; 29.8 Mcp/s | 0.117x |
| `scale_sub_1000000` | 226.833 ms | 4.41 ops/s; 4.41 Mcp/s | 81.7 ops/s; 81.7 Mcp/s | 0.054x |

(Throughput values are derived from median latency and input codepoint count;
see `optimized_tables.md` for every workload and size.)

## 13. Bottleneck findings

Measured bottlenecks (supported by timings/RSS, no profiler counters):

1. **Eager full-input decode:** `DecodedText` builds codepoint and byte-offset
   `List[Int]` arrays for the entire input on every operation. Evidence:
   `scale_match_start_1000000` = 5.517 ms for a 6-codepoint prefix match,
   linear growth with input size, and ~18.9 MB RSS delta for 1M input.
2. **VM instruction dispatch:** fullmatch `a+` 1M = 45.830 ms vs 449.19 us;
   search-mid 1M = 17.914 ms vs 258.54 us; sub/split/findall are similarly
   dominated by per-character bytecode execution and match-loop overhead.
3. **Result materialization / ownership copies:** eager `finditer` 1M =
   30.750 ms and ~107.5 MB; uniform `findall` 1M = 154.171 ms and ~34.3 MB;
   sub/split build owned strings and `Match` data per match.
4. **Backtracking capture + undo-log work:** `scale_capture_1000000`
   (`([a-z]+) needle` on prose ending with needle) = 286.693 ms vs 33.533 ms;
   improved from 734.617 ms by scratch reuse, but still ~8.5x slower.
5. **Per-attempt search allocation overhead (addressed):** baseline
   `scale_search_nomatch_1000000` = 74.263 ms; scratch reuse reduced it to
   30.513 ms (2.43x faster for Mojo), leaving ~25 ms above decode estimate in
   VM/search reset and dispatch.
6. **Unicode classification cost (composite measurement):** `\d+` findall on
   1k Unicode digits = 86.76 us vs 12.55 us; ASCII `\d` search on 10k =
   674.90 us vs 89.56 us.
7. **Compilation is not a bottleneck:** 31/34 compile workloads are
   6.21x–20.11x Mojo faster.

Hypotheses (not counter-profiled):

- Binary search over generated Unicode range tables and per-codepoint
  predicate calls contribute to Unicode costs.
- Repeated `String` copies in `copy_string`, `Match` creation, and
  `append_output` add to findall/finditer/sub/split costs.
- The small backtracking regressions from the optimization may be due to VM
  hot-loop code layout/reset checks rather than extra algorithmic work.
- An ASCII-only fast path avoiding `List[Int]` decode arrays and lazy byte
  offsets are candidates for future phases, but were not implemented here
  (and would be architectural/optimization work outside the approved scope if
  attempted without separate approval).

## 14. Optimization experiments

One focused optimization was justified by measured per-position and per-match
allocation overhead in search/finditer/findall/sub scaling. Experiment history:

1. **Baseline:** 20.13–20.62 s Mojo campaign wall; 3 process runs.
2. **Attempt A (rejected):** reuse buffers but reset non-empty frame/undo
   lists by assigning fresh `List[Int]()`; Mojo campaign wall worsened to
   16.30–16.64 s because repeated matches reallocated small buffers.
3. **Attempt B (adopted):** `VMScratch` reuse with `List.clear()` for
   non-empty frame/undo lists and in-place slot reset; capture slots left in
   scratch on success (no slot-vector copy); existing `match_at`/
   `search_first` signatures retained as wrappers for native tests, with
   `match_at_scratch`/`search_first_scratch` used by `Pattern`.
   Result: Mojo campaign wall 12.28–12.79 s; 74/185 workloads >1.05x faster,
   44/185 <0.95x slower, 67 similar. No semantic change; full compatibility
   suite passed after adoption.

Before/after production code change details:

- `libraries/re/mojo/mojo_re/engine.mojo`: added `VMScratch` and
  `_prepare_scratch`; `_run_vm` takes reusable buffer parameters and leaves
  slots in scratch on success (`VMRunResult` now carries only `end_pos`);
  `_raw_from_result` reads slots from scratch; added
  `match_at_scratch`/`search_first_scratch`; kept `match_at`/`search_first`
  wrappers; removed now-unused `_initial_slots`.
- `libraries/re/mojo/mojo_re/pattern.mojo`: imports/uses
  `match_at_scratch`/`search_first_scratch` with one `VMScratch` per operation
  (`search`, `match`, `fullmatch`, `finditer`, `findall`, `split`, `subn`).
- No changes to the bytecode format, parser, compiler, Unicode tables,
  replacement engine, public API, or resource limits.

## 15. Before-and-after results

Same dataset hash (`daf11a0b...`), 3 process runs each:

- Mojo campaign wall: baseline `20.62 / 20.13 / 20.41 s` → optimized
  `12.28 / 12.76 / 12.79 s`.
- CPython campaign wall: baseline `13.18 / 13.00 / 13.12 s` → optimized
  `12.94 / 12.87 / 12.99 s` (stable; no CPython code changed).
- Mojo per-workload ratio: median 1.019x, geometric mean 1.303x; 74 improved
  >1.05x, 44 regressed <0.95x, 67 similar.
- Category median changes: replacement 0.060x → 0.118x (2.12x faster
  relative to baseline), scaling 0.047x → 0.060x, splitting 0.035x → 0.059x,
  matching 0.0078x → 0.015x, backreferences 0.026x → 0.074x, compile
  essentially unchanged (~11.6x–11.7x vs CPython).
- Largest improvement examples: `uni_ascii_digit_search` 2.900 ms → 674.90 us
  (4.30x), `match_class_search` 3.443 ms → 844.65 us (4.08x), `alt_late`
  1.462 ms → 389.09 us (3.76x), `uni_digit_findall` 304.02 us → 86.76 us
  (3.50x), `scale_capture_1000000` 734.617 ms → 286.693 ms (2.56x),
  `scale_search_nomatch_1000000` 74.263 ms → 30.513 ms (2.43x),
  `scale_finditer_literal_1000000` 73.001 ms → 30.750 ms (2.37x),
  `scale_findall_digits_1000000` 340.734 ms → 154.171 ms (2.21x),
  `scale_split_1000000` 107.610 ms → 63.450 ms (1.70x),
  `scale_sub_1000000` 259.618 ms → 226.833 ms (1.15x).
- Largest regressions: `bt_ambiguous_alt_18` 2.017 ms → 2.535 ms (0.80x),
  `bt_ambiguous_alt_14` 301.92 us → 370.33 us (0.82x),
  `bt_nested_quantifier_10` 275.30 us → 325.39 us (0.85x),
  `bt_late_failure_100000` 4.064 ms → 4.664 ms (0.87x), and several other
  bounded backtracking/backref/unicode lines ~0.89–0.90x. These are recorded
  in `benchmarks/results/optimized_vs_baseline_tables.md`; no slower workload
  is hidden.

## 16. Correctness validation

- Benchmark validation: Mojo and CPython `--validate` streams are
  byte-for-byte equal on all 185 timing workloads (14,079,561 bytes; SHA-256
  `b40fd1c8580cc68d586885906926ad6dcbb1d8c210129bb1b860f4646f215d80`).
- Memory validation: guard checksums match between Mojo and CPython and remain
  identical across fresh-process repeats for all 11 cases.
- Full compatibility suite after the production optimization:
  `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py`
  exited `0`: native Mojo 44/44, golden 1,306/1,306, differential 392/392,
  Unicode matrix 19,232/19,232, randomized 4,134/4,134 across 3 seeds,
  metamorphic 730/730, adversarial 57/57, Unicode table drift OK, Python
  pytest 16/16.
- No benchmark correctness mismatch was found and no result was accepted from
  incorrect output. No production behavior or compatibility claim was changed
  by Phase 5.

Final validation commands (all run from the repository root with the pinned
Python driver and oracle; exit code 0 for every listed command):

| Command | Result / exit code |
|---|---|
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py` | all native + Phase 3 + pytest suites passed; `0` |
| `/usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --check` | golden drift check OK (1,306 cases, 9 files); `0` |
| `.venv/bin/ruff check libraries/re` | All checks passed; `0` |
| `.venv/bin/ruff format --check libraries/re` | 65 files already formatted; `0` |
| Python `py_compile` all `libraries/re/**/*.py` + `tomllib` parse `pixi.toml` | 37 Python files compiled; TOML parsed; `0` |
| Markdown local link scan over `libraries/re/**/*.md` | 200 links / 28 files checked, none missing; `0` |
| `git diff --check` | no whitespace errors; `0` |
| `run_benchmarks.py --runs 3 --label optimized ...` | validation matched (14,079,561 bytes), 185 workloads; `0` |
| `validate_results.py libraries/re/benchmarks/results/optimized.json` | validation OK, max Mojo CV 5.319; `0` |
| `measure_memory.py --label optimized ...` | 11 memory cases, guard checksums matched; `0` |
| `compare_results.py ...` / `compare_optimizations.py ...` | tables rendered; `0` |

Pixi tasks/lock validation were not run because the Pixi CLI is unavailable;
no claim of Pixi validation is made.

## 17. Production changes

Exactly two production source files were modified in Phase 5:

1. `libraries/re/mojo/mojo_re/engine.mojo` — reusable `VMScratch` buffers,
   `_prepare_scratch`, scratch-taking `match_at_scratch`/
   `search_first_scratch`, slot read from scratch after success, wrapper
   compatibility for `match_at`/`search_first`, removal of unused
   `_initial_slots`.
2. `libraries/re/mojo/mojo_re/pattern.mojo` — creates one `VMScratch` per
   operation and passes it through `search`/`match`/`fullmatch`/`finditer`/
   `findall`/`split`/`subn` calls.

No changes were made to parser/compiler/bytecode semantics, Unicode tables,
replacement syntax, public API, compatibility scope, resource limits, or
Phase 1–4 reports/tests. Native `test_vm.mojo` was intentionally left
unchanged; the compatibility wrappers keep its `match_at`/`search_first`
calls valid.

Documentation changes:

- Added `libraries/re/benchmarks/README.md`.
- Added `libraries/re/docs/PERFORMANCE.md`.
- Added `libraries/re/docs/PHASE_5_REPORT.md` (this file).
- Updated `libraries/re/README.md` (status and benchmark/performance links).
- Updated `libraries/re/docs/IMPLEMENTATION.md` (Phase 5 VM scratch-buffer
  implementation note).

## 18. Known limitations

- Results are from one host/CPU/OS and one pinned toolchain build; they are
  environment-specific and not a universal performance guarantee.
- Timing is wall-clock only; no CPU perf counters or sampling profiler were
  used. Some bottleneck attributions are explicitly hypotheses.
- Small compile workloads are noisy (high CV) at sub-microsecond scale.
- Memory is process-level `ru_maxrss` from fresh children; raw peaks include
  runtime baselines; small negative deltas are noise; `MAX_OUTPUT_BYTES` is a
  logical guard, not an RSS ceiling.
- Backtracking benchmarks are bounded and no timing workload reaches
  `MAX_MATCH_STEPS`; budget exhaustion is covered by Phase 3 adversarial tests,
  not timing. ReDoS immunity is not claimed.
- Deferred v0.1.0 features and callable replacements are not benchmarked.
- Pixi task/lock validation was not performed (Pixi CLI unavailable).
- No production optimization was attempted for decode, VM dispatch, Unicode
  tables, or result materialization; those remain documented future work
  requiring measurement-driven optimization and approval.

## 19. Files created or modified

Created (new):

- `libraries/re/benchmarks/workloads.py`
- `libraries/re/benchmarks/generators/generate_datasets.py`
- `libraries/re/benchmarks/mojo/regex_benchmark.mojo`
- `libraries/re/benchmarks/python/benchmark_cpython.py`
- `libraries/re/benchmarks/runners/bench_common.py`
- `libraries/re/benchmarks/runners/run_benchmarks.py`
- `libraries/re/benchmarks/runners/validate_results.py`
- `libraries/re/benchmarks/runners/compare_results.py`
- `libraries/re/benchmarks/runners/compare_optimizations.py`
- `libraries/re/benchmarks/runners/measure_memory.py`
- `libraries/re/benchmarks/README.md`
- `libraries/re/benchmarks/results/baseline.json`
- `libraries/re/benchmarks/results/optimized.json`
- `libraries/re/benchmarks/results/memory.json`
- `libraries/re/benchmarks/results/memory_optimized.json`
- `libraries/re/benchmarks/results/baseline_tables.md`
- `libraries/re/benchmarks/results/optimized_tables.md`
- `libraries/re/benchmarks/results/optimized_vs_baseline_tables.md`
- `libraries/re/docs/PERFORMANCE.md`
- `libraries/re/docs/PHASE_5_REPORT.md`

Modified:

- `libraries/re/mojo/mojo_re/engine.mojo`
- `libraries/re/mojo/mojo_re/pattern.mojo`
- `libraries/re/README.md`
- `libraries/re/docs/IMPLEMENTATION.md`

Unchanged/preserved: all Phase 1–4 reports (including
`PHASE_4_REPORT.md`, `CODE_REVIEW.md`, `REVIEW_FINDINGS.md`,
`PHASE_3_REPORT.md`, `PHASE_3_COMPATIBILITY_REPORT.md`), probe files,
`pixi.toml`, `tools/gen_unicode_tables.py`, production modules other than
those listed above, and test suites (including `test_vm.mojo`).

## 20. Git working-tree status

Phase 5 started from branch `main` at `c4042e2` with a clean production tree
and untracked `libraries/re/benchmarks/`. At Phase 5 close (before any
commit/push, which were explicitly out of scope):

- Modified tracked files: `libraries/re/mojo/mojo_re/engine.mojo`,
  `libraries/re/mojo/mojo_re/pattern.mojo`, `libraries/re/README.md`,
  `libraries/re/docs/IMPLEMENTATION.md`.
- New untracked files: `libraries/re/benchmarks/` (harness, README, results)
  and `libraries/re/docs/PERFORMANCE.md`,
  `libraries/re/docs/PHASE_5_REPORT.md`.
- No Phase 1–4 artifact was deleted or reverted; no unrelated working-tree
  changes were introduced; no commit, push, tag, release, root test-runner
  integration, or root README catalog update was made.

The final working-tree check is also recorded in the Phase 5 validation
summary; `__pycache__`/`*.pyc` under `libraries/re` are removed before close.

## 21. Phase 6 readiness assessment

Phase 5 produced a deterministic, reproducible harness, a correctness-gated
185-workload timing corpus, 11 memory cases, recorded machine-readable
results, honest bottleneck analysis, and one justified, compatibility-verified
optimization. Validation gates passed and no in-scope correctness regression
exists. Performance limitations and slow areas are documented explicitly
rather than overstated. Phase 6 (release preparation and publication) can
proceed after review/approval; publication is not started here.

**PHASE 5 COMPLETE — READY FOR PHASE 6**
