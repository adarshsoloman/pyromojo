# Base64 benchmark tables

## Environment

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| Memory | 14.8 GiB |
| OS | Linux-7.0.0-28-generic-x86_64-with-glibc2.39 |
| Kernel | 7.0.0-28-generic |
| Mojo | Mojo 1.2.0 (2016d0cd) |
| Mojo build | mojo build default (-O3), no extra flags |
| CPython | Python 3.12.3 |
| CPython path | /usr/bin/python3.12 |
| Pixi | unavailable in the benchmark shell; no solve/install performed |
| Workloads | 200 |
| Runs | 3 |
| Driver wall time | 187.1 s |
| Timestamp (UTC) | 2026-12-17T21:41:28.068149+00:00 |

## Codec summary

| Codec | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster |
|---|---:|---:|---:|---:|---:|---:|
| `base16` | 21 | 1.65× | 0.65× | 10.56× | 14 | 7 |
| `base32` | 23 | 1.43× | 1.01× | 10.85× | 23 | 0 |
| `base32hex` | 21 | 2.29× | 1.01× | 10.88× | 21 | 0 |
| `base64` | 64 | 0.67× | 0.31× | 7.07× | 12 | 52 |
| `multiline` | 20 | 1.24× | 0.39× | 11.65× | 11 | 9 |
| `base85` | 21 | 9.28× | 3.89× | 17.64× | 21 | 0 |
| `ascii85` | 30 | 17.67× | 5.44× | 41.83× | 30 | 0 |

Speedup is CPython median ÷ Mojo median for the same workload; values above 1 mean Mojo is faster. Throughput uses raw payload bytes (`raw_bytes`).

### `base16`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b16-encode-random-16` | `b16encode` | random | 16 B | default | 4096 | 320 ns | 53 ns | 6.00× | 286.4 | 47.7 | 3.6% | 2.1% | exact |
| `b16-encode-random-256` | `b16encode` | random | 256 B | default | 512 | 679 ns | 508 ns | 1.34× | 480.3 | 359.7 | 4.2% | 0.3% | exact |
| `b16-encode-random-4096` | `b16encode` | random | 4 KiB | default | 64 | 5.4 µs | 7.8 µs | 0.69× | 501.6 | 723.0 | 1.1% | 1.0% | exact |
| `b16-encode-random-65536` | `b16encode` | random | 64 KiB | default | 4 | 81.3 µs | 125.3 µs | 0.65× | 498.6 | 769.2 | 2.4% | 1.3% | exact |
| `b16-encode-random-1048576` | `b16encode` | random | 1 MiB | default | 1 | 1.31 ms | 2.00 ms | 0.66× | 498.9 | 761.5 | 6.0% | 0.5% | exact |
| `b16-encode-random-8388608` | `b16encode` | random | 8 MiB | default | 1 | 17.13 ms | 16.11 ms | 1.06× | 496.6 | 467.0 | 60.2% | 0.4% | exact |
| `b16-decode-random-16` | `b16decode` | random | 16 B | default | 4096 | 863 ns | 82 ns | 10.56× | 186.7 | 17.7 | 14.5% | 1.5% | exact |
| `b16-decode-random-256` | `b16decode` | random | 256 B | default | 512 | 3.1 µs | 824 ns | 3.81× | 296.1 | 77.8 | 2.6% | 1.2% | exact |
| `b16-decode-random-4096` | `b16decode` | random | 4 KiB | default | 64 | 49.7 µs | 12.9 µs | 3.84× | 301.7 | 78.6 | 6.3% | 1.3% | exact |
| `b16-decode-random-65536` | `b16decode` | random | 64 KiB | default | 4 | 845.5 µs | 504.6 µs | 1.68× | 123.9 | 73.9 | 2.1% | 1.5% | exact |
| `b16-decode-random-1048576` | `b16decode` | random | 1 MiB | default | 1 | 13.52 ms | 8.17 ms | 1.65× | 122.4 | 74.0 | 2.6% | 0.5% | exact |
| `b16-decode-random-8388608` | `b16decode` | random | 8 MiB | default | 1 | 107.75 ms | 65.49 ms | 1.65× | 122.2 | 74.2 | 4.3% | 0.8% | exact |
| `b16-encode-zeros-4096` | `b16encode` | zeros | 4 KiB | default | 64 | 5.5 µs | 7.8 µs | 0.70× | 498.5 | 707.9 | 2.4% | 0.7% | exact |
| `b16-encode-repeated-4096` | `b16encode` | repeated | 4 KiB | default | 64 | 5.5 µs | 7.9 µs | 0.70× | 497.6 | 714.4 | 2.1% | 0.8% | exact |
| `b16-encode-sequential-4096` | `b16encode` | sequential | 4 KiB | default | 64 | 5.4 µs | 7.8 µs | 0.69× | 498.1 | 719.7 | 2.7% | 0.9% | exact |
| `b16-encode-text-4096` | `b16encode` | text | 4 KiB | default | 64 | 5.4 µs | 7.8 µs | 0.69× | 498.0 | 718.1 | 1.8% | 0.8% | exact |
| `b16-decode-zeros-4096` | `b16decode` | zeros | 4 KiB | default | 64 | 29.2 µs | 12.9 µs | 2.26× | 301.7 | 133.6 | 0.6% | 0.1% | exact |
| `b16-decode-repeated-4096` | `b16decode` | repeated | 4 KiB | default | 64 | 36.8 µs | 12.7 µs | 2.90× | 308.5 | 106.2 | 3.9% | 0.6% | exact |
| `b16-decode-sequential-4096` | `b16decode` | sequential | 4 KiB | default | 64 | 35.7 µs | 13.1 µs | 2.73× | 298.7 | 109.3 | 0.6% | 0.8% | exact |
| `b16-decode-text-4096` | `b16decode` | text | 4 KiB | default | 64 | 32.8 µs | 12.7 µs | 2.57× | 306.5 | 119.2 | 0.6% | 0.7% | exact |
| `b16-decode-casefold-4096` | `b16decode` | random | 4 KiB | casefold | 64 | 46.4 µs | 13.0 µs | 3.58× | 301.6 | 84.3 | 17.6% | 1.4% | exact |

### `base32`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b32-encode-random-16` | `b32encode` | random | 16 B | default | 4096 | 2.1 µs | 196 ns | 10.85× | 77.9 | 7.2 | 5.9% | 1.6% | exact |
| `b32-encode-random-256` | `b32encode` | random | 256 B | default | 512 | 17.1 µs | 2.5 µs | 6.75× | 96.4 | 14.3 | 4.2% | 1.2% | exact |
| `b32-encode-random-4096` | `b32encode` | random | 4 KiB | default | 64 | 261.8 µs | 40.2 µs | 6.51× | 97.2 | 14.9 | 3.4% | 3.8% | exact |
| `b32-encode-random-65536` | `b32encode` | random | 64 KiB | default | 4 | 4.10 ms | 643.0 µs | 6.38× | 97.2 | 15.2 | 0.9% | 2.4% | exact |
| `b32-encode-random-1048576` | `b32encode` | random | 1 MiB | default | 1 | 65.62 ms | 10.30 ms | 6.37× | 97.0 | 15.2 | 0.7% | 1.1% | exact |
| `b32-encode-random-8388608` | `b32encode` | random | 8 MiB | default | 1 | 517.91 ms | 82.96 ms | 6.24× | 96.4 | 15.4 | 0.5% | 1.4% | exact |
| `b32-decode-random-16` | `b32decode` | random | 16 B | default | 4096 | 2.9 µs | 1.3 µs | 2.29× | 11.9 | 5.2 | 8.8% | 2.0% | exact |
| `b32-decode-random-256` | `b32decode` | random | 256 B | default | 512 | 27.1 µs | 19.0 µs | 1.43× | 12.9 | 9.0 | 0.8% | 1.1% | exact |
| `b32-decode-random-4096` | `b32decode` | random | 4 KiB | default | 64 | 416.7 µs | 302.0 µs | 1.38× | 12.9 | 9.4 | 1.0% | 1.7% | exact |
| `b32-decode-random-65536` | `b32decode` | random | 64 KiB | default | 4 | 6.60 ms | 4.83 ms | 1.37× | 12.9 | 9.5 | 0.8% | 1.3% | exact |
| `b32-decode-random-1048576` | `b32decode` | random | 1 MiB | default | 1 | 105.25 ms | 77.34 ms | 1.36× | 12.9 | 9.5 | 1.0% | 1.2% | exact |
| `b32-decode-random-8388608` | `b32decode` | random | 8 MiB | default | 1 | 825.72 ms | 618.33 ms | 1.34× | 12.9 | 9.7 | 1.6% | 1.5% | exact |
| `b32-encode-zeros-4096` | `b32encode` | zeros | 4 KiB | default | 64 | 208.9 µs | 39.9 µs | 5.23× | 97.8 | 18.7 | 4.3% | 0.8% | exact |
| `b32-encode-repeated-4096` | `b32encode` | repeated | 4 KiB | default | 64 | 261.2 µs | 39.9 µs | 6.55× | 98.0 | 15.0 | 3.2% | 2.0% | exact |
| `b32-encode-sequential-4096` | `b32encode` | sequential | 4 KiB | default | 64 | 266.2 µs | 40.3 µs | 6.61× | 97.0 | 14.7 | 2.7% | 1.8% | exact |
| `b32-encode-text-4096` | `b32encode` | text | 4 KiB | default | 64 | 259.1 µs | 40.6 µs | 6.38× | 96.3 | 15.1 | 0.9% | 2.0% | exact |
| `b32-decode-zeros-4096` | `b32decode` | zeros | 4 KiB | default | 64 | 302.6 µs | 301.1 µs | 1.01× | 13.0 | 12.9 | 4.1% | 6.1% | exact |
| `b32-decode-repeated-4096` | `b32decode` | repeated | 4 KiB | default | 64 | 410.1 µs | 301.4 µs | 1.36× | 13.0 | 9.5 | 1.4% | 1.4% | exact |
| `b32-decode-sequential-4096` | `b32decode` | sequential | 4 KiB | default | 64 | 412.2 µs | 301.5 µs | 1.37× | 13.0 | 9.5 | 1.9% | 0.5% | exact |
| `b32-decode-text-4096` | `b32decode` | text | 4 KiB | default | 64 | 411.3 µs | 302.1 µs | 1.36× | 12.9 | 9.5 | 2.1% | 0.8% | exact |
| `b32-decode-casefold-4096` | `b32decode` | random | 4 KiB | casefold | 64 | 432.3 µs | 302.6 µs | 1.43× | 12.9 | 9.0 | 1.3% | 1.4% | exact |
| `b32-decode-map01-4096` | `b32decode` | random | 4 KiB | map01=L | 64 | 429.8 µs | 307.0 µs | 1.40× | 12.7 | 9.1 | 2.5% | 0.9% | exact |
| `b32-decode-map01-casefold-4096` | `b32decode` | random | 4 KiB | casefold, map01=l | 64 | 437.6 µs | 307.2 µs | 1.42× | 12.7 | 8.9 | 2.2% | 3.0% | exact |

### `base32hex`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b32hex-encode-random-16` | `b32hexencode` | random | 16 B | default | 4096 | 2.1 µs | 197 ns | 10.88× | 77.6 | 7.1 | 1.6% | 1.5% | exact |
| `b32hex-encode-random-256` | `b32hexencode` | random | 256 B | default | 512 | 17.2 µs | 2.6 µs | 6.69× | 94.9 | 14.2 | 2.4% | 2.2% | exact |
| `b32hex-encode-random-4096` | `b32hexencode` | random | 4 KiB | default | 64 | 258.3 µs | 40.0 µs | 6.46× | 97.7 | 15.1 | 1.4% | 2.1% | exact |
| `b32hex-encode-random-65536` | `b32hexencode` | random | 64 KiB | default | 4 | 4.05 ms | 645.3 µs | 6.28× | 96.9 | 15.4 | 1.1% | 1.8% | exact |
| `b32hex-encode-random-1048576` | `b32hexencode` | random | 1 MiB | default | 1 | 64.70 ms | 10.53 ms | 6.14× | 95.0 | 15.5 | 0.3% | 2.8% | exact |
| `b32hex-encode-random-8388608` | `b32hexencode` | random | 8 MiB | default | 1 | 516.45 ms | 83.20 ms | 6.21× | 96.2 | 15.5 | 3.1% | 1.2% | exact |
| `b32hex-decode-random-16` | `b32hexdecode` | random | 16 B | default | 4096 | 2.9 µs | 1.3 µs | 2.29× | 12.1 | 5.3 | 1.6% | 0.5% | exact |
| `b32hex-decode-random-256` | `b32hexdecode` | random | 256 B | default | 512 | 26.8 µs | 18.9 µs | 1.42× | 12.9 | 9.1 | 3.1% | 1.1% | exact |
| `b32hex-decode-random-4096` | `b32hexdecode` | random | 4 KiB | default | 64 | 412.3 µs | 302.4 µs | 1.36× | 12.9 | 9.5 | 4.0% | 22.0% | exact |
| `b32hex-decode-random-65536` | `b32hexdecode` | random | 64 KiB | default | 4 | 6.49 ms | 4.82 ms | 1.35× | 13.0 | 9.6 | 1.0% | 1.3% | exact |
| `b32hex-decode-random-1048576` | `b32hexdecode` | random | 1 MiB | default | 1 | 103.80 ms | 77.35 ms | 1.34× | 12.9 | 9.6 | 2.7% | 1.1% | exact |
| `b32hex-decode-random-8388608` | `b32hexdecode` | random | 8 MiB | default | 1 | 834.04 ms | 616.87 ms | 1.35× | 13.0 | 9.6 | 2.1% | 0.5% | exact |
| `b32hex-encode-zeros-4096` | `b32hexencode` | zeros | 4 KiB | default | 64 | 208.9 µs | 39.6 µs | 5.27× | 98.6 | 18.7 | 4.2% | 1.2% | exact |
| `b32hex-encode-repeated-4096` | `b32hexencode` | repeated | 4 KiB | default | 64 | 262.1 µs | 40.0 µs | 6.55× | 97.6 | 14.9 | 3.3% | 2.2% | exact |
| `b32hex-encode-sequential-4096` | `b32hexencode` | sequential | 4 KiB | default | 64 | 262.7 µs | 40.8 µs | 6.43× | 95.6 | 14.9 | 2.5% | 1.3% | exact |
| `b32hex-encode-text-4096` | `b32hexencode` | text | 4 KiB | default | 64 | 263.1 µs | 41.1 µs | 6.40× | 95.0 | 14.8 | 2.9% | 1.5% | exact |
| `b32hex-decode-zeros-4096` | `b32hexdecode` | zeros | 4 KiB | default | 64 | 305.6 µs | 302.0 µs | 1.01× | 12.9 | 12.8 | 4.0% | 1.4% | exact |
| `b32hex-decode-repeated-4096` | `b32hexdecode` | repeated | 4 KiB | default | 64 | 414.8 µs | 302.2 µs | 1.37× | 12.9 | 9.4 | 1.1% | 1.0% | exact |
| `b32hex-decode-sequential-4096` | `b32hexdecode` | sequential | 4 KiB | default | 64 | 416.4 µs | 302.1 µs | 1.38× | 12.9 | 9.4 | 2.8% | 0.7% | exact |
| `b32hex-decode-text-4096` | `b32hexdecode` | text | 4 KiB | default | 64 | 420.7 µs | 301.1 µs | 1.40× | 13.0 | 9.3 | 3.6% | 1.5% | exact |
| `b32hex-decode-casefold-4096` | `b32hexdecode` | random | 4 KiB | casefold | 64 | 430.3 µs | 301.2 µs | 1.43× | 13.0 | 9.1 | 1.6% | 3.9% | exact |

### `base64`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b64-encode-random-16` | `b64encode` | random | 16 B | default | 4096 | 412 ns | 69 ns | 5.98× | 221.3 | 37.0 | 3.5% | 5.3% | exact |
| `b64-encode-random-256` | `b64encode` | random | 256 B | default | 512 | 709 ns | 584 ns | 1.22× | 418.2 | 344.1 | 1.7% | 1.3% | exact |
| `b64-encode-random-4096` | `b64encode` | random | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 449.9 | 1213.5 | 0.7% | 0.6% | exact |
| `b64-encode-random-65536` | `b64encode` | random | 64 KiB | default | 4 | 44.0 µs | 138.3 µs | 0.32× | 451.9 | 1421.7 | 2.5% | 0.7% | exact |
| `b64-encode-random-1048576` | `b64encode` | random | 1 MiB | default | 1 | 705.7 µs | 2.22 ms | 0.32× | 451.3 | 1417.0 | 5.1% | 0.6% | exact |
| `b64-encode-random-8388608` | `b64encode` | random | 8 MiB | default | 1 | 10.10 ms | 17.75 ms | 0.57× | 450.8 | 792.1 | 46.0% | 0.3% | exact |
| `b64-decode-random-16` | `b64decode` | random | 16 B | default | 4096 | 545 ns | 77 ns | 7.07× | 198.1 | 28.0 | 3.3% | 1.3% | exact |
| `b64-decode-random-256` | `b64decode` | random | 256 B | default | 512 | 1.2 µs | 657 ns | 1.81× | 371.5 | 205.1 | 12.1% | 1.3% | exact |
| `b64-decode-random-4096` | `b64decode` | random | 4 KiB | default | 64 | 6.9 µs | 9.9 µs | 0.69× | 394.8 | 569.1 | 9.2% | 0.6% | exact |
| `b64-decode-random-65536` | `b64decode` | random | 64 KiB | default | 4 | 98.9 µs | 158.3 µs | 0.62× | 394.8 | 631.7 | 4.3% | 0.8% | exact |
| `b64-decode-random-1048576` | `b64decode` | random | 1 MiB | default | 1 | 1.58 ms | 2.53 ms | 0.63× | 395.4 | 631.5 | 4.2% | 0.6% | exact |
| `b64-decode-random-8388608` | `b64decode` | random | 8 MiB | default | 1 | 14.73 ms | 20.26 ms | 0.73× | 394.8 | 543.2 | 56.7% | 0.4% | exact |
| `standard-b64-encode-random-16` | `standard_b64encode` | random | 16 B | default | 4096 | 430 ns | 69 ns | 6.22× | 220.5 | 35.5 | 4.7% | 5.2% | exact |
| `standard-b64-encode-random-256` | `standard_b64encode` | random | 256 B | default | 512 | 703 ns | 581 ns | 1.21× | 420.1 | 347.2 | 1.8% | 1.0% | exact |
| `standard-b64-encode-random-4096` | `standard_b64encode` | random | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 447.7 | 1213.2 | 1.7% | 0.9% | exact |
| `standard-b64-encode-random-65536` | `standard_b64encode` | random | 64 KiB | default | 4 | 43.7 µs | 138.2 µs | 0.32× | 452.2 | 1429.3 | 2.7% | 0.8% | exact |
| `standard-b64-encode-random-1048576` | `standard_b64encode` | random | 1 MiB | default | 1 | 698.2 µs | 2.22 ms | 0.31× | 450.8 | 1432.2 | 1.3% | 0.2% | exact |
| `standard-b64-encode-random-8388608` | `standard_b64encode` | random | 8 MiB | default | 1 | 7.93 ms | 17.73 ms | 0.45× | 451.2 | 1008.5 | 42.9% | 0.3% | exact |
| `standard-b64-decode-random-16` | `standard_b64decode` | random | 16 B | default | 4096 | 503 ns | 76 ns | 6.58× | 199.7 | 30.3 | 1.7% | 0.6% | exact |
| `standard-b64-decode-random-256` | `standard_b64decode` | random | 256 B | default | 512 | 870 ns | 656 ns | 1.33× | 371.9 | 280.5 | 5.2% | 0.2% | exact |
| `standard-b64-decode-random-4096` | `standard_b64decode` | random | 4 KiB | default | 64 | 6.7 µs | 9.9 µs | 0.68× | 394.8 | 579.1 | 1.5% | 0.6% | exact |
| `standard-b64-decode-random-65536` | `standard_b64decode` | random | 64 KiB | default | 4 | 96.4 µs | 157.8 µs | 0.61× | 396.2 | 648.2 | 6.7% | 1.0% | exact |
| `standard-b64-decode-random-1048576` | `standard_b64decode` | random | 1 MiB | default | 1 | 1.65 ms | 2.53 ms | 0.65× | 395.4 | 605.4 | 5.7% | 0.4% | exact |
| `standard-b64-decode-random-8388608` | `standard_b64decode` | random | 8 MiB | default | 1 | 13.38 ms | 20.23 ms | 0.66× | 395.4 | 597.7 | 57.2% | 0.5% | exact |
| `urlsafe-b64-encode-random-16` | `urlsafe_b64encode` | random | 16 B | default | 4096 | 502 ns | 72 ns | 6.99× | 212.7 | 30.4 | 5.2% | 4.8% | exact |
| `urlsafe-b64-encode-random-256` | `urlsafe_b64encode` | random | 256 B | default | 512 | 922 ns | 720 ns | 1.28× | 339.1 | 264.9 | 3.3% | 9.4% | exact |
| `urlsafe-b64-encode-random-4096` | `urlsafe_b64encode` | random | 4 KiB | default | 64 | 5.8 µs | 11.2 µs | 0.52× | 348.3 | 669.2 | 5.6% | 10.0% | exact |
| `urlsafe-b64-encode-random-65536` | `urlsafe_b64encode` | random | 64 KiB | default | 4 | 83.9 µs | 180.9 µs | 0.46× | 345.4 | 745.3 | 3.3% | 9.4% | exact |
| `urlsafe-b64-encode-random-1048576` | `urlsafe_b64encode` | random | 1 MiB | default | 1 | 1.33 ms | 2.90 ms | 0.46× | 345.1 | 749.6 | 2.4% | 9.3% | exact |
| `urlsafe-b64-encode-random-8388608` | `urlsafe_b64encode` | random | 8 MiB | default | 1 | 11.38 ms | 23.13 ms | 0.49× | 345.8 | 703.1 | 34.1% | 9.5% | exact |
| `urlsafe-b64-decode-random-16` | `urlsafe_b64decode` | random | 16 B | default | 4096 | 663 ns | 94 ns | 7.07× | 162.8 | 23.0 | 2.4% | 7.7% | exact |
| `urlsafe-b64-decode-random-256` | `urlsafe_b64decode` | random | 256 B | default | 512 | 1.2 µs | 835 ns | 1.43× | 292.6 | 204.2 | 2.5% | 1.0% | exact |
| `urlsafe-b64-decode-random-4096` | `urlsafe_b64decode` | random | 4 KiB | default | 64 | 9.6 µs | 12.6 µs | 0.76× | 310.7 | 407.6 | 6.3% | 0.3% | exact |
| `urlsafe-b64-decode-random-65536` | `urlsafe_b64decode` | random | 64 KiB | default | 4 | 140.0 µs | 201.5 µs | 0.69× | 310.2 | 446.6 | 6.1% | 0.4% | exact |
| `urlsafe-b64-decode-random-1048576` | `urlsafe_b64decode` | random | 1 MiB | default | 1 | 2.34 ms | 3.22 ms | 0.73× | 311.0 | 427.7 | 6.4% | 0.8% | exact |
| `urlsafe-b64-decode-random-8388608` | `urlsafe_b64decode` | random | 8 MiB | default | 1 | 18.55 ms | 25.79 ms | 0.72× | 310.2 | 431.3 | 48.2% | 0.5% | exact |
| `b64-encode-zeros-4096` | `b64encode` | zeros | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 450.6 | 1204.5 | 1.0% | 1.7% | exact |
| `b64-encode-repeated-4096` | `b64encode` | repeated | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 450.1 | 1208.4 | 2.0% | 0.8% | exact |
| `b64-encode-sequential-4096` | `b64encode` | sequential | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 451.0 | 1211.9 | 1.2% | 1.8% | exact |
| `b64-encode-text-4096` | `b64encode` | text | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 450.4 | 1212.4 | 1.7% | 0.6% | exact |
| `b64-decode-zeros-4096` | `b64decode` | zeros | 4 KiB | default | 64 | 6.9 µs | 9.9 µs | 0.69× | 394.0 | 569.9 | 3.6% | 1.5% | exact |
| `b64-decode-repeated-4096` | `b64decode` | repeated | 4 KiB | default | 64 | 6.8 µs | 9.9 µs | 0.68× | 394.5 | 576.1 | 9.8% | 0.9% | exact |
| `b64-decode-sequential-4096` | `b64decode` | sequential | 4 KiB | default | 64 | 6.8 µs | 9.9 µs | 0.69× | 393.3 | 572.9 | 8.5% | 1.8% | exact |
| `b64-decode-text-4096` | `b64decode` | text | 4 KiB | default | 64 | 6.8 µs | 9.9 µs | 0.69× | 394.4 | 572.9 | 3.1% | 0.9% | exact |
| `standard-b64-encode-zeros-4096` | `standard_b64encode` | zeros | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 448.3 | 1217.0 | 1.3% | 1.0% | exact |
| `standard-b64-encode-repeated-4096` | `standard_b64encode` | repeated | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 449.5 | 1211.4 | 1.6% | 0.8% | exact |
| `standard-b64-encode-sequential-4096` | `standard_b64encode` | sequential | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 450.5 | 1212.0 | 0.9% | 0.5% | exact |
| `standard-b64-encode-text-4096` | `standard_b64encode` | text | 4 KiB | default | 64 | 3.2 µs | 8.7 µs | 0.37× | 450.3 | 1212.0 | 1.3% | 0.9% | exact |
| `standard-b64-decode-zeros-4096` | `standard_b64decode` | zeros | 4 KiB | default | 64 | 6.7 µs | 9.9 µs | 0.67× | 394.6 | 585.6 | 3.8% | 0.8% | exact |
| `standard-b64-decode-repeated-4096` | `standard_b64decode` | repeated | 4 KiB | default | 64 | 6.7 µs | 9.9 µs | 0.68× | 394.4 | 583.1 | 5.8% | 45.0% | exact |
| `standard-b64-decode-sequential-4096` | `standard_b64decode` | sequential | 4 KiB | default | 64 | 6.6 µs | 9.9 µs | 0.67× | 394.4 | 592.0 | 3.1% | 1.6% | exact |
| `standard-b64-decode-text-4096` | `standard_b64decode` | text | 4 KiB | default | 64 | 6.7 µs | 9.9 µs | 0.68× | 394.3 | 582.8 | 2.8% | 1.4% | exact |
| `urlsafe-b64-encode-zeros-4096` | `urlsafe_b64encode` | zeros | 4 KiB | default | 64 | 5.8 µs | 11.4 µs | 0.51× | 344.1 | 673.8 | 0.5% | 1.0% | exact |
| `urlsafe-b64-encode-repeated-4096` | `urlsafe_b64encode` | repeated | 4 KiB | default | 64 | 5.8 µs | 10.3 µs | 0.56× | 379.3 | 672.5 | 1.1% | 0.9% | exact |
| `urlsafe-b64-encode-sequential-4096` | `urlsafe_b64encode` | sequential | 4 KiB | default | 64 | 5.8 µs | 11.3 µs | 0.52× | 347.0 | 672.6 | 0.7% | 7.7% | exact |
| `urlsafe-b64-encode-text-4096` | `urlsafe_b64encode` | text | 4 KiB | default | 64 | 5.8 µs | 11.5 µs | 0.51× | 341.0 | 674.8 | 1.1% | 1.2% | exact |
| `urlsafe-b64-decode-zeros-4096` | `urlsafe_b64decode` | zeros | 4 KiB | default | 64 | 9.5 µs | 12.6 µs | 0.75× | 310.2 | 412.6 | 6.3% | 0.9% | exact |
| `urlsafe-b64-decode-repeated-4096` | `urlsafe_b64decode` | repeated | 4 KiB | default | 64 | 9.2 µs | 12.7 µs | 0.73× | 308.6 | 422.5 | 4.2% | 1.1% | exact |
| `urlsafe-b64-decode-sequential-4096` | `urlsafe_b64decode` | sequential | 4 KiB | default | 64 | 9.4 µs | 12.6 µs | 0.74× | 309.2 | 417.2 | 2.2% | 1.0% | exact |
| `urlsafe-b64-decode-text-4096` | `urlsafe_b64decode` | text | 4 KiB | default | 64 | 9.3 µs | 12.6 µs | 0.74× | 309.8 | 418.6 | 3.3% | 0.4% | exact |
| `b64-decode-strict-4096` | `b64decode` | random | 4 KiB | validate | 64 | 6.9 µs | 9.9 µs | 0.70× | 395.9 | 567.8 | 2.7% | 1.3% | exact |
| `b64-decode-whitespace-4096` | `b64decode` | random | 4 KiB | default | 64 | 7.4 µs | 17.4 µs | 0.43× | 224.0 | 525.4 | 8.5% | 1.3% | exact |
| `b64-encode-altchars-4096` | `b64encode` | random | 4 KiB | altchars=*$ | 64 | 6.0 µs | 11.3 µs | 0.53× | 347.0 | 652.4 | 1.4% | 4.2% | exact |
| `b64-decode-altchars-4096` | `b64decode` | random | 4 KiB | altchars=*$ | 64 | 9.6 µs | 12.6 µs | 0.77× | 310.8 | 405.3 | 4.8% | 1.8% | exact |

### `multiline`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `encodebytes-random-16` | `encodebytes` | random | 16 B | default | 4096 | 801 ns | 69 ns | 11.65× | 222.1 | 19.1 | 3.5% | 1.4% | exact |
| `encodebytes-random-256` | `encodebytes` | random | 256 B | default | 512 | 1.5 µs | 600 ns | 2.48× | 407.0 | 164.0 | 6.6% | 2.2% | exact |
| `encodebytes-random-4096` | `encodebytes` | random | 4 KiB | default | 64 | 12.1 µs | 9.3 µs | 1.30× | 419.2 | 322.5 | 3.2% | 4.5% | exact |
| `encodebytes-random-65536` | `encodebytes` | random | 64 KiB | default | 4 | 176.2 µs | 148.1 µs | 1.19× | 422.0 | 354.7 | 1.8% | 4.1% | exact |
| `encodebytes-random-1048576` | `encodebytes` | random | 1 MiB | default | 1 | 3.33 ms | 2.36 ms | 1.42× | 424.6 | 299.9 | 4.5% | 3.7% | exact |
| `encodebytes-random-8388608` | `encodebytes` | random | 8 MiB | default | 1 | 37.26 ms | 18.55 ms | 2.01× | 431.3 | 214.7 | 14.1% | 3.5% | exact |
| `decodebytes-random-16` | `decodebytes` | random | 16 B | default | 4096 | 632 ns | 110 ns | 5.74× | 138.6 | 24.1 | 1.8% | 2.0% | exact |
| `decodebytes-random-256` | `decodebytes` | random | 256 B | default | 512 | 1.0 µs | 1.1 µs | 0.93× | 218.5 | 235.1 | 5.7% | 1.4% | exact |
| `decodebytes-random-4096` | `decodebytes` | random | 4 KiB | default | 64 | 7.3 µs | 17.3 µs | 0.42× | 225.8 | 537.0 | 5.1% | 0.8% | exact |
| `decodebytes-random-65536` | `decodebytes` | random | 64 KiB | default | 4 | 107.9 µs | 273.7 µs | 0.39× | 228.3 | 579.2 | 10.6% | 0.3% | exact |
| `decodebytes-random-1048576` | `decodebytes` | random | 1 MiB | default | 1 | 1.74 ms | 4.38 ms | 0.40× | 228.1 | 574.4 | 4.3% | 0.3% | exact |
| `decodebytes-random-8388608` | `decodebytes` | random | 8 MiB | default | 1 | 16.51 ms | 35.13 ms | 0.47× | 227.7 | 484.5 | 2.6% | 0.3% | exact |
| `encodebytes-zeros-4096` | `encodebytes` | zeros | 4 KiB | default | 64 | 12.0 µs | 9.0 µs | 1.34× | 436.0 | 324.6 | 0.5% | 0.7% | exact |
| `encodebytes-repeated-4096` | `encodebytes` | repeated | 4 KiB | default | 64 | 12.0 µs | 9.0 µs | 1.34× | 435.7 | 324.7 | 0.9% | 3.6% | exact |
| `encodebytes-sequential-4096` | `encodebytes` | sequential | 4 KiB | default | 64 | 12.1 µs | 9.2 µs | 1.31× | 422.8 | 323.3 | 0.7% | 2.9% | exact |
| `encodebytes-text-4096` | `encodebytes` | text | 4 KiB | default | 64 | 12.1 µs | 9.3 µs | 1.30× | 420.1 | 323.6 | 0.8% | 1.8% | exact |
| `decodebytes-zeros-4096` | `decodebytes` | zeros | 4 KiB | default | 64 | 7.3 µs | 17.3 µs | 0.42× | 225.7 | 531.8 | 8.7% | 0.4% | exact |
| `decodebytes-repeated-4096` | `decodebytes` | repeated | 4 KiB | default | 64 | 7.2 µs | 17.3 µs | 0.41× | 225.7 | 544.1 | 6.0% | 0.6% | exact |
| `decodebytes-sequential-4096` | `decodebytes` | sequential | 4 KiB | default | 64 | 7.2 µs | 17.4 µs | 0.42× | 224.9 | 540.4 | 6.0% | 0.7% | exact |
| `decodebytes-text-4096` | `decodebytes` | text | 4 KiB | default | 64 | 7.2 µs | 17.3 µs | 0.42× | 225.4 | 541.0 | 6.8% | 0.8% | exact |

### `base85`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b85-encode-random-16` | `b85encode` | random | 16 B | default | 4096 | 1.7 µs | 97 ns | 17.64× | 158.1 | 9.0 | 1.1% | 2.3% | exact |
| `b85-encode-random-256` | `b85encode` | random | 256 B | default | 512 | 12.2 µs | 1.2 µs | 10.35× | 206.7 | 20.0 | 1.8% | 3.7% | exact |
| `b85-encode-random-4096` | `b85encode` | random | 4 KiB | default | 64 | 191.0 µs | 18.3 µs | 10.46× | 214.0 | 20.5 | 6.0% | 4.2% | exact |
| `b85-encode-random-65536` | `b85encode` | random | 64 KiB | default | 4 | 3.49 ms | 292.2 µs | 11.95× | 213.9 | 17.9 | 1.2% | 4.0% | exact |
| `b85-encode-random-1048576` | `b85encode` | random | 1 MiB | default | 1 | 63.90 ms | 4.68 ms | 13.67× | 213.9 | 15.6 | 2.6% | 4.0% | exact |
| `b85-encode-random-8388608` | `b85encode` | random | 8 MiB | default | 1 | 587.04 ms | 37.49 ms | 15.66× | 213.4 | 13.6 | 0.9% | 8.3% | exact |
| `b85-decode-random-16` | `b85decode` | random | 16 B | default | 4096 | 2.1 µs | 273 ns | 7.64× | 56.0 | 7.3 | 4.4% | 3.5% | exact |
| `b85-decode-random-256` | `b85decode` | random | 256 B | default | 512 | 19.8 µs | 4.0 µs | 4.98× | 61.5 | 12.4 | 3.2% | 2.8% | exact |
| `b85-decode-random-4096` | `b85decode` | random | 4 KiB | default | 64 | 308.7 µs | 63.2 µs | 4.89× | 61.8 | 12.7 | 2.2% | 2.9% | exact |
| `b85-decode-random-65536` | `b85decode` | random | 64 KiB | default | 4 | 4.94 ms | 1.01 ms | 4.91× | 62.1 | 12.6 | 3.6% | 2.4% | exact |
| `b85-decode-random-1048576` | `b85decode` | random | 1 MiB | default | 1 | 88.02 ms | 16.13 ms | 5.46× | 62.0 | 11.4 | 5.3% | 2.5% | exact |
| `b85-decode-random-8388608` | `b85decode` | random | 8 MiB | default | 1 | 777.11 ms | 128.53 ms | 6.05× | 62.2 | 10.3 | 1.4% | 0.2% | exact |
| `b85-encode-zeros-4096` | `b85encode` | zeros | 4 KiB | default | 64 | 126.5 µs | 13.6 µs | 9.28× | 286.5 | 30.9 | 1.5% | 27.5% | exact |
| `b85-encode-repeated-4096` | `b85encode` | repeated | 4 KiB | default | 64 | 173.1 µs | 18.0 µs | 9.62× | 217.2 | 22.6 | 7.7% | 3.3% | exact |
| `b85-encode-sequential-4096` | `b85encode` | sequential | 4 KiB | default | 64 | 176.0 µs | 18.3 µs | 9.64× | 213.9 | 22.2 | 3.5% | 1.9% | exact |
| `b85-encode-text-4096` | `b85encode` | text | 4 KiB | default | 64 | 178.2 µs | 18.1 µs | 9.87× | 216.4 | 21.9 | 2.8% | 1.6% | exact |
| `b85-decode-zeros-4096` | `b85decode` | zeros | 4 KiB | default | 64 | 243.8 µs | 62.6 µs | 3.89× | 62.4 | 16.0 | 1.5% | 2.7% | exact |
| `b85-decode-repeated-4096` | `b85decode` | repeated | 4 KiB | default | 64 | 311.9 µs | 62.6 µs | 4.98× | 62.4 | 12.5 | 4.9% | 2.0% | exact |
| `b85-decode-sequential-4096` | `b85decode` | sequential | 4 KiB | default | 64 | 310.0 µs | 62.8 µs | 4.94× | 62.2 | 12.6 | 1.8% | 2.3% | exact |
| `b85-decode-text-4096` | `b85decode` | text | 4 KiB | default | 64 | 311.5 µs | 62.9 µs | 4.95× | 62.1 | 12.5 | 2.8% | 1.7% | exact |
| `b85-encode-pad-4096` | `b85encode` | random | 4 KiB | pad | 64 | 192.9 µs | 18.0 µs | 10.70× | 216.6 | 20.2 | 1.8% | 0.7% | exact |

### `ascii85`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `a85-encode-random-16` | `a85encode` | random | 16 B | default | 4096 | 1.8 µs | 77 ns | 23.41× | 197.3 | 8.4 | 1.8% | 1.3% | exact |
| `a85-encode-random-256` | `a85encode` | random | 256 B | default | 512 | 12.8 µs | 846 ns | 15.13× | 288.5 | 19.1 | 0.8% | 2.7% | exact |
| `a85-encode-random-4096` | `a85encode` | random | 4 KiB | default | 64 | 196.9 µs | 12.6 µs | 15.58× | 309.2 | 19.8 | 2.7% | 4.6% | exact |
| `a85-encode-random-65536` | `a85encode` | random | 64 KiB | default | 4 | 3.11 ms | 202.4 µs | 15.37× | 308.8 | 20.1 | 2.7% | 6.0% | exact |
| `a85-encode-random-1048576` | `a85encode` | random | 1 MiB | default | 1 | 64.43 ms | 3.26 ms | 19.77× | 306.8 | 15.5 | 3.3% | 6.1% | exact |
| `a85-encode-random-8388608` | `a85encode` | random | 8 MiB | default | 1 | 599.11 ms | 26.12 ms | 22.93× | 306.2 | 13.4 | 2.1% | 6.7% | exact |
| `a85-decode-random-16` | `a85decode` | random | 16 B | default | 4096 | 3.3 µs | 107 ns | 31.11× | 142.5 | 4.6 | 3.6% | 4.6% | exact |
| `a85-decode-random-256` | `a85decode` | random | 256 B | default | 512 | 32.9 µs | 855 ns | 38.41× | 285.4 | 7.4 | 4.0% | 0.9% | exact |
| `a85-decode-random-4096` | `a85decode` | random | 4 KiB | default | 64 | 508.3 µs | 12.7 µs | 39.87× | 306.4 | 7.7 | 1.6% | 1.0% | exact |
| `a85-decode-random-65536` | `a85decode` | random | 64 KiB | default | 4 | 8.14 ms | 203.6 µs | 39.97× | 307.0 | 7.7 | 3.2% | 0.9% | exact |
| `a85-decode-random-1048576` | `a85decode` | random | 1 MiB | default | 1 | 135.71 ms | 3.24 ms | 41.83× | 308.2 | 7.4 | 3.2% | 1.7% | exact |
| `a85-decode-random-8388608` | `a85decode` | random | 8 MiB | default | 1 | 1.17 s | 29.23 ms | 40.02× | 273.7 | 6.8 | 2.3% | 23.5% | exact |
| `a85-encode-zeros-4096` | `a85encode` | zeros | 4 KiB | default | 64 | 25.2 µs | 4.6 µs | 5.44× | 844.2 | 155.3 | 1.9% | 1.3% | exact |
| `a85-encode-repeated-4096` | `a85encode` | repeated | 4 KiB | default | 64 | 179.4 µs | 12.5 µs | 14.39× | 313.3 | 21.8 | 4.0% | 2.1% | exact |
| `a85-encode-sequential-4096` | `a85encode` | sequential | 4 KiB | default | 64 | 182.7 µs | 12.5 µs | 14.56× | 311.3 | 21.4 | 0.7% | 0.6% | exact |
| `a85-encode-text-4096` | `a85encode` | text | 4 KiB | default | 64 | 185.0 µs | 12.5 µs | 14.74× | 311.4 | 21.1 | 4.0% | 2.2% | exact |
| `a85-decode-zeros-4096` | `a85decode` | zeros | 4 KiB | default | 64 | 49.2 µs | 3.3 µs | 15.00× | 1191.2 | 79.4 | 2.5% | 8.0% | exact |
| `a85-decode-repeated-4096` | `a85decode` | repeated | 4 KiB | default | 64 | 503.3 µs | 12.7 µs | 39.56× | 307.0 | 7.8 | 1.0% | 3.5% | exact |
| `a85-decode-sequential-4096` | `a85decode` | sequential | 4 KiB | default | 64 | 504.4 µs | 12.7 µs | 39.69× | 307.4 | 7.7 | 0.7% | 2.7% | exact |
| `a85-decode-text-4096` | `a85decode` | text | 4 KiB | default | 64 | 497.3 µs | 12.7 µs | 39.05× | 306.7 | 7.9 | 3.0% | 2.7% | exact |
| `a85-encode-pad-4096` | `a85encode` | random | 4 KiB | pad | 64 | 198.2 µs | 12.8 µs | 15.51× | 305.7 | 19.7 | 1.8% | 5.8% | exact |
| `a85-encode-wrap76-4096` | `a85encode` | random | 4 KiB | wrapcol=76 | 64 | 204.0 µs | 16.5 µs | 12.39× | 237.3 | 19.1 | 1.8% | 4.2% | exact |
| `a85-encode-adobe-4096` | `a85encode` | random | 4 KiB | adobe | 64 | 197.3 µs | 14.2 µs | 13.89× | 275.1 | 19.8 | 2.5% | 3.8% | exact |
| `a85-encode-adobe-wrap76-4096` | `a85encode` | random | 4 KiB | adobe, wrapcol=76 | 64 | 203.9 µs | 16.8 µs | 12.11× | 232.1 | 19.2 | 3.4% | 4.0% | exact |
| `a85-encode-foldspaces-4096` | `a85encode` | spaces | 4 KiB | foldspaces | 64 | 44.6 µs | 4.9 µs | 9.20× | 805.2 | 87.5 | 56.4% | 1.3% | exact |
| `a85-decode-adobe-4096` | `a85decode` | random | 4 KiB | adobe | 64 | 505.6 µs | 12.7 µs | 39.72× | 306.9 | 7.7 | 0.9% | 0.8% | exact |
| `a85-decode-foldspaces-4096` | `a85decode` | spaces | 4 KiB | foldspaces | 64 | 57.8 µs | 4.0 µs | 14.62× | 988.3 | 67.6 | 2.1% | 1.1% | exact |
| `a85-decode-adobe-foldspaces-4096` | `a85decode` | spaces | 4 KiB | adobe, foldspaces | 64 | 57.8 µs | 3.9 µs | 14.69× | 993.4 | 67.6 | 1.0% | 1.9% | exact |
| `a85-decode-ignorechars-4096` | `a85decode` | random | 4 KiB | ignorechars=~ | 64 | 515.3 µs | 13.4 µs | 38.53× | 292.1 | 7.6 | 2.3% | 5.4% | exact |
| `a85-decode-whitespace-4096` | `a85decode` | random | 4 KiB | default | 64 | 520.5 µs | 13.5 µs | 38.50× | 288.9 | 7.5 | 0.8% | 1.7% | exact |

## Scaling analysis (random payloads, default options)

### `a85-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 3.3 µs | 107 ns | 31.11× | 4.6 | 142.5 | — | — |
| 256 B | 32.9 µs | 855 ns | 38.41× | 7.4 | 285.4 | 9.86× | 7.99× |
| 4 KiB | 508.3 µs | 12.7 µs | 39.87× | 7.7 | 306.4 | 15.47× | 14.90× |
| 64 KiB | 8.14 ms | 203.6 µs | 39.97× | 7.7 | 307.0 | 16.01× | 15.97× |
| 1 MiB | 135.71 ms | 3.24 ms | 41.83× | 7.4 | 308.2 | 16.68× | 15.93× |
| 8 MiB | 1.17 s | 29.23 ms | 40.02× | 6.8 | 273.7 | 8.62× | 9.01× |

### `a85-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 1.8 µs | 77 ns | 23.41× | 8.4 | 197.3 | — | — |
| 256 B | 12.8 µs | 846 ns | 15.13× | 19.1 | 288.5 | 7.07× | 10.94× |
| 4 KiB | 196.9 µs | 12.6 µs | 15.58× | 19.8 | 309.2 | 15.37× | 14.93× |
| 64 KiB | 3.11 ms | 202.4 µs | 15.37× | 20.1 | 308.8 | 15.80× | 16.02× |
| 1 MiB | 64.43 ms | 3.26 ms | 19.77× | 15.5 | 306.8 | 20.71× | 16.10× |
| 8 MiB | 599.11 ms | 26.12 ms | 22.93× | 13.4 | 306.2 | 9.30× | 8.01× |

### `b16-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 863 ns | 82 ns | 10.56× | 17.7 | 186.7 | — | — |
| 256 B | 3.1 µs | 824 ns | 3.81× | 77.8 | 296.1 | 3.64× | 10.09× |
| 4 KiB | 49.7 µs | 12.9 µs | 3.84× | 78.6 | 301.7 | 15.83× | 15.71× |
| 64 KiB | 845.5 µs | 504.6 µs | 1.68× | 73.9 | 123.9 | 17.02× | 38.96× |
| 1 MiB | 13.52 ms | 8.17 ms | 1.65× | 74.0 | 122.4 | 15.99× | 16.19× |
| 8 MiB | 107.75 ms | 65.49 ms | 1.65× | 74.2 | 122.2 | 7.97× | 8.02× |

### `b16-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 320 ns | 53 ns | 6.00× | 47.7 | 286.4 | — | — |
| 256 B | 679 ns | 508 ns | 1.34× | 359.7 | 480.3 | 2.12× | 9.54× |
| 4 KiB | 5.4 µs | 7.8 µs | 0.69× | 723.0 | 501.6 | 7.96× | 15.32× |
| 64 KiB | 81.3 µs | 125.3 µs | 0.65× | 769.2 | 498.6 | 15.04× | 16.09× |
| 1 MiB | 1.31 ms | 2.00 ms | 0.66× | 761.5 | 498.9 | 16.16× | 15.99× |
| 8 MiB | 17.13 ms | 16.11 ms | 1.06× | 467.0 | 496.6 | 13.04× | 8.04× |

### `b32-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.9 µs | 1.3 µs | 2.29× | 5.2 | 11.9 | — | — |
| 256 B | 27.1 µs | 19.0 µs | 1.43× | 9.0 | 12.9 | 9.21× | 14.77× |
| 4 KiB | 416.7 µs | 302.0 µs | 1.38× | 9.4 | 12.9 | 15.36× | 15.90× |
| 64 KiB | 6.60 ms | 4.83 ms | 1.37× | 9.5 | 12.9 | 15.83× | 15.99× |
| 1 MiB | 105.25 ms | 77.34 ms | 1.36× | 9.5 | 12.9 | 15.95× | 16.01× |
| 8 MiB | 825.72 ms | 618.33 ms | 1.34× | 9.7 | 12.9 | 7.85× | 7.99× |

### `b32-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.1 µs | 196 ns | 10.85× | 7.2 | 77.9 | — | — |
| 256 B | 17.1 µs | 2.5 µs | 6.75× | 14.3 | 96.4 | 8.05× | 12.94× |
| 4 KiB | 261.8 µs | 40.2 µs | 6.51× | 14.9 | 97.2 | 15.31× | 15.87× |
| 64 KiB | 4.10 ms | 643.0 µs | 6.38× | 15.2 | 97.2 | 15.66× | 16.00× |
| 1 MiB | 65.62 ms | 10.30 ms | 6.37× | 15.2 | 97.0 | 16.00× | 16.03× |
| 8 MiB | 517.91 ms | 82.96 ms | 6.24× | 15.4 | 96.4 | 7.89× | 8.05× |

### `b32hex-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.9 µs | 1.3 µs | 2.29× | 5.3 | 12.1 | — | — |
| 256 B | 26.8 µs | 18.9 µs | 1.42× | 9.1 | 12.9 | 9.28× | 14.96× |
| 4 KiB | 412.3 µs | 302.4 µs | 1.36× | 9.5 | 12.9 | 15.39× | 16.01× |
| 64 KiB | 6.49 ms | 4.82 ms | 1.35× | 9.6 | 13.0 | 15.74× | 15.96× |
| 1 MiB | 103.80 ms | 77.35 ms | 1.34× | 9.6 | 12.9 | 16.00× | 16.03× |
| 8 MiB | 834.04 ms | 616.87 ms | 1.35× | 9.6 | 13.0 | 8.04× | 7.98× |

### `b32hex-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.1 µs | 197 ns | 10.88× | 7.1 | 77.6 | — | — |
| 256 B | 17.2 µs | 2.6 µs | 6.69× | 14.2 | 94.9 | 8.04× | 13.09× |
| 4 KiB | 258.3 µs | 40.0 µs | 6.46× | 15.1 | 97.7 | 15.01× | 15.54× |
| 64 KiB | 4.05 ms | 645.3 µs | 6.28× | 15.4 | 96.9 | 15.68× | 16.14× |
| 1 MiB | 64.70 ms | 10.53 ms | 6.14× | 15.5 | 95.0 | 15.97× | 16.32× |
| 8 MiB | 516.45 ms | 83.20 ms | 6.21× | 15.5 | 96.2 | 7.98× | 7.90× |

### `b64-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 545 ns | 77 ns | 7.07× | 28.0 | 198.1 | — | — |
| 256 B | 1.2 µs | 657 ns | 1.81× | 205.1 | 371.5 | 2.19× | 8.53× |
| 4 KiB | 6.9 µs | 9.9 µs | 0.69× | 569.1 | 394.8 | 5.77× | 15.06× |
| 64 KiB | 98.9 µs | 158.3 µs | 0.62× | 631.7 | 394.8 | 14.41× | 16.00× |
| 1 MiB | 1.58 ms | 2.53 ms | 0.63× | 631.5 | 395.4 | 16.01× | 15.98× |
| 8 MiB | 14.73 ms | 20.26 ms | 0.73× | 543.2 | 394.8 | 9.30× | 8.01× |

### `b64-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 412 ns | 69 ns | 5.98× | 37.0 | 221.3 | — | — |
| 256 B | 709 ns | 584 ns | 1.22× | 344.1 | 418.2 | 1.72× | 8.47× |
| 4 KiB | 3.2 µs | 8.7 µs | 0.37× | 1213.5 | 449.9 | 4.54× | 14.87× |
| 64 KiB | 44.0 µs | 138.3 µs | 0.32× | 1421.7 | 451.9 | 13.66× | 15.93× |
| 1 MiB | 705.7 µs | 2.22 ms | 0.32× | 1417.0 | 451.3 | 16.05× | 16.02× |
| 8 MiB | 10.10 ms | 17.75 ms | 0.57× | 792.1 | 450.8 | 14.31× | 8.01× |

### `b85-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.1 µs | 273 ns | 7.64× | 7.3 | 56.0 | — | — |
| 256 B | 19.8 µs | 4.0 µs | 4.98× | 12.4 | 61.5 | 9.49× | 14.56× |
| 4 KiB | 308.7 µs | 63.2 µs | 4.89× | 12.7 | 61.8 | 15.62× | 15.92× |
| 64 KiB | 4.94 ms | 1.01 ms | 4.91× | 12.6 | 62.1 | 16.01× | 15.93× |
| 1 MiB | 88.02 ms | 16.13 ms | 5.46× | 11.4 | 62.0 | 17.81× | 16.03× |
| 8 MiB | 777.11 ms | 128.53 ms | 6.05× | 10.3 | 62.2 | 8.83× | 7.97× |

### `b85-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 1.7 µs | 97 ns | 17.64× | 9.0 | 158.1 | — | — |
| 256 B | 12.2 µs | 1.2 µs | 10.35× | 20.0 | 206.7 | 7.18× | 12.24× |
| 4 KiB | 191.0 µs | 18.3 µs | 10.46× | 20.5 | 214.0 | 15.62× | 15.45× |
| 64 KiB | 3.49 ms | 292.2 µs | 11.95× | 17.9 | 213.9 | 18.29× | 16.01× |
| 1 MiB | 63.90 ms | 4.68 ms | 13.67× | 15.6 | 213.9 | 18.30× | 16.00× |
| 8 MiB | 587.04 ms | 37.49 ms | 15.66× | 13.6 | 213.4 | 9.19× | 8.02× |

### `decodebytes`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 632 ns | 110 ns | 5.74× | 24.1 | 138.6 | — | — |
| 256 B | 1.0 µs | 1.1 µs | 0.93× | 235.1 | 218.5 | 1.64× | 10.15× |
| 4 KiB | 7.3 µs | 17.3 µs | 0.42× | 537.0 | 225.8 | 7.00× | 15.48× |
| 64 KiB | 107.9 µs | 273.7 µs | 0.39× | 579.2 | 228.3 | 14.83× | 15.82× |
| 1 MiB | 1.74 ms | 4.38 ms | 0.40× | 574.4 | 228.1 | 16.13× | 16.01× |
| 8 MiB | 16.51 ms | 35.13 ms | 0.47× | 484.5 | 227.7 | 9.48× | 8.02× |

### `encodebytes`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 801 ns | 69 ns | 11.65× | 19.1 | 222.1 | — | — |
| 256 B | 1.5 µs | 600 ns | 2.48× | 164.0 | 407.0 | 1.86× | 8.73× |
| 4 KiB | 12.1 µs | 9.3 µs | 1.30× | 322.5 | 419.2 | 8.14× | 15.53× |
| 64 KiB | 176.2 µs | 148.1 µs | 1.19× | 354.7 | 422.0 | 14.55× | 15.89× |
| 1 MiB | 3.33 ms | 2.36 ms | 1.42× | 299.9 | 424.6 | 18.93× | 15.90× |
| 8 MiB | 37.26 ms | 18.55 ms | 2.01× | 214.7 | 431.3 | 11.17× | 7.88× |

### `standard-b64-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 503 ns | 76 ns | 6.58× | 30.3 | 199.7 | — | — |
| 256 B | 870 ns | 656 ns | 1.33× | 280.5 | 371.9 | 1.73× | 8.59× |
| 4 KiB | 6.7 µs | 9.9 µs | 0.68× | 579.1 | 394.8 | 7.75× | 15.07× |
| 64 KiB | 96.4 µs | 157.8 µs | 0.61× | 648.2 | 396.2 | 14.30× | 15.94× |
| 1 MiB | 1.65 ms | 2.53 ms | 0.65× | 605.4 | 395.4 | 17.13× | 16.03× |
| 8 MiB | 13.38 ms | 20.23 ms | 0.66× | 597.7 | 395.4 | 8.10× | 8.00× |

### `standard-b64-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 430 ns | 69 ns | 6.22× | 35.5 | 220.5 | — | — |
| 256 B | 703 ns | 581 ns | 1.21× | 347.2 | 420.1 | 1.63× | 8.40× |
| 4 KiB | 3.2 µs | 8.7 µs | 0.37× | 1213.2 | 447.7 | 4.58× | 15.01× |
| 64 KiB | 43.7 µs | 138.2 µs | 0.32× | 1429.3 | 452.2 | 13.58× | 15.84× |
| 1 MiB | 698.2 µs | 2.22 ms | 0.31× | 1432.2 | 450.8 | 15.97× | 16.05× |
| 8 MiB | 7.93 ms | 17.73 ms | 0.45× | 1008.5 | 451.2 | 11.36× | 7.99× |

### `urlsafe-b64-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 663 ns | 94 ns | 7.07× | 23.0 | 162.8 | — | — |
| 256 B | 1.2 µs | 835 ns | 1.43× | 204.2 | 292.6 | 1.80× | 8.91× |
| 4 KiB | 9.6 µs | 12.6 µs | 0.76× | 407.6 | 310.7 | 8.02× | 15.06× |
| 64 KiB | 140.0 µs | 201.5 µs | 0.69× | 446.6 | 310.2 | 14.60× | 16.03× |
| 1 MiB | 2.34 ms | 3.22 ms | 0.73× | 427.7 | 311.0 | 16.71× | 15.96× |
| 8 MiB | 18.55 ms | 25.79 ms | 0.72× | 431.3 | 310.2 | 7.93× | 8.02× |

### `urlsafe-b64-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 502 ns | 72 ns | 6.99× | 30.4 | 212.7 | — | — |
| 256 B | 922 ns | 720 ns | 1.28× | 264.9 | 339.1 | 1.84× | 10.04× |
| 4 KiB | 5.8 µs | 11.2 µs | 0.52× | 669.2 | 348.3 | 6.33× | 15.58× |
| 64 KiB | 83.9 µs | 180.9 µs | 0.46× | 745.3 | 345.4 | 14.37× | 16.13× |
| 1 MiB | 1.33 ms | 2.90 ms | 0.46× | 749.6 | 345.1 | 15.91× | 16.02× |
| 8 MiB | 11.38 ms | 23.13 ms | 0.49× | 703.1 | 345.8 | 8.53× | 7.98× |

## Measurement stability

Per-run medians are computed from the samples collected in each independent driver run. Workloads whose per-run medians vary by more than 1.5× are listed.

| Workload | CPython run medians | Mojo run medians |
|---|---|---|
| `b32hex-encode-random-256` | 13.26 ms, 8.72 ms, 8.85 ms | 1.32 ms, 1.31 ms, 1.34 ms |
| `standard-b64-decode-repeated-4096` | 411.7 µs, 435.4 µs, 417.7 µs | 631.7 µs, 633.4 µs, 964.3 µs |
| `a85-encode-foldspaces-4096` | 2.86 ms, 4.59 ms, 2.81 ms | 311.0 µs, 310.5 µs, 312.0 µs |

All correctness statuses are `exact`: every workload's output bytes were compared exactly against CPython 3.12.3 before timing, and the timing guard checksums agreed between the Mojo and CPython drivers.
