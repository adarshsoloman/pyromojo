# Binascii benchmark tables

## Environment

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| Memory | 14.8 GiB total, 6.0 GiB available at start |
| OS | Linux-7.0.0-28-generic-x86_64-with-glibc2.39 |
| Kernel | 7.0.0-28-generic |
| Mojo | Mojo 1.2.0 (2016d0cd) |
| Mojo build | mojo build default settings, no extra flags |
| CPython | Python 3.12.3 |
| CPython path | /usr/bin/python3.12 |
| Driver Python | Python 3.13.14 |
| Pixi | unavailable in the benchmark shell; no solve/install performed |
| Workloads | 152 |
| Runs | 5 |
| Dataset SHA-256 | 070c8992e22d891eba347bef265a0077f0aa181341f340fc392df5f9e5a627f0 |
| Driver wall time | 31.2 s |
| Timestamp (UTC) | 2026-12-29T17:45:43.800863+00:00 |

## Family summary

| Family | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster | Similar (0.95–1.05×) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hex` | 45 | 0.33× | 0.20× | 1.41× | 5 | 40 | 0 |
| `base64` | 28 | 0.31× | 0.29× | 2.63× | 3 | 25 | 0 |
| `uu` | 13 | 3.20× | 0.73× | 4.31× | 8 | 5 | 0 |
| `quoted_printable` | 46 | 0.78× | 0.43× | 2.98× | 7 | 30 | 9 |
| `checksum` | 20 | 1.00× | 0.11× | 6.91× | 3 | 9 | 8 |

Speedup = CPython median ÷ Mojo median for the same workload; values above 1 mean Mojo is faster. Batch per-operation latency is reported; single-call latency is shown in the tables below.

## Scaling analysis (random payloads, default/variant options)

### `a2b_base64_perm`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 169 ns | 86 ns | 1.96× | 90.4 | 177.1 | 180 ns | 91 ns | 1.98× |
| 256 B | 436 ns | 979 ns | 0.45× | 560.1 | 249.3 | 451 ns | 982 ns | 0.46× |
| 4 KiB | 4.78 µs | 15.16 µs | 0.32× | 817.8 | 257.6 | 4.77 µs | 15.17 µs | 0.31× |
| 64 KiB | 73.67 µs | 243.34 µs | 0.30× | 848.4 | 256.8 | 73.21 µs | 242.36 µs | 0.30× |
| 1 MiB | 1.196 ms | 3.897 ms | 0.31× | 836.4 | 256.6 | 1.205 ms | 3.897 ms | 0.31× |

### `a2b_base64_strict`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 168 ns | 90 ns | 1.87× | 90.8 | 169.5 | 180 ns | 100 ns | 1.80× |
| 256 B | 435 ns | 1.04 µs | 0.42× | 560.9 | 235.2 | 461 ns | 1.04 µs | 0.44× |
| 4 KiB | 4.73 µs | 16.14 µs | 0.29× | 825.4 | 242.0 | 4.76 µs | 16.09 µs | 0.30× |
| 64 KiB | 74.36 µs | 257.87 µs | 0.29× | 840.5 | 242.4 | 72.40 µs | 256.44 µs | 0.28× |
| 1 MiB | 1.193 ms | 4.141 ms | 0.29× | 838.2 | 241.5 | 1.204 ms | 4.140 ms | 0.29× |

### `a2b_hex`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 74 ns | 57 ns | 1.30× | 206.5 | 267.5 | 81 ns | 70 ns | 1.16× |
| 256 B | 166 ns | 468 ns | 0.35× | 1470.4 | 521.3 | 170 ns | 471 ns | 0.36× |
| 4 KiB | 1.49 µs | 6.97 µs | 0.21× | 2618.7 | 560.5 | 1.49 µs | 6.92 µs | 0.22× |
| 64 KiB | 22.31 µs | 110.26 µs | 0.20× | 2800.9 | 566.8 | 22.20 µs | 110.26 µs | 0.20× |
| 1 MiB | 354.50 µs | 1.772 ms | 0.20× | 2820.9 | 564.3 | 355.21 µs | 1.771 ms | 0.20× |

### `a2b_qp`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 168 ns | 57 ns | 2.96× | 90.9 | 269.4 | 180 ns | 60 ns | 3.00× |
| 256 B | 276 ns | 354 ns | 0.78× | 884.9 | 689.5 | 281 ns | 361 ns | 0.78× |
| 4 KiB | 2.35 µs | 5.29 µs | 0.44× | 1663.6 | 739.1 | 2.35 µs | 5.28 µs | 0.44× |
| 64 KiB | 95.79 µs | 139.04 µs | 0.69× | 652.5 | 449.5 | 94.77 µs | 139.01 µs | 0.68× |
| 1 MiB | 1.714 ms | 2.322 ms | 0.74× | 583.5 | 430.6 | 1.727 ms | 2.329 ms | 0.74× |

### `a2b_qp_header`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 171 ns | 57 ns | 2.98× | 89.4 | 266.6 | 181 ns | 60 ns | 3.02× |
| 256 B | 336 ns | 358 ns | 0.94× | 727.1 | 682.3 | 341 ns | 361 ns | 0.94× |
| 4 KiB | 3.13 µs | 5.78 µs | 0.54× | 1247.8 | 675.9 | 3.11 µs | 5.78 µs | 0.54× |
| 64 KiB | 94.50 µs | 139.88 µs | 0.68× | 661.4 | 446.8 | 93.96 µs | 139.15 µs | 0.68× |
| 1 MiB | 1.708 ms | 2.319 ms | 0.74× | 585.6 | 431.3 | 1.694 ms | 2.319 ms | 0.73× |

### `a2b_uu`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26 B | 91 ns | 86 ns | 1.05× | 272.0 | 286.9 | 110 ns | 90 ns | 1.22× |
| 62 B | 138 ns | 190 ns | 0.73× | 427.3 | 311.6 | 160 ns | 200 ns | 0.80× |

### `b2a_base64`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 164 ns | 62 ns | 2.63× | 93.3 | 245.3 | 170 ns | 70 ns | 2.43× |
| 256 B | 426 ns | 580 ns | 0.73× | 573.0 | 421.0 | 431 ns | 581 ns | 0.74× |
| 4 KiB | 2.92 µs | 8.91 µs | 0.33× | 1339.2 | 438.4 | 2.92 µs | 8.84 µs | 0.33× |
| 64 KiB | 43.22 µs | 140.41 µs | 0.31× | 1446.1 | 445.1 | 43.26 µs | 139.50 µs | 0.31× |
| 1 MiB | 689.20 µs | 2.252 ms | 0.31× | 1451.0 | 444.1 | 689.32 µs | 2.248 ms | 0.31× |

### `b2a_hex`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 82 ns | 60 ns | 1.38× | 186.1 | 256.3 | 100 ns | 70 ns | 1.43× |
| 256 B | 268 ns | 563 ns | 0.48× | 910.2 | 433.3 | 271 ns | 581 ns | 0.47× |
| 4 KiB | 2.87 µs | 8.74 µs | 0.33× | 1362.7 | 447.2 | 2.88 µs | 8.71 µs | 0.33× |
| 64 KiB | 44.56 µs | 140.08 µs | 0.32× | 1402.6 | 446.2 | 44.31 µs | 139.88 µs | 0.32× |
| 1 MiB | 713.47 µs | 2.251 ms | 0.32× | 1401.6 | 444.2 | 714.13 µs | 2.253 ms | 0.32× |

### `b2a_hex_sep`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 95 ns | 67 ns | 1.41× | 160.6 | 227.2 | 110 ns | 80 ns | 1.38× |
| 256 B | 390 ns | 627 ns | 0.62× | 625.8 | 389.6 | 391 ns | 631 ns | 0.62× |
| 4 KiB | 4.73 µs | 9.51 µs | 0.50× | 825.3 | 410.8 | 4.74 µs | 9.49 µs | 0.50× |
| 64 KiB | 74.52 µs | 153.26 µs | 0.49× | 838.7 | 407.8 | 74.58 µs | 152.10 µs | 0.49× |
| 1 MiB | 1.198 ms | 2.557 ms | 0.47× | 834.6 | 391.1 | 1.196 ms | 2.580 ms | 0.46× |

### `b2a_qp_binary_qt`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 222 ns | 117 ns | 1.90× | 68.7 | 130.5 | 240 ns | 130 ns | 1.85× |
| 256 B | 1.21 µs | 1.41 µs | 0.86× | 202.4 | 173.6 | 1.20 µs | 1.41 µs | 0.85× |
| 4 KiB | 26.97 µs | 22.46 µs | 1.20× | 144.8 | 173.9 | 26.60 µs | 22.34 µs | 1.19× |
| 64 KiB | 673.12 µs | 684.07 µs | 0.98× | 92.9 | 91.4 | 670.38 µs | 682.04 µs | 0.98× |
| 1 MiB | 11.020 ms | 11.101 ms | 0.99× | 90.7 | 90.1 | 11.035 ms | 11.061 ms | 1.00× |

### `b2a_qp_header`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 227 ns | 119 ns | 1.92× | 67.2 | 128.7 | 240 ns | 130 ns | 1.85× |
| 256 B | 1.26 µs | 1.45 µs | 0.87× | 193.5 | 168.8 | 1.25 µs | 1.45 µs | 0.86× |
| 4 KiB | 23.94 µs | 23.20 µs | 1.03× | 163.1 | 168.4 | 23.40 µs | 23.01 µs | 1.02× |
| 64 KiB | 660.16 µs | 692.89 µs | 0.95× | 94.7 | 90.2 | 659.14 µs | 689.10 µs | 0.96× |
| 1 MiB | 10.999 ms | 11.169 ms | 0.98× | 90.9 | 89.5 | 11.005 ms | 11.191 ms | 0.98× |

### `b2a_qp_text`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 228 ns | 118 ns | 1.93× | 66.8 | 128.9 | 240 ns | 130 ns | 1.85× |
| 256 B | 1.12 µs | 1.45 µs | 0.77× | 218.1 | 168.7 | 1.12 µs | 1.45 µs | 0.77× |
| 4 KiB | 22.72 µs | 23.06 µs | 0.99× | 172.0 | 169.4 | 22.27 µs | 22.97 µs | 0.97× |
| 64 KiB | 653.14 µs | 686.52 µs | 0.95× | 95.7 | 91.0 | 649.43 µs | 686.62 µs | 0.95× |
| 1 MiB | 10.839 ms | 11.138 ms | 0.97× | 92.3 | 89.8 | 10.831 ms | 11.121 ms | 0.97× |

### `b2a_uu`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 180 ns | 42 ns | 4.31× | 85.0 | 366.5 | 190 ns | 50 ns | 3.80× |
| 45 B | 288 ns | 68 ns | 4.20× | 149.2 | 626.8 | 300 ns | 80 ns | 3.75× |

### `crc32`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 89 ns | 13 ns | 6.91× | 171.0 | 1180.8 | 110 ns | 40 ns | 2.75× |
| 256 B | 184 ns | 437 ns | 0.42× | 1329.6 | 558.7 | 211 ns | 471 ns | 0.45× |
| 4 KiB | 916 ns | 7.29 µs | 0.13× | 4263.3 | 535.9 | 942 ns | 7.27 µs | 0.13× |
| 64 KiB | 12.63 µs | 116.73 µs | 0.11× | 4949.0 | 535.4 | 12.63 µs | 116.11 µs | 0.11× |
| 1 MiB | 204.21 µs | 1.867 ms | 0.11× | 4896.8 | 535.6 | 200.51 µs | 1.866 ms | 0.11× |

### `crc_hqx`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 79 ns | 17 ns | 4.77× | 193.1 | 920.5 | 100 ns | 40 ns | 2.50× |
| 256 B | 559 ns | 491 ns | 1.14× | 436.4 | 497.0 | 581 ns | 521 ns | 1.12× |
| 4 KiB | 8.25 µs | 8.23 µs | 1.00× | 473.4 | 474.4 | 8.28 µs | 8.21 µs | 1.01× |
| 64 KiB | 131.72 µs | 130.89 µs | 1.01× | 474.5 | 477.5 | 131.43 µs | 131.33 µs | 1.00× |
| 1 MiB | 2.109 ms | 2.100 ms | 1.00× | 474.2 | 476.1 | 2.100 ms | 2.098 ms | 1.00× |

### `hexlify`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 82 ns | 59 ns | 1.39× | 185.5 | 257.6 | 100 ns | 71 ns | 1.41× |
| 256 B | 269 ns | 570 ns | 0.47× | 906.7 | 428.5 | 270 ns | 581 ns | 0.46× |
| 4 KiB | 2.87 µs | 8.77 µs | 0.33× | 1359.2 | 445.6 | 2.88 µs | 8.76 µs | 0.33× |
| 64 KiB | 44.62 µs | 140.18 µs | 0.32× | 1400.6 | 445.8 | 44.75 µs | 139.19 µs | 0.32× |
| 1 MiB | 714.52 µs | 2.253 ms | 0.32× | 1399.5 | 443.8 | 714.95 µs | 2.251 ms | 0.32× |

### `unhexlify`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 72 ns | 56 ns | 1.27× | 212.3 | 270.4 | 80 ns | 61 ns | 1.31× |
| 256 B | 165 ns | 470 ns | 0.35× | 1475.6 | 519.7 | 170 ns | 480 ns | 0.35× |
| 4 KiB | 1.49 µs | 6.93 µs | 0.21× | 2624.4 | 563.7 | 1.49 µs | 6.92 µs | 0.22× |
| 64 KiB | 22.21 µs | 110.32 µs | 0.20× | 2814.5 | 566.5 | 22.18 µs | 109.87 µs | 0.20× |
| 1 MiB | 354.98 µs | 1.764 ms | 0.20× | 2817.1 | 566.9 | 355.24 µs | 1.764 ms | 0.20× |

## Dataset characteristics (non-random patterns)

| Workload | Operation | Pattern | Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | Latency speedup |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `a2b_base64_perm-ascii-4096` | `a2b_base64` | ascii | 4 KiB | 4.72 µs | 15.24 µs | 0.31× | 828.0 | 256.4 | 0.31× |
| `a2b_base64_strict-ascii-4096` | `a2b_base64` | ascii | 4 KiB | 4.73 µs | 16.12 µs | 0.29× | 826.2 | 242.4 | 0.30× |
| `a2b_base64_perm-escaping-4096` | `a2b_base64` | escaping | 4 KiB | 4.65 µs | 15.22 µs | 0.31× | 840.0 | 256.7 | 0.31× |
| `a2b_base64_strict-escaping-4096` | `a2b_base64` | escaping | 4 KiB | 4.75 µs | 16.07 µs | 0.30× | 822.5 | 243.1 | 0.30× |
| `a2b_base64_perm-nonprintable-4096` | `a2b_base64` | nonprintable | 4 KiB | 4.65 µs | 15.20 µs | 0.31× | 839.4 | 257.0 | 0.32× |
| `a2b_base64_strict-nonprintable-4096` | `a2b_base64` | nonprintable | 4 KiB | 4.72 µs | 16.11 µs | 0.29× | 827.2 | 242.5 | 0.30× |
| `a2b_base64_perm-utf8-4096` | `a2b_base64` | utf8 | 4 KiB | 4.72 µs | 15.22 µs | 0.31× | 826.7 | 256.6 | 0.30× |
| `a2b_base64_strict-utf8-4096` | `a2b_base64` | utf8 | 4 KiB | 4.71 µs | 16.10 µs | 0.29× | 829.8 | 242.7 | 0.28× |
| `b2a_base64-ascii-4096` | `b2a_base64` | ascii | 4 KiB | 2.92 µs | 8.96 µs | 0.33× | 1336.0 | 436.2 | 0.33× |
| `b2a_base64-escaping-4096` | `b2a_base64` | escaping | 4 KiB | 2.92 µs | 9.01 µs | 0.32× | 1340.0 | 433.5 | 0.33× |
| `b2a_base64-nonprintable-4096` | `b2a_base64` | nonprintable | 4 KiB | 2.92 µs | 8.80 µs | 0.33× | 1337.4 | 443.8 | 0.33× |
| `b2a_base64-utf8-4096` | `b2a_base64` | utf8 | 4 KiB | 2.92 µs | 9.02 µs | 0.32× | 1336.3 | 433.3 | 0.33× |
| `crc32-ascii-4096` | `crc32` | ascii | 4 KiB | 915 ns | 7.25 µs | 0.13× | 4266.9 | 538.4 | 0.13× |
| `crc32-escaping-4096` | `crc32` | escaping | 4 KiB | 916 ns | 7.25 µs | 0.13× | 4266.2 | 538.6 | 0.13× |
| `crc32-nonprintable-4096` | `crc32` | nonprintable | 4 KiB | 916 ns | 7.28 µs | 0.13× | 4265.5 | 536.8 | 0.13× |
| `crc32-utf8-4096` | `crc32` | utf8 | 4 KiB | 916 ns | 7.25 µs | 0.13× | 4264.0 | 538.6 | 0.13× |
| `crc_hqx-ascii-4096` | `crc_hqx` | ascii | 4 KiB | 8.25 µs | 8.19 µs | 1.01× | 473.7 | 477.0 | 1.01× |
| `crc_hqx-escaping-4096` | `crc_hqx` | escaping | 4 KiB | 8.25 µs | 8.18 µs | 1.01× | 473.4 | 477.3 | 1.01× |
| `crc_hqx-nonprintable-4096` | `crc_hqx` | nonprintable | 4 KiB | 8.26 µs | 8.16 µs | 1.01× | 473.0 | 478.5 | 1.01× |
| `crc_hqx-utf8-4096` | `crc_hqx` | utf8 | 4 KiB | 8.25 µs | 8.16 µs | 1.01× | 473.5 | 478.7 | 1.01× |
| `a2b_hex-ascii-4096` | `a2b_hex` | ascii | 4 KiB | 1.48 µs | 6.92 µs | 0.21× | 2638.3 | 564.3 | 0.22× |
| `a2b_hex-escaping-4096` | `a2b_hex` | escaping | 4 KiB | 1.49 µs | 6.93 µs | 0.21× | 2628.0 | 563.4 | 0.22× |
| `a2b_hex-nonprintable-4096` | `a2b_hex` | nonprintable | 4 KiB | 1.48 µs | 6.92 µs | 0.21× | 2641.1 | 564.3 | 0.22× |
| `a2b_hex-utf8-4096` | `a2b_hex` | utf8 | 4 KiB | 1.49 µs | 6.92 µs | 0.21× | 2628.0 | 564.4 | 0.22× |
| `b2a_hex-ascii-4096` | `b2a_hex` | ascii | 4 KiB | 2.88 µs | 8.79 µs | 0.33× | 1354.4 | 444.5 | 0.33× |
| `b2a_hex_sep-ascii-4096` | `b2a_hex` | ascii | 4 KiB | 4.75 µs | 9.53 µs | 0.50× | 821.6 | 410.1 | 0.50× |
| `b2a_hex-escaping-4096` | `b2a_hex` | escaping | 4 KiB | 2.88 µs | 8.78 µs | 0.33× | 1357.5 | 444.7 | 0.33× |
| `b2a_hex_sep-escaping-4096` | `b2a_hex` | escaping | 4 KiB | 4.74 µs | 9.51 µs | 0.50× | 823.3 | 410.7 | 0.50× |
| `b2a_hex-nonprintable-4096` | `b2a_hex` | nonprintable | 4 KiB | 2.89 µs | 8.79 µs | 0.33× | 1349.8 | 444.3 | 0.33× |
| `b2a_hex_sep-nonprintable-4096` | `b2a_hex` | nonprintable | 4 KiB | 4.76 µs | 9.47 µs | 0.50× | 820.2 | 412.3 | 0.50× |
| `b2a_hex-utf8-4096` | `b2a_hex` | utf8 | 4 KiB | 2.88 µs | 8.79 µs | 0.33× | 1358.4 | 444.2 | 0.33× |
| `b2a_hex_sep-utf8-4096` | `b2a_hex` | utf8 | 4 KiB | 4.74 µs | 9.54 µs | 0.50× | 823.3 | 409.6 | 0.50× |
| `hexlify-ascii-4096` | `hexlify` | ascii | 4 KiB | 2.88 µs | 8.75 µs | 0.33× | 1355.6 | 446.2 | 0.33× |
| `hexlify-escaping-4096` | `hexlify` | escaping | 4 KiB | 2.87 µs | 8.74 µs | 0.33× | 1359.2 | 446.7 | 0.33× |
| `hexlify-nonprintable-4096` | `hexlify` | nonprintable | 4 KiB | 2.90 µs | 8.79 µs | 0.33× | 1349.0 | 444.5 | 0.33× |
| `hexlify-utf8-4096` | `hexlify` | utf8 | 4 KiB | 2.87 µs | 8.77 µs | 0.33× | 1358.9 | 445.4 | 0.33× |
| `unhexlify-ascii-4096` | `unhexlify` | ascii | 4 KiB | 1.48 µs | 6.92 µs | 0.21× | 2636.6 | 564.3 | 0.22× |
| `unhexlify-escaping-4096` | `unhexlify` | escaping | 4 KiB | 1.50 µs | 6.93 µs | 0.22× | 2612.6 | 563.6 | 0.22× |
| `unhexlify-nonprintable-4096` | `unhexlify` | nonprintable | 4 KiB | 1.48 µs | 6.92 µs | 0.21× | 2637.7 | 564.4 | 0.22× |
| `unhexlify-utf8-4096` | `unhexlify` | utf8 | 4 KiB | 1.49 µs | 6.92 µs | 0.22× | 2618.9 | 564.8 | 0.22× |
| `a2b_qp-ascii-4096` | `a2b_qp` | ascii | 4 KiB | 3.06 µs | 5.55 µs | 0.55× | 1277.2 | 704.4 | 0.55× |
| `a2b_qp_header-ascii-4096` | `a2b_qp` | ascii | 4 KiB | 3.24 µs | 5.61 µs | 0.58× | 1206.5 | 696.9 | 0.58× |
| `a2b_qp-escaping-4096` | `a2b_qp` | escaping | 4 KiB | 2.78 µs | 5.38 µs | 0.52× | 1404.2 | 726.1 | 0.52× |
| `a2b_qp_header-escaping-4096` | `a2b_qp` | escaping | 4 KiB | 2.63 µs | 5.38 µs | 0.49× | 1487.7 | 725.4 | 0.49× |
| `a2b_qp-nonprintable-4096` | `a2b_qp` | nonprintable | 4 KiB | 2.61 µs | 5.30 µs | 0.49× | 1494.5 | 737.6 | 0.49× |
| `a2b_qp_header-nonprintable-4096` | `a2b_qp` | nonprintable | 4 KiB | 2.87 µs | 5.28 µs | 0.54× | 1361.7 | 739.7 | 0.54× |
| `a2b_qp-utf8-4096` | `a2b_qp` | utf8 | 4 KiB | 2.90 µs | 5.49 µs | 0.53× | 1348.6 | 711.2 | 0.52× |
| `a2b_qp_header-utf8-4096` | `a2b_qp` | utf8 | 4 KiB | 3.13 µs | 5.55 µs | 0.56× | 1247.8 | 704.1 | 0.57× |
| `b2a_qp_text-ascii-4096` | `b2a_qp` | ascii | 4 KiB | 20.81 µs | 25.09 µs | 0.83× | 187.7 | 155.7 | 0.83× |
| `b2a_qp_header-ascii-4096` | `b2a_qp` | ascii | 4 KiB | 22.50 µs | 27.58 µs | 0.82× | 173.6 | 141.6 | 0.81× |
| `b2a_qp_binary_qt-ascii-4096` | `b2a_qp` | ascii | 4 KiB | 25.09 µs | 26.10 µs | 0.96× | 155.7 | 149.6 | 0.94× |
| `b2a_qp_text-escaping-4096` | `b2a_qp` | escaping | 4 KiB | 15.14 µs | 22.81 µs | 0.66× | 258.1 | 171.3 | 0.66× |
| `b2a_qp_header-escaping-4096` | `b2a_qp` | escaping | 4 KiB | 15.79 µs | 22.73 µs | 0.69× | 247.4 | 171.8 | 0.70× |
| `b2a_qp_binary_qt-escaping-4096` | `b2a_qp` | escaping | 4 KiB | 19.76 µs | 23.89 µs | 0.83× | 197.7 | 163.5 | 0.83× |
| `b2a_qp_text-nonprintable-4096` | `b2a_qp` | nonprintable | 4 KiB | 15.45 µs | 23.94 µs | 0.65× | 252.8 | 163.1 | 0.63× |
| `b2a_qp_header-nonprintable-4096` | `b2a_qp` | nonprintable | 4 KiB | 15.36 µs | 23.95 µs | 0.64× | 254.4 | 163.1 | 0.63× |
| `b2a_qp_binary_qt-nonprintable-4096` | `b2a_qp` | nonprintable | 4 KiB | 18.63 µs | 24.51 µs | 0.76× | 209.7 | 159.4 | 0.77× |
| `b2a_qp_text-utf8-4096` | `b2a_qp` | utf8 | 4 KiB | 9.77 µs | 22.56 µs | 0.43× | 399.8 | 173.1 | 0.43× |
| `b2a_qp_header-utf8-4096` | `b2a_qp` | utf8 | 4 KiB | 9.92 µs | 22.57 µs | 0.44× | 393.7 | 173.1 | 0.44× |
| `b2a_qp_binary_qt-utf8-4096` | `b2a_qp` | utf8 | 4 KiB | 10.10 µs | 22.41 µs | 0.45× | 386.7 | 174.3 | 0.45× |
| `a2b_uu-ascii-62` | `a2b_uu` | ascii | 62 B | 140 ns | 190 ns | 0.74× | 423.1 | 311.6 | 0.80× |
| `a2b_uu-escaping-62` | `a2b_uu` | escaping | 62 B | 140 ns | 190 ns | 0.74× | 423.6 | 311.6 | 1.10× |
| `a2b_uu-nonprintable-62` | `a2b_uu` | nonprintable | 62 B | 139 ns | 190 ns | 0.73× | 424.9 | 311.6 | 0.81× |
| `a2b_uu-utf8-62` | `a2b_uu` | utf8 | 62 B | 139 ns | 190 ns | 0.73× | 426.2 | 311.6 | 0.80× |
| `b2a_uu-ascii-45` | `b2a_uu` | ascii | 45 B | 288 ns | 69 ns | 4.18× | 149.3 | 623.6 | 3.75× |
| `b2a_uu-escaping-45` | `b2a_uu` | escaping | 45 B | 259 ns | 69 ns | 3.76× | 165.7 | 623.4 | 2.88× |
| `b2a_uu-nonprintable-45` | `b2a_uu` | nonprintable | 45 B | 220 ns | 69 ns | 3.20× | 194.9 | 623.6 | 2.88× |
| `b2a_uu-utf8-45` | `b2a_uu` | utf8 | 45 B | 287 ns | 69 ns | 4.17× | 149.4 | 623.6 | 3.75× |

## Option / variant workloads

| Workload | Operation | Options | Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | Latency speedup |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `b2a_base64_nonl-random-4096` | `b2a_base64` | default | 4 KiB | 2.90 µs | 8.93 µs | 0.32× | 1346.7 | 437.5 | 0.33× |
| `b2a_qp_header_binary_qt-random-4096` | `b2a_qp` | header, quotetabs | 4 KiB | 25.96 µs | 22.23 µs | 1.17× | 150.5 | 175.7 | 1.16× |
| `b2a_uu_backtick-random-45` | `b2a_uu` | backtick, uu_payload_bytes=45 | 45 B | 288 ns | 72 ns | 3.98× | 149.2 | 594.0 | 3.64× |
| `crc32_initmax-random-4096` | `crc32` | init=4294967295 | 4 KiB | 916 ns | 7.29 µs | 0.13× | 4262.6 | 536.0 | 0.13× |
| `crc_hqx_initmax-random-4096` | `crc_hqx` | init=65535 | 4 KiB | 8.25 µs | 8.17 µs | 1.01× | 473.3 | 478.1 | 1.01× |

## Measurement stability

Per-run medians are computed from the samples collected in each independent driver run. Workloads whose per-run medians vary by more than 1.5× are listed.

| Workload | CPython run medians | Mojo run medians |
|---|---|---|
| `b2a_hex-random-16` | 337.38 µs, 333.93 µs, 340.01 µs, 333.70 µs, 344.74 µs | 239.42 µs, 241.78 µs, 370.41 µs, 243.00 µs, 244.94 µs |
| `unhexlify-random-256` | 84.40 µs, 84.67 µs, 85.17 µs, 84.73 µs, 84.84 µs | 238.13 µs, 237.01 µs, 352.42 µs, 234.30 µs, 241.27 µs |
| `unhexlify-nonprintable-4096` | 94.59 µs, 160.91 µs, 94.78 µs, 94.64 µs, 94.82 µs | 440.46 µs, 452.28 µs, 446.29 µs, 435.58 µs, 442.44 µs |
| `unhexlify-escaping-4096` | 95.83 µs, 160.83 µs, 95.22 µs, 95.01 µs, 95.69 µs | 446.13 µs, 442.94 µs, 446.90 µs, 435.67 µs, 443.54 µs |
| `b2a_base64-random-16` | 664.50 µs, 1.124 ms, 671.48 µs, 666.97 µs, 668.58 µs | 254.72 µs, 255.58 µs, 255.41 µs, 245.88 µs, 253.54 µs |
| `b2a_base64-random-256` | 216.24 µs, 352.31 µs, 217.70 µs, 215.90 µs, 218.38 µs | 296.24 µs, 296.93 µs, 297.62 µs, 291.41 µs, 294.83 µs |
| `b2a_base64-random-4096` | 186.01 µs, 282.60 µs, 186.65 µs, 185.06 µs, 189.23 µs | 569.57 µs, 561.73 µs, 575.54 µs, 555.17 µs, 585.87 µs |
| `b2a_qp_text-random-4096` | 1.464 ms, 2.275 ms, 1.522 ms, 1.436 ms, 1.420 ms | 1.473 ms, 1.481 ms, 1.476 ms, 1.453 ms, 1.481 ms |
| `a2b_qp-utf8-4096` | 179.34 µs, 179.21 µs, 185.27 µs, 217.25 µs, 229.20 µs | 350.36 µs, 353.38 µs, 348.46 µs, 581.12 µs, 351.53 µs |
| `a2b_qp_header-random-4096` | 184.15 µs, 196.39 µs, 200.35 µs, 218.50 µs, 221.60 µs | 340.98 µs, 369.89 µs, 341.47 µs, 605.93 µs, 374.94 µs |
| `a2b_qp_header-utf8-4096` | 227.77 µs, 195.53 µs, 200.35 µs, 200.71 µs, 143.21 µs | 354.17 µs, 351.69 µs, 353.41 µs, 356.23 µs, 384.22 µs |

All correctness statuses are `exact`: every workload's output bytes were compared exactly against CPython 3.12.3 before timing, and the timing guard checksums and output lengths agreed between the Mojo and CPython drivers.
