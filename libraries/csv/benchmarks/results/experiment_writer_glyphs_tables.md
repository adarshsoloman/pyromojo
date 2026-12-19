# CSV benchmark tables — experiment-writer-glyphs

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
| Driver seconds | 38.072 |
| Timestamp (UTC) | 2026-12-19T19:25:25.755234+00:00 |

## Speedup summary

| Operation | Workloads | Median | Min | Max | Mojo faster | CPython faster | Equal |
|---|---:|---:|---:|---:|---:|---:|---:|
| parse_csv | 0 | — | — | — | 0 | 0 | 0 |
| write_csv | 27 | 0.89× | 0.71× | 1.60× | 5 | 22 | 0 |
| **all** | **27** | **0.89×** | **0.71×** | **1.60×** | **5** | **22** | **0** |

## Parsing scaling (`parse-mixed-*`)

| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|

## Writing scaling (`write-simple-*`)

| Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 150 B | 3.5 µs | 2.2 µs | 40.90 | 65.45 | 1.60× |
| 100 | 1.7 KiB | 25.4 µs | 25.3 µs | 63.84 | 64.01 | 1.00× |
| 1,000 | 17.6 KiB | 246.9 µs | 255.4 µs | 69.56 | 67.25 | 0.97× |
| 4,000 | 73.6 KiB | 1.03 ms | 1.10 ms | 69.55 | 65.18 | 0.94× |
| 10,000 | 185.7 KiB | 2.71 ms | 2.74 ms | 66.96 | 66.22 | 0.99× |
| 50,000 | 971.9 KiB | 13.20 ms | 14.33 ms | 71.93 | 66.24 | 0.92× |
| 100,000 | 1.91 MiB | 26.71 ms | 28.77 ms | 71.48 | 66.34 | 0.93× |
| 250,000 | 4.93 MiB | 67.80 ms | 73.85 ms | 72.73 | 66.77 | 0.92× |
| 500,000 | 9.97 MiB | 140.44 ms | 148.77 ms | 70.98 | 67.01 | 0.94× |
| 1,000,000 | 20.04 MiB | 281.37 ms | 297.27 ms | 71.23 | 67.42 | 0.95× |

## Parsing workloads

| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|

## Writing workloads

| Workload | Rows | Input | Py per op | Mojo per op | Py MiB/s | Mojo MiB/s | Speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| `write-delimiters-minimal` | 6,000 | 115.6 KiB | 1.47 ms | 1.64 ms | 76.82 | 68.63 | 0.89× |
| `write-empty-all` | 6,000 | 38.4 KiB | 1.08 ms | 1.00 ms | 34.83 | 37.41 | 1.07× |
| `write-empty-minimal` | 6,000 | 38.4 KiB | 1.01 ms | 744.2 µs | 37.32 | 50.45 | 1.35× |
| `write-escaped-qnone-esc` | 4,000 | 167.5 KiB | 1.91 ms | 2.42 ms | 85.72 | 67.50 | 0.79× |
| `write-newlines-minimal` | 3,000 | 125.7 KiB | 1.35 ms | 1.74 ms | 90.59 | 70.52 | 0.78× |
| `write-quotes-minimal` | 6,000 | 178.4 KiB | 1.99 ms | 2.78 ms | 87.51 | 62.77 | 0.72× |
| `write-simple-10` | 10 | 150 B | 3.5 µs | 2.2 µs | 40.90 | 65.45 | 1.60× |
| `write-simple-100` | 100 | 1.7 KiB | 25.4 µs | 25.3 µs | 63.84 | 64.01 | 1.00× |
| `write-simple-1000` | 1,000 | 17.6 KiB | 246.9 µs | 255.4 µs | 69.56 | 67.25 | 0.97× |
| `write-simple-10000` | 10,000 | 185.7 KiB | 2.71 ms | 2.74 ms | 66.96 | 66.22 | 0.99× |
| `write-simple-100000` | 100,000 | 1.91 MiB | 26.71 ms | 28.77 ms | 71.48 | 66.34 | 0.93× |
| `write-simple-1000000` | 1,000,000 | 20.04 MiB | 281.37 ms | 297.27 ms | 71.23 | 67.42 | 0.95× |
| `write-simple-250000` | 250,000 | 4.93 MiB | 67.80 ms | 73.85 ms | 72.73 | 66.77 | 0.92× |
| `write-simple-50000` | 50,000 | 971.9 KiB | 13.20 ms | 14.33 ms | 71.93 | 66.24 | 0.92× |
| `write-simple-500000` | 500,000 | 9.97 MiB | 140.44 ms | 148.77 ms | 70.98 | 67.01 | 0.94× |
| `write-simple-noquote-qnone-esc` | 4,000 | 73.6 KiB | 1.03 ms | 1.10 ms | 69.55 | 65.18 | 0.94× |
| `write-space-skipfinal` | 3,000 | 18.6 KiB | 547.9 µs | 506.3 µs | 33.13 | 35.85 | 1.08× |
| `write-tricky-all` | 4,000 | 230.9 KiB | 2.59 ms | 3.52 ms | 87.06 | 64.16 | 0.74× |
| `write-tricky-dqfalse-esc` | 4,000 | 230.9 KiB | 2.60 ms | 3.39 ms | 86.78 | 66.48 | 0.77× |
| `write-tricky-lf` | 3,000 | 171.7 KiB | 1.71 ms | 2.37 ms | 98.28 | 70.69 | 0.72× |
| `write-tricky-minimal` | 4,000 | 230.9 KiB | 2.56 ms | 3.31 ms | 88.07 | 68.18 | 0.77× |
| `write-tricky-multi-lt` | 3,000 | 171.7 KiB | 1.93 ms | 2.72 ms | 87.01 | 61.57 | 0.71× |
| `write-tricky-noquote-qnone-esc` | 4,000 | 230.9 KiB | 2.61 ms | 3.24 ms | 86.51 | 69.58 | 0.80× |
| `write-tricky-qnone-esc` | 4,000 | 230.9 KiB | 2.60 ms | 3.31 ms | 86.70 | 68.08 | 0.79× |
| `write-unicode-controls` | 3,000 | 115.8 KiB | 1.00 ms | 1.26 ms | 112.76 | 90.00 | 0.80× |
| `write-unicode-minimal` | 8,000 | 316.0 KiB | 2.63 ms | 3.01 ms | 117.33 | 102.43 | 0.87× |
| `write-wide-minimal` | 2,000 | 434.0 KiB | 4.44 ms | 5.82 ms | 95.44 | 72.78 | 0.76× |

## Largest speedups (Mojo faster)

| Workload | Speedup | Py per op | Mojo per op |
|---|---:|---:|---:|
| `write-simple-10` | 1.60× | 3.5 µs | 2.2 µs |
| `write-empty-minimal` | 1.35× | 1.01 ms | 744.2 µs |
| `write-space-skipfinal` | 1.08× | 547.9 µs | 506.3 µs |
| `write-empty-all` | 1.07× | 1.08 ms | 1.00 ms |
| `write-simple-100` | 1.00× | 25.4 µs | 25.3 µs |
| `write-simple-10000` | 0.99× | 2.71 ms | 2.74 ms |
| `write-simple-1000` | 0.97× | 246.9 µs | 255.4 µs |
| `write-simple-1000000` | 0.95× | 281.37 ms | 297.27 ms |

## Largest slowdowns (CPython faster)

| Workload | Speedup | Py per op | Mojo per op |
|---|---:|---:|---:|
| `write-tricky-multi-lt` | 0.71× | 1.93 ms | 2.72 ms |
| `write-quotes-minimal` | 0.72× | 1.99 ms | 2.78 ms |
| `write-tricky-lf` | 0.72× | 1.71 ms | 2.37 ms |
| `write-tricky-all` | 0.74× | 2.59 ms | 3.52 ms |
| `write-wide-minimal` | 0.76× | 4.44 ms | 5.82 ms |
| `write-tricky-dqfalse-esc` | 0.77× | 2.60 ms | 3.39 ms |
| `write-tricky-minimal` | 0.77× | 2.56 ms | 3.31 ms |
| `write-newlines-minimal` | 0.78× | 1.35 ms | 1.74 ms |
