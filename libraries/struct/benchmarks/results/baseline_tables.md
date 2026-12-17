# Struct benchmark tables

## Environment

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| Memory | 14.8 GiB |
| OS | Linux-7.0.0-28-generic-x86_64-with-glibc2.39 |
| Kernel | 7.0.0-28-generic |
| Architecture | x86_64 |
| Mojo | Mojo 1.2.0 (2016d0cd) |
| Mojo path | /mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo/.pixi/envs/default/bin/mojo |
| Mojo build | mojo build default flags (no extra optimization flags) |
| CPython | Python 3.12.3 |
| CPython path | /usr/bin/python3.12 |
| Pixi | unavailable in the benchmark shell; no solve/install performed |
| Workloads | 137 |
| Runs | 3 |
| Samples | 21 (7 per run) |
| Warm-ups per run | 5 |
| Correctness gate | all workloads validated against CPython 3.12.3 before timing |
| Mojo driver wall time | 18.9 s |
| CPython driver wall time | 21.5 s |
| Timestamp (UTC) | 2026-12-17T18:36:18.458979+00:00 |

## Category summary

| Category | Workloads | Median speedup | Min | Max | Mojo faster | CPython faster |
|---|---:|---:|---:|---:|---:|---:|
| `scalar_write` | 26 | 18.98× | 8.82× | 82.99× | 26 | 0 |
| `scalar_read` | 26 | 22.95× | 10.46× | 58.56× | 26 | 0 |
| `writer` | 15 | 10.60× | 0.08× | 93.14× | 13 | 2 |
| `reader` | 10 | 16.98× | 11.32× | 26.03× | 10 | 0 |
| `calcsize` | 3 | 0.59× | 0.29× | 1.60× | 1 | 2 |
| `format_construct` | 3 | 1.35× | 1.35× | 3.73× | 3 | 0 |
| `module_pack` | 6 | 0.52× | 0.41× | 0.58× | 0 | 6 |
| `format_pack` | 12 | 0.98× | 0.03× | 3.08× | 6 | 6 |
| `module_unpack` | 6 | 0.37× | 0.32× | 0.60× | 0 | 6 |
| `format_unpack` | 12 | 0.69× | 0.03× | 1.52× | 2 | 10 |
| `module_pack_into` | 3 | 0.85× | 0.66× | 0.86× | 0 | 3 |
| `format_pack_into` | 3 | 1.89× | 1.40× | 1.93× | 3 | 0 |
| `module_unpack_from` | 3 | 0.60× | 0.47× | 0.61× | 0 | 3 |
| `format_unpack_from` | 3 | 0.88× | 0.80× | 0.92× | 0 | 3 |
| `module_iter_unpack` | 3 | 0.62× | 0.55× | 0.91× | 0 | 3 |
| `format_iter_unpack` | 3 | 0.44× | 0.36× | 1.00× | 0 | 3 |

Speedup is CPython median ÷ Mojo median for the same workload; values above 1 mean Mojo is faster. Per-unit times are reported in the tables below.

### Stateless scalar writes (`write_*_at`) (`scalar_write`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `scalar-write-u8-little` | u8 (little) | 10000 | 174.6 ns/scalar (5.73 M/s) | 2.4 ns/scalar (423.82 M/s) | 74.00× | 41.6% | 3.0% |
| `scalar-write-u8-big` | u8 (big) | 10000 | 171.6 ns/scalar (5.83 M/s) | 2.4 ns/scalar (423.66 M/s) | 72.69× | 27.9% | 7.7% |
| `scalar-write-u16-little` | u16 (little) | 10000 | 156.4 ns/scalar (6.40 M/s) | 7.1 ns/scalar (140.40 M/s) | 21.95× | 25.9% | 28.7% |
| `scalar-write-u16-big` | u16 (big) | 10000 | 160.2 ns/scalar (6.24 M/s) | 7.9 ns/scalar (126.38 M/s) | 20.24× | 36.4% | 50.3% |
| `scalar-write-u32-little` | u32 (little) | 10000 | 169.3 ns/scalar (5.91 M/s) | 12.2 ns/scalar (82.27 M/s) | 13.93× | 28.9% | 34.4% |
| `scalar-write-u32-big` | u32 (big) | 10000 | 185.3 ns/scalar (5.40 M/s) | 9.6 ns/scalar (104.32 M/s) | 19.33× | 39.4% | 20.2% |
| `scalar-write-u64-little` | u64 (little) | 10000 | 167.1 ns/scalar (5.99 M/s) | 16.4 ns/scalar (61.08 M/s) | 10.20× | 26.0% | 17.5% |
| `scalar-write-u64-big` | u64 (big) | 10000 | 175.1 ns/scalar (5.71 M/s) | 16.0 ns/scalar (62.46 M/s) | 10.94× | 20.3% | 20.5% |
| `scalar-write-i8-little` | i8 (little) | 10000 | 184.1 ns/scalar (5.43 M/s) | 2.2 ns/scalar (450.82 M/s) | 82.99× | 46.7% | 10.8% |
| `scalar-write-i8-big` | i8 (big) | 10000 | 165.2 ns/scalar (6.05 M/s) | 2.6 ns/scalar (390.35 M/s) | 64.50× | 30.7% | 9.3% |
| `scalar-write-i16-little` | i16 (little) | 10000 | 193.6 ns/scalar (5.16 M/s) | 7.0 ns/scalar (142.91 M/s) | 27.67× | 54.0% | 26.8% |
| `scalar-write-i16-big` | i16 (big) | 10000 | 182.1 ns/scalar (5.49 M/s) | 7.2 ns/scalar (139.32 M/s) | 25.37× | 40.6% | 6.8% |
| `scalar-write-i32-little` | i32 (little) | 10000 | 191.1 ns/scalar (5.23 M/s) | 10.3 ns/scalar (97.51 M/s) | 18.63× | 45.4% | 13.8% |
| `scalar-write-i32-big` | i32 (big) | 10000 | 185.9 ns/scalar (5.38 M/s) | 10.4 ns/scalar (96.43 M/s) | 17.93× | 36.5% | 57.4% |
| `scalar-write-i64-little` | i64 (little) | 10000 | 176.5 ns/scalar (5.67 M/s) | 15.6 ns/scalar (64.00 M/s) | 11.29× | 30.0% | 50.0% |
| `scalar-write-i64-big` | i64 (big) | 10000 | 192.3 ns/scalar (5.20 M/s) | 18.9 ns/scalar (53.02 M/s) | 10.20× | 46.8% | 26.1% |
| `scalar-write-f16-little` | f16 (little) | 10000 | 147.1 ns/scalar (6.80 M/s) | 7.2 ns/scalar (138.03 M/s) | 20.30× | 72.4% | 28.4% |
| `scalar-write-f16-big` | f16 (big) | 10000 | 196.3 ns/scalar (5.09 M/s) | 7.3 ns/scalar (137.23 M/s) | 26.94× | 43.5% | 19.2% |
| `scalar-write-f32-little` | f32 (little) | 10000 | 148.7 ns/scalar (6.73 M/s) | 10.3 ns/scalar (96.89 M/s) | 14.40× | 25.4% | 57.1% |
| `scalar-write-f32-big` | f32 (big) | 10000 | 145.3 ns/scalar (6.88 M/s) | 10.2 ns/scalar (97.86 M/s) | 14.22× | 23.2% | 55.9% |
| `scalar-write-f64-little` | f64 (little) | 10000 | 158.6 ns/scalar (6.30 M/s) | 16.7 ns/scalar (60.02 M/s) | 9.52× | 27.8% | 44.6% |
| `scalar-write-f64-big` | f64 (big) | 10000 | 152.9 ns/scalar (6.54 M/s) | 17.3 ns/scalar (57.68 M/s) | 8.82× | 17.9% | 30.7% |
| `scalar-write-bool-little` | bool (little) | 10000 | 155.6 ns/scalar (6.43 M/s) | 2.4 ns/scalar (409.40 M/s) | 63.71× | 34.3% | 77.1% |
| `scalar-write-bool-big` | bool (big) | 10000 | 161.2 ns/scalar (6.20 M/s) | 2.5 ns/scalar (398.61 M/s) | 64.25× | 49.3% | 46.4% |
| `scalar-write-mixed-little` | mixed 5 fields | 5000 | 574.1 ns/record (1.74 M/s) | 61.2 ns/record (16.34 M/s) | 9.38× | 27.0% | 18.9% |
| `scalar-write-mixed-big` | mixed 5 fields | 5000 | 563.1 ns/record (1.78 M/s) | 61.1 ns/record (16.37 M/s) | 9.22× | 18.3% | 18.5% |

### Stateless scalar reads (`read_*_at`) (`scalar_read`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `scalar-read-u8-little` | u8 (little) | 10000 | 146.9 ns/scalar (6.81 M/s) | 2.9 ns/scalar (346.69 M/s) | 50.93× | 14.5% | 7.7% |
| `scalar-read-u8-big` | u8 (big) | 10000 | 141.8 ns/scalar (7.05 M/s) | 2.7 ns/scalar (375.80 M/s) | 53.30× | 11.9% | 11.4% |
| `scalar-read-u16-little` | u16 (little) | 10000 | 166.5 ns/scalar (6.01 M/s) | 6.2 ns/scalar (160.03 M/s) | 26.65× | 37.2% | 72.9% |
| `scalar-read-u16-big` | u16 (big) | 10000 | 161.5 ns/scalar (6.19 M/s) | 5.7 ns/scalar (175.60 M/s) | 28.35× | 21.4% | 54.8% |
| `scalar-read-u32-little` | u32 (little) | 10000 | 169.7 ns/scalar (5.89 M/s) | 7.8 ns/scalar (128.01 M/s) | 21.73× | 40.0% | 66.6% |
| `scalar-read-u32-big` | u32 (big) | 10000 | 203.1 ns/scalar (4.92 M/s) | 8.1 ns/scalar (123.38 M/s) | 25.06× | 21.7% | 18.9% |
| `scalar-read-u64-little` | u64 (little) | 10000 | 198.7 ns/scalar (5.03 M/s) | 17.7 ns/scalar (56.61 M/s) | 11.25× | 37.2% | 42.8% |
| `scalar-read-u64-big` | u64 (big) | 10000 | 167.3 ns/scalar (5.98 M/s) | 10.3 ns/scalar (96.77 M/s) | 16.19× | 60.6% | 25.9% |
| `scalar-read-i8-little` | i8 (little) | 10000 | 165.0 ns/scalar (6.06 M/s) | 2.8 ns/scalar (351.33 M/s) | 57.96× | 89.2% | 10.9% |
| `scalar-read-i8-big` | i8 (big) | 10000 | 161.4 ns/scalar (6.19 M/s) | 2.8 ns/scalar (350.95 M/s) | 56.66× | 45.7% | 9.9% |
| `scalar-read-i16-little` | i16 (little) | 10000 | 175.1 ns/scalar (5.71 M/s) | 6.5 ns/scalar (154.75 M/s) | 27.09× | 46.6% | 48.8% |
| `scalar-read-i16-big` | i16 (big) | 10000 | 150.2 ns/scalar (6.66 M/s) | 6.7 ns/scalar (150.34 M/s) | 22.58× | 45.1% | 15.9% |
| `scalar-read-i32-little` | i32 (little) | 10000 | 149.6 ns/scalar (6.68 M/s) | 8.2 ns/scalar (122.21 M/s) | 18.29× | 22.4% | 5.3% |
| `scalar-read-i32-big` | i32 (big) | 10000 | 189.0 ns/scalar (5.29 M/s) | 8.1 ns/scalar (123.44 M/s) | 23.33× | 32.0% | 70.7% |
| `scalar-read-i64-little` | i64 (little) | 10000 | 188.6 ns/scalar (5.30 M/s) | 18.0 ns/scalar (55.44 M/s) | 10.46× | 44.8% | 51.0% |
| `scalar-read-i64-big` | i64 (big) | 10000 | 207.4 ns/scalar (4.82 M/s) | 14.4 ns/scalar (69.66 M/s) | 14.44× | 57.4% | 48.9% |
| `scalar-read-f16-little` | f16 (little) | 10000 | 233.8 ns/scalar (4.28 M/s) | 7.1 ns/scalar (140.56 M/s) | 32.86× | 34.9% | 16.1% |
| `scalar-read-f16-big` | f16 (big) | 10000 | 176.3 ns/scalar (5.67 M/s) | 6.5 ns/scalar (154.10 M/s) | 27.17× | 36.9% | 20.8% |
| `scalar-read-f32-little` | f32 (little) | 10000 | 181.4 ns/scalar (5.51 M/s) | 8.1 ns/scalar (123.70 M/s) | 22.44× | 28.9% | 13.2% |
| `scalar-read-f32-big` | f32 (big) | 10000 | 173.7 ns/scalar (5.76 M/s) | 8.1 ns/scalar (123.96 M/s) | 21.54× | 28.7% | 14.7% |
| `scalar-read-f64-little` | f64 (little) | 10000 | 164.1 ns/scalar (6.09 M/s) | 11.6 ns/scalar (86.30 M/s) | 14.16× | 53.2% | 9.7% |
| `scalar-read-f64-big` | f64 (big) | 10000 | 162.7 ns/scalar (6.15 M/s) | 13.3 ns/scalar (75.28 M/s) | 12.24× | 19.4% | 40.3% |
| `scalar-read-bool-little` | bool (little) | 10000 | 179.4 ns/scalar (5.57 M/s) | 3.1 ns/scalar (326.39 M/s) | 58.56× | 38.4% | 17.4% |
| `scalar-read-bool-big` | bool (big) | 10000 | 144.9 ns/scalar (6.90 M/s) | 3.1 ns/scalar (326.08 M/s) | 47.26× | 28.2% | 16.1% |
| `scalar-read-mixed-little` | mixed 5 fields | 5000 | 929.3 ns/record (1.08 M/s) | 46.9 ns/record (21.32 M/s) | 19.81× | 11.8% | 13.7% |
| `scalar-read-mixed-big` | mixed 5 fields | 5000 | 877.3 ns/record (1.14 M/s) | 43.8 ns/record (22.85 M/s) | 20.04× | 26.8% | 15.0% |

### BinaryWriter workloads (`writer`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `writer-single-u32-little` | small × 1 | 10000 | 272.9 ns/scalar (3.66 M/s) | 2.9 ns/scalar (341.34 M/s) | 93.14× | 66.0% | 2.7% |
| `writer-repeated-u16-little` | small × 1000 | 20 | 81.7 ns/scalar (12.25 M/s) | 1.2 ns/scalar (808.83 M/s) | 66.05× | 30.2% | 5.9% |
| `writer-mixed-sensor-little` | small × 1000 | 10 | 608.8 ns/record (1.64 M/s) | 35.9 ns/record (27.82 M/s) | 16.94× | 20.1% | 11.0% |
| `writer-single-u32-big` | small × 1 | 10000 | 241.8 ns/scalar (4.14 M/s) | 3.4 ns/scalar (297.42 M/s) | 71.91× | 15.4% | 21.1% |
| `writer-repeated-u16-big` | small × 1000 | 20 | 75.4 ns/scalar (13.27 M/s) | 1.2 ns/scalar (828.67 M/s) | 62.44× | 30.9% | 94.7% |
| `writer-mixed-sensor-big` | small × 1000 | 10 | 621.0 ns/record (1.61 M/s) | 38.6 ns/record (25.88 M/s) | 16.07× | 41.5% | 15.6% |
| `writer-bulk-bytes-1k` | medium (1024 B input) | 2 | 0.2 ns/byte (4.54 GB/s) | 0.7 ns/byte (1.37 GB/s) | 0.30× | 43.7% | 56.0% |
| `writer-bulk-bytes-64k` | large (65536 B input) | 2 | 0.0 ns/byte (21.55 GB/s) | 0.6 ns/byte (1.75 GB/s) | 0.08× | 33.6% | 47.1% |
| `writer-zeros-1k` | medium (0 B input) | 2 | 0.2 ns/byte (4.90 GB/s) | 0.0 ns/byte (73.09 GB/s) | 14.91× | 27.5% | 64.1% |
| `writer-construct-small-default` | small × 1 | 500 | 621.8 ns/record (1.61 M/s) | 191.5 ns/record (5.22 M/s) | 3.25× | 13.5% | 21.9% |
| `writer-construct-small-cap` | small × 1 | 500 | 632.4 ns/record (1.58 M/s) | 59.6 ns/record (16.77 M/s) | 10.60× | 20.1% | 9.7% |
| `writer-construct-medium-default` | medium × 1 | 100 | 2.7 µs/record (372.7 k/s) | 359.4 ns/record (2.78 M/s) | 7.47× | 30.3% | 7.8% |
| `writer-construct-medium-cap` | medium × 1 | 100 | 1.9 µs/record (525.2 k/s) | 182.7 ns/record (5.47 M/s) | 10.42× | 40.6% | 8.4% |
| `writer-construct-large-default` | large × 1 | 20 | 8.3 µs/record (121.0 k/s) | 925.2 ns/record (1.08 M/s) | 8.93× | 34.7% | 17.8% |
| `writer-construct-large-cap` | large × 1 | 20 | 6.7 µs/record (150.0 k/s) | 663.8 ns/record (1.51 M/s) | 10.05× | 54.6% | 16.6% |

### BinaryReader workloads (`reader`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `reader-single-u32-little` | small × 1 | 10000 | 215.5 ns/scalar (4.64 M/s) | 8.3 ns/scalar (120.78 M/s) | 26.03× | 17.1% | 16.0% |
| `reader-repeated-u16-little` | small × 1000 | 20 | 155.0 ns/scalar (6.45 M/s) | 6.4 ns/scalar (156.53 M/s) | 24.26× | 20.2% | 38.9% |
| `reader-single-u32-big` | small × 1 | 10000 | 222.2 ns/scalar (4.50 M/s) | 9.0 ns/scalar (111.45 M/s) | 24.77× | 22.5% | 62.7% |
| `reader-repeated-u16-big` | small × 1000 | 20 | 141.5 ns/scalar (7.07 M/s) | 8.0 ns/scalar (125.52 M/s) | 17.76× | 18.6% | 49.6% |
| `reader-mixed-sensor-small` | small × 100 | 20 | 1.0 µs/record (995.2 k/s) | 67.3 ns/record (14.85 M/s) | 14.92× | 20.3% | 15.7% |
| `reader-mixed-sensor-medium` | medium × 10000 | 1 | 1.1 µs/record (874.9 k/s) | 74.9 ns/record (13.35 M/s) | 15.26× | 13.9% | 22.7% |
| `reader-mixed-sensor-large` | large × 100000 | 1 | 1.1 µs/record (881.7 k/s) | 85.4 ns/record (11.71 M/s) | 13.28× | 8.0% | 29.1% |
| `reader-mixed-sensor-medium-big` | medium × 10000 | 1 | 1.2 µs/record (858.6 k/s) | 71.9 ns/record (13.91 M/s) | 16.20× | 9.6% | 47.6% |
| `reader-cursor-seek-reset` | small × 1000 | 20 | 100.6 ns/iter (9.94 M/s) | 8.9 ns/iter (112.53 M/s) | 11.32× | 27.4% | 18.9% |
| `reader-remaining-end` | small × 1000 | 20 | 77.1 ns/iter (12.98 M/s) | 3.9 ns/iter (255.73 M/s) | 19.71× | 31.2% | 34.2% |

### Format size calculation (`calcsize`) (`calcsize`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `calcsize-sensor` | '>QffffB' | 2000 | 103.4 ns/parse (9.67 M/s) | 174.8 ns/parse (5.72 M/s) | 0.59× | 30.8% | 9.7% |
| `calcsize-telemetry` | '>QhHff4s3p?xI' | 2000 | 67.6 ns/parse (14.80 M/s) | 231.4 ns/parse (4.32 M/s) | 0.29× | 68.1% | 31.0% |
| `calcsize-large-record` | '>32d' | 2000 | 72.8 ns/parse (13.74 M/s) | 45.5 ns/parse (21.98 M/s) | 1.60× | 25.4% | 23.0% |

### Format construction (`StructFormat`) (`format_construct`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `format-construct-sensor` | '>QffffB' | 2000 | 246.6 ns/parse (4.05 M/s) | 182.3 ns/parse (5.49 M/s) | 1.35× | 23.2% | 26.6% |
| `format-construct-telemetry` | '>QhHff4s3p?xI' | 2000 | 294.7 ns/parse (3.39 M/s) | 219.0 ns/parse (4.57 M/s) | 1.35× | 35.7% | 29.1% |
| `format-construct-large-record` | '>32d' | 2000 | 186.8 ns/parse (5.35 M/s) | 50.1 ns/parse (19.97 M/s) | 3.73× | 26.9% | 61.6% |

### Module-level `pack` (parses each call) (`module_pack`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-module-pack-small` | small × 100 | 50 | 198.0 ns/record (5.05 M/s) | 385.2 ns/record (2.60 M/s) | 0.51× | 20.2% | 30.5% |
| `record-sensor-module-pack-medium` | medium × 10000 | 1 | 248.2 ns/record (4.03 M/s) | 448.7 ns/record (2.23 M/s) | 0.55× | 30.4% | 39.9% |
| `record-sensor-module-pack-large` | large × 100000 | 1 | 239.3 ns/record (4.18 M/s) | 448.5 ns/record (2.23 M/s) | 0.53× | 16.9% | 23.2% |
| `record-telemetry-module-pack-medium` | medium × 10000 | 1 | 250.6 ns/record (3.99 M/s) | 607.7 ns/record (1.65 M/s) | 0.41× | 29.9% | 15.4% |
| `record-large-record-module-pack-medium` | medium × 10000 | 1 | 455.3 ns/record (2.20 M/s) | 781.3 ns/record (1.28 M/s) | 0.58× | 12.7% | 23.5% |
| `record-all-widths-module-pack-small` | small × 100 | 50 | 328.5 ns/record (3.04 M/s) | 713.1 ns/record (1.40 M/s) | 0.46× | 22.5% | 19.6% |

### Reusable `StructFormat.pack` (`format_pack`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-format-pack-small` | small × 100 | 50 | 181.8 ns/record (5.50 M/s) | 233.4 ns/record (4.28 M/s) | 0.78× | 11.4% | 38.2% |
| `record-sensor-format-pack-medium` | medium × 10000 | 1 | 223.1 ns/record (4.48 M/s) | 219.0 ns/record (4.57 M/s) | 1.02× | 21.1% | 34.9% |
| `record-sensor-format-pack-large` | large × 100000 | 1 | 222.5 ns/record (4.50 M/s) | 237.5 ns/record (4.21 M/s) | 0.94× | 11.9% | 26.0% |
| `record-telemetry-format-pack-medium` | medium × 10000 | 1 | 242.4 ns/record (4.13 M/s) | 309.1 ns/record (3.24 M/s) | 0.78× | 34.6% | 27.9% |
| `record-large-record-format-pack-medium` | medium × 10000 | 1 | 441.5 ns/record (2.26 M/s) | 799.2 ns/record (1.25 M/s) | 0.55× | 17.6% | 18.2% |
| `record-all-widths-format-pack-small` | small × 100 | 50 | 273.9 ns/record (3.65 M/s) | 407.6 ns/record (2.45 M/s) | 0.67× | 36.2% | 19.3% |
| `strings-fixed-pack` | '>4s' | 10 | 163.9 ns/record (6.10 M/s) | 53.2 ns/record (18.81 M/s) | 3.08× | 28.3% | 11.9% |
| `strings-large-pack` | '>4096s' | 2 | 387.2 ns/record (2.58 M/s) | 12.1 µs/record (82.8 k/s) | 0.03× | 41.0% | 15.2% |
| `strings-pascal-pack` | '>8p' | 10 | 152.4 ns/record (6.56 M/s) | 66.1 ns/record (15.12 M/s) | 2.30× | 40.9% | 16.5% |
| `strings-chars-pack` | '>3c' | 10 | 170.2 ns/record (5.88 M/s) | 67.1 ns/record (14.89 M/s) | 2.53× | 17.5% | 41.1% |
| `strings-padding-pack` | '>x3xi2h' | 10 | 231.1 ns/record (4.33 M/s) | 120.4 ns/record (8.31 M/s) | 1.92× | 33.3% | 16.2% |
| `strings-mixed-pack` | '>2h4s3p?xI' | 10 | 223.2 ns/record (4.48 M/s) | 165.3 ns/record (6.05 M/s) | 1.35× | 30.2% | 41.8% |

### Module-level `unpack` (parses each call) (`module_unpack`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-module-unpack-small` | small × 100 | 50 | 162.2 ns/record (6.16 M/s) | 470.4 ns/record (2.13 M/s) | 0.34× | 22.8% | 45.5% |
| `record-sensor-module-unpack-medium` | medium × 10000 | 1 | 157.8 ns/record (6.34 M/s) | 445.8 ns/record (2.24 M/s) | 0.35× | 15.7% | 34.5% |
| `record-sensor-module-unpack-large` | large × 100000 | 1 | 174.8 ns/record (5.72 M/s) | 462.1 ns/record (2.16 M/s) | 0.38× | 20.0% | 9.3% |
| `record-telemetry-module-unpack-medium` | medium × 10000 | 1 | 220.6 ns/record (4.53 M/s) | 686.4 ns/record (1.46 M/s) | 0.32× | 39.5% | 15.8% |
| `record-large-record-module-unpack-medium` | medium × 10000 | 1 | 468.3 ns/record (2.14 M/s) | 778.6 ns/record (1.28 M/s) | 0.60× | 20.1% | 15.0% |
| `record-all-widths-module-unpack-small` | small × 100 | 50 | 284.7 ns/record (3.51 M/s) | 651.6 ns/record (1.53 M/s) | 0.44× | 26.8% | 18.1% |

### Reusable `StructFormat.unpack` (`format_unpack`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-format-unpack-small` | small × 100 | 50 | 153.3 ns/record (6.52 M/s) | 257.4 ns/record (3.89 M/s) | 0.60× | 15.6% | 61.0% |
| `record-sensor-format-unpack-medium` | medium × 10000 | 1 | 155.2 ns/record (6.44 M/s) | 218.9 ns/record (4.57 M/s) | 0.71× | 19.1% | 35.2% |
| `record-sensor-format-unpack-large` | large × 100000 | 1 | 169.3 ns/record (5.91 M/s) | 249.1 ns/record (4.01 M/s) | 0.68× | 8.6% | 16.5% |
| `record-telemetry-format-unpack-medium` | medium × 10000 | 1 | 192.3 ns/record (5.20 M/s) | 365.4 ns/record (2.74 M/s) | 0.53× | 9.2% | 17.7% |
| `record-large-record-format-unpack-medium` | medium × 10000 | 1 | 525.2 ns/record (1.90 M/s) | 665.7 ns/record (1.50 M/s) | 0.79× | 20.9% | 27.2% |
| `record-all-widths-format-unpack-small` | small × 100 | 50 | 284.1 ns/record (3.52 M/s) | 372.2 ns/record (2.69 M/s) | 0.76× | 53.1% | 20.8% |
| `strings-fixed-unpack` | '>4s' | 10 | 135.7 ns/record (7.37 M/s) | 97.7 ns/record (10.23 M/s) | 1.39× | 22.5% | 51.5% |
| `strings-large-unpack` | '>4096s' | 2 | 179.9 ns/record (5.56 M/s) | 6.1 µs/record (163.3 k/s) | 0.03× | 11.4% | 14.2% |
| `strings-pascal-unpack` | '>8p' | 10 | 124.2 ns/record (8.05 M/s) | 81.8 ns/record (12.22 M/s) | 1.52× | 39.7% | 14.5% |
| `strings-chars-unpack` | '>3c' | 10 | 117.5 ns/record (8.51 M/s) | 190.0 ns/record (5.26 M/s) | 0.62× | 20.2% | 23.8% |
| `strings-padding-unpack` | '>x3xi2h' | 10 | 121.6 ns/record (8.22 M/s) | 158.6 ns/record (6.31 M/s) | 0.77× | 28.3% | 34.6% |
| `strings-mixed-unpack` | '>2h4s3p?xI' | 10 | 183.2 ns/record (5.46 M/s) | 285.4 ns/record (3.50 M/s) | 0.64× | 23.8% | 29.0% |

### Module-level `pack_into` (parses each call) (`module_pack_into`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-module-pack-into-small` | small × 100 @ +8 | 50 | 318.1 ns/record (3.14 M/s) | 485.3 ns/record (2.06 M/s) | 0.66× | 25.9% | 29.2% |
| `record-sensor-module-pack-into-medium` | medium × 10000 @ +8 | 1 | 341.5 ns/record (2.93 M/s) | 404.1 ns/record (2.47 M/s) | 0.85× | 18.3% | 40.9% |
| `record-sensor-module-pack-into-large` | large × 100000 @ +8 | 1 | 363.7 ns/record (2.75 M/s) | 421.8 ns/record (2.37 M/s) | 0.86× | 16.1% | 20.9% |

### Reusable `StructFormat.pack_into` (`format_pack_into`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-format-pack-into-small` | small × 100 @ +8 | 50 | 337.2 ns/record (2.97 M/s) | 240.2 ns/record (4.16 M/s) | 1.40× | 40.6% | 31.0% |
| `record-sensor-format-pack-into-medium` | medium × 10000 @ +8 | 1 | 361.9 ns/record (2.76 M/s) | 191.5 ns/record (5.22 M/s) | 1.89× | 23.6% | 27.4% |
| `record-sensor-format-pack-into-large` | large × 100000 @ +8 | 1 | 400.5 ns/record (2.50 M/s) | 207.5 ns/record (4.82 M/s) | 1.93× | 12.3% | 26.6% |

### Module-level `unpack_from` (parses each call) (`module_unpack_from`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-module-unpack-from-small` | small × 100 @ +8 | 50 | 204.8 ns/record (4.88 M/s) | 433.8 ns/record (2.31 M/s) | 0.47× | 18.3% | 37.1% |
| `record-sensor-module-unpack-from-medium` | medium × 10000 @ +8 | 1 | 285.8 ns/record (3.50 M/s) | 465.7 ns/record (2.15 M/s) | 0.61× | 23.3% | 33.6% |
| `record-sensor-module-unpack-from-large` | large × 100000 @ +8 | 1 | 266.4 ns/record (3.75 M/s) | 446.6 ns/record (2.24 M/s) | 0.60× | 11.6% | 20.4% |

### Reusable `StructFormat.unpack_from` (`format_unpack_from`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-format-unpack-from-small` | small × 100 @ +8 | 50 | 186.0 ns/record (5.38 M/s) | 211.2 ns/record (4.73 M/s) | 0.88× | 40.9% | 26.9% |
| `record-sensor-format-unpack-from-medium` | medium × 10000 @ +8 | 1 | 203.4 ns/record (4.92 M/s) | 255.5 ns/record (3.91 M/s) | 0.80× | 30.3% | 29.6% |
| `record-sensor-format-unpack-from-large` | large × 100000 @ +8 | 1 | 246.4 ns/record (4.06 M/s) | 267.7 ns/record (3.74 M/s) | 0.92× | 9.6% | 54.9% |

### Module-level eager `iter_unpack` (parses each call) (`module_iter_unpack`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-module-iter-unpack-small` | small × 100 | 20 | 153.1 ns/record (6.53 M/s) | 277.6 ns/record (3.60 M/s) | 0.55× | 33.6% | 73.9% |
| `record-sensor-module-iter-unpack-medium` | medium × 10000 | 1 | 250.0 ns/record (4.00 M/s) | 402.9 ns/record (2.48 M/s) | 0.62× | 21.7% | 52.2% |
| `record-sensor-module-iter-unpack-large` | large × 100000 | 1 | 381.7 ns/record (2.62 M/s) | 418.5 ns/record (2.39 M/s) | 0.91× | 5.5% | 16.8% |

### Reusable `StructFormat.iter_unpack` (`format_iter_unpack`)

| Workload | Size / format | Iterations | CPython | Mojo | Speedup | CPython IQR/med | Mojo IQR/med |
|---|---|---:|---:|---:|---:|---:|---:|
| `record-sensor-format-iter-unpack-small` | small × 100 | 20 | 101.7 ns/record (9.83 M/s) | 283.1 ns/record (3.53 M/s) | 0.36× | 46.5% | 83.3% |
| `record-sensor-format-iter-unpack-medium` | medium × 10000 | 1 | 211.9 ns/record (4.72 M/s) | 477.9 ns/record (2.09 M/s) | 0.44× | 43.5% | 47.2% |
| `record-sensor-format-iter-unpack-large` | large × 100000 | 1 | 397.0 ns/record (2.52 M/s) | 398.8 ns/record (2.51 M/s) | 1.00× | 9.8% | 14.5% |

## Parsing vs reusable execution

Module-level functions parse the format on every call; reusable `StructFormat` objects parse once. The ratio is the module-level time divided by the reusable-object time (same implementation, same data).

| Format / workload | Module CPython | Reusable CPython | Ratio | Module Mojo | Reusable Mojo | Ratio |
|---|---:|---:|---:|---:|---:|---:|
| `record-all-widths-module-pack-small` | 328.5 ns | 273.9 ns | 1.20× | 713.1 ns | 407.6 ns | 1.75× |
| `record-all-widths-module-unpack-small` | 284.7 ns | 284.1 ns | 1.00× | 651.6 ns | 372.2 ns | 1.75× |
| `record-large-record-module-pack-medium` | 455.3 ns | 441.5 ns | 1.03× | 781.3 ns | 799.2 ns | 0.98× |
| `record-large-record-module-unpack-medium` | 468.3 ns | 525.2 ns | 0.89× | 778.6 ns | 665.7 ns | 1.17× |
| `record-sensor-module-iter-unpack-large` | 381.7 ns | 397.0 ns | 0.96× | 418.5 ns | 398.8 ns | 1.05× |
| `record-sensor-module-iter-unpack-medium` | 250.0 ns | 211.9 ns | 1.18× | 402.9 ns | 477.9 ns | 0.84× |
| `record-sensor-module-iter-unpack-small` | 153.1 ns | 101.7 ns | 1.51× | 277.6 ns | 283.1 ns | 0.98× |
| `record-sensor-module-pack-into-large` | 363.7 ns | 400.5 ns | 0.91× | 421.8 ns | 207.5 ns | 2.03× |
| `record-sensor-module-pack-into-medium` | 341.5 ns | 361.9 ns | 0.94× | 404.1 ns | 191.5 ns | 2.11× |
| `record-sensor-module-pack-into-small` | 318.1 ns | 337.2 ns | 0.94× | 485.3 ns | 240.2 ns | 2.02× |
| `record-sensor-module-pack-large` | 239.3 ns | 222.5 ns | 1.08× | 448.5 ns | 237.5 ns | 1.89× |
| `record-sensor-module-pack-medium` | 248.2 ns | 223.1 ns | 1.11× | 448.7 ns | 219.0 ns | 2.05× |
| `record-sensor-module-pack-small` | 198.0 ns | 181.8 ns | 1.09× | 385.2 ns | 233.4 ns | 1.65× |
| `record-sensor-module-unpack-from-large` | 266.4 ns | 246.4 ns | 1.08× | 446.6 ns | 267.7 ns | 1.67× |
| `record-sensor-module-unpack-from-medium` | 285.8 ns | 203.4 ns | 1.41× | 465.7 ns | 255.5 ns | 1.82× |
| `record-sensor-module-unpack-from-small` | 204.8 ns | 186.0 ns | 1.10× | 433.8 ns | 211.2 ns | 2.05× |
| `record-sensor-module-unpack-large` | 174.8 ns | 169.3 ns | 1.03× | 462.1 ns | 249.1 ns | 1.86× |
| `record-sensor-module-unpack-medium` | 157.8 ns | 155.2 ns | 1.02× | 445.8 ns | 218.9 ns | 2.04× |
| `record-sensor-module-unpack-small` | 162.2 ns | 153.3 ns | 1.06× | 470.4 ns | 257.4 ns | 1.83× |
| `record-telemetry-module-pack-medium` | 250.6 ns | 242.4 ns | 1.03× | 607.7 ns | 309.1 ns | 1.97× |
| `record-telemetry-module-unpack-medium` | 220.6 ns | 192.3 ns | 1.15× | 686.4 ns | 365.4 ns | 1.88× |

## Scaling analysis (sensor record `>QffffB`, 22 bytes)

Per-record time is pooled median ÷ (iterations × records per iteration). Growth shows the ratio to the previous (smaller) dataset size.

### `format_iter_unpack`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 101.7 ns | 283.1 ns | 0.36× | — | — |
| 10000 | 211.9 ns | 477.9 ns | 0.44× | 2.08× | 1.69× |
| 100000 | 397.0 ns | 398.8 ns | 1.00× | 1.87× | 0.83× |

### `format_pack`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 181.8 ns | 233.4 ns | 0.78× | — | — |
| 10000 | 223.1 ns | 219.0 ns | 1.02× | 1.23× | 0.94× |
| 100000 | 222.5 ns | 237.5 ns | 0.94× | 1.00× | 1.08× |

### `format_pack_into`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 337.2 ns | 240.2 ns | 1.40× | — | — |
| 10000 | 361.9 ns | 191.5 ns | 1.89× | 1.07× | 0.80× |
| 100000 | 400.5 ns | 207.5 ns | 1.93× | 1.11× | 1.08× |

### `format_unpack`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 153.3 ns | 257.4 ns | 0.60× | — | — |
| 10000 | 155.2 ns | 218.9 ns | 0.71× | 1.01× | 0.85× |
| 100000 | 169.3 ns | 249.1 ns | 0.68× | 1.09× | 1.14× |

### `format_unpack_from`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 186.0 ns | 211.2 ns | 0.88× | — | — |
| 10000 | 203.4 ns | 255.5 ns | 0.80× | 1.09× | 1.21× |
| 100000 | 246.4 ns | 267.7 ns | 0.92× | 1.21× | 1.05× |

### `module_iter_unpack`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 153.1 ns | 277.6 ns | 0.55× | — | — |
| 10000 | 250.0 ns | 402.9 ns | 0.62× | 1.63× | 1.45× |
| 100000 | 381.7 ns | 418.5 ns | 0.91× | 1.53× | 1.04× |

### `module_pack`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 198.0 ns | 385.2 ns | 0.51× | — | — |
| 10000 | 248.2 ns | 448.7 ns | 0.55× | 1.25× | 1.17× |
| 100000 | 239.3 ns | 448.5 ns | 0.53× | 0.96× | 1.00× |

### `module_pack_into`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 318.1 ns | 485.3 ns | 0.66× | — | — |
| 10000 | 341.5 ns | 404.1 ns | 0.85× | 1.07× | 0.83× |
| 100000 | 363.7 ns | 421.8 ns | 0.86× | 1.07× | 1.04× |

### `module_unpack`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 162.2 ns | 470.4 ns | 0.34× | — | — |
| 10000 | 157.8 ns | 445.8 ns | 0.35× | 0.97× | 0.95× |
| 100000 | 174.8 ns | 462.1 ns | 0.38× | 1.11× | 1.04× |

### `module_unpack_from`

| Records / call | CPython / record | Mojo / record | Speedup | CPython growth | Mojo growth |
|---:|---:|---:|---:|---:|---:|
| 100 | 204.8 ns | 433.8 ns | 0.47× | — | — |
| 10000 | 285.8 ns | 465.7 ns | 0.61× | 1.40× | 1.07× |
| 100000 | 266.4 ns | 446.6 ns | 0.60× | 0.93× | 0.96× |

## Process-level peak RSS

Each figure is the peak resident set size of one full driver process (`resource.getrusage(RUSAGE_CHILDREN).ru_maxrss`, KiB) running the complete dataset. It is a whole-process high-water mark, not per-workload memory.

| Implementation | Peak RSS |
|---|---:|
| mojo | 67.6 MiB |
| python | 68.7 MiB |

Process-level peak RSS for a complete timing-driver run (all 137 workloads). It is a whole-process high-water mark, not per-workload allocation and not directly comparable between allocators; each implementation was launched as the only child of a fresh measure_memory.py process.

## Measurement stability

Each workload was measured in independent driver runs (one process per run). The table lists workloads whose per-run medians vary by more than 1.5×, which indicates CPU-frequency, scheduling, or interpreter GC outliers rather than a different algorithm. Headline medians pool all samples.

| Workload | CPython run medians | Mojo run medians |
|---|---|---|
| `scalar-write-u16-little` | 1.47 ms, 1.43 ms, 1.83 ms | 63.3 µs, 71.2 µs, 95.9 µs |
| `scalar-read-u16-little` | 2.19 ms, 1.41 ms, 1.64 ms | 56.3 µs, 62.5 µs, 103.4 µs |
| `scalar-write-u16-big` | 1.50 ms, 1.38 ms, 1.97 ms | 65.6 µs, 79.1 µs, 112.4 µs |
| `scalar-read-u16-big` | 1.48 ms, 1.61 ms, 1.67 ms | 54.1 µs, 56.9 µs, 87.8 µs |
| `scalar-write-u32-little` | 1.50 ms, 1.97 ms, 1.72 ms | 92.0 µs, 126.5 µs, 143.6 µs |
| `scalar-read-u32-little` | 1.38 ms, 1.66 ms, 2.18 ms | 72.5 µs, 78.1 µs, 124.5 µs |
| `scalar-write-u32-big` | 1.47 ms, 1.85 ms, 2.39 ms | 85.3 µs, 117.4 µs, 94.1 µs |
| `scalar-read-u64-little` | 1.64 ms, 1.99 ms, 2.52 ms | 107.3 µs, 181.4 µs, 187.3 µs |
| `scalar-read-u64-big` | 1.54 ms, 1.61 ms, 2.59 ms | 96.3 µs, 125.8 µs, 103.3 µs |
| `scalar-write-i8-little` | 1.64 ms, 1.62 ms, 2.56 ms | 20.8 µs, 23.2 µs, 22.2 µs |
| `scalar-read-i8-little` | 1.24 ms, 1.65 ms, 2.90 ms | 25.4 µs, 32.3 µs, 28.5 µs |
| `scalar-read-i8-big` | 1.69 ms, 1.45 ms, 2.20 ms | 25.4 µs, 31.3 µs, 28.5 µs |
| `scalar-write-i16-little` | 1.54 ms, 1.51 ms, 2.29 ms | 57.9 µs, 93.2 µs, 70.0 µs |
| `scalar-read-i16-little` | 1.38 ms, 1.71 ms, 2.41 ms | 61.8 µs, 98.8 µs, 64.6 µs |
| `scalar-write-i16-big` | 1.42 ms, 1.87 ms, 2.32 ms | 69.8 µs, 74.7 µs, 71.8 µs |
| `scalar-read-i16-big` | 1.30 ms, 1.43 ms, 2.23 ms | 54.4 µs, 66.5 µs, 67.8 µs |
| `scalar-write-i32-little` | 1.40 ms, 1.88 ms, 2.27 ms | 96.6 µs, 102.6 µs, 107.6 µs |
| `scalar-read-i32-little` | 1.34 ms, 1.46 ms, 2.49 ms | 76.2 µs, 111.3 µs, 81.8 µs |
| `scalar-write-i32-big` | 1.48 ms, 1.68 ms, 2.50 ms | 88.3 µs, 160.1 µs, 103.7 µs |
| `scalar-read-i32-big` | 1.38 ms, 1.70 ms, 2.10 ms | 73.4 µs, 136.4 µs, 77.6 µs |
| `scalar-write-i64-little` | 1.53 ms, 1.76 ms, 2.16 ms | 148.7 µs, 225.9 µs, 141.7 µs |
| `scalar-read-i64-little` | 1.50 ms, 1.64 ms, 2.56 ms | 180.4 µs, 199.4 µs, 104.0 µs |
| `scalar-read-i64-big` | 1.58 ms, 1.86 ms, 2.90 ms | 98.0 µs, 143.6 µs, 186.1 µs |
| `scalar-write-f16-little` | 1.46 ms, 1.40 ms, 2.64 ms | 111.8 µs, 72.6 µs, 68.1 µs |
| `scalar-read-f16-little` | 1.47 ms, 2.46 ms, 2.62 ms | 62.3 µs, 73.7 µs, 62.8 µs |
| `scalar-write-f16-big` | 1.43 ms, 2.07 ms, 2.38 ms | 60.1 µs, 72.9 µs, 87.1 µs |
| `scalar-write-f32-little` | 1.28 ms, 1.54 ms, 1.60 ms | 94.9 µs, 155.8 µs, 103.2 µs |
| `scalar-write-f32-big` | 1.35 ms, 1.38 ms, 1.67 ms | 87.3 µs, 102.2 µs, 154.5 µs |
| `scalar-write-f64-little` | 1.23 ms, 1.59 ms, 1.67 ms | 135.3 µs, 209.6 µs, 176.1 µs |
| `scalar-read-f64-little` | 1.45 ms, 1.72 ms, 2.22 ms | 115.9 µs, 111.5 µs, 118.8 µs |
| `scalar-write-bool-little` | 1.35 ms, 1.56 ms, 1.56 ms | 22.0 µs, 24.4 µs, 40.9 µs |
| `scalar-read-bool-little` | 1.32 ms, 2.27 ms, 1.79 ms | 26.9 µs, 32.2 µs, 30.6 µs |
| `scalar-write-bool-big` | 1.39 ms, 2.35 ms, 1.68 ms | 22.0 µs, 44.1 µs, 25.1 µs |
| `scalar-read-bool-big` | 1.30 ms, 2.24 ms, 1.46 ms | 26.9 µs, 34.9 µs, 30.7 µs |
| `scalar-read-mixed-little` | 4.03 ms, 4.76 ms, 4.81 ms | 221.7 µs, 238.8 µs, 338.9 µs |
| `writer-single-u32-little` | 2.26 ms, 2.71 ms, 4.39 ms | 27.3 µs, 28.7 µs, 29.4 µs |
| `writer-repeated-u16-big` | 1.35 ms, 1.52 ms, 1.82 ms | 22.9 µs, 24.1 µs, 47.8 µs |
| `writer-mixed-sensor-big` | 6.09 ms, 9.20 ms, 5.54 ms | 343.9 µs, 409.2 µs, 424.7 µs |
| `writer-bulk-bytes-1k` | 393.0 µs, 589.9 µs, 420.2 µs | 990.0 µs, 1.81 ms, 1.73 ms |
| `writer-bulk-bytes-64k` | 125.4 µs, 96.3 µs, 87.3 µs | 982.4 µs, 1.34 ms, 1.58 ms |
| `writer-zeros-1k` | 391.7 µs, 498.5 µs, 468.8 µs | 23.4 µs, 42.5 µs, 28.0 µs |
| `writer-construct-medium-default` | 281.0 µs, 286.0 µs, 187.6 µs | 33.8 µs, 35.8 µs, 36.8 µs |
| `writer-construct-medium-cap` | 181.7 µs, 274.9 µs, 184.7 µs | 15.3 µs, 18.3 µs, 18.4 µs |
| `writer-construct-large-default` | 132.3 µs, 218.5 µs, 165.3 µs | 15.3 µs, 18.5 µs, 18.6 µs |
| `writer-construct-large-cap` | 118.3 µs, 137.0 µs, 212.4 µs | 11.3 µs, 13.3 µs, 13.5 µs |
| `reader-single-u32-big` | 2.17 ms, 2.22 ms, 2.85 ms | 70.9 µs, 129.0 µs, 89.7 µs |
| `reader-repeated-u16-big` | 2.81 ms, 3.20 ms, 2.83 ms | 110.7 µs, 159.3 µs, 197.2 µs |
| `reader-mixed-sensor-medium-big` | 11.27 ms, 12.81 ms, 11.59 ms | 622.1 µs, 1.00 ms, 857.0 µs |
| `record-sensor-format-pack-small` | 887.8 µs, 1.01 ms, 912.2 µs | 858.7 µs, 1.49 ms, 1.20 ms |
| `record-sensor-module-unpack-small` | 796.4 µs, 951.8 µs, 811.1 µs | 1.65 ms, 2.56 ms, 2.94 ms |
| `record-sensor-format-unpack-small` | 691.5 µs, 697.7 µs, 836.3 µs | 849.8 µs, 1.66 ms, 1.51 ms |
| `record-sensor-module-pack-medium` | 2.22 ms, 2.37 ms, 2.60 ms | 3.46 ms, 5.27 ms, 4.69 ms |
| `record-sensor-module-unpack-medium` | 1.42 ms, 1.51 ms, 1.96 ms | 3.32 ms, 4.56 ms, 5.04 ms |
| `record-sensor-module-pack-into-medium` | 3.55 ms, 3.36 ms, 3.82 ms | 3.36 ms, 5.07 ms, 4.04 ms |
| `record-sensor-format-unpack-from-large` | 26.43 ms, 23.32 ms, 24.18 ms | 39.99 ms, 26.77 ms, 22.73 ms |
| `record-sensor-module-iter-unpack-small` | 335.2 µs, 219.7 µs, 306.3 µs | 849.2 µs, 451.3 µs, 403.6 µs |
| `record-sensor-format-iter-unpack-small` | 293.3 µs, 189.0 µs, 193.0 µs | 880.3 µs, 566.2 µs, 396.1 µs |
| `record-sensor-module-iter-unpack-medium` | 2.45 ms, 2.45 ms, 2.51 ms | 5.71 ms, 3.67 ms, 3.67 ms |
| `record-sensor-format-iter-unpack-medium` | 1.90 ms, 2.24 ms, 1.80 ms | 6.29 ms, 4.70 ms, 3.91 ms |
| `record-all-widths-format-unpack-small` | 1.31 ms, 2.04 ms, 1.89 ms | 1.66 ms, 2.05 ms, 1.98 ms |
| `calcsize-sensor` | 134.4 µs, 239.8 µs, 207.7 µs | 329.3 µs, 349.6 µs, 380.1 µs |
| `calcsize-telemetry` | 132.7 µs, 230.6 µs, 130.4 µs | 487.1 µs, 514.4 µs, 432.1 µs |
| `format-construct-large-record` | 481.7 µs, 373.6 µs, 306.2 µs | 90.7 µs, 84.2 µs, 162.9 µs |
| `strings-fixed-unpack` | 1.39 ms, 1.48 ms, 1.24 ms | 1.31 ms, 799.8 µs, 793.9 µs |
| `strings-large-pack` | 97.6 µs, 76.5 µs, 62.4 µs | 2.34 ms, 2.42 ms, 2.46 ms |
| `strings-pascal-unpack` | 1.02 ms, 1.63 ms, 1.14 ms | 766.0 µs, 818.0 µs, 839.3 µs |
| `strings-mixed-pack` | 2.12 ms, 1.83 ms, 2.57 ms | 1.35 ms, 1.65 ms, 2.09 ms |

All correctness statuses are `validated`: every workload's encoded bytes, decoded values, or calculated size were compared against CPython 3.12.3 before timing. Timing guards are per-implementation observation sinks and are not compared between implementations.
