# mojo_re v0.1.0 benchmark tables — baseline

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
| available_ram_bytes_at_start | 6291701760 |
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
| alternation | 5 | 0 | 5 | 0 | 0.010x | 0.0080x | 0.145x |
| backreferences | 4 | 1 | 3 | 0 | 0.026x | 0.0080x | 12.81x |
| backtracking | 37 | 3 | 34 | 0 | 0.161x | 0.0073x | 124.2x |
| captures | 7 | 0 | 7 | 0 | 0.015x | 0.0078x | 0.152x |
| compilation | 34 | 31 | 3 | 0 | 11.63x | 0.0097x | 20.17x |
| lookaround | 6 | 0 | 6 | 0 | 0.0083x | 0.0081x | 0.0099x |
| matching | 13 | 2 | 11 | 0 | 0.0078x | 0.0041x | 10.46x |
| quantifiers | 8 | 0 | 8 | 0 | 0.064x | 0.0083x | 0.334x |
| replacement | 6 | 0 | 6 | 0 | 0.060x | 0.026x | 0.076x |
| scaling | 49 | 0 | 49 | 0 | 0.047x | 0.0001x | 0.273x |
| splitting | 4 | 0 | 4 | 0 | 0.035x | 0.027x | 0.048x |
| unicode | 12 | 0 | 12 | 0 | 0.015x | 0.0044x | 0.089x |

### Compilation workloads

| Workload | Op | Pattern cp | Groups | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `comp_alternation_12287` | compile | 12,287 | 0 | 1 | 865.63 us | 9.926 ms | 11.47x | 3.4% | 4.4% |
| `comp_alternation_1535` | compile | 1,535 | 0 | 1 | 107.64 us | 1.143 ms | 10.61x | 10.0% | 7.6% |
| `comp_alternation_191` | compile | 191 | 0 | 1 | 14.06 us | 149.59 us | 10.64x | 5.0% | 12.8% |
| `comp_alternation_23` | compile | 23 | 0 | 1 | 2.54 us | 27.53 us | 10.86x | 2.9% | 5.4% |
| `comp_alternation_small` | compile | 22 | 0 | 1 | 2.46 us | 33.88 us | 13.75x | 29.5% | 5.6% |
| `comp_backref_small` | compile | 26 | 1 | 1 | 2.60 us | 29.41 us | 11.29x | 0.8% | 4.2% |
| `comp_capture_small` | compile | 12 | 4 | 1 | 1.83 us | 27.92 us | 15.22x | 521.0% | 10.4% |
| `comp_class_ranges_129` | compile | 129 | 0 | 1 | 3.58 us | 42.33 us | 11.83x | 28.8% | 3.6% |
| `comp_class_ranges_16385` | compile | 16,385 | 0 | 1 | 303.19 us | 4.061 ms | 13.39x | 7.0% | 14.4% |
| `comp_class_ranges_2049` | compile | 2,049 | 0 | 1 | 38.26 us | 451.43 us | 11.80x | 8.5% | 4.0% |
| `comp_class_ranges_9` | compile | 9 | 0 | 1 | 1.11 us | 17.86 us | 16.06x | 52.7% | 6.9% |
| `comp_class_small` | compile | 13 | 0 | 1 | 1.35 us | 23.66 us | 17.49x | 34.2% | 7.5% |
| `comp_groups_128` | compile | 384 | 128 | 1 | 26.22 us | 492.10 us | 18.77x | 7.3% | 4.1% |
| `comp_groups_16` | compile | 48 | 16 | 1 | 4.47 us | 72.34 us | 16.19x | 13.2% | 8.2% |
| `comp_groups_2` | compile | 6 | 2 | 1 | 1.28 us | 19.00 us | 14.81x | 16.7% | 4.8% |
| `comp_groups_512` | compile | 1,536 | 512 | 1 | 101.74 us | 2.052 ms | 20.17x | 2.9% | 14.5% |
| `comp_lazy_small` | compile | 9 | 0 | 1 | 1.34 us | 19.20 us | 14.29x | 8.2% | 6.1% |
| `comp_literal_131072` | compile | 131,072 | 0 | 1 | 13.645 ms | 84.407 ms | 6.186x | 5.1% | 3.5% |
| `comp_literal_16` | compile | 16 | 0 | 1 | 1.72 us | 16.39 us | 9.512x | 22.8% | 5.6% |
| `comp_literal_256` | compile | 256 | 0 | 1 | 14.76 us | 133.31 us | 9.034x | 9.2% | 5.5% |
| `comp_literal_32768` | compile | 32,768 | 0 | 1 | 2.377 ms | 19.378 ms | 8.152x | 17.8% | 18.3% |
| `comp_literal_4096` | compile | 4,096 | 0 | 1 | 245.71 us | 2.297 ms | 9.349x | 9.3% | 2.7% |
| `comp_literal_small` | compile | 6 | 0 | 1 | 1.11 us | 12.25 us | 11.02x | 38.4% | 15.8% |
| `comp_lookahead_small` | compile | 11 | 1 | 1 | 1.65 us | 24.99 us | 15.12x | 29.2% | 6.2% |
| `comp_lookbehind_small` | compile | 11 | 0 | 1 | 1.46 us | 15.75 us | 10.76x | 27.6% | 6.4% |
| `comp_many_alternatives_small` | compile | 95 | 0 | 1 | 7.80 us | 83.36 us | 10.68x | 27.3% | 9.5% |
| `comp_named_small` | compile | 32 | 3 | 1 | 2.69 us | 28.20 us | 10.46x | 18.6% | 23.0% |
| `comp_nested_small` | compile | 16 | 6 | 1 | 2.21 us | 35.13 us | 15.87x | 442.6% | 7.7% |
| `comp_quantifier_small` | compile | 12 | 0 | 1 | 1.42 us | 21.27 us | 14.95x | 1.6% | 4.9% |
| `comp_unicode_small` | compile | 12 | 0 | 1 | 1.83 us | 26.57 us | 14.49x | 22.1% | 8.9% |
| `comp_verbose_small` | compile | 31 | 0 | 1 | 1.97 us | 25.94 us | 13.15x | 24.9% | 11.7% |

### Combined compile + search workloads

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `compile_search_large` | compile_search | 100,000 | 1 | 3.863 ms | 37.63 us | 0.0097x | 1.4% | 3.4% |
| `compile_search_medium` | compile_search | 10,000 | 1 | 48.17 us | 25.63 us | 0.532x | 14.5% | 5.4% |
| `compile_search_small` | compile_search | 1,000 | 1 | 39.54 us | 12.44 us | 0.315x | 11.5% | 11.6% |

### Feature category: alternation

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `alt_empty_alternative` | findall | 1,000 | 15 | 358.81 us | 52.06 us | 0.145x | 1.4% | 2.4% |
| `alt_late` | search | 10,000 | 8 | 1.462 ms | 41.50 us | 0.028x | 2.2% | 4.5% |
| `alt_long_reverse` | search | 10,000 | 8 | 45.97 us | 470.9 ns | 0.010x | 3.6% | 3.0% |
| `alt_multi_search` | search | 10,000 | 8 | 45.64 us | 364.4 ns | 0.0080x | 4.7% | 3.3% |
| `alt_shared_prefix` | search | 10,000 | 8 | 45.08 us | 374.4 ns | 0.0083x | 4.9% | 2.9% |

### Feature category: backreferences

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ref_fail_search` | search | 10,000 | 8 | 5.908 ms | 255.20 us | 0.043x | 1.1% | 2.7% |
| `ref_icase_success` | search | 10,000 | 8 | 46.17 us | 417.0 ns | 0.0090x | 3.9% | 4.9% |
| `ref_repeated_content` | search | 10,000 | 8 | 449.55 us | 5.759 ms | 12.81x | 2.4% | 3.2% |
| `ref_success_search` | search | 10,000 | 8 | 46.26 us | 372.0 ns | 0.0080x | 6.9% | 4.7% |

### Feature category: captures

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `cap_findall_multi` | findall | 10,000 | 4 | 5.019 ms | 297.46 us | 0.059x | 0.6% | 2.3% |
| `cap_finditer_multi` | finditer | 1,000 | 15 | 493.64 us | 29.50 us | 0.060x | 0.8% | 3.7% |
| `cap_multi_search` | search | 10,000 | 8 | 53.17 us | 797.8 ns | 0.015x | 2.1% | 3.3% |
| `cap_named_search` | search | 10,000 | 8 | 53.32 us | 792.6 ns | 0.015x | 4.7% | 3.3% |
| `cap_nested_search` | search | 10,000 | 8 | 46.58 us | 398.2 ns | 0.0086x | 2.7% | 3.1% |
| `cap_repeated_search` | search | 10,000 | 8 | 494.81 us | 75.28 us | 0.152x | 1.5% | 4.5% |
| `cap_single_search` | search | 10,000 | 8 | 46.19 us | 360.6 ns | 0.0078x | 2.9% | 5.3% |

### Feature category: lookaround

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `assert_capture` | search | 10,000 | 8 | 45.46 us | 367.0 ns | 0.0081x | 3.4% | 3.6% |
| `assert_nested` | search | 10,000 | 8 | 45.01 us | 374.5 ns | 0.0083x | 5.2% | 4.0% |
| `lookahead_negative` | search | 10,000 | 8 | 47.97 us | 394.5 ns | 0.0082x | 2.8% | 4.2% |
| `lookahead_positive` | search | 10,000 | 8 | 45.43 us | 374.4 ns | 0.0082x | 5.6% | 4.8% |
| `lookbehind_negative` | search | 10,000 | 8 | 45.68 us | 450.9 ns | 0.0099x | 4.0% | 3.5% |
| `lookbehind_positive` | search | 10,000 | 8 | 45.65 us | 400.8 ns | 0.0088x | 7.6% | 2.5% |

### Feature category: matching

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `match_class_search` | search | 10,000 | 8 | 3.443 ms | 88.99 us | 0.026x | 1.1% | 2.5% |
| `match_digit_search` | search | 10,000 | 8 | 45.89 us | 368.2 ns | 0.0080x | 4.3% | 2.7% |
| `match_empty_search` | search | 10,000 | 8 | 45.29 us | 323.1 ns | 0.0071x | 2.7% | 1.9% |
| `match_escape_large` | escape | — | 100 | 6.70 us | 55.41 us | 8.268x | 6.6% | 1.0% |
| `match_escape_small` | escape | — | 1000 | 44.0 ns | 460.8 ns | 10.46x | 2.6% | 4.1% |
| `match_fullmatch_arun` | fullmatch | 10,000 | 8 | 302.31 us | 4.90 us | 0.016x | 9.0% | 3.2% |
| `match_literal_prefix` | match | 10,000 | 8 | 46.74 us | 363.1 ns | 0.0078x | 5.3% | 2.8% |
| `match_literal_prefix_fail` | match | 10,000 | 8 | 46.89 us | 192.9 ns | 0.0041x | 4.0% | 4.2% |
| `match_literal_search_end` | search | 10,000 | 8 | 733.62 us | 5.45 us | 0.0074x | 1.4% | 12.6% |
| `match_literal_search_mid` | search | 10,000 | 8 | 388.89 us | 2.89 us | 0.0074x | 2.0% | 11.0% |
| `match_literal_search_none` | search | 10,000 | 8 | 732.28 us | 5.32 us | 0.0073x | 1.6% | 0.5% |
| `match_literal_search_start` | search | 10,000 | 8 | 47.11 us | 305.5 ns | 0.0065x | 7.7% | 10.7% |
| `match_word_search` | search | 10,000 | 8 | 45.88 us | 463.4 ns | 0.010x | 1.9% | 3.4% |

### Feature category: quantifiers

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `quant_braces` | search | 10,000 | 8 | 48.69 us | 404.5 ns | 0.0083x | 5.6% | 3.0% |
| `quant_empty_finditer` | finditer | 1,000 | 15 | 304.40 us | 101.76 us | 0.334x | 16.3% | 32.3% |
| `quant_greedy_backtrack` | search | 10,000 | 8 | 307.57 us | 4.91 us | 0.016x | 11.2% | 0.7% |
| `quant_lazy_backtrack` | search | 10,000 | 8 | 349.16 us | 54.83 us | 0.157x | 5.7% | 4.6% |
| `quant_lazy_findall` | findall | 1,000 | 15 | 579.90 us | 45.69 us | 0.079x | 4.8% | 2.5% |
| `quant_plus_greedy` | search | 10,000 | 8 | 308.21 us | 4.90 us | 0.016x | 2.1% | 13.5% |
| `quant_star_empty` | search | 1,000 | 30 | 5.24 us | 300.9 ns | 0.057x | 2.2% | 1.7% |
| `quant_star_findall_empty` | findall | 1,000 | 15 | 907.44 us | 63.83 us | 0.070x | 2.5% | 2.5% |

### Feature category: replacement

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `rep_capture_sub` | sub | 10,000 | 4 | 5.046 ms | 334.36 us | 0.066x | 0.9% | 9.0% |
| `rep_large_output_sub` | sub | 100,000 | 1 | 26.437 ms | 1.405 ms | 0.053x | 2.6% | 1.6% |
| `rep_named_sub` | sub | 10,000 | 4 | 5.084 ms | 335.45 us | 0.066x | 1.2% | 8.6% |
| `rep_simple_sub` | sub | 10,000 | 4 | 919.01 us | 24.18 us | 0.026x | 1.5% | 3.7% |
| `rep_subn_digits` | subn | 10,000 | 4 | 3.263 ms | 249.46 us | 0.076x | 1.3% | 2.9% |
| `rep_unicode_sub` | sub | 1,000 | 15 | 91.25 us | 3.86 us | 0.042x | 1.1% | 1.6% |

### Feature category: splitting

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `split_capture` | split | 10,000 | 4 | 2.478 ms | 119.61 us | 0.048x | 1.2% | 3.6% |
| `split_many` | split | 100,000 | 1 | 10.461 ms | 370.12 us | 0.035x | 1.4% | 1.4% |
| `split_maxsplit` | split | 10,000 | 4 | 104.12 us | 2.85 us | 0.027x | 1.0% | 1.1% |
| `split_simple` | split | 10,000 | 4 | 1.040 ms | 36.17 us | 0.035x | 1.2% | 3.8% |

### Feature category: unicode

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `uni_ascii_case_search` | search | 10,000 | 8 | 48.34 us | 412.0 ns | 0.0085x | 3.5% | 5.2% |
| `uni_ascii_digit_search` | search | 10,000 | 8 | 2.900 ms | 98.30 us | 0.034x | 1.8% | 5.6% |
| `uni_ascii_word_findall` | findall | 1,000 | 15 | 292.99 us | 17.23 us | 0.059x | 1.6% | 20.8% |
| `uni_casefold_search` | search | 10,000 | 8 | 60.15 us | 417.0 ns | 0.0069x | 6.6% | 28.0% |
| `uni_digit_findall` | findall | 1,000 | 15 | 304.02 us | 12.50 us | 0.041x | 8.3% | 1.0% |
| `uni_dotall_lines` | search | 10,000 | 8 | 389.42 us | 8.52 us | 0.022x | 3.6% | 1.7% |
| `uni_greek_icase_search` | search | 10,000 | 8 | 55.00 us | 403.2 ns | 0.0073x | 4.5% | 30.6% |
| `uni_multiline_lines` | search | 10,000 | 8 | 46.42 us | 382.0 ns | 0.0082x | 5.8% | 3.5% |
| `uni_newline_value` | search | 10,000 | 8 | 46.65 us | 379.4 ns | 0.0081x | 3.9% | 4.8% |
| `uni_nonbmp_search` | search | 10,000 | 8 | 65.34 us | 290.6 ns | 0.0044x | 3.4% | 4.2% |
| `uni_space_findall` | findall | 1,000 | 15 | 399.28 us | 26.08 us | 0.065x | 1.0% | 2.0% |
| `uni_word_findall` | findall | 1,000 | 15 | 317.82 us | 28.22 us | 0.089x | 1.2% | 2.0% |

### Scaling workloads

| Workload | Op | Input cp | Input bytes | Reps | Mojo med/op | CPython med/op | Speedup | Mojo ops/s | CPython ops/s | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `scale_capture_100` | search | 100 | 100 | 100 | 69.50 us | 3.58 us | 0.051x | 14.4 kops/s | 279.7 kops/s | 1.2% | 2.0% |
| `scale_capture_1000` | search | 1,000 | 1,000 | 30 | 737.31 us | 36.49 us | 0.049x | 1.4 kops/s | 27.4 kops/s | 1.1% | 4.2% |
| `scale_capture_10000` | search | 10,000 | 10,000 | 8 | 7.420 ms | 354.62 us | 0.048x | 134.8 ops/s | 2.8 kops/s | 0.9% | 0.8% |
| `scale_capture_100000` | search | 100,000 | 100,000 | 2 | 73.796 ms | 3.621 ms | 0.049x | 13.6 ops/s | 276.2 ops/s | 2.6% | 1.6% |
| `scale_capture_1000000` | search | 1,000,000 | 1,000,000 | 1 | 734.617 ms | 33.577 ms | 0.046x | 1.4 ops/s | 29.8 ops/s | 3.3% | 2.6% |
| `scale_findall_digits_100` | findall | 100 | 100 | 50 | 34.12 us | 2.74 us | 0.080x | 29.3 kops/s | 365.5 kops/s | 1.3% | 2.7% |
| `scale_findall_digits_1000` | findall | 1,000 | 1,000 | 15 | 334.96 us | 25.30 us | 0.076x | 3.0 kops/s | 39.5 kops/s | 1.6% | 1.9% |
| `scale_findall_digits_10000` | findall | 10,000 | 10,000 | 4 | 3.355 ms | 248.21 us | 0.074x | 298.1 ops/s | 4.0 kops/s | 1.6% | 2.6% |
| `scale_findall_digits_100000` | findall | 100,000 | 100,000 | 1 | 34.100 ms | 2.490 ms | 0.073x | 29.3 ops/s | 401.6 ops/s | 1.2% | 1.1% |
| `scale_findall_digits_1000000` | findall | 1,000,000 | 1,000,000 | 1 | 340.734 ms | 29.564 ms | 0.087x | 2.9 ops/s | 33.8 ops/s | 0.4% | 1.6% |
| `scale_finditer_literal_100` | finditer | 100 | 100 | 50 | 7.45 us | 499.1 ns | 0.067x | 134.2 kops/s | 2.00 Mops/s | 0.5% | 12.1% |
| `scale_finditer_literal_1000` | finditer | 1,000 | 1,000 | 15 | 72.09 us | 1.03 us | 0.014x | 13.9 kops/s | 969.1 kops/s | 2.2% | 7.2% |
| `scale_finditer_literal_10000` | finditer | 10,000 | 10,000 | 4 | 722.15 us | 5.72 us | 0.0079x | 1.4 kops/s | 174.7 kops/s | 0.8% | 29.2% |
| `scale_finditer_literal_100000` | finditer | 100,000 | 100,000 | 1 | 7.282 ms | 53.18 us | 0.0073x | 137.3 ops/s | 18.8 kops/s | 0.8% | 2.3% |
| `scale_finditer_literal_1000000` | finditer | 1,000,000 | 1,000,000 | 1 | 73.001 ms | 526.28 us | 0.0072x | 13.7 ops/s | 1.9 kops/s | 0.8% | 3.3% |
| `scale_fullmatch_100` | fullmatch | 100 | 100 | 100 | 4.64 us | 381.4 ns | 0.082x | 215.7 kops/s | 2.62 Mops/s | 0.7% | 34.9% |
| `scale_fullmatch_1000` | fullmatch | 1,000 | 1,000 | 30 | 30.64 us | 821.2 ns | 0.027x | 32.6 kops/s | 1.22 Mops/s | 2.4% | 3.9% |
| `scale_fullmatch_10000` | fullmatch | 10,000 | 10,000 | 8 | 300.67 us | 4.89 us | 0.016x | 3.3 kops/s | 204.5 kops/s | 2.0% | 0.5% |
| `scale_fullmatch_100000` | fullmatch | 100,000 | 100,000 | 2 | 3.093 ms | 45.34 us | 0.015x | 323.3 ops/s | 22.1 kops/s | 3.3% | 23.4% |
| `scale_fullmatch_1000000` | fullmatch | 1,000,000 | 1,000,000 | 1 | 43.514 ms | 448.90 us | 0.010x | 23.0 ops/s | 2.2 kops/s | 18.5% | 4.0% |
| `scale_match_start_100` | match | 100 | 100 | 100 | 1.20 us | 326.6 ns | 0.273x | 835.4 kops/s | 3.06 Mops/s | 20.3% | 4.5% |
| `scale_match_start_1000` | match | 1,000 | 1,000 | 30 | 4.99 us | 340.0 ns | 0.068x | 200.5 kops/s | 2.94 Mops/s | 1.2% | 1.6% |
| `scale_match_start_10000` | match | 10,000 | 10,000 | 8 | 45.29 us | 359.4 ns | 0.0079x | 22.1 kops/s | 2.78 Mops/s | 6.0% | 3.5% |
| `scale_match_start_100000` | match | 100,000 | 100,000 | 2 | 450.91 us | 420.5 ns | 0.0009x | 2.2 kops/s | 2.38 Mops/s | 2.5% | 3.2% |
| `scale_match_start_1000000` | match | 1,000,000 | 1,000,000 | 1 | 5.709 ms | 551.0 ns | 0.0001x | 175.2 ops/s | 1.81 Mops/s | 25.6% | 17.5% |
| `scale_search_mid_100` | search | 100 | 100 | 100 | 4.41 us | 277.6 ns | 0.063x | 226.8 kops/s | 3.60 Mops/s | 2.4% | 2.7% |
| `scale_search_mid_1000` | search | 1,000 | 1,000 | 30 | 38.57 us | 540.0 ns | 0.014x | 25.9 kops/s | 1.85 Mops/s | 1.5% | 1.4% |
| `scale_search_mid_10000` | search | 10,000 | 10,000 | 8 | 388.70 us | 2.87 us | 0.0074x | 2.6 kops/s | 349.0 kops/s | 1.7% | 0.2% |
| `scale_search_mid_100000` | search | 100,000 | 100,000 | 2 | 3.860 ms | 26.03 us | 0.0067x | 259.1 ops/s | 38.4 kops/s | 6.1% | 0.3% |
| `scale_search_mid_1000000` | search | 1,000,000 | 1,000,000 | 1 | 40.712 ms | 257.72 us | 0.0063x | 24.6 ops/s | 3.9 kops/s | 3.8% | 1.1% |
| `scale_search_nomatch_100` | search | 100 | 100 | 100 | 7.71 us | 178.4 ns | 0.023x | 129.7 kops/s | 5.60 Mops/s | 1.1% | 1.1% |
| `scale_search_nomatch_1000` | search | 1,000 | 1,000 | 30 | 72.45 us | 649.9 ns | 0.0090x | 13.8 kops/s | 1.54 Mops/s | 2.2% | 4.1% |
| `scale_search_nomatch_10000` | search | 10,000 | 10,000 | 8 | 731.69 us | 5.30 us | 0.0072x | 1.4 kops/s | 188.7 kops/s | 1.1% | 3.1% |
| `scale_search_nomatch_100000` | search | 100,000 | 100,000 | 2 | 7.310 ms | 51.54 us | 0.0071x | 136.8 ops/s | 19.4 kops/s | 4.8% | 1.9% |
| `scale_search_nomatch_1000000` | search | 1,000,000 | 1,000,000 | 1 | 74.263 ms | 517.22 us | 0.0070x | 13.5 ops/s | 1.9 kops/s | 1.6% | 0.6% |
| `scale_split_100` | split | 100 | 100 | 50 | 10.84 us | 526.4 ns | 0.049x | 92.3 kops/s | 1.90 Mops/s | 2.8% | 3.8% |
| `scale_split_1000` | split | 1,000 | 1,000 | 15 | 104.55 us | 4.19 us | 0.040x | 9.6 kops/s | 238.6 kops/s | 1.9% | 3.1% |
| `scale_split_10000` | split | 10,000 | 10,000 | 4 | 1.045 ms | 36.19 us | 0.035x | 957.1 ops/s | 27.6 kops/s | 1.3% | 3.3% |
| `scale_split_100000` | split | 100,000 | 100,000 | 1 | 10.426 ms | 371.64 us | 0.036x | 95.9 ops/s | 2.7 kops/s | 0.9% | 5.3% |
| `scale_split_1000000` | split | 1,000,000 | 1,000,000 | 1 | 107.610 ms | 6.278 ms | 0.058x | 9.3 ops/s | 159.3 ops/s | 3.0% | 4.9% |
| `scale_sub_100` | sub | 100 | 100 | 50 | 26.70 us | 1.76 us | 0.066x | 37.5 kops/s | 567.4 kops/s | 3.5% | 1.3% |
| `scale_sub_1000` | sub | 1,000 | 1,000 | 15 | 257.99 us | 13.46 us | 0.052x | 3.9 kops/s | 74.3 kops/s | 2.7% | 4.3% |
| `scale_sub_10000` | sub | 10,000 | 10,000 | 4 | 2.584 ms | 127.48 us | 0.049x | 387.1 ops/s | 7.8 kops/s | 2.5% | 3.1% |
| `scale_sub_100000` | sub | 100,000 | 100,000 | 1 | 26.505 ms | 1.241 ms | 0.047x | 37.7 ops/s | 805.7 ops/s | 3.7% | 1.8% |
| `scale_sub_1000000` | sub | 1,000,000 | 1,000,000 | 1 | 259.618 ms | 12.209 ms | 0.047x | 3.9 ops/s | 81.9 ops/s | 1.8% | 5.3% |
| `scale_subn_100` | subn | 100 | 100 | 50 | 33.56 us | 2.98 us | 0.089x | 29.8 kops/s | 335.4 kops/s | 0.9% | 2.3% |
| `scale_subn_1000` | subn | 1,000 | 1,000 | 15 | 327.26 us | 25.73 us | 0.079x | 3.1 kops/s | 38.9 kops/s | 1.1% | 2.6% |
| `scale_subn_10000` | subn | 10,000 | 10,000 | 4 | 3.270 ms | 250.31 us | 0.077x | 305.8 ops/s | 4.0 kops/s | 0.9% | 2.8% |
| `scale_subn_100000` | subn | 100,000 | 100,000 | 1 | 33.088 ms | 2.535 ms | 0.077x | 30.2 ops/s | 394.5 ops/s | 7.7% | 1.5% |

### Backtracking workloads

| Workload | Op | Input cp | Reps | Mojo med/op | CPython med/op | Speedup | Mojo CV | CPython CV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `bt_ambiguous_alt_10` | search | 10 | 100 | 49.26 us | 19.12 us | 0.388x | 1.3% | 4.7% |
| `bt_ambiguous_alt_14` | search | 14 | 100 | 301.92 us | 130.38 us | 0.432x | 1.5% | 1.5% |
| `bt_ambiguous_alt_18` | search | 18 | 100 | 2.017 ms | 906.49 us | 0.449x | 2.7% | 1.5% |
| `bt_ambiguous_alt_6` | search | 6 | 100 | 10.19 us | 2.60 us | 0.255x | 1.4% | 1.9% |
| `bt_assertion_scale_100` | search | 100 | 100 | 8.51 us | 450.9 ns | 0.053x | 1.3% | 3.1% |
| `bt_assertion_scale_1000` | search | 1,000 | 30 | 56.54 us | 1.29 us | 0.023x | 0.7% | 0.6% |
| `bt_assertion_scale_10000` | search | 10,000 | 8 | 557.91 us | 9.38 us | 0.017x | 2.0% | 1.2% |
| `bt_assertion_scale_100000` | search | 100,000 | 2 | 5.711 ms | 90.65 us | 0.016x | 1.8% | 3.6% |
| `bt_backref_scale_100` | search | 100 | 100 | 6.37 us | 1.33 us | 0.208x | 2.5% | 10.4% |
| `bt_backref_scale_1000` | search | 1,000 | 30 | 45.65 us | 62.45 us | 1.368x | 1.8% | 2.6% |
| `bt_backref_scale_10000` | search | 10,000 | 8 | 448.46 us | 5.714 ms | 12.74x | 1.9% | 0.6% |
| `bt_backref_scale_100000` | search | 100,000 | 2 | 4.616 ms | 573.381 ms | 124.2x | 2.2% | 1.9% |
| `bt_greedy_late_100` | search | 100 | 100 | 4.78 us | 375.8 ns | 0.079x | 4.4% | 1.7% |
| `bt_greedy_late_1000` | search | 1,000 | 30 | 30.71 us | 612.8 ns | 0.020x | 1.2% | 1.4% |
| `bt_greedy_late_10000` | search | 10,000 | 8 | 300.96 us | 2.68 us | 0.0089x | 1.2% | 0.6% |
| `bt_greedy_late_100000` | search | 100,000 | 2 | 3.144 ms | 23.06 us | 0.0073x | 2.8% | 0.1% |
| `bt_greedy_success_100` | search | 100 | 100 | 4.73 us | 391.2 ns | 0.083x | 3.0% | 2.7% |
| `bt_greedy_success_1000` | search | 1,000 | 30 | 30.53 us | 824.9 ns | 0.027x | 14.1% | 1.0% |
| `bt_greedy_success_10000` | search | 10,000 | 8 | 308.53 us | 4.92 us | 0.016x | 1.6% | 3.6% |
| `bt_greedy_success_100000` | search | 100,000 | 2 | 3.072 ms | 45.30 us | 0.015x | 2.6% | 1.2% |
| `bt_late_failure_100` | fullmatch | 100 | 100 | 5.43 us | 289.1 ns | 0.053x | 3.0% | 0.6% |
| `bt_late_failure_1000` | fullmatch | 1,000 | 30 | 39.95 us | 1.11 us | 0.028x | 3.4% | 2.8% |
| `bt_late_failure_10000` | fullmatch | 10,000 | 8 | 400.97 us | 9.18 us | 0.023x | 4.0% | 1.7% |
| `bt_late_failure_100000` | fullmatch | 100,000 | 2 | 4.064 ms | 89.90 us | 0.022x | 4.5% | 1.7% |
| `bt_lazy_late_100` | search | 100 | 100 | 4.53 us | 868.5 ns | 0.192x | 1.3% | 2.0% |
| `bt_lazy_late_1000` | search | 1,000 | 30 | 34.09 us | 5.89 us | 0.173x | 1.1% | 2.5% |
| `bt_lazy_late_10000` | search | 10,000 | 8 | 342.63 us | 55.90 us | 0.163x | 13.8% | 0.6% |
| `bt_lazy_late_100000` | search | 100,000 | 2 | 3.446 ms | 557.64 us | 0.162x | 2.4% | 0.3% |
| `bt_lazy_success_100` | search | 100 | 100 | 4.60 us | 879.5 ns | 0.191x | 2.2% | 2.3% |
| `bt_lazy_success_1000` | search | 1,000 | 30 | 34.80 us | 6.18 us | 0.178x | 2.1% | 5.0% |
| `bt_lazy_success_10000` | search | 10,000 | 8 | 335.12 us | 61.22 us | 0.183x | 0.9% | 2.7% |
| `bt_lazy_success_100000` | search | 100,000 | 2 | 3.504 ms | 546.71 us | 0.156x | 3.2% | 5.8% |
| `bt_nested_assertion` | search | 10,000 | 8 | 300.15 us | 4.90 us | 0.016x | 2.2% | 0.8% |
| `bt_nested_quantifier_10` | search | 10 | 50 | 275.30 us | 67.24 us | 0.244x | 4.3% | 1.9% |
| `bt_nested_quantifier_4` | search | 4 | 50 | 6.78 us | 1.09 us | 0.161x | 7.8% | 2.3% |
| `bt_nested_quantifier_6` | search | 6 | 50 | 20.93 us | 4.19 us | 0.200x | 2.8% | 2.8% |
| `bt_nested_quantifier_8` | search | 8 | 50 | 73.03 us | 16.77 us | 0.230x | 3.4% | 2.7% |

## Largest speedups and regressions

### Highest Mojo speedups (CPython-faster direction lowest)

| Workload | Category | Op | Speedup | Mojo med/op | CPython med/op |
|---|---|---|---:|---:|---:|
| `bt_backref_scale_100000` | backtracking | search | 124.2x | 4.616 ms | 573.381 ms |
| `comp_groups_512` | compilation | compile | 20.17x | 101.74 us | 2.052 ms |
| `comp_groups_128` | compilation | compile | 18.77x | 26.22 us | 492.10 us |
| `comp_class_small` | compilation | compile | 17.49x | 1.35 us | 23.66 us |
| `comp_groups_16` | compilation | compile | 16.19x | 4.47 us | 72.34 us |
| `comp_class_ranges_9` | compilation | compile | 16.06x | 1.11 us | 17.86 us |
| `comp_nested_small` | compilation | compile | 15.87x | 2.21 us | 35.13 us |
| `comp_capture_small` | compilation | compile | 15.22x | 1.83 us | 27.92 us |
| `comp_lookahead_small` | compilation | compile | 15.12x | 1.65 us | 24.99 us |
| `comp_quantifier_small` | compilation | compile | 14.95x | 1.42 us | 21.27 us |
| `comp_groups_2` | compilation | compile | 14.81x | 1.28 us | 19.00 us |
| `comp_unicode_small` | compilation | compile | 14.49x | 1.83 us | 26.57 us |
| `comp_lazy_small` | compilation | compile | 14.29x | 1.34 us | 19.20 us |
| `comp_alternation_small` | compilation | compile | 13.75x | 2.46 us | 33.88 us |
| `comp_class_ranges_16385` | compilation | compile | 13.39x | 303.19 us | 4.061 ms |

### Largest CPython speedups / Mojo regressions

| Workload | Category | Op | Speedup | Mojo med/op | CPython med/op |
|---|---|---|---:|---:|---:|
| `scale_match_start_1000000` | scaling | match | 0.0001x | 5.709 ms | 551.0 ns |
| `scale_match_start_100000` | scaling | match | 0.0009x | 450.91 us | 420.5 ns |
| `match_literal_prefix_fail` | matching | match | 0.0041x | 46.89 us | 192.9 ns |
| `uni_nonbmp_search` | unicode | search | 0.0044x | 65.34 us | 290.6 ns |
| `scale_search_mid_1000000` | scaling | search | 0.0063x | 40.712 ms | 257.72 us |
| `match_literal_search_start` | matching | search | 0.0065x | 47.11 us | 305.5 ns |
| `scale_search_mid_100000` | scaling | search | 0.0067x | 3.860 ms | 26.03 us |
| `uni_casefold_search` | unicode | search | 0.0069x | 60.15 us | 417.0 ns |
| `scale_search_nomatch_1000000` | scaling | search | 0.0070x | 74.263 ms | 517.22 us |
| `scale_search_nomatch_100000` | scaling | search | 0.0071x | 7.310 ms | 51.54 us |
| `match_empty_search` | matching | search | 0.0071x | 45.29 us | 323.1 ns |
| `scale_finditer_literal_1000000` | scaling | finditer | 0.0072x | 73.001 ms | 526.28 us |
| `scale_search_nomatch_10000` | scaling | search | 0.0072x | 731.69 us | 5.30 us |
| `match_literal_search_none` | matching | search | 0.0073x | 732.28 us | 5.32 us |
| `scale_finditer_literal_100000` | scaling | finditer | 0.0073x | 7.282 ms | 53.18 us |

## Memory results (fresh-process peak RSS)

Empty-dataset driver process peak RSS: Mojo `21,984 KiB`, CPython `22,204 KiB`. Measurements are Linux `ru_maxrss` values (KiB) from fresh child processes; incremental = operation peak − prepare-only peak for the same implementation.

| Case | Op | Input bytes | Input cp | Pattern cp | Groups | Reps | Mojo prep | Mojo op | Mojo delta | CPython prep | CPython op | CPython delta |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `mem_compile_small` | compile | — | — | 100 | 0 | 1 | 21,676 KiB | 21,748 KiB | 72 KiB | 21,932 KiB | 22,168 KiB | 236 KiB |
| `mem_compile_large` | compile | — | — | 65,536 | 0 | 1 | 22,144 KiB | 36,212 KiB | 14,068 KiB | 22,036 KiB | 26,492 KiB | 4,456 KiB |
| `mem_single_match_10k` | search | 10,000 | 10,000 | 6 | 0 | 1 | 22,016 KiB | 22,004 KiB | -12 KiB | 22,052 KiB | 21,944 KiB | -108 KiB |
| `mem_single_match_1m` | search | 1,000,000 | 1,000,000 | 6 | 0 | 1 | 22,048 KiB | 41,252 KiB | 19,204 KiB | 22,144 KiB | 21,968 KiB | -176 KiB |
| `mem_repeated_match_1k` | search | 1,000 | 1,000 | 6 | 0 | 1000 | 22,204 KiB | 22,012 KiB | -192 KiB | 22,100 KiB | 21,948 KiB | -152 KiB |
| `mem_findall_1m` | findall | 1,000,000 | 1,000,000 | 3 | 0 | 1 | 22,208 KiB | 56,332 KiB | 34,124 KiB | 22,108 KiB | 33,348 KiB | 11,240 KiB |
| `mem_finditer_1m` | finditer | 1,000,000 | 1,000,000 | 3 | 0 | 1 | 22,188 KiB | 129,368 KiB | 107,180 KiB | 22,040 KiB | 58,412 KiB | 36,372 KiB |
| `mem_capture_heavy_1m` | search | 1,000,000 | 1,000,000 | 10 | 4 | 1 | 21,940 KiB | 97,460 KiB | 75,520 KiB | 22,176 KiB | 22,160 KiB | -16 KiB |
| `mem_replacement_1m` | sub | 1,000,000 | 1,000,000 | 1 | 0 | 1 | 22,036 KiB | 41,316 KiB | 19,280 KiB | 22,052 KiB | 30,160 KiB | 8,108 KiB |
| `mem_split_1m` | split | 1,000,000 | 1,000,000 | 1 | 0 | 1 | 21,932 KiB | 46,564 KiB | 24,632 KiB | 22,268 KiB | 27,672 KiB | 5,404 KiB |
| `mem_large_input_1m_nomatch` | search | 1,000,000 | 1,000,000 | 6 | 0 | 1 | 22,136 KiB | 41,440 KiB | 19,304 KiB | 22,292 KiB | 22,196 KiB | -96 KiB |
