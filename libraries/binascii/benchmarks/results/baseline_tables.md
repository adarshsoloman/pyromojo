# Binascii benchmark tables

## Environment

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| Memory | 14.8 GiB total, 5.7 GiB available at start |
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
| Driver wall time | 31.5 s |
| Timestamp (UTC) | 2026-12-29T17:40:58.725052+00:00 |

## Family summary

| Family | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster | Similar (0.95–1.05×) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hex` | 45 | 0.33× | 0.21× | 1.41× | 5 | 40 | 0 |
| `base64` | 28 | 0.30× | 0.29× | 2.54× | 3 | 25 | 0 |
| `uu` | 13 | 3.25× | 0.73× | 4.43× | 8 | 5 | 0 |
| `quoted_printable` | 46 | 0.76× | 0.42× | 3.33× | 8 | 31 | 7 |
| `checksum` | 20 | 0.78× | 0.11× | 4.73× | 2 | 10 | 8 |

Speedup = CPython median ÷ Mojo median for the same workload; values above 1 mean Mojo is faster. Batch per-operation latency is reported; single-call latency is shown in the tables below.

## Scaling analysis (random payloads, default/variant options)

### `a2b_base64_perm`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 174 ns | 90 ns | 1.93× | 87.9 | 169.4 | 190 ns | 100 ns | 1.90× |
| 256 B | 435 ns | 1.03 µs | 0.42× | 561.0 | 236.6 | 461 ns | 1.03 µs | 0.45× |
| 4 KiB | 4.78 µs | 16.04 µs | 0.30× | 817.4 | 243.5 | 4.83 µs | 15.96 µs | 0.30× |
| 64 KiB | 79.25 µs | 257.32 µs | 0.31× | 788.6 | 242.9 | 73.65 µs | 254.77 µs | 0.29× |
| 1 MiB | 1.214 ms | 4.117 ms | 0.29× | 823.9 | 242.9 | 1.218 ms | 4.115 ms | 0.30× |

### `a2b_base64_strict`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 169 ns | 89 ns | 1.90× | 90.1 | 171.4 | 181 ns | 91 ns | 1.99× |
| 256 B | 434 ns | 1.02 µs | 0.43× | 562.0 | 239.6 | 460 ns | 1.02 µs | 0.45× |
| 4 KiB | 4.77 µs | 15.80 µs | 0.30× | 818.5 | 247.3 | 5.01 µs | 15.74 µs | 0.32× |
| 64 KiB | 73.80 µs | 253.83 µs | 0.29× | 846.8 | 246.2 | 73.60 µs | 251.31 µs | 0.29× |
| 1 MiB | 1.218 ms | 4.090 ms | 0.30× | 820.8 | 244.5 | 1.219 ms | 4.082 ms | 0.30× |

### `a2b_hex`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 73 ns | 56 ns | 1.29× | 209.5 | 270.1 | 90 ns | 60 ns | 1.50× |
| 256 B | 165 ns | 456 ns | 0.36× | 1480.5 | 534.8 | 170 ns | 461 ns | 0.37× |
| 4 KiB | 1.50 µs | 6.79 µs | 0.22× | 2607.4 | 575.5 | 1.50 µs | 6.74 µs | 0.22× |
| 64 KiB | 22.32 µs | 107.55 µs | 0.21× | 2799.6 | 581.1 | 22.30 µs | 107.20 µs | 0.21× |
| 1 MiB | 357.34 µs | 1.724 ms | 0.21× | 2798.4 | 580.0 | 356.06 µs | 1.724 ms | 0.21× |

### `a2b_qp`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 168 ns | 51 ns | 3.27× | 90.9 | 297.2 | 181 ns | 60 ns | 3.02× |
| 256 B | 275 ns | 376 ns | 0.73× | 887.9 | 649.3 | 281 ns | 381 ns | 0.74× |
| 4 KiB | 2.36 µs | 5.55 µs | 0.42× | 1658.6 | 704.0 | 2.33 µs | 5.54 µs | 0.42× |
| 64 KiB | 94.77 µs | 145.35 µs | 0.65× | 659.5 | 430.0 | 94.11 µs | 145.35 µs | 0.65× |
| 1 MiB | 1.732 ms | 2.422 ms | 0.72× | 577.4 | 412.9 | 1.727 ms | 2.414 ms | 0.72× |

### `a2b_qp_header`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 170 ns | 51 ns | 3.33× | 89.8 | 298.9 | 190 ns | 60 ns | 3.17× |
| 256 B | 287 ns | 379 ns | 0.76× | 851.3 | 644.8 | 300 ns | 390 ns | 0.77× |
| 4 KiB | 2.61 µs | 5.58 µs | 0.47× | 1495.4 | 700.6 | 2.59 µs | 5.56 µs | 0.47× |
| 64 KiB | 95.21 µs | 144.85 µs | 0.66× | 656.4 | 431.5 | 94.61 µs | 143.85 µs | 0.66× |
| 1 MiB | 1.638 ms | 2.405 ms | 0.68× | 610.5 | 415.9 | 1.680 ms | 2.408 ms | 0.70× |

### `a2b_uu`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 26 B | 93 ns | 86 ns | 1.08× | 267.2 | 287.6 | 110 ns | 90 ns | 1.22× |
| 62 B | 140 ns | 191 ns | 0.73× | 422.2 | 309.9 | 151 ns | 200 ns | 0.76× |

### `b2a_base64`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 163 ns | 64 ns | 2.54× | 93.6 | 237.8 | 170 ns | 70 ns | 2.43× |
| 256 B | 426 ns | 643 ns | 0.66× | 573.6 | 379.5 | 431 ns | 621 ns | 0.69× |
| 4 KiB | 2.93 µs | 9.35 µs | 0.31× | 1335.0 | 417.6 | 2.94 µs | 9.32 µs | 0.31× |
| 64 KiB | 43.40 µs | 148.79 µs | 0.29× | 1440.0 | 420.0 | 43.31 µs | 148.60 µs | 0.29× |
| 1 MiB | 694.63 µs | 2.400 ms | 0.29× | 1439.6 | 416.7 | 693.57 µs | 2.391 ms | 0.29× |

### `b2a_hex`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 83 ns | 60 ns | 1.39× | 183.7 | 255.0 | 101 ns | 90 ns | 1.12× |
| 256 B | 271 ns | 588 ns | 0.46× | 901.9 | 415.4 | 271 ns | 591 ns | 0.46× |
| 4 KiB | 2.88 µs | 8.80 µs | 0.33× | 1356.9 | 443.6 | 2.90 µs | 8.72 µs | 0.33× |
| 64 KiB | 44.85 µs | 142.38 µs | 0.32× | 1393.5 | 439.0 | 44.66 µs | 140.75 µs | 0.32× |
| 1 MiB | 717.14 µs | 2.275 ms | 0.32× | 1394.4 | 439.5 | 718.68 µs | 2.270 ms | 0.32× |

### `b2a_hex_sep`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 95 ns | 67 ns | 1.41× | 161.3 | 227.7 | 110 ns | 80 ns | 1.38× |
| 256 B | 392 ns | 621 ns | 0.63× | 622.6 | 393.5 | 391 ns | 631 ns | 0.62× |
| 4 KiB | 4.80 µs | 9.53 µs | 0.50× | 814.3 | 409.9 | 4.76 µs | 9.49 µs | 0.50× |
| 64 KiB | 74.80 µs | 153.78 µs | 0.49× | 835.6 | 406.4 | 74.68 µs | 151.56 µs | 0.49× |
| 1 MiB | 1.198 ms | 2.506 ms | 0.48× | 834.5 | 399.1 | 1.205 ms | 2.516 ms | 0.48× |

### `b2a_qp_binary_qt`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 226 ns | 117 ns | 1.93× | 67.7 | 130.8 | 240 ns | 120 ns | 2.00× |
| 256 B | 1.20 µs | 1.43 µs | 0.84× | 203.0 | 171.0 | 1.20 µs | 1.42 µs | 0.84× |
| 4 KiB | 27.08 µs | 22.59 µs | 1.20× | 144.3 | 172.9 | 26.28 µs | 22.44 µs | 1.17× |
| 64 KiB | 677.58 µs | 675.58 µs | 1.00× | 92.2 | 92.5 | 673.52 µs | 674.54 µs | 1.00× |
| 1 MiB | 11.096 ms | 10.955 ms | 1.01× | 90.1 | 91.3 | 11.077 ms | 10.949 ms | 1.01× |

### `b2a_qp_header`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 232 ns | 119 ns | 1.95× | 65.9 | 128.3 | 241 ns | 130 ns | 1.85× |
| 256 B | 1.26 µs | 1.46 µs | 0.86× | 193.8 | 166.7 | 1.25 µs | 1.46 µs | 0.86× |
| 4 KiB | 24.87 µs | 23.51 µs | 1.06× | 157.0 | 166.1 | 23.46 µs | 23.15 µs | 1.01× |
| 64 KiB | 661.67 µs | 685.11 µs | 0.97× | 94.5 | 91.2 | 666.16 µs | 682.58 µs | 0.98× |
| 1 MiB | 11.108 ms | 11.130 ms | 1.00× | 90.0 | 89.8 | 11.103 ms | 11.110 ms | 1.00× |

### `b2a_qp_text`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 228 ns | 119 ns | 1.92× | 66.9 | 128.5 | 240 ns | 130 ns | 1.85× |
| 256 B | 1.13 µs | 1.48 µs | 0.77× | 215.6 | 165.5 | 1.14 µs | 1.46 µs | 0.78× |
| 4 KiB | 22.24 µs | 23.28 µs | 0.96× | 175.6 | 167.8 | 21.54 µs | 23.14 µs | 0.93× |
| 64 KiB | 652.16 µs | 684.58 µs | 0.95× | 95.8 | 91.3 | 648.27 µs | 680.78 µs | 0.95× |
| 1 MiB | 10.882 ms | 11.079 ms | 0.98× | 91.9 | 90.3 | 10.880 ms | 11.082 ms | 0.98× |

### `b2a_uu`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 182 ns | 41 ns | 4.43× | 84.0 | 372.3 | 190 ns | 50 ns | 3.80× |
| 45 B | 290 ns | 69 ns | 4.22× | 148.0 | 623.9 | 300 ns | 71 ns | 4.23× |

### `crc32`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 90 ns | 161 ns | 0.56× | 169.6 | 94.9 | 110 ns | 180 ns | 0.61× |
| 256 B | 184 ns | 596 ns | 0.31× | 1323.8 | 409.8 | 211 ns | 612 ns | 0.34× |
| 4 KiB | 923 ns | 7.52 µs | 0.12× | 4232.9 | 519.4 | 951 ns | 7.53 µs | 0.13× |
| 64 KiB | 12.73 µs | 117.79 µs | 0.11× | 4911.0 | 530.6 | 12.69 µs | 117.57 µs | 0.11× |
| 1 MiB | 202.45 µs | 1.886 ms | 0.11× | 4939.5 | 530.2 | 202.39 µs | 1.891 ms | 0.11× |

### `crc_hqx`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 79 ns | 17 ns | 4.73× | 192.7 | 910.8 | 110 ns | 50 ns | 2.20× |
| 256 B | 563 ns | 500 ns | 1.13× | 433.8 | 488.2 | 591 ns | 531 ns | 1.11× |
| 4 KiB | 8.34 µs | 8.25 µs | 1.01× | 468.2 | 473.6 | 8.34 µs | 8.27 µs | 1.01× |
| 64 KiB | 132.72 µs | 132.05 µs | 1.01× | 470.9 | 473.3 | 132.17 µs | 131.67 µs | 1.00× |
| 1 MiB | 2.124 ms | 2.112 ms | 1.01× | 470.7 | 473.4 | 2.122 ms | 2.114 ms | 1.00× |

### `hexlify`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 83 ns | 60 ns | 1.38× | 184.7 | 254.7 | 100 ns | 70 ns | 1.43× |
| 256 B | 270 ns | 577 ns | 0.47× | 905.0 | 423.3 | 271 ns | 591 ns | 0.46× |
| 4 KiB | 2.89 µs | 8.84 µs | 0.33× | 1351.6 | 441.7 | 2.91 µs | 8.79 µs | 0.33× |
| 64 KiB | 45.10 µs | 141.04 µs | 0.32× | 1385.9 | 443.1 | 44.73 µs | 140.79 µs | 0.32× |
| 1 MiB | 721.96 µs | 2.273 ms | 0.32× | 1385.1 | 439.9 | 722.79 µs | 2.271 ms | 0.32× |

### `unhexlify`

| Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | CPython single-call | Mojo single-call | Latency speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 B | 72 ns | 56 ns | 1.28× | 212.5 | 271.1 | 80 ns | 60 ns | 1.33× |
| 256 B | 165 ns | 457 ns | 0.36× | 1475.5 | 534.6 | 170 ns | 461 ns | 0.37× |
| 4 KiB | 1.50 µs | 6.77 µs | 0.22× | 2612.4 | 577.0 | 1.50 µs | 6.70 µs | 0.22× |
| 64 KiB | 22.32 µs | 107.23 µs | 0.21× | 2800.3 | 582.9 | 22.30 µs | 107.22 µs | 0.21× |
| 1 MiB | 357.51 µs | 1.721 ms | 0.21× | 2797.1 | 581.1 | 357.22 µs | 1.723 ms | 0.21× |

## Dataset characteristics (non-random patterns)

| Workload | Operation | Pattern | Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | Latency speedup |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `a2b_base64_perm-ascii-4096` | `a2b_base64` | ascii | 4 KiB | 4.75 µs | 16.01 µs | 0.30× | 821.9 | 243.9 | 0.29× |
| `a2b_base64_strict-ascii-4096` | `a2b_base64` | ascii | 4 KiB | 4.75 µs | 15.87 µs | 0.30× | 821.8 | 246.2 | 0.30× |
| `a2b_base64_perm-escaping-4096` | `a2b_base64` | escaping | 4 KiB | 4.83 µs | 16.09 µs | 0.30× | 809.6 | 242.7 | 0.30× |
| `a2b_base64_strict-escaping-4096` | `a2b_base64` | escaping | 4 KiB | 4.75 µs | 15.90 µs | 0.30× | 822.9 | 245.6 | 0.29× |
| `a2b_base64_perm-nonprintable-4096` | `a2b_base64` | nonprintable | 4 KiB | 4.77 µs | 16.02 µs | 0.30× | 818.3 | 243.9 | 0.30× |
| `a2b_base64_strict-nonprintable-4096` | `a2b_base64` | nonprintable | 4 KiB | 4.77 µs | 15.85 µs | 0.30× | 818.2 | 246.5 | 0.29× |
| `a2b_base64_perm-utf8-4096` | `a2b_base64` | utf8 | 4 KiB | 4.72 µs | 16.01 µs | 0.29× | 827.3 | 243.9 | 0.29× |
| `a2b_base64_strict-utf8-4096` | `a2b_base64` | utf8 | 4 KiB | 4.82 µs | 15.84 µs | 0.30× | 809.8 | 246.5 | 0.29× |
| `b2a_base64-ascii-4096` | `b2a_base64` | ascii | 4 KiB | 2.93 µs | 9.30 µs | 0.32× | 1333.0 | 420.2 | 0.32× |
| `b2a_base64-escaping-4096` | `b2a_base64` | escaping | 4 KiB | 2.92 µs | 9.31 µs | 0.31× | 1336.4 | 419.7 | 0.32× |
| `b2a_base64-nonprintable-4096` | `b2a_base64` | nonprintable | 4 KiB | 2.93 µs | 9.29 µs | 0.32× | 1333.5 | 420.6 | 0.32× |
| `b2a_base64-utf8-4096` | `b2a_base64` | utf8 | 4 KiB | 2.92 µs | 9.28 µs | 0.31× | 1338.0 | 421.0 | 0.32× |
| `crc32-ascii-4096` | `crc32` | ascii | 4 KiB | 927 ns | 7.52 µs | 0.12× | 4215.1 | 519.2 | 0.13× |
| `crc32-escaping-4096` | `crc32` | escaping | 4 KiB | 926 ns | 7.49 µs | 0.12× | 4217.2 | 521.5 | 0.13× |
| `crc32-nonprintable-4096` | `crc32` | nonprintable | 4 KiB | 927 ns | 7.49 µs | 0.12× | 4215.7 | 521.4 | 0.13× |
| `crc32-utf8-4096` | `crc32` | utf8 | 4 KiB | 926 ns | 7.48 µs | 0.12× | 4218.6 | 522.3 | 0.13× |
| `crc_hqx-ascii-4096` | `crc_hqx` | ascii | 4 KiB | 8.30 µs | 8.25 µs | 1.01× | 470.7 | 473.8 | 1.01× |
| `crc_hqx-escaping-4096` | `crc_hqx` | escaping | 4 KiB | 8.30 µs | 8.24 µs | 1.01× | 470.4 | 474.2 | 1.01× |
| `crc_hqx-nonprintable-4096` | `crc_hqx` | nonprintable | 4 KiB | 8.31 µs | 8.24 µs | 1.01× | 470.0 | 474.1 | 1.01× |
| `crc_hqx-utf8-4096` | `crc_hqx` | utf8 | 4 KiB | 8.31 µs | 8.26 µs | 1.01× | 470.0 | 472.8 | 1.01× |
| `a2b_hex-ascii-4096` | `a2b_hex` | ascii | 4 KiB | 1.49 µs | 6.76 µs | 0.22× | 2621.1 | 577.5 | 0.22× |
| `a2b_hex-escaping-4096` | `a2b_hex` | escaping | 4 KiB | 1.49 µs | 6.77 µs | 0.22× | 2620.5 | 577.3 | 0.22× |
| `a2b_hex-nonprintable-4096` | `a2b_hex` | nonprintable | 4 KiB | 1.49 µs | 6.76 µs | 0.22× | 2626.4 | 577.6 | 0.22× |
| `a2b_hex-utf8-4096` | `a2b_hex` | utf8 | 4 KiB | 1.50 µs | 6.76 µs | 0.22× | 2611.8 | 577.6 | 0.22× |
| `b2a_hex-ascii-4096` | `b2a_hex` | ascii | 4 KiB | 2.93 µs | 8.81 µs | 0.33× | 1332.8 | 443.2 | 0.33× |
| `b2a_hex_sep-ascii-4096` | `b2a_hex` | ascii | 4 KiB | 4.83 µs | 9.55 µs | 0.51× | 809.3 | 409.0 | 0.50× |
| `b2a_hex-escaping-4096` | `b2a_hex` | escaping | 4 KiB | 2.95 µs | 8.84 µs | 0.33× | 1322.6 | 441.8 | 0.33× |
| `b2a_hex_sep-escaping-4096` | `b2a_hex` | escaping | 4 KiB | 4.79 µs | 9.46 µs | 0.51× | 814.8 | 412.8 | 0.51× |
| `b2a_hex-nonprintable-4096` | `b2a_hex` | nonprintable | 4 KiB | 2.93 µs | 8.82 µs | 0.33× | 1334.2 | 442.8 | 0.33× |
| `b2a_hex_sep-nonprintable-4096` | `b2a_hex` | nonprintable | 4 KiB | 4.90 µs | 9.42 µs | 0.52× | 797.8 | 414.7 | 0.51× |
| `b2a_hex-utf8-4096` | `b2a_hex` | utf8 | 4 KiB | 2.92 µs | 8.81 µs | 0.33× | 1336.6 | 443.3 | 0.33× |
| `b2a_hex_sep-utf8-4096` | `b2a_hex` | utf8 | 4 KiB | 4.85 µs | 9.56 µs | 0.51× | 805.6 | 408.4 | 0.50× |
| `hexlify-ascii-4096` | `hexlify` | ascii | 4 KiB | 2.91 µs | 8.84 µs | 0.33× | 1342.7 | 442.1 | 0.33× |
| `hexlify-escaping-4096` | `hexlify` | escaping | 4 KiB | 2.95 µs | 8.84 µs | 0.33× | 1322.3 | 441.9 | 0.33× |
| `hexlify-nonprintable-4096` | `hexlify` | nonprintable | 4 KiB | 2.89 µs | 8.83 µs | 0.33× | 1349.5 | 442.2 | 0.33× |
| `hexlify-utf8-4096` | `hexlify` | utf8 | 4 KiB | 2.91 µs | 8.83 µs | 0.33× | 1342.6 | 442.3 | 0.33× |
| `unhexlify-ascii-4096` | `unhexlify` | ascii | 4 KiB | 1.49 µs | 6.78 µs | 0.22× | 2624.1 | 576.2 | 0.22× |
| `unhexlify-escaping-4096` | `unhexlify` | escaping | 4 KiB | 1.49 µs | 6.77 µs | 0.22× | 2615.1 | 576.7 | 0.22× |
| `unhexlify-nonprintable-4096` | `unhexlify` | nonprintable | 4 KiB | 1.49 µs | 6.78 µs | 0.22× | 2624.1 | 576.6 | 0.22× |
| `unhexlify-utf8-4096` | `unhexlify` | utf8 | 4 KiB | 1.49 µs | 6.75 µs | 0.22× | 2615.6 | 578.8 | 0.22× |
| `a2b_qp-ascii-4096` | `a2b_qp` | ascii | 4 KiB | 3.08 µs | 5.58 µs | 0.55× | 1267.6 | 700.6 | 0.56× |
| `a2b_qp_header-ascii-4096` | `a2b_qp` | ascii | 4 KiB | 3.28 µs | 5.62 µs | 0.58× | 1192.1 | 695.5 | 0.58× |
| `a2b_qp-escaping-4096` | `a2b_qp` | escaping | 4 KiB | 2.64 µs | 5.60 µs | 0.47× | 1480.3 | 697.9 | 0.50× |
| `a2b_qp_header-escaping-4096` | `a2b_qp` | escaping | 4 KiB | 2.60 µs | 5.55 µs | 0.47× | 1502.4 | 704.1 | 0.47× |
| `a2b_qp-nonprintable-4096` | `a2b_qp` | nonprintable | 4 KiB | 2.49 µs | 5.58 µs | 0.45× | 1566.4 | 700.6 | 0.45× |
| `a2b_qp_header-nonprintable-4096` | `a2b_qp` | nonprintable | 4 KiB | 2.54 µs | 5.55 µs | 0.46× | 1538.1 | 703.8 | 0.46× |
| `a2b_qp-utf8-4096` | `a2b_qp` | utf8 | 4 KiB | 2.76 µs | 5.78 µs | 0.48× | 1414.2 | 675.9 | 0.48× |
| `a2b_qp_header-utf8-4096` | `a2b_qp` | utf8 | 4 KiB | 3.13 µs | 5.88 µs | 0.53× | 1246.4 | 664.9 | 0.54× |
| `b2a_qp_text-ascii-4096` | `b2a_qp` | ascii | 4 KiB | 20.98 µs | 26.16 µs | 0.80× | 186.2 | 149.3 | 0.80× |
| `b2a_qp_header-ascii-4096` | `b2a_qp` | ascii | 4 KiB | 22.55 µs | 27.81 µs | 0.81× | 173.2 | 140.4 | 0.80× |
| `b2a_qp_binary_qt-ascii-4096` | `b2a_qp` | ascii | 4 KiB | 24.18 µs | 26.48 µs | 0.91× | 161.6 | 147.5 | 0.91× |
| `b2a_qp_text-escaping-4096` | `b2a_qp` | escaping | 4 KiB | 15.17 µs | 23.51 µs | 0.65× | 257.6 | 166.2 | 0.65× |
| `b2a_qp_header-escaping-4096` | `b2a_qp` | escaping | 4 KiB | 15.69 µs | 22.97 µs | 0.68× | 248.9 | 170.1 | 0.70× |
| `b2a_qp_binary_qt-escaping-4096` | `b2a_qp` | escaping | 4 KiB | 19.76 µs | 24.35 µs | 0.81× | 197.7 | 160.4 | 0.82× |
| `b2a_qp_text-nonprintable-4096` | `b2a_qp` | nonprintable | 4 KiB | 15.51 µs | 23.83 µs | 0.65× | 251.9 | 163.9 | 0.64× |
| `b2a_qp_header-nonprintable-4096` | `b2a_qp` | nonprintable | 4 KiB | 15.65 µs | 23.88 µs | 0.66× | 249.5 | 163.6 | 0.64× |
| `b2a_qp_binary_qt-nonprintable-4096` | `b2a_qp` | nonprintable | 4 KiB | 18.85 µs | 24.22 µs | 0.78× | 207.2 | 161.3 | 0.77× |
| `b2a_qp_text-utf8-4096` | `b2a_qp` | utf8 | 4 KiB | 9.74 µs | 22.40 µs | 0.43× | 401.2 | 174.4 | 0.44× |
| `b2a_qp_header-utf8-4096` | `b2a_qp` | utf8 | 4 KiB | 9.97 µs | 22.37 µs | 0.45× | 391.7 | 174.6 | 0.45× |
| `b2a_qp_binary_qt-utf8-4096` | `b2a_qp` | utf8 | 4 KiB | 9.99 µs | 22.28 µs | 0.45× | 391.0 | 175.3 | 0.45× |
| `a2b_uu-ascii-62` | `a2b_uu` | ascii | 62 B | 140 ns | 190 ns | 0.74× | 423.1 | 311.5 | 0.76× |
| `a2b_uu-escaping-62` | `a2b_uu` | escaping | 62 B | 140 ns | 191 ns | 0.73× | 422.4 | 309.9 | 0.80× |
| `a2b_uu-nonprintable-62` | `a2b_uu` | nonprintable | 62 B | 139 ns | 191 ns | 0.73× | 424.4 | 309.9 | 0.80× |
| `a2b_uu-utf8-62` | `a2b_uu` | utf8 | 62 B | 139 ns | 191 ns | 0.73× | 424.0 | 309.9 | 0.80× |
| `b2a_uu-ascii-45` | `b2a_uu` | ascii | 45 B | 290 ns | 69 ns | 4.22× | 148.0 | 624.1 | 4.23× |
| `b2a_uu-escaping-45` | `b2a_uu` | escaping | 45 B | 265 ns | 68 ns | 3.87× | 162.2 | 627.3 | 3.24× |
| `b2a_uu-nonprintable-45` | `b2a_uu` | nonprintable | 45 B | 222 ns | 68 ns | 3.25× | 193.2 | 627.5 | 3.25× |
| `b2a_uu-utf8-45` | `b2a_uu` | utf8 | 45 B | 291 ns | 68 ns | 4.26× | 147.4 | 627.3 | 4.24× |

## Option / variant workloads

| Workload | Operation | Options | Input | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s | Latency speedup |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `b2a_base64_nonl-random-4096` | `b2a_base64` | default | 4 KiB | 2.94 µs | 9.23 µs | 0.32× | 1330.8 | 423.2 | 0.32× |
| `b2a_qp_header_binary_qt-random-4096` | `b2a_qp` | header, quotetabs | 4 KiB | 26.33 µs | 22.49 µs | 1.17× | 148.4 | 173.7 | 1.14× |
| `b2a_uu_backtick-random-45` | `b2a_uu` | backtick, uu_payload_bytes=45 | 45 B | 291 ns | 73 ns | 4.01× | 147.4 | 591.1 | 3.75× |
| `crc32_initmax-random-4096` | `crc32` | init=4294967295 | 4 KiB | 923 ns | 7.52 µs | 0.12× | 4232.2 | 519.6 | 0.13× |
| `crc_hqx_initmax-random-4096` | `crc_hqx` | init=65535 | 4 KiB | 8.34 µs | 8.24 µs | 1.01× | 468.4 | 473.9 | 1.01× |

## Measurement stability

Per-run medians are computed from the samples collected in each independent driver run. Workloads whose per-run medians vary by more than 1.5× are listed.

| Workload | CPython run medians | Mojo run medians |
|---|---|---|
| `b2a_hex-random-16` | 341.15 µs, 340.00 µs, 341.69 µs, 341.67 µs, 335.24 µs | 241.34 µs, 467.69 µs, 307.50 µs, 240.65 µs, 245.10 µs |
| `b2a_hex-random-256` | 137.92 µs, 138.71 µs, 138.66 µs, 158.69 µs, 137.25 µs | 291.32 µs, 499.17 µs, 301.89 µs, 292.23 µs, 292.91 µs |
| `b2a_hex-escaping-4096` | 183.66 µs, 183.70 µs, 189.09 µs, 283.71 µs, 183.92 µs | 563.11 µs, 575.87 µs, 563.03 µs, 569.36 µs, 565.80 µs |
| `hexlify-random-65536` | 179.32 µs, 178.49 µs, 180.51 µs, 282.04 µs, 179.20 µs | 562.94 µs, 578.90 µs, 562.28 µs, 562.72 µs, 566.35 µs |
| `hexlify-random-1048576` | 718.41 µs, 728.17 µs, 1.180 ms, 728.70 µs, 717.98 µs | 2.259 ms, 2.298 ms, 2.260 ms, 2.263 ms, 2.280 ms |
| `a2b_hex-random-65536` | 89.33 µs, 88.79 µs, 95.75 µs, 89.28 µs, 89.30 µs | 429.13 µs, 430.22 µs, 428.91 µs, 666.49 µs, 428.92 µs |
| `a2b_hex-utf8-4096` | 94.84 µs, 100.06 µs, 96.19 µs, 95.61 µs, 95.74 µs | 673.11 µs, 431.48 µs, 432.92 µs, 431.10 µs, 431.16 µs |
| `unhexlify-random-256` | 84.73 µs, 84.82 µs, 84.86 µs, 84.28 µs, 84.63 µs | 440.87 µs, 231.24 µs, 231.34 µs, 232.50 µs, 233.85 µs |
| `b2a_base64-random-256` | 217.94 µs, 217.72 µs, 217.30 µs, 381.15 µs, 217.10 µs | 313.87 µs, 347.57 µs, 349.82 µs, 312.14 µs, 330.72 µs |
| `a2b_base64_perm-random-16` | 711.28 µs, 718.51 µs, 1.256 ms, 697.16 µs, 691.67 µs | 370.09 µs, 365.95 µs, 365.95 µs, 365.95 µs, 398.32 µs |
| `a2b_base64_perm-ascii-4096` | 304.18 µs, 294.78 µs, 537.65 µs, 311.08 µs, 300.56 µs | 1.025 ms, 1.019 ms, 1.026 ms, 1.025 ms, 1.029 ms |
| `a2b_base64_strict-utf8-4096` | 310.60 µs, 578.99 µs, 305.33 µs, 309.05 µs, 295.97 µs | 1.037 ms, 1.013 ms, 1.010 ms, 1.005 ms, 1.016 ms |
| `a2b_base64_strict-nonprintable-4096` | 295.04 µs, 471.29 µs, 315.60 µs, 305.71 µs, 305.55 µs | 1.030 ms, 1.005 ms, 1.012 ms, 1.009 ms, 1.017 ms |
| `b2a_qp_text-random-256` | 1.141 ms, 574.27 µs, 575.18 µs, 581.13 µs, 579.66 µs | 748.29 µs, 748.62 µs, 774.85 µs, 762.16 µs, 752.20 µs |
| `b2a_qp_text-random-4096` | 1.478 ms, 1.438 ms, 1.417 ms, 1.388 ms, 1.454 ms | 1.485 ms, 1.483 ms, 1.486 ms, 2.603 ms, 1.491 ms |
| `b2a_qp_text-ascii-4096` | 1.309 ms, 1.333 ms, 2.302 ms, 1.364 ms, 1.345 ms | 1.668 ms, 1.673 ms, 1.754 ms, 1.672 ms, 1.720 ms |
| `a2b_qp-utf8-4096` | 154.32 µs, 219.75 µs, 137.00 µs, 220.20 µs, 176.77 µs | 353.23 µs, 370.26 µs, 369.37 µs, 371.29 µs, 368.03 µs |
| `a2b_qp_header-random-4096` | 150.51 µs, 151.01 µs, 167.17 µs, 237.81 µs, 196.84 µs | 356.12 µs, 353.24 µs, 355.16 µs, 374.41 µs, 356.47 µs |
| `a2b_qp_header-utf8-4096` | 136.37 µs, 201.19 µs, 246.09 µs, 200.69 µs, 144.79 µs | 367.92 µs, 370.54 µs, 364.90 µs, 376.02 µs, 402.12 µs |
| `a2b_qp_header-nonprintable-4096` | 137.10 µs, 162.54 µs, 221.52 µs, 183.54 µs, 156.63 µs | 355.34 µs, 355.12 µs, 355.21 µs, 359.19 µs, 357.74 µs |
| `a2b_uu-escaping-62` | 121.71 µs, 71.59 µs, 71.64 µs, 71.02 µs, 71.72 µs | 98.23 µs, 97.15 µs, 97.16 µs, 97.68 µs, 97.70 µs |
| `b2a_base64_nonl-random-4096` | 296.69 µs, 188.21 µs, 187.37 µs, 187.24 µs, 186.74 µs | 592.75 µs, 588.85 µs, 589.04 µs, 592.62 µs, 592.87 µs |

All correctness statuses are `exact`: every workload's output bytes were compared exactly against CPython 3.12.3 before timing, and the timing guard checksums and output lengths agreed between the Mojo and CPython drivers.
