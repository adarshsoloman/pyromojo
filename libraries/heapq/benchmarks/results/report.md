# Heapq Benchmark Results

Generated: `2026-12-01T22:09:48+0530`  
Compiler: `Mojo 1.2.0 (2016d0cd)`  
Python: `3.12.3`  
Commit: `ffab3f0734ee26169208df0949bd9beff98687a6` (worktree was already dirty)

Native timings cover in-process API batches and prepared-heap single calls. Preparation, payload decode, list reset, process startup, and result encoding are outside those timed regions. Python timings similarly exclude fresh list setup. CLI figures are separate end-to-end process/protocol latencies and are not algorithm-speed comparisons.

Batch warmups/samples: N≤1,000: 5/25; N≤10,000: 5/15; N≤100,000: 2/7; N=1,000,000: 1/3. Single-call tests use 5/25 except N=1,000,000, which uses 5/15; each starts from a prepared heap. Every raw sample is retained.

## Environment

- OS: `PRETTY_NAME="Ubuntu 24.04.5 LTS"` (x86_64)
- CPU: `AMD Ryzen 7 6800H with Radeon Graphics`; logical CPUs: 16; benchmark affinity CPU: 0
- RAM: `15528952 kB`
- Native benchmark build elapsed: 1.13s (fresh output; compiler caches not cleared)
- CLI build elapsed: 1.02s (separate from all runtime samples)
- Mojo build flags: `default Mojo 1.2.0 settings; no extra optimization flags passed`

## Aggregate runtime by operation and N

Medians are the median of the 6 per-distribution medians. Speedup = Python / Mojo; values over 1 mean Mojo was faster. Individual distributions remain in `raw_results.json`.

| Operation | N | Mojo median (µs) | Python median (µs) | Speedup |
|---|---:|---:|---:|---:|
| heapify | 10 | 0.06 | 0.17 | 2.758× |
| heapify | 100 | 0.39 | 1.25 | 3.202× |
| heapify | 1,000 | 4.08 | 12.55 | 3.073× |
| heapify | 10,000 | 42.49 | 150.15 | 3.534× |
| heapify | 100,000 | 699.57 | 1576.48 | 2.254× |
| heapify | 1,000,000 | 7205.47 | 17849.66 | 2.477× |
| heappush | 10 | 0.17 | 0.40 | 2.329× |
| heappush | 100 | 0.76 | 3.64 | 4.779× |
| heappush | 1,000 | 6.46 | 41.19 | 6.374× |
| heappush | 10,000 | 90.71 | 456.56 | 5.033× |
| heappush | 100,000 | 1043.70 | 4614.93 | 4.422× |
| heappush | 1,000,000 | 11045.38 | 56168.96 | 5.085× |
| heappop | 10 | 0.18 | 0.53 | 3.026× |
| heappop | 100 | 2.71 | 6.81 | 2.512× |
| heappop | 1,000 | 33.55 | 97.40 | 2.903× |
| heappop | 10,000 | 610.04 | 1363.57 | 2.235× |
| heappop | 100,000 | 7964.31 | 21999.72 | 2.762× |
| heappop | 1,000,000 | 108990.55 | 668531.78 | 6.134× |
| heappushpop | 10 | 0.12 | 0.54 | 4.665× |
| heappushpop | 100 | 1.79 | 7.15 | 4.000× |
| heappushpop | 1,000 | 19.79 | 97.14 | 4.908× |
| heappushpop | 10,000 | 490.32 | 1436.64 | 2.930× |
| heappushpop | 100,000 | 6849.87 | 23819.01 | 3.477× |
| heappushpop | 1,000,000 | 93707.66 | 653434.05 | 6.973× |
| heapreplace | 10 | 0.21 | 0.65 | 3.163× |
| heapreplace | 100 | 2.90 | 9.03 | 3.117× |
| heapreplace | 1,000 | 28.01 | 127.15 | 4.540× |
| heapreplace | 10,000 | 534.77 | 1800.71 | 3.367× |
| heapreplace | 100,000 | 7286.82 | 26964.78 | 3.700× |
| heapreplace | 1,000,000 | 105750.39 | 730029.68 | 6.903× |
| heappush_then_pop | 10 | 0.41 | 1.74 | 4.242× |
| heappush_then_pop | 100 | 4.99 | 18.66 | 3.741× |
| heappush_then_pop | 1,000 | 62.31 | 232.99 | 3.739× |
| heappush_then_pop | 10,000 | 781.78 | 2125.25 | 2.718× |
| heappush_then_pop | 100,000 | 10495.62 | 40311.28 | 3.841× |
| heappush_then_pop | 1,000,000 | 138010.33 | 763049.88 | 5.529× |

## Prepared-heap single-call latency

Each sample times one public operation with an N-element heap prepared outside the timer. `heapify` is inherently a batch construction API and is not included in this table.

| Operation | Heap size N | Mojo median (µs) | Python median (µs) | Speedup |
|---|---:|---:|---:|---:|
| heappush | 10 | 0.030 | 0.130 | 4.333× |
| heappush | 100 | 0.030 | 0.150 | 5.000× |
| heappush | 1,000 | 0.030 | 0.171 | 5.700× |
| heappush | 10,000 | 0.040 | 0.366 | 9.150× |
| heappush | 100,000 | 0.180 | 2.039 | 11.328× |
| heappush | 1,000,000 | 5.705 | 6.542 | 1.147× |
| heappop | 10 | 0.050 | 0.160 | 3.200× |
| heappop | 100 | 0.060 | 0.191 | 3.175× |
| heappop | 1,000 | 0.070 | 0.250 | 3.571× |
| heappop | 10,000 | 0.090 | 0.461 | 5.122× |
| heappop | 100,000 | 0.241 | 1.658 | 6.880× |
| heappop | 1,000,000 | 3.877 | 8.085 | 2.085× |
| heappushpop | 10 | 0.041 | 0.170 | 4.146× |
| heappushpop | 100 | 0.050 | 0.205 | 4.110× |
| heappushpop | 1,000 | 0.060 | 0.280 | 4.667× |
| heappushpop | 10,000 | 0.090 | 0.501 | 5.567× |
| heappushpop | 100,000 | 0.276 | 2.600 | 9.420× |
| heappushpop | 1,000,000 | 4.830 | 7.484 | 1.550× |
| heapreplace | 10 | 0.050 | 0.191 | 3.810× |
| heapreplace | 100 | 0.060 | 0.241 | 4.017× |
| heapreplace | 1,000 | 0.060 | 0.310 | 5.175× |
| heapreplace | 10,000 | 0.080 | 0.561 | 7.013× |
| heapreplace | 100,000 | 0.290 | 3.010 | 10.363× |
| heapreplace | 1,000,000 | 6.798 | 7.269 | 1.069× |

The runtime/speedup charts below summarize batch workloads; single-call timings are tabulated separately.

## Scaling charts

![Runtime by operation](runtime.svg)

![Speedup by input size](speedup.svg)

## CLI end-to-end latency

Each CLI measurement starts a fresh process. For operations other than `heapify`, the process receives a `heapify` frame followed by one target operation frame; therefore these figures include state initialization and full-heap response serialization and are not isolated per-operation latency.

| Operation | N | Distribution | Median (ms) | Min (ms) | Max (ms) |
|---|---:|---|---:|---:|---:|
| heapify | 10 | random | 16.282 | 15.639 | 17.133 |
| heapify | 10 | ascending | 15.717 | 15.520 | 16.287 |
| heapify | 10 | descending | 15.585 | 15.222 | 16.728 |
| heapify | 10 | duplicate-heavy | 15.569 | 15.256 | 16.924 |
| heapify | 10 | negative-heavy | 15.231 | 14.496 | 15.806 |
| heapify | 10 | mixed | 15.559 | 15.141 | 15.982 |
| heapify | 100 | random | 15.164 | 14.637 | 15.709 |
| heapify | 100 | ascending | 16.037 | 15.338 | 20.854 |
| heapify | 100 | descending | 16.394 | 15.737 | 18.120 |
| heapify | 100 | duplicate-heavy | 17.241 | 15.709 | 17.968 |
| heapify | 100 | negative-heavy | 16.955 | 16.206 | 20.817 |
| heapify | 100 | mixed | 19.328 | 16.479 | 25.053 |
| heapify | 1,000 | random | 16.862 | 16.658 | 17.329 |
| heapify | 1,000 | ascending | 17.178 | 16.524 | 21.531 |
| heapify | 1,000 | descending | 17.912 | 16.190 | 18.161 |
| heapify | 1,000 | duplicate-heavy | 18.021 | 17.155 | 18.184 |
| heapify | 1,000 | negative-heavy | 18.129 | 16.268 | 19.168 |
| heapify | 1,000 | mixed | 17.080 | 16.634 | 17.835 |
| heapify | 10,000 | random | 20.553 | 19.416 | 21.901 |
| heapify | 10,000 | ascending | 19.536 | 19.088 | 20.024 |
| heapify | 10,000 | descending | 20.345 | 18.932 | 21.546 |
| heapify | 10,000 | duplicate-heavy | 19.002 | 18.514 | 19.560 |
| heapify | 10,000 | negative-heavy | 20.463 | 20.088 | 21.112 |
| heapify | 10,000 | mixed | 19.181 | 18.909 | 20.217 |
| heappush | 10 | random | 17.303 | 16.757 | 18.049 |
| heappush | 10 | ascending | 15.781 | 15.396 | 17.048 |
| heappush | 10 | descending | 15.873 | 15.406 | 15.929 |
| heappush | 10 | duplicate-heavy | 15.726 | 14.889 | 17.069 |
| heappush | 10 | negative-heavy | 15.828 | 15.150 | 16.433 |
| heappush | 10 | mixed | 15.712 | 14.923 | 17.037 |
| heappush | 100 | random | 14.935 | 14.434 | 16.145 |
| heappush | 100 | ascending | 15.080 | 15.017 | 16.090 |
| heappush | 100 | descending | 15.389 | 14.761 | 16.319 |
| heappush | 100 | duplicate-heavy | 16.024 | 15.062 | 16.995 |
| heappush | 100 | negative-heavy | 15.910 | 14.731 | 16.428 |
| heappush | 100 | mixed | 15.688 | 15.159 | 16.304 |
| heappush | 1,000 | random | 15.727 | 15.368 | 16.655 |
| heappush | 1,000 | ascending | 15.550 | 15.377 | 16.985 |
| heappush | 1,000 | descending | 15.952 | 15.678 | 16.548 |
| heappush | 1,000 | duplicate-heavy | 16.889 | 16.526 | 16.936 |
| heappush | 1,000 | negative-heavy | 16.621 | 15.978 | 16.987 |
| heappush | 1,000 | mixed | 16.629 | 16.568 | 16.961 |
| heappush | 10,000 | random | 21.385 | 20.832 | 21.562 |
| heappush | 10,000 | ascending | 20.296 | 20.063 | 20.602 |
| heappush | 10,000 | descending | 20.735 | 20.358 | 20.987 |
| heappush | 10,000 | duplicate-heavy | 19.836 | 19.524 | 20.224 |
| heappush | 10,000 | negative-heavy | 21.428 | 20.635 | 24.586 |
| heappush | 10,000 | mixed | 22.183 | 19.783 | 25.108 |
| heappop | 10 | random | 15.514 | 15.441 | 16.938 |
| heappop | 10 | ascending | 15.597 | 15.205 | 15.766 |
| heappop | 10 | descending | 15.370 | 15.125 | 15.809 |
| heappop | 10 | duplicate-heavy | 15.607 | 15.142 | 16.201 |
| heappop | 10 | negative-heavy | 15.702 | 15.325 | 16.991 |
| heappop | 10 | mixed | 15.510 | 15.348 | 15.732 |
| heappop | 100 | random | 15.557 | 14.949 | 16.147 |
| heappop | 100 | ascending | 15.379 | 15.309 | 16.001 |
| heappop | 100 | descending | 15.557 | 15.325 | 16.182 |
| heappop | 100 | duplicate-heavy | 15.746 | 15.403 | 16.481 |
| heappop | 100 | negative-heavy | 16.694 | 16.369 | 17.131 |
| heappop | 100 | mixed | 17.374 | 16.797 | 17.976 |
| heappop | 1,000 | random | 18.325 | 17.501 | 18.494 |
| heappop | 1,000 | ascending | 17.649 | 16.361 | 18.420 |
| heappop | 1,000 | descending | 16.754 | 16.540 | 17.204 |
| heappop | 1,000 | duplicate-heavy | 15.418 | 15.201 | 16.267 |
| heappop | 1,000 | negative-heavy | 15.679 | 15.278 | 16.944 |
| heappop | 1,000 | mixed | 16.931 | 16.421 | 19.602 |
| heappop | 10,000 | random | 21.239 | 19.833 | 21.571 |
| heappop | 10,000 | ascending | 19.999 | 19.360 | 21.412 |
| heappop | 10,000 | descending | 20.445 | 19.708 | 20.935 |
| heappop | 10,000 | duplicate-heavy | 19.512 | 18.950 | 20.640 |
| heappop | 10,000 | negative-heavy | 19.792 | 19.007 | 20.584 |
| heappop | 10,000 | mixed | 19.928 | 19.295 | 20.947 |
| heappushpop | 10 | random | 15.409 | 14.456 | 16.661 |
| heappushpop | 10 | ascending | 15.510 | 14.918 | 16.186 |
| heappushpop | 10 | descending | 14.950 | 14.435 | 15.551 |
| heappushpop | 10 | duplicate-heavy | 15.412 | 15.130 | 15.828 |
| heappushpop | 10 | negative-heavy | 15.548 | 14.806 | 17.817 |
| heappushpop | 10 | mixed | 15.560 | 15.056 | 16.496 |
| heappushpop | 100 | random | 14.707 | 14.287 | 15.579 |
| heappushpop | 100 | ascending | 15.457 | 15.326 | 15.999 |
| heappushpop | 100 | descending | 15.573 | 15.250 | 16.913 |
| heappushpop | 100 | duplicate-heavy | 15.841 | 14.301 | 16.180 |
| heappushpop | 100 | negative-heavy | 17.692 | 16.231 | 18.202 |
| heappushpop | 100 | mixed | 17.890 | 17.631 | 18.198 |
| heappushpop | 1,000 | random | 18.437 | 18.092 | 18.696 |
| heappushpop | 1,000 | ascending | 18.567 | 16.413 | 18.969 |
| heappushpop | 1,000 | descending | 18.351 | 18.014 | 19.024 |
| heappushpop | 1,000 | duplicate-heavy | 18.558 | 18.371 | 18.919 |
| heappushpop | 1,000 | negative-heavy | 18.386 | 18.151 | 18.527 |
| heappushpop | 1,000 | mixed | 15.731 | 15.027 | 18.977 |
| heappushpop | 10,000 | random | 20.387 | 19.915 | 20.767 |
| heappushpop | 10,000 | ascending | 20.227 | 19.329 | 20.418 |
| heappushpop | 10,000 | descending | 19.638 | 19.276 | 19.941 |
| heappushpop | 10,000 | duplicate-heavy | 20.216 | 19.470 | 20.521 |
| heappushpop | 10,000 | negative-heavy | 21.417 | 19.842 | 21.966 |
| heappushpop | 10,000 | mixed | 21.029 | 20.049 | 22.664 |
| heapreplace | 10 | random | 15.903 | 15.576 | 17.773 |
| heapreplace | 10 | ascending | 15.654 | 15.361 | 15.845 |
| heapreplace | 10 | descending | 15.988 | 15.418 | 17.017 |
| heapreplace | 10 | duplicate-heavy | 15.933 | 15.505 | 17.918 |
| heapreplace | 10 | negative-heavy | 16.849 | 15.623 | 24.292 |
| heapreplace | 10 | mixed | 15.468 | 15.335 | 15.712 |
| heapreplace | 100 | random | 15.354 | 14.825 | 16.551 |
| heapreplace | 100 | ascending | 15.343 | 14.656 | 16.657 |
| heapreplace | 100 | descending | 16.728 | 14.947 | 17.940 |
| heapreplace | 100 | duplicate-heavy | 16.198 | 15.317 | 17.174 |
| heapreplace | 100 | negative-heavy | 15.513 | 15.294 | 16.020 |
| heapreplace | 100 | mixed | 15.810 | 15.516 | 16.555 |
| heapreplace | 1,000 | random | 15.829 | 15.142 | 16.171 |
| heapreplace | 1,000 | ascending | 15.552 | 15.165 | 15.741 |
| heapreplace | 1,000 | descending | 15.940 | 15.737 | 17.803 |
| heapreplace | 1,000 | duplicate-heavy | 16.058 | 15.073 | 16.479 |
| heapreplace | 1,000 | negative-heavy | 16.385 | 15.719 | 16.510 |
| heapreplace | 1,000 | mixed | 16.529 | 15.809 | 17.099 |
| heapreplace | 10,000 | random | 20.920 | 20.587 | 21.586 |
| heapreplace | 10,000 | ascending | 20.474 | 19.940 | 20.897 |
| heapreplace | 10,000 | descending | 22.455 | 19.713 | 24.400 |
| heapreplace | 10,000 | duplicate-heavy | 19.775 | 19.286 | 20.996 |
| heapreplace | 10,000 | negative-heavy | 20.848 | 20.474 | 21.884 |
| heapreplace | 10,000 | mixed | 19.981 | 19.818 | 20.492 |

## Interpretation

Across 360 batch and single-call size/distribution cells, Mojo was faster in 356 and Python was faster or tied in 4. See the complete raw data before drawing conclusions from the aggregate.

`heapify` and repeated `heappush` both process N values from an empty heap. `heappushpop` and `heapreplace` each process N incoming values against a maintained N-element heap. `heappop` drains N items. `heappush_then_pop` is an additional batch-only comparison (N push/pop pairs), not a public API.

## heapify and push/pop comparisons

Ratios above 1 mean the denominator workload (right side) was faster; medians are aggregated across distributions.

| N | Repeated heappush / heapify | Separate push+pop / heappushpop | heapreplace / heappushpop |
|---:|---:|---:|---:|
| 10 | 2.833× | 3.574× | 1.791× |
| 100 | 1.946× | 2.790× | 1.619× |
| 1,000 | 1.583× | 3.148× | 1.415× |
| 10,000 | 2.135× | 1.594× | 1.091× |
| 100,000 | 1.492× | 1.532× | 1.064× |
| 1,000,000 | 1.533× | 1.473× | 1.129× |

CLI median process latency across 120 measured cases: 16.39 ms; this includes heap initialization for operation cases.

## Observed scaling and operation guidance

At N=1,000,000, the repeated-push batch took 1.533× the heapify batch median; bottom-up heapify was faster for this construction workload.
At N=1,000,000, separate heappush+heappop pairs took 1.473× the heappushpop batch median. The optimized operation was faster in that workload comparison.
At N=1,000,000, heapreplace/heappushpop was 1.129×. This ratio varied with size, and the largest-size result used only 3 samples.
Heapreplace and heappushpop are not semantically interchangeable: heapreplace always removes the old root, while heappushpop can return the incoming item without changing the heap. Choose by required semantics, not timing alone.

The 100,000→1,000,000 median scaling ratios are visible in the aggregate table; they are consistent with near-linear heapify growth and log-factor work for repeated heap operations, within the limits of this single-host run.

## Limitations

- This is one host and one run; results describe this environment, not a general language ranking.
- The native and Python timings exclude setup consistently, while CLI includes startup, framing, parsing, serialization, and initial heap construction where required.
- The `heapq` module's CPython operations may use the C accelerator; this is the standard-library comparison target.
- No production algorithm changes were made based on benchmark outcomes.
