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
| Driver wall time | 223.5 s |
| Timestamp (UTC) | 2026-12-17T21:20:25.568862+00:00 |

## Codec summary

| Codec | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster |
|---|---:|---:|---:|---:|---:|---:|
| `base16` | 21 | 0.64× | 0.27× | 6.01× | 4 | 17 |
| `base32` | 23 | 1.45× | 1.04× | 10.79× | 23 | 0 |
| `base32hex` | 21 | 2.31× | 1.04× | 11.23× | 21 | 0 |
| `base64` | 64 | 0.27× | 0.10× | 6.67× | 9 | 55 |
| `multiline` | 20 | 0.78× | 0.11× | 7.64× | 4 | 16 |
| `base85` | 21 | 8.01× | 4.00× | 15.89× | 21 | 0 |
| `ascii85` | 30 | 18.03× | 5.59× | 37.98× | 30 | 0 |

Speedup is CPython median ÷ Mojo median for the same workload; values above 1 mean Mojo is faster. Throughput uses raw payload bytes (`raw_bytes`).

### `base16`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b16-encode-random-16` | `b16encode` | random | 16 B | default | 4096 | 318 ns | 53 ns | 6.01× | 288.1 | 48.0 | 4.6% | 2.4% | exact |
| `b16-encode-random-256` | `b16encode` | random | 256 B | default | 512 | 674 ns | 509 ns | 1.32× | 479.6 | 362.4 | 1.9% | 1.6% | exact |
| `b16-encode-random-4096` | `b16encode` | random | 4 KiB | default | 64 | 5.4 µs | 7.8 µs | 0.69× | 502.7 | 726.9 | 1.4% | 1.3% | exact |
| `b16-encode-random-65536` | `b16encode` | random | 64 KiB | default | 4 | 80.2 µs | 124.5 µs | 0.64× | 501.9 | 779.8 | 1.5% | 1.2% | exact |
| `b16-encode-random-1048576` | `b16encode` | random | 1 MiB | default | 1 | 1.30 ms | 2.00 ms | 0.65× | 499.4 | 771.9 | 31.7% | 1.2% | exact |
| `b16-encode-random-8388608` | `b16encode` | random | 8 MiB | default | 1 | 17.28 ms | 16.03 ms | 1.08× | 499.2 | 462.9 | 79.4% | 1.3% | exact |
| `b16-decode-random-16` | `b16decode` | random | 16 B | default | 4096 | 849 ns | 431 ns | 1.97× | 35.4 | 18.0 | 7.0% | 13.0% | exact |
| `b16-decode-random-256` | `b16decode` | random | 256 B | default | 512 | 3.0 µs | 6.6 µs | 0.45× | 37.2 | 81.9 | 2.1% | 15.5% | exact |
| `b16-decode-random-4096` | `b16decode` | random | 4 KiB | default | 64 | 47.3 µs | 119.4 µs | 0.40× | 32.7 | 82.6 | 5.0% | 14.8% | exact |
| `b16-decode-random-65536` | `b16decode` | random | 64 KiB | default | 4 | 808.2 µs | 1.68 ms | 0.48× | 37.2 | 77.3 | 1.8% | 15.2% | exact |
| `b16-decode-random-1048576` | `b16decode` | random | 1 MiB | default | 1 | 12.90 ms | 26.90 ms | 0.48× | 37.2 | 77.5 | 1.5% | 15.0% | exact |
| `b16-decode-random-8388608` | `b16decode` | random | 8 MiB | default | 1 | 104.50 ms | 213.60 ms | 0.49× | 37.5 | 76.6 | 3.1% | 15.8% | exact |
| `b16-encode-zeros-4096` | `b16encode` | zeros | 4 KiB | default | 64 | 5.4 µs | 7.8 µs | 0.68× | 498.5 | 727.8 | 1.5% | 1.2% | exact |
| `b16-encode-repeated-4096` | `b16encode` | repeated | 4 KiB | default | 64 | 5.4 µs | 7.8 µs | 0.69× | 498.6 | 725.8 | 1.4% | 0.7% | exact |
| `b16-encode-sequential-4096` | `b16encode` | sequential | 4 KiB | default | 64 | 5.4 µs | 7.8 µs | 0.69× | 497.9 | 723.1 | 1.2% | 0.8% | exact |
| `b16-encode-text-4096` | `b16encode` | text | 4 KiB | default | 64 | 5.4 µs | 7.8 µs | 0.69× | 498.7 | 726.0 | 1.0% | 0.8% | exact |
| `b16-decode-zeros-4096` | `b16decode` | zeros | 4 KiB | default | 64 | 29.3 µs | 108.3 µs | 0.27× | 36.1 | 133.5 | 0.6% | 15.0% | exact |
| `b16-decode-repeated-4096` | `b16decode` | repeated | 4 KiB | default | 64 | 38.0 µs | 106.0 µs | 0.36× | 36.8 | 102.8 | 0.7% | 14.1% | exact |
| `b16-decode-sequential-4096` | `b16decode` | sequential | 4 KiB | default | 64 | 35.7 µs | 106.1 µs | 0.34× | 36.8 | 109.4 | 1.5% | 13.9% | exact |
| `b16-decode-text-4096` | `b16decode` | text | 4 KiB | default | 64 | 32.8 µs | 104.7 µs | 0.31× | 37.3 | 119.2 | 3.5% | 14.3% | exact |
| `b16-decode-casefold-4096` | `b16decode` | random | 4 KiB | casefold | 64 | 52.0 µs | 110.3 µs | 0.47× | 35.4 | 75.1 | 0.4% | 12.6% | exact |

### `base32`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b32-encode-random-16` | `b32encode` | random | 16 B | default | 4096 | 2.1 µs | 195 ns | 10.79× | 78.1 | 7.2 | 50.8% | 1.5% | exact |
| `b32-encode-random-256` | `b32encode` | random | 256 B | default | 512 | 17.3 µs | 2.5 µs | 6.82× | 96.1 | 14.1 | 72.6% | 1.0% | exact |
| `b32-encode-random-4096` | `b32encode` | random | 4 KiB | default | 64 | 259.8 µs | 40.2 µs | 6.46× | 97.2 | 15.0 | 76.6% | 1.6% | exact |
| `b32-encode-random-65536` | `b32encode` | random | 64 KiB | default | 4 | 4.07 ms | 632.7 µs | 6.43× | 98.8 | 15.4 | 75.7% | 2.7% | exact |
| `b32-encode-random-1048576` | `b32encode` | random | 1 MiB | default | 1 | 65.06 ms | 10.33 ms | 6.30× | 96.8 | 15.4 | 77.5% | 1.5% | exact |
| `b32-encode-random-8388608` | `b32encode` | random | 8 MiB | default | 1 | 538.30 ms | 82.61 ms | 6.52× | 96.8 | 14.9 | 72.8% | 1.6% | exact |
| `b32-decode-random-16` | `b32decode` | random | 16 B | default | 4096 | 3.0 µs | 1.3 µs | 2.36× | 12.0 | 5.1 | 67.5% | 0.6% | exact |
| `b32-decode-random-256` | `b32decode` | random | 256 B | default | 512 | 27.6 µs | 19.0 µs | 1.45× | 12.8 | 8.9 | 92.9% | 1.0% | exact |
| `b32-decode-random-4096` | `b32decode` | random | 4 KiB | default | 64 | 422.6 µs | 302.3 µs | 1.40× | 12.9 | 9.2 | 98.7% | 1.3% | exact |
| `b32-decode-random-65536` | `b32decode` | random | 64 KiB | default | 4 | 6.76 ms | 4.83 ms | 1.40× | 12.9 | 9.3 | 99.5% | 0.9% | exact |
| `b32-decode-random-1048576` | `b32decode` | random | 1 MiB | default | 1 | 109.09 ms | 77.38 ms | 1.41× | 12.9 | 9.2 | 97.3% | 0.7% | exact |
| `b32-decode-random-8388608` | `b32decode` | random | 8 MiB | default | 1 | 837.79 ms | 617.18 ms | 1.36× | 13.0 | 9.5 | 105.8% | 0.8% | exact |
| `b32-encode-zeros-4096` | `b32encode` | zeros | 4 KiB | default | 64 | 209.0 µs | 40.1 µs | 5.21× | 97.4 | 18.7 | 80.5% | 1.6% | exact |
| `b32-encode-repeated-4096` | `b32encode` | repeated | 4 KiB | default | 64 | 265.5 µs | 39.9 µs | 6.65× | 97.9 | 14.7 | 70.6% | 3.2% | exact |
| `b32-encode-sequential-4096` | `b32encode` | sequential | 4 KiB | default | 64 | 269.0 µs | 40.6 µs | 6.63× | 96.2 | 14.5 | 71.0% | 2.7% | exact |
| `b32-encode-text-4096` | `b32encode` | text | 4 KiB | default | 64 | 267.6 µs | 41.1 µs | 6.51× | 95.1 | 14.6 | 72.7% | 3.5% | exact |
| `b32-decode-zeros-4096` | `b32decode` | zeros | 4 KiB | default | 64 | 315.3 µs | 304.0 µs | 1.04× | 12.8 | 12.4 | 109.1% | 1.7% | exact |
| `b32-decode-repeated-4096` | `b32decode` | repeated | 4 KiB | default | 64 | 423.5 µs | 304.3 µs | 1.39× | 12.8 | 9.2 | 101.9% | 1.5% | exact |
| `b32-decode-sequential-4096` | `b32decode` | sequential | 4 KiB | default | 64 | 424.6 µs | 303.0 µs | 1.40× | 12.9 | 9.2 | 98.3% | 1.3% | exact |
| `b32-decode-text-4096` | `b32decode` | text | 4 KiB | default | 64 | 425.4 µs | 303.2 µs | 1.40× | 12.9 | 9.2 | 98.1% | 1.6% | exact |
| `b32-decode-casefold-4096` | `b32decode` | random | 4 KiB | casefold | 64 | 440.5 µs | 304.3 µs | 1.45× | 12.8 | 8.9 | 94.7% | 1.8% | exact |
| `b32-decode-map01-4096` | `b32decode` | random | 4 KiB | map01=L | 64 | 441.7 µs | 310.9 µs | 1.42× | 12.6 | 8.8 | 94.7% | 3.0% | exact |
| `b32-decode-map01-casefold-4096` | `b32decode` | random | 4 KiB | casefold, map01=l | 64 | 437.1 µs | 309.9 µs | 1.41× | 12.6 | 8.9 | 97.3% | 1.9% | exact |

### `base32hex`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b32hex-encode-random-16` | `b32hexencode` | random | 16 B | default | 4096 | 2.2 µs | 193 ns | 11.23× | 79.0 | 7.0 | 45.6% | 1.7% | exact |
| `b32hex-encode-random-256` | `b32hexencode` | random | 256 B | default | 512 | 17.7 µs | 2.5 µs | 7.08× | 97.5 | 13.8 | 65.9% | 1.9% | exact |
| `b32hex-encode-random-4096` | `b32hexencode` | random | 4 KiB | default | 64 | 263.1 µs | 39.6 µs | 6.64× | 98.6 | 14.8 | 70.5% | 1.2% | exact |
| `b32hex-encode-random-65536` | `b32hexencode` | random | 64 KiB | default | 4 | 4.18 ms | 633.4 µs | 6.61× | 98.7 | 14.9 | 71.8% | 0.8% | exact |
| `b32hex-encode-random-1048576` | `b32hexencode` | random | 1 MiB | default | 1 | 64.53 ms | 10.21 ms | 6.32× | 98.0 | 15.5 | 76.7% | 2.1% | exact |
| `b32hex-encode-random-8388608` | `b32hexencode` | random | 8 MiB | default | 1 | 530.22 ms | 82.23 ms | 6.45× | 97.3 | 15.1 | 71.6% | 0.8% | exact |
| `b32hex-decode-random-16` | `b32hexdecode` | random | 16 B | default | 4096 | 2.9 µs | 1.3 µs | 2.31× | 12.0 | 5.2 | 67.7% | 0.9% | exact |
| `b32hex-decode-random-256` | `b32hexdecode` | random | 256 B | default | 512 | 27.3 µs | 18.9 µs | 1.44× | 12.9 | 9.0 | 88.2% | 1.8% | exact |
| `b32hex-decode-random-4096` | `b32hexdecode` | random | 4 KiB | default | 64 | 429.5 µs | 300.9 µs | 1.43× | 13.0 | 9.1 | 91.9% | 1.1% | exact |
| `b32hex-decode-random-65536` | `b32hexdecode` | random | 64 KiB | default | 4 | 6.78 ms | 4.84 ms | 1.40× | 12.9 | 9.2 | 97.8% | 2.1% | exact |
| `b32hex-decode-random-1048576` | `b32hexdecode` | random | 1 MiB | default | 1 | 106.88 ms | 77.25 ms | 1.38× | 12.9 | 9.4 | 100.0% | 3.2% | exact |
| `b32hex-decode-random-8388608` | `b32hexdecode` | random | 8 MiB | default | 1 | 833.21 ms | 616.23 ms | 1.35× | 13.0 | 9.6 | 101.5% | 1.0% | exact |
| `b32hex-encode-zeros-4096` | `b32hexencode` | zeros | 4 KiB | default | 64 | 211.0 µs | 39.7 µs | 5.32× | 98.5 | 18.5 | 72.6% | 4.0% | exact |
| `b32hex-encode-repeated-4096` | `b32hexencode` | repeated | 4 KiB | default | 64 | 270.3 µs | 40.1 µs | 6.74× | 97.3 | 14.5 | 65.9% | 2.9% | exact |
| `b32hex-encode-sequential-4096` | `b32hexencode` | sequential | 4 KiB | default | 64 | 266.4 µs | 40.1 µs | 6.64× | 97.4 | 14.7 | 72.9% | 3.3% | exact |
| `b32hex-encode-text-4096` | `b32hexencode` | text | 4 KiB | default | 64 | 267.4 µs | 40.7 µs | 6.57× | 95.9 | 14.6 | 72.2% | 3.2% | exact |
| `b32hex-decode-zeros-4096` | `b32hexdecode` | zeros | 4 KiB | default | 64 | 315.1 µs | 302.4 µs | 1.04× | 12.9 | 12.4 | 105.6% | 2.1% | exact |
| `b32hex-decode-repeated-4096` | `b32hexdecode` | repeated | 4 KiB | default | 64 | 423.3 µs | 307.7 µs | 1.38× | 12.7 | 9.2 | 96.6% | 2.3% | exact |
| `b32hex-decode-sequential-4096` | `b32hexdecode` | sequential | 4 KiB | default | 64 | 426.3 µs | 304.0 µs | 1.40× | 12.9 | 9.2 | 96.3% | 1.4% | exact |
| `b32hex-decode-text-4096` | `b32hexdecode` | text | 4 KiB | default | 64 | 425.2 µs | 303.0 µs | 1.40× | 12.9 | 9.2 | 95.0% | 1.4% | exact |
| `b32hex-decode-casefold-4096` | `b32hexdecode` | random | 4 KiB | casefold | 64 | 440.4 µs | 303.8 µs | 1.45× | 12.9 | 8.9 | 91.8% | 2.0% | exact |

### `base64`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b64-encode-random-16` | `b64encode` | random | 16 B | default | 4096 | 411 ns | 74 ns | 5.57× | 206.7 | 37.1 | 2.0% | 2.2% | exact |
| `b64-encode-random-256` | `b64encode` | random | 256 B | default | 512 | 715 ns | 708 ns | 1.01× | 345.0 | 341.7 | 1.5% | 8.8% | exact |
| `b64-encode-random-4096` | `b64encode` | random | 4 KiB | default | 64 | 3.2 µs | 10.9 µs | 0.29× | 357.4 | 1216.1 | 0.8% | 9.4% | exact |
| `b64-encode-random-65536` | `b64encode` | random | 64 KiB | default | 4 | 43.7 µs | 173.9 µs | 0.25× | 359.4 | 1430.0 | 1.5% | 10.1% | exact |
| `b64-encode-random-1048576` | `b64encode` | random | 1 MiB | default | 1 | 691.3 µs | 2.81 ms | 0.25× | 355.8 | 1446.5 | 0.6% | 10.5% | exact |
| `b64-encode-random-8388608` | `b64encode` | random | 8 MiB | default | 1 | 10.19 ms | 22.53 ms | 0.45× | 355.1 | 785.2 | 45.3% | 10.6% | exact |
| `b64-decode-random-16` | `b64decode` | random | 16 B | default | 4096 | 551 ns | 279 ns | 1.97× | 54.6 | 27.7 | 3.4% | 8.9% | exact |
| `b64-decode-random-256` | `b64decode` | random | 256 B | default | 512 | 1.3 µs | 3.9 µs | 0.33× | 63.1 | 193.0 | 7.5% | 11.7% | exact |
| `b64-decode-random-4096` | `b64decode` | random | 4 KiB | default | 64 | 6.8 µs | 61.3 µs | 0.11× | 63.8 | 570.4 | 5.6% | 12.5% | exact |
| `b64-decode-random-65536` | `b64decode` | random | 64 KiB | default | 4 | 99.0 µs | 982.0 µs | 0.10× | 63.6 | 631.0 | 13.6% | 11.7% | exact |
| `b64-decode-random-1048576` | `b64decode` | random | 1 MiB | default | 1 | 1.59 ms | 15.64 ms | 0.10× | 63.9 | 629.6 | 5.4% | 12.1% | exact |
| `b64-decode-random-8388608` | `b64decode` | random | 8 MiB | default | 1 | 13.29 ms | 125.49 ms | 0.11× | 63.7 | 601.8 | 64.1% | 12.1% | exact |
| `standard-b64-encode-random-16` | `standard_b64encode` | random | 16 B | default | 4096 | 425 ns | 73 ns | 5.79× | 208.1 | 35.9 | 2.1% | 1.9% | exact |
| `standard-b64-encode-random-256` | `standard_b64encode` | random | 256 B | default | 512 | 717 ns | 710 ns | 1.01× | 343.9 | 340.6 | 1.3% | 8.2% | exact |
| `standard-b64-encode-random-4096` | `standard_b64encode` | random | 4 KiB | default | 64 | 3.2 µs | 10.9 µs | 0.29× | 358.4 | 1219.8 | 0.5% | 9.2% | exact |
| `standard-b64-encode-random-65536` | `standard_b64encode` | random | 64 KiB | default | 4 | 43.6 µs | 173.5 µs | 0.25× | 360.3 | 1435.1 | 0.6% | 10.3% | exact |
| `standard-b64-encode-random-1048576` | `standard_b64encode` | random | 1 MiB | default | 1 | 691.4 µs | 2.80 ms | 0.25× | 357.6 | 1446.3 | 1.1% | 10.2% | exact |
| `standard-b64-encode-random-8388608` | `standard_b64encode` | random | 8 MiB | default | 1 | 7.82 ms | 22.41 ms | 0.35× | 356.9 | 1023.0 | 53.9% | 10.3% | exact |
| `standard-b64-decode-random-16` | `standard_b64decode` | random | 16 B | default | 4096 | 518 ns | 281 ns | 1.85× | 54.4 | 29.4 | 5.8% | 9.2% | exact |
| `standard-b64-decode-random-256` | `standard_b64decode` | random | 256 B | default | 512 | 886 ns | 3.9 µs | 0.23× | 62.9 | 275.4 | 5.1% | 12.0% | exact |
| `standard-b64-decode-random-4096` | `standard_b64decode` | random | 4 KiB | default | 64 | 6.7 µs | 61.2 µs | 0.11× | 63.9 | 579.5 | 4.3% | 11.7% | exact |
| `standard-b64-decode-random-65536` | `standard_b64decode` | random | 64 KiB | default | 4 | 98.7 µs | 978.7 µs | 0.10× | 63.9 | 633.4 | 10.0% | 11.5% | exact |
| `standard-b64-decode-random-1048576` | `standard_b64decode` | random | 1 MiB | default | 1 | 1.58 ms | 15.70 ms | 0.10× | 63.7 | 632.7 | 10.5% | 12.0% | exact |
| `standard-b64-decode-random-8388608` | `standard_b64decode` | random | 8 MiB | default | 1 | 13.64 ms | 125.69 ms | 0.11× | 63.7 | 586.7 | 63.6% | 11.8% | exact |
| `urlsafe-b64-encode-random-16` | `urlsafe_b64encode` | random | 16 B | default | 4096 | 499 ns | 75 ns | 6.67× | 204.1 | 30.6 | 2.0% | 1.4% | exact |
| `urlsafe-b64-encode-random-256` | `urlsafe_b64encode` | random | 256 B | default | 512 | 923 ns | 722 ns | 1.28× | 338.3 | 264.5 | 1.2% | 4.8% | exact |
| `urlsafe-b64-encode-random-4096` | `urlsafe_b64encode` | random | 4 KiB | default | 64 | 5.8 µs | 11.2 µs | 0.52× | 350.1 | 676.3 | 1.1% | 4.1% | exact |
| `urlsafe-b64-encode-random-65536` | `urlsafe_b64encode` | random | 64 KiB | default | 4 | 83.3 µs | 178.4 µs | 0.47× | 350.4 | 750.6 | 0.8% | 4.8% | exact |
| `urlsafe-b64-encode-random-1048576` | `urlsafe_b64encode` | random | 1 MiB | default | 1 | 1.32 ms | 2.87 ms | 0.46× | 348.7 | 755.2 | 0.6% | 4.1% | exact |
| `urlsafe-b64-encode-random-8388608` | `urlsafe_b64encode` | random | 8 MiB | default | 1 | 10.68 ms | 23.00 ms | 0.46× | 347.8 | 749.4 | 40.6% | 4.1% | exact |
| `urlsafe-b64-decode-random-16` | `urlsafe_b64decode` | random | 16 B | default | 4096 | 665 ns | 280 ns | 2.38× | 54.5 | 22.9 | 6.8% | 9.1% | exact |
| `urlsafe-b64-decode-random-256` | `urlsafe_b64decode` | random | 256 B | default | 512 | 1.2 µs | 3.9 µs | 0.31× | 62.8 | 201.8 | 8.6% | 11.9% | exact |
| `urlsafe-b64-decode-random-4096` | `urlsafe_b64decode` | random | 4 KiB | default | 64 | 9.5 µs | 61.3 µs | 0.16× | 63.8 | 411.2 | 2.1% | 12.2% | exact |
| `urlsafe-b64-decode-random-65536` | `urlsafe_b64decode` | random | 64 KiB | default | 4 | 134.8 µs | 978.6 µs | 0.14× | 63.9 | 463.7 | 3.6% | 11.5% | exact |
| `urlsafe-b64-decode-random-1048576` | `urlsafe_b64decode` | random | 1 MiB | default | 1 | 2.27 ms | 15.68 ms | 0.14× | 63.8 | 440.7 | 4.2% | 12.0% | exact |
| `urlsafe-b64-decode-random-8388608` | `urlsafe_b64decode` | random | 8 MiB | default | 1 | 18.58 ms | 125.68 ms | 0.15× | 63.7 | 430.6 | 47.7% | 11.7% | exact |
| `b64-encode-zeros-4096` | `b64encode` | zeros | 4 KiB | default | 64 | 3.2 µs | 10.8 µs | 0.30× | 362.0 | 1207.2 | 0.3% | 2.7% | exact |
| `b64-encode-repeated-4096` | `b64encode` | repeated | 4 KiB | default | 64 | 3.2 µs | 10.8 µs | 0.30× | 360.5 | 1210.1 | 0.6% | 17.3% | exact |
| `b64-encode-sequential-4096` | `b64encode` | sequential | 4 KiB | default | 64 | 3.2 µs | 10.8 µs | 0.30× | 360.7 | 1208.0 | 0.8% | 9.6% | exact |
| `b64-encode-text-4096` | `b64encode` | text | 4 KiB | default | 64 | 3.2 µs | 10.8 µs | 0.30× | 360.2 | 1206.6 | 1.9% | 4.7% | exact |
| `b64-decode-zeros-4096` | `b64decode` | zeros | 4 KiB | default | 64 | 7.0 µs | 61.7 µs | 0.11× | 63.3 | 559.3 | 9.0% | 12.8% | exact |
| `b64-decode-repeated-4096` | `b64decode` | repeated | 4 KiB | default | 64 | 6.9 µs | 61.8 µs | 0.11× | 63.2 | 568.0 | 5.2% | 13.2% | exact |
| `b64-decode-sequential-4096` | `b64decode` | sequential | 4 KiB | default | 64 | 6.9 µs | 61.6 µs | 0.11× | 63.5 | 562.4 | 15.5% | 12.8% | exact |
| `b64-decode-text-4096` | `b64decode` | text | 4 KiB | default | 64 | 6.8 µs | 61.6 µs | 0.11× | 63.4 | 573.1 | 2.8% | 12.5% | exact |
| `standard-b64-encode-zeros-4096` | `standard_b64encode` | zeros | 4 KiB | default | 64 | 3.2 µs | 10.9 µs | 0.30× | 358.2 | 1209.7 | 2.0% | 3.0% | exact |
| `standard-b64-encode-repeated-4096` | `standard_b64encode` | repeated | 4 KiB | default | 64 | 3.2 µs | 10.8 µs | 0.30× | 360.3 | 1210.6 | 0.2% | 17.8% | exact |
| `standard-b64-encode-sequential-4096` | `standard_b64encode` | sequential | 4 KiB | default | 64 | 3.2 µs | 10.9 µs | 0.30× | 359.5 | 1210.6 | 0.3% | 9.6% | exact |
| `standard-b64-encode-text-4096` | `standard_b64encode` | text | 4 KiB | default | 64 | 3.2 µs | 10.8 µs | 0.30× | 360.3 | 1212.5 | 0.5% | 5.1% | exact |
| `standard-b64-decode-zeros-4096` | `standard_b64decode` | zeros | 4 KiB | default | 64 | 6.8 µs | 61.3 µs | 0.11× | 63.7 | 576.7 | 1.9% | 12.2% | exact |
| `standard-b64-decode-repeated-4096` | `standard_b64decode` | repeated | 4 KiB | default | 64 | 6.7 µs | 61.3 µs | 0.11× | 63.7 | 580.6 | 2.1% | 12.0% | exact |
| `standard-b64-decode-sequential-4096` | `standard_b64decode` | sequential | 4 KiB | default | 64 | 6.7 µs | 61.4 µs | 0.11× | 63.6 | 586.3 | 4.9% | 11.8% | exact |
| `standard-b64-decode-text-4096` | `standard_b64decode` | text | 4 KiB | default | 64 | 6.7 µs | 61.5 µs | 0.11× | 63.5 | 581.4 | 1.8% | 12.4% | exact |
| `urlsafe-b64-encode-zeros-4096` | `urlsafe_b64encode` | zeros | 4 KiB | default | 64 | 5.8 µs | 10.8 µs | 0.54× | 361.7 | 673.9 | 0.9% | 3.3% | exact |
| `urlsafe-b64-encode-repeated-4096` | `urlsafe_b64encode` | repeated | 4 KiB | default | 64 | 5.8 µs | 10.1 µs | 0.58× | 388.3 | 672.3 | 1.4% | 8.8% | exact |
| `urlsafe-b64-encode-sequential-4096` | `urlsafe_b64encode` | sequential | 4 KiB | default | 64 | 5.8 µs | 10.8 µs | 0.54× | 361.2 | 671.9 | 1.2% | 5.3% | exact |
| `urlsafe-b64-encode-text-4096` | `urlsafe_b64encode` | text | 4 KiB | default | 64 | 5.8 µs | 10.9 µs | 0.53× | 359.1 | 674.0 | 1.2% | 4.3% | exact |
| `urlsafe-b64-decode-zeros-4096` | `urlsafe_b64decode` | zeros | 4 KiB | default | 64 | 9.5 µs | 61.7 µs | 0.15× | 63.3 | 412.9 | 1.4% | 12.5% | exact |
| `urlsafe-b64-decode-repeated-4096` | `urlsafe_b64decode` | repeated | 4 KiB | default | 64 | 9.5 µs | 61.4 µs | 0.15× | 63.6 | 413.1 | 2.8% | 12.8% | exact |
| `urlsafe-b64-decode-sequential-4096` | `urlsafe_b64decode` | sequential | 4 KiB | default | 64 | 9.4 µs | 61.5 µs | 0.15× | 63.6 | 416.5 | 2.4% | 11.9% | exact |
| `urlsafe-b64-decode-text-4096` | `urlsafe_b64decode` | text | 4 KiB | default | 64 | 9.4 µs | 61.2 µs | 0.15× | 63.9 | 414.6 | 1.3% | 12.1% | exact |
| `b64-decode-strict-4096` | `b64decode` | random | 4 KiB | validate | 64 | 6.8 µs | 61.8 µs | 0.11× | 63.2 | 570.7 | 4.4% | 13.7% | exact |
| `b64-decode-whitespace-4096` | `b64decode` | random | 4 KiB | default | 64 | 7.4 µs | 63.1 µs | 0.12× | 61.9 | 529.8 | 3.0% | 13.9% | exact |
| `b64-encode-altchars-4096` | `b64encode` | random | 4 KiB | altchars=*$ | 64 | 6.0 µs | 11.0 µs | 0.54× | 353.6 | 653.0 | 1.3% | 3.7% | exact |
| `b64-decode-altchars-4096` | `b64decode` | random | 4 KiB | altchars=*$ | 64 | 9.7 µs | 61.0 µs | 0.16× | 64.0 | 404.5 | 3.1% | 13.2% | exact |

### `multiline`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `encodebytes-random-16` | `encodebytes` | random | 16 B | default | 4096 | 814 ns | 107 ns | 7.64× | 143.2 | 18.7 | 9.0% | 1.1% | exact |
| `encodebytes-random-256` | `encodebytes` | random | 256 B | default | 512 | 1.5 µs | 956 ns | 1.57× | 255.4 | 162.7 | 4.4% | 4.6% | exact |
| `encodebytes-random-4096` | `encodebytes` | random | 4 KiB | default | 64 | 12.0 µs | 14.7 µs | 0.82× | 266.6 | 326.2 | 1.9% | 4.6% | exact |
| `encodebytes-random-65536` | `encodebytes` | random | 64 KiB | default | 4 | 175.8 µs | 234.9 µs | 0.75× | 266.1 | 355.5 | 2.4% | 6.0% | exact |
| `encodebytes-random-1048576` | `encodebytes` | random | 1 MiB | default | 1 | 3.28 ms | 3.78 ms | 0.87× | 264.7 | 305.3 | 2.5% | 5.4% | exact |
| `encodebytes-random-8388608` | `encodebytes` | random | 8 MiB | default | 1 | 34.95 ms | 30.37 ms | 1.15× | 263.4 | 228.9 | 8.5% | 4.0% | exact |
| `decodebytes-random-16` | `decodebytes` | random | 16 B | default | 4096 | 640 ns | 282 ns | 2.27× | 54.1 | 23.8 | 6.1% | 7.7% | exact |
| `decodebytes-random-256` | `decodebytes` | random | 256 B | default | 512 | 1.1 µs | 3.9 µs | 0.27× | 62.2 | 232.1 | 2.4% | 10.8% | exact |
| `decodebytes-random-4096` | `decodebytes` | random | 4 KiB | default | 64 | 7.4 µs | 62.2 µs | 0.12× | 62.8 | 530.8 | 5.3% | 12.5% | exact |
| `decodebytes-random-65536` | `decodebytes` | random | 64 KiB | default | 4 | 107.3 µs | 992.5 µs | 0.11× | 63.0 | 582.7 | 8.5% | 12.3% | exact |
| `decodebytes-random-1048576` | `decodebytes` | random | 1 MiB | default | 1 | 1.69 ms | 15.89 ms | 0.11× | 62.9 | 592.0 | 4.3% | 11.9% | exact |
| `decodebytes-random-8388608` | `decodebytes` | random | 8 MiB | default | 1 | 16.21 ms | 127.16 ms | 0.13× | 62.9 | 493.6 | 15.6% | 12.0% | exact |
| `encodebytes-zeros-4096` | `encodebytes` | zeros | 4 KiB | default | 64 | 12.1 µs | 14.6 µs | 0.83× | 268.5 | 323.6 | 1.4% | 2.3% | exact |
| `encodebytes-repeated-4096` | `encodebytes` | repeated | 4 KiB | default | 64 | 12.1 µs | 14.7 µs | 0.82× | 264.9 | 323.7 | 1.3% | 10.7% | exact |
| `encodebytes-sequential-4096` | `encodebytes` | sequential | 4 KiB | default | 64 | 12.1 µs | 14.7 µs | 0.82× | 266.3 | 323.2 | 1.5% | 6.3% | exact |
| `encodebytes-text-4096` | `encodebytes` | text | 4 KiB | default | 64 | 12.1 µs | 14.7 µs | 0.83× | 266.5 | 321.9 | 1.7% | 3.4% | exact |
| `decodebytes-zeros-4096` | `decodebytes` | zeros | 4 KiB | default | 64 | 7.0 µs | 62.8 µs | 0.11× | 62.2 | 554.7 | 7.7% | 13.2% | exact |
| `decodebytes-repeated-4096` | `decodebytes` | repeated | 4 KiB | default | 64 | 7.0 µs | 62.7 µs | 0.11× | 62.3 | 554.9 | 8.0% | 14.1% | exact |
| `decodebytes-sequential-4096` | `decodebytes` | sequential | 4 KiB | default | 64 | 7.1 µs | 62.5 µs | 0.11× | 62.5 | 553.0 | 3.2% | 13.6% | exact |
| `decodebytes-text-4096` | `decodebytes` | text | 4 KiB | default | 64 | 7.1 µs | 62.6 µs | 0.11× | 62.4 | 551.4 | 5.4% | 14.5% | exact |

### `base85`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `b85-encode-random-16` | `b85encode` | random | 16 B | default | 4096 | 1.7 µs | 108 ns | 15.89× | 141.6 | 8.9 | 29.9% | 14.5% | exact |
| `b85-encode-random-256` | `b85encode` | random | 256 B | default | 512 | 12.1 µs | 1.3 µs | 9.42× | 190.3 | 20.2 | 63.8% | 12.6% | exact |
| `b85-encode-random-4096` | `b85encode` | random | 4 KiB | default | 64 | 194.9 µs | 19.9 µs | 9.79× | 196.3 | 20.0 | 64.7% | 13.7% | exact |
| `b85-encode-random-65536` | `b85encode` | random | 64 KiB | default | 4 | 3.67 ms | 318.1 µs | 11.55× | 196.5 | 17.0 | 56.9% | 13.4% | exact |
| `b85-encode-random-1048576` | `b85encode` | random | 1 MiB | default | 1 | 65.55 ms | 5.03 ms | 13.04× | 198.9 | 15.3 | 46.7% | 13.2% | exact |
| `b85-encode-random-8388608` | `b85encode` | random | 8 MiB | default | 1 | 579.81 ms | 40.77 ms | 14.22× | 196.2 | 13.8 | 42.6% | 13.4% | exact |
| `b85-decode-random-16` | `b85decode` | random | 16 B | default | 4096 | 2.1 µs | 270 ns | 7.71× | 56.5 | 7.3 | 1.2% | 4.0% | exact |
| `b85-decode-random-256` | `b85decode` | random | 256 B | default | 512 | 19.6 µs | 4.0 µs | 4.94× | 61.6 | 12.5 | 1.4% | 3.9% | exact |
| `b85-decode-random-4096` | `b85decode` | random | 4 KiB | default | 64 | 302.4 µs | 63.0 µs | 4.80× | 62.0 | 12.9 | 2.0% | 3.6% | exact |
| `b85-decode-random-65536` | `b85decode` | random | 64 KiB | default | 4 | 4.89 ms | 1.01 ms | 4.86× | 62.1 | 12.8 | 1.7% | 3.9% | exact |
| `b85-decode-random-1048576` | `b85decode` | random | 1 MiB | default | 1 | 85.95 ms | 16.09 ms | 5.34× | 62.1 | 11.6 | 1.6% | 2.3% | exact |
| `b85-decode-random-8388608` | `b85decode` | random | 8 MiB | default | 1 | 753.77 ms | 129.50 ms | 5.82× | 61.8 | 10.6 | 1.3% | 4.2% | exact |
| `b85-encode-zeros-4096` | `b85encode` | zeros | 4 KiB | default | 64 | 126.9 µs | 15.8 µs | 8.01× | 246.5 | 30.8 | 96.9% | 24.2% | exact |
| `b85-encode-repeated-4096` | `b85encode` | repeated | 4 KiB | default | 64 | 178.9 µs | 19.7 µs | 9.06× | 197.9 | 21.8 | 62.0% | 13.6% | exact |
| `b85-encode-sequential-4096` | `b85encode` | sequential | 4 KiB | default | 64 | 179.1 µs | 20.0 µs | 8.97× | 195.7 | 21.8 | 69.5% | 16.1% | exact |
| `b85-encode-text-4096` | `b85encode` | text | 4 KiB | default | 64 | 184.1 µs | 19.3 µs | 9.55× | 202.6 | 21.2 | 63.4% | 16.5% | exact |
| `b85-decode-zeros-4096` | `b85decode` | zeros | 4 KiB | default | 64 | 253.7 µs | 63.5 µs | 4.00× | 61.5 | 15.4 | 0.9% | 6.7% | exact |
| `b85-decode-repeated-4096` | `b85decode` | repeated | 4 KiB | default | 64 | 314.6 µs | 63.4 µs | 4.96× | 61.6 | 12.4 | 1.8% | 9.5% | exact |
| `b85-decode-sequential-4096` | `b85decode` | sequential | 4 KiB | default | 64 | 314.0 µs | 63.9 µs | 4.91× | 61.1 | 12.4 | 1.9% | 6.4% | exact |
| `b85-decode-text-4096` | `b85decode` | text | 4 KiB | default | 64 | 316.0 µs | 63.8 µs | 4.95× | 61.2 | 12.4 | 1.7% | 5.9% | exact |
| `b85-encode-pad-4096` | `b85encode` | random | 4 KiB | pad | 64 | 191.5 µs | 19.7 µs | 9.73× | 198.6 | 20.4 | 65.7% | 14.1% | exact |

### `ascii85`

| Workload | Operation | Pattern | Size | Options | Reps | CPython | Mojo | Speedup | Mojo MiB/s | CPython MiB/s | CPython IQR/med | Mojo IQR/med | Status |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `a85-encode-random-16` | `a85encode` | random | 16 B | default | 4096 | 1.8 µs | 77 ns | 24.15× | 199.4 | 8.3 | 31.4% | 4.9% | exact |
| `a85-encode-random-256` | `a85encode` | random | 256 B | default | 512 | 12.9 µs | 835 ns | 15.47× | 292.5 | 18.9 | 64.8% | 3.0% | exact |
| `a85-encode-random-4096` | `a85encode` | random | 4 KiB | default | 64 | 196.8 µs | 12.5 µs | 15.75× | 312.7 | 19.8 | 68.3% | 0.9% | exact |
| `a85-encode-random-65536` | `a85encode` | random | 64 KiB | default | 4 | 3.11 ms | 200.7 µs | 15.49× | 311.5 | 20.1 | 68.0% | 1.4% | exact |
| `a85-encode-random-1048576` | `a85encode` | random | 1 MiB | default | 1 | 65.29 ms | 3.22 ms | 20.30× | 310.9 | 15.3 | 53.2% | 1.1% | exact |
| `a85-encode-random-8388608` | `a85encode` | random | 8 MiB | default | 1 | 587.75 ms | 26.02 ms | 22.58× | 307.4 | 13.6 | 45.8% | 1.6% | exact |
| `a85-decode-random-16` | `a85decode` | random | 16 B | default | 4096 | 3.3 µs | 113 ns | 29.06× | 134.5 | 4.6 | 2.7% | 1.0% | exact |
| `a85-decode-random-256` | `a85decode` | random | 256 B | default | 512 | 33.7 µs | 959 ns | 35.14× | 254.5 | 7.2 | 1.6% | 2.5% | exact |
| `a85-decode-random-4096` | `a85decode` | random | 4 KiB | default | 64 | 507.1 µs | 14.1 µs | 35.91× | 276.6 | 7.7 | 3.1% | 3.2% | exact |
| `a85-decode-random-65536` | `a85decode` | random | 64 KiB | default | 4 | 8.04 ms | 225.3 µs | 35.69× | 277.4 | 7.8 | 1.5% | 0.2% | exact |
| `a85-decode-random-1048576` | `a85decode` | random | 1 MiB | default | 1 | 137.74 ms | 3.63 ms | 37.98× | 275.7 | 7.3 | 0.7% | 1.8% | exact |
| `a85-decode-random-8388608` | `a85decode` | random | 8 MiB | default | 1 | 1.16 s | 30.69 ms | 37.71× | 260.7 | 6.9 | 1.0% | 8.3% | exact |
| `a85-encode-zeros-4096` | `a85encode` | zeros | 4 KiB | default | 64 | 25.9 µs | 4.6 µs | 5.59× | 842.2 | 150.7 | 56.1% | 1.8% | exact |
| `a85-encode-repeated-4096` | `a85encode` | repeated | 4 KiB | default | 64 | 182.6 µs | 12.4 µs | 14.69× | 314.2 | 21.4 | 67.2% | 1.3% | exact |
| `a85-encode-sequential-4096` | `a85encode` | sequential | 4 KiB | default | 64 | 185.1 µs | 12.7 µs | 14.53× | 306.7 | 21.1 | 72.0% | 3.0% | exact |
| `a85-encode-text-4096` | `a85encode` | text | 4 KiB | default | 64 | 186.9 µs | 12.6 µs | 14.81× | 309.5 | 20.9 | 67.5% | 4.1% | exact |
| `a85-decode-zeros-4096` | `a85decode` | zeros | 4 KiB | default | 64 | 49.2 µs | 3.5 µs | 14.06× | 1116.2 | 79.4 | 2.3% | 8.0% | exact |
| `a85-decode-repeated-4096` | `a85decode` | repeated | 4 KiB | default | 64 | 509.7 µs | 14.1 µs | 36.12× | 276.8 | 7.7 | 1.6% | 0.5% | exact |
| `a85-decode-sequential-4096` | `a85decode` | sequential | 4 KiB | default | 64 | 507.1 µs | 14.2 µs | 35.75× | 275.4 | 7.7 | 1.0% | 0.8% | exact |
| `a85-decode-text-4096` | `a85decode` | text | 4 KiB | default | 64 | 508.5 µs | 14.2 µs | 35.88× | 275.6 | 7.7 | 0.9% | 0.4% | exact |
| `a85-encode-pad-4096` | `a85encode` | random | 4 KiB | pad | 64 | 197.3 µs | 12.5 µs | 15.75× | 311.9 | 19.8 | 68.6% | 1.7% | exact |
| `a85-encode-wrap76-4096` | `a85encode` | random | 4 KiB | wrapcol=76 | 64 | 206.0 µs | 16.3 µs | 12.65× | 240.0 | 19.0 | 65.9% | 1.9% | exact |
| `a85-encode-adobe-4096` | `a85encode` | random | 4 KiB | adobe | 64 | 197.0 µs | 14.9 µs | 13.25× | 262.8 | 19.8 | 68.8% | 1.8% | exact |
| `a85-encode-adobe-wrap76-4096` | `a85encode` | random | 4 KiB | adobe, wrapcol=76 | 64 | 203.1 µs | 16.3 µs | 12.48× | 240.0 | 19.2 | 67.1% | 1.7% | exact |
| `a85-encode-foldspaces-4096` | `a85encode` | spaces | 4 KiB | foldspaces | 64 | 43.9 µs | 4.9 µs | 9.05× | 805.4 | 89.0 | 46.4% | 0.8% | exact |
| `a85-decode-adobe-4096` | `a85decode` | random | 4 KiB | adobe | 64 | 504.1 µs | 14.5 µs | 34.78× | 269.5 | 7.7 | 1.2% | 3.6% | exact |
| `a85-decode-foldspaces-4096` | `a85decode` | spaces | 4 KiB | foldspaces | 64 | 57.3 µs | 3.8 µs | 15.19× | 1036.2 | 68.2 | 5.7% | 4.9% | exact |
| `a85-decode-adobe-foldspaces-4096` | `a85decode` | spaces | 4 KiB | adobe, foldspaces | 64 | 57.4 µs | 3.8 µs | 15.28× | 1040.1 | 68.1 | 5.2% | 4.9% | exact |
| `a85-decode-ignorechars-4096` | `a85decode` | random | 4 KiB | ignorechars=~ | 64 | 517.0 µs | 14.6 µs | 35.40× | 267.4 | 7.6 | 1.6% | 0.3% | exact |
| `a85-decode-whitespace-4096` | `a85decode` | random | 4 KiB | default | 64 | 524.5 µs | 14.9 µs | 35.32× | 263.0 | 7.4 | 1.3% | 0.7% | exact |

## Scaling analysis (random payloads, default options)

### `a85-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 3.3 µs | 113 ns | 29.06× | 4.6 | 134.5 | — | — |
| 256 B | 33.7 µs | 959 ns | 35.14× | 7.2 | 254.5 | 10.22× | 8.46× |
| 4 KiB | 507.1 µs | 14.1 µs | 35.91× | 7.7 | 276.6 | 15.04× | 14.72× |
| 64 KiB | 8.04 ms | 225.3 µs | 35.69× | 7.8 | 277.4 | 15.86× | 15.96× |
| 1 MiB | 137.74 ms | 3.63 ms | 37.98× | 7.3 | 275.7 | 17.12× | 16.10× |
| 8 MiB | 1.16 s | 30.69 ms | 37.71× | 6.9 | 260.7 | 8.40× | 8.46× |

### `a85-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 1.8 µs | 77 ns | 24.15× | 8.3 | 199.4 | — | — |
| 256 B | 12.9 µs | 835 ns | 15.47× | 18.9 | 292.5 | 6.99× | 10.90× |
| 4 KiB | 196.8 µs | 12.5 µs | 15.75× | 19.8 | 312.7 | 15.24× | 14.97× |
| 64 KiB | 3.11 ms | 200.7 µs | 15.49× | 20.1 | 311.5 | 15.79× | 16.06× |
| 1 MiB | 65.29 ms | 3.22 ms | 20.30× | 15.3 | 310.9 | 21.00× | 16.03× |
| 8 MiB | 587.75 ms | 26.02 ms | 22.58× | 13.6 | 307.4 | 9.00× | 8.09× |

### `b16-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 849 ns | 431 ns | 1.97× | 18.0 | 35.4 | — | — |
| 256 B | 3.0 µs | 6.6 µs | 0.45× | 81.9 | 37.2 | 3.51× | 15.24× |
| 4 KiB | 47.3 µs | 119.4 µs | 0.40× | 82.6 | 32.7 | 15.87× | 18.18× |
| 64 KiB | 808.2 µs | 1.68 ms | 0.48× | 77.3 | 37.2 | 17.08× | 14.07× |
| 1 MiB | 12.90 ms | 26.90 ms | 0.48× | 77.5 | 37.2 | 15.96× | 16.02× |
| 8 MiB | 104.50 ms | 213.60 ms | 0.49× | 76.6 | 37.5 | 8.10× | 7.94× |

### `b16-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 318 ns | 53 ns | 6.01× | 48.0 | 288.1 | — | — |
| 256 B | 674 ns | 509 ns | 1.32× | 362.4 | 479.6 | 2.12× | 9.61× |
| 4 KiB | 5.4 µs | 7.8 µs | 0.69× | 726.9 | 502.7 | 7.98× | 15.26× |
| 64 KiB | 80.2 µs | 124.5 µs | 0.64× | 779.8 | 501.9 | 14.92× | 16.02× |
| 1 MiB | 1.30 ms | 2.00 ms | 0.65× | 771.9 | 499.4 | 16.16× | 16.08× |
| 8 MiB | 17.28 ms | 16.03 ms | 1.08× | 462.9 | 499.2 | 13.34× | 8.00× |

### `b32-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 3.0 µs | 1.3 µs | 2.36× | 5.1 | 12.0 | — | — |
| 256 B | 27.6 µs | 19.0 µs | 1.45× | 8.9 | 12.8 | 9.23× | 15.02× |
| 4 KiB | 422.6 µs | 302.3 µs | 1.40× | 9.2 | 12.9 | 15.32× | 15.87× |
| 64 KiB | 6.76 ms | 4.83 ms | 1.40× | 9.3 | 12.9 | 15.99× | 15.97× |
| 1 MiB | 109.09 ms | 77.38 ms | 1.41× | 9.2 | 12.9 | 16.15× | 16.03× |
| 8 MiB | 837.79 ms | 617.18 ms | 1.36× | 9.5 | 13.0 | 7.68× | 7.98× |

### `b32-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.1 µs | 195 ns | 10.79× | 7.2 | 78.1 | — | — |
| 256 B | 17.3 µs | 2.5 µs | 6.82× | 14.1 | 96.1 | 8.22× | 13.01× |
| 4 KiB | 259.8 µs | 40.2 µs | 6.46× | 15.0 | 97.2 | 15.00× | 15.82× |
| 64 KiB | 4.07 ms | 632.7 µs | 6.43× | 15.4 | 98.8 | 15.67× | 15.74× |
| 1 MiB | 65.06 ms | 10.33 ms | 6.30× | 15.4 | 96.8 | 15.99× | 16.32× |
| 8 MiB | 538.30 ms | 82.61 ms | 6.52× | 14.9 | 96.8 | 8.27× | 8.00× |

### `b32hex-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.9 µs | 1.3 µs | 2.31× | 5.2 | 12.0 | — | — |
| 256 B | 27.3 µs | 18.9 µs | 1.44× | 9.0 | 12.9 | 9.27× | 14.84× |
| 4 KiB | 429.5 µs | 300.9 µs | 1.43× | 9.1 | 13.0 | 15.75× | 15.92× |
| 64 KiB | 6.78 ms | 4.84 ms | 1.40× | 9.2 | 12.9 | 15.78× | 16.10× |
| 1 MiB | 106.88 ms | 77.25 ms | 1.38× | 9.4 | 12.9 | 15.77× | 15.95× |
| 8 MiB | 833.21 ms | 616.23 ms | 1.35× | 9.6 | 13.0 | 7.80× | 7.98× |

### `b32hex-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.2 µs | 193 ns | 11.23× | 7.0 | 79.0 | — | — |
| 256 B | 17.7 µs | 2.5 µs | 7.08× | 13.8 | 97.5 | 8.19× | 12.98× |
| 4 KiB | 263.1 µs | 39.6 µs | 6.64× | 14.8 | 98.6 | 14.82× | 15.81× |
| 64 KiB | 4.18 ms | 633.4 µs | 6.61× | 14.9 | 98.7 | 15.91× | 15.99× |
| 1 MiB | 64.53 ms | 10.21 ms | 6.32× | 15.5 | 98.0 | 15.42× | 16.12× |
| 8 MiB | 530.22 ms | 82.23 ms | 6.45× | 15.1 | 97.3 | 8.22× | 8.06× |

### `b64-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 551 ns | 279 ns | 1.97× | 27.7 | 54.6 | — | — |
| 256 B | 1.3 µs | 3.9 µs | 0.33× | 193.0 | 63.1 | 2.30× | 13.86× |
| 4 KiB | 6.8 µs | 61.3 µs | 0.11× | 570.4 | 63.8 | 5.41× | 15.83× |
| 64 KiB | 99.0 µs | 982.0 µs | 0.10× | 631.0 | 63.6 | 14.46× | 16.03× |
| 1 MiB | 1.59 ms | 15.64 ms | 0.10× | 629.6 | 63.9 | 16.04× | 15.93× |
| 8 MiB | 13.29 ms | 125.49 ms | 0.11× | 601.8 | 63.7 | 8.37× | 8.02× |

### `b64-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 411 ns | 74 ns | 5.57× | 37.1 | 206.7 | — | — |
| 256 B | 715 ns | 708 ns | 1.01× | 341.7 | 345.0 | 1.74× | 9.59× |
| 4 KiB | 3.2 µs | 10.9 µs | 0.29× | 1216.1 | 357.4 | 4.50× | 15.44× |
| 64 KiB | 43.7 µs | 173.9 µs | 0.25× | 1430.0 | 359.4 | 13.61× | 15.91× |
| 1 MiB | 691.3 µs | 2.81 ms | 0.25× | 1446.5 | 355.8 | 15.82× | 16.16× |
| 8 MiB | 10.19 ms | 22.53 ms | 0.45× | 785.2 | 355.1 | 14.74× | 8.01× |

### `b85-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 2.1 µs | 270 ns | 7.71× | 7.3 | 56.5 | — | — |
| 256 B | 19.6 µs | 4.0 µs | 4.94× | 12.5 | 61.6 | 9.40× | 14.66× |
| 4 KiB | 302.4 µs | 63.0 µs | 4.80× | 12.9 | 62.0 | 15.44× | 15.89× |
| 64 KiB | 4.89 ms | 1.01 ms | 4.86× | 12.8 | 62.1 | 16.18× | 15.98× |
| 1 MiB | 85.95 ms | 16.09 ms | 5.34× | 11.6 | 62.1 | 17.56× | 16.00× |
| 8 MiB | 753.77 ms | 129.50 ms | 5.82× | 10.6 | 61.8 | 8.77× | 8.05× |

### `b85-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 1.7 µs | 108 ns | 15.89× | 8.9 | 141.6 | — | — |
| 256 B | 12.1 µs | 1.3 µs | 9.42× | 20.2 | 190.3 | 7.05× | 11.91× |
| 4 KiB | 194.9 µs | 19.9 µs | 9.79× | 20.0 | 196.3 | 16.13× | 15.51× |
| 64 KiB | 3.67 ms | 318.1 µs | 11.55× | 17.0 | 196.5 | 18.85× | 15.98× |
| 1 MiB | 65.55 ms | 5.03 ms | 13.04× | 15.3 | 198.9 | 17.84× | 15.81× |
| 8 MiB | 579.81 ms | 40.77 ms | 14.22× | 13.8 | 196.2 | 8.85× | 8.11× |

### `decodebytes`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 640 ns | 282 ns | 2.27× | 23.8 | 54.1 | — | — |
| 256 B | 1.1 µs | 3.9 µs | 0.27× | 232.1 | 62.2 | 1.64× | 13.91× |
| 4 KiB | 7.4 µs | 62.2 µs | 0.12× | 530.8 | 62.8 | 7.00× | 15.85× |
| 64 KiB | 107.3 µs | 992.5 µs | 0.11× | 582.7 | 63.0 | 14.58× | 15.96× |
| 1 MiB | 1.69 ms | 15.89 ms | 0.11× | 592.0 | 62.9 | 15.75× | 16.01× |
| 8 MiB | 16.21 ms | 127.16 ms | 0.13× | 493.6 | 62.9 | 9.59× | 8.00× |

### `encodebytes`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 814 ns | 107 ns | 7.64× | 18.7 | 143.2 | — | — |
| 256 B | 1.5 µs | 956 ns | 1.57× | 162.7 | 255.4 | 1.84× | 8.97× |
| 4 KiB | 12.0 µs | 14.7 µs | 0.82× | 326.2 | 266.6 | 7.98× | 15.33× |
| 64 KiB | 175.8 µs | 234.9 µs | 0.75× | 355.5 | 266.1 | 14.68× | 16.03× |
| 1 MiB | 3.28 ms | 3.78 ms | 0.87× | 305.3 | 264.7 | 18.63× | 16.09× |
| 8 MiB | 34.95 ms | 30.37 ms | 1.15× | 228.9 | 263.4 | 10.67× | 8.04× |

### `standard-b64-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 518 ns | 281 ns | 1.85× | 29.4 | 54.4 | — | — |
| 256 B | 886 ns | 3.9 µs | 0.23× | 275.4 | 62.9 | 1.71× | 13.83× |
| 4 KiB | 6.7 µs | 61.2 µs | 0.11× | 579.5 | 63.9 | 7.60× | 15.76× |
| 64 KiB | 98.7 µs | 978.7 µs | 0.10× | 633.4 | 63.9 | 14.64× | 16.00× |
| 1 MiB | 1.58 ms | 15.70 ms | 0.10× | 632.7 | 63.7 | 16.02× | 16.04× |
| 8 MiB | 13.64 ms | 125.69 ms | 0.11× | 586.7 | 63.7 | 8.63× | 8.01× |

### `standard-b64-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 425 ns | 73 ns | 5.79× | 35.9 | 208.1 | — | — |
| 256 B | 717 ns | 710 ns | 1.01× | 340.6 | 343.9 | 1.69× | 9.68× |
| 4 KiB | 3.2 µs | 10.9 µs | 0.29× | 1219.8 | 358.4 | 4.47× | 15.35× |
| 64 KiB | 43.6 µs | 173.5 µs | 0.25× | 1435.1 | 360.3 | 13.60× | 15.92× |
| 1 MiB | 691.4 µs | 2.80 ms | 0.25× | 1446.3 | 357.6 | 15.88× | 16.12× |
| 8 MiB | 7.82 ms | 22.41 ms | 0.35× | 1023.0 | 356.9 | 11.31× | 8.01× |

### `urlsafe-b64-decode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 665 ns | 280 ns | 2.38× | 22.9 | 54.5 | — | — |
| 256 B | 1.2 µs | 3.9 µs | 0.31× | 201.8 | 62.8 | 1.82× | 13.88× |
| 4 KiB | 9.5 µs | 61.3 µs | 0.16× | 411.2 | 63.8 | 7.85× | 15.77× |
| 64 KiB | 134.8 µs | 978.6 µs | 0.14× | 463.7 | 63.9 | 14.19× | 15.97× |
| 1 MiB | 2.27 ms | 15.68 ms | 0.14× | 440.7 | 63.8 | 16.84× | 16.02× |
| 8 MiB | 18.58 ms | 125.68 ms | 0.15× | 430.6 | 63.7 | 8.19× | 8.01× |

### `urlsafe-b64-encode`

| Payload | CPython | Mojo | Speedup | CPython MiB/s | Mojo MiB/s | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 499 ns | 75 ns | 6.67× | 30.6 | 204.1 | — | — |
| 256 B | 923 ns | 722 ns | 1.28× | 264.5 | 338.3 | 1.85× | 9.65× |
| 4 KiB | 5.8 µs | 11.2 µs | 0.52× | 676.3 | 350.1 | 6.26× | 15.46× |
| 64 KiB | 83.3 µs | 178.4 µs | 0.47× | 750.6 | 350.4 | 14.42× | 15.99× |
| 1 MiB | 1.32 ms | 2.87 ms | 0.46× | 755.2 | 348.7 | 15.90× | 16.08× |
| 8 MiB | 10.68 ms | 23.00 ms | 0.46× | 749.4 | 347.8 | 8.06× | 8.02× |

## Measurement stability

Per-run medians are computed from the samples collected in each independent driver run. Workloads whose per-run medians vary by more than 1.5× are listed.

| Workload | CPython run medians | Mojo run medians |
|---|---|---|
| `b32-encode-random-16` | 8.63 ms, 13.12 ms, 8.44 ms | 801.5 µs, 788.5 µs, 800.2 µs |
| `b32-encode-random-256` | 8.87 ms, 15.18 ms, 8.62 ms | 1.32 ms, 1.30 ms, 1.29 ms |
| `b32-encode-random-4096` | 16.63 ms, 29.11 ms, 16.21 ms | 2.55 ms, 2.59 ms, 2.56 ms |
| `b32-encode-random-65536` | 16.28 ms, 28.55 ms, 16.11 ms | 2.61 ms, 2.52 ms, 2.53 ms |
| `b32-encode-random-1048576` | 65.06 ms, 113.73 ms, 62.75 ms | 10.29 ms, 10.42 ms, 10.23 ms |
| `b32-encode-random-8388608` | 538.30 ms, 911.73 ms, 518.96 ms | 82.61 ms, 81.84 ms, 83.63 ms |
| `b32-decode-random-16` | 11.91 ms, 20.43 ms, 12.24 ms | 5.20 ms, 5.20 ms, 5.18 ms |
| `b32-decode-random-256` | 13.82 ms, 27.20 ms, 14.10 ms | 9.75 ms, 9.77 ms, 9.64 ms |
| `b32-decode-random-4096` | 26.78 ms, 53.81 ms, 27.02 ms | 19.58 ms, 19.35 ms, 19.25 ms |
| `b32-decode-random-65536` | 26.70 ms, 53.83 ms, 26.85 ms | 19.43 ms, 19.31 ms, 19.24 ms |
| `b32-decode-random-1048576` | 109.09 ms, 213.69 ms, 104.95 ms | 77.62 ms, 77.45 ms, 77.10 ms |
| `b32-decode-random-8388608` | 822.76 ms, 1.72 s, 829.96 ms | 614.59 ms, 617.54 ms, 614.81 ms |
| `b32hex-encode-random-256` | 9.09 ms, 14.93 ms, 8.87 ms | 1.27 ms, 1.29 ms, 1.28 ms |
| `b32hex-encode-random-4096` | 16.83 ms, 28.67 ms, 16.77 ms | 2.51 ms, 2.54 ms, 2.54 ms |
| `b32hex-encode-random-65536` | 16.74 ms, 28.56 ms, 16.50 ms | 2.55 ms, 2.53 ms, 2.53 ms |
| `b32hex-encode-random-1048576` | 64.53 ms, 113.89 ms, 64.31 ms | 10.20 ms, 10.31 ms, 10.21 ms |
| `b32hex-encode-random-8388608` | 515.01 ms, 908.64 ms, 525.33 ms | 81.45 ms, 82.45 ms, 82.30 ms |
| `b32hex-decode-random-16` | 12.05 ms, 20.03 ms, 11.80 ms | 5.19 ms, 5.28 ms, 5.22 ms |
| `b32hex-decode-random-256` | 13.88 ms, 26.32 ms, 13.95 ms | 9.54 ms, 9.74 ms, 9.68 ms |
| `b32hex-decode-random-4096` | 27.49 ms, 52.85 ms, 26.76 ms | 19.17 ms, 19.30 ms, 19.35 ms |
| `b32hex-decode-random-65536` | 27.11 ms, 53.09 ms, 26.27 ms | 19.56 ms, 19.01 ms, 19.37 ms |
| `b32hex-decode-random-1048576` | 105.54 ms, 214.25 ms, 106.88 ms | 79.24 ms, 75.48 ms, 77.25 ms |
| `b32hex-decode-random-8388608` | 832.50 ms, 1.68 s, 825.36 ms | 621.23 ms, 615.83 ms, 614.62 ms |
| `b85-encode-random-256` | 6.14 ms, 10.11 ms, 6.16 ms | 660.9 µs, 658.2 µs, 577.4 µs |
| `b85-encode-random-4096` | 12.47 ms, 20.12 ms, 11.96 ms | 1.28 ms, 1.29 ms, 1.11 ms |
| `b85-encode-random-65536` | 14.70 ms, 22.11 ms, 13.61 ms | 1.28 ms, 1.28 ms, 1.11 ms |
| `a85-encode-random-256` | 6.61 ms, 10.86 ms, 6.54 ms | 428.1 µs, 437.3 µs, 421.1 µs |
| `a85-encode-random-4096` | 12.58 ms, 21.15 ms, 12.53 ms | 806.8 µs, 799.3 µs, 797.6 µs |
| `a85-encode-random-65536` | 12.37 ms, 20.91 ms, 12.35 ms | 803.4 µs, 810.8 µs, 799.0 µs |
| `a85-encode-random-1048576` | 65.29 ms, 98.09 ms, 62.52 ms | 3.24 ms, 3.22 ms, 3.20 ms |
| `b32-encode-zeros-4096` | 13.37 ms, 23.91 ms, 13.03 ms | 2.53 ms, 2.59 ms, 2.57 ms |
| `b32-encode-repeated-4096` | 16.99 ms, 28.81 ms, 16.75 ms | 2.53 ms, 2.86 ms, 2.55 ms |
| `b32-encode-sequential-4096` | 17.20 ms, 29.40 ms, 17.09 ms | 2.54 ms, 2.60 ms, 2.60 ms |
| `b32-encode-text-4096` | 16.73 ms, 29.43 ms, 17.13 ms | 2.56 ms, 2.74 ms, 2.63 ms |
| `b32-decode-zeros-4096` | 19.11 ms, 41.40 ms, 20.18 ms | 19.71 ms, 19.52 ms, 19.32 ms |
| `b32-decode-repeated-4096` | 26.00 ms, 53.68 ms, 27.10 ms | 19.59 ms, 19.48 ms, 19.21 ms |
| `b32-decode-sequential-4096` | 26.12 ms, 52.96 ms, 27.18 ms | 19.48 ms, 19.39 ms, 19.17 ms |
| `b32-decode-text-4096` | 26.20 ms, 53.08 ms, 27.22 ms | 19.91 ms, 19.41 ms, 19.29 ms |
| `b32hex-encode-zeros-4096` | 13.50 ms, 23.22 ms, 13.31 ms | 2.54 ms, 2.61 ms, 2.50 ms |
| `b32hex-encode-repeated-4096` | 17.30 ms, 28.53 ms, 17.08 ms | 2.57 ms, 2.59 ms, 2.51 ms |
| `b32hex-encode-sequential-4096` | 16.75 ms, 29.27 ms, 17.05 ms | 2.57 ms, 2.64 ms, 2.54 ms |
| `b32hex-encode-text-4096` | 16.89 ms, 29.34 ms, 17.09 ms | 2.62 ms, 2.62 ms, 2.53 ms |
| `b32hex-decode-zeros-4096` | 19.76 ms, 41.21 ms, 20.16 ms | 19.66 ms, 19.35 ms, 19.16 ms |
| `b32hex-decode-repeated-4096` | 26.98 ms, 53.22 ms, 27.08 ms | 19.75 ms, 19.77 ms, 19.23 ms |
| `b32hex-decode-sequential-4096` | 27.27 ms, 53.54 ms, 27.23 ms | 19.47 ms, 19.59 ms, 19.28 ms |
| `b32hex-decode-text-4096` | 27.21 ms, 53.05 ms, 27.16 ms | 19.39 ms, 19.54 ms, 19.21 ms |
| `b85-encode-zeros-4096` | 8.12 ms, 15.97 ms, 8.08 ms | 1.05 ms, 1.01 ms, 798.9 µs |
| `b85-encode-repeated-4096` | 11.45 ms, 18.36 ms, 11.21 ms | 1.29 ms, 1.27 ms, 1.11 ms |
| `b85-encode-sequential-4096` | 11.42 ms, 19.33 ms, 11.34 ms | 1.46 ms, 1.29 ms, 1.11 ms |
| `b85-encode-text-4096` | 11.78 ms, 19.02 ms, 11.50 ms | 1.41 ms, 1.23 ms, 1.10 ms |
| `a85-encode-zeros-4096` | 1.66 ms, 2.62 ms, 1.66 ms | 303.1 µs, 296.7 µs, 292.5 µs |
| `a85-encode-repeated-4096` | 11.33 ms, 19.44 ms, 11.69 ms | 805.3 µs, 795.2 µs, 794.9 µs |
| `a85-encode-sequential-4096` | 11.67 ms, 20.25 ms, 11.85 ms | 815.6 µs, 819.1 µs, 797.9 µs |
| `a85-encode-text-4096` | 11.92 ms, 20.05 ms, 11.96 ms | 807.9 µs, 837.3 µs, 793.4 µs |
| `b32-decode-casefold-4096` | 27.29 ms, 54.07 ms, 28.19 ms | 19.60 ms, 19.48 ms, 19.20 ms |
| `b32-decode-map01-4096` | 27.36 ms, 54.25 ms, 28.27 ms | 20.24 ms, 19.90 ms, 19.53 ms |
| `b32-decode-map01-casefold-4096` | 26.89 ms, 54.16 ms, 27.97 ms | 20.07 ms, 19.83 ms, 19.62 ms |
| `b32hex-decode-casefold-4096` | 27.54 ms, 53.49 ms, 28.19 ms | 19.81 ms, 19.44 ms, 19.24 ms |
| `b85-encode-pad-4096` | 12.25 ms, 20.34 ms, 12.21 ms | 1.27 ms, 1.26 ms, 1.09 ms |
| `a85-encode-pad-4096` | 12.62 ms, 21.30 ms, 12.54 ms | 807.8 µs, 801.5 µs, 790.9 µs |
| `a85-encode-wrap76-4096` | 13.18 ms, 21.72 ms, 12.99 ms | 1.05 ms, 1.04 ms, 1.03 ms |
| `a85-encode-adobe-4096` | 12.48 ms, 21.28 ms, 12.60 ms | 958.3 µs, 951.2 µs, 941.1 µs |
| `a85-encode-adobe-wrap76-4096` | 13.00 ms, 21.67 ms, 12.87 ms | 1.05 ms, 1.04 ms, 1.03 ms |

All correctness statuses are `exact`: every workload's output bytes were compared exactly against CPython 3.12.3 before timing, and the timing guard checksums agreed between the Mojo and CPython drivers.
