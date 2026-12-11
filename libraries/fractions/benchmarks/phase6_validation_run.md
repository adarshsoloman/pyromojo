# PyroMojo Fractions Phase 6 Final Release Validation Capture

Benchmark date: 2026-12-11T23:22:47+05:30

## Environment

- CPU: AMD Ryzen 7 6800H with Radeon Graphics
- Cores / threads: 8 physical / 16 logical
- RAM: 15528944 kB total; 5046128 kB available; swap 4194300 kB total / 421788 kB free at capture
- OS / kernel: Ubuntu 24.04.5 LTS / `7.0.0-28-generic`
- CPython: `3.12.3`
- Mojo: `Mojo 1.2.0 (2016d0cd)`
- Decimo: `0.16.0`
- Pixi: unavailable (pixi CLI not found)
- Compiler: Mojo `build -O3`; host target defaults; no sanitizer; single-thread benchmark workload

## Methodology

- Deterministic seed: `0xfacade2026`. Workloads: 161; measured samples per workload/runtime: 7; warmup batches: 1.
- Every workload is correctness-preflighted in CPython and Mojo before any timed batch, then checked again after timing. Rational results compare normalized numerator/denominator; integer and boolean results compare exactly; Float64 compares IEEE-754 bits.
- Input creation/setup is outside timed regions except for the constructor/parsing workloads themselves. Mojo inputs are wrapped in `std.benchmark.black_box` on each iteration to prevent constant folding and loop-invariant code motion; this adds a small compiler barrier overhead, particularly relevant to very short operations. Each measured sample times a batch with `perf_counter_ns`; results are consumed and checked after the batch.
- Python and Mojo run the same iteration count per case. The timer includes each runtime's loop/control overhead, so these are batch-normalized operation costs, not isolated-call latency.
- Mojo is compiled with `-O3` in sequential batches grouped by operand size to bound compiler resource use; executable startup and compilation are excluded from in-program samples. Summed compilation and executable wall times are listed separately below.
- Samples are reported as median and median absolute deviation (MAD); no samples were discarded. Raw batch timings and input hashes are in `phase6_validation_run.json`.
- The benchmark is single-threaded. CPU frequency scaling, background load, thermal state, and the captured swap usage may affect results; these numbers describe this machine/run, not universal performance.

## Startup and compilation (separate from operation timings)

- Mojo compile/link wall time summed across size batches: 86.025 s.
- Executable wall time summed across size batches (startup + timed batches + output): 3.125 s.
- CPython process startup/imports are outside operation samples because the Python benchmark runs in the already-started harness process.

## Results

The ratio column is `CPython median ns/op ÷ Mojo median ns/op`: values above 1 indicate Mojo was faster for that measured workload; values below 1 indicate CPython was faster. This is a per-workload observation, not a general speedup claim.

### Construction and normalization

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `construct_integer` | 32 (small) | positive integer | 5,000 | 210.2 ± 0.5 ns/op (0.3% MAD) | 7.6 ± 0.0 ns/op (0.0% MAD) | 27.56× |
| `construct_pair_reduced` | 32 (small) | already reduced | 5,000 | 394.2 ± 4.3 ns/op (1.1% MAD) | 1,018.7 ± 52.4 ns/op (5.1% MAD) | 0.39× |
| `construct_string_rational` | 32 (small) | reduced rational text | 2,000 | 1,367.4 ± 0.9 ns/op (0.1% MAD) | 1,203.7 ± 25.1 ns/op (2.1% MAD) | 1.14× |
| `construct_decimal` | 32 (small) | exact finite decimal | 2,000 | 1,542.7 ± 1.3 ns/op (0.1% MAD) | 682.8 ± 1.4 ns/op (0.2% MAD) | 2.26× |
| `normalize_reducible` | 32 (small) | large shared factor | 1,000 | 364.6 ± 2.1 ns/op (0.6% MAD) | 540.9 ± 10.3 ns/op (1.9% MAD) | 0.67× |
| `normalize_already_reduced` | 32 (small) | coprime pair | 1,000 | 404.6 ± 1.7 ns/op (0.4% MAD) | 976.6 ± 3.9 ns/op (0.4% MAD) | 0.41× |
| `construct_integer` | 128 (medium) | positive integer | 2,000 | 214.3 ± 0.8 ns/op (0.4% MAD) | 8.2 ± 0.0 ns/op (0.1% MAD) | 26.24× |
| `construct_pair_reduced` | 128 (medium) | already reduced | 2,000 | 683.3 ± 1.1 ns/op (0.2% MAD) | 4,797.3 ± 175.1 ns/op (3.7% MAD) | 0.14× |
| `construct_string_rational` | 128 (medium) | reduced rational text | 500 | 1,857.5 ± 7.7 ns/op (0.4% MAD) | 5,881.4 ± 581.7 ns/op (9.9% MAD) | 0.32× |
| `construct_decimal` | 128 (medium) | exact finite decimal | 500 | 1,710.3 ± 5.7 ns/op (0.3% MAD) | 978.6 ± 24.5 ns/op (2.5% MAD) | 1.75× |
| `normalize_reducible` | 128 (medium) | large shared factor | 400 | 710.8 ± 1.5 ns/op (0.2% MAD) | 2,868.2 ± 54.7 ns/op (1.9% MAD) | 0.25× |
| `normalize_already_reduced` | 128 (medium) | coprime pair | 400 | 675.7 ± 1.2 ns/op (0.2% MAD) | 4,758.6 ± 92.9 ns/op (2.0% MAD) | 0.14× |
| `construct_integer` | 1024 (large) | positive integer | 200 | 198.3 ± 1.3 ns/op (0.7% MAD) | 99.0 ± 7.2 ns/op (7.3% MAD) | 2.00× |
| `construct_pair_reduced` | 1024 (large) | already reduced | 200 | 4,036.6 ± 9.2 ns/op (0.2% MAD) | 66,818.6 ± 80.0 ns/op (0.1% MAD) | 0.06× |
| `construct_string_rational` | 1024 (large) | reduced rational text | 50 | 7,478.7 ± 45.7 ns/op (0.6% MAD) | 74,597.7 ± 85.0 ns/op (0.1% MAD) | 0.10× |
| `construct_decimal` | 1024 (large) | exact finite decimal | 50 | 3,032.3 ± 4.8 ns/op (0.2% MAD) | 3,043.9 ± 13.8 ns/op (0.5% MAD) | 1.00× |
| `normalize_reducible` | 1024 (large) | large shared factor | 40 | 3,365.6 ± 4.5 ns/op (0.1% MAD) | 39,310.3 ± 66.6 ns/op (0.2% MAD) | 0.09× |
| `normalize_already_reduced` | 1024 (large) | coprime pair | 40 | 4,031.1 ± 3.2 ns/op (0.1% MAD) | 66,995.9 ± 218.4 ns/op (0.3% MAD) | 0.06× |
| `construct_integer` | 8192 (very_large) | positive integer | 10 | 213.4 ± 2.0 ns/op (0.9% MAD) | 436.8 ± 9.0 ns/op (2.1% MAD) | 0.49× |
| `construct_pair_reduced` | 8192 (very_large) | already reduced | 10 | 92,569.3 ± 63.1 ns/op (0.1% MAD) | 2,464,000.6 ± 1,927.7 ns/op (0.1% MAD) | 0.04× |
| `construct_string_rational` | 8192 (very_large) | reduced rational text | 5 | 159,396.0 ± 276.6 ns/op (0.2% MAD) | 2,500,660.6 ± 6,163.6 ns/op (0.2% MAD) | 0.06× |
| `construct_decimal` | 8192 (very_large) | exact finite decimal | 5 | 36,607.0 ± 60.2 ns/op (0.2% MAD) | 25,846.8 ± 200.6 ns/op (0.8% MAD) | 1.42× |
| `normalize_reducible` | 8192 (very_large) | large shared factor | 2 | 102,513.0 ± 50.0 ns/op (0.0% MAD) | 2,011,012.0 ± 8,937.0 ns/op (0.4% MAD) | 0.05× |
| `normalize_already_reduced` | 8192 (very_large) | coprime pair | 2 | 92,228.5 ± 165.0 ns/op (0.2% MAD) | 2,486,091.0 ± 14,968.0 ns/op (0.6% MAD) | 0.04× |
| `construct_from_float` | 53 (binary64) | exact IEEE-754 input | 2,000 | 542.1 ± 3.7 ns/op (0.7% MAD) | 1,221.8 ± 21.0 ns/op (1.7% MAD) | 0.44× |

### Arithmetic

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `add` | 32 (small) | coprime | 5,000 | 559.5 ± 0.9 ns/op (0.2% MAD) | 1,271.5 ± 10.4 ns/op (0.8% MAD) | 0.44× |
| `sub` | 32 (small) | coprime | 5,000 | 612.6 ± 0.6 ns/op (0.1% MAD) | 1,182.7 ± 27.9 ns/op (2.4% MAD) | 0.52× |
| `mul` | 32 (small) | coprime | 1,000 | 501.1 ± 2.6 ns/op (0.5% MAD) | 2,061.8 ± 14.4 ns/op (0.7% MAD) | 0.24× |
| `truediv` | 32 (small) | coprime | 1,000 | 581.9 ± 3.8 ns/op (0.7% MAD) | 1,951.2 ± 133.9 ns/op (6.9% MAD) | 0.30× |
| `floordiv` | 32 (small) | coprime | 1,000 | 265.3 ± 1.5 ns/op (0.6% MAD) | 59.8 ± 0.3 ns/op (0.4% MAD) | 4.44× |
| `mod` | 32 (small) | coprime | 1,000 | 805.6 ± 3.9 ns/op (0.5% MAD) | 1,653.9 ± 46.5 ns/op (2.8% MAD) | 0.49× |
| `divmod` | 32 (small) | coprime | 1,000 | 870.8 ± 4.5 ns/op (0.5% MAD) | 1,804.6 ± 129.2 ns/op (7.2% MAD) | 0.48× |
| `add` | 32 (small) | cross_cancel | 5,000 | 435.3 ± 0.8 ns/op (0.2% MAD) | 533.4 ± 10.6 ns/op (2.0% MAD) | 0.82× |
| `sub` | 32 (small) | cross_cancel | 5,000 | 445.0 ± 3.0 ns/op (0.7% MAD) | 529.0 ± 5.2 ns/op (1.0% MAD) | 0.84× |
| `mul` | 32 (small) | cross_cancel | 1,000 | 499.8 ± 1.8 ns/op (0.4% MAD) | 1,408.0 ± 13.2 ns/op (0.9% MAD) | 0.35× |
| `truediv` | 32 (small) | cross_cancel | 1,000 | 546.1 ± 3.0 ns/op (0.6% MAD) | 860.1 ± 24.8 ns/op (2.9% MAD) | 0.63× |
| `floordiv` | 32 (small) | cross_cancel | 1,000 | 241.4 ± 1.0 ns/op (0.4% MAD) | 64.6 ± 0.1 ns/op (0.2% MAD) | 3.74× |
| `mod` | 32 (small) | cross_cancel | 1,000 | 679.0 ± 7.3 ns/op (1.1% MAD) | 1,883.7 ± 27.3 ns/op (1.4% MAD) | 0.36× |
| `divmod` | 32 (small) | cross_cancel | 1,000 | 715.1 ± 5.9 ns/op (0.8% MAD) | 1,833.6 ± 10.3 ns/op (0.6% MAD) | 0.39× |
| `add` | 128 (medium) | coprime | 2,000 | 790.0 ± 4.3 ns/op (0.5% MAD) | 4,901.1 ± 167.8 ns/op (3.4% MAD) | 0.16× |
| `sub` | 128 (medium) | coprime | 2,000 | 802.5 ± 1.2 ns/op (0.2% MAD) | 4,922.2 ± 71.2 ns/op (1.4% MAD) | 0.16× |
| `mul` | 128 (medium) | coprime | 400 | 1,030.1 ± 2.6 ns/op (0.3% MAD) | 9,379.8 ± 499.7 ns/op (5.3% MAD) | 0.11× |
| `truediv` | 128 (medium) | coprime | 400 | 1,069.1 ± 2.0 ns/op (0.2% MAD) | 9,160.2 ± 216.1 ns/op (2.4% MAD) | 0.12× |
| `floordiv` | 128 (medium) | coprime | 400 | 246.4 ± 0.9 ns/op (0.3% MAD) | 75.9 ± 0.2 ns/op (0.3% MAD) | 3.25× |
| `mod` | 128 (medium) | coprime | 400 | 1,312.2 ± 4.4 ns/op (0.3% MAD) | 708.0 ± 15.2 ns/op (2.1% MAD) | 1.85× |
| `divmod` | 128 (medium) | coprime | 400 | 1,330.2 ± 11.3 ns/op (0.8% MAD) | 706.0 ± 7.5 ns/op (1.1% MAD) | 1.88× |
| `add` | 128 (medium) | cross_cancel | 2,000 | 684.8 ± 1.9 ns/op (0.3% MAD) | 2,148.4 ± 10.2 ns/op (0.5% MAD) | 0.32× |
| `sub` | 128 (medium) | cross_cancel | 2,000 | 684.6 ± 2.3 ns/op (0.3% MAD) | 2,143.1 ± 40.7 ns/op (1.9% MAD) | 0.32× |
| `mul` | 128 (medium) | cross_cancel | 400 | 988.3 ± 4.9 ns/op (0.5% MAD) | 4,201.8 ± 63.8 ns/op (1.5% MAD) | 0.24× |
| `truediv` | 128 (medium) | cross_cancel | 400 | 940.1 ± 6.7 ns/op (0.7% MAD) | 3,455.2 ± 52.6 ns/op (1.5% MAD) | 0.27× |
| `floordiv` | 128 (medium) | cross_cancel | 400 | 316.1 ± 2.0 ns/op (0.6% MAD) | 201.1 ± 1.5 ns/op (0.7% MAD) | 1.57× |
| `mod` | 128 (medium) | cross_cancel | 400 | 1,079.4 ± 6.3 ns/op (0.6% MAD) | 7,414.6 ± 434.1 ns/op (5.9% MAD) | 0.15× |
| `divmod` | 128 (medium) | cross_cancel | 400 | 1,120.3 ± 4.3 ns/op (0.4% MAD) | 7,193.3 ± 133.6 ns/op (1.9% MAD) | 0.16× |
| `add` | 1024 (large) | coprime | 200 | 6,062.0 ± 2.8 ns/op (0.0% MAD) | 69,759.8 ± 69.3 ns/op (0.1% MAD) | 0.09× |
| `sub` | 1024 (large) | coprime | 200 | 6,087.4 ± 6.7 ns/op (0.1% MAD) | 69,763.4 ± 97.4 ns/op (0.1% MAD) | 0.09× |
| `mul` | 1024 (large) | coprime | 40 | 9,036.2 ± 14.2 ns/op (0.2% MAD) | 136,849.7 ± 494.2 ns/op (0.4% MAD) | 0.07× |
| `truediv` | 1024 (large) | coprime | 40 | 8,753.7 ± 29.0 ns/op (0.3% MAD) | 132,529.8 ± 139.5 ns/op (0.1% MAD) | 0.07× |
| `floordiv` | 1024 (large) | coprime | 40 | 1,932.9 ± 1.8 ns/op (0.1% MAD) | 707.9 ± 1.0 ns/op (0.1% MAD) | 2.73× |
| `mod` | 1024 (large) | coprime | 40 | 12,593.7 ± 23.0 ns/op (0.2% MAD) | 70,978.9 ± 135.5 ns/op (0.2% MAD) | 0.18× |
| `divmod` | 1024 (large) | coprime | 40 | 12,600.2 ± 44.3 ns/op (0.4% MAD) | 71,497.1 ± 125.2 ns/op (0.2% MAD) | 0.18× |
| `add` | 1024 (large) | cross_cancel | 200 | 3,688.0 ± 5.6 ns/op (0.2% MAD) | 28,083.0 ± 24.4 ns/op (0.1% MAD) | 0.13× |
| `sub` | 1024 (large) | cross_cancel | 200 | 3,705.8 ± 6.3 ns/op (0.2% MAD) | 28,098.9 ± 53.6 ns/op (0.2% MAD) | 0.13× |
| `mul` | 1024 (large) | cross_cancel | 40 | 5,463.6 ± 17.3 ns/op (0.3% MAD) | 70,138.8 ± 336.1 ns/op (0.5% MAD) | 0.08× |
| `truediv` | 1024 (large) | cross_cancel | 40 | 5,277.9 ± 7.2 ns/op (0.1% MAD) | 53,889.0 ± 120.5 ns/op (0.2% MAD) | 0.10× |
| `floordiv` | 1024 (large) | cross_cancel | 40 | 2,556.6 ± 2.5 ns/op (0.1% MAD) | 967.8 ± 11.8 ns/op (1.2% MAD) | 2.64× |
| `mod` | 1024 (large) | cross_cancel | 40 | 7,815.2 ± 18.5 ns/op (0.2% MAD) | 99,230.9 ± 446.8 ns/op (0.5% MAD) | 0.08× |
| `divmod` | 1024 (large) | cross_cancel | 40 | 7,840.8 ± 15.8 ns/op (0.2% MAD) | 98,306.6 ± 461.6 ns/op (0.5% MAD) | 0.08× |
| `add` | 8192 (very_large) | coprime | 10 | 170,790.7 ± 616.3 ns/op (0.4% MAD) | 2,362,569.6 ± 2,898.5 ns/op (0.1% MAD) | 0.07× |
| `sub` | 8192 (very_large) | coprime | 10 | 171,461.9 ± 553.0 ns/op (0.3% MAD) | 2,370,142.0 ± 3,825.4 ns/op (0.2% MAD) | 0.07× |
| `mul` | 8192 (very_large) | coprime | 2 | 238,008.5 ± 1,097.0 ns/op (0.5% MAD) | 4,785,361.0 ± 4,989.5 ns/op (0.1% MAD) | 0.05× |
| `truediv` | 8192 (very_large) | coprime | 2 | 234,266.0 ± 320.5 ns/op (0.1% MAD) | 4,829,729.5 ± 13,931.5 ns/op (0.3% MAD) | 0.05× |
| `floordiv` | 8192 (very_large) | coprime | 2 | 54,387.5 ± 50.0 ns/op (0.1% MAD) | 22,487.5 ± 60.5 ns/op (0.3% MAD) | 2.42× |
| `mod` | 8192 (very_large) | coprime | 2 | 404,917.0 ± 236.0 ns/op (0.1% MAD) | 2,374,807.0 ± 4,198.0 ns/op (0.2% MAD) | 0.17× |
| `divmod` | 8192 (very_large) | coprime | 2 | 406,936.5 ± 651.0 ns/op (0.2% MAD) | 2,409,937.5 ± 17,378.0 ns/op (0.7% MAD) | 0.17× |
| `add` | 8192 (very_large) | cross_cancel | 10 | 100,816.9 ± 162.3 ns/op (0.2% MAD) | 472,027.8 ± 1,765.3 ns/op (0.4% MAD) | 0.21× |
| `sub` | 8192 (very_large) | cross_cancel | 10 | 101,430.0 ± 225.5 ns/op (0.2% MAD) | 477,585.2 ± 545.1 ns/op (0.1% MAD) | 0.21× |
| `mul` | 8192 (very_large) | cross_cancel | 2 | 147,342.5 ± 115.0 ns/op (0.1% MAD) | 2,395,024.5 ± 5,210.0 ns/op (0.2% MAD) | 0.06× |
| `truediv` | 8192 (very_large) | cross_cancel | 2 | 130,681.0 ± 676.0 ns/op (0.5% MAD) | 918,284.0 ± 1,673.0 ns/op (0.2% MAD) | 0.14× |
| `floordiv` | 8192 (very_large) | cross_cancel | 2 | 111,369.5 ± 425.5 ns/op (0.4% MAD) | 31,634.5 ± 1,893.5 ns/op (6.0% MAD) | 3.52× |
| `mod` | 8192 (very_large) | cross_cancel | 2 | 261,933.5 ± 1,172.0 ns/op (0.4% MAD) | 2,928,980.5 ± 9,964.0 ns/op (0.3% MAD) | 0.09× |
| `divmod` | 8192 (very_large) | cross_cancel | 2 | 260,365.0 ± 966.5 ns/op (0.4% MAD) | 2,934,871.0 ± 4,238.5 ns/op (0.1% MAD) | 0.09× |

### Comparison

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `eq` | 32 (small) | same reduced value | 5,000 | 237.1 ± 0.3 ns/op (0.1% MAD) | 8.4 ± 0.0 ns/op (0.0% MAD) | 28.29× |
| `eq` | 32 (small) | equivalent unreduced source pair | 5,000 | 236.4 ± 0.5 ns/op (0.2% MAD) | 8.4 ± 0.0 ns/op (0.0% MAD) | 28.21× |
| `lt` | 32 (small) | close values; large cross-products | 5,000 | 310.5 ± 2.1 ns/op (0.7% MAD) | 35.3 ± 1.6 ns/op (4.5% MAD) | 8.79× |
| `ne` | 32 (small) | independent large cross-products | 5,000 | 255.2 ± 0.4 ns/op (0.2% MAD) | 5.0 ± 0.0 ns/op (0.2% MAD) | 51.33× |
| `le` | 32 (small) | independent large cross-products | 5,000 | 313.6 ± 1.4 ns/op (0.4% MAD) | 39.5 ± 5.5 ns/op (14.0% MAD) | 7.94× |
| `ge` | 32 (small) | independent large cross-products | 5,000 | 314.5 ± 0.9 ns/op (0.3% MAD) | 32.6 ± 0.1 ns/op (0.2% MAD) | 9.64× |
| `gt` | 32 (small) | close values; reversed operands | 5,000 | 308.9 ± 0.8 ns/op (0.2% MAD) | 34.0 ± 0.0 ns/op (0.0% MAD) | 9.09× |
| `lt` | 32 (small) | independent large cross-products | 5,000 | 311.9 ± 0.6 ns/op (0.2% MAD) | 32.7 ± 0.4 ns/op (1.3% MAD) | 9.53× |
| `eq` | 128 (medium) | same reduced value | 2,000 | 232.8 ± 1.4 ns/op (0.6% MAD) | 18.6 ± 0.7 ns/op (3.9% MAD) | 12.55× |
| `eq` | 128 (medium) | equivalent unreduced source pair | 2,000 | 234.1 ± 0.7 ns/op (0.3% MAD) | 20.1 ± 0.1 ns/op (0.4% MAD) | 11.65× |
| `lt` | 128 (medium) | close values; large cross-products | 2,000 | 340.7 ± 0.9 ns/op (0.3% MAD) | 49.6 ± 0.7 ns/op (1.4% MAD) | 6.87× |
| `ne` | 128 (medium) | independent large cross-products | 2,000 | 421.9 ± 3.6 ns/op (0.8% MAD) | 4.5 ± 0.0 ns/op (0.2% MAD) | 92.86× |
| `le` | 128 (medium) | independent large cross-products | 2,000 | 627.6 ± 1.1 ns/op (0.2% MAD) | 47.3 ± 0.1 ns/op (0.2% MAD) | 13.26× |
| `ge` | 128 (medium) | independent large cross-products | 2,000 | 360.0 ± 6.0 ns/op (1.7% MAD) | 47.3 ± 0.0 ns/op (0.1% MAD) | 7.62× |
| `gt` | 128 (medium) | close values; reversed operands | 2,000 | 360.3 ± 4.3 ns/op (1.2% MAD) | 49.2 ± 0.5 ns/op (0.9% MAD) | 7.32× |
| `lt` | 128 (medium) | independent large cross-products | 2,000 | 355.3 ± 2.9 ns/op (0.8% MAD) | 47.6 ± 0.1 ns/op (0.3% MAD) | 7.47× |
| `eq` | 1024 (large) | same reduced value | 200 | 225.2 ± 0.6 ns/op (0.3% MAD) | 28.9 ± 0.0 ns/op (0.0% MAD) | 7.80× |
| `eq` | 1024 (large) | equivalent unreduced source pair | 200 | 227.2 ± 1.2 ns/op (0.6% MAD) | 28.9 ± 0.0 ns/op (0.0% MAD) | 7.87× |
| `lt` | 1024 (large) | close values; large cross-products | 200 | 1,747.5 ± 6.8 ns/op (0.4% MAD) | 551.4 ± 0.6 ns/op (0.1% MAD) | 3.17× |
| `ne` | 1024 (large) | independent large cross-products | 200 | 249.1 ± 0.6 ns/op (0.2% MAD) | 2.4 ± 0.0 ns/op (0.0% MAD) | 105.76× |
| `le` | 1024 (large) | independent large cross-products | 200 | 1,740.7 ± 6.6 ns/op (0.4% MAD) | 537.4 ± 0.0 ns/op (0.0% MAD) | 3.24× |
| `ge` | 1024 (large) | independent large cross-products | 200 | 1,742.3 ± 2.3 ns/op (0.1% MAD) | 537.1 ± 0.4 ns/op (0.1% MAD) | 3.24× |
| `gt` | 1024 (large) | close values; reversed operands | 200 | 1,748.9 ± 1.7 ns/op (0.1% MAD) | 551.5 ± 0.5 ns/op (0.1% MAD) | 3.17× |
| `lt` | 1024 (large) | independent large cross-products | 200 | 1,746.7 ± 4.4 ns/op (0.2% MAD) | 537.3 ± 0.2 ns/op (0.0% MAD) | 3.25× |
| `eq` | 8192 (very_large) | same reduced value | 10 | 249.4 ± 9.9 ns/op (4.0% MAD) | 204.4 ± 0.0 ns/op (0.0% MAD) | 1.22× |
| `eq` | 8192 (very_large) | equivalent unreduced source pair | 10 | 243.5 ± 6.0 ns/op (2.5% MAD) | 203.4 ± 0.1 ns/op (0.0% MAD) | 1.20× |
| `lt` | 8192 (very_large) | close values; large cross-products | 10 | 53,849.4 ± 380.8 ns/op (0.7% MAD) | 17,856.7 ± 21.9 ns/op (0.1% MAD) | 3.02× |
| `ne` | 8192 (very_large) | independent large cross-products | 10 | 263.5 ± 6.0 ns/op (2.3% MAD) | 6.0 ± 1.0 ns/op (16.7% MAD) | 43.92× |
| `le` | 8192 (very_large) | independent large cross-products | 10 | 53,697.1 ± 136.3 ns/op (0.3% MAD) | 17,766.4 ± 6.9 ns/op (0.0% MAD) | 3.02× |
| `ge` | 8192 (very_large) | independent large cross-products | 10 | 53,564.9 ± 358.6 ns/op (0.7% MAD) | 17,682.3 ± 50.1 ns/op (0.3% MAD) | 3.03× |
| `gt` | 8192 (very_large) | close values; reversed operands | 10 | 53,157.1 ± 98.2 ns/op (0.2% MAD) | 17,746.4 ± 13.0 ns/op (0.1% MAD) | 3.00× |
| `lt` | 8192 (very_large) | independent large cross-products | 10 | 53,802.3 ± 644.2 ns/op (1.2% MAD) | 17,720.4 ± 12.0 ns/op (0.1% MAD) | 3.04× |

### Powers

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `pow_small_positive` | 32 (small) | exponent 2 | 5,000 | 497.8 ± 1.4 ns/op (0.3% MAD) | 392.0 ± 11.0 ns/op (2.8% MAD) | 1.27× |
| `pow_small_negative` | 32 (small) | exponent -2 | 5,000 | 576.0 ± 2.0 ns/op (0.3% MAD) | 397.0 ± 2.2 ns/op (0.6% MAD) | 1.45× |
| `pow_large_positive` | 32 (small) | exponent 16 | 500 | 740.5 ± 4.2 ns/op (0.6% MAD) | 1,340.8 ± 14.6 ns/op (1.1% MAD) | 0.55× |
| `pow_large_negative` | 32 (small) | exponent -16 | 500 | 824.5 ± 3.3 ns/op (0.4% MAD) | 1,359.1 ± 32.6 ns/op (2.4% MAD) | 0.61× |
| `pow_small_positive` | 128 (medium) | exponent 2 | 2,000 | 539.8 ± 0.8 ns/op (0.1% MAD) | 410.0 ± 1.7 ns/op (0.4% MAD) | 1.32× |
| `pow_small_negative` | 128 (medium) | exponent -2 | 2,000 | 563.8 ± 2.8 ns/op (0.5% MAD) | 425.4 ± 5.6 ns/op (1.3% MAD) | 1.33× |
| `pow_large_positive` | 128 (medium) | exponent 8 | 80 | 937.5 ± 6.8 ns/op (0.7% MAD) | 1,466.6 ± 26.2 ns/op (1.8% MAD) | 0.64× |
| `pow_large_negative` | 128 (medium) | exponent -8 | 80 | 962.9 ± 3.0 ns/op (0.3% MAD) | 2,228.3 ± 438.8 ns/op (19.7% MAD) | 0.43× |
| `pow_small_positive` | 1024 (large) | exponent 2 | 200 | 1,323.6 ± 2.3 ns/op (0.2% MAD) | 1,447.7 ± 18.5 ns/op (1.3% MAD) | 0.91× |
| `pow_small_negative` | 1024 (large) | exponent -2 | 200 | 1,399.8 ± 0.7 ns/op (0.1% MAD) | 1,440.6 ± 13.2 ns/op (0.9% MAD) | 0.97× |
| `pow_large_positive` | 1024 (large) | exponent 4 | 5 | 4,370.2 ± 22.0 ns/op (0.5% MAD) | 4,059.6 ± 106.2 ns/op (2.6% MAD) | 1.08× |
| `pow_large_negative` | 1024 (large) | exponent -4 | 5 | 4,488.6 ± 9.8 ns/op (0.2% MAD) | 3,997.6 ± 673.4 ns/op (16.8% MAD) | 1.12× |
| `pow_small_positive` | 8192 (very_large) | exponent 2 | 10 | 34,903.7 ± 88.1 ns/op (0.3% MAD) | 21,098.7 ± 213.3 ns/op (1.0% MAD) | 1.65× |
| `pow_small_negative` | 8192 (very_large) | exponent -2 | 10 | 35,075.1 ± 23.0 ns/op (0.1% MAD) | 21,142.8 ± 230.5 ns/op (1.1% MAD) | 1.66× |
| `pow_large_positive` | 8192 (very_large) | exponent 2 | 1 | 35,257.0 ± 151.0 ns/op (0.4% MAD) | 19,396.0 ± 50.0 ns/op (0.3% MAD) | 1.82× |
| `pow_large_negative` | 8192 (very_large) | exponent -2 | 1 | 35,226.0 ± 60.0 ns/op (0.2% MAD) | 19,477.0 ± 41.0 ns/op (0.2% MAD) | 1.81× |

### Conversion

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `to_int` | 32 (small) | signed coprime rational | 5,000 | 117.5 ± 0.5 ns/op (0.4% MAD) | 56.6 ± 3.2 ns/op (5.7% MAD) | 2.08× |
| `to_float` | 32 (small) | signed coprime rational | 5,000 | 136.0 ± 0.5 ns/op (0.4% MAD) | 261.1 ± 1.0 ns/op (0.4% MAD) | 0.52× |
| `floor` | 32 (small) | signed coprime rational | 5,000 | 111.7 ± 0.5 ns/op (0.4% MAD) | 36.8 ± 0.7 ns/op (1.8% MAD) | 3.04× |
| `ceil` | 32 (small) | signed coprime rational | 5,000 | 108.7 ± 0.9 ns/op (0.8% MAD) | 84.4 ± 2.1 ns/op (2.5% MAD) | 1.29× |
| `round` | 32 (small) | signed coprime rational | 5,000 | 257.5 ± 0.6 ns/op (0.2% MAD) | 114.5 ± 2.7 ns/op (2.3% MAD) | 2.25× |
| `to_string` | 32 (small) | signed coprime rational | 2,000 | 164.2 ± 0.5 ns/op (0.3% MAD) | 166.5 ± 1.7 ns/op (1.0% MAD) | 0.99× |
| `to_int` | 128 (medium) | signed coprime rational | 2,000 | 106.3 ± 0.6 ns/op (0.5% MAD) | 66.3 ± 0.8 ns/op (1.2% MAD) | 1.60× |
| `to_float` | 128 (medium) | signed coprime rational | 2,000 | 218.4 ± 1.8 ns/op (0.8% MAD) | 360.1 ± 4.8 ns/op (1.3% MAD) | 0.61× |
| `floor` | 128 (medium) | signed coprime rational | 2,000 | 100.6 ± 0.4 ns/op (0.4% MAD) | 63.7 ± 0.6 ns/op (0.9% MAD) | 1.58× |
| `ceil` | 128 (medium) | signed coprime rational | 2,000 | 151.5 ± 1.4 ns/op (0.9% MAD) | 132.3 ± 0.2 ns/op (0.1% MAD) | 1.14× |
| `round` | 128 (medium) | signed coprime rational | 2,000 | 210.3 ± 1.4 ns/op (0.7% MAD) | 147.2 ± 1.3 ns/op (0.9% MAD) | 1.43× |
| `to_string` | 128 (medium) | signed coprime rational | 500 | 244.8 ± 1.5 ns/op (0.6% MAD) | 914.8 ± 22.6 ns/op (2.5% MAD) | 0.27× |
| `to_int` | 1024 (large) | signed coprime rational | 200 | 78.6 ± 0.4 ns/op (0.5% MAD) | 118.1 ± 33.6 ns/op (28.5% MAD) | 0.67× |
| `to_float` | 1024 (large) | signed coprime rational | 200 | 334.5 ± 0.4 ns/op (0.1% MAD) | 601.3 ± 10.1 ns/op (1.7% MAD) | 0.56× |
| `floor` | 1024 (large) | signed coprime rational | 200 | 83.9 ± 0.4 ns/op (0.4% MAD) | 62.9 ± 0.2 ns/op (0.3% MAD) | 1.33× |
| `ceil` | 1024 (large) | signed coprime rational | 200 | 68.4 ± 0.8 ns/op (1.1% MAD) | 162.3 ± 0.1 ns/op (0.0% MAD) | 0.42× |
| `round` | 1024 (large) | signed coprime rational | 200 | 203.4 ± 0.3 ns/op (0.1% MAD) | 212.0 ± 0.7 ns/op (0.3% MAD) | 0.96× |
| `to_string` | 1024 (large) | signed coprime rational | 50 | 2,106.4 ± 5.2 ns/op (0.2% MAD) | 4,830.7 ± 65.5 ns/op (1.4% MAD) | 0.44× |
| `to_int` | 8192 (very_large) | signed coprime rational | 10 | 857.6 ± 9.0 ns/op (1.0% MAD) | 2,101.9 ± 245.4 ns/op (11.7% MAD) | 0.41× |
| `to_float` | 8192 (very_large) | signed coprime rational | 10 | 1,399.7 ± 4.1 ns/op (0.3% MAD) | 4,435.3 ± 4.1 ns/op (0.1% MAD) | 0.32× |
| `floor` | 8192 (very_large) | signed coprime rational | 10 | 838.5 ± 7.0 ns/op (0.8% MAD) | 1,939.6 ± 102.2 ns/op (5.3% MAD) | 0.43× |
| `ceil` | 8192 (very_large) | signed coprime rational | 10 | 1,154.2 ± 6.0 ns/op (0.5% MAD) | 3,131.9 ± 68.1 ns/op (2.2% MAD) | 0.37× |
| `round` | 8192 (very_large) | signed coprime rational | 10 | 1,362.6 ± 7.0 ns/op (0.5% MAD) | 3,254.1 ± 48.0 ns/op (1.5% MAD) | 0.42× |
| `to_string` | 8192 (very_large) | signed coprime rational | 5 | 118,751.6 ± 565.2 ns/op (0.5% MAD) | 98,152.8 ± 545.2 ns/op (0.6% MAD) | 1.21× |

### Continued fractions

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `limit_denominator_10` | 32 (small) | signed coprime rational | 100 | 816.7 ± 0.5 ns/op (0.1% MAD) | 927.6 ± 12.6 ns/op (1.4% MAD) | 0.88× |
| `limit_denominator_1000` | 32 (small) | signed coprime rational | 100 | 1,546.7 ± 5.8 ns/op (0.4% MAD) | 2,219.8 ± 11.7 ns/op (0.5% MAD) | 0.70× |
| `limit_denominator_10` | 128 (medium) | signed coprime rational | 25 | 940.2 ± 5.6 ns/op (0.6% MAD) | 1,160.6 ± 2.4 ns/op (0.2% MAD) | 0.81× |
| `limit_denominator_1000` | 128 (medium) | signed coprime rational | 25 | 1,664.8 ± 7.2 ns/op (0.4% MAD) | 2,268.7 ± 8.4 ns/op (0.4% MAD) | 0.73× |
| `limit_denominator_10` | 1024 (large) | signed coprime rational | 4 | 881.8 ± 35.0 ns/op (4.0% MAD) | 1,856.0 ± 15.0 ns/op (0.8% MAD) | 0.48× |
| `limit_denominator_1000` | 1024 (large) | signed coprime rational | 4 | 2,472.2 ± 55.2 ns/op (2.2% MAD) | 3,922.5 ± 12.5 ns/op (0.3% MAD) | 0.63× |
| `limit_denominator_10` | 8192 (very_large) | signed coprime rational | 1 | 7,163.0 ± 160.0 ns/op (2.2% MAD) | 15,389.0 ± 60.0 ns/op (0.4% MAD) | 0.47× |
| `limit_denominator_1000` | 8192 (very_large) | signed coprime rational | 1 | 9,738.0 ± 120.0 ns/op (1.2% MAD) | 21,270.0 ± 71.0 ns/op (0.3% MAD) | 0.46× |

## Analysis

- Workloads where Mojo's median was >5% lower: 69/161; CPython's median was >5% lower: 88/161; within ±5%: 4/161.
- Runtime/workload pairs with MAD above 10%: 6 of 322. Consult the raw sample file before interpreting small differences.
- Median CPython/Mojo ratio by operation group and operand category:

| Group | Small | Medium | Large | Very large | Binary64 |
|---|---:|---:|---:|---:|---:|
| Construction and normalization | 0.905× | 0.282× | 0.093× | 0.057× | 0.444× |
| Arithmetic | 0.485× | 0.254× | 0.093× | 0.116× | — |
| Comparison | 9.585× | 9.634× | 3.247× | 3.019× | — |
| Powers | 0.938× | 0.978× | 1.024× | 1.734× | — |
| Conversion | 1.682× | 1.287× | 0.611× | 0.413× | — |
| Continued fractions | 0.789× | 0.772× | 0.553× | 0.462× | — |

- Arithmetic median ratios fall from 0.485× (small) to 0.116× (very large), indicating a widening PyroMojo cost gap for these exact BigInt-heavy workloads. The measured API path includes Fraction GCD/cross-cancellation/result normalization and Decimo BigInt work; the suite does not isolate their individual shares.
- Comparisons favor Mojo for every category tested; group medians range from 3.02× to 9.63×. The large and very-large cases include close rational values that require substantial exact ordering work.
- Powers are the largest relative gap at scale: the very-large group median is 1.734×. Repeated arbitrary-precision exponentiation and normalization are candidate cost centers, but this suite does not attribute the gap to one primitive.
- `to_float()`'s ratio decreases from 0.521× at 32 bits to 0.316× at 8,192 bits. This is a clear scaling bottleneck for the current implementation path.
- Floor division is a consistent relative strength in these workloads; individual CPython/Mojo ratios span approximately 2.4×–4.4×. `limit_denominator()` is modestly slower in Mojo for all measured cases (ratios 0.47×–0.81×).
- BigInt operation timings include Fraction algorithm costs (normalization GCD, cross-cancellation, and result normalization) as exercised by the public API; they are not standalone Decimo primitive benchmarks.
- Construction workloads isolate Fraction construction from input BigInt creation; string workloads include parsing. Arithmetic operands are normalized before timing.
- `limit_denominator` cost depends on continued-fraction quotients and loop count; this report records deterministic inputs and hashes, but does not extrapolate to all rational distributions.
- This run measures the Phase 5.1-optimized implementation. It is a release-validation capture, not a new pre-optimization baseline; the original Phase 5 baseline and Phase 5.1 profiles remain preserved. Mojo inputs use `black_box`. No universal speedup claim is made.

## Reproduction and limitations

Run from the repository root in the pinned Fractions workspace:

```sh
pixi install --manifest-path libraries/fractions/pixi.toml
pixi run --manifest-path libraries/fractions/pixi.toml python libraries/fractions/benchmarks/run_benchmarks.py
```

The runner requires CPython 3.12.3 and Mojo 1.2.0, verifies each result, and writes the selected report and raw sample file `phase6_validation_run.json`. This captured run used the pre-created workspace environment because the Pixi CLI was unavailable; the Pixi lockfile could not be independently re-resolved in this environment.

The dataset covers 32-, 128-, 1,024-, and 8,192-bit operand categories. Results do not cover every possible numerator/denominator distribution, machine, compiler build, or thermal/load state. Formal statistical significance is not claimed.
