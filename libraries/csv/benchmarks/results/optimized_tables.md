# CSV benchmark tables — optimized

Speedup = CPython median per-operation time ÷ Mojo median per-operation time; values >1 mean Mojo is faster. Per-operation time is pooled median batch time ÷ reps.

## Environment

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| RAM | 14.81 GiB |
| OS | Linux-7.0.0-28-generic-x86_64-with-glibc2.39 |
| Kernel | 7.0.0-28-generic |
| Mojo | Mojo 1.2.0 (2016d0cd) |
| CPython oracle | Python 3.12.3 at `/usr/bin/python3.12` |
| Pixi | unavailable in the benchmark shell; no solve/install performed |
| Workloads / runs | 50 / 3 |
| Validation stream | 129076169 bytes exact match |
| Driver seconds | 77.504 |
| Timestamp (UTC) | 2026-12-19T19:28:41.313222+00:00 |

## Speedup summary

| Operation | Workloads | Median | Min | Max | Mojo faster | CPython faster | Equal |
|---|---:|---:|---:|---:|---:|---:|---:|
| parse_csv | 23 | 0.80× | 0.41× | 2.22× | 6 | 17 | 0 |
| write_csv | 27 | 1.03× | 0.72× | 1.93× | 15 | 12 | 0 |
| **all** | **50** | **0.90×** | **0.41×** | **2.22×** | **21** | **29** | **0** |

## Parsing scaling (`parse-mixed-*`)

| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 168 B | 3.7 µs | 3.6 µs | 43.65 | 45.00 | 1.03× |
| 100 | 1.8 KiB | 25.9 µs | 30.5 µs | 67.98 | 57.72 | 0.85× |
| 1,000 | 20.1 KiB | 273.8 µs | 317.5 µs | 71.61 | 61.75 | 0.86× |
| 10,000 | 220.4 KiB | 3.02 ms | 3.39 ms | 71.16 | 63.51 | 0.89× |
| 50,000 | 1.16 MiB | 22.33 ms | 18.35 ms | 51.96 | 63.25 | 1.22× |
| 100,000 | 2.34 MiB | 52.07 ms | 37.09 ms | 44.98 | 63.14 | 1.40× |
| 250,000 | 6.17 MiB | 152.51 ms | 95.25 ms | 40.44 | 64.75 | 1.60× |
| 500,000 | 12.54 MiB | 424.84 ms | 191.65 ms | 29.52 | 65.45 | 2.22× |
| 1,000,000 | 25.30 MiB | 838.79 ms | 398.81 ms | 30.16 | 63.43 | 2.10× |

## Writing scaling (`write-simple-*`)

| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 150 B | 3.6 µs | 1.9 µs | 40.06 | 77.16 | 1.93× |
| 100 | 1.7 KiB | 25.5 µs | 19.1 µs | 63.53 | 84.60 | 1.33× |
| 1,000 | 17.6 KiB | 244.8 µs | 209.3 µs | 70.15 | 82.07 | 1.17× |
| 4,000 | 73.6 KiB | 1.03 ms | 970.8 µs | 69.87 | 74.06 | 1.06× |
| 10,000 | 185.7 KiB | 2.51 ms | 2.21 ms | 72.13 | 82.19 | 1.14× |
| 50,000 | 971.9 KiB | 13.14 ms | 11.85 ms | 72.23 | 80.13 | 1.11× |
| 100,000 | 1.91 MiB | 26.32 ms | 23.81 ms | 72.51 | 80.17 | 1.11× |
| 250,000 | 4.93 MiB | 67.18 ms | 62.63 ms | 73.40 | 78.74 | 1.07× |
| 500,000 | 9.97 MiB | 136.11 ms | 119.17 ms | 73.24 | 83.65 | 1.14× |
| 1,000,000 | 20.04 MiB | 272.93 ms | 249.98 ms | 73.44 | 80.18 | 1.09× |

## Parsing workloads

| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| `parse-custom-delimiter` | 5,000 | 119.0 KiB | 1.42 ms | 1.81 ms | 81.58 | 64.11 | 0.79× |
| `parse-embedded-newline` | 4,000 | 274.7 KiB | 2.24 ms | 3.15 ms | 119.55 | 85.13 | 0.71× |
| `parse-escaped` | 5,000 | 254.5 KiB | 2.18 ms | 2.99 ms | 113.88 | 83.10 | 0.73× |
| `parse-field-limit` | 5,000 | 135.6 KiB | 1.56 ms | 2.05 ms | 84.75 | 64.60 | 0.76× |
| `parse-long` | 2,000 | 603.3 KiB | 2.55 ms | 6.16 ms | 230.81 | 95.70 | 0.41× |
| `parse-mixed-10` | 10 | 168 B | 3.7 µs | 3.6 µs | 43.65 | 45.00 | 1.03× |
| `parse-mixed-100` | 100 | 1.8 KiB | 25.9 µs | 30.5 µs | 67.98 | 57.72 | 0.85× |
| `parse-mixed-1000` | 1,000 | 20.1 KiB | 273.8 µs | 317.5 µs | 71.61 | 61.75 | 0.86× |
| `parse-mixed-10000` | 10,000 | 220.4 KiB | 3.02 ms | 3.39 ms | 71.16 | 63.51 | 0.89× |
| `parse-mixed-100000` | 100,000 | 2.34 MiB | 52.07 ms | 37.09 ms | 44.98 | 63.14 | 1.40× |
| `parse-mixed-1000000` | 1,000,000 | 25.30 MiB | 838.79 ms | 398.81 ms | 30.16 | 63.43 | 2.10× |
| `parse-mixed-250000` | 250,000 | 6.17 MiB | 152.51 ms | 95.25 ms | 40.44 | 64.75 | 1.60× |
| `parse-mixed-50000` | 50,000 | 1.16 MiB | 22.33 ms | 18.35 ms | 51.96 | 63.25 | 1.22× |
| `parse-mixed-500000` | 500,000 | 12.54 MiB | 424.84 ms | 191.65 ms | 29.52 | 65.45 | 2.22× |
| `parse-narrow` | 20,000 | 455.7 KiB | 5.12 ms | 5.18 ms | 86.87 | 86.00 | 0.99× |
| `parse-numeric` | 10,000 | 348.3 KiB | 4.09 ms | 5.60 ms | 83.25 | 60.72 | 0.73× |
| `parse-quoted` | 5,000 | 262.3 KiB | 2.23 ms | 2.87 ms | 114.71 | 89.35 | 0.78× |
| `parse-simple` | 10,000 | 272.4 KiB | 3.08 ms | 4.08 ms | 86.27 | 65.12 | 0.75× |
| `parse-skipinitialspace` | 5,000 | 115.0 KiB | 1.42 ms | 1.77 ms | 78.87 | 63.45 | 0.80× |
| `parse-strict` | 5,000 | 262.3 KiB | 2.24 ms | 2.89 ms | 114.19 | 88.74 | 0.78× |
| `parse-unicode` | 8,000 | 394.1 KiB | 3.09 ms | 3.93 ms | 124.69 | 97.85 | 0.78× |
| `parse-unicode-delimiter` | 3,000 | 113.8 KiB | 910.8 µs | 1.02 ms | 122.07 | 109.39 | 0.90× |
| `parse-wide` | 2,000 | 305.6 KiB | 2.58 ms | 4.25 ms | 115.82 | 70.27 | 0.61× |

## Writing workloads

| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| `write-delimiters-minimal` | 6,000 | 115.6 KiB | 1.47 ms | 1.43 ms | 76.68 | 78.86 | 1.03× |
| `write-empty-all` | 6,000 | 38.4 KiB | 1.08 ms | 937.5 µs | 34.87 | 40.04 | 1.15× |
| `write-empty-minimal` | 6,000 | 38.4 KiB | 1.01 ms | 671.7 µs | 37.17 | 55.89 | 1.50× |
| `write-escaped-qnone-esc` | 4,000 | 167.5 KiB | 1.91 ms | 2.12 ms | 85.72 | 77.25 | 0.90× |
| `write-newlines-minimal` | 3,000 | 125.7 KiB | 1.36 ms | 1.60 ms | 90.17 | 76.59 | 0.85× |
| `write-quotes-minimal` | 6,000 | 178.4 KiB | 1.99 ms | 2.55 ms | 87.63 | 68.23 | 0.78× |
| `write-simple-10` | 10 | 150 B | 3.6 µs | 1.9 µs | 40.06 | 77.16 | 1.93× |
| `write-simple-100` | 100 | 1.7 KiB | 25.5 µs | 19.1 µs | 63.53 | 84.60 | 1.33× |
| `write-simple-1000` | 1,000 | 17.6 KiB | 244.8 µs | 209.3 µs | 70.15 | 82.07 | 1.17× |
| `write-simple-10000` | 10,000 | 185.7 KiB | 2.51 ms | 2.21 ms | 72.13 | 82.19 | 1.14× |
| `write-simple-100000` | 100,000 | 1.91 MiB | 26.32 ms | 23.81 ms | 72.51 | 80.17 | 1.11× |
| `write-simple-1000000` | 1,000,000 | 20.04 MiB | 272.93 ms | 249.98 ms | 73.44 | 80.18 | 1.09× |
| `write-simple-250000` | 250,000 | 4.93 MiB | 67.18 ms | 62.63 ms | 73.40 | 78.74 | 1.07× |
| `write-simple-50000` | 50,000 | 971.9 KiB | 13.14 ms | 11.85 ms | 72.23 | 80.13 | 1.11× |
| `write-simple-500000` | 500,000 | 9.97 MiB | 136.11 ms | 119.17 ms | 73.24 | 83.65 | 1.14× |
| `write-simple-noquote-qnone-esc` | 4,000 | 73.6 KiB | 1.03 ms | 970.8 µs | 69.87 | 74.06 | 1.06× |
| `write-space-skipfinal` | 3,000 | 18.6 KiB | 546.3 µs | 464.9 µs | 33.23 | 39.05 | 1.18× |
| `write-tricky-all` | 4,000 | 230.9 KiB | 2.62 ms | 3.14 ms | 86.00 | 71.91 | 0.84× |
| `write-tricky-dqfalse-esc` | 4,000 | 230.9 KiB | 2.69 ms | 3.00 ms | 83.90 | 75.22 | 0.90× |
| `write-tricky-lf` | 3,000 | 171.7 KiB | 1.71 ms | 2.20 ms | 97.96 | 76.12 | 0.78× |
| `write-tricky-minimal` | 4,000 | 230.9 KiB | 2.61 ms | 2.95 ms | 86.53 | 76.39 | 0.88× |
| `write-tricky-multi-lt` | 3,000 | 171.7 KiB | 2.00 ms | 2.77 ms | 83.70 | 60.59 | 0.72× |
| `write-tricky-noquote-qnone-esc` | 4,000 | 230.9 KiB | 2.62 ms | 2.85 ms | 86.03 | 79.07 | 0.92× |
| `write-tricky-qnone-esc` | 4,000 | 230.9 KiB | 2.67 ms | 2.92 ms | 84.51 | 77.13 | 0.91× |
| `write-unicode-controls` | 3,000 | 115.8 KiB | 1.00 ms | 1.10 ms | 112.81 | 102.38 | 0.91× |
| `write-unicode-minimal` | 8,000 | 316.0 KiB | 2.67 ms | 2.63 ms | 115.36 | 117.46 | 1.02× |
| `write-wide-minimal` | 2,000 | 434.0 KiB | 4.40 ms | 5.18 ms | 96.35 | 81.82 | 0.85× |

## Largest speedups (Mojo faster)

| Workload | Speedup | Py per op | Mojo per op |
|---|---:|---:|---:|
| `parse-mixed-500000` | 2.22× | 424.84 ms | 191.65 ms |
| `parse-mixed-1000000` | 2.10× | 838.79 ms | 398.81 ms |
| `write-simple-10` | 1.93× | 3.6 µs | 1.9 µs |
| `parse-mixed-250000` | 1.60× | 152.51 ms | 95.25 ms |
| `write-empty-minimal` | 1.50× | 1.01 ms | 671.7 µs |
| `parse-mixed-100000` | 1.40× | 52.07 ms | 37.09 ms |
| `write-simple-100` | 1.33× | 25.5 µs | 19.1 µs |
| `parse-mixed-50000` | 1.22× | 22.33 ms | 18.35 ms |

## Largest slowdowns (CPython faster)

| Workload | Speedup | Py per op | Mojo per op |
|---|---:|---:|---:|
| `parse-long` | 0.41× | 2.55 ms | 6.16 ms |
| `parse-wide` | 0.61× | 2.58 ms | 4.25 ms |
| `parse-embedded-newline` | 0.71× | 2.24 ms | 3.15 ms |
| `write-tricky-multi-lt` | 0.72× | 2.00 ms | 2.77 ms |
| `parse-numeric` | 0.73× | 4.09 ms | 5.60 ms |
| `parse-escaped` | 0.73× | 2.18 ms | 2.99 ms |
| `parse-simple` | 0.75× | 3.08 ms | 4.08 ms |
| `parse-field-limit` | 0.76× | 1.56 ms | 2.05 ms |
