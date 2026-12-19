# CSV benchmark tables — experiment-writer-lt-fastpath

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
| Workloads / runs | 27 / 3 |
| Validation stream | 51582084 bytes exact match |
| Driver seconds | 35.437 |
| Timestamp (UTC) | 2026-12-19T19:26:51.652322+00:00 |

## Speedup summary

| Operation | Workloads | Median | Min | Max | Mojo faster | CPython faster | Equal |
|---|---:|---:|---:|---:|---:|---:|---:|
| parse_csv | 0 | — | — | — | 0 | 0 | 0 |
| write_csv | 27 | 1.02× | 0.70× | 1.91× | 14 | 13 | 0 |
| **all** | **27** | **1.02×** | **0.70×** | **1.91×** | **14** | **13** | **0** |

## Parsing scaling (`parse-mixed-*`)

| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|

## Writing scaling (`write-simple-*`)

| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 150 B | 3.5 µs | 1.8 µs | 41.09 | 78.61 | 1.91× |
| 100 | 1.7 KiB | 25.4 µs | 19.0 µs | 63.71 | 85.23 | 1.34× |
| 1,000 | 17.6 KiB | 245.8 µs | 208.0 µs | 69.89 | 82.59 | 1.18× |
| 4,000 | 73.6 KiB | 1.02 ms | 976.8 µs | 70.16 | 73.61 | 1.05× |
| 10,000 | 185.7 KiB | 2.72 ms | 2.21 ms | 66.76 | 82.14 | 1.23× |
| 50,000 | 971.9 KiB | 13.15 ms | 11.82 ms | 72.18 | 80.33 | 1.11× |
| 100,000 | 1.91 MiB | 26.66 ms | 23.42 ms | 71.60 | 81.50 | 1.14× |
| 250,000 | 4.93 MiB | 67.62 ms | 62.87 ms | 72.92 | 78.44 | 1.08× |
| 500,000 | 9.97 MiB | 136.38 ms | 121.18 ms | 73.10 | 82.26 | 1.13× |
| 1,000,000 | 20.04 MiB | 272.08 ms | 237.57 ms | 73.66 | 84.37 | 1.15× |

## Parsing workloads

| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|

## Writing workloads

| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| `write-delimiters-minimal` | 6,000 | 115.6 KiB | 1.46 ms | 1.43 ms | 77.11 | 78.87 | 1.02× |
| `write-empty-all` | 6,000 | 38.4 KiB | 1.08 ms | 932.5 µs | 34.71 | 40.26 | 1.16× |
| `write-empty-minimal` | 6,000 | 38.4 KiB | 1.00 ms | 676.3 µs | 37.38 | 55.51 | 1.49× |
| `write-escaped-qnone-esc` | 4,000 | 167.5 KiB | 1.89 ms | 2.15 ms | 86.46 | 75.92 | 0.88× |
| `write-newlines-minimal` | 3,000 | 125.7 KiB | 1.37 ms | 1.60 ms | 89.79 | 76.92 | 0.86× |
| `write-quotes-minimal` | 6,000 | 178.4 KiB | 2.00 ms | 2.55 ms | 87.08 | 68.32 | 0.78× |
| `write-simple-10` | 10 | 150 B | 3.5 µs | 1.8 µs | 41.09 | 78.61 | 1.91× |
| `write-simple-100` | 100 | 1.7 KiB | 25.4 µs | 19.0 µs | 63.71 | 85.23 | 1.34× |
| `write-simple-1000` | 1,000 | 17.6 KiB | 245.8 µs | 208.0 µs | 69.89 | 82.59 | 1.18× |
| `write-simple-10000` | 10,000 | 185.7 KiB | 2.72 ms | 2.21 ms | 66.76 | 82.14 | 1.23× |
| `write-simple-100000` | 100,000 | 1.91 MiB | 26.66 ms | 23.42 ms | 71.60 | 81.50 | 1.14× |
| `write-simple-1000000` | 1,000,000 | 20.04 MiB | 272.08 ms | 237.57 ms | 73.66 | 84.37 | 1.15× |
| `write-simple-250000` | 250,000 | 4.93 MiB | 67.62 ms | 62.87 ms | 72.92 | 78.44 | 1.08× |
| `write-simple-50000` | 50,000 | 971.9 KiB | 13.15 ms | 11.82 ms | 72.18 | 80.33 | 1.11× |
| `write-simple-500000` | 500,000 | 9.97 MiB | 136.38 ms | 121.18 ms | 73.10 | 82.26 | 1.13× |
| `write-simple-noquote-qnone-esc` | 4,000 | 73.6 KiB | 1.02 ms | 976.8 µs | 70.16 | 73.61 | 1.05× |
| `write-space-skipfinal` | 3,000 | 18.6 KiB | 546.5 µs | 465.3 µs | 33.22 | 39.01 | 1.17× |
| `write-tricky-all` | 4,000 | 230.9 KiB | 2.61 ms | 3.13 ms | 86.45 | 71.94 | 0.83× |
| `write-tricky-dqfalse-esc` | 4,000 | 230.9 KiB | 2.60 ms | 3.00 ms | 86.71 | 75.29 | 0.87× |
| `write-tricky-lf` | 3,000 | 171.7 KiB | 1.71 ms | 2.20 ms | 97.96 | 76.33 | 0.78× |
| `write-tricky-minimal` | 4,000 | 230.9 KiB | 2.57 ms | 2.97 ms | 87.91 | 75.95 | 0.86× |
| `write-tricky-multi-lt` | 3,000 | 171.7 KiB | 1.94 ms | 2.79 ms | 86.41 | 60.10 | 0.70× |
| `write-tricky-noquote-qnone-esc` | 4,000 | 230.9 KiB | 2.60 ms | 2.86 ms | 86.62 | 78.95 | 0.91× |
| `write-tricky-qnone-esc` | 4,000 | 230.9 KiB | 2.58 ms | 2.94 ms | 87.31 | 76.82 | 0.88× |
| `write-unicode-controls` | 3,000 | 115.8 KiB | 1.00 ms | 1.10 ms | 113.06 | 103.08 | 0.91× |
| `write-unicode-minimal` | 8,000 | 316.0 KiB | 2.62 ms | 2.62 ms | 117.92 | 117.90 | 1.00× |
| `write-wide-minimal` | 2,000 | 434.0 KiB | 4.37 ms | 5.16 ms | 96.90 | 82.12 | 0.85× |

## Largest speedups (Mojo faster)

| Workload | Speedup | Py per op | Mojo per op |
|---|---:|---:|---:|
| `write-simple-10` | 1.91× | 3.5 µs | 1.8 µs |
| `write-empty-minimal` | 1.49× | 1.00 ms | 676.3 µs |
| `write-simple-100` | 1.34× | 25.4 µs | 19.0 µs |
| `write-simple-10000` | 1.23× | 2.72 ms | 2.21 ms |
| `write-simple-1000` | 1.18× | 245.8 µs | 208.0 µs |
| `write-space-skipfinal` | 1.17× | 546.5 µs | 465.3 µs |
| `write-empty-all` | 1.16× | 1.08 ms | 932.5 µs |
| `write-simple-1000000` | 1.15× | 272.08 ms | 237.57 ms |

## Largest slowdowns (CPython faster)

| Workload | Speedup | Py per op | Mojo per op |
|---|---:|---:|---:|
| `write-tricky-multi-lt` | 0.70× | 1.94 ms | 2.79 ms |
| `write-tricky-lf` | 0.78× | 1.71 ms | 2.20 ms |
| `write-quotes-minimal` | 0.78× | 2.00 ms | 2.55 ms |
| `write-tricky-all` | 0.83× | 2.61 ms | 3.13 ms |
| `write-wide-minimal` | 0.85× | 4.37 ms | 5.16 ms |
| `write-newlines-minimal` | 0.86× | 1.37 ms | 1.60 ms |
| `write-tricky-minimal` | 0.86× | 2.57 ms | 2.97 ms |
| `write-tricky-dqfalse-esc` | 0.87× | 2.60 ms | 3.00 ms |
