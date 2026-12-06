# PyroMojo Bisect v0.1.0 — Performance Benchmark Report

## Environment

- Host: `sunny-IdeaPad-Gaming-3-15ARH7`; architecture: `x86_64`; logical CPUs: 16
- CPU: AMD Ryzen 7 6800H with Radeon Graphics
- RAM snapshot at initial pre-run inspection: total 15528948 kB; available 5355204 kB. A post-run snapshot showed 5774236 kB available.
- OS/platform: Ubuntu 24.04.5 LTS (Noble Numbat), Linux kernel 7.0.0-28-generic; `Linux-7.0.0-28-generic-x86_64-with-glibc2.39`
- Mojo: Mojo 1.2.0 (2016d0cd); Python: 3.12.3 | packaged by conda-forge | (main, Apr 15 2024, 18:38:13) [GCC 12.3.0]; Pixi: 0.86.0
- Reference: CPython 3.12.3 `bisect`; all four function identities verified against `_bisect`.

## Methodology

- Existing full Pixi benchmark task; 90 records (30 search, 60 insertion). Search sizes 10/1,000/100,000; insertion sizes 10/1,000/10,000; five deterministic distributions; 3 warmups and 15 recorded samples per case; seed base 20261207.
- Search: 512 queries per sample. Repeated insertion: 128 insertions per sample. Single insertion: one insertion per sample, selected from a 512-query pool. The JSON `query_count=512` for single insertion is the pool size, not timed operations.
- Both implementations receive the same generated inputs. Input/query generation, process startup, Mojo build/protocol, and list setup/copying are outside timed regions. Copies are excluded symmetrically.
- Timing uses `perf_counter_ns`. Mojo search uses a compiled loop plus Int64 checksum; CPython uses a generator expression consumed by `sum`. Caller-loop and aggregation overhead differ, so ratios are batch-workload comparisons, not isolated call/algorithm latency.
- All 90 records report passed correctness gates. Search indices and unchanged input, insertion indices/final lists, and timed checksums were compared outside timed regions. Repeated insertion gates cover all 128 query operations. For single insertion, the harness checks the final selected sample query/result, not all 18 queries selected across timed samples; this is an existing harness limitation.
- Tables include medians, min/max sample values, sample CV (sample standard deviation / sample mean), and Python median divided by Mojo median. Ratio >1 means shorter Mojo batch in this run; <1 means shorter Python batch.

## Search results

### `bisect_left`
512 queries per batch.
| Size | Distribution | Timed ops / batch | Mojo median [min–max] ns | Python median [min–max] ns | Batch speedup | CV Mojo / Python |
|---:|---|---:|---:|---:|---:|---:|
| 10 | beginning | 512 | 4,037 [4,027–4,038] | 31,249 [31,189–31,359] | 7.74× | 0.1% / 0.2% |
| 10 | duplicate-heavy | 512 | 3,907 [3,897–3,937] | 32,842 [32,762–32,933] | 8.41× | 0.3% / 0.1% |
| 10 | end | 512 | 3,406 [3,396–3,407] | 27,442 [27,401–27,652] | 8.06× | 0.1% / 0.2% |
| 10 | middle | 512 | 3,356 [3,346–3,357] | 26,340 [26,309–26,440] | 7.85× | 0.1% / 0.1% |
| 10 | random | 512 | 3,707 [3,707–3,727] | 31,349 [31,239–34,235] | 8.46× | 0.1% / 2.7% |
| 1,000 | beginning | 512 | 8,005 [7,995–8,065] | 50,886 [50,845–56,736] | 6.36× | 0.3% / 2.9% |
| 1,000 | duplicate-heavy | 512 | 8,155 [8,145–8,206] | 57,619 [55,344–64,291] | 7.07× | 0.2% / 4.2% |
| 1,000 | end | 512 | 7,535 [7,524–7,544] | 50,154 [50,094–50,535] | 6.66× | 0.1% / 0.2% |
| 1,000 | middle | 512 | 7,374 [7,364–7,394] | 52,739 [49,403–80,712] | 7.15× | 0.1% / 14.7% |
| 1,000 | random | 512 | 8,156 [8,136–8,196] | 60,123 [58,129–75,563] | 7.37× | 0.2% / 7.1% |
| 100,000 | beginning | 512 | 13,385 [13,305–13,396] | 66,706 [66,585–92,113] | 4.98× | 0.2% / 9.6% |
| 100,000 | duplicate-heavy | 512 | 13,746 [13,705–14,067] | 116,179 [112,933–131,357] | 8.45× | 0.6% / 4.5% |
| 100,000 | end | 512 | 13,696 [13,635–20,679] | 70,233 [70,202–75,331] | 5.13× | 13.7% / 1.9% |
| 100,000 | middle | 512 | 13,605 [13,576–13,636] | 125,055 [124,545–128,331] | 9.19× | 0.1% / 0.9% |
| 100,000 | random | 512 | 13,946 [13,706–20,088] | 117,701 [115,418–150,454] | 8.44× | 11.2% / 7.5% |

### `bisect_right`
512 queries per batch.
| Size | Distribution | Timed ops / batch | Mojo median [min–max] ns | Python median [min–max] ns | Batch speedup | CV Mojo / Python |
|---:|---|---:|---:|---:|---:|---:|
| 10 | beginning | 512 | 4,539 [4,528–9,879] | 27,692 [27,652–38,472] | 6.10× | 28.2% / 9.8% |
| 10 | duplicate-heavy | 512 | 4,037 [4,027–4,058] | 28,373 [28,324–28,534] | 7.03× | 0.3% / 0.2% |
| 10 | end | 512 | 3,677 [3,666–3,687] | 25,758 [25,718–25,859] | 7.01× | 0.2% / 0.2% |
| 10 | middle | 512 | 4,528 [4,518–4,529] | 28,223 [28,193–28,343] | 6.23× | 0.1% / 0.1% |
| 10 | random | 512 | 4,198 [4,178–4,268] | 29,486 [29,165–41,228] | 7.02× | 0.7% / 12.4% |
| 1,000 | beginning | 512 | 12,524 [12,513–12,574] | 84,610 [43,171–97,734] | 6.76× | 0.1% / 20.7% |
| 1,000 | duplicate-heavy | 512 | 12,784 [12,774–12,814] | 110,819 [53,291–151,225] | 8.67× | 0.1% / 33.3% |
| 1,000 | end | 512 | 10,931 [10,921–10,941] | 44,214 [44,083–59,331] | 4.04× | 0.1% / 8.4% |
| 1,000 | middle | 512 | 13,365 [13,355–13,375] | 48,401 [48,351–52,739] | 3.62× | 0.0% / 2.3% |
| 1,000 | random | 512 | 13,004 [12,934–13,015] | 58,750 [54,984–71,815] | 4.52× | 0.2% / 7.4% |
| 100,000 | beginning | 512 | 23,263 [23,244–27,041] | 60,093 [60,053–66,866] | 2.58× | 4.2% / 2.9% |
| 100,000 | duplicate-heavy | 512 | 32,221 [32,050–32,331] | 107,934 [103,124–125,526] | 3.35× | 0.2% / 5.6% |
| 100,000 | end | 512 | 21,881 [21,861–21,901] | 62,427 [62,387–69,902] | 2.85× | 0.0% / 3.1% |
| 100,000 | middle | 512 | 23,384 [23,374–23,404] | 62,678 [62,518–66,415] | 2.68× | 0.0% / 1.5% |
| 100,000 | random | 512 | 32,411 [32,371–102,443] | 101,011 [85,872–167,385] | 3.12× | 53.6% / 19.3% |

## Insertion results

### `insort_left` — single insertion
One insertion per sample; setup copy excluded symmetrically.
| Size | Distribution | Timed ops / batch | Mojo median [min–max] ns | Python median [min–max] ns | Batch speedup | CV Mojo / Python |
|---:|---|---:|---:|---:|---:|---:|
| 10 | beginning | 1 | 50 [50–60] | 130 [120–150] | 2.60× | 7.9% / 8.1% |
| 10 | duplicate-heavy | 1 | 60 [50–145,604] | 130 [111–200] | 2.17× | 384.7% / 17.2% |
| 10 | end | 1 | 50 [50–51] | 120 [110–130] | 2.40× | 0.7% / 6.3% |
| 10 | middle | 1 | 50 [50–60] | 270 [260–321] | 5.40× | 5.1% / 7.8% |
| 10 | random | 1 | 71 [50–110] | 171 [121–281] | 2.41× | 22.3% / 22.3% |
| 1,000 | beginning | 1 | 180 [170–1,964] | 411 [390–481] | 2.28× | 155.1% / 5.8% |
| 1,000 | duplicate-heavy | 1 | 200 [161–241] | 361 [231–501] | 1.80× | 12.2% / 25.5% |
| 1,000 | end | 1 | 120 [120–152,006] | 170 [151–261] | 1.42× | 382.5% / 15.8% |
| 1,000 | middle | 1 | 170 [150–152,006] | 301 [290–361] | 1.77× | 380.1% / 7.9% |
| 1,000 | random | 1 | 191 [160–251] | 501 [400–651] | 2.62× | 14.2% / 16.9% |
| 10,000 | beginning | 1 | 1,954 [1,934–2,865] | 3,867 [3,817–4,018] | 1.98× | 12.0% / 1.4% |
| 10,000 | duplicate-heavy | 1 | 1,783 [1,292–3,076] | 2,194 [1,733–4,027] | 1.23× | 27.7% / 29.8% |
| 10,000 | end | 1 | 1,243 [1,222–191,110] | 1,603 [1,573–1,723] | 1.29× | 349.8% / 2.5% |
| 10,000 | middle | 1 | 1,532 [1,513–205,928] | 2,745 [2,685–2,836] | 1.79× | 346.3% / 1.8% |
| 10,000 | random | 1 | 1,693 [1,342–193,675] | 2,736 [1,964–3,787] | 1.62× | 336.0% / 21.8% |

### `insort_left` — repeated insertion
128 insertions into an evolving list per sample; includes O(n) list movement.
| Size | Distribution | Timed ops / batch | Mojo median [min–max] ns | Python median [min–max] ns | Batch speedup | CV Mojo / Python |
|---:|---|---:|---:|---:|---:|---:|
| 10 | beginning | 128 | 2,364 [2,354–2,454] | 10,931 [10,870–11,131] | 4.62× | 1.2% / 0.7% |
| 10 | duplicate-heavy | 128 | 2,235 [2,214–2,334] | 9,899 [9,868–10,079] | 4.43× | 1.4% / 0.6% |
| 10 | end | 128 | 2,284 [2,274–2,335] | 10,530 [10,490–10,750] | 4.61× | 0.8% / 0.7% |
| 10 | middle | 128 | 2,424 [2,394–2,545] | 10,539 [10,479–10,680] | 4.35× | 1.9% / 0.6% |
| 10 | random | 128 | 2,375 [2,335–2,475] | 10,400 [10,340–11,221] | 4.38× | 1.6% / 2.1% |
| 1,000 | beginning | 128 | 10,570 [10,490–11,051] | 42,511 [42,009–42,570] | 4.02× | 1.3% / 0.6% |
| 1,000 | duplicate-heavy | 128 | 6,252 [6,202–162,746] | 28,734 [28,544–38,613] | 4.60× | 242.1% / 8.7% |
| 1,000 | end | 128 | 2,995 [2,985–3,236] | 13,676 [13,556–13,976] | 4.57× | 2.1% / 0.9% |
| 1,000 | middle | 128 | 6,853 [6,842–6,943] | 29,766 [29,706–68,259] | 4.34× | 0.5% / 30.7% |
| 1,000 | random | 128 | 6,292 [6,252–6,382] | 29,626 [29,496–31,439] | 4.71× | 0.7% / 1.6% |
| 10,000 | beginning | 128 | 120,377 [119,976–126,970] | 302,510 [300,626–319,131] | 2.51× | 1.8% / 1.7% |
| 10,000 | duplicate-heavy | 128 | 57,859 [57,679–236,535] | 160,883 [160,291–171,223] | 2.78× | 65.6% / 2.3% |
| 10,000 | end | 128 | 4,799 [4,779–5,761] | 16,481 [16,381–16,842] | 3.43× | 5.7% / 0.9% |
| 10,000 | middle | 128 | 57,909 [57,489–64,501] | 163,337 [160,713–179,608] | 2.82× | 3.0% / 3.5% |
| 10,000 | random | 128 | 56,216 [56,026–116,530] | 158,890 [158,418–272,864] | 2.83× | 25.7% / 17.3% |

### `insort_right` — single insertion
One insertion per sample; setup copy excluded symmetrically.
| Size | Distribution | Timed ops / batch | Mojo median [min–max] ns | Python median [min–max] ns | Batch speedup | CV Mojo / Python |
|---:|---|---:|---:|---:|---:|---:|
| 10 | beginning | 1 | 50 [50–60] | 130 [120–181] | 2.60× | 7.9% / 11.8% |
| 10 | duplicate-heavy | 1 | 60 [50–70] | 130 [120–201] | 2.17× | 13.9% / 18.9% |
| 10 | end | 1 | 50 [50–60] | 120 [111–140] | 2.40× | 5.1% / 6.5% |
| 10 | middle | 1 | 50 [50–60] | 241 [230–270] | 4.82× | 7.9% / 5.4% |
| 10 | random | 1 | 60 [50–81] | 171 [130–271] | 2.85× | 13.0% / 21.2% |
| 1,000 | beginning | 1 | 190 [180–201] | 411 [401–471] | 2.16× | 3.8% / 5.7% |
| 1,000 | duplicate-heavy | 1 | 160 [130–181] | 391 [251–481] | 2.44× | 10.8% / 17.3% |
| 1,000 | end | 1 | 130 [120–2,595] | 180 [160–250] | 1.38× | 216.1% / 15.4% |
| 1,000 | middle | 1 | 200 [190–211] | 310 [290–371] | 1.55× | 4.3% / 8.7% |
| 1,000 | random | 1 | 160 [130–191] | 361 [230–661] | 2.26× | 11.0% / 27.6% |
| 10,000 | beginning | 1 | 1,984 [1,963–2,845] | 3,897 [3,757–4,128] | 1.96× | 13.1% / 2.6% |
| 10,000 | duplicate-heavy | 1 | 1,623 [1,253–1,874] | 1,643 [441–2,425] | 1.01× | 12.5% / 36.4% |
| 10,000 | end | 1 | 1,213 [1,192–3,958] | 260 [230–361] | 0.21× | 50.7% / 16.2% |
| 10,000 | middle | 1 | 1,583 [1,553–193,485] | 1,333 [1,322–1,443] | 0.84× | 340.3% / 2.9% |
| 10,000 | random | 1 | 1,603 [1,363–177,484] | 1,333 [521–1,963] | 0.83× | 340.5% / 33.5% |

### `insort_right` — repeated insertion
128 insertions into an evolving list per sample; includes O(n) list movement.
| Size | Distribution | Timed ops / batch | Mojo median [min–max] ns | Python median [min–max] ns | Batch speedup | CV Mojo / Python |
|---:|---|---:|---:|---:|---:|---:|
| 10 | beginning | 128 | 2,545 [2,534–2,574] | 8,155 [8,115–8,296] | 3.20× | 0.3% / 0.6% |
| 10 | duplicate-heavy | 128 | 2,745 [2,735–2,795] | 9,849 [9,838–9,949] | 3.59× | 0.6% / 0.4% |
| 10 | end | 128 | 2,234 [2,224–2,244] | 7,565 [7,545–7,675] | 3.39× | 0.3% / 0.5% |
| 10 | middle | 128 | 2,495 [2,475–2,534] | 8,245 [8,196–8,806] | 3.30× | 0.7% / 1.8% |
| 10 | random | 128 | 3,006 [3,005–3,045] | 9,608 [9,548–11,962] | 3.20× | 0.3% / 6.3% |
| 1,000 | beginning | 128 | 11,982 [11,942–18,174] | 40,786 [40,726–75,893] | 3.40× | 12.9% / 21.0% |
| 1,000 | duplicate-heavy | 128 | 8,476 [8,456–8,526] | 28,854 [28,494–29,366] | 3.40× | 0.3% / 0.8% |
| 1,000 | end | 128 | 3,827 [3,787–3,847] | 10,219 [10,189–10,259] | 2.67× | 0.6% / 0.2% |
| 1,000 | middle | 128 | 8,275 [8,225–160,252] | 26,129 [26,069–26,279] | 3.16× | 213.1% / 0.3% |
| 1,000 | random | 128 | 8,737 [8,696–8,816] | 28,915 [28,774–39,314] | 3.31× | 0.4% / 9.1% |
| 10,000 | beginning | 128 | 119,525 [118,954–241,324] | 300,747 [297,791–311,356] | 2.52× | 30.2% / 1.3% |
| 10,000 | duplicate-heavy | 128 | 61,947 [61,716–102,122] | 171,483 [168,989–224,002] | 2.77× | 16.0% / 8.2% |
| 10,000 | end | 128 | 6,151 [6,141–185,881] | 15,539 [15,129–21,882] | 2.53× | 254.5% / 10.4% |
| 10,000 | middle | 128 | 57,378 [57,158–252,546] | 155,463 [154,751–159,761] | 2.71× | 71.5% / 1.0% |
| 10,000 | random | 128 | 77,796 [56,135–122,170] | 151,285 [150,434–156,074] | 1.94× | 33.5% / 1.0% |

## Per-operation summary

- `bisect_left`: Mojo batch shorter in 15/15 cases; Python shorter in 0/15; ratios 4.98×–9.19×. Maximum CV: Mojo 13.7%, Python 14.7%.
- `bisect_right`: Mojo batch shorter in 15/15 cases; Python shorter in 0/15; ratios 2.58×–8.67×. Maximum CV: Mojo 53.6%, Python 33.3%.
- `insort_left_single`: Mojo batch shorter in 15/15 cases; Python shorter in 0/15; ratios 1.23×–5.40×. Maximum CV: Mojo 384.7%, Python 29.8%.
- `insort_left_repeated`: Mojo batch shorter in 15/15 cases; Python shorter in 0/15; ratios 2.51×–4.71×. Maximum CV: Mojo 242.1%, Python 30.7%.
- `insort_right_single`: Mojo batch shorter in 12/15 cases; Python shorter in 3/15 (n=10,000, middle/end/random); ratios 0.21×–4.82×. Maximum CV: Mojo 340.5%, Python 36.4%.
- `insort_right_repeated`: Mojo batch shorter in 15/15 cases; Python shorter in 0/15; ratios 1.94×–3.59×. Maximum CV: Mojo 254.5%, Python 21.0%.

## Independent full-run repeat

A second complete run used the same Pixi task, workload configuration, seed, and 15 samples per case. It also produced 90/90 records with passing recorded correctness gates. This repeat is not pooled into the primary tables above. Run-to-run native median ratios (run 2 / run 1) varied by operation: `bisect_left` 0.99×–1.02×; `bisect_right` 0.94×–1.54×; `insort_left_single` 0.92×–1.55×; `insort_left_repeated` 1.00×–1.91×; `insort_right_single` 0.85×–1.20×; `insort_right_repeated` 0.73×–2.06×. CPython medians also varied, reaching 3.04× between runs for a single-insertion case. Mojo was shorter in 15/15 cases in both runs for `bisect_left`, `bisect_right`, and all repeated-insertion variants; for `insort_right_single`, it was shorter in 12/15 cases in run 1 and 13/15 in run 2. These are per-case counts, not aggregate speedups.

The second run confirms that search medians were especially stable for `bisect_left`; the larger variation in some other operation/size cells and the extreme within-run outliers mean the results should remain exploratory, especially for short insertion batches.

## Analysis

- Search batches grow with sequence size, while position and workload distribution also affect measured time. These are batch observations and include loop/checksum or generator/sum overhead.
- Insertion timings depend strongly on insertion position because list insertion shifts elements. End insertions generally move fewer elements than beginning insertions; repeated insertion compounds this O(n) movement cost. These measurements do not isolate its implementation-level cause.
- Some single-insertion timings are only tens to hundreds of nanoseconds. Mojo single-insertion CV reached 384.7% (with samples around 150 microseconds against medians near 50–200 ns), indicating severe outliers/host interference. Read medians with ranges and CVs; these cases are weak evidence without repeated whole-run confirmation.
- No cross-workload aggregate speedup is presented: operation kinds, sizes, distributions, and insertion batch lengths are not interchangeable.

## Limitations and validity notes

- Single host only; no other OS or architecture tested. RAM is a snapshot, not controlled memory pressure.
- Search caller loops differ, and the runner always times Mojo before Python rather than randomizing/interleaving order; thermal/frequency/scheduler drift may bias comparisons.
- Single insertion has a 512-element query pool but one timed operation per sample. The JSON field is ambiguous, and only the last sample selection is explicitly checked against returned insertion output. Interpret these rows cautiously.
- The raw JSON does not contain architecture, RAM, hostname, per-case min/max/CV, or an explicit single-insertion timed-op count; these are included in this report/environment snapshot.
- No implementation, test, manifest, lockfile, release metadata, or Git history was changed for the run.

## Conclusion

This run provides correctness-gated batch timings against the active CPython accelerator, but it does not establish a universal winner or isolated-operation speedup. Single-insertion results are especially noisy and less comprehensively gated than search/repeated insertion.

## Optimization recommendations for separate experiments

1. **Improve benchmark rigor first:** randomize/interleave implementation order, repeat whole runs, verify every timed single-insertion query/result, and serialize actual timed-operation counts. This improves confidence rather than library speed; harness-only correctness risk is low.
2. **Profile insertion movement:** the measured position sensitivity supports profiling list shifts/allocations before proposing an implementation change. Any change risks mutation/order correctness and needs full differential tests.
3. **Reduce search-loop attribution ambiguity:** test a benchmark-only matched batch/aggregation strategy. Keep conclusions at batch level unless a separately validated method isolates call costs.

## Artifacts

This report contains the per-workload timing summaries for both benchmark runs. Raw JSON and console logs were retained locally for verification but are not included as repository artifacts. The full benchmark can be reproduced with the Pixi command documented in the [Bisect README](../README.md#performance-benchmarks).
