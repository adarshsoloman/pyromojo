# mojo_re v0.1.0 benchmark tables — optimized

## Environment and dataset

| Field | Value |
|---|---|
| os | Ubuntu 24.04.5 LTS |
| kernel | 7.0.0-28-generic |
| architecture | x86_64 |
| cpu_model | AMD Ryzen 7 6800H with Radeon Graphics |
| physical_cores | 8 |
| logical_cores | 16 |
| total_ram_bytes | 15901642752 |
| available_ram_bytes_at_start | 6252306432 |
| mojo_version | Mojo 1.2.0 (2016d0cd) |
| cpython_version | 3.12.3 |
| driver_python_version | 3.13.14 |
| ruff_version | ruff 0.17.4 |
| benchmark_runner_version | 1.0 |
| dataset | timing (185 workloads, 8385194 bytes, sha256 `daf11a0bbe2959aee19e0eb415da529798bc0304ad3348e96ee601bd2dd52838`) |
| validation | matched=True, 185 results, 14079561 bytes, sha256 `b40fd1c8580cc68d586885906926ad6dcbb1d8c210129bb1b860f4646f215d80` |
| process runs | 3 |

Speedup = CPython median / Mojo median (>1.0 means Mojo faster; <1.0 means CPython faster). Med/op is the median sample time divided by repetitions per sample.

## Category summary

| Category | Workloads | Mojo faster | CPython faster | Similar | Median speedup | Min speedup | Max speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| alternation | 5 | 0 | 5 | 0 | 0.0098x | 0.0076x | 0.201x |
| backreferences | 4 | 1 | 3 | 0 | 0.074x | 0.0080x | 11.40x |
| backtracking | 37 | 3 | 34 | 0 | 0.150x | 0.0068x | 108.7x |
| captures | 7 | 0 | 7 | 0 | 0.016x | 0.0078x | 0.148x |
| compilation | 34 | 31 | 3 | 0 | 11.70x | 0.022x | 20.11x |
| lookaround | 6 | 0 | 6 | 0 | 0.0082x | 0.0080x | 0.0098x |
| matching | 13 | 2 | 11 | 0 | 0.015x | 0.0042x | 10.52x |
| quantifiers | 8 | 0 | 8 | 0 | 0.102x | 0.0082x | 0.449x |
| replacement | 6 | 0 | 6 | 0 | 0.118x | 0.049x | 0.183x |
| scaling | 49 | 0 | 49 | 0 | 0.060x | 0.0001x | 0.264x |
| splitting | 4 | 0 | 4 | 0 | 0.059x | 0.035x | 0.122x |
| unicode | 12 | 0 | 12 | 0 | 0.014x | 0.0043x | 0.202x |

### Compilation workloads

| Workload | Op | Pattern cp | Groups | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `comp_alternation_12287` | compile | 12,287 | 0 | 1 | 860.01 us | 9.832 ms | 11.43x | 9.6% | 4.7% |
| `comp_alternation_1535` | compile | 1,535 | 0 | 1 | 109.28 us | 1.133 ms | 10.36x | 16.5% | 1.6% |
| `comp_alternation_191` | compile | 191 | 0 | 1 | 13.93 us | 149.41 us | 10.73x | 18.6% | 2.3% |
| `comp_alternation_23` | compile | 23 | 0 | 1 | 2.43 us | 27.51 us | 11.30x | 4.2% | 7.8% |
| `comp_alternation_small` | compile | 22 | 0 | 1 | 2.40 us | 34.16 us | 14.21x | 387.9% | 5.0% |
| `comp_backref_small` | compile | 26 | 1 | 1 | 2.60 us | 29.55 us | 11.39x | 33.5% | 7.2% |
| `comp_capture_small` | compile | 12 | 4 | 1 | 1.82 us | 27.73 us | 15.20x | 27.9% | 4.9% |
| `comp_class_ranges_129` | compile | 129 | 0 | 1 | 3.58 us | 42.14 us | 11.78x | 34.7% | 6.3% |
| `comp_class_ranges_16385` | compile | 16,385 | 0 | 1 | 303.91 us | 3.995 ms | 13.14x | 2.1% | 10.8% |
| `comp_class_ranges_2049` | compile | 2,049 | 0 | 1 | 38.31 us | 453.16 us | 11.83x | 4.4% | 3.1% |
| `comp_class_ranges_9` | compile | 9 | 0 | 1 | 1.11 us | 17.13 us | 15.41x | 31.8% | 10.3% |
| `comp_class_small` | compile | 13 | 0 | 1 | 1.35 us | 23.43 us | 17.33x | 531.9% | 7.2% |
| `comp_groups_128` | compile | 384 | 128 | 1 | 26.14 us | 495.70 us | 18.96x | 5.5% | 26.3% |
| `comp_groups_16` | compile | 48 | 16 | 1 | 4.46 us | 72.27 us | 16.21x | 7.3% | 2.6% |
| `comp_groups_2` | compile | 6 | 2 | 1 | 1.23 us | 19.42 us | 15.76x | 1.1% | 7.0% |
| `comp_groups_512` | compile | 1,536 | 512 | 1 | 101.68 us | 2.045 ms | 20.11x | 4.0% | 17.2% |
| `comp_lazy_small` | compile | 9 | 0 | 1 | 1.29 us | 19.31 us | 14.94x | 30.8% | 16.2% |
| `comp_literal_131072` | compile | 131,072 | 0 | 1 | 13.522 ms | 84.026 ms | 6.214x | 5.0% | 3.4% |
| `comp_literal_16` | compile | 16 | 0 | 1 | 1.66 us | 16.57 us | 9.965x | 26.4% | 8.3% |
| `comp_literal_256` | compile | 256 | 0 | 1 | 14.67 us | 134.72 us | 9.185x | 17.7% | 9.3% |
| `comp_literal_32768` | compile | 32,768 | 0 | 1 | 2.295 ms | 19.164 ms | 8.352x | 10.5% | 5.5% |
| `comp_literal_4096` | compile | 4,096 | 0 | 1 | 244.86 us | 2.326 ms | 9.500x | 3.4% | 16.0% |
| `comp_literal_small` | compile | 6 | 0 | 1 | 1.03 us | 11.99 us | 11.62x | 197.8% | 7.3% |
| `comp_lookahead_small` | compile | 11 | 1 | 1 | 1.60 us | 25.14 us | 15.68x | 33.0% | 5.5% |
| `comp_lookbehind_small` | compile | 11 | 0 | 1 | 1.40 us | 15.54 us | 11.08x | 33.4% | 6.8% |
| `comp_many_alternatives_small` | compile | 95 | 0 | 1 | 7.51 us | 82.08 us | 10.92x | 25.0% | 6.7% |
| `comp_named_small` | compile | 32 | 3 | 1 | 2.69 us | 28.04 us | 10.44x | 27.6% | 18.2% |
| `comp_nested_small` | compile | 16 | 6 | 1 | 2.20 us | 34.76 us | 15.77x | 27.2% | 10.6% |
| `comp_quantifier_small` | compile | 12 | 0 | 1 | 1.34 us | 21.22 us | 15.80x | 29.1% | 14.9% |
| `comp_unicode_small` | compile | 12 | 0 | 1 | 1.74 us | 26.10 us | 14.97x | 32.8% | 6.7% |
| `comp_verbose_small` | compile | 31 | 0 | 1 | 1.90 us | 25.64 us | 13.47x | 32.6% | 14.1% |

### Combined compile + search workloads

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `compile_search_large` | compile_search | 100,000 | 1 | 1.720 ms | 37.60 us | 0.022x | 2.1% | 3.9% |
| `compile_search_medium` | compile_search | 10,000 | 1 | 48.32 us | 26.23 us | 0.543x | 8.2% | 38.9% |
| `compile_search_small` | compile_search | 1,000 | 1 | 18.61 us | 12.55 us | 0.674x | 7.2% | 6.9% |

### Feature category: alternation

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `alt_empty_alternative` | findall | 1,000 | 15 | 260.61 us | 52.46 us | 0.201x | 4.2% | 1.4% |
| `alt_late` | search | 10,000 | 8 | 389.09 us | 42.24 us | 0.109x | 0.6% | 3.1% |
| `alt_long_reverse` | search | 10,000 | 8 | 47.44 us | 465.9 ns | 0.0098x | 3.9% | 42.5% |
| `alt_multi_search` | search | 10,000 | 8 | 45.94 us | 350.6 ns | 0.0076x | 4.3% | 5.6% |
| `alt_shared_prefix` | search | 10,000 | 8 | 46.03 us | 363.2 ns | 0.0079x | 4.2% | 2.9% |

### Feature category: backreferences

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ref_fail_search` | search | 10,000 | 8 | 1.900 ms | 264.18 us | 0.139x | 0.2% | 2.9% |
| `ref_icase_success` | search | 10,000 | 8 | 46.41 us | 423.2 ns | 0.0091x | 3.5% | 31.5% |
| `ref_repeated_content` | search | 10,000 | 8 | 499.94 us | 5.697 ms | 11.40x | 4.4% | 2.1% |
| `ref_success_search` | search | 10,000 | 8 | 46.23 us | 371.9 ns | 0.0080x | 2.2% | 4.1% |

### Feature category: captures

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `cap_findall_multi` | findall | 10,000 | 4 | 2.074 ms | 304.99 us | 0.147x | 0.5% | 7.3% |
| `cap_finditer_multi` | finditer | 1,000 | 15 | 202.05 us | 30.00 us | 0.148x | 0.7% | 2.3% |
| `cap_multi_search` | search | 10,000 | 8 | 50.86 us | 799.0 ns | 0.016x | 4.3% | 15.8% |
| `cap_named_search` | search | 10,000 | 8 | 49.28 us | 799.1 ns | 0.016x | 3.6% | 2.6% |
| `cap_nested_search` | search | 10,000 | 8 | 47.30 us | 400.9 ns | 0.0085x | 4.6% | 2.7% |
| `cap_repeated_search` | search | 10,000 | 8 | 533.75 us | 74.96 us | 0.140x | 2.2% | 1.9% |
| `cap_single_search` | search | 10,000 | 8 | 46.30 us | 363.2 ns | 0.0078x | 2.9% | 3.1% |

### Feature category: lookaround

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `assert_capture` | search | 10,000 | 8 | 45.57 us | 374.5 ns | 0.0082x | 3.7% | 3.0% |
| `assert_nested` | search | 10,000 | 8 | 45.49 us | 365.8 ns | 0.0080x | 4.6% | 2.7% |
| `lookahead_negative` | search | 10,000 | 8 | 46.90 us | 388.2 ns | 0.0083x | 4.3% | 3.2% |
| `lookahead_positive` | search | 10,000 | 8 | 45.17 us | 369.4 ns | 0.0082x | 4.3% | 3.2% |
| `lookbehind_negative` | search | 10,000 | 8 | 45.98 us | 450.9 ns | 0.0098x | 2.9% | 2.5% |
| `lookbehind_positive` | search | 10,000 | 8 | 45.55 us | 394.5 ns | 0.0087x | 4.1% | 2.4% |

### Feature category: matching

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `match_class_search` | search | 10,000 | 8 | 844.65 us | 89.00 us | 0.105x | 18.1% | 20.0% |
| `match_digit_search` | search | 10,000 | 8 | 46.79 us | 372.0 ns | 0.0080x | 6.9% | 23.7% |
| `match_empty_search` | search | 10,000 | 8 | 45.47 us | 320.6 ns | 0.0071x | 3.2% | 2.6% |
| `match_escape_large` | escape | — | 100 | 6.70 us | 55.21 us | 8.236x | 3.1% | 2.6% |
| `match_escape_small` | escape | — | 1000 | 43.7 ns | 460.2 ns | 10.52x | 7.4% | 3.2% |
| `match_fullmatch_arun` | fullmatch | 10,000 | 8 | 320.86 us | 4.89 us | 0.015x | 12.2% | 0.4% |
| `match_literal_prefix` | match | 10,000 | 8 | 44.81 us | 355.8 ns | 0.0079x | 4.4% | 2.2% |
| `match_literal_prefix_fail` | match | 10,000 | 8 | 45.34 us | 191.6 ns | 0.0042x | 5.7% | 3.7% |
| `match_literal_search_end` | search | 10,000 | 8 | 298.86 us | 5.46 us | 0.018x | 1.1% | 0.3% |
| `match_literal_search_mid` | search | 10,000 | 8 | 171.03 us | 2.88 us | 0.017x | 6.2% | 0.7% |
| `match_literal_search_none` | search | 10,000 | 8 | 299.40 us | 5.30 us | 0.018x | 1.2% | 4.6% |
| `match_literal_search_start` | search | 10,000 | 8 | 46.44 us | 298.1 ns | 0.0064x | 5.0% | 10.0% |
| `match_word_search` | search | 10,000 | 8 | 46.13 us | 464.6 ns | 0.010x | 4.8% | 3.7% |

### Feature category: quantifiers

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `quant_braces` | search | 10,000 | 8 | 48.77 us | 399.5 ns | 0.0082x | 7.2% | 3.3% |
| `quant_empty_finditer` | finditer | 1,000 | 15 | 227.72 us | 102.30 us | 0.449x | 3.7% | 33.9% |
| `quant_greedy_backtrack` | search | 10,000 | 8 | 324.87 us | 4.91 us | 0.015x | 3.6% | 0.7% |
| `quant_lazy_backtrack` | search | 10,000 | 8 | 371.76 us | 54.82 us | 0.147x | 1.6% | 2.0% |
| `quant_lazy_findall` | findall | 1,000 | 15 | 297.87 us | 45.73 us | 0.154x | 0.9% | 7.1% |
| `quant_plus_greedy` | search | 10,000 | 8 | 327.23 us | 4.90 us | 0.015x | 5.0% | 1.9% |
| `quant_star_empty` | search | 1,000 | 30 | 5.34 us | 301.3 ns | 0.056x | 2.2% | 1.5% |
| `quant_star_findall_empty` | findall | 1,000 | 15 | 339.81 us | 63.67 us | 0.187x | 0.8% | 3.5% |

### Feature category: replacement

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `rep_capture_sub` | sub | 10,000 | 4 | 2.105 ms | 337.72 us | 0.160x | 0.6% | 1.9% |
| `rep_large_output_sub` | sub | 100,000 | 1 | 23.535 ms | 1.400 ms | 0.059x | 9.9% | 1.5% |
| `rep_named_sub` | sub | 10,000 | 4 | 2.146 ms | 337.32 us | 0.157x | 1.0% | 1.2% |
| `rep_simple_sub` | sub | 10,000 | 4 | 492.42 us | 24.34 us | 0.049x | 0.6% | 1.8% |
| `rep_subn_digits` | subn | 10,000 | 4 | 1.381 ms | 251.99 us | 0.183x | 0.7% | 1.8% |
| `rep_unicode_sub` | sub | 1,000 | 15 | 49.30 us | 3.92 us | 0.080x | 1.7% | 2.2% |

### Feature category: splitting

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `split_capture` | split | 10,000 | 4 | 988.00 us | 120.33 us | 0.122x | 2.5% | 1.0% |
| `split_many` | split | 100,000 | 1 | 6.241 ms | 363.51 us | 0.058x | 0.7% | 3.5% |
| `split_maxsplit` | split | 10,000 | 4 | 79.25 us | 2.80 us | 0.035x | 4.9% | 6.9% |
| `split_simple` | split | 10,000 | 4 | 615.07 us | 36.53 us | 0.059x | 1.2% | 1.5% |

### Feature category: unicode

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `uni_ascii_case_search` | search | 10,000 | 8 | 47.38 us | 397.0 ns | 0.0084x | 3.2% | 2.2% |
| `uni_ascii_digit_search` | search | 10,000 | 8 | 674.90 us | 89.56 us | 0.133x | 0.6% | 6.9% |
| `uni_ascii_word_findall` | findall | 1,000 | 15 | 97.18 us | 17.00 us | 0.175x | 0.7% | 10.7% |
| `uni_casefold_search` | search | 10,000 | 8 | 57.48 us | 403.2 ns | 0.0070x | 1.9% | 2.7% |
| `uni_digit_findall` | findall | 1,000 | 15 | 86.76 us | 12.55 us | 0.145x | 1.2% | 7.8% |
| `uni_dotall_lines` | search | 10,000 | 8 | 435.82 us | 8.57 us | 0.020x | 1.3% | 2.6% |
| `uni_greek_icase_search` | search | 10,000 | 8 | 54.62 us | 405.8 ns | 0.0074x | 1.9% | 3.1% |
| `uni_multiline_lines` | search | 10,000 | 8 | 45.72 us | 383.2 ns | 0.0084x | 3.1% | 2.2% |
| `uni_newline_value` | search | 10,000 | 8 | 45.77 us | 375.8 ns | 0.0082x | 2.9% | 2.7% |
| `uni_nonbmp_search` | search | 10,000 | 8 | 65.58 us | 284.4 ns | 0.0043x | 2.0% | 3.0% |
| `uni_space_findall` | findall | 1,000 | 15 | 151.98 us | 25.98 us | 0.171x | 0.6% | 1.1% |
| `uni_word_findall` | findall | 1,000 | 15 | 140.02 us | 28.33 us | 0.202x | 0.5% | 2.4% |

### Scaling workloads

| Workload | Op | Input cp | Input bytes | Reps | Mojo med/op | CPython med/op | Speedup | Mojo ops/s | CPython ops/s | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `scale_capture_100` | search | 100 | 100 | 100 | 28.59 us | 3.67 us | 0.128x | 35.0 kops/s | 272.7 kops/s | 1.2% | 8.8% |
| `scale_capture_1000` | search | 1,000 | 1,000 | 30 | 286.02 us | 35.07 us | 0.123x | 3.5 kops/s | 28.5 kops/s | 9.2% | 2.1% |
| `scale_capture_10000` | search | 10,000 | 10,000 | 8 | 2.851 ms | 365.97 us | 0.128x | 350.7 ops/s | 2.7 kops/s | 1.3% | 4.3% |
| `scale_capture_100000` | search | 100,000 | 100,000 | 2 | 28.315 ms | 3.793 ms | 0.134x | 35.3 ops/s | 263.6 ops/s | 1.5% | 3.3% |
| `scale_capture_1000000` | search | 1,000,000 | 1,000,000 | 1 | 286.693 ms | 33.533 ms | 0.117x | 3.5 ops/s | 29.8 ops/s | 5.8% | 0.9% |
| `scale_findall_digits_100` | findall | 100 | 100 | 50 | 15.98 us | 2.72 us | 0.170x | 62.6 kops/s | 368.0 kops/s | 1.9% | 3.0% |
| `scale_findall_digits_1000` | findall | 1,000 | 1,000 | 15 | 149.94 us | 25.09 us | 0.167x | 6.7 kops/s | 39.9 kops/s | 26.0% | 1.0% |
| `scale_findall_digits_10000` | findall | 10,000 | 10,000 | 4 | 1.487 ms | 248.54 us | 0.167x | 672.6 ops/s | 4.0 kops/s | 0.7% | 2.9% |
| `scale_findall_digits_100000` | findall | 100,000 | 100,000 | 1 | 15.314 ms | 2.487 ms | 0.162x | 65.3 ops/s | 402.0 ops/s | 1.3% | 1.5% |
| `scale_findall_digits_1000000` | findall | 1,000,000 | 1,000,000 | 1 | 154.171 ms | 30.108 ms | 0.195x | 6.5 ops/s | 33.2 ops/s | 8.6% | 2.4% |
| `scale_finditer_literal_100` | finditer | 100 | 100 | 50 | 3.46 us | 470.9 ns | 0.136x | 288.8 kops/s | 2.12 Mops/s | 0.8% | 11.9% |
| `scale_finditer_literal_1000` | finditer | 1,000 | 1,000 | 15 | 30.02 us | 954.5 ns | 0.032x | 33.3 kops/s | 1.05 Mops/s | 21.3% | 4.4% |
| `scale_finditer_literal_10000` | finditer | 10,000 | 10,000 | 4 | 296.34 us | 5.76 us | 0.019x | 3.4 kops/s | 173.7 kops/s | 1.5% | 52.4% |
| `scale_finditer_literal_100000` | finditer | 100,000 | 100,000 | 1 | 2.957 ms | 53.35 us | 0.018x | 338.2 ops/s | 18.7 kops/s | 7.4% | 2.1% |
| `scale_finditer_literal_1000000` | finditer | 1,000,000 | 1,000,000 | 1 | 30.750 ms | 527.59 us | 0.017x | 32.5 ops/s | 1.9 kops/s | 0.7% | 3.7% |
| `scale_fullmatch_100` | fullmatch | 100 | 100 | 100 | 4.92 us | 384.1 ns | 0.078x | 203.4 kops/s | 2.60 Mops/s | 4.9% | 2.5% |
| `scale_fullmatch_1000` | fullmatch | 1,000 | 1,000 | 30 | 32.34 us | 823.6 ns | 0.025x | 30.9 kops/s | 1.21 Mops/s | 2.6% | 0.8% |
| `scale_fullmatch_10000` | fullmatch | 10,000 | 10,000 | 8 | 318.24 us | 4.91 us | 0.015x | 3.1 kops/s | 203.6 kops/s | 1.6% | 3.7% |
| `scale_fullmatch_100000` | fullmatch | 100,000 | 100,000 | 2 | 3.394 ms | 45.55 us | 0.013x | 294.6 ops/s | 22.0 kops/s | 4.3% | 1.8% |
| `scale_fullmatch_1000000` | fullmatch | 1,000,000 | 1,000,000 | 1 | 45.830 ms | 449.19 us | 0.0098x | 21.8 ops/s | 2.2 kops/s | 10.3% | 0.6% |
| `scale_match_start_100` | match | 100 | 100 | 100 | 1.22 us | 323.8 ns | 0.264x | 816.5 kops/s | 3.09 Mops/s | 1.7% | 3.1% |
| `scale_match_start_1000` | match | 1,000 | 1,000 | 30 | 5.02 us | 337.0 ns | 0.067x | 199.1 kops/s | 2.97 Mops/s | 1.6% | 2.9% |
| `scale_match_start_10000` | match | 10,000 | 10,000 | 8 | 45.20 us | 363.2 ns | 0.0080x | 22.1 kops/s | 2.75 Mops/s | 5.3% | 1.9% |
| `scale_match_start_100000` | match | 100,000 | 100,000 | 2 | 432.71 us | 431.0 ns | 0.0010x | 2.3 kops/s | 2.32 Mops/s | 0.9% | 7.1% |
| `scale_match_start_1000000` | match | 1,000,000 | 1,000,000 | 1 | 5.517 ms | 521.0 ns | 0.0001x | 181.3 ops/s | 1.92 Mops/s | 2.5% | 8.6% |
| `scale_search_mid_100` | search | 100 | 100 | 100 | 2.41 us | 282.1 ns | 0.117x | 415.2 kops/s | 3.54 Mops/s | 6.0% | 0.6% |
| `scale_search_mid_1000` | search | 1,000 | 1,000 | 30 | 17.56 us | 545.4 ns | 0.031x | 57.0 kops/s | 1.83 Mops/s | 3.0% | 5.0% |
| `scale_search_mid_10000` | search | 10,000 | 10,000 | 8 | 171.28 us | 2.89 us | 0.017x | 5.8 kops/s | 345.8 kops/s | 1.5% | 0.3% |
| `scale_search_mid_100000` | search | 100,000 | 100,000 | 2 | 1.700 ms | 26.05 us | 0.015x | 588.4 ops/s | 38.4 kops/s | 1.6% | 0.5% |
| `scale_search_mid_1000000` | search | 1,000,000 | 1,000,000 | 1 | 17.914 ms | 258.54 us | 0.014x | 55.8 ops/s | 3.9 kops/s | 1.3% | 2.9% |
| `scale_search_nomatch_100` | search | 100 | 100 | 100 | 3.48 us | 179.7 ns | 0.052x | 287.5 kops/s | 5.57 Mops/s | 0.6% | 1.3% |
| `scale_search_nomatch_1000` | search | 1,000 | 1,000 | 30 | 29.88 us | 649.9 ns | 0.022x | 33.5 kops/s | 1.54 Mops/s | 1.4% | 0.6% |
| `scale_search_nomatch_10000` | search | 10,000 | 10,000 | 8 | 295.70 us | 5.30 us | 0.018x | 3.4 kops/s | 188.7 kops/s | 1.5% | 0.4% |
| `scale_search_nomatch_100000` | search | 100,000 | 100,000 | 2 | 2.969 ms | 52.04 us | 0.018x | 336.8 ops/s | 19.2 kops/s | 1.1% | 24.8% |
| `scale_search_nomatch_1000000` | search | 1,000,000 | 1,000,000 | 1 | 30.513 ms | 516.74 us | 0.017x | 32.8 ops/s | 1.9 kops/s | 1.5% | 5.7% |
| `scale_split_100` | split | 100 | 100 | 50 | 6.59 us | 522.6 ns | 0.079x | 151.7 kops/s | 1.91 Mops/s | 1.9% | 3.4% |
| `scale_split_1000` | split | 1,000 | 1,000 | 15 | 61.30 us | 4.20 us | 0.069x | 16.3 kops/s | 238.1 kops/s | 2.9% | 1.8% |
| `scale_split_10000` | split | 10,000 | 10,000 | 4 | 615.66 us | 36.46 us | 0.059x | 1.6 kops/s | 27.4 kops/s | 1.4% | 2.1% |
| `scale_split_100000` | split | 100,000 | 100,000 | 1 | 6.147 ms | 367.24 us | 0.060x | 162.7 ops/s | 2.7 kops/s | 1.0% | 2.5% |
| `scale_split_1000000` | split | 1,000,000 | 1,000,000 | 1 | 63.450 ms | 6.453 ms | 0.102x | 15.8 ops/s | 155.0 ops/s | 0.8% | 3.0% |
| `scale_sub_100` | sub | 100 | 100 | 50 | 23.24 us | 1.76 us | 0.076x | 43.0 kops/s | 567.9 kops/s | 1.1% | 2.1% |
| `scale_sub_1000` | sub | 1,000 | 1,000 | 15 | 225.16 us | 13.53 us | 0.060x | 4.4 kops/s | 73.9 kops/s | 0.9% | 6.7% |
| `scale_sub_10000` | sub | 10,000 | 10,000 | 4 | 2.252 ms | 127.39 us | 0.057x | 444.1 ops/s | 7.8 kops/s | 0.9% | 0.6% |
| `scale_sub_100000` | sub | 100,000 | 100,000 | 1 | 22.539 ms | 1.235 ms | 0.055x | 44.4 ops/s | 810.0 ops/s | 0.7% | 2.7% |
| `scale_sub_1000000` | sub | 1,000,000 | 1,000,000 | 1 | 226.833 ms | 12.237 ms | 0.054x | 4.4 ops/s | 81.7 ops/s | 16.8% | 4.9% |
| `scale_subn_100` | subn | 100 | 100 | 50 | 15.09 us | 2.96 us | 0.196x | 66.3 kops/s | 337.9 kops/s | 3.3% | 1.2% |
| `scale_subn_1000` | subn | 1,000 | 1,000 | 15 | 138.83 us | 25.49 us | 0.184x | 7.2 kops/s | 39.2 kops/s | 1.5% | 2.6% |
| `scale_subn_10000` | subn | 10,000 | 10,000 | 4 | 1.382 ms | 248.30 us | 0.180x | 723.7 ops/s | 4.0 kops/s | 1.6% | 1.2% |
| `scale_subn_100000` | subn | 100,000 | 100,000 | 1 | 13.896 ms | 2.510 ms | 0.181x | 72.0 ops/s | 398.4 ops/s | 1.0% | 0.6% |

### Backtracking workloads

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `bt_ambiguous_alt_10` | search | 10 | 100 | 53.63 us | 19.03 us | 0.355x | 1.1% | 0.4% |
| `bt_ambiguous_alt_14` | search | 14 | 100 | 370.33 us | 130.26 us | 0.352x | 1.0% | 0.8% |
| `bt_ambiguous_alt_18` | search | 18 | 100 | 2.535 ms | 881.93 us | 0.348x | 1.6% | 0.6% |
| `bt_ambiguous_alt_6` | search | 6 | 100 | 8.00 us | 2.62 us | 0.328x | 8.7% | 1.2% |
| `bt_assertion_scale_100` | search | 100 | 100 | 8.98 us | 456.5 ns | 0.051x | 0.7% | 4.1% |
| `bt_assertion_scale_1000` | search | 1,000 | 30 | 60.59 us | 1.29 us | 0.021x | 2.1% | 0.5% |
| `bt_assertion_scale_10000` | search | 10,000 | 8 | 602.31 us | 9.40 us | 0.016x | 12.8% | 1.4% |
| `bt_assertion_scale_100000` | search | 100,000 | 2 | 6.199 ms | 90.68 us | 0.015x | 12.6% | 0.9% |
| `bt_backref_scale_100` | search | 100 | 100 | 6.90 us | 1.34 us | 0.195x | 2.8% | 2.0% |
| `bt_backref_scale_1000` | search | 1,000 | 30 | 50.25 us | 62.27 us | 1.239x | 3.8% | 0.8% |
| `bt_backref_scale_10000` | search | 10,000 | 8 | 502.99 us | 5.696 ms | 11.32x | 2.0% | 0.3% |
| `bt_backref_scale_100000` | search | 100,000 | 2 | 5.191 ms | 564.188 ms | 108.7x | 17.7% | 2.3% |
| `bt_greedy_late_100` | search | 100 | 100 | 5.05 us | 372.4 ns | 0.074x | 8.0% | 1.4% |
| `bt_greedy_late_1000` | search | 1,000 | 30 | 32.72 us | 608.1 ns | 0.019x | 1.9% | 0.7% |
| `bt_greedy_late_10000` | search | 10,000 | 8 | 323.01 us | 2.67 us | 0.0083x | 1.5% | 0.4% |
| `bt_greedy_late_100000` | search | 100,000 | 2 | 3.402 ms | 23.05 us | 0.0068x | 21.0% | 2.2% |
| `bt_greedy_success_100` | search | 100 | 100 | 4.95 us | 386.1 ns | 0.078x | 3.3% | 1.1% |
| `bt_greedy_success_1000` | search | 1,000 | 30 | 32.93 us | 822.6 ns | 0.025x | 2.3% | 0.6% |
| `bt_greedy_success_10000` | search | 10,000 | 8 | 323.50 us | 4.93 us | 0.015x | 3.9% | 11.0% |
| `bt_greedy_success_100000` | search | 100,000 | 2 | 3.347 ms | 45.34 us | 0.014x | 2.7% | 1.3% |
| `bt_late_failure_100` | fullmatch | 100 | 100 | 5.94 us | 292.2 ns | 0.049x | 0.5% | 1.5% |
| `bt_late_failure_1000` | fullmatch | 1,000 | 30 | 45.05 us | 1.10 us | 0.025x | 2.1% | 0.6% |
| `bt_late_failure_10000` | fullmatch | 10,000 | 8 | 450.23 us | 9.19 us | 0.020x | 1.8% | 1.7% |
| `bt_late_failure_100000` | fullmatch | 100,000 | 2 | 4.664 ms | 89.94 us | 0.019x | 5.5% | 1.1% |
| `bt_lazy_late_100` | search | 100 | 100 | 4.93 us | 853.8 ns | 0.173x | 5.0% | 1.9% |
| `bt_lazy_late_1000` | search | 1,000 | 30 | 37.77 us | 5.89 us | 0.156x | 1.7% | 3.7% |
| `bt_lazy_late_10000` | search | 10,000 | 8 | 371.89 us | 55.92 us | 0.150x | 2.1% | 1.6% |
| `bt_lazy_late_100000` | search | 100,000 | 2 | 3.817 ms | 557.91 us | 0.146x | 18.1% | 0.9% |
| `bt_lazy_success_100` | search | 100 | 100 | 5.02 us | 871.1 ns | 0.174x | 3.1% | 2.1% |
| `bt_lazy_success_1000` | search | 1,000 | 30 | 37.65 us | 6.40 us | 0.170x | 2.3% | 5.4% |
| `bt_lazy_success_10000` | search | 10,000 | 8 | 369.71 us | 61.20 us | 0.166x | 2.6% | 1.4% |
| `bt_lazy_success_100000` | search | 100,000 | 2 | 3.823 ms | 610.30 us | 0.160x | 8.1% | 0.7% |
| `bt_nested_assertion` | search | 10,000 | 8 | 324.06 us | 4.93 us | 0.015x | 4.3% | 0.4% |
| `bt_nested_quantifier_10` | search | 10 | 50 | 325.39 us | 67.02 us | 0.206x | 1.2% | 0.4% |
| `bt_nested_quantifier_4` | search | 4 | 50 | 5.64 us | 1.08 us | 0.192x | 15.9% | 1.9% |
| `bt_nested_quantifier_6` | search | 6 | 50 | 20.63 us | 4.20 us | 0.203x | 1.7% | 1.6% |
| `bt_nested_quantifier_8` | search | 8 | 50 | 81.19 us | 16.71 us | 0.206x | 1.0% | 0.7% |

## Largest speedups and regressions

### Highest Mojo speedups (CPython-faster direction lowest)

| Workload | Category | Op | Speedup | Mojo med/op | CPython med/op |
|---|---|---|---:|---:|---:|
| `bt_backref_scale_100000` | backtracking | search | 108.7x | 5.191 ms | 564.188 ms |
| `comp_groups_512` | compilation | compile | 20.11x | 101.68 us | 2.045 ms |
| `comp_groups_128` | compilation | compile | 18.96x | 26.14 us | 495.70 us |
| `comp_class_small` | compilation | compile | 17.33x | 1.35 us | 23.43 us |
| `comp_groups_16` | compilation | compile | 16.21x | 4.46 us | 72.27 us |
| `comp_quantifier_small` | compilation | compile | 15.80x | 1.34 us | 21.22 us |
| `comp_nested_small` | compilation | compile | 15.77x | 2.20 us | 34.76 us |
| `comp_groups_2` | compilation | compile | 15.76x | 1.23 us | 19.42 us |
| `comp_lookahead_small` | compilation | compile | 15.68x | 1.60 us | 25.14 us |
| `comp_class_ranges_9` | compilation | compile | 15.41x | 1.11 us | 17.13 us |
| `comp_capture_small` | compilation | compile | 15.20x | 1.82 us | 27.73 us |
| `comp_unicode_small` | compilation | compile | 14.97x | 1.74 us | 26.10 us |
| `comp_lazy_small` | compilation | compile | 14.94x | 1.29 us | 19.31 us |
| `comp_alternation_small` | compilation | compile | 14.21x | 2.40 us | 34.16 us |
| `comp_verbose_small` | compilation | compile | 13.47x | 1.90 us | 25.64 us |

### Largest CPython speedups / Mojo regressions

| Workload | Category | Op | Speedup | Mojo med/op | CPython med/op |
|---|---|---|---:|---:|---:|
| `scale_match_start_1000000` | scaling | match | 0.0001x | 5.517 ms | 521.0 ns |
| `scale_match_start_100000` | scaling | match | 0.0010x | 432.71 us | 431.0 ns |
| `match_literal_prefix_fail` | matching | match | 0.0042x | 45.34 us | 191.6 ns |
| `uni_nonbmp_search` | unicode | search | 0.0043x | 65.58 us | 284.4 ns |
| `match_literal_search_start` | matching | search | 0.0064x | 46.44 us | 298.1 ns |
| `bt_greedy_late_100000` | backtracking | search | 0.0068x | 3.402 ms | 23.05 us |
| `uni_casefold_search` | unicode | search | 0.0070x | 57.48 us | 403.2 ns |
| `match_empty_search` | matching | search | 0.0071x | 45.47 us | 320.6 ns |
| `uni_greek_icase_search` | unicode | search | 0.0074x | 54.62 us | 405.8 ns |
| `alt_multi_search` | alternation | search | 0.0076x | 45.94 us | 350.6 ns |
| `cap_single_search` | captures | search | 0.0078x | 46.30 us | 363.2 ns |
| `alt_shared_prefix` | alternation | search | 0.0079x | 46.03 us | 363.2 ns |
| `match_literal_prefix` | matching | match | 0.0079x | 44.81 us | 355.8 ns |
| `match_digit_search` | matching | search | 0.0080x | 46.79 us | 372.0 ns |
| `scale_match_start_10000` | scaling | match | 0.0080x | 45.20 us | 363.2 ns |

## Memory results (fresh-process peak RSS)

Empty-dataset driver process peak RSS: Mojo `22,072 KiB`, CPython `22,028 KiB`. Measurements are Linux `ru_maxrss` values (KiB) from fresh child processes; incremental = operation peak − prepare-only peak for the same implementation.

| Case | Op | Input bytes | Input cp | Pattern cp | Groups | Reps | Mojo prep | Mojo op | Mojo delta | CPython prep | CPython op | CPython delta |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `mem_compile_small` | compile | — | — | 100 | 0 | 1 | 22,180 KiB | 22,004 KiB | -176 KiB | 22,228 KiB | 21,788 KiB | -440 KiB |
| `mem_compile_large` | compile | — | — | 65,536 | 0 | 1 | 21,984 KiB | 36,460 KiB | 14,476 KiB | 22,088 KiB | 26,412 KiB | 4,324 KiB |
| `mem_single_match_10k` | search | 10,000 | 10,000 | 6 | 0 | 1 | 22,096 KiB | 21,988 KiB | -108 KiB | 22,132 KiB | 22,212 KiB | 80 KiB |
| `mem_single_match_1m` | search | 1,000,000 | 1,000,000 | 6 | 0 | 1 | 22,132 KiB | 41,036 KiB | 18,904 KiB | 22,224 KiB | 22,140 KiB | -84 KiB |
| `mem_repeated_match_1k` | search | 1,000 | 1,000 | 6 | 0 | 1000 | 22,164 KiB | 22,288 KiB | 124 KiB | 22,288 KiB | 21,888 KiB | -400 KiB |
| `mem_findall_1m` | findall | 1,000,000 | 1,000,000 | 3 | 0 | 1 | 22,120 KiB | 56,380 KiB | 34,260 KiB | 22,208 KiB | 33,516 KiB | 11,308 KiB |
| `mem_finditer_1m` | finditer | 1,000,000 | 1,000,000 | 3 | 0 | 1 | 22,188 KiB | 129,720 KiB | 107,532 KiB | 21,968 KiB | 58,320 KiB | 36,352 KiB |
| `mem_capture_heavy_1m` | search | 1,000,000 | 1,000,000 | 10 | 4 | 1 | 22,056 KiB | 102,908 KiB | 80,852 KiB | 21,956 KiB | 21,920 KiB | -36 KiB |
| `mem_replacement_1m` | sub | 1,000,000 | 1,000,000 | 1 | 0 | 1 | 21,884 KiB | 41,700 KiB | 19,816 KiB | 22,016 KiB | 30,188 KiB | 8,172 KiB |
| `mem_split_1m` | split | 1,000,000 | 1,000,000 | 1 | 0 | 1 | 22,116 KiB | 46,340 KiB | 24,224 KiB | 22,200 KiB | 27,360 KiB | 5,160 KiB |
| `mem_large_input_1m_nomatch` | search | 1,000,000 | 1,000,000 | 6 | 0 | 1 | 22,104 KiB | 41,168 KiB | 19,064 KiB | 22,108 KiB | 21,920 KiB | -188 KiB |
