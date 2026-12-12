# PyroMojo Difflib v0.1.0 — Performance Report

- **Scope:** native Mojo `libraries/difflib` vs CPython 3.12.3 standard-library `difflib`
- **Toolchains:** Mojo 1.2.0 (`2016d0cd`), CPython 3.12.3
- **Baseline:** 81 deterministic workloads, 3 independent runs × 7 samples, 5 warm-ups per run
- **Machine-readable results:** [`results/baseline.json`](results/baseline.json)
- **Generated tables:** [`results/baseline_tables.md`](results/baseline_tables.md)
- **Pixi:** unavailable in the benchmark shell; no Pixi solve/install was performed

---

## A. Executive summary

Performance is strongly workload-dependent. The native implementation is not
uniformly faster than CPython, and the difference is dominated by one design
choice: the generic anchor/frequency index uses insertion-ordered lists with
linear equality lookup, so its cost grows with the number of **distinct**
values in sequence `b`.

Measured, on this host and these workloads:

- **Native is much faster when distinct-value counts stay small.** `ratio` was
  19–48× faster (median 26×), `real_quick_ratio` 5×, `quick_ratio` 4×,
  `get_close_matches` 4.4–6.5×, grouped opcodes 13.6× median, and near-identical
  or repetitive matcher operations 14–48×. Reuse (`set_seq1` + operation with a
  fixed `b`) was 46–48× faster for blocks/opcodes/grouped/ratio/find.
- **Native is much slower when sequences contain many distinct values.**
  Construction on 10,000 all-distinct elements took 40.4 ms vs 1.33 ms
  `find` 65.7 ms vs 3.59 ms (0.05×); matching blocks 240 ms vs
  20.4 ms (0.09×). Text diffs on distinct line identifiers were 0.02–0.47×.
  The high-entropy scaling series grows roughly 3.8–5.1× per doubling of `n`
  (quadratic) while CPython grows ≈2×.
- **The same-size contrast is decisive.** On 10,000 elements, construction took
  137.6 µs for a 4-symbol repetitive input and 40.37 ms for an all-distinct
  input — about 293× more for the same length. The distinct count, not length
  alone, is the controlling variable.
- **Caching is not a problem.** Native cached `get_matching_blocks` /
  `get_opcodes` returned copies but still completed in 32–141 ns, roughly
  comparable to CPython's cached references (145–168 ns).

**Optimization decision:** none was implemented in Phase 5. The bottleneck is
the generic linear index required by the Mojo 1.2.0 `Dict` ownership limitation;
a safe fix needs concrete-type specialization or a different generic key
strategy. That is an architectural change with API/ownership risk, so it is
explicitly deferred to a future phase with profiling and full differential
re-validation. The validated implementation is retained unchanged.

## B. Environment

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| Memory | 14.8 GiB |
| OS | Linux-7.0.0-28-generic-x86_64-with-glibc2.39 |
| Kernel | 7.0.0-28-generic |
| Mojo | Mojo 1.2.0 (2016d0cd) |
| Mojo build | `mojo build` default (`-O3`), no extra flags |
| CPython | 3.12.3 (`/usr/bin/python3.12`) |
| Pixi | unavailable in the benchmark shell; no solve/install performed |
| Runs | 3 |
| Samples | 21 (7 per run) |
| Warm-ups per run | 5 |
| Driver wall time | 185.7 s |
| Timestamp (UTC) | 2026-12-12T05:34:22.550368+00:00 |

Process-level peak RSS for one full-dataset run (largest workload: 20,000
elements), measured with `scripts/measure_memory.py` in fresh processes:

| Implementation | Peak RSS |
|---|---:|
| Mojo 1.2.0 | 17,704 KiB (≈17.3 MiB) |
| CPython 3.12.3 | 40,304 KiB (≈39.4 MiB) |

These are process high-water marks for the whole dataset, not per-workload
figures, and they include dataset parsing and the largest input. They are
reported as indicative only.

## C. Methodology

**Datasets.** `scripts/workloads.py` generates every input deterministically
with a small Lehmer generator and per-workload seeds. It serializes one binary
file that both drivers read, so the two implementations receive byte-identical
inputs. Generation, process startup, and I/O are outside the timed region.

**Workload matrix.** 81 workloads cover every supported public API category:
construction, `find_longest_match`, `get_matching_blocks`, `get_opcodes`,
`get_grouped_opcodes`, the three ratios, `get_close_matches`, `unified_diff`,
and `context_diff`. Patterns include identical, near-identical, completely
different, repetitive, high-entropy, autojunk-popular, unbalanced, long
common prefix/suffix, many small edits, large inserted blocks, reordered lines,
different lengths, CRLF/missing-newline text, Unicode close matches, and junk
callbacks. Sizes are 64–128 (small), 1,000–5,000 (medium), and 10,000–20,000
(large), with a dedicated 2,000/4,000/8,000/16,000 high-entropy scaling series.

**Scenarios.** `cold` constructs a new matcher and includes `b` preprocessing
per operation. `reuse` constructs once, keeps `b` fixed, and alternates
`set_seq1` between two prebuilt `a` sequences before each operation. `cached`
primes the cache and times repeated calls with no change. Text and
close-match APIs are `cold` only, because they construct their own matchers.

**Timing.** Each driver self-times with a monotonic nanosecond clock
(`perf_counter_ns`). Each run performs 5 warm-up loops and 7 timed samples; each
sample repeats the operation a fixed number of times (`reps`) chosen per
workload and shared by both implementations. The orchestrator runs the drivers
3 times and pools 21 samples. It reports the pooled median, min, max,
quartiles/IQR, and coefficient of variation. Speedup is
`CPython median ÷ Mojo median`; values above 1 mean Mojo is faster.

**Correctness.** Before timing, every workload is validated exactly against
CPython 3.12.3 through the existing differential CLIs: matching blocks,
opcodes, grouped opcodes, ratios (exact `Float64` equality), close-match
ordering/results, and diff lines. The two timing drivers also must agree on
per-workload checksums. All 81 workloads passed (`exact` in every table row).

**Fairness.** Python's generators (`get_grouped_opcodes`, `unified_diff`,
`context_diff`) are materialized to lists so both sides produce an in-memory
result. The `reuse` scenario alternates two distinct `a` objects; otherwise
CPython's `set_seq1` identity check (`if a is self.a: return`) would skip
recomputation and unfairly favor CPython. Both drivers use the same `reps` and
the same dataset.

## D. Baseline results

### Category summary

| Category | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster |
|---|---:|---:|---:|---:|---:|---:|
| `construct` | 12 | 0.12× | 0.02× | 13.24× | 5 | 7 |
| `find` | 17 | 0.37× | 0.03× | 48.22× | 7 | 10 |
| `blocks` | 12 | 1.68× | 0.06× | 48.13× | 6 | 6 |
| `opcodes` | 7 | 1.03× | 0.07× | 46.91× | 4 | 3 |
| `grouped` | 4 | 13.63× | 0.07× | 46.91× | 3 | 1 |
| `ratio` | 4 | 26.33× | 18.99× | 48.28× | 4 | 0 |
| `quick_ratio` | 4 | 4.01× | 0.07× | 12.71× | 3 | 1 |
| `real_quick_ratio` | 3 | 5.02× | 0.03× | 6.72× | 2 | 1 |
| `close` | 5 | 5.78× | 4.41× | 6.50× | 5 | 0 |
| `unified` | 9 | 0.24× | 0.02× | 6.11× | 2 | 7 |
| `context` | 4 | 0.22× | 0.02× | 6.59× | 1 | 3 |

The median is over the listed workloads only; each category mixes sizes,
scenarios, and entropy, so read the detailed rows before drawing conclusions.

### Matcher construction / B preprocessing (`construct`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `construct-identical-small` | 64×64 | cold | 200 | 4.4 µs | 1.2 µs | 3.56× | 3.1% | 78.3% | exact |
| `construct-identical-medium` | 1000×1000 | cold | 20 | 59.5 µs | 4.5 µs | 13.24× | 4.5% | 85.0% | exact |
| `construct-repetitive-large` | 10000×10000 | cold | 1 | 584.7 µs | 137.6 µs | 4.25× | 4.5% | 22.9% | exact |
| `construct-high-entropy-large` | 10000×10000 | cold | 1 | 1.33 ms | 40.37 ms | 0.03× | 4.6% | 3.7% | exact |
| `construct-high-entropy-medium` | 4000×4000 | cold | 5 | 523.9 µs | 6.65 ms | 0.08× | 4.2% | 4.5% | exact |
| `construct-popular-large` | 500×5000 | cold | 5 | 660.9 µs | 6.66 ms | 0.10× | 7.7% | 6.2% | exact |
| `construct-unbalanced-medium` | 200×4000 | cold | 5 | 252.0 µs | 144.0 µs | 1.75× | 2.5% | 8.7% | exact |
| `construct-junk-medium` | 1000×1000 | cold | 20 | 62.1 µs | 13.8 µs | 4.49× | 7.5% | 7.5% | exact |
| `scale-construct-high-entropy-2000` | 2000×2000 | cold | 1 | 242.6 µs | 1.76 ms | 0.14× | 26.0% | 8.7% | exact |
| `scale-construct-high-entropy-4000` | 4000×4000 | cold | 1 | 489.6 µs | 6.70 ms | 0.07× | 25.9% | 3.2% | exact |
| `scale-construct-high-entropy-8000` | 8000×8000 | cold | 1 | 1.12 ms | 26.04 ms | 0.04× | 3.4% | 1.2% | exact |
| `scale-construct-high-entropy-16000` | 16000×16000 | cold | 1 | 2.14 ms | 103.62 ms | 0.02× | 8.0% | 3.4% | exact |

### find_longest_match (`find`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `find-identical-small-cold` | 64×64 | cold | 100 | 98.0 µs | 33.9 µs | 2.89× | 1.1% | 2.9% | exact |
| `find-repetitive-large-cold` | 10000×10000 | cold | 1 | 2.85 ms | 159.2 µs | 17.89× | 2.8% | 12.2% | exact |
| `find-near-medium-cold` | 1000×1000 | cold | 10 | 179.1 µs | 12.6 µs | 14.20× | 4.1% | 5.4% | exact |
| `find-near-medium-reuse` | 1000×1000 | reuse | 10 | 115.4 µs | 2.4 µs | 48.22× | 1.9% | 2.7% | exact |
| `find-different-medium-cold` | 1000×1000 | cold | 10 | 173.0 µs | 8.0 µs | 21.67× | 2.0% | 5.3% | exact |
| `find-high-entropy-medium-cold` | 4000×4000 | cold | 3 | 1.42 ms | 10.58 ms | 0.13× | 4.6% | 2.2% | exact |
| `find-high-entropy-large-cold` | 10000×10000 | cold | 1 | 3.59 ms | 65.66 ms | 0.05× | 2.6% | 3.5% | exact |
| `find-high-entropy-xlarge-cold` | 20000×20000 | cold | 1 | 7.42 ms | 252.82 ms | 0.03× | 72.4% | 4.8% | exact |
| `find-prefix-medium-cold` | 1000×1000 | cold | 10 | 296.9 µs | 778.3 µs | 0.38× | 3.6% | 0.7% | exact |
| `find-suffix-medium-cold` | 1000×1000 | cold | 10 | 309.2 µs | 902.2 µs | 0.34× | 2.2% | 0.9% | exact |
| `find-unbalanced-medium-cold` | 200×4000 | cold | 3 | 272.7 µs | 142.8 µs | 1.91× | 1.0% | 1.7% | exact |
| `find-block-insert-medium-cold` | 1000×1250 | cold | 10 | 385.6 µs | 1.05 ms | 0.37× | 2.1% | 5.6% | exact |
| `find-junk-medium-cold` | 1000×1000 | cold | 10 | 172.4 µs | 17.2 µs | 10.00× | 5.7% | 7.6% | exact |
| `scale-find-high-entropy-2000` | 2000×2000 | cold | 1 | 680.3 µs | 2.80 ms | 0.24× | 5.0% | 5.3% | exact |
| `scale-find-high-entropy-4000` | 4000×4000 | cold | 1 | 1.42 ms | 10.54 ms | 0.13× | 11.2% | 2.5% | exact |
| `scale-find-high-entropy-8000` | 8000×8000 | cold | 1 | 2.84 ms | 41.21 ms | 0.07× | 2.2% | 1.0% | exact |
| `scale-find-high-entropy-16000` | 16000×16000 | cold | 1 | 5.84 ms | 163.42 ms | 0.04× | 12.1% | 1.0% | exact |

### get_matching_blocks (`blocks`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `blocks-identical-small-cold` | 64×64 | cold | 100 | 99.2 µs | 35.8 µs | 2.77× | 2.5% | 3.1% | exact |
| `blocks-near-medium-cold` | 1000×1000 | cold | 10 | 293.8 µs | 13.5 µs | 21.71× | 3.6% | 12.2% | exact |
| `blocks-near-medium-reuse` | 1000×1000 | reuse | 10 | 173.7 µs | 3.6 µs | 48.13× | 1.1% | 1.1% | exact |
| `blocks-near-medium-cached` | 1000×1000 | cached | 10 | 168 ns | 34 ns | 4.95× | 37.5% | 2.9% | exact |
| `blocks-many-edits-medium-cold` | 1000×1000 | cold | 10 | 5.78 ms | 10.02 ms | 0.58× | 4.1% | 4.7% | exact |
| `blocks-many-edits-medium-cached` | 1000×1000 | cached | 10 | 155 ns | 40 ns | 3.87× | 9.7% | 7.5% | exact |
| `blocks-high-entropy-large-cold` | 10000×10000 | cold | 1 | 20.40 ms | 239.95 ms | 0.09× | 14.1% | 3.1% | exact |
| `blocks-repetitive-large-cold` | 10000×10000 | cold | 1 | 2.86 ms | 159.7 µs | 17.93× | 22.8% | 5.9% | exact |
| `scale-blocks-high-entropy-2000` | 2000×2000 | cold | 1 | 2.70 ms | 7.32 ms | 0.37× | 2.3% | 4.0% | exact |
| `scale-blocks-high-entropy-4000` | 4000×4000 | cold | 1 | 6.28 ms | 31.17 ms | 0.20× | 1.8% | 1.9% | exact |
| `scale-blocks-high-entropy-8000` | 8000×8000 | cold | 1 | 16.01 ms | 159.13 ms | 0.10× | 1.3% | 2.2% | exact |
| `scale-blocks-high-entropy-16000` | 16000×16000 | cold | 1 | 33.83 ms | 609.58 ms | 0.06× | 5.6% | 2.0% | exact |

### get_opcodes (`opcodes`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `opcodes-near-medium-cold` | 1000×1000 | cold | 10 | 291.3 µs | 15.3 µs | 19.07× | 7.9% | 2.5% | exact |
| `opcodes-near-medium-reuse` | 1000×1000 | reuse | 10 | 174.5 µs | 3.7 µs | 46.91× | 5.2% | 2.7% | exact |
| `opcodes-near-medium-cached` | 1000×1000 | cached | 10 | 155 ns | 32 ns | 4.85× | 7.8% | 6.2% | exact |
| `opcodes-many-edits-medium-cold` | 1000×1000 | cold | 10 | 5.75 ms | 9.91 ms | 0.58× | 3.7% | 2.3% | exact |
| `opcodes-many-edits-medium-cached` | 1000×1000 | cached | 10 | 145 ns | 141 ns | 1.03× | 11.7% | 10.6% | exact |
| `opcodes-block-insert-medium-cold` | 1000×1250 | cold | 10 | 540.7 µs | 1.34 ms | 0.40× | 4.1% | 1.9% | exact |
| `opcodes-many-edits-large-cold` | 10000×10000 | cold | 1 | 57.48 ms | 843.56 ms | 0.07× | 8.0% | 2.1% | exact |

### get_grouped_opcodes (`grouped`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `grouped-near-medium-cold` | 1000×1000 | cold | 10 | 293.7 µs | 14.1 µs | 20.82× | 2.4% | 8.1% | exact |
| `grouped-near-medium-reuse` | 1000×1000 | reuse | 10 | 176.4 µs | 3.8 µs | 46.91× | 2.3% | 0.3% | exact |
| `grouped-near-medium-cached` | 1000×1000 | cached | 10 | 800 ns | 124 ns | 6.45× | 2.5% | 4.8% | exact |
| `grouped-many-edits-large-cold` | 10000×10000 | cold | 1 | 57.70 ms | 840.82 ms | 0.07× | 9.7% | 2.7% | exact |

### ratio (`ratio`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `ratio-identical-medium-cold` | 1000×1000 | cold | 20 | 277.5 µs | 9.0 µs | 30.74× | 1.3% | 2.1% | exact |
| `ratio-near-medium-cold` | 1000×1000 | cold | 20 | 301.7 µs | 15.9 µs | 18.99× | 47.0% | 6.8% | exact |
| `ratio-near-medium-reuse` | 1000×1000 | reuse | 20 | 173.5 µs | 3.6 µs | 48.28× | 2.8% | 0.4% | exact |
| `ratio-different-medium-cold` | 1000×1000 | cold | 20 | 178.1 µs | 8.1 µs | 21.92× | 9.5% | 3.3% | exact |

### quick_ratio (`quick_ratio`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `quick-identical-medium-cold` | 1000×1000 | cold | 40 | 172.8 µs | 13.6 µs | 12.71× | 2.9% | 2.0% | exact |
| `quick-near-medium-cold` | 1000×1000 | cold | 40 | 174.1 µs | 36.1 µs | 4.83× | 2.5% | 2.7% | exact |
| `quick-near-medium-reuse` | 1000×1000 | reuse | 40 | 73.3 µs | 22.9 µs | 3.20× | 1.4% | 3.6% | exact |
| `quick-high-entropy-medium-cold` | 4000×4000 | cold | 10 | 1.06 ms | 15.02 ms | 0.07× | 44.0% | 1.6% | exact |

### real_quick_ratio (`real_quick_ratio`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `realquick-near-medium-cold` | 1000×1000 | cold | 100 | 61.4 µs | 9.1 µs | 6.72× | 2.1% | 18.9% | exact |
| `realquick-near-medium-reuse` | 1000×1000 | reuse | 100 | 445 ns | 89 ns | 5.02× | 1.2% | 0.7% | exact |
| `realquick-high-entropy-large-cold` | 10000×10000 | cold | 1 | 1.33 ms | 40.33 ms | 0.03× | 5.5% | 0.7% | exact |

### get_close_matches (`close`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `close-small-10` | 10 cand × 5 cp | cold | 50 | 69.3 µs | 10.7 µs | 6.50× | 2.5% | 1.1% | exact |
| `close-medium-100` | 100 cand × 7 cp | cold | 3 | 613.1 µs | 123.6 µs | 4.96× | 2.4% | 2.3% | exact |
| `close-large-500` | 500 cand × 9 cp | cold | 1 | 3.98 ms | 904.3 µs | 4.41× | 2.1% | 1.8% | exact |
| `close-duplicates` | 23 cand × 5 cp | cold | 3 | 146.9 µs | 24.4 µs | 6.02× | 3.0% | 1.1% | exact |
| `close-unicode` | 24 cand × 5 cp | cold | 3 | 116.2 µs | 20.1 µs | 5.78× | 2.4% | 1.2% | exact |

### unified_diff (`unified`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `unified-identical-medium` | 1000×1000 | cold | 2 | 372.3 µs | 2.13 ms | 0.17× | 3.0% | 2.3% | exact |
| `unified-small-changes-medium` | 1000×1000 | cold | 2 | 379.7 µs | 62.2 µs | 6.11× | 2.0% | 7.7% | exact |
| `unified-insertions-medium` | 1000×1200 | cold | 2 | 556.4 µs | 3.20 ms | 0.17× | 3.1% | 3.8% | exact |
| `unified-deletions-medium` | 1000×700 | cold | 2 | 404.4 µs | 1.53 ms | 0.27× | 2.2% | 4.3% | exact |
| `unified-reordered-medium` | 1000×1000 | cold | 2 | 913.6 µs | 3.73 ms | 0.24× | 3.6% | 3.3% | exact |
| `unified-block-change-large` | 10000×12000 | cold | 1 | 5.61 ms | 268.94 ms | 0.02× | 9.2% | 2.2% | exact |
| `unified-different-lengths-medium` | 1000×1500 | cold | 2 | 472.0 µs | 3.70 ms | 0.13× | 1.4% | 2.2% | exact |
| `unified-repetitive-large` | 10000×10000 | cold | 1 | 2.58 ms | 477.1 µs | 5.41× | 2.7% | 4.2% | exact |
| `unified-crlf-medium` | 500×500 | cold | 2 | 715.1 µs | 1.51 ms | 0.47× | 2.4% | 2.0% | exact |

### context_diff (`context`)

| Workload | Size | Scenario | Reps | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `context-small-changes-medium` | 1000×1000 | cold | 2 | 401.8 µs | 60.9 µs | 6.59× | 1.8% | 4.5% | exact |
| `context-insertions-medium` | 1000×1200 | cold | 2 | 560.0 µs | 3.18 ms | 0.18× | 2.4% | 2.8% | exact |
| `context-reordered-medium` | 1000×1000 | cold | 2 | 977.2 µs | 3.71 ms | 0.26× | 7.7% | 1.5% | exact |
| `context-block-change-large` | 10000×12000 | cold | 1 | 5.54 ms | 264.47 ms | 0.02× | 3.5% | 2.9% | exact |

## E. Scaling analysis

The high-entropy scaling series isolates the index cost. Doubling `n` from
2,000 to 16,000 multiplies CPython time by about 2× per step (near-linear) but
multiplies Mojo time by about 3.8–4.0× per step (quadratic). The same pattern
appears in construction, `find_longest_match`, and matching blocks.

### `construct` on high-entropy sequences

| Elements | CPython | Mojo | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 2000 | 242.6 µs | 1.76 ms | 0.14× | — | — |
| 4000 | 489.6 µs | 6.70 ms | 0.07× | 2.02× | 3.81× |
| 8000 | 1.12 ms | 26.04 ms | 0.04× | 2.28× | 3.89× |
| 16000 | 2.14 ms | 103.62 ms | 0.02× | 1.92× | 3.98× |

### `find` on high-entropy sequences

| Elements | CPython | Mojo | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 2000 | 680.3 µs | 2.80 ms | 0.24× | — | — |
| 4000 | 1.42 ms | 10.54 ms | 0.13× | 2.08× | 3.77× |
| 8000 | 2.84 ms | 41.21 ms | 0.07× | 2.00× | 3.91× |
| 16000 | 5.84 ms | 163.42 ms | 0.04× | 2.06× | 3.97× |

### `blocks` on high-entropy sequences

| Elements | CPython | Mojo | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 2000 | 2.70 ms | 7.32 ms | 0.37× | — | — |
| 4000 | 6.28 ms | 31.17 ms | 0.20× | 2.33× | 4.26× |
| 8000 | 16.01 ms | 159.13 ms | 0.10× | 2.55× | 5.10× |
| 16000 | 33.83 ms | 609.58 ms | 0.06× | 2.11× | 3.83× |

**Entropy effect at fixed size.** At 10,000 elements, construction takes
137.6 µs for a repetitive 4-symbol input and 40.37 ms for an all-distinct input
(≈293×); `find` takes 159.2 µs vs 65.66 ms (≈412×); blocks 159.7 µs vs 240 ms
(≈1,503×). Length alone does not explain the difference.

**Imbalance.** The unbalanced workload (`a` = 200, `b` = 4,000) remains faster
than CPython for `find` (1.91×) and construction (1.75×) because only the
smaller `a` drives per-element lookups, while `b` has a modest distinct count.

**Edit density.** Many-small-edits workloads are slower in Mojo at medium size
(0.58× for blocks/opcodes) because they still contain many distinct values and
force full matching-block searches. Repetitive text at 10,000 lines is faster
(5.41×) for the same reason.

## F. Bottleneck analysis

**Confirmed by measurement.**

1. **Distinct-value count controls construction and matching cost.** The
   same-size repetitive/high-entropy contrast and the ~4× per-doubling scaling
   are direct evidence of an O(`n` × distinct) factor in the native index.
2. **Construction alone is quadratic.** The `construct` scaling series performs
   no `find`; it still grows ~3.8–4.0× per doubling. This localizes part of the
   cost to `_rebuild_b_index` (frequency counting, junk/popular classification,
   and anchor insertion).
3. **`find_longest_match` adds another quadratic term.** The `find` series is
   slower than `construct` at every size and grows at the same ~4× rate,
   consistent with `b2j.slot(value)` scanning the key list for each element of
   `a`.
4. **Text APIs inherit the index cost.** Diffs over distinct line identifiers
   are 0.02–0.47×; the repetitive 10,000-line diff is 5.41× faster. The
   formatting itself is not the differentiator; the matcher is.
5. **Caching is cheap.** Native cached blocks/opcodes return copies but cost
   32–141 ns at 1,000 elements; the cached many-edits opcode case is ~1.03×
   (parity). Copying the result is not a significant bottleneck at these sizes.
6. **Reuse is a native strength.** With `b` fixed and `a` replaced, matcher
   operations are 46–48× faster; the native matcher does not pay Python-level
   matching costs.

**Hypotheses not directly profiled.** No sampling profiler for Mojo was
available, so the attribution inside `_rebuild_b_index` and `find_longest_match`
is inferred from operation-level isolation and scaling rather than from
instruction samples. The linear `slot` scans in `_PositionIndex` and
`_CountIndex` are the most likely dominant term; the DP length map also uses a
linear count index, but for all-distinct inputs each row holds very few keys, so
it is unlikely to explain the magnitude. String allocation in text formatting
and close matching contributes, but the repetitive-vs-distinct text contrast
shows it is secondary to the index.

## G. Optimization results

**No optimization was implemented in Phase 5.** The validated implementation and
its baseline are retained unchanged.

Why not:

- The dominant cost is the generic linear index. The implementation notes
  document that Mojo 1.2.0's generic `Dict` consumes lookup keys in a way that
  fails the ownership checker for a generic `T`, which is why the linear index
  exists.
- A narrowly scoped fix is not available without changing the generic contract
  or adding concrete-type specialization. For example, a hash index specialized
  for `Int` and `String` could restore near-linear behavior, but it would
  duplicate the index implementation, risk behavioral drift, and require the
  full differential campaign to be re-run. That is an architectural change, not
  a low-risk tuning patch.
- Changing the DP length map from the linear count index to `Dict[Int, Int]`
  would be safe in isolation (the key is concrete), but the scaling evidence
  shows the anchor index dominates, so the expected end-to-end benefit is small.
  It is not worth changing validated code for an unmeasured gain.

A future phase should first add a Mojo profiling method (e.g., `perf` sampling
of the compiled binary) to confirm the split between index construction,
anchor lookup, DP updates, and allocation, then specialize the index for the
concrete element types actually used by the public APIs while preserving the
generic fallback.

## H. Limitations

- **Host variability.** The laptop occasionally enters a slower CPU-frequency
  or scheduling mode. The stability table lists workloads whose per-run medians
  vary by more than 1.5×. The pooled median is robust, but absolute speedups for
  sub-millisecond native operations should be read with roughly a 1.5–2× band.
- **No Mojo sampling profiler.** Bottleneck attribution is by operation-level
  experiments and scaling, not instruction-level samples.
- **Process-level memory only.** Peak RSS is a high-water mark for the full
  dataset, not per-workload; allocator behavior may differ between workloads.
- **CPython reference is pure Python.** `difflib` has no C accelerator, so the
  comparison is native Mojo vs the pure-Python reference, which is the intended
  behavioral authority.
- **Fixed repetition counts.** `reps` is chosen per workload and shared by both
  implementations to keep repetition mechanics identical; it is not adaptively
  tuned to a target duration.
- **Size caps.** High-entropy workloads stop at 20,000 elements to keep the
  quadratic native path within a practical runtime; low-entropy and scaling
  series cover up to 16,000. The 50,000-element upper bound in the workload plan
  was not used for high-entropy inputs for this reason.
- **Text line identity.** Text benchmarks use distinct integer line identifiers
  for the high-entropy cases and a small repeating alphabet for the repetitive
  cases; real source text falls somewhere between.
- **Pixi.** Pixi was unavailable, so the lockfile was not solved or
  re-validated in this phase.

## I. Recommendations

Priority order:

1. **Specialize the keyed index for concrete element types** (`Int`, `String`,
   and the one-codepoint String used by close matching) behind the existing
   generic API, or establish a verified generic hash-key strategy under the
   Mojo ownership rules. This is the single change most likely to remove the
   high-distinct quadratic behavior. Re-run the full differential suite and this
   benchmark before and after.
2. **Add a Mojo profiling method** (e.g., `perf record`/`perf stat` on the
   compiled benchmark binary, if permissions allow) to quantify construction
   vs lookup vs DP vs allocation before and after the index change.
3. **Revisit result-copy semantics only if profiling shows it matters.** Native
   cached accessors return copies; measured cost was small at 1,000 elements,
   but a cached opcode list with many edits could matter at larger sizes.
4. **Benchmark at 50,000 elements after the index fix** to confirm linear
   scaling and to keep the workload matrix within its stated upper bound.
5. **Re-run on a stable host** (fixed CPU governor, no competing load) before
   publishing any speedup claim; keep the per-run medians and IQR alongside the
   headline medians.
6. **Add per-workload memory measurement** if a reliable allocator/peak-RSS
   tool becomes available; the current figure is process-level only.

Do not read the category medians as universal claims. The measured conclusions
are scoped to these workloads, this host, and these toolchains: the native
implementation is substantially faster when distinct-value counts are small,
and substantially slower when they are large, with the crossover driven by the
linear anchor/frequency index.
