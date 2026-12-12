# Difflib benchmark tables

## Environment

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| Memory | 14.8 GiB |
| OS | Linux-7.0.0-28-generic-x86_64-with-glibc2.39 |
| Kernel | 7.0.0-28-generic |
| Mojo | Mojo 1.2.0 (2016d0cd) |
| Mojo build | mojo build default (-O3), no extra flags |
| CPython | 3.12.3 |
| Pixi | unavailable in the benchmark shell; no solve/install performed |
| Runs | 3 |
| Samples | 21 (7 per run) |
| Warm-ups per run | 5 |
| Driver wall time | 185.7 s |
| Timestamp (UTC) | 2026-12-12T05:34:22.550368+00:00 |

## Category summary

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

Speedup is CPython median ÷ Mojo median for the same workload; values above 1 mean Mojo is faster. The table aggregates only the workloads listed below.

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

## Scaling analysis (high-entropy sequences)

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

## Measurement stability

Each workload was measured in independent driver runs (one process per run). The table lists workloads whose per-run medians vary by more than 1.5×, which indicates CPU-frequency, scheduling, or Python GC outliers rather than a different algorithm. The headline medians pool all samples, so they remain robust; the run medians show the between-run spread.

| Workload | CPython run medians | Mojo run medians |
|---|---|---|
| `construct-identical-small` | 906.2 µs, 877.6 µs, 886.0 µs | 249.5 µs, 237.9 µs, 440.5 µs |
| `construct-identical-medium` | 1.24 ms, 1.19 ms, 1.17 ms | 89.8 µs, 88.1 µs, 170.0 µs |
| `blocks-near-medium-cached` | 1.5 µs, 2.3 µs, 1.5 µs | 341 ns, 331 ns, 340 ns |
| `ratio-near-medium-cold` | 9.20 ms, 5.84 ms, 5.96 ms | 298.9 µs, 320.3 µs, 317.7 µs |
| `ratio-different-medium-cold` | 5.29 ms, 3.47 ms, 3.61 ms | 162.5 µs, 165.4 µs, 153.4 µs |

All correctness statuses are `exact`: every workload was validated against CPython 3.12.3 before timing (blocks, opcodes, grouped opcodes, ratios, close-match results, and diff lines).
