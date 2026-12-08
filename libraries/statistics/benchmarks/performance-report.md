# PyroMojo Statistics v0.1.0 — Performance Benchmark Report

Benchmark date (UTC): 2026-12-08T19:17:37.139577+00:00
Source: `06be6f326ca374965a2f14c169764d2ae9bf0889` plus worktree source SHA-256 `d4a5679aab8e5fcff0add3682495a4ce2fcd938841c330ae05cc8a4205658916`.

## Environment

- CPU: AMD Ryzen 7 6800H with Radeon Graphics (x86_64); 16 logical CPUs.
- RAM snapshot: `{'MemTotal': '15528948 kB', 'MemAvailable': '6531476 kB'}`.
- OS: Ubuntu 24.04.5 LTS; kernel `7.0.0-28-generic`.
- Python: `3.12.3 | packaged by conda-forge | (main, Apr 15 2024, 18:38:13) [GCC 12.3.0]`; verified CPython standard-library module `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo/libraries/statistics/.pixi/envs/default/lib/python3.12/statistics.py`; all 15 benchmarked callables resolve from `statistics`.
- Mojo: `Mojo 1.2.0 (2016d0cd)`; Pixi: `pixi 0.86.0`.
- CPU governor: `powersave`; affinity `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]`; load average `[2.009765625, 2.18994140625, 2.015625]`.
- Compiler flags: default Mojo settings; no custom optimization flags were supplied.

## Methodology

Each case is correctness-gated before timing. Inputs are generated deterministically before timing; both receive the same logical data and weights. CPython calls the installed `statistics` functions directly. A persistent Mojo executable parses each case before timing, verifies the first result against CPython, then performs a compiled repeated-call loop. Python uses `time.perf_counter_ns`; Mojo uses `std.time.perf_counter_ns`.

The measured values are **batch durations**. Python uses a `functools.partial` call plus a Python loop/checksum; Mojo uses a compiled loop and an operation-dispatch helper plus a Float64 checksum. Returned lists are consumed into a checksum in each language. These caller-loop, dispatch, checksum, and runtime costs differ. Ratios are not isolated per-call latency or a universal speedup. Sorting/copy costs performed by each public function are included symmetrically; generation, protocol parsing, compilation, correctness probing, and final cross-language comparison are outside timed regions.

The case matrix contains 260 workloads per run, and every recorded workload passed its correctness gate in both runs. It uses seed `20261209` plus deterministic per-case seed offsets; each case runs 2 warm-up batches and 9 measured samples. Each sample contains the case-specific number of repeated calls shown in the per-case tables; frequency workloads use one call for their largest cases. Batch targets are 262144 element visits, 524288 estimated sort work units, and 5000000 frequency comparisons, subject to per-case caps of 16384, 4096, and 1000 calls respectively. Both runs preserve every raw sample.

## Measurement refinement

Two earlier complete 260-case pairs were retained locally while improving the timing policy. The initial 5-sample pair used smaller batches and reached 146.8% maximum within-run CV and 152.2% maximum cross-run median change. The next 7-sample pair used larger targets; its maximum CV fell to 42.5%, but a small `median_high` case still shifted 104.8% between run medians. Those results motivated the final 9-sample, 2-warm-up policy and the larger small-sort batch cap used for the tables below.
The final pair's maximum within-run CV was 42.6%. Its largest remaining cross-run median shift was 89.0% for a small Python `multimode` workload; all per-case samples and both medians are retained in the raw JSON. The earlier campaigns' logs and raw JSON remain in `/tmp/pyromojo-statistics-benchmark/full/` and `/tmp/pyromojo-statistics-benchmark/final/`; the summary tables below use the final policy only and do not combine measurements taken under different policies.

## Run-to-run summary by function

Each row summarizes that function's workload-specific ratios only; heterogeneous cases are not combined into a project-wide headline.

| Function | Cases | Run 1 speedup range | Run 2 speedup range | Mojo faster cases (Run 1 / Run 2) | Max CV, either runtime |
|---|---:|---:|---:|---:|---:|
| `fmean` | 16 | 1.75–13.1× | 1.75–13× | 16/16 / 16/16 | 27.4% |
| `geometric_mean` | 8 | 5.42–9.51× | 5.4–9.31× | 8/8 / 8/8 | 12.1% |
| `harmonic_mean` | 16 | 24.8–105× | 24.8–103× | 16/16 / 16/16 | 15.2% |
| `mean` | 8 | 35.3–404× | 35.5–404× | 8/8 / 8/8 | 17.1% |
| `median` | 13 | 0.635–4.61× | 0.689–4.53× | 10/13 / 10/13 | 31.6% |
| `median_grouped` | 7 | 2.71–3.93× | 2.75–3.97× | 7/7 / 7/7 | 19.9% |
| `median_high` | 13 | 0.633–4.74× | 0.675–4.5× | 10/13 / 9/13 | 42.6% |
| `median_low` | 13 | 0.589–4.9× | 0.379–4.6× | 9/13 / 9/13 | 41.4% |
| `mode` | 15 | 0.00548–5.84× | 0.00541–5.77× | 4/15 / 4/15 | 39.4% |
| `multimode` | 15 | 0.00427–3.41× | 0.00434–4.53× | 4/15 / 4/15 | 34.2% |
| `pstdev` | 18 | 23.5–109× | 25.3–112× | 18/18 / 18/18 | 29.1% |
| `pvariance` | 18 | 26.6–98.2× | 25.9–102× | 18/18 / 18/18 | 25.8% |
| `quantiles` | 64 | 0.508–5.91× | 0.343–6.1× | 48/64 / 48/64 | 39.0% |
| `stdev` | 18 | 24.7–109× | 25.5–104× | 18/18 / 18/18 | 17.1% |
| `variance` | 18 | 26.7–101× | 25.6–102× | 18/18 / 18/18 | 27.8% |

## Run-to-run median variation

For each paired workload, this reports the absolute percentage change in batch median from Run 1 to Run 2; the summary is the median and maximum across each function's cases. This is separate from within-run CV and can reflect host load or thermal/frequency changes.

| Function | Python median / max absolute change | Mojo median / max absolute change |
|---|---:|---:|
| `fmean` | 2.7% / 50.9% | 0.8% / 22.9% |
| `geometric_mean` | 1.5% / 8.0% | 0.7% / 1.9% |
| `harmonic_mean` | 0.6% / 3.5% | 1.4% / 31.3% |
| `mean` | 1.1% / 4.3% | 1.7% / 34.6% |
| `median` | 2.3% / 14.2% | 1.3% / 2.6% |
| `median_grouped` | 1.1% / 2.2% | 0.3% / 1.8% |
| `median_high` | 0.6% / 24.1% | 0.9% / 53.2% |
| `median_low` | 1.2% / 16.6% | 0.5% / 81.0% |
| `mode` | 1.6% / 72.4% | 0.7% / 17.5% |
| `multimode` | 1.4% / 89.0% | 0.7% / 3.7% |
| `pstdev` | 1.1% / 5.8% | 1.7% / 32.1% |
| `pvariance` | 0.8% / 4.8% | 3.1% / 38.3% |
| `quantiles` | 1.1% / 33.0% | 1.5% / 84.9% |
| `stdev` | 0.9% / 6.1% | 2.8% / 49.6% |
| `variance` | 1.2% / 3.6% | 1.3% / 7.6% |

## Per-case timings

All times are nanoseconds per **batch**. CV is population standard deviation divided by mean. Each complete run has its own table; raw samples remain in `run-1.json` and `run-2.json`.

### Run 1


#### `fmean`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 1000000 | float-uniform | — | 1 | 8864474 / 8946187 / 9143736 (1.0) | 1009713 / 1018069 / 1030121 (0.6) | 8.787× |
| float64 | 100000 | float-uniform | weighted | 2 | 3490994 / 3512283 / 3597503 (0.8) | 1003502 / 1016206 / 1041453 (1.2) | 3.456× |
| int64 | 32 | signed-uniform | — | 8192 | 3861185 / 3874319 / 3888676 (0.2) | 1555202 / 1562055 / 1569658 (0.3) | 2.480× |
| float64 | 1000000 | float-uniform | weighted | 1 | 17707482 / 17833768 / 18190874 (0.8) | 9552646 / 9915292 / 11299565 (5.1) | 1.799× |
| float64 | 100000 | float-uniform | — | 2 | 1776695 / 1782577 / 1808976 (0.5) | 207608 / 207648 / 213027 (0.9) | 8.585× |
| float64 | 1000 | float-uniform | weighted | 262 | 4624240 / 4637144 / 4644948 (0.1) | 1319112 / 1321476 / 1325013 (0.1) | 3.509× |
| int64 | 1000000 | signed-uniform | — | 1 | 8386384 / 8454060 / 8590465 (0.9) | 2323407 / 2395972 / 3220331 (10.8) | 3.528× |
| float64 | 32 | float-uniform | weighted | 8192 | 7807298 / 7831444 / 7853044 (0.2) | 3162796 / 3175088 / 3791520 (7.0) | 2.467× |
| int64 | 100000 | signed-uniform | weighted | 2 | 3543399 / 3609712 / 3691436 (1.1) | 1049130 / 1091609 / 1175406 (3.3) | 3.307× |
| float64 | 32 | float-uniform | — | 8192 | 3863280 / 3884259 / 3922721 (0.5) | 295242 / 297596 / 302575 (0.7) | 13.052× |
| int64 | 32 | signed-uniform | weighted | 8192 | 7906416 / 7945049 / 8095210 (0.7) | 4538482 / 4545486 / 4582795 (0.3) | 1.748× |
| int64 | 1000000 | signed-uniform | weighted | 1 | 18062024 / 18131984 / 18293285 (0.4) | 6902452 / 7278335 / 8478208 (5.7) | 2.491× |
| int64 | 1000 | signed-uniform | — | 262 | 2352679 / 2357618 / 2412610 (0.7) | 483945 / 488073 / 570938 (5.3) | 4.830× |
| int64 | 1000 | signed-uniform | weighted | 262 | 4911212 / 4956588 / 5352818 (2.7) | 1478475 / 1486259 / 1503161 (0.5) | 3.335× |
| float64 | 1000 | float-uniform | — | 262 | 2260246 / 2270575 / 2334976 (1.0) | 271978 / 273231 / 275906 (0.5) | 8.310× |
| int64 | 100000 | signed-uniform | — | 2 | 1662090 / 1669063 / 2096773 (8.1) | 345817 / 347740 / 367167 (1.9) | 4.800× |

#### `geometric_mean`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | positive-integers | — | 262 | 15144349 / 15363027 / 15534407 (0.7) | 1795930 / 1808754 / 2040807 (4.0) | 8.494× |
| float64 | 1000000 | positive-log-uniform | — | 1 | 70801015 / 71693041 / 72754121 (0.9) | 11183924 / 11397201 / 11754047 (1.5) | 6.290× |
| float64 | 32 | positive-log-uniform | — | 8192 | 20592074 / 20606130 / 20636106 (0.1) | 3375749 / 3392400 / 3402228 (0.2) | 6.074× |
| int64 | 1000000 | positive-integers | — | 1 | 60709708 / 62313451 / 65929238 (2.1) | 11294567 / 11498678 / 11648056 (1.0) | 5.419× |
| int64 | 100000 | positive-integers | — | 2 | 12137503 / 12386578 / 12556335 (1.1) | 2139567 / 2150326 / 2279488 (2.3) | 5.760× |
| float64 | 100000 | positive-log-uniform | — | 2 | 14086827 / 14333648 / 14622147 (1.1) | 2118649 / 2129641 / 2136613 (0.2) | 6.731× |
| int64 | 32 | positive-integers | — | 8192 | 20275075 / 20341699 / 20483566 (0.4) | 3289373 / 3319259 / 3358212 (0.6) | 6.128× |
| float64 | 1000 | positive-log-uniform | — | 262 | 17599659 / 17640165 / 17832955 (0.4) | 1854710 / 1855782 / 1896328 (0.7) | 9.506× |

#### `harmonic_mean`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 32 | positive-integers | weighted | 8192 | 274774623 / 275417987 / 276464690 (0.2) | 5693139 / 5768610 / 5787946 (0.6) | 47.744× |
| int64 | 1000000 | positive-integers | — | 1 | 328939486 / 332065065 / 334081285 (0.5) | 12895456 / 13415727 / 13838075 (1.7) | 24.752× |
| float64 | 1000 | positive-log-uniform | — | 262 | 101713472 / 102313020 / 102765609 (0.4) | 1705782 / 1713136 / 1723115 (0.3) | 59.723× |
| float64 | 32 | positive-log-uniform | — | 8192 | 283059178 / 286782425 / 292935838 (1.0) | 4494014 / 4500988 / 4504745 (0.1) | 63.715× |
| int64 | 1000 | positive-integers | — | 262 | 93897813 / 94339527 / 94579976 (0.2) | 1928870 / 1933289 / 1943037 (0.2) | 48.797× |
| float64 | 1000 | positive-log-uniform | weighted | 262 | 152043884 / 152629863 / 153377428 (0.2) | 1448864 / 1451560 / 1455427 (0.2) | 105.149× |
| float64 | 1000000 | positive-log-uniform | weighted | 1 | 536746494 / 538692940 / 540991973 (0.3) | 6586828 / 6732861 / 7729242 (4.9) | 80.010× |
| float64 | 100000 | positive-log-uniform | — | 2 | 72089261 / 72242987 / 72891579 (0.4) | 1284168 / 1303855 / 1326857 (1.0) | 55.407× |
| float64 | 32 | positive-log-uniform | weighted | 8192 | 330874804 / 333621124 / 334661796 (0.3) | 3314821 / 3419446 / 4073167 (6.4) | 97.566× |
| float64 | 100000 | positive-log-uniform | weighted | 2 | 108640276 / 109079928 / 110021770 (0.4) | 1119592 / 1148416 / 1183161 (2.1) | 94.983× |
| int64 | 1000 | positive-integers | weighted | 262 | 132624456 / 133341877 / 145784784 (2.9) | 1877499 / 1880885 / 1902877 (0.4) | 70.893× |
| float64 | 1000000 | positive-log-uniform | — | 1 | 357935480 / 358873718 / 364741429 (0.8) | 11770355 / 12106934 / 12919132 (2.8) | 29.642× |
| int64 | 100000 | positive-integers | weighted | 2 | 97460185 / 98394431 / 100278974 (0.8) | 1383868 / 1478133 / 2033201 (15.2) | 66.567× |
| int64 | 100000 | positive-integers | — | 2 | 70305323 / 70822951 / 80956728 (5.0) | 1367277 / 1413323 / 1608237 (4.9) | 50.111× |
| int64 | 32 | positive-integers | — | 8192 | 200903852 / 201974213 / 203780817 (0.5) | 5774438 / 5809013 / 6838168 (5.8) | 34.769× |
| int64 | 1000000 | positive-integers | weighted | 1 | 475905840 / 479928617 / 484782361 (0.6) | 9921784 / 10287769 / 10900284 (3.1) | 46.650× |

#### `mean`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 32 | large-offset-low-variance | — | 8192 | 120200834 / 121182090 / 122598594 (0.7) | 299359 / 299619 / 399986 (10.0) | 404.454× |
| int64 | 32 | signed-uniform | — | 8192 | 54419751 / 54572786 / 54809128 (0.3) | 1540453 / 1546474 / 1558106 (0.3) | 35.289× |
| int64 | 1000 | signed-uniform | — | 262 | 29305972 / 29422700 / 29684408 (0.4) | 465419 / 471299 / 494793 (1.7) | 62.429× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 66305612 / 66551735 / 67026088 (0.3) | 271977 / 273902 / 416848 (15.5) | 242.976× |
| int64 | 100000 | signed-uniform | — | 2 | 22488652 / 23162391 / 23456099 (1.2) | 356295 / 393905 / 594730 (17.1) | 58.802× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 49185487 / 49519953 / 57614677 (5.1) | 206576 / 206636 / 212537 (1.1) | 239.648× |
| float64 | 1000000 | large-offset-low-variance | — | 1 | 241175822 / 242517371 / 244714349 (0.4) | 1030796 / 1037419 / 1055061 (0.6) | 233.770× |
| int64 | 1000000 | signed-uniform | — | 1 | 115921830 / 117253583 / 127724993 (2.8) | 2371945 / 2543967 / 3480428 (12.0) | 46.091× |

#### `median`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | duplicate-heavy-integers | — | 58 | 1033739 / 1034862 / 1035943 (0.1) | 216384 / 224248 / 227504 (1.7) | 4.615× |
| int64 | 100000 | sorted-integers | — | 1 | 265135 / 286845 / 607855 (31.6) | 443337 / 451783 / 455911 (1.0) | 0.635× |
| int64 | 1000 | reverse-integers | — | 58 | 173965 / 174566 / 180156 (1.4) | 177792 / 182561 / 229890 (8.5) | 0.956× |
| int64 | 100000 | duplicate-heavy-integers | — | 1 | 4627956 / 4699701 / 5030839 (2.6) | 1074628 / 1101268 / 1107289 (0.9) | 4.268× |
| int64 | 100000 | reverse-integers | — | 1 | 318956 / 324045 / 334596 (1.8) | 475970 / 481841 / 489516 (0.8) | 0.673× |
| int64 | 1000 | sorted-integers | — | 58 | 165780 / 166952 / 169197 (0.6) | 163827 / 165099 / 170118 (1.4) | 1.011× |
| int64 | 1000 | signed-uniform | — | 58 | 1227645 / 1239808 / 1295382 (1.9) | 435614 / 439792 / 447136 (0.8) | 2.819× |
| float64 | 100000 | float-uniform | — | 1 | 10970924 / 12479464 / 13342989 (5.4) | 5414233 / 5508800 / 5708965 (1.5) | 2.265× |
| float64 | 32 | float-uniform | — | 3276 | 2181229 / 2184826 / 2201096 (0.3) | 874746 / 888682 / 1048050 (5.6) | 2.459× |
| int64 | 1000000 | signed-uniform | — | 1 | 159395998 / 165522956 / 167495118 (1.4) | 37076568 / 37869572 / 38343608 (0.9) | 4.371× |
| int64 | 100000 | signed-uniform | — | 1 | 10654677 / 10855071 / 11383709 (2.2) | 3986685 / 4018526 / 4070433 (0.7) | 2.701× |
| float64 | 1000 | float-uniform | — | 58 | 1507139 / 1523259 / 2297607 (15.2) | 470881 / 473796 / 560939 (5.6) | 3.215× |
| int64 | 32 | signed-uniform | — | 3276 | 1712223 / 1724285 / 1958774 (4.2) | 1022914 / 1029325 / 1049574 (0.8) | 1.675× |

#### `median_grouped`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 32 | grouped-float-midpoints | interval=0.5 | 3276 | 3186442 / 3190240 / 3206841 (0.2) | 907743 / 915367 / 923362 (0.5) | 3.485× |
| int64 | 32 | grouped-integer-midpoints | interval=10 | 3276 | 2743498 / 2755621 / 3016388 (3.0) | 878739 / 891934 / 924625 (1.9) | 3.089× |
| float64 | 100000 | grouped-float-midpoints | interval=0.5 | 1 | 6632619 / 6727506 / 6982192 (1.5) | 2465371 / 2481842 / 2488445 (0.3) | 2.711× |
| int64 | 100000 | grouped-integer-midpoints | interval=10 | 1 | 6383064 / 6435221 / 6677794 (1.3) | 1909314 / 1916337 / 1937967 (0.5) | 3.358× |
| int64 | 1000000 | grouped-integer-midpoints | interval=10 | 1 | 73543107 / 73801918 / 75442934 (0.8) | 18592427 / 18756223 / 19264922 (1.4) | 3.935× |
| int64 | 1000 | grouped-integer-midpoints | interval=10 | 58 | 1209281 / 1220832 / 1235830 (0.6) | 385240 / 388786 / 401821 (1.2) | 3.140× |
| float64 | 1000 | grouped-float-midpoints | interval=0.5 | 58 | 1551691 / 1555789 / 1601213 (1.0) | 427689 / 429172 / 433921 (0.4) | 3.625× |

#### `median_high`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | signed-uniform | — | 58 | 1197493 / 1202582 / 2077993 (23.8) | 441092 / 444298 / 778381 (26.4) | 2.707× |
| int64 | 100000 | signed-uniform | — | 1 | 10408334 / 10647290 / 11207024 (2.3) | 3881971 / 3898311 / 3972750 (0.7) | 2.731× |
| float64 | 100000 | float-uniform | — | 1 | 10819430 / 10872950 / 11380948 (1.6) | 5506024 / 5529078 / 5559034 (0.3) | 1.967× |
| float64 | 32 | float-uniform | — | 3276 | 1945561 / 1952885 / 1958114 (0.2) | 882678 / 893949 / 918043 (1.3) | 2.185× |
| int64 | 100000 | reverse-integers | — | 1 | 301674 / 308776 / 327522 (2.2) | 477641 / 487901 / 525120 (2.8) | 0.633× |
| int64 | 1000 | reverse-integers | — | 58 | 168835 / 169116 / 185106 (3.0) | 177682 / 201687 / 402602 (29.7) | 0.839× |
| float64 | 1000 | float-uniform | — | 58 | 1559082 / 1568428 / 1619053 (1.1) | 471991 / 475197 / 477561 (0.4) | 3.301× |
| int64 | 1000000 | signed-uniform | — | 1 | 163044519 / 166390708 / 170843249 (1.4) | 36852524 / 37147615 / 37863763 (0.9) | 4.479× |
| int64 | 32 | signed-uniform | — | 3276 | 1571616 / 1581434 / 1651756 (1.6) | 747457 / 763236 / 793953 (1.6) | 2.072× |
| int64 | 1000 | sorted-integers | — | 58 | 165779 / 166020 / 290022 (21.5) | 162784 / 164698 / 169507 (1.2) | 1.008× |
| int64 | 1000 | duplicate-heavy-integers | — | 58 | 1029215 / 1032050 / 1035276 (0.2) | 214070 / 217857 / 231172 (2.3) | 4.737× |
| int64 | 100000 | sorted-integers | — | 1 | 282789 / 292638 / 318506 (3.6) | 440654 / 450563 / 618727 (11.4) | 0.649× |
| int64 | 100000 | duplicate-heavy-integers | — | 1 | 4562066 / 4587434 / 4633821 (0.5) | 1161834 / 1173566 / 1185338 (0.5) | 3.909× |

#### `median_low`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | signed-uniform | — | 58 | 1235694 / 1243539 / 1297389 (1.5) | 439379 / 441994 / 446121 (0.5) | 2.813× |
| int64 | 1000000 | signed-uniform | — | 1 | 161317089 / 167453917 / 172074340 (2.3) | 38243545 / 38461221 / 39155506 (0.7) | 4.354× |
| int64 | 32 | signed-uniform | — | 3276 | 1586731 / 1600968 / 1606417 (0.4) | 812466 / 815862 / 822265 (0.4) | 1.962× |
| int64 | 100000 | sorted-integers | — | 1 | 260397 / 266858 / 272298 (1.5) | 445752 / 453376 / 470498 (2.1) | 0.589× |
| int64 | 1000 | sorted-integers | — | 58 | 164236 / 164567 / 170619 (1.2) | 164578 / 165329 / 178944 (2.7) | 0.995× |
| float64 | 32 | float-uniform | — | 3276 | 1985768 / 2034850 / 2044258 (0.8) | 786178 / 797670 / 810384 (0.9) | 2.551× |
| int64 | 100000 | signed-uniform | — | 1 | 10610667 / 10707087 / 10805081 (0.6) | 3881583 / 3920556 / 4073151 (1.4) | 2.731× |
| int64 | 100000 | duplicate-heavy-integers | — | 1 | 4530869 / 4557809 / 4653078 (0.8) | 1007103 / 1030877 / 1043521 (1.0) | 4.421× |
| float64 | 100000 | float-uniform | — | 1 | 10908384 / 10979347 / 11545065 (1.9) | 5400056 / 5445161 / 5514821 (0.5) | 2.016× |
| int64 | 1000 | duplicate-heavy-integers | — | 58 | 1058158 / 1062095 / 1134010 (2.1) | 215283 / 216565 / 227195 (1.6) | 4.904× |
| int64 | 1000 | reverse-integers | — | 58 | 174546 / 175048 / 265647 (15.1) | 176119 / 177111 / 200625 (5.7) | 0.988× |
| int64 | 100000 | reverse-integers | — | 1 | 342922 / 352640 / 395360 (4.6) | 469098 / 471973 / 480138 (0.7) | 0.747× |
| float64 | 1000 | float-uniform | — | 58 | 1549800 / 1559999 / 1563215 (0.3) | 466854 / 470029 / 473867 (0.5) | 3.319× |

#### `mode`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| string | 32 | constant-strings | — | 1000 | 1935349 / 1940459 / 1948724 (0.2) | 3792903 / 3981024 / 4763704 (9.2) | 0.487× |
| string | 32 | mostly-unique-strings | — | 1000 | 2695779 / 2742285 / 2755510 (0.8) | 5844632 / 5869418 / 6043302 (1.0) | 0.467× |
| string | 1000 | mostly-unique-strings | — | 5 | 221954 / 223517 / 230259 (1.2) | 22473961 / 22665579 / 24315658 (2.3) | 0.010× |
| string | 1000 | few-repeated-strings | — | 5 | 107050 / 107681 / 112840 (1.6) | 8080091 / 8264384 / 8306443 (0.8) | 0.013× |
| string | 1000 | constant-strings | — | 5 | 117910 / 118110 / 123180 (1.3) | 16806279 / 17717620 / 19973992 (5.2) | 0.007× |
| int64 | 10000 | few-repeated-integers | — | 1 | 238385 / 240930 / 245678 (1.0) | 43890108 / 44004161 / 44797753 (0.7) | 0.005× |
| int64 | 10000 | mostly-unique-integers | — | 1 | 474767 / 479756 / 486088 (0.8) | 44762158 / 44829725 / 45030941 (0.2) | 0.011× |
| int64 | 32 | mostly-unique-integers | — | 1000 | 2841769 / 2846078 / 2881924 (0.5) | 484836 / 487280 / 541521 (3.5) | 5.841× |
| int64 | 32 | few-repeated-integers | — | 1000 | 2218967 / 2232893 / 2242552 (0.3) | 481801 / 486038 / 492440 (0.6) | 4.594× |
| int64 | 1000 | few-repeated-integers | — | 5 | 104736 / 104987 / 110266 (1.6) | 2240910 / 2257441 / 2365182 (2.0) | 0.047× |
| int64 | 10000 | constant-integers | — | 1 | 266058 / 271357 / 314208 (5.1) | 44440735 / 44486290 / 44716190 (0.2) | 0.006× |
| int64 | 1000 | constant-integers | — | 5 | 130834 / 133900 / 303608 (39.4) | 2241001 / 2244538 / 5568365 (38.6) | 0.060× |
| int64 | 1000 | mostly-unique-integers | — | 5 | 371485 / 438730 / 450843 (6.5) | 2250109 / 2253526 / 2260168 (0.1) | 0.195× |
| int64 | 32 | constant-integers | — | 1000 | 2078028 / 2086825 / 2094138 (0.3) | 481882 / 581228 / 585776 (6.7) | 3.590× |
| string | 32 | few-repeated-strings | — | 1000 | 1970517 / 1984744 / 2069423 (1.8) | 1699510 / 1754263 / 1798055 (1.7) | 1.131× |

#### `multimode`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| string | 1000 | constant-strings | — | 5 | 118221 / 118561 / 122568 (1.1) | 26988507 / 27740801 / 28645195 (1.9) | 0.004× |
| int64 | 10000 | constant-integers | — | 1 | 252390 / 253643 / 257731 (0.8) | 54677308 / 54875646 / 57886060 (1.7) | 0.005× |
| int64 | 32 | mostly-unique-integers | — | 1000 | 2901804 / 2923164 / 3130761 (2.3) | 850117 / 857460 / 912854 (2.1) | 3.409× |
| string | 1000 | mostly-unique-strings | — | 5 | 546119 / 549685 / 552682 (0.5) | 33343298 / 33723737 / 34243958 (0.7) | 0.016× |
| string | 32 | constant-strings | — | 1000 | 1794779 / 1803135 / 1808485 (0.3) | 5780397 / 6324081 / 6550783 (3.4) | 0.285× |
| int64 | 1000 | mostly-unique-integers | — | 5 | 306652 / 308776 / 315679 (0.9) | 2786121 / 2794606 / 2806187 (0.2) | 0.110× |
| int64 | 10000 | few-repeated-integers | — | 1 | 243184 / 244276 / 248163 (0.7) | 38824120 / 38856881 / 38932682 (0.1) | 0.006× |
| int64 | 32 | constant-integers | — | 1000 | 1737533 / 1745679 / 1753072 (0.2) | 730043 / 732758 / 735813 (0.2) | 2.382× |
| string | 32 | few-repeated-strings | — | 1000 | 1989925 / 1993221 / 1999563 (0.2) | 1937006 / 1955631 / 1992640 (0.8) | 1.019× |
| int64 | 32 | few-repeated-integers | — | 1000 | 2014936 / 2020807 / 2025636 (0.2) | 599410 / 605462 / 608918 (0.5) | 3.338× |
| int64 | 1000 | constant-integers | — | 5 | 130635 / 130895 / 187871 (13.0) | 2749400 / 2766111 / 3681593 (10.0) | 0.047× |
| int64 | 1000 | few-repeated-integers | — | 5 | 106248 / 106459 / 111008 (1.3) | 2084719 / 2096672 / 2281687 (2.8) | 0.051× |
| string | 1000 | few-repeated-strings | — | 5 | 104214 / 231994 / 256430 (33.1) | 7808454 / 7965037 / 8628528 (3.3) | 0.029× |
| string | 32 | mostly-unique-strings | — | 1000 | 4510026 / 4559429 / 4796902 (1.7) | 9035360 / 9316266 / 10006918 (3.2) | 0.489× |
| int64 | 10000 | mostly-unique-integers | — | 1 | 621553 / 633335 / 640709 (0.9) | 54015390 / 54138290 / 54371918 (0.2) | 0.012× |

#### `pstdev`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 1000000 | large-offset-low-variance | — | 1 | 342790924 / 347678392 / 349667854 (0.6) | 6364275 / 6528972 / 8101063 (7.8) | 53.252× |
| int64 | 32 | signed-uniform | — | 8192 | 113624022 / 114254203 / 114665400 (0.2) | 4262910 / 4273269 / 4321369 (0.4) | 26.737× |
| float64 | 100000 | float-uniform | — | 2 | 76016552 / 76367419 / 76691724 (0.3) | 967505 / 992643 / 2016763 (29.1) | 76.933× |
| int64 | 1000000 | constant-integers | — | 1 | 163084549 / 164709096 / 165872287 (0.6) | 3621770 / 4019042 / 4826470 (8.5) | 40.982× |
| float64 | 1000 | float-uniform | — | 262 | 110147595 / 110684280 / 111302805 (0.3) | 1321717 / 1327388 / 1334281 (0.3) | 83.385× |
| float64 | 1000 | constant-floats | — | 262 | 52860501 / 53650847 / 53979333 (0.6) | 532254 / 534107 / 543625 (0.7) | 100.450× |
| float64 | 1000000 | float-uniform | — | 1 | 377916622 / 380144000 / 429552992 (4.1) | 10250647 / 10797638 / 11717466 (4.6) | 35.206× |
| int64 | 1000 | signed-uniform | — | 262 | 49625565 / 50308661 / 51611876 (1.4) | 1392752 / 1400286 / 1459456 (1.4) | 35.927× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 71947177 / 72082439 / 72686538 (0.4) | 973880 / 981183 / 1038691 (2.0) | 73.465× |
| int64 | 100000 | constant-integers | — | 2 | 33037474 / 33269999 / 42285868 (8.1) | 383617 / 389157 / 405017 (2.0) | 85.492× |
| float64 | 32 | large-offset-low-variance | — | 8192 | 258792470 / 259786221 / 261581213 (0.3) | 4149375 / 4192756 / 4196613 (0.4) | 61.961× |
| float64 | 1000000 | constant-floats | — | 1 | 193312288 / 194278549 / 210216634 (2.6) | 3945194 / 4558951 / 5247268 (9.5) | 42.615× |
| float64 | 100000 | constant-floats | — | 2 | 38195869 / 38483606 / 38647042 (0.3) | 344554 / 351828 / 465090 (10.0) | 109.382× |
| float64 | 32 | float-uniform | — | 8192 | 299571530 / 300627639 / 301170268 (0.2) | 4197798 / 4224177 / 4285202 (0.6) | 71.168× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 101444531 / 102849385 / 103505231 (0.7) | 1332692 / 1336419 / 1471421 (3.9) | 76.959× |
| int64 | 1000000 | signed-uniform | — | 1 | 182454757 / 186768408 / 195378358 (1.9) | 6517638 / 7951539 / 8624889 (8.3) | 23.488× |
| int64 | 1000 | constant-integers | — | 262 | 44147683 / 44263120 / 44467362 (0.2) | 579294 / 581698 / 602657 (1.3) | 76.093× |
| int64 | 100000 | signed-uniform | — | 2 | 37348326 / 37789833 / 38239885 (0.8) | 989041 / 1006273 / 1050275 (2.0) | 37.554× |

#### `pvariance`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | constant-integers | — | 262 | 44268005 / 44415880 / 44774068 (0.4) | 1031072 / 1033236 / 1036923 (0.2) | 42.987× |
| float64 | 32 | float-uniform | — | 8192 | 357470627 / 358520558 / 359743604 (0.2) | 4042629 / 4044402 / 4058427 (0.1) | 88.646× |
| float64 | 100000 | constant-floats | — | 2 | 39018863 / 39365390 / 40789426 (1.7) | 639653 / 680679 / 731495 (4.2) | 57.833× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 69877189 / 70591213 / 79079173 (3.8) | 765207 / 795584 / 819649 (1.8) | 88.729× |
| int64 | 100000 | constant-integers | — | 2 | 32550578 / 33035193 / 33619743 (0.8) | 713592 / 724412 / 741784 (1.3) | 45.603× |
| float64 | 32 | large-offset-low-variance | — | 8192 | 265639858 / 266540408 / 266858721 (0.2) | 4037124 / 4044828 / 4053033 (0.1) | 65.897× |
| float64 | 1000 | constant-floats | — | 262 | 52992031 / 53367753 / 53703578 (0.4) | 928944 / 931619 / 937531 (0.3) | 57.285× |
| int64 | 1000 | signed-uniform | — | 262 | 48428143 / 48473778 / 49164969 (0.5) | 1194781 / 1200992 / 1210681 (0.4) | 40.361× |
| int64 | 1000000 | constant-integers | — | 1 | 162488355 / 162974448 / 163704646 (0.2) | 5656116 / 6124721 / 6982573 (7.4) | 26.609× |
| int64 | 1000000 | signed-uniform | — | 1 | 180004261 / 181520874 / 182706058 (0.5) | 6110367 / 6469127 / 8830931 (13.7) | 28.060× |
| int64 | 100000 | signed-uniform | — | 2 | 36746704 / 37743016 / 38225187 (1.4) | 876648 / 896656 / 921612 (1.7) | 42.093× |
| float64 | 1000000 | float-uniform | — | 1 | 383387800 / 391157151 / 410645351 (2.1) | 5343495 / 6239570 / 8192790 (13.8) | 62.690× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 98356521 / 98861676 / 98985477 (0.2) | 1105887 / 1113983 / 1129692 (0.7) | 88.746× |
| int64 | 32 | signed-uniform | — | 8192 | 111351105 / 111536464 / 111953882 (0.2) | 4143347 / 4156080 / 4263000 (1.0) | 26.837× |
| float64 | 1000 | float-uniform | — | 262 | 110220159 / 111239549 / 112459678 (0.7) | 1745855 / 1790328 / 1901967 (2.2) | 62.134× |
| float64 | 100000 | float-uniform | — | 2 | 77461947 / 78720382 / 78968115 (0.6) | 793524 / 801910 / 831575 (1.4) | 98.166× |
| float64 | 1000000 | constant-floats | — | 1 | 194236366 / 194681640 / 195235083 (0.2) | 4796113 / 5459393 / 6151809 (7.5) | 35.660× |
| float64 | 1000000 | large-offset-low-variance | — | 1 | 347500115 / 351954679 / 355418849 (0.8) | 5896722 / 6624033 / 7529438 (7.7) | 53.133× |

#### `quantiles`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 1000000 | float-uniform | exclusive, n=4 | 1 | 187544211 / 192011164 / 194287698 (1.2) | 66963631 / 67151952 / 67555003 (0.2) | 2.859× |
| float64 | 1000 | duplicate-heavy-floats | inclusive, n=10 | 58 | 1452398 / 1455504 / 1479037 (0.5) | 241009 / 246410 / 558311 (36.5) | 5.907× |
| float64 | 1000 | float-uniform | inclusive, n=4 | 58 | 1571780 / 1577571 / 1627845 (1.0) | 481538 / 486907 / 905818 (24.1) | 3.240× |
| int64 | 100000 | sorted-integers | inclusive, n=10 | 1 | 271877 / 275303 / 301271 (3.4) | 505052 / 507606 / 519819 (1.1) | 0.542× |
| int64 | 100000 | signed-uniform | exclusive, n=4 | 1 | 10625604 / 10710662 / 11355204 (2.1) | 3927103 / 3948332 / 3986794 (0.4) | 2.713× |
| float64 | 100000 | reverse-floats | exclusive, n=4 | 1 | 421476 / 431074 / 444860 (1.7) | 520160 / 527724 / 585261 (3.5) | 0.817× |
| float64 | 100000 | float-uniform | exclusive, n=10 | 1 | 10806353 / 10943479 / 11429876 (1.9) | 5399369 / 5468418 / 5659975 (1.4) | 2.001× |
| int64 | 1000000 | signed-uniform | inclusive, n=10 | 1 | 160245610 / 161867450 / 166356123 (1.2) | 38456494 / 38834630 / 39800341 (1.0) | 4.168× |
| int64 | 100000 | reverse-integers | inclusive, n=10 | 1 | 275013 / 288027 / 318594 (5.2) | 552831 / 567188 / 596803 (2.5) | 0.508× |
| int64 | 100000 | duplicate-heavy-integers | exclusive, n=4 | 1 | 4591504 / 4615318 / 4670641 (0.5) | 1185652 / 1198375 / 1227690 (1.0) | 3.851× |
| float64 | 100000 | sorted-floats | exclusive, n=10 | 1 | 373857 / 388474 / 390889 (1.4) | 479474 / 484814 / 500774 (1.4) | 0.801× |
| int64 | 32 | signed-uniform | exclusive, n=10 | 3276 | 6671193 / 6700929 / 6888328 (1.1) | 1719487 / 1735958 / 1769971 (0.7) | 3.860× |
| float64 | 100000 | sorted-floats | exclusive, n=4 | 1 | 375460 / 383004 / 391751 (1.6) | 493300 / 505432 / 530299 (2.5) | 0.758× |
| int64 | 1000000 | signed-uniform | exclusive, n=4 | 1 | 159927484 / 163183503 / 169014450 (1.9) | 39295250 / 39585030 / 40116332 (0.7) | 4.122× |
| int64 | 100000 | sorted-integers | exclusive, n=4 | 1 | 266687 / 282016 / 343851 (7.8) | 514230 / 519690 / 530079 (1.0) | 0.543× |
| float64 | 100000 | sorted-floats | inclusive, n=10 | 1 | 421486 / 439921 / 658248 (15.2) | 505693 / 518848 / 539116 (1.7) | 0.848× |
| float64 | 1000000 | float-uniform | exclusive, n=10 | 1 | 195487949 / 197667813 / 201928894 (1.2) | 66102899 / 66546165 / 67329256 (0.6) | 2.970× |
| float64 | 1000 | float-uniform | exclusive, n=10 | 58 | 1679243 / 1687990 / 1696565 (0.3) | 471049 / 472231 / 475788 (0.4) | 3.575× |
| float64 | 100000 | reverse-floats | inclusive, n=4 | 1 | 423000 / 430373 / 479404 (4.3) | 516404 / 531882 / 650764 (7.2) | 0.809× |
| int64 | 100000 | duplicate-heavy-integers | exclusive, n=10 | 1 | 4597119 / 4612177 / 4652532 (0.3) | 1205029 / 1226358 / 1238811 (0.8) | 3.761× |
| float64 | 1000 | duplicate-heavy-floats | exclusive, n=4 | 58 | 1397919 / 1400744 / 1405754 (0.2) | 235580 / 239337 / 242893 (1.1) | 5.853× |
| int64 | 1000 | signed-uniform | exclusive, n=10 | 58 | 1342485 / 1348396 / 1352454 (0.3) | 499693 / 502598 / 509952 (0.7) | 2.683× |
| int64 | 32 | signed-uniform | exclusive, n=4 | 3276 | 3892364 / 3895280 / 3911600 (0.1) | 1543230 / 1547348 / 1559711 (0.3) | 2.517× |
| float64 | 32 | float-uniform | exclusive, n=4 | 3276 | 4406374 / 4418197 / 4480493 (0.5) | 1272916 / 1281492 / 1299536 (0.6) | 3.448× |
| float64 | 1000 | float-uniform | exclusive, n=4 | 58 | 1554001 / 1562026 / 1565643 (0.2) | 459909 / 465108 / 584771 (7.9) | 3.358× |
| int64 | 100000 | duplicate-heavy-integers | inclusive, n=4 | 1 | 4610159 / 4646297 / 4676573 (0.5) | 1191085 / 1199600 / 1215400 (0.6) | 3.873× |
| float64 | 100000 | duplicate-heavy-floats | exclusive, n=10 | 1 | 4887908 / 4907865 / 5000397 (0.8) | 1516131 / 1547079 / 1580401 (1.2) | 3.172× |
| int64 | 100000 | reverse-integers | inclusive, n=4 | 1 | 309879 / 320278 / 363539 (5.2) | 530110 / 544887 / 572569 (2.4) | 0.588× |
| int64 | 1000 | signed-uniform | exclusive, n=4 | 58 | 1407158 / 1427626 / 2513444 (27.7) | 499282 / 505675 / 508430 (0.5) | 2.823× |
| int64 | 100000 | sorted-integers | exclusive, n=10 | 1 | 269083 / 278941 / 308286 (4.4) | 517466 / 541742 / 586876 (3.9) | 0.515× |
| int64 | 100000 | signed-uniform | inclusive, n=4 | 1 | 10791187 / 10875334 / 11083152 (0.9) | 4085441 / 4108694 / 4231874 (1.0) | 2.647× |
| int64 | 100000 | reverse-integers | exclusive, n=10 | 1 | 291945 / 295782 / 330227 (3.8) | 553914 / 567781 / 615780 (2.9) | 0.521× |
| int64 | 1000 | signed-uniform | inclusive, n=10 | 58 | 1330906 / 1338420 / 1347447 (0.4) | 488132 / 491678 / 500445 (0.8) | 2.722× |
| int64 | 1000000 | signed-uniform | inclusive, n=4 | 1 | 165110127 / 168319443 / 173251796 (1.6) | 38399383 / 38869402 / 39277103 (0.6) | 4.330× |
| int64 | 100000 | duplicate-heavy-integers | inclusive, n=10 | 1 | 4635011 / 4659235 / 4800269 (1.1) | 1205112 / 1221061 / 1238704 (0.9) | 3.816× |
| int64 | 100000 | sorted-integers | inclusive, n=4 | 1 | 274874 / 278651 / 314557 (4.1) | 502859 / 510414 / 523368 (1.3) | 0.546× |
| float64 | 32 | float-uniform | inclusive, n=10 | 3276 | 6763218 / 6811468 / 8714894 (8.5) | 1329744 / 1338060 / 1441723 (3.0) | 5.091× |
| int64 | 32 | signed-uniform | inclusive, n=10 | 3276 | 6280486 / 6305142 / 6402314 (0.7) | 1741644 / 1770258 / 2570904 (13.6) | 3.562× |
| float64 | 100000 | float-uniform | inclusive, n=10 | 1 | 10906280 / 11045831 / 11241937 (1.3) | 5391004 / 5428513 / 5468358 (0.4) | 2.035× |
| float64 | 100000 | sorted-floats | inclusive, n=4 | 1 | 397824 / 404876 / 419094 (1.7) | 490386 / 498873 / 511366 (1.5) | 0.812× |
| float64 | 100000 | duplicate-heavy-floats | inclusive, n=4 | 1 | 4973495 / 5012448 / 5181233 (1.4) | 1477021 / 1504813 / 1519580 (0.8) | 3.331× |
| float64 | 1000000 | float-uniform | inclusive, n=4 | 1 | 193903078 / 201594501 / 227215252 (4.9) | 67121914 / 67392009 / 67907002 (0.4) | 2.991× |
| int64 | 1000 | duplicate-heavy-integers | exclusive, n=4 | 58 | 1073437 / 1076612 / 1082834 (0.3) | 263342 / 273681 / 368870 (11.0) | 3.934× |
| float64 | 100000 | duplicate-heavy-floats | inclusive, n=10 | 1 | 4973278 / 5048339 / 5341847 (2.4) | 1614598 / 1633453 / 1652850 (0.7) | 3.091× |
| int64 | 100000 | signed-uniform | inclusive, n=10 | 1 | 10725033 / 10864664 / 11304657 (2.0) | 4023573 / 4074609 / 4283870 (1.9) | 2.666× |
| float64 | 32 | float-uniform | inclusive, n=4 | 3276 | 4177902 / 4199411 / 4325859 (1.1) | 1231633 / 1243815 / 1366796 (3.1) | 3.376× |
| int64 | 1000 | duplicate-heavy-integers | inclusive, n=10 | 58 | 1155621 / 1169496 / 1226934 (1.7) | 266518 / 269304 / 280574 (1.6) | 4.343× |
| int64 | 1000 | duplicate-heavy-integers | inclusive, n=4 | 58 | 1049693 / 1070753 / 1080531 (0.8) | 252392 / 254766 / 282118 (3.6) | 4.203× |
| float64 | 1000000 | float-uniform | inclusive, n=10 | 1 | 194304416 / 198118447 / 199805519 (0.8) | 66778568 / 66934088 / 67523971 (0.3) | 2.960× |
| int64 | 1000000 | signed-uniform | exclusive, n=10 | 1 | 161069740 / 162829425 / 168089128 (1.3) | 38102164 / 38438554 / 39400573 (1.2) | 4.236× |
| int64 | 32 | signed-uniform | inclusive, n=4 | 3276 | 3717172 / 3728524 / 3747439 (0.2) | 1586718 / 1613638 / 2076644 (9.1) | 2.311× |
| int64 | 100000 | signed-uniform | exclusive, n=10 | 1 | 12084774 / 13737355 / 14285179 (5.0) | 3949908 / 3998269 / 4688590 (6.4) | 3.436× |
| int64 | 100000 | reverse-integers | exclusive, n=4 | 1 | 492882 / 525824 / 535572 (2.4) | 546503 / 554638 / 1079038 (25.6) | 0.948× |
| float64 | 32 | float-uniform | exclusive, n=10 | 3276 | 7246755 / 7314381 / 7388821 (0.6) | 1400450 / 1426008 / 1540782 (2.7) | 5.129× |
| int64 | 1000 | duplicate-heavy-integers | exclusive, n=10 | 58 | 1135214 / 1137608 / 1144701 (0.3) | 276066 / 279663 / 477443 (20.6) | 4.068× |
| float64 | 100000 | duplicate-heavy-floats | exclusive, n=4 | 1 | 5043042 / 5124856 / 5238669 (1.5) | 1542556 / 1560890 / 1589333 (0.8) | 3.283× |
| float64 | 100000 | reverse-floats | inclusive, n=10 | 1 | 437548 / 441215 / 450632 (0.8) | 505937 / 516766 / 676525 (9.5) | 0.854× |
| float64 | 100000 | reverse-floats | exclusive, n=10 | 1 | 446365 / 450011 / 464319 (1.2) | 512469 / 523419 / 584514 (4.0) | 0.860× |
| float64 | 1000 | duplicate-heavy-floats | inclusive, n=4 | 58 | 1393246 / 1395049 / 1422481 (0.8) | 242052 / 244037 / 527567 (31.5) | 5.717× |
| float64 | 100000 | float-uniform | exclusive, n=4 | 1 | 10984618 / 11008983 / 12064868 (3.0) | 5413335 / 5427472 / 6137491 (4.0) | 2.028× |
| float64 | 1000 | float-uniform | inclusive, n=10 | 58 | 1631812 / 1636130 / 1641781 (0.2) | 464208 / 472995 / 476321 (1.1) | 3.459× |
| int64 | 1000 | signed-uniform | inclusive, n=4 | 58 | 1266479 / 1269464 / 1274273 (0.2) | 492381 / 496018 / 503382 (0.8) | 2.559× |
| float64 | 100000 | float-uniform | inclusive, n=4 | 1 | 10920449 / 11184043 / 11407441 (1.3) | 5295186 / 5370015 / 5446018 (0.9) | 2.083× |
| float64 | 1000 | duplicate-heavy-floats | exclusive, n=10 | 58 | 1478436 / 1485719 / 1494025 (0.4) | 248745 / 252873 / 255858 (0.7) | 5.875× |

#### `stdev`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 1000000 | float-uniform | — | 1 | 387471315 / 388932822 / 391149673 (0.3) | 6315725 / 6408478 / 7465318 (6.1) | 60.690× |
| int64 | 1000 | signed-uniform | — | 262 | 49310167 / 49495112 / 49851767 (0.4) | 1386525 / 1403948 / 1980473 (13.9) | 35.254× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 70108934 / 70558453 / 70847262 (0.3) | 952637 / 965351 / 1466535 (15.2) | 73.091× |
| int64 | 1000 | constant-integers | — | 262 | 44355898 / 44417883 / 44643224 (0.2) | 586104 / 590282 / 599499 (0.6) | 75.249× |
| float64 | 1000 | float-uniform | — | 262 | 109391455 / 110428334 / 111450582 (0.5) | 1339891 / 1348197 / 1371871 (0.7) | 81.908× |
| int64 | 32 | signed-uniform | — | 8192 | 117275526 / 117708844 / 120133577 (0.7) | 4287272 / 4291701 / 4299845 (0.1) | 27.427× |
| float64 | 32 | large-offset-low-variance | — | 8192 | 254547303 / 255558259 / 257212579 (0.3) | 4218124 / 4222543 / 4248211 (0.2) | 60.522× |
| float64 | 100000 | float-uniform | — | 2 | 76737770 / 77339302 / 77585491 (0.3) | 971435 / 976574 / 1035013 (1.9) | 79.195× |
| int64 | 1000000 | constant-integers | — | 1 | 161286384 / 163851171 / 164466595 (0.6) | 3857656 / 4389830 / 4922395 (8.3) | 37.325× |
| float64 | 100000 | constant-floats | — | 2 | 38237952 / 38493849 / 38698994 (0.4) | 340375 / 353711 / 384188 (4.0) | 108.829× |
| int64 | 1000000 | signed-uniform | — | 1 | 181595948 / 186460047 / 201805582 (2.9) | 6672256 / 7558162 / 9499139 (9.5) | 24.670× |
| float64 | 1000 | constant-floats | — | 262 | 52635204 / 52922602 / 53158392 (0.3) | 1036937 / 1058137 / 1077944 (1.2) | 50.015× |
| int64 | 100000 | signed-uniform | — | 2 | 36565147 / 36657039 / 38860797 (1.9) | 1002874 / 1028803 / 1142555 (4.7) | 35.631× |
| int64 | 100000 | constant-integers | — | 2 | 32777748 / 33110200 / 42931401 (9.7) | 400800 / 407192 / 462474 (4.4) | 81.313× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 101491283 / 103077559 / 104996577 (1.0) | 1335337 / 1344865 / 1450092 (3.2) | 76.645× |
| float64 | 1000000 | large-offset-low-variance | — | 1 | 351304757 / 354859899 / 359875230 (0.7) | 6370827 / 6669145 / 7868479 (7.1) | 53.209× |
| float64 | 32 | float-uniform | — | 8192 | 320421517 / 320826458 / 327695917 (0.7) | 4208433 / 4219684 / 4230153 (0.1) | 76.031× |
| float64 | 1000000 | constant-floats | — | 1 | 194250808 / 195354389 / 230250395 (5.6) | 3829455 / 4319903 / 6179483 (15.6) | 45.222× |

#### `variance`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 32 | large-offset-low-variance | — | 8192 | 224759723 / 225610698 / 228477414 (0.5) | 4013752 / 4030824 / 4096186 (0.7) | 55.971× |
| int64 | 100000 | signed-uniform | — | 2 | 36748586 / 37882531 / 38057797 (1.2) | 853341 / 868760 / 922431 (2.2) | 43.605× |
| float64 | 100000 | constant-floats | — | 2 | 38718882 / 38876917 / 39024102 (0.2) | 633401 / 636167 / 654301 (1.2) | 61.111× |
| float64 | 1000000 | float-uniform | — | 1 | 367685585 / 379923422 / 385916124 (1.4) | 5370342 / 5884162 / 6915076 (9.0) | 64.567× |
| int64 | 32 | signed-uniform | — | 8192 | 111704028 / 112287075 / 112481949 (0.2) | 4183759 / 4203927 / 4209837 (0.2) | 26.710× |
| int64 | 100000 | constant-integers | — | 2 | 32691699 / 32822844 / 32991408 (0.3) | 742727 / 750481 / 788662 (2.2) | 43.736× |
| float64 | 100000 | float-uniform | — | 2 | 76807092 / 76921254 / 77230273 (0.2) | 823007 / 853253 / 903727 (2.6) | 90.151× |
| float64 | 1000 | constant-floats | — | 262 | 52718638 / 52950442 / 53141649 (0.3) | 919066 / 924837 / 1055351 (4.4) | 57.254× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 68967960 / 69974430 / 78109792 (4.7) | 782772 / 797068 / 822486 (1.3) | 87.790× |
| int64 | 1000000 | signed-uniform | — | 1 | 182961953 / 189583611 / 191150401 (1.5) | 5549214 / 6439697 / 7534452 (10.3) | 29.440× |
| float64 | 1000000 | large-offset-low-variance | — | 1 | 346731417 / 350887284 / 362183583 (1.2) | 5575115 / 6399376 / 7961544 (10.6) | 54.831× |
| float64 | 1000 | float-uniform | — | 262 | 110954941 / 111617155 / 112180027 (0.4) | 1100897 / 1106137 / 1146312 (1.2) | 100.907× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 99316696 / 99768820 / 100693181 (0.4) | 1101589 / 1105977 / 1114413 (0.3) | 90.209× |
| int64 | 1000000 | constant-integers | — | 1 | 163958599 / 164762032 / 172681372 (1.6) | 5349151 / 5900030 / 6762063 (8.2) | 27.926× |
| int64 | 1000 | signed-uniform | — | 262 | 49359547 / 49567315 / 49770446 (0.3) | 1224640 / 1226964 / 1243445 (0.5) | 40.398× |
| float64 | 1000000 | constant-floats | — | 1 | 188343829 / 192355180 / 194675098 (0.8) | 5312376 / 5571009 / 6792293 (8.9) | 34.528× |
| float64 | 32 | float-uniform | — | 8192 | 269624902 / 270410578 / 271248341 (0.2) | 4062229 / 4073780 / 4134613 (0.5) | 66.378× |
| int64 | 1000 | constant-integers | — | 262 | 44134726 / 44249590 / 44321185 (0.1) | 1036549 / 1038804 / 1051657 (0.5) | 42.597× |

### Run 2


#### `fmean`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 1000000 | float-uniform | — | 1 | 9824672 / 10738223 / 13465398 (9.9) | 1025901 / 1037562 / 1041841 (0.5) | 10.349× |
| float64 | 100000 | float-uniform | weighted | 2 | 3504391 / 3599540 / 4496229 (7.9) | 1084591 / 1107213 / 1205628 (3.8) | 3.251× |
| int64 | 32 | signed-uniform | — | 8192 | 3929268 / 3990081 / 4035366 (0.9) | 1533452 / 1555352 / 2062642 (10.6) | 2.565× |
| float64 | 1000000 | float-uniform | weighted | 1 | 18458063 / 18882438 / 19169346 (1.0) | 9684184 / 9886803 / 10205811 (1.6) | 1.910× |
| float64 | 100000 | float-uniform | — | 2 | 2509399 / 2690558 / 3016509 (5.3) | 205404 / 210794 / 412272 (27.4) | 12.764× |
| float64 | 1000 | float-uniform | weighted | 262 | 4552735 / 4596698 / 4621724 (0.5) | 1313299 / 1321084 / 1329099 (0.3) | 3.479× |
| int64 | 1000000 | signed-uniform | — | 1 | 9906775 / 10005359 / 10276487 (1.1) | 2834148 / 2943734 / 3142095 (3.6) | 3.399× |
| float64 | 32 | float-uniform | weighted | 8192 | 7812085 / 7841240 / 7887757 (0.3) | 3133641 / 3142818 / 3277520 (1.4) | 2.495× |
| int64 | 100000 | signed-uniform | weighted | 2 | 3533160 / 3601979 / 3726202 (1.8) | 1045348 / 1068833 / 1226839 (4.9) | 3.370× |
| float64 | 32 | float-uniform | — | 8192 | 3828627 / 3837734 / 3860937 (0.3) | 295754 / 296055 / 300824 (0.6) | 12.963× |
| int64 | 32 | signed-uniform | weighted | 8192 | 7968456 / 7986460 / 8002940 (0.1) | 4546081 / 4560629 / 4574053 (0.2) | 1.751× |
| int64 | 1000000 | signed-uniform | weighted | 1 | 18491414 / 18655061 / 18818578 (0.6) | 7273305 / 7459805 / 8349993 (4.0) | 2.501× |
| int64 | 1000 | signed-uniform | — | 262 | 2153838 / 2156864 / 2164418 (0.1) | 472586 / 477435 / 482365 (0.7) | 4.518× |
| int64 | 1000 | signed-uniform | weighted | 262 | 4719839 / 4814637 / 4991218 (1.6) | 1474915 / 1480566 / 2005560 (10.7) | 3.252× |
| float64 | 1000 | float-uniform | — | 262 | 2277581 / 2287920 / 2314940 (0.5) | 272030 / 273433 / 276198 (0.5) | 8.367× |
| int64 | 100000 | signed-uniform | — | 2 | 1678848 / 1688036 / 1703134 (0.4) | 343124 / 348143 / 362760 (1.7) | 4.849× |

#### `geometric_mean`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | positive-integers | — | 262 | 15790822 / 15846286 / 16418417 (1.2) | 1799629 / 1807394 / 1922078 (2.0) | 8.767× |
| float64 | 1000000 | positive-log-uniform | — | 1 | 71824168 / 72169697 / 72593070 (0.3) | 11065437 / 11245173 / 11522272 (1.4) | 6.418× |
| float64 | 32 | positive-log-uniform | — | 8192 | 21008439 / 22260844 / 24386424 (4.7) | 3325938 / 3366314 / 4236914 (7.9) | 6.613× |
| int64 | 1000000 | positive-integers | — | 1 | 61581827 / 62322755 / 87149655 (12.1) | 11250207 / 11536102 / 12167875 (2.3) | 5.402× |
| int64 | 100000 | positive-integers | — | 2 | 12265703 / 12361753 / 12594389 (0.7) | 2121926 / 2137034 / 2158554 (0.5) | 5.785× |
| float64 | 100000 | positive-log-uniform | — | 2 | 14197742 / 14553489 / 15278778 (2.5) | 2097311 / 2111979 / 2131826 (0.5) | 6.891× |
| int64 | 32 | positive-integers | — | 8192 | 19818647 / 20031326 / 26360606 (10.7) | 3282816 / 3381331 / 3855981 (5.2) | 5.924× |
| float64 | 1000 | positive-log-uniform | — | 262 | 17256146 / 17306942 / 17353329 (0.2) | 1851994 / 1858245 / 1862343 (0.2) | 9.314× |

#### `harmonic_mean`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 32 | positive-integers | weighted | 8192 | 276838629 / 281345619 / 305095282 (3.3) | 5786903 / 5803865 / 6046218 (1.6) | 48.476× |
| int64 | 1000000 | positive-integers | — | 1 | 329835423 / 333076481 / 335453445 (0.5) | 13108633 / 13431558 / 13849431 (1.6) | 24.798× |
| float64 | 1000 | positive-log-uniform | — | 262 | 101769337 / 102630767 / 104326663 (0.7) | 1697227 / 1701736 / 1716945 (0.3) | 60.309× |
| float64 | 32 | positive-log-uniform | — | 8192 | 276607991 / 278287990 / 283770521 (0.9) | 4383607 / 4421769 / 4536675 (0.9) | 62.936× |
| int64 | 1000 | positive-integers | — | 262 | 93058436 / 93536602 / 94437880 (0.4) | 1942779 / 1949451 / 1953298 (0.2) | 47.981× |
| float64 | 1000 | positive-log-uniform | weighted | 262 | 151980609 / 152563724 / 153851764 (0.3) | 1453333 / 1476655 / 1965331 (10.7) | 103.317× |
| float64 | 1000000 | positive-log-uniform | weighted | 1 | 535673801 / 536706041 / 542316014 (0.5) | 6239998 / 6512068 / 6945349 (3.2) | 82.417× |
| float64 | 100000 | positive-log-uniform | — | 2 | 73798251 / 74740257 / 80771255 (2.6) | 1244130 / 1290708 / 1390114 (3.7) | 57.906× |
| float64 | 32 | positive-log-uniform | weighted | 8192 | 333123735 / 334914292 / 362553490 (2.9) | 3294923 / 3309019 / 3402405 (1.1) | 101.213× |
| float64 | 100000 | positive-log-uniform | weighted | 2 | 111754196 / 112394827 / 121470169 (2.5) | 1078331 / 1092468 / 1112005 (0.9) | 102.882× |
| int64 | 1000 | positive-integers | weighted | 262 | 132575138 / 133010181 / 133202351 (0.1) | 1878010 / 1901775 / 1985592 (1.6) | 69.940× |
| float64 | 1000000 | positive-log-uniform | — | 1 | 360077993 / 361320691 / 361819175 (0.1) | 11456657 / 11756249 / 11960301 (1.6) | 30.734× |
| int64 | 100000 | positive-integers | weighted | 2 | 98457070 / 99096478 / 99408355 (0.3) | 1322249 / 1359629 / 1385066 (1.6) | 72.885× |
| int64 | 100000 | positive-integers | — | 2 | 70111089 / 70388400 / 70853582 (0.3) | 1371661 / 1415955 / 1570745 (4.1) | 49.711× |
| int64 | 32 | positive-integers | — | 8192 | 199328533 / 200023786 / 200481093 (0.2) | 5772244 / 5779658 / 5790107 (0.1) | 34.608× |
| int64 | 1000000 | positive-integers | weighted | 1 | 479945307 / 481321541 / 482191948 (0.1) | 12947915 / 13505420 / 13850377 (2.1) | 35.639× |

#### `mean`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 32 | large-offset-low-variance | — | 8192 | 120197156 / 120401369 / 121591305 (0.3) | 295603 / 298238 / 302537 (0.8) | 403.709× |
| int64 | 32 | signed-uniform | — | 8192 | 54439714 / 55037633 / 56260794 (1.0) | 1539271 / 1551344 / 1599564 (1.0) | 35.477× |
| int64 | 1000 | signed-uniform | — | 262 | 29460001 / 30677379 / 31076357 (1.7) | 478586 / 483365 / 487473 (0.5) | 63.466× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 66010953 / 66147668 / 66398818 (0.2) | 270116 / 270827 / 274554 (0.7) | 244.243× |
| int64 | 100000 | signed-uniform | — | 2 | 22546874 / 22842338 / 23417586 (1.2) | 521126 / 530354 / 535563 (0.8) | 43.070× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 50375431 / 51091914 / 51598885 (0.6) | 206497 / 210564 / 216786 (1.6) | 242.643× |
| float64 | 1000000 | large-offset-low-variance | — | 1 | 240338524 / 242775660 / 246280908 (0.6) | 989615 / 1013069 / 1069985 (2.8) | 239.644× |
| int64 | 1000000 | signed-uniform | — | 1 | 111842867 / 112181943 / 112583464 (0.2) | 2345808 / 2582312 / 2926257 (5.8) | 43.442× |

#### `median`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | duplicate-heavy-integers | — | 58 | 1011414 / 1016193 / 1059363 (1.4) | 222166 / 224160 / 227837 (0.7) | 4.533× |
| int64 | 100000 | sorted-integers | — | 1 | 308427 / 315391 / 334196 (2.6) | 439323 / 457667 / 898894 (27.4) | 0.689× |
| int64 | 1000 | reverse-integers | — | 58 | 177994 / 178544 / 184114 (1.1) | 179356 / 180538 / 205325 (5.7) | 0.989× |
| int64 | 100000 | duplicate-heavy-integers | — | 1 | 4629355 / 4647610 / 4938655 (2.0) | 1089562 / 1124538 / 1155495 (2.1) | 4.133× |
| int64 | 100000 | reverse-integers | — | 1 | 337502 / 370154 / 435036 (8.0) | 469661 / 474219 / 486672 (1.1) | 0.781× |
| int64 | 1000 | sorted-integers | — | 58 | 165761 / 166362 / 169859 (0.7) | 164538 / 164719 / 169557 (1.2) | 1.010× |
| int64 | 1000 | signed-uniform | — | 58 | 1200220 / 1201353 / 1205069 (0.1) | 435326 / 439524 / 450375 (1.1) | 2.733× |
| float64 | 100000 | float-uniform | — | 1 | 10895128 / 11073552 / 11905262 (3.0) | 5379747 / 5418629 / 5462112 (0.5) | 2.044× |
| float64 | 32 | float-uniform | — | 3276 | 2121248 / 2131968 / 2147046 (0.3) | 859241 / 865232 / 871143 (0.5) | 2.464× |
| int64 | 1000000 | signed-uniform | — | 1 | 162222574 / 164294723 / 171935758 (2.0) | 37795941 / 38106723 / 38466829 (0.6) | 4.311× |
| int64 | 100000 | signed-uniform | — | 1 | 11496258 / 12097986 / 12766179 (3.5) | 4054433 / 4082115 / 4116539 (0.5) | 2.964× |
| float64 | 1000 | float-uniform | — | 58 | 1514330 / 1519269 / 1522826 (0.2) | 470082 / 476624 / 484909 (0.9) | 3.188× |
| int64 | 32 | signed-uniform | — | 3276 | 1686833 / 1712050 / 1907097 (3.6) | 1037516 / 1045220 / 1060699 (0.7) | 1.638× |

#### `median_grouped`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 32 | grouped-float-midpoints | interval=0.5 | 3276 | 3129408 / 3146460 / 3266895 (1.6) | 913190 / 917037 / 933708 (0.9) | 3.431× |
| int64 | 32 | grouped-integer-midpoints | interval=10 | 3276 | 2696459 / 2708382 / 2844155 (1.7) | 872443 / 876080 / 880980 (0.3) | 3.091× |
| float64 | 100000 | grouped-float-midpoints | interval=0.5 | 1 | 6695890 / 6765160 / 6868834 (0.9) | 2432155 / 2458114 / 2490394 (0.7) | 2.752× |
| int64 | 100000 | grouped-integer-midpoints | interval=10 | 1 | 6425855 / 6470058 / 6805355 (2.1) | 1899678 / 1906671 / 3081612 (19.9) | 3.393× |
| int64 | 1000000 | grouped-integer-midpoints | interval=10 | 1 | 74225460 / 74619748 / 76244601 (0.9) | 18347702 / 18788778 / 19171555 (1.5) | 3.972× |
| int64 | 1000 | grouped-integer-midpoints | interval=10 | 58 | 1241697 / 1247228 / 1252257 (0.3) | 384421 / 387737 / 390692 (0.6) | 3.217× |
| float64 | 1000 | grouped-float-midpoints | interval=0.5 | 58 | 1552170 / 1560826 / 1582567 (0.6) | 423534 / 428584 / 433252 (0.6) | 3.642× |

#### `median_high`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | signed-uniform | — | 58 | 1237586 / 1243668 / 1350508 (2.8) | 449371 / 451595 / 457867 (0.6) | 2.754× |
| int64 | 100000 | signed-uniform | — | 1 | 10624269 / 10695893 / 10889746 (0.9) | 3971174 / 3982465 / 4058397 (0.7) | 2.686× |
| float64 | 100000 | float-uniform | — | 1 | 10859405 / 10904830 / 11134129 (1.0) | 5440498 / 5528172 / 6555525 (5.8) | 1.973× |
| float64 | 32 | float-uniform | — | 3276 | 1918773 / 1929513 / 2052765 (2.1) | 878565 / 901398 / 908741 (1.0) | 2.141× |
| int64 | 100000 | reverse-integers | — | 1 | 323796 / 333104 / 352901 (2.8) | 478296 / 493344 / 509765 (2.0) | 0.675× |
| int64 | 1000 | reverse-integers | — | 58 | 168525 / 168947 / 388708 (35.8) | 195075 / 202049 / 361066 (27.5) | 0.836× |
| float64 | 1000 | float-uniform | — | 58 | 1544213 / 1553610 / 1595048 (0.9) | 467426 / 473767 / 491961 (1.4) | 3.279× |
| int64 | 1000000 | signed-uniform | — | 1 | 165850416 / 167355024 / 171158978 (1.0) | 36712422 / 37163959 / 44186215 (6.0) | 4.503× |
| int64 | 32 | signed-uniform | — | 3276 | 1550746 / 1569110 / 1679356 (2.3) | 799939 / 805049 / 806471 (0.3) | 1.949× |
| int64 | 1000 | sorted-integers | — | 58 | 165761 / 166072 / 171782 (1.2) | 165039 / 173495 / 413064 (42.6) | 0.957× |
| int64 | 1000 | duplicate-heavy-integers | — | 58 | 1024541 / 1028419 / 1258249 (6.9) | 320541 / 333695 / 340549 (1.6) | 3.082× |
| int64 | 100000 | sorted-integers | — | 1 | 345999 / 363221 / 478006 (11.3) | 446848 / 449794 / 469079 (1.5) | 0.808× |
| int64 | 100000 | duplicate-heavy-integers | — | 1 | 4565925 / 4592494 / 4625065 (0.4) | 1172158 / 1183880 / 1201714 (0.7) | 3.879× |

#### `median_low`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | signed-uniform | — | 58 | 1241353 / 1250761 / 1292950 (1.2) | 440585 / 444412 / 453359 (0.9) | 2.814× |
| int64 | 1000000 | signed-uniform | — | 1 | 163036991 / 166496617 / 173021636 (1.8) | 38096630 / 38414875 / 38819904 (0.5) | 4.334× |
| int64 | 32 | signed-uniform | — | 3276 | 1614242 / 1616346 / 1628479 (0.3) | 847787 / 886570 / 994703 (5.3) | 1.823× |
| int64 | 100000 | sorted-integers | — | 1 | 306033 / 311213 / 335919 (2.7) | 714288 / 820787 / 885709 (6.4) | 0.379× |
| int64 | 1000 | sorted-integers | — | 58 | 162715 / 163426 / 246141 (14.8) | 164878 / 165440 / 169166 (1.0) | 0.988× |
| float64 | 32 | float-uniform | — | 3276 | 2078474 / 2088543 / 2148355 (1.1) | 789099 / 803395 / 825196 (1.3) | 2.600× |
| int64 | 100000 | signed-uniform | — | 1 | 10752642 / 10832071 / 11070318 (0.8) | 3904187 / 3929414 / 3938742 (0.3) | 2.757× |
| int64 | 100000 | duplicate-heavy-integers | — | 1 | 4612827 / 4628105 / 6041435 (9.8) | 1014662 / 1027596 / 1038126 (0.7) | 4.504× |
| float64 | 100000 | float-uniform | — | 1 | 10948536 / 11110851 / 11439687 (1.5) | 5355029 / 5427576 / 5651175 (1.5) | 2.047× |
| int64 | 1000 | duplicate-heavy-integers | — | 58 | 1033007 / 1037245 / 1073463 (1.2) | 215314 / 225282 / 232717 (2.8) | 4.604× |
| int64 | 1000 | reverse-integers | — | 58 | 172684 / 172854 / 175760 (0.5) | 200586 / 201538 / 207118 (0.9) | 0.858× |
| int64 | 100000 | reverse-integers | — | 1 | 342462 / 347732 / 911098 (41.4) | 471675 / 483337 / 537097 (4.5) | 0.719× |
| float64 | 1000 | float-uniform | — | 58 | 1559916 / 1571768 / 1579613 (0.4) | 465854 / 468068 / 471234 (0.4) | 3.358× |

#### `mode`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| string | 32 | constant-strings | — | 1000 | 1928029 / 1933690 / 1999874 (1.1) | 3774525 / 4216423 / 5019956 (8.5) | 0.459× |
| string | 32 | mostly-unique-strings | — | 1000 | 2662395 / 2687391 / 3095494 (4.8) | 5733293 / 5936353 / 5987289 (1.3) | 0.453× |
| string | 1000 | mostly-unique-strings | — | 5 | 226674 / 228478 / 236994 (1.5) | 22075685 / 22363604 / 22663325 (0.7) | 0.010× |
| string | 1000 | few-repeated-strings | — | 5 | 105066 / 184706 / 249056 (36.5) | 8106622 / 8230764 / 8466896 (1.3) | 0.022× |
| string | 1000 | constant-strings | — | 5 | 118703 / 203662 / 218369 (16.3) | 17798975 / 18676989 / 20123378 (4.0) | 0.011× |
| int64 | 10000 | few-repeated-integers | — | 1 | 241192 / 242084 / 245991 (0.7) | 44648103 / 44785570 / 44961810 (0.2) | 0.005× |
| int64 | 10000 | mostly-unique-integers | — | 1 | 468408 / 472265 / 504796 (2.3) | 44687176 / 44754823 / 45054214 (0.3) | 0.011× |
| int64 | 32 | mostly-unique-integers | — | 1000 | 2751757 / 2767386 / 2988320 (2.6) | 479168 / 479208 / 509084 (2.0) | 5.775× |
| int64 | 32 | few-repeated-integers | — | 1000 | 2221094 / 2226673 / 2238336 (0.2) | 484097 / 485190 / 488996 (0.3) | 4.589× |
| int64 | 1000 | few-repeated-integers | — | 5 | 105558 / 105798 / 154049 (13.4) | 2242785 / 2265227 / 2269896 (0.4) | 0.047× |
| int64 | 10000 | constant-integers | — | 1 | 261640 / 264276 / 267251 (0.6) | 44294334 / 44393039 / 44435588 (0.1) | 0.006× |
| int64 | 1000 | constant-integers | — | 5 | 131626 / 133430 / 137197 (1.3) | 2240562 / 2255149 / 2404008 (2.1) | 0.059× |
| int64 | 1000 | mostly-unique-integers | — | 5 | 233077 / 368551 / 529994 (26.3) | 2228479 / 2238699 / 2287390 (0.8) | 0.165× |
| int64 | 32 | constant-integers | — | 1000 | 2062799 / 2069121 / 2076475 (0.2) | 479199 / 479520 / 493886 (0.9) | 4.315× |
| string | 32 | few-repeated-strings | — | 1000 | 1994151 / 2001083 / 2034135 (0.6) | 1676845 / 1743691 / 1785049 (2.2) | 1.148× |

#### `multimode`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| string | 1000 | constant-strings | — | 5 | 116488 / 117420 / 263503 (34.2) | 25966320 / 27058235 / 28665652 (2.7) | 0.004× |
| int64 | 10000 | constant-integers | — | 1 | 250169 / 250609 / 254607 (0.6) | 54730877 / 54832578 / 54981205 (0.2) | 0.005× |
| int64 | 32 | mostly-unique-integers | — | 1000 | 2782951 / 2805192 / 2908406 (1.5) | 859148 / 863256 / 865932 (0.2) | 3.250× |
| string | 1000 | mostly-unique-strings | — | 5 | 529361 / 943487 / 1060987 (21.1) | 32404859 / 33394241 / 33847740 (1.6) | 0.028× |
| string | 32 | constant-strings | — | 1000 | 1780975 / 1789130 / 1820078 (0.7) | 6079234 / 6558451 / 9665870 (15.5) | 0.273× |
| int64 | 1000 | mostly-unique-integers | — | 5 | 301064 / 304330 / 323426 (2.1) | 2778944 / 2785667 / 2860788 (0.9) | 0.109× |
| int64 | 10000 | few-repeated-integers | — | 1 | 243687 / 380442 / 444582 (22.9) | 38565160 / 39063583 / 39493408 (0.8) | 0.010× |
| int64 | 32 | constant-integers | — | 1000 | 1736883 / 3299931 / 3542836 (19.0) | 724196 / 728655 / 741208 (0.6) | 4.529× |
| string | 32 | few-repeated-strings | — | 1000 | 1989146 / 2003514 / 2010506 (0.4) | 1936137 / 1966103 / 2059829 (2.0) | 1.019× |
| int64 | 32 | few-repeated-integers | — | 1000 | 1989058 / 1993396 / 2021318 (0.5) | 609101 / 615815 / 717024 (5.1) | 3.237× |
| int64 | 1000 | constant-integers | — | 5 | 131236 / 131757 / 135534 (1.0) | 2770785 / 2779882 / 2793537 (0.2) | 0.047× |
| int64 | 1000 | few-repeated-integers | — | 5 | 103504 / 103755 / 110968 (2.2) | 2083657 / 2089579 / 2102232 (0.3) | 0.050× |
| string | 1000 | few-repeated-strings | — | 5 | 104897 / 105147 / 109736 (1.4) | 7813372 / 7866832 / 7941703 (0.6) | 0.013× |
| string | 32 | mostly-unique-strings | — | 1000 | 4419568 / 4449184 / 4562737 (1.0) | 8847292 / 9187310 / 9241781 (1.4) | 0.484× |
| int64 | 10000 | mostly-unique-integers | — | 1 | 631966 / 640972 / 645140 (0.6) | 54393387 / 54528210 / 54723137 (0.2) | 0.012× |

#### `pstdev`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 1000000 | large-offset-low-variance | — | 1 | 346264500 / 351477234 / 357248689 (0.9) | 6261529 / 7712654 / 7998510 (8.4) | 45.572× |
| int64 | 32 | signed-uniform | — | 8192 | 115235593 / 115723828 / 115958167 (0.2) | 4521033 / 4530070 / 4648421 (0.8) | 25.546× |
| float64 | 100000 | float-uniform | — | 2 | 76890672 / 78101598 / 79143611 (0.9) | 940842 / 960368 / 997187 (1.8) | 81.325× |
| int64 | 1000000 | constant-integers | — | 1 | 163026400 / 163988663 / 165465742 (0.5) | 3799035 / 4056968 / 4724729 (6.8) | 40.421× |
| float64 | 1000 | float-uniform | — | 262 | 111050568 / 111685349 / 113205846 (0.5) | 1322167 / 1327146 / 1352073 (0.6) | 84.155× |
| float64 | 1000 | constant-floats | — | 262 | 52871164 / 53152951 / 53246537 (0.3) | 529783 / 538178 / 588432 (3.6) | 98.765× |
| float64 | 1000000 | float-uniform | — | 1 | 365340164 / 379276863 / 383538815 (1.3) | 6941787 / 7326377 / 9065225 (8.5) | 51.769× |
| int64 | 1000 | signed-uniform | — | 262 | 49920697 / 50214467 / 50883511 (0.6) | 1389814 / 1394663 / 1710936 (6.9) | 36.005× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 73037461 / 73533231 / 78406984 (2.1) | 933229 / 940513 / 962273 (1.0) | 78.184× |
| int64 | 100000 | constant-integers | — | 2 | 32747801 / 32870841 / 33267755 (0.5) | 384921 / 396152 / 419657 (2.5) | 82.975× |
| float64 | 32 | large-offset-low-variance | — | 8192 | 258318316 / 259116056 / 260308100 (0.2) | 4202688 / 4233585 / 4341227 (0.9) | 61.205× |
| float64 | 1000000 | constant-floats | — | 1 | 192275414 / 193162132 / 193785588 (0.3) | 3192264 / 3896334 / 4788166 (11.8) | 49.575× |
| float64 | 100000 | constant-floats | — | 2 | 38693595 / 38825392 / 39014776 (0.2) | 342953 / 347281 / 376806 (3.1) | 111.798× |
| float64 | 32 | float-uniform | — | 8192 | 295010192 / 296643514 / 298152189 (0.4) | 4130935 / 4160280 / 4171972 (0.3) | 71.304× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 99141586 / 99313348 / 99731080 (0.2) | 1321798 / 1324854 / 1332979 (0.2) | 74.962× |
| int64 | 1000000 | signed-uniform | — | 1 | 183574611 / 184716513 / 194808895 (1.8) | 6455805 / 7297343 / 8111028 (6.9) | 25.313× |
| int64 | 1000 | constant-integers | — | 262 | 44531068 / 44882939 / 45021308 (0.4) | 591930 / 595307 / 603962 (0.6) | 75.395× |
| int64 | 100000 | signed-uniform | — | 2 | 38363661 / 39997938 / 47341331 (6.1) | 978305 / 1005907 / 1019141 (1.3) | 39.763× |

#### `pvariance`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| int64 | 1000 | constant-integers | — | 262 | 44408116 / 44678862 / 44810087 (0.4) | 1052350 / 1055715 / 1158869 (3.1) | 42.321× |
| float64 | 32 | float-uniform | — | 8192 | 354109407 / 355636628 / 360149359 (0.7) | 4022298 / 4031305 / 4257559 (1.8) | 88.219× |
| float64 | 100000 | constant-floats | — | 2 | 39219528 / 39322450 / 39481058 (0.2) | 636541 / 642863 / 794378 (9.1) | 61.168× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 72599251 / 72926324 / 73595507 (0.5) | 766405 / 790239 / 829453 (2.6) | 92.284× |
| int64 | 100000 | constant-integers | — | 2 | 32857056 / 33546025 / 39141584 (5.8) | 782345 / 995925 / 1293503 (19.3) | 33.683× |
| float64 | 32 | large-offset-low-variance | — | 8192 | 264818404 / 265667851 / 267543317 (0.3) | 3999510 / 4024677 / 4109516 (0.8) | 66.010× |
| float64 | 1000 | constant-floats | — | 262 | 53119422 / 53450613 / 56479644 (2.1) | 917288 / 925814 / 1420210 (15.5) | 57.734× |
| int64 | 1000 | signed-uniform | — | 262 | 49338571 / 50794598 / 52341837 (1.8) | 1237759 / 1241485 / 1358205 (3.3) | 40.914× |
| int64 | 1000000 | constant-integers | — | 1 | 162125243 / 163563719 / 165228200 (0.7) | 5055643 / 5747860 / 6750569 (9.6) | 28.456× |
| int64 | 1000000 | signed-uniform | — | 1 | 183845323 / 188945731 / 190283038 (1.2) | 5876774 / 6365840 / 7857135 (9.9) | 29.681× |
| int64 | 100000 | signed-uniform | — | 2 | 37338278 / 37452451 / 38158234 (0.6) | 845886 / 863178 / 984675 (5.5) | 43.389× |
| float64 | 1000000 | float-uniform | — | 1 | 369040319 / 381871110 / 386906374 (1.6) | 5363042 / 6124148 / 7060423 (8.9) | 62.355× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 98567557 / 98795725 / 99456744 (0.3) | 1100103 / 1117816 / 1978790 (21.9) | 88.383× |
| int64 | 32 | signed-uniform | — | 8192 | 110284097 / 111604422 / 119125755 (2.7) | 4248615 / 4308036 / 4325459 (0.5) | 25.906× |
| float64 | 1000 | float-uniform | — | 262 | 111401811 / 112147108 / 113145631 (0.5) | 1100233 / 1104340 / 1166707 (1.8) | 101.551× |
| float64 | 100000 | float-uniform | — | 2 | 78777181 / 80406246 / 82209848 (1.4) | 806562 / 836298 / 1523377 (25.8) | 96.145× |
| float64 | 1000000 | constant-floats | — | 1 | 191806657 / 193171148 / 200046190 (1.2) | 4851599 / 5616304 / 6549603 (9.5) | 34.395× |
| float64 | 1000000 | large-offset-low-variance | — | 1 | 345261071 / 348841106 / 351627339 (0.5) | 5455693 / 6287633 / 7215594 (10.4) | 55.481× |

#### `quantiles`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 1000000 | float-uniform | exclusive, n=4 | 1 | 195757416 / 200036599 / 204925182 (1.4) | 66836025 / 67507352 / 67901789 (0.5) | 2.963× |
| float64 | 1000 | duplicate-heavy-floats | inclusive, n=10 | 58 | 1452889 / 1459602 / 1481663 (0.6) | 239098 / 239328 / 245610 (0.9) | 6.099× |
| float64 | 1000 | float-uniform | inclusive, n=4 | 58 | 1593071 / 1596368 / 1599424 (0.1) | 486120 / 489075 / 493583 (0.5) | 3.264× |
| int64 | 100000 | sorted-integers | inclusive, n=10 | 1 | 296645 / 311162 / 361476 (5.7) | 511157 / 515294 / 531374 (1.5) | 0.604× |
| int64 | 100000 | signed-uniform | exclusive, n=4 | 1 | 10672967 / 10786570 / 10865377 (0.5) | 3877938 / 3923293 / 4147323 (2.0) | 2.749× |
| float64 | 100000 | reverse-floats | exclusive, n=4 | 1 | 446896 / 480820 / 519432 (4.6) | 510826 / 517299 / 572462 (3.4) | 0.929× |
| float64 | 100000 | float-uniform | exclusive, n=10 | 1 | 10963573 / 11132599 / 11824053 (2.3) | 5329666 / 5438931 / 5721610 (1.9) | 2.047× |
| int64 | 1000000 | signed-uniform | inclusive, n=10 | 1 | 161989572 / 163188939 / 167638671 (1.0) | 38425439 / 38653114 / 39319232 (0.8) | 4.222× |
| int64 | 100000 | reverse-integers | inclusive, n=10 | 1 | 314579 / 321842 / 420347 (9.4) | 535753 / 544569 / 602838 (3.5) | 0.591× |
| int64 | 100000 | duplicate-heavy-integers | exclusive, n=4 | 1 | 4606423 / 4622964 / 4699407 (0.7) | 1147829 / 1156155 / 1234571 (2.8) | 3.999× |
| float64 | 100000 | sorted-floats | exclusive, n=10 | 1 | 408555 / 412762 / 435866 (2.5) | 499475 / 506117 / 538328 (2.6) | 0.816× |
| int64 | 32 | signed-uniform | exclusive, n=10 | 3276 | 6664316 / 6718277 / 7657115 (4.4) | 1802204 / 1811912 / 1817072 (0.3) | 3.708× |
| float64 | 100000 | sorted-floats | exclusive, n=4 | 1 | 406932 / 414897 / 516628 (8.5) | 484277 / 494366 / 499715 (1.0) | 0.839× |
| int64 | 1000000 | signed-uniform | exclusive, n=4 | 1 | 161583938 / 162204240 / 164570419 (0.7) | 39482157 / 40632641 / 43775876 (4.1) | 3.992× |
| int64 | 100000 | sorted-integers | exclusive, n=4 | 1 | 298819 / 311343 / 323526 (2.9) | 510275 / 514333 / 525794 (0.9) | 0.605× |
| float64 | 100000 | sorted-floats | inclusive, n=10 | 1 | 427300 / 438481 / 639437 (13.9) | 492402 / 498504 / 506668 (1.0) | 0.880× |
| float64 | 1000000 | float-uniform | exclusive, n=10 | 1 | 191421418 / 195540249 / 204910888 (2.3) | 66117585 / 66372692 / 67092921 (0.5) | 2.946× |
| float64 | 1000 | float-uniform | exclusive, n=10 | 58 | 1685186 / 1703529 / 1844704 (2.7) | 780732 / 791622 / 806851 (0.9) | 2.152× |
| float64 | 100000 | reverse-floats | inclusive, n=4 | 1 | 447868 / 455213 / 496069 (3.1) | 521797 / 596978 / 870941 (20.2) | 0.763× |
| int64 | 100000 | duplicate-heavy-integers | exclusive, n=10 | 1 | 4613870 / 4625933 / 4670196 (0.4) | 1242417 / 1249811 / 1255531 (0.3) | 3.701× |
| float64 | 1000 | duplicate-heavy-floats | exclusive, n=4 | 58 | 1403950 / 1408899 / 1502834 (2.2) | 235651 / 241472 / 245851 (1.0) | 5.835× |
| int64 | 1000 | signed-uniform | exclusive, n=10 | 58 | 1331323 / 1339509 / 1357151 (0.5) | 493744 / 497763 / 503844 (0.5) | 2.691× |
| int64 | 32 | signed-uniform | exclusive, n=4 | 3276 | 3821306 / 3841855 / 3971969 (1.1) | 1582974 / 1599565 / 1624892 (0.7) | 2.402× |
| float64 | 32 | float-uniform | exclusive, n=4 | 3276 | 4249729 / 4273263 / 4349456 (0.8) | 1255191 / 1264939 / 1274077 (0.5) | 3.378× |
| float64 | 1000 | float-uniform | exclusive, n=4 | 58 | 1582654 / 1590739 / 1598704 (0.3) | 453198 / 467877 / 781043 (21.4) | 3.400× |
| int64 | 100000 | duplicate-heavy-integers | inclusive, n=4 | 1 | 4585671 / 4607131 / 4678113 (0.7) | 1183688 / 1196331 / 1282353 (2.5) | 3.851× |
| float64 | 100000 | duplicate-heavy-floats | exclusive, n=10 | 1 | 4994637 / 5031316 / 5516445 (3.2) | 1501252 / 1550524 / 1568548 (1.4) | 3.245× |
| int64 | 100000 | reverse-integers | inclusive, n=4 | 1 | 325189 / 340518 / 401091 (5.9) | 544139 / 594634 / 639689 (5.9) | 0.573× |
| int64 | 1000 | signed-uniform | exclusive, n=4 | 58 | 1273455 / 1279727 / 1285709 (0.3) | 505958 / 510466 / 523731 (1.0) | 2.507× |
| int64 | 100000 | sorted-integers | exclusive, n=10 | 1 | 313818 / 316022 / 328746 (1.3) | 515345 / 525495 / 762428 (14.4) | 0.601× |
| int64 | 100000 | signed-uniform | inclusive, n=4 | 1 | 10626500 / 10907507 / 11865182 (3.3) | 3997831 / 4050630 / 4475837 (3.4) | 2.693× |
| int64 | 100000 | reverse-integers | exclusive, n=10 | 1 | 327924 / 328726 / 346790 (2.3) | 534752 / 560891 / 636703 (6.4) | 0.586× |
| int64 | 1000 | signed-uniform | inclusive, n=10 | 58 | 1313411 / 1319893 / 1323811 (0.2) | 496320 / 499687 / 510306 (0.9) | 2.641× |
| int64 | 1000000 | signed-uniform | inclusive, n=4 | 1 | 163488063 / 167331175 / 169095872 (1.2) | 39428598 / 39769517 / 40230160 (0.7) | 4.208× |
| int64 | 100000 | duplicate-heavy-integers | inclusive, n=10 | 1 | 4608116 / 4639756 / 4780829 (1.1) | 1194258 / 1214366 / 1253739 (1.5) | 3.821× |
| int64 | 100000 | sorted-integers | inclusive, n=4 | 1 | 316143 / 328515 / 332433 (1.7) | 510928 / 521297 / 531036 (1.3) | 0.630× |
| float64 | 32 | float-uniform | inclusive, n=10 | 3276 | 6735874 / 6871007 / 12177262 (23.1) | 1323290 / 1347726 / 1524908 (4.4) | 5.098× |
| int64 | 32 | signed-uniform | inclusive, n=10 | 3276 | 6267827 / 6282044 / 6327529 (0.3) | 1824229 / 1832494 / 1877389 (0.9) | 3.428× |
| float64 | 100000 | float-uniform | inclusive, n=10 | 1 | 10948950 / 11101596 / 11376091 (1.2) | 5362921 / 5400030 / 5478568 (0.6) | 2.056× |
| float64 | 100000 | sorted-floats | inclusive, n=4 | 1 | 420749 / 434544 / 456105 (2.6) | 485450 / 489498 / 502532 (1.1) | 0.888× |
| float64 | 100000 | duplicate-heavy-floats | inclusive, n=4 | 1 | 4990745 / 5052600 / 5277512 (1.9) | 1469345 / 1501014 / 1544004 (1.5) | 3.366× |
| float64 | 1000000 | float-uniform | inclusive, n=4 | 1 | 195114539 / 200170827 / 208552540 (2.0) | 67006980 / 67527185 / 67878503 (0.4) | 2.964× |
| int64 | 1000 | duplicate-heavy-integers | exclusive, n=4 | 58 | 1073382 / 1077039 / 1081517 (0.2) | 263294 / 265297 / 616185 (39.0) | 4.060× |
| float64 | 100000 | duplicate-heavy-floats | inclusive, n=10 | 1 | 5076057 / 5096535 / 5368845 (1.9) | 1603195 / 1621660 / 1636598 (0.6) | 3.143× |
| int64 | 100000 | signed-uniform | inclusive, n=10 | 1 | 10813044 / 10926747 / 11198016 (1.2) | 4007845 / 4058149 / 4097413 (0.7) | 2.693× |
| float64 | 32 | float-uniform | inclusive, n=4 | 3276 | 4197379 / 4234088 / 4279454 (0.5) | 1225317 / 1231359 / 1241677 (0.4) | 3.439× |
| int64 | 1000 | duplicate-heavy-integers | inclusive, n=10 | 58 | 1126142 / 1129818 / 1138815 (0.4) | 263354 / 276338 / 281898 (2.3) | 4.089× |
| int64 | 1000 | duplicate-heavy-integers | inclusive, n=4 | 58 | 1050310 / 1055058 / 1068624 (0.5) | 258625 / 260409 / 273503 (1.7) | 4.052× |
| float64 | 1000000 | float-uniform | inclusive, n=10 | 1 | 190724230 / 191956951 / 196018668 (1.0) | 66520659 / 66903076 / 67151482 (0.2) | 2.869× |
| int64 | 1000000 | signed-uniform | exclusive, n=10 | 1 | 159385770 / 160675486 / 164796007 (1.0) | 37952170 / 38522229 / 38738795 (0.7) | 4.171× |
| int64 | 32 | signed-uniform | inclusive, n=4 | 3276 | 3698856 / 3718693 / 3859547 (1.5) | 1654282 / 1668940 / 1719114 (1.3) | 2.228× |
| int64 | 100000 | signed-uniform | exclusive, n=10 | 1 | 10728429 / 10918616 / 11499174 (2.2) | 3930320 / 3954947 / 4793961 (7.5) | 2.761× |
| int64 | 100000 | reverse-integers | exclusive, n=4 | 1 | 345217 / 352170 / 369092 (2.3) | 1007940 / 1025624 / 1121172 (3.1) | 0.343× |
| float64 | 32 | float-uniform | exclusive, n=10 | 3276 | 7304218 / 7335577 / 7376363 (0.3) | 1427236 / 1434460 / 2374654 (19.0) | 5.114× |
| int64 | 1000 | duplicate-heavy-integers | exclusive, n=10 | 58 | 1151830 / 1164133 / 1269251 (2.9) | 279243 / 280155 / 286387 (0.9) | 4.155× |
| float64 | 100000 | duplicate-heavy-floats | exclusive, n=4 | 1 | 5074566 / 5166679 / 5897941 (5.2) | 1554886 / 1574753 / 2256611 (13.0) | 3.281× |
| float64 | 100000 | reverse-floats | inclusive, n=10 | 1 | 467076 / 479860 / 491111 (1.6) | 528622 / 536636 / 562715 (2.0) | 0.894× |
| float64 | 100000 | reverse-floats | exclusive, n=10 | 1 | 473979 / 506991 / 1025533 (28.3) | 516609 / 537688 / 650460 (8.3) | 0.943× |
| float64 | 1000 | duplicate-heavy-floats | inclusive, n=4 | 58 | 1355843 / 1368216 / 1394075 (0.8) | 234289 / 238247 / 239990 (0.9) | 5.743× |
| float64 | 100000 | float-uniform | exclusive, n=4 | 1 | 10905352 / 11129993 / 11506679 (1.6) | 5227353 / 5306201 / 5435393 (1.0) | 2.098× |
| float64 | 1000 | float-uniform | inclusive, n=10 | 58 | 1641639 / 1647249 / 1678277 (0.9) | 463329 / 465062 / 647343 (11.7) | 3.542× |
| int64 | 1000 | signed-uniform | inclusive, n=4 | 58 | 1267788 / 1271705 / 1330526 (1.5) | 488716 / 491182 / 496080 (0.5) | 2.589× |
| float64 | 100000 | float-uniform | inclusive, n=4 | 1 | 10957501 / 11025578 / 11302087 (1.1) | 5353330 / 5382194 / 5423502 (0.4) | 2.049× |
| float64 | 1000 | duplicate-heavy-floats | exclusive, n=10 | 58 | 1481608 / 1485255 / 1512937 (0.6) | 239198 / 244108 / 250369 (1.4) | 6.084× |

#### `stdev`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 1000000 | float-uniform | — | 1 | 373049403 / 380548870 / 384650725 (1.1) | 6388897 / 7460754 / 8064914 (8.2) | 51.007× |
| int64 | 1000 | signed-uniform | — | 262 | 49683448 / 50294763 / 51626285 (1.5) | 1390503 / 1398388 / 1401784 (0.3) | 35.966× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 71370703 / 71596236 / 71820876 (0.2) | 945771 / 978221 / 1010212 (1.9) | 73.190× |
| int64 | 1000 | constant-integers | — | 262 | 44581340 / 44853219 / 45349618 (0.5) | 594373 / 598942 / 952323 (17.1) | 74.887× |
| float64 | 1000 | float-uniform | — | 262 | 110046990 / 110831470 / 119306170 (2.5) | 1333016 / 1337244 / 1413918 (1.8) | 82.881× |
| int64 | 32 | signed-uniform | — | 8192 | 116001229 / 116339501 / 123071349 (1.8) | 4488186 / 4508153 / 4525055 (0.2) | 25.806× |
| float64 | 32 | large-offset-low-variance | — | 8192 | 250470529 / 251350771 / 252971998 (0.3) | 4200458 / 4234461 / 4511060 (2.4) | 59.358× |
| float64 | 100000 | float-uniform | — | 2 | 77881548 / 78384179 / 78840487 (0.4) | 968886 / 991187 / 1148683 (6.0) | 79.081× |
| int64 | 1000000 | constant-integers | — | 1 | 162718774 / 163518494 / 164423371 (0.4) | 3938790 / 4146800 / 5788426 (12.7) | 39.432× |
| float64 | 100000 | constant-floats | — | 2 | 38691438 / 38723798 / 39108510 (0.4) | 364954 / 373831 / 435506 (5.4) | 103.586× |
| int64 | 1000000 | signed-uniform | — | 1 | 183631957 / 184911514 / 187699826 (0.7) | 6532152 / 7252631 / 8073370 (6.0) | 25.496× |
| float64 | 1000 | constant-floats | — | 262 | 52503270 / 52707272 / 52925491 (0.2) | 528330 / 532798 / 539651 (0.7) | 98.925× |
| int64 | 100000 | signed-uniform | — | 2 | 37679909 / 38885929 / 39234383 (1.3) | 982150 / 1008169 / 1031633 (1.7) | 38.571× |
| int64 | 100000 | constant-integers | — | 2 | 32897263 / 33134708 / 33691111 (0.8) | 383128 / 392155 / 412273 (2.6) | 84.494× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 98991623 / 99772678 / 100564663 (0.5) | 1325926 / 1332008 / 1335533 (0.2) | 74.904× |
| float64 | 1000000 | large-offset-low-variance | — | 1 | 346346331 / 351675034 / 355302914 (0.9) | 7147605 / 7524431 / 9383939 (8.6) | 46.738× |
| float64 | 32 | float-uniform | — | 8192 | 318647350 / 320820098 / 321394388 (0.3) | 4200919 / 4216648 / 4239861 (0.3) | 76.084× |
| float64 | 1000000 | constant-floats | — | 1 | 194184604 / 194788740 / 195616099 (0.2) | 2968419 / 3714116 / 4613424 (13.5) | 52.446× |

#### `variance`

| Type | n | Distribution | Parameters | Calls/sample | Python min / median / max (CV%) | Mojo min / median / max (CV%) | Batch speedup |
|---|---:|---|---|---:|---:|---:|---:|
| float64 | 32 | large-offset-low-variance | — | 8192 | 230952629 / 232332109 / 233593925 (0.3) | 4030031 / 4049798 / 4217412 (1.3) | 57.369× |
| int64 | 100000 | signed-uniform | — | 2 | 37252266 / 37357123 / 37841440 (0.5) | 849821 / 893613 / 961920 (3.4) | 41.805× |
| float64 | 100000 | constant-floats | — | 2 | 39145086 / 39452120 / 41145161 (1.8) | 657170 / 684822 / 953285 (12.2) | 57.609× |
| float64 | 1000000 | float-uniform | — | 1 | 369649404 / 374041482 / 376204398 (0.6) | 5468471 / 6293506 / 7122028 (8.2) | 59.433× |
| int64 | 32 | signed-uniform | — | 8192 | 110983772 / 111178546 / 112272735 (0.3) | 4285125 / 4349946 / 7762367 (27.8) | 25.559× |
| int64 | 100000 | constant-integers | — | 2 | 32752036 / 32856811 / 33093456 (0.4) | 719848 / 748132 / 935001 (8.1) | 43.918× |
| float64 | 100000 | float-uniform | — | 2 | 76606272 / 78503007 / 87582485 (4.2) | 795640 / 815658 / 923130 (4.9) | 96.245× |
| float64 | 1000 | constant-floats | — | 262 | 52977343 / 53111214 / 53441433 (0.3) | 926114 / 931244 / 940191 (0.4) | 57.033× |
| float64 | 100000 | large-offset-low-variance | — | 2 | 72126371 / 72393853 / 73108623 (0.4) | 767688 / 779981 / 821559 (2.1) | 92.815× |
| int64 | 1000000 | signed-uniform | — | 1 | 181457185 / 182852406 / 183793042 (0.4) | 5899613 / 6385904 / 7151559 (7.2) | 28.634× |
| float64 | 1000000 | large-offset-low-variance | — | 1 | 347564939 / 353788975 / 357977252 (1.1) | 5881080 / 6659739 / 7607816 (7.5) | 53.124× |
| float64 | 1000 | float-uniform | — | 262 | 111181906 / 112043422 / 112511631 (0.4) | 1093659 / 1097566 / 1100252 (0.2) | 102.084× |
| float64 | 1000 | large-offset-low-variance | — | 262 | 99016880 / 99186378 / 99369130 (0.1) | 1095273 / 1101625 / 1244222 (4.8) | 90.036× |
| int64 | 1000000 | constant-integers | — | 1 | 163390618 / 163682766 / 164316794 (0.2) | 4924292 / 5828687 / 8139780 (16.7) | 28.082× |
| int64 | 1000 | signed-uniform | — | 262 | 48216789 / 48690227 / 50448864 (1.7) | 1198406 / 1211021 / 1236448 (0.8) | 40.206× |
| float64 | 1000000 | constant-floats | — | 1 | 191037535 / 193059655 / 193949318 (0.4) | 5162661 / 5224327 / 6113063 (6.0) | 36.954× |
| float64 | 32 | float-uniform | — | 8192 | 265073364 / 265893743 / 276805311 (1.4) | 4029937 / 4073560 / 4757502 (5.2) | 65.273× |
| int64 | 1000 | constant-integers | — | 262 | 44625031 / 44735639 / 44909705 (0.2) | 1048156 / 1051112 / 1059096 (0.3) | 42.560× |

## Scaling and interpretation

- The frequency functions use equality scans and are O(n²) in the current implementation. Their largest measured cases are 10,000 elements; extending this algorithm to 100,000 or 1,000,000 elements would require 10¹⁰ or 10¹² pairwise checks and was not practical. The 10,000-element cases intentionally expose this scaling cost rather than hiding it in tiny-only measurements.
- Median functions and quantiles sort a copy, so their timings include O(n log n) sorting and the associated allocation. No result is presented as selection-only cost.
- Mean, geometric/harmonic mean, variance, and standard deviation are linear in input size; numerical safeguards and list traversals are part of the measured implementations.
- Per-case variation is retained in the tables and raw samples. High CV indicates noisy measurements; no samples were discarded. Runs are from one host and should not be generalized to other machines or compiler/runtime versions.
- There is no universal speedup claim. Run comparisons and per-case ratios must be interpreted with the batch-loop limitation above.

## Reproduction

From the repository root with the Statistics Pixi environment installed:

```sh
pixi run --manifest-path libraries/statistics/pixi.toml python libraries/statistics/benchmarks/run_benchmarks.py --runs 2 --output-dir /tmp/pyromojo-statistics-benchmark
```

The runner writes raw JSON for each run, environment metadata, and this report to the output directory. No benchmark output is required in the repository beyond this reviewed report.
