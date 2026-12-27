# Optimized vs baseline (native Mojo)

- Baseline: `baseline.json` (`baseline`)
- Optimized: `optimized.json` (`optimized`)
- Workloads: 185
- Median ratio: 1.019x
- Geometric mean ratio: 1.303x
- Improved >1.05x: 74; regressed <0.95x: 44; similar: 67
- Mojo campaign wall seconds: baseline [20.61649615100032, 20.13034679699922, 20.411792715000047], optimized [12.28029229799904, 12.759835941998972, 12.791896537999492]

## Category medians

| Category | Workloads | Median ratio | Min | Max |
|---|---:|---:|---:|---:|
| alternation | 5 | 0.99x | 0.97x | 3.76x |
| backreferences | 4 | 1.00x | 0.90x | 3.11x |
| backtracking | 37 | 0.92x | 0.80x | 1.27x |
| captures | 7 | 1.05x | 0.93x | 2.44x |
| compilation | 34 | 1.01x | 0.98x | 2.25x |
| lookaround | 6 | 1.00x | 0.99x | 1.02x |
| matching | 13 | 1.01x | 0.94x | 4.08x |
| quantifiers | 8 | 0.99x | 0.94x | 2.67x |
| replacement | 6 | 2.12x | 1.12x | 2.40x |
| scaling | 49 | 2.21x | 0.91x | 2.61x |
| splitting | 4 | 1.68x | 1.31x | 2.51x |
| unicode | 12 | 1.03x | 0.89x | 4.30x |

## Largest improvements (top 12)

| Workload | Operation | Baseline | Optimized | Speedup |
|---|---|---:|---:|---:|
| `uni_ascii_digit_search` | search | 2.900 ms | 674.90 us | 4.30x |
| `match_class_search` | search | 3.443 ms | 844.65 us | 4.08x |
| `alt_late` | search | 1.462 ms | 389.09 us | 3.76x |
| `uni_digit_findall` | findall | 304.02 us | 86.76 us | 3.50x |
| `ref_fail_search` | search | 5.908 ms | 1.900 ms | 3.11x |
| `uni_ascii_word_findall` | findall | 292.99 us | 97.18 us | 3.01x |
| `quant_star_findall_empty` | findall | 907.44 us | 339.81 us | 2.67x |
| `uni_space_findall` | findall | 399.28 us | 151.98 us | 2.63x |
| `scale_capture_100000` | search | 73.796 ms | 28.315 ms | 2.61x |
| `scale_capture_10000` | search | 7.420 ms | 2.851 ms | 2.60x |
| `scale_capture_1000` | search | 737.31 us | 286.02 us | 2.58x |
| `scale_capture_1000000` | search | 734.617 ms | 286.693 ms | 2.56x |

## Largest regressions (top 12)

| Workload | Operation | Baseline | Optimized | Speedup |
|---|---|---:|---:|---:|
| `bt_ambiguous_alt_18` | search | 2.017 ms | 2.535 ms | 0.80x |
| `bt_ambiguous_alt_14` | search | 301.92 us | 370.33 us | 0.82x |
| `bt_nested_quantifier_10` | search | 275.30 us | 325.39 us | 0.85x |
| `bt_late_failure_100000` | fullmatch | 4.064 ms | 4.664 ms | 0.87x |
| `bt_late_failure_1000` | fullmatch | 39.95 us | 45.05 us | 0.89x |
| `bt_backref_scale_100000` | search | 4.616 ms | 5.191 ms | 0.89x |
| `bt_late_failure_10000` | fullmatch | 400.97 us | 450.23 us | 0.89x |
| `bt_backref_scale_10000` | search | 448.46 us | 502.99 us | 0.89x |
| `uni_dotall_lines` | search | 389.42 us | 435.82 us | 0.89x |
| `ref_repeated_content` | search | 449.55 us | 499.94 us | 0.90x |
| `bt_nested_quantifier_8` | search | 73.03 us | 81.19 us | 0.90x |
| `bt_lazy_late_1000` | search | 34.09 us | 37.77 us | 0.90x |
