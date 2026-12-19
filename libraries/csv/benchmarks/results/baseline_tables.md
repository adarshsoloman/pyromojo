# CSV benchmark tables — baseline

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
| Driver seconds | 78.37 |
| Timestamp (UTC) | 2026-12-19T19:23:41.042667+00:00 |

## Speedup summary

| Operation | Workloads | Median | Min | Max | Mojo faster | CPython faster | Equal |
|---|---:|---:|---:|---:|---:|---:|---:|
| parse_csv | 23 | 0.79× | 0.40× | 2.06× | 6 | 17 | 0 |
| write_csv | 27 | 0.85× | 0.68× | 1.51× | 2 | 25 | 0 |
| **all** | **50** | **0.83×** | **0.40×** | **2.06×** | **8** | **42** | **0** |

## Parsing scaling (`parse-mixed-*`)

| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 168 B | 3.6 µs | 3.2 µs | 43.91 | 50.11 | 1.14× |
| 100 | 1.8 KiB | 25.6 µs | 30.6 µs | 68.65 | 57.36 | 0.84× |
| 1,000 | 20.1 KiB | 274.3 µs | 318.5 µs | 71.47 | 61.56 | 0.86× |
| 10,000 | 220.4 KiB | 3.07 ms | 3.43 ms | 70.10 | 62.81 | 0.90× |
| 50,000 | 1.16 MiB | 22.00 ms | 18.74 ms | 52.73 | 61.93 | 1.17× |
| 100,000 | 2.34 MiB | 50.95 ms | 37.63 ms | 45.96 | 62.23 | 1.35× |
| 250,000 | 6.17 MiB | 149.15 ms | 98.38 ms | 41.35 | 62.69 | 1.52× |
| 500,000 | 12.54 MiB | 406.68 ms | 198.20 ms | 30.84 | 63.29 | 2.05× |
| 1,000,000 | 25.30 MiB | 817.60 ms | 396.70 ms | 30.94 | 63.77 | 2.06× |

## Writing scaling (`write-simple-*`)

| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 150 B | 3.5 µs | 2.3 µs | 40.44 | 61.23 | 1.51× |
| 100 | 1.7 KiB | 25.2 µs | 26.1 µs | 64.16 | 61.93 | 0.97× |
| 1,000 | 17.6 KiB | 243.0 µs | 264.7 µs | 70.70 | 64.90 | 0.92× |
| 4,000 | 73.6 KiB | 1.04 ms | 1.16 ms | 68.84 | 62.02 | 0.90× |
| 10,000 | 185.7 KiB | 2.50 ms | 2.83 ms | 72.58 | 63.97 | 0.88× |
| 50,000 | 971.9 KiB | 12.91 ms | 14.43 ms | 73.50 | 65.77 | 0.89× |
| 100,000 | 1.91 MiB | 25.97 ms | 29.15 ms | 73.51 | 65.48 | 0.89× |
| 250,000 | 4.93 MiB | 67.68 ms | 75.94 ms | 72.86 | 64.94 | 0.89× |
| 500,000 | 9.97 MiB | 134.82 ms | 153.11 ms | 73.94 | 65.11 | 0.88× |
| 1,000,000 | 20.04 MiB | 269.60 ms | 307.76 ms | 74.34 | 65.13 | 0.88× |

## Parsing workloads

| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| `parse-custom-delimiter` | 5,000 | 119.0 KiB | 1.42 ms | 1.81 ms | 81.92 | 64.05 | 0.78× |
| `parse-embedded-newline` | 4,000 | 274.7 KiB | 2.21 ms | 3.16 ms | 121.33 | 84.87 | 0.70× |
| `parse-escaped` | 5,000 | 254.5 KiB | 2.11 ms | 2.99 ms | 117.75 | 83.07 | 0.71× |
| `parse-field-limit` | 5,000 | 135.6 KiB | 1.54 ms | 2.07 ms | 86.07 | 63.96 | 0.74× |
| `parse-long` | 2,000 | 603.3 KiB | 2.42 ms | 6.12 ms | 242.98 | 96.26 | 0.40× |
| `parse-mixed-10` | 10 | 168 B | 3.6 µs | 3.2 µs | 43.91 | 50.11 | 1.14× |
| `parse-mixed-100` | 100 | 1.8 KiB | 25.6 µs | 30.6 µs | 68.65 | 57.36 | 0.84× |
| `parse-mixed-1000` | 1,000 | 20.1 KiB | 274.3 µs | 318.5 µs | 71.47 | 61.56 | 0.86× |
| `parse-mixed-10000` | 10,000 | 220.4 KiB | 3.07 ms | 3.43 ms | 70.10 | 62.81 | 0.90× |
| `parse-mixed-100000` | 100,000 | 2.34 MiB | 50.95 ms | 37.63 ms | 45.96 | 62.23 | 1.35× |
| `parse-mixed-1000000` | 1,000,000 | 25.30 MiB | 817.60 ms | 396.70 ms | 30.94 | 63.77 | 2.06× |
| `parse-mixed-250000` | 250,000 | 6.17 MiB | 149.15 ms | 98.38 ms | 41.35 | 62.69 | 1.52× |
| `parse-mixed-50000` | 50,000 | 1.16 MiB | 22.00 ms | 18.74 ms | 52.73 | 61.93 | 1.17× |
| `parse-mixed-500000` | 500,000 | 12.54 MiB | 406.68 ms | 198.20 ms | 30.84 | 63.29 | 2.05× |
| `parse-narrow` | 20,000 | 455.7 KiB | 4.93 ms | 5.23 ms | 90.36 | 85.03 | 0.94× |
| `parse-numeric` | 10,000 | 348.3 KiB | 4.03 ms | 5.62 ms | 84.46 | 60.55 | 0.72× |
| `parse-quoted` | 5,000 | 262.3 KiB | 2.24 ms | 2.90 ms | 114.13 | 88.44 | 0.77× |
| `parse-simple` | 10,000 | 272.4 KiB | 3.09 ms | 4.12 ms | 86.04 | 64.48 | 0.75× |
| `parse-skipinitialspace` | 5,000 | 115.0 KiB | 1.41 ms | 1.79 ms | 79.83 | 62.84 | 0.79× |
| `parse-strict` | 5,000 | 262.3 KiB | 2.23 ms | 2.92 ms | 114.98 | 87.78 | 0.76× |
| `parse-unicode` | 8,000 | 394.1 KiB | 3.02 ms | 3.97 ms | 127.48 | 96.85 | 0.76× |
| `parse-unicode-delimiter` | 3,000 | 113.8 KiB | 931.1 µs | 1.06 ms | 119.41 | 104.65 | 0.88× |
| `parse-wide` | 2,000 | 305.6 KiB | 2.52 ms | 4.26 ms | 118.37 | 70.13 | 0.59× |

## Writing workloads

| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| `write-delimiters-minimal` | 6,000 | 115.6 KiB | 1.47 ms | 1.79 ms | 76.69 | 63.11 | 0.82× |
| `write-empty-all` | 6,000 | 38.4 KiB | 1.07 ms | 1.23 ms | 34.93 | 30.40 | 0.87× |
| `write-empty-minimal` | 6,000 | 38.4 KiB | 1.01 ms | 814.6 µs | 37.13 | 46.09 | 1.24× |
| `write-escaped-qnone-esc` | 4,000 | 167.5 KiB | 1.90 ms | 2.55 ms | 86.08 | 64.17 | 0.75× |
| `write-newlines-minimal` | 3,000 | 125.7 KiB | 1.36 ms | 1.81 ms | 90.24 | 67.76 | 0.75× |
| `write-quotes-minimal` | 6,000 | 178.4 KiB | 1.99 ms | 2.90 ms | 87.61 | 60.02 | 0.69× |
| `write-simple-10` | 10 | 150 B | 3.5 µs | 2.3 µs | 40.44 | 61.23 | 1.51× |
| `write-simple-100` | 100 | 1.7 KiB | 25.2 µs | 26.1 µs | 64.16 | 61.93 | 0.97× |
| `write-simple-1000` | 1,000 | 17.6 KiB | 243.0 µs | 264.7 µs | 70.70 | 64.90 | 0.92× |
| `write-simple-10000` | 10,000 | 185.7 KiB | 2.50 ms | 2.83 ms | 72.58 | 63.97 | 0.88× |
| `write-simple-100000` | 100,000 | 1.91 MiB | 25.97 ms | 29.15 ms | 73.51 | 65.48 | 0.89× |
| `write-simple-1000000` | 1,000,000 | 20.04 MiB | 269.60 ms | 307.76 ms | 74.34 | 65.13 | 0.88× |
| `write-simple-250000` | 250,000 | 4.93 MiB | 67.68 ms | 75.94 ms | 72.86 | 64.94 | 0.89× |
| `write-simple-50000` | 50,000 | 971.9 KiB | 12.91 ms | 14.43 ms | 73.50 | 65.77 | 0.89× |
| `write-simple-500000` | 500,000 | 9.97 MiB | 134.82 ms | 153.11 ms | 73.94 | 65.11 | 0.88× |
| `write-simple-noquote-qnone-esc` | 4,000 | 73.6 KiB | 1.04 ms | 1.16 ms | 68.84 | 62.02 | 0.90× |
| `write-space-skipfinal` | 3,000 | 18.6 KiB | 547.7 µs | 620.1 µs | 33.15 | 29.28 | 0.88× |
| `write-tricky-all` | 4,000 | 230.9 KiB | 2.62 ms | 3.72 ms | 85.94 | 60.63 | 0.71× |
| `write-tricky-dqfalse-esc` | 4,000 | 230.9 KiB | 2.67 ms | 3.59 ms | 84.48 | 62.87 | 0.74× |
| `write-tricky-lf` | 3,000 | 171.7 KiB | 1.71 ms | 2.50 ms | 98.23 | 67.11 | 0.68× |
| `write-tricky-minimal` | 4,000 | 230.9 KiB | 2.62 ms | 3.49 ms | 86.16 | 64.70 | 0.75× |
| `write-tricky-multi-lt` | 3,000 | 171.7 KiB | 1.94 ms | 2.87 ms | 86.35 | 58.41 | 0.68× |
| `write-tricky-noquote-qnone-esc` | 4,000 | 230.9 KiB | 2.59 ms | 3.38 ms | 87.03 | 66.69 | 0.77× |
| `write-tricky-qnone-esc` | 4,000 | 230.9 KiB | 2.65 ms | 3.49 ms | 85.25 | 64.65 | 0.76× |
| `write-unicode-controls` | 3,000 | 115.8 KiB | 1.00 ms | 1.40 ms | 112.87 | 80.59 | 0.71× |
| `write-unicode-minimal` | 8,000 | 316.0 KiB | 2.62 ms | 3.09 ms | 117.66 | 99.86 | 0.85× |
| `write-wide-minimal` | 2,000 | 434.0 KiB | 4.40 ms | 6.08 ms | 96.33 | 69.74 | 0.72× |

## Largest speedups (Mojo faster)

| Workload | Speedup | Py per op | Mojo per op |
|---|---:|---:|---:|
| `parse-mixed-1000000` | 2.06× | 817.60 ms | 396.70 ms |
| `parse-mixed-500000` | 2.05× | 406.68 ms | 198.20 ms |
| `parse-mixed-250000` | 1.52× | 149.15 ms | 98.38 ms |
| `write-simple-10` | 1.51× | 3.5 µs | 2.3 µs |
| `parse-mixed-100000` | 1.35× | 50.95 ms | 37.63 ms |
| `write-empty-minimal` | 1.24× | 1.01 ms | 814.6 µs |
| `parse-mixed-50000` | 1.17× | 22.00 ms | 18.74 ms |
| `parse-mixed-10` | 1.14× | 3.6 µs | 3.2 µs |

## Largest slowdowns (CPython faster)

| Workload | Speedup | Py per op | Mojo per op |
|---|---:|---:|---:|
| `parse-long` | 0.40× | 2.42 ms | 6.12 ms |
| `parse-wide` | 0.59× | 2.52 ms | 4.26 ms |
| `write-tricky-multi-lt` | 0.68× | 1.94 ms | 2.87 ms |
| `write-tricky-lf` | 0.68× | 1.71 ms | 2.50 ms |
| `write-quotes-minimal` | 0.69× | 1.99 ms | 2.90 ms |
| `parse-embedded-newline` | 0.70× | 2.21 ms | 3.16 ms |
| `parse-escaped` | 0.71× | 2.11 ms | 2.99 ms |
| `write-tricky-all` | 0.71× | 2.62 ms | 3.72 ms |
