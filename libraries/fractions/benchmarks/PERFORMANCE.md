# PyroMojo Fractions Performance Baseline

Benchmark date: 2026-12-11T21:43:11+05:30

## Environment

- CPU: AMD Ryzen 7 6800H with Radeon Graphics
- Cores / threads: 8 physical / 16 logical
- RAM: 15528944 kB total; 6230728 kB available; swap 4194300 kB total / 695676 kB free at capture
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
- Samples are reported as median and median absolute deviation (MAD); no samples were discarded. Raw batch timings and input hashes are in `baseline_samples.json`.
- The benchmark is single-threaded. CPU frequency scaling, background load, thermal state, and the captured swap usage may affect results; these numbers describe this machine/run, not universal performance.

## Startup and compilation (separate from operation timings)

- Mojo compile/link wall time summed across size batches: 128.491 s.
- Executable wall time summed across size batches (startup + timed batches + output): 15.029 s.
- CPython process startup/imports are outside operation samples because the Python benchmark runs in the already-started harness process.

## Results

The ratio column is `CPython median ns/op ÷ Mojo median ns/op`: values above 1 indicate Mojo was faster for that measured workload; values below 1 indicate CPython was faster. This is a per-workload observation, not a general speedup claim.

### Construction and normalization

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `construct_integer` | 32 (small) | positive integer | 5,000 | 190.8 ± 3.5 ns/op (1.8% MAD) | 7.6 ± 0.0 ns/op (0.0% MAD) | 25.02× |
| `construct_pair_reduced` | 32 (small) | already reduced | 5,000 | 386.3 ± 1.8 ns/op (0.5% MAD) | 922.2 ± 11.9 ns/op (1.3% MAD) | 0.42× |
| `construct_string_rational` | 32 (small) | reduced rational text | 2,000 | 1,333.0 ± 2.3 ns/op (0.2% MAD) | 1,252.8 ± 6.4 ns/op (0.5% MAD) | 1.06× |
| `construct_decimal` | 32 (small) | exact finite decimal | 2,000 | 1,510.8 ± 2.4 ns/op (0.2% MAD) | 693.5 ± 5.8 ns/op (0.8% MAD) | 2.18× |
| `normalize_reducible` | 32 (small) | large shared factor | 1,000 | 368.4 ± 1.0 ns/op (0.3% MAD) | 548.4 ± 8.9 ns/op (1.6% MAD) | 0.67× |
| `normalize_already_reduced` | 32 (small) | coprime pair | 1,000 | 386.5 ± 1.8 ns/op (0.5% MAD) | 897.5 ± 17.1 ns/op (1.9% MAD) | 0.43× |
| `construct_integer` | 128 (medium) | positive integer | 2,000 | 193.0 ± 1.2 ns/op (0.6% MAD) | 9.6 ± 0.0 ns/op (0.1% MAD) | 20.01× |
| `construct_pair_reduced` | 128 (medium) | already reduced | 2,000 | 665.3 ± 2.2 ns/op (0.3% MAD) | 4,860.5 ± 7.4 ns/op (0.2% MAD) | 0.14× |
| `construct_string_rational` | 128 (medium) | reduced rational text | 500 | 1,791.0 ± 1.7 ns/op (0.1% MAD) | 5,812.0 ± 70.9 ns/op (1.2% MAD) | 0.31× |
| `construct_decimal` | 128 (medium) | exact finite decimal | 500 | 1,648.7 ± 0.9 ns/op (0.1% MAD) | 954.3 ± 4.6 ns/op (0.5% MAD) | 1.73× |
| `normalize_reducible` | 128 (medium) | large shared factor | 400 | 695.1 ± 0.9 ns/op (0.1% MAD) | 3,025.8 ± 10.4 ns/op (0.3% MAD) | 0.23× |
| `normalize_already_reduced` | 128 (medium) | coprime pair | 400 | 665.6 ± 5.8 ns/op (0.9% MAD) | 4,791.2 ± 12.2 ns/op (0.3% MAD) | 0.14× |
| `construct_integer` | 1024 (large) | positive integer | 200 | 192.1 ± 0.3 ns/op (0.2% MAD) | 89.5 ± 2.9 ns/op (3.2% MAD) | 2.15× |
| `construct_pair_reduced` | 1024 (large) | already reduced | 200 | 4,033.0 ± 2.4 ns/op (0.1% MAD) | 80,849.5 ± 75.2 ns/op (0.1% MAD) | 0.05× |
| `construct_string_rational` | 1024 (large) | reduced rational text | 50 | 7,550.0 ± 100.0 ns/op (1.3% MAD) | 85,259.5 ± 86.8 ns/op (0.1% MAD) | 0.09× |
| `construct_decimal` | 1024 (large) | exact finite decimal | 50 | 3,021.9 ± 12.2 ns/op (0.4% MAD) | 3,084.4 ± 16.6 ns/op (0.5% MAD) | 0.98× |
| `normalize_reducible` | 1024 (large) | large shared factor | 40 | 3,374.8 ± 2.8 ns/op (0.1% MAD) | 49,347.1 ± 61.6 ns/op (0.1% MAD) | 0.07× |
| `normalize_already_reduced` | 1024 (large) | coprime pair | 40 | 4,017.6 ± 23.3 ns/op (0.6% MAD) | 80,196.6 ± 69.1 ns/op (0.1% MAD) | 0.05× |
| `construct_integer` | 8192 (very_large) | positive integer | 10 | 214.4 ± 3.0 ns/op (1.4% MAD) | 446.8 ± 19.0 ns/op (4.3% MAD) | 0.48× |
| `construct_pair_reduced` | 8192 (very_large) | already reduced | 10 | 92,766.4 ± 64.1 ns/op (0.1% MAD) | 2,849,611.7 ± 5,020.4 ns/op (0.2% MAD) | 0.03× |
| `construct_string_rational` | 8192 (very_large) | reduced rational text | 5 | 158,564.0 ± 194.6 ns/op (0.1% MAD) | 2,906,226.2 ± 2,446.6 ns/op (0.1% MAD) | 0.05× |
| `construct_decimal` | 8192 (very_large) | exact finite decimal | 5 | 36,582.8 ± 26.0 ns/op (0.1% MAD) | 25,039.2 ± 158.4 ns/op (0.6% MAD) | 1.46× |
| `normalize_reducible` | 8192 (very_large) | large shared factor | 2 | 102,537.5 ± 54.5 ns/op (0.1% MAD) | 2,268,299.5 ± 4,122.5 ns/op (0.2% MAD) | 0.05× |
| `normalize_already_reduced` | 8192 (very_large) | coprime pair | 2 | 92,263.5 ± 90.0 ns/op (0.1% MAD) | 2,855,920.0 ± 5,776.5 ns/op (0.2% MAD) | 0.03× |
| `construct_from_float` | 53 (binary64) | exact IEEE-754 input | 2,000 | 547.6 ± 3.0 ns/op (0.6% MAD) | 1,228.4 ± 12.0 ns/op (1.0% MAD) | 0.45× |

### Arithmetic

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `add` | 32 (small) | coprime | 5,000 | 547.8 ± 2.3 ns/op (0.4% MAD) | 2,854.7 ± 28.3 ns/op (1.0% MAD) | 0.19× |
| `sub` | 32 (small) | coprime | 5,000 | 600.6 ± 1.0 ns/op (0.2% MAD) | 2,441.6 ± 33.0 ns/op (1.4% MAD) | 0.25× |
| `mul` | 32 (small) | coprime | 1,000 | 480.7 ± 1.5 ns/op (0.3% MAD) | 4,019.1 ± 36.3 ns/op (0.9% MAD) | 0.12× |
| `truediv` | 32 (small) | coprime | 1,000 | 575.4 ± 3.7 ns/op (0.6% MAD) | 3,618.6 ± 53.6 ns/op (1.5% MAD) | 0.16× |
| `floordiv` | 32 (small) | coprime | 1,000 | 265.0 ± 2.8 ns/op (1.0% MAD) | 60.3 ± 0.5 ns/op (0.9% MAD) | 4.40× |
| `mod` | 32 (small) | coprime | 1,000 | 798.2 ± 2.0 ns/op (0.2% MAD) | 4,083.7 ± 25.4 ns/op (0.6% MAD) | 0.20× |
| `divmod` | 32 (small) | coprime | 1,000 | 852.8 ± 0.8 ns/op (0.1% MAD) | 4,052.7 ± 27.3 ns/op (0.7% MAD) | 0.21× |
| `add` | 32 (small) | cross_cancel | 5,000 | 421.4 ± 1.4 ns/op (0.3% MAD) | 1,857.4 ± 36.5 ns/op (2.0% MAD) | 0.23× |
| `sub` | 32 (small) | cross_cancel | 5,000 | 425.2 ± 0.8 ns/op (0.2% MAD) | 1,818.3 ± 17.6 ns/op (1.0% MAD) | 0.23× |
| `mul` | 32 (small) | cross_cancel | 1,000 | 499.7 ± 3.0 ns/op (0.6% MAD) | 2,342.4 ± 24.3 ns/op (1.0% MAD) | 0.21× |
| `truediv` | 32 (small) | cross_cancel | 1,000 | 532.9 ± 3.8 ns/op (0.7% MAD) | 1,705.9 ± 3.2 ns/op (0.2% MAD) | 0.31× |
| `floordiv` | 32 (small) | cross_cancel | 1,000 | 239.6 ± 0.7 ns/op (0.3% MAD) | 70.5 ± 0.4 ns/op (0.6% MAD) | 3.40× |
| `mod` | 32 (small) | cross_cancel | 1,000 | 666.4 ± 2.0 ns/op (0.3% MAD) | 3,521.7 ± 11.9 ns/op (0.3% MAD) | 0.19× |
| `divmod` | 32 (small) | cross_cancel | 1,000 | 705.6 ± 1.7 ns/op (0.2% MAD) | 3,516.6 ± 26.2 ns/op (0.7% MAD) | 0.20× |
| `add` | 128 (medium) | coprime | 2,000 | 767.4 ± 2.0 ns/op (0.3% MAD) | 14,322.9 ± 73.5 ns/op (0.5% MAD) | 0.05× |
| `sub` | 128 (medium) | coprime | 2,000 | 786.5 ± 1.9 ns/op (0.2% MAD) | 15,446.8 ± 132.7 ns/op (0.9% MAD) | 0.05× |
| `mul` | 128 (medium) | coprime | 400 | 1,012.7 ± 7.1 ns/op (0.7% MAD) | 20,942.5 ± 113.4 ns/op (0.5% MAD) | 0.05× |
| `truediv` | 128 (medium) | coprime | 400 | 1,042.9 ± 7.1 ns/op (0.7% MAD) | 19,972.6 ± 65.0 ns/op (0.3% MAD) | 0.05× |
| `floordiv` | 128 (medium) | coprime | 400 | 245.6 ± 0.6 ns/op (0.2% MAD) | 71.3 ± 0.2 ns/op (0.2% MAD) | 3.44× |
| `mod` | 128 (medium) | coprime | 400 | 1,275.3 ± 5.9 ns/op (0.5% MAD) | 5,362.7 ± 13.2 ns/op (0.2% MAD) | 0.24× |
| `divmod` | 128 (medium) | coprime | 400 | 1,299.2 ± 4.5 ns/op (0.3% MAD) | 5,446.9 ± 50.4 ns/op (0.9% MAD) | 0.24× |
| `add` | 128 (medium) | cross_cancel | 2,000 | 660.6 ± 1.0 ns/op (0.2% MAD) | 8,684.8 ± 31.6 ns/op (0.4% MAD) | 0.08× |
| `sub` | 128 (medium) | cross_cancel | 2,000 | 666.4 ± 2.1 ns/op (0.3% MAD) | 8,845.7 ± 37.4 ns/op (0.4% MAD) | 0.08× |
| `mul` | 128 (medium) | cross_cancel | 400 | 972.6 ± 5.4 ns/op (0.6% MAD) | 9,198.9 ± 14.7 ns/op (0.2% MAD) | 0.11× |
| `truediv` | 128 (medium) | cross_cancel | 400 | 893.3 ± 2.4 ns/op (0.3% MAD) | 7,852.8 ± 179.8 ns/op (2.3% MAD) | 0.11× |
| `floordiv` | 128 (medium) | cross_cancel | 400 | 315.8 ± 2.7 ns/op (0.9% MAD) | 113.0 ± 0.7 ns/op (0.6% MAD) | 2.79× |
| `mod` | 128 (medium) | cross_cancel | 400 | 1,061.5 ± 2.3 ns/op (0.2% MAD) | 15,207.5 ± 66.5 ns/op (0.4% MAD) | 0.07× |
| `divmod` | 128 (medium) | cross_cancel | 400 | 1,106.4 ± 5.7 ns/op (0.5% MAD) | 14,973.9 ± 133.4 ns/op (0.9% MAD) | 0.07× |
| `add` | 1024 (large) | coprime | 200 | 6,077.3 ± 4.3 ns/op (0.1% MAD) | 285,358.8 ± 813.3 ns/op (0.3% MAD) | 0.02× |
| `sub` | 1024 (large) | coprime | 200 | 6,073.9 ± 6.3 ns/op (0.1% MAD) | 307,650.5 ± 650.7 ns/op (0.2% MAD) | 0.02× |
| `mul` | 1024 (large) | coprime | 40 | 8,986.9 ± 20.0 ns/op (0.2% MAD) | 383,613.2 ± 2,466.1 ns/op (0.6% MAD) | 0.02× |
| `truediv` | 1024 (large) | coprime | 40 | 8,692.6 ± 24.1 ns/op (0.3% MAD) | 375,121.5 ± 702.5 ns/op (0.2% MAD) | 0.02× |
| `floordiv` | 1024 (large) | coprime | 40 | 1,918.3 ± 4.8 ns/op (0.2% MAD) | 688.5 ± 6.2 ns/op (0.9% MAD) | 2.79× |
| `mod` | 1024 (large) | coprime | 40 | 12,426.6 ± 26.8 ns/op (0.2% MAD) | 389,112.3 ± 1,093.0 ns/op (0.3% MAD) | 0.03× |
| `divmod` | 1024 (large) | coprime | 40 | 12,521.3 ± 43.6 ns/op (0.3% MAD) | 393,208.8 ± 538.5 ns/op (0.1% MAD) | 0.03× |
| `add` | 1024 (large) | cross_cancel | 200 | 3,674.9 ± 12.1 ns/op (0.3% MAD) | 189,142.1 ± 2,638.3 ns/op (1.4% MAD) | 0.02× |
| `sub` | 1024 (large) | cross_cancel | 200 | 3,682.2 ± 7.3 ns/op (0.2% MAD) | 176,436.1 ± 430.3 ns/op (0.2% MAD) | 0.02× |
| `mul` | 1024 (large) | cross_cancel | 40 | 5,464.0 ± 3.5 ns/op (0.1% MAD) | 170,425.2 ± 101.9 ns/op (0.1% MAD) | 0.03× |
| `truediv` | 1024 (large) | cross_cancel | 40 | 5,236.9 ± 4.8 ns/op (0.1% MAD) | 142,171.8 ± 345.4 ns/op (0.2% MAD) | 0.04× |
| `floordiv` | 1024 (large) | cross_cancel | 40 | 2,547.0 ± 5.5 ns/op (0.2% MAD) | 939.8 ± 14.5 ns/op (1.5% MAD) | 2.71× |
| `mod` | 1024 (large) | cross_cancel | 40 | 7,790.4 ± 5.0 ns/op (0.1% MAD) | 271,588.2 ± 326.1 ns/op (0.1% MAD) | 0.03× |
| `divmod` | 1024 (large) | cross_cancel | 40 | 7,812.2 ± 7.5 ns/op (0.1% MAD) | 270,751.3 ± 402.0 ns/op (0.1% MAD) | 0.03× |
| `add` | 8192 (very_large) | coprime | 10 | 170,447.5 ± 303.5 ns/op (0.2% MAD) | 16,616,017.9 ± 22,413.1 ns/op (0.1% MAD) | 0.01× |
| `sub` | 8192 (very_large) | coprime | 10 | 170,161.0 ± 165.3 ns/op (0.1% MAD) | 16,834,439.5 ± 22,851.0 ns/op (0.1% MAD) | 0.01× |
| `mul` | 8192 (very_large) | coprime | 2 | 234,275.5 ± 711.5 ns/op (0.3% MAD) | 19,825,685.5 ± 313,088.5 ns/op (1.6% MAD) | 0.01× |
| `truediv` | 8192 (very_large) | coprime | 2 | 234,315.5 ± 1,157.5 ns/op (0.5% MAD) | 19,612,324.5 ± 103,364.5 ns/op (0.5% MAD) | 0.01× |
| `floordiv` | 8192 (very_large) | coprime | 2 | 54,312.5 ± 90.5 ns/op (0.2% MAD) | 22,277.0 ± 55.0 ns/op (0.2% MAD) | 2.44× |
| `mod` | 8192 (very_large) | coprime | 2 | 403,468.5 ± 350.5 ns/op (0.1% MAD) | 20,995,805.5 ± 641,266.0 ns/op (3.1% MAD) | 0.02× |
| `divmod` | 8192 (very_large) | coprime | 2 | 405,377.0 ± 255.5 ns/op (0.1% MAD) | 19,694,499.0 ± 16,932.0 ns/op (0.1% MAD) | 0.02× |
| `add` | 8192 (very_large) | cross_cancel | 10 | 100,179.3 ± 43.1 ns/op (0.0% MAD) | 7,553,275.4 ± 19,618.9 ns/op (0.3% MAD) | 0.01× |
| `sub` | 8192 (very_large) | cross_cancel | 10 | 100,302.6 ± 59.1 ns/op (0.1% MAD) | 7,551,869.8 ± 20,017.6 ns/op (0.3% MAD) | 0.01× |
| `mul` | 8192 (very_large) | cross_cancel | 2 | 147,201.5 ± 701.0 ns/op (0.5% MAD) | 5,543,723.0 ± 54,587.5 ns/op (1.0% MAD) | 0.03× |
| `truediv` | 8192 (very_large) | cross_cancel | 2 | 129,288.0 ± 60.0 ns/op (0.0% MAD) | 4,026,836.0 ± 28,178.0 ns/op (0.7% MAD) | 0.03× |
| `floordiv` | 8192 (very_large) | cross_cancel | 2 | 110,528.0 ± 50.5 ns/op (0.0% MAD) | 29,495.5 ± 631.0 ns/op (2.1% MAD) | 3.75× |
| `mod` | 8192 (very_large) | cross_cancel | 2 | 258,215.5 ± 461.0 ns/op (0.2% MAD) | 8,858,440.5 ± 32,636.5 ns/op (0.4% MAD) | 0.03× |
| `divmod` | 8192 (very_large) | cross_cancel | 2 | 259,332.5 ± 811.5 ns/op (0.3% MAD) | 8,908,114.0 ± 40,927.0 ns/op (0.5% MAD) | 0.03× |

### Comparison

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `eq` | 32 (small) | same reduced value | 5,000 | 236.3 ± 1.1 ns/op (0.5% MAD) | 8.2 ± 0.0 ns/op (0.0% MAD) | 28.66× |
| `eq` | 32 (small) | equivalent unreduced source pair | 5,000 | 236.1 ± 0.7 ns/op (0.3% MAD) | 8.2 ± 0.0 ns/op (0.0% MAD) | 28.65× |
| `lt` | 32 (small) | close values; large cross-products | 5,000 | 307.5 ± 0.7 ns/op (0.2% MAD) | 33.2 ± 0.0 ns/op (0.0% MAD) | 9.27× |
| `ne` | 32 (small) | independent large cross-products | 5,000 | 258.5 ± 0.6 ns/op (0.2% MAD) | 2.5 ± 0.0 ns/op (0.2% MAD) | 105.30× |
| `le` | 32 (small) | independent large cross-products | 5,000 | 322.9 ± 1.4 ns/op (0.4% MAD) | 31.8 ± 0.0 ns/op (0.0% MAD) | 10.14× |
| `ge` | 32 (small) | independent large cross-products | 5,000 | 312.3 ± 0.5 ns/op (0.2% MAD) | 32.1 ± 0.0 ns/op (0.0% MAD) | 9.74× |
| `gt` | 32 (small) | close values; reversed operands | 5,000 | 308.6 ± 0.6 ns/op (0.2% MAD) | 33.8 ± 0.0 ns/op (0.0% MAD) | 9.12× |
| `lt` | 32 (small) | independent large cross-products | 5,000 | 312.7 ± 1.4 ns/op (0.4% MAD) | 32.0 ± 0.0 ns/op (0.0% MAD) | 9.76× |
| `eq` | 128 (medium) | same reduced value | 2,000 | 233.0 ± 1.9 ns/op (0.8% MAD) | 19.3 ± 0.0 ns/op (0.0% MAD) | 12.10× |
| `eq` | 128 (medium) | equivalent unreduced source pair | 2,000 | 232.7 ± 0.3 ns/op (0.1% MAD) | 18.4 ± 0.9 ns/op (4.9% MAD) | 12.67× |
| `lt` | 128 (medium) | close values; large cross-products | 2,000 | 356.2 ± 0.5 ns/op (0.1% MAD) | 48.5 ± 0.5 ns/op (1.0% MAD) | 7.35× |
| `ne` | 128 (medium) | independent large cross-products | 2,000 | 255.4 ± 0.6 ns/op (0.2% MAD) | 4.0 ± 0.0 ns/op (0.0% MAD) | 63.18× |
| `le` | 128 (medium) | independent large cross-products | 2,000 | 353.7 ± 0.9 ns/op (0.2% MAD) | 46.3 ± 0.1 ns/op (0.1% MAD) | 7.65× |
| `ge` | 128 (medium) | independent large cross-products | 2,000 | 357.8 ± 2.7 ns/op (0.8% MAD) | 46.7 ± 0.5 ns/op (1.1% MAD) | 7.66× |
| `gt` | 128 (medium) | close values; reversed operands | 2,000 | 357.1 ± 3.4 ns/op (0.9% MAD) | 48.0 ± 0.3 ns/op (0.6% MAD) | 7.43× |
| `lt` | 128 (medium) | independent large cross-products | 2,000 | 354.6 ± 2.0 ns/op (0.6% MAD) | 46.3 ± 0.1 ns/op (0.2% MAD) | 7.66× |
| `eq` | 1024 (large) | same reduced value | 200 | 227.9 ± 0.5 ns/op (0.2% MAD) | 34.6 ± 0.2 ns/op (0.7% MAD) | 6.58× |
| `eq` | 1024 (large) | equivalent unreduced source pair | 200 | 226.5 ± 0.6 ns/op (0.3% MAD) | 28.5 ± 0.0 ns/op (0.2% MAD) | 7.96× |
| `lt` | 1024 (large) | close values; large cross-products | 200 | 1,767.9 ± 5.8 ns/op (0.3% MAD) | 511.9 ± 0.1 ns/op (0.0% MAD) | 3.45× |
| `ne` | 1024 (large) | independent large cross-products | 200 | 250.2 ± 1.2 ns/op (0.5% MAD) | 2.4 ± 0.0 ns/op (0.0% MAD) | 106.25× |
| `le` | 1024 (large) | independent large cross-products | 200 | 1,741.8 ± 4.8 ns/op (0.3% MAD) | 497.1 ± 0.3 ns/op (0.1% MAD) | 3.50× |
| `ge` | 1024 (large) | independent large cross-products | 200 | 1,748.8 ± 4.5 ns/op (0.3% MAD) | 493.5 ± 2.0 ns/op (0.4% MAD) | 3.54× |
| `gt` | 1024 (large) | close values; reversed operands | 200 | 1,752.7 ± 4.2 ns/op (0.2% MAD) | 515.0 ± 0.8 ns/op (0.2% MAD) | 3.40× |
| `lt` | 1024 (large) | independent large cross-products | 200 | 1,745.6 ± 7.8 ns/op (0.4% MAD) | 496.0 ± 0.2 ns/op (0.0% MAD) | 3.52× |
| `eq` | 8192 (very_large) | same reduced value | 10 | 250.4 ± 6.9 ns/op (2.8% MAD) | 204.3 ± 0.1 ns/op (0.0% MAD) | 1.23× |
| `eq` | 8192 (very_large) | equivalent unreduced source pair | 10 | 242.4 ± 4.9 ns/op (2.0% MAD) | 202.4 ± 1.0 ns/op (0.5% MAD) | 1.20× |
| `lt` | 8192 (very_large) | close values; large cross-products | 10 | 53,292.3 ± 182.4 ns/op (0.3% MAD) | 17,745.4 ± 13.0 ns/op (0.1% MAD) | 3.00× |
| `ne` | 8192 (very_large) | independent large cross-products | 10 | 270.5 ± 5.0 ns/op (1.8% MAD) | 6.0 ± 1.0 ns/op (16.7% MAD) | 45.08× |
| `le` | 8192 (very_large) | independent large cross-products | 10 | 53,418.5 ± 181.3 ns/op (0.3% MAD) | 17,668.3 ± 9.1 ns/op (0.1% MAD) | 3.02× |
| `ge` | 8192 (very_large) | independent large cross-products | 10 | 53,103.8 ± 35.0 ns/op (0.1% MAD) | 17,673.3 ± 14.1 ns/op (0.1% MAD) | 3.00× |
| `gt` | 8192 (very_large) | close values; reversed operands | 10 | 53,598.8 ± 116.2 ns/op (0.2% MAD) | 17,776.5 ± 12.1 ns/op (0.1% MAD) | 3.02× |
| `lt` | 8192 (very_large) | independent large cross-products | 10 | 53,540.7 ± 329.6 ns/op (0.6% MAD) | 17,650.2 ± 11.0 ns/op (0.1% MAD) | 3.03× |

### Powers

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `pow_small_positive` | 32 (small) | exponent 2 | 5,000 | 479.6 ± 4.6 ns/op (1.0% MAD) | 2,751.9 ± 21.5 ns/op (0.8% MAD) | 0.17× |
| `pow_small_negative` | 32 (small) | exponent -2 | 5,000 | 552.2 ± 1.1 ns/op (0.2% MAD) | 2,804.4 ± 35.0 ns/op (1.2% MAD) | 0.20× |
| `pow_large_positive` | 32 (small) | exponent 16 | 500 | 713.2 ± 2.9 ns/op (0.4% MAD) | 28,527.3 ± 54.6 ns/op (0.2% MAD) | 0.02× |
| `pow_large_negative` | 32 (small) | exponent -16 | 500 | 797.8 ± 0.9 ns/op (0.1% MAD) | 29,565.0 ± 295.8 ns/op (1.0% MAD) | 0.03× |
| `pow_small_positive` | 128 (medium) | exponent 2 | 2,000 | 533.8 ± 3.8 ns/op (0.7% MAD) | 10,818.3 ± 32.7 ns/op (0.3% MAD) | 0.05× |
| `pow_small_negative` | 128 (medium) | exponent -2 | 2,000 | 562.8 ± 3.9 ns/op (0.7% MAD) | 10,814.7 ± 55.6 ns/op (0.5% MAD) | 0.05× |
| `pow_large_positive` | 128 (medium) | exponent 8 | 80 | 927.5 ± 5.9 ns/op (0.6% MAD) | 89,449.2 ± 260.4 ns/op (0.3% MAD) | 0.01× |
| `pow_large_negative` | 128 (medium) | exponent -8 | 80 | 951.8 ± 2.8 ns/op (0.3% MAD) | 89,383.9 ± 195.5 ns/op (0.2% MAD) | 0.01× |
| `pow_small_positive` | 1024 (large) | exponent 2 | 200 | 1,321.3 ± 4.2 ns/op (0.3% MAD) | 204,797.9 ± 230.7 ns/op (0.1% MAD) | 0.01× |
| `pow_small_negative` | 1024 (large) | exponent -2 | 200 | 1,402.5 ± 3.1 ns/op (0.2% MAD) | 201,805.7 ± 267.1 ns/op (0.1% MAD) | 0.01× |
| `pow_large_positive` | 1024 (large) | exponent 4 | 5 | 4,388.2 ± 18.0 ns/op (0.4% MAD) | 561,760.2 ± 1,096.0 ns/op (0.2% MAD) | 0.01× |
| `pow_large_negative` | 1024 (large) | exponent -4 | 5 | 4,460.4 ± 12.0 ns/op (0.3% MAD) | 565,399.0 ± 3,222.0 ns/op (0.6% MAD) | 0.01× |
| `pow_small_positive` | 8192 (very_large) | exponent 2 | 10 | 35,016.8 ± 220.3 ns/op (0.6% MAD) | 14,293,504.0 ± 104,673.7 ns/op (0.7% MAD) | <0.01× |
| `pow_small_negative` | 8192 (very_large) | exponent -2 | 10 | 34,883.6 ± 35.1 ns/op (0.1% MAD) | 14,201,767.6 ± 73,712.6 ns/op (0.5% MAD) | <0.01× |
| `pow_large_positive` | 8192 (very_large) | exponent 2 | 1 | 35,046.0 ± 81.0 ns/op (0.2% MAD) | 14,094,269.0 ± 29,695.0 ns/op (0.2% MAD) | <0.01× |
| `pow_large_negative` | 8192 (very_large) | exponent -2 | 1 | 35,016.0 ± 80.0 ns/op (0.2% MAD) | 14,202,052.0 ± 74,370.0 ns/op (0.5% MAD) | <0.01× |

### Conversion

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `to_int` | 32 (small) | signed coprime rational | 5,000 | 117.4 ± 0.9 ns/op (0.7% MAD) | 60.0 ± 0.8 ns/op (1.3% MAD) | 1.96× |
| `to_float` | 32 (small) | signed coprime rational | 5,000 | 136.8 ± 0.3 ns/op (0.2% MAD) | 723.8 ± 5.0 ns/op (0.7% MAD) | 0.19× |
| `floor` | 32 (small) | signed coprime rational | 5,000 | 110.6 ± 1.2 ns/op (1.1% MAD) | 38.7 ± 1.0 ns/op (2.5% MAD) | 2.86× |
| `ceil` | 32 (small) | signed coprime rational | 5,000 | 106.2 ± 0.4 ns/op (0.4% MAD) | 82.8 ± 0.1 ns/op (0.2% MAD) | 1.28× |
| `round` | 32 (small) | signed coprime rational | 5,000 | 250.8 ± 1.8 ns/op (0.7% MAD) | 120.3 ± 1.2 ns/op (1.0% MAD) | 2.09× |
| `to_string` | 32 (small) | signed coprime rational | 2,000 | 160.7 ± 0.3 ns/op (0.2% MAD) | 183.5 ± 0.9 ns/op (0.5% MAD) | 0.88× |
| `to_int` | 128 (medium) | signed coprime rational | 2,000 | 105.5 ± 0.1 ns/op (0.1% MAD) | 66.1 ± 0.1 ns/op (0.2% MAD) | 1.60× |
| `to_float` | 128 (medium) | signed coprime rational | 2,000 | 216.6 ± 2.5 ns/op (1.2% MAD) | 2,258.5 ± 8.7 ns/op (0.4% MAD) | 0.10× |
| `floor` | 128 (medium) | signed coprime rational | 2,000 | 99.0 ± 0.6 ns/op (0.6% MAD) | 62.6 ± 0.2 ns/op (0.3% MAD) | 1.58× |
| `ceil` | 128 (medium) | signed coprime rational | 2,000 | 146.9 ± 1.8 ns/op (1.3% MAD) | 128.8 ± 0.3 ns/op (0.2% MAD) | 1.14× |
| `round` | 128 (medium) | signed coprime rational | 2,000 | 205.6 ± 0.6 ns/op (0.3% MAD) | 153.2 ± 1.8 ns/op (1.2% MAD) | 1.34× |
| `to_string` | 128 (medium) | signed coprime rational | 500 | 238.9 ± 1.2 ns/op (0.5% MAD) | 861.6 ± 1.9 ns/op (0.2% MAD) | 0.28× |
| `to_int` | 1024 (large) | signed coprime rational | 200 | 77.1 ± 0.1 ns/op (0.2% MAD) | 84.8 ± 0.2 ns/op (0.2% MAD) | 0.91× |
| `to_float` | 1024 (large) | signed coprime rational | 200 | 330.1 ± 1.6 ns/op (0.5% MAD) | 21,390.4 ± 117.0 ns/op (0.5% MAD) | 0.02× |
| `floor` | 1024 (large) | signed coprime rational | 200 | 83.0 ± 0.0 ns/op (0.1% MAD) | 59.8 ± 0.4 ns/op (0.7% MAD) | 1.39× |
| `ceil` | 1024 (large) | signed coprime rational | 200 | 67.5 ± 0.5 ns/op (0.7% MAD) | 165.2 ± 3.5 ns/op (2.1% MAD) | 0.41× |
| `round` | 1024 (large) | signed coprime rational | 200 | 200.6 ± 0.4 ns/op (0.2% MAD) | 204.8 ± 0.3 ns/op (0.1% MAD) | 0.98× |
| `to_string` | 1024 (large) | signed coprime rational | 50 | 2,120.8 ± 0.8 ns/op (0.0% MAD) | 4,783.8 ± 52.9 ns/op (1.1% MAD) | 0.44× |
| `to_int` | 8192 (very_large) | signed coprime rational | 10 | 852.7 ± 0.1 ns/op (0.0% MAD) | 1,825.4 ± 32.0 ns/op (1.8% MAD) | 0.47× |
| `to_float` | 8192 (very_large) | signed coprime rational | 10 | 1,388.7 ± 4.0 ns/op (0.3% MAD) | 766,972.1 ± 1,729.3 ns/op (0.2% MAD) | <0.01× |
| `floor` | 8192 (very_large) | signed coprime rational | 10 | 836.6 ± 5.9 ns/op (0.7% MAD) | 1,905.6 ± 89.2 ns/op (4.7% MAD) | 0.44× |
| `ceil` | 8192 (very_large) | signed coprime rational | 10 | 1,153.2 ± 7.0 ns/op (0.6% MAD) | 3,244.1 ± 88.2 ns/op (2.7% MAD) | 0.36× |
| `round` | 8192 (very_large) | signed coprime rational | 10 | 1,368.5 ± 15.9 ns/op (1.2% MAD) | 3,266.1 ± 44.0 ns/op (1.3% MAD) | 0.42× |
| `to_string` | 8192 (very_large) | signed coprime rational | 5 | 117,861.6 ± 276.6 ns/op (0.2% MAD) | 97,369.0 ± 711.2 ns/op (0.7% MAD) | 1.21× |

### Continued fractions

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `limit_denominator_10` | 32 (small) | signed coprime rational | 100 | 802.6 ± 3.9 ns/op (0.5% MAD) | 993.6 ± 9.0 ns/op (0.9% MAD) | 0.81× |
| `limit_denominator_1000` | 32 (small) | signed coprime rational | 100 | 1,502.0 ± 1.4 ns/op (0.1% MAD) | 2,971.7 ± 141.6 ns/op (4.8% MAD) | 0.51× |
| `limit_denominator_10` | 128 (medium) | signed coprime rational | 25 | 959.0 ± 9.6 ns/op (1.0% MAD) | 1,213.1 ± 9.2 ns/op (0.8% MAD) | 0.79× |
| `limit_denominator_1000` | 128 (medium) | signed coprime rational | 25 | 1,672.8 ± 13.6 ns/op (0.8% MAD) | 2,362.8 ± 6.0 ns/op (0.3% MAD) | 0.71× |
| `limit_denominator_10` | 1024 (large) | signed coprime rational | 4 | 901.5 ± 25.2 ns/op (2.8% MAD) | 1,778.2 ± 12.5 ns/op (0.7% MAD) | 0.51× |
| `limit_denominator_1000` | 1024 (large) | signed coprime rational | 4 | 2,459.8 ± 32.5 ns/op (1.3% MAD) | 3,987.5 ± 12.5 ns/op (0.3% MAD) | 0.62× |
| `limit_denominator_10` | 8192 (very_large) | signed coprime rational | 1 | 7,064.0 ± 71.0 ns/op (1.0% MAD) | 14,958.0 ± 30.0 ns/op (0.2% MAD) | 0.47× |
| `limit_denominator_1000` | 8192 (very_large) | signed coprime rational | 1 | 9,708.0 ± 80.0 ns/op (0.8% MAD) | 20,809.0 ± 71.0 ns/op (0.3% MAD) | 0.47× |

## Analysis

- Workloads where Mojo's median was >5% lower: 57/161; CPython's median was >5% lower: 102/161; within ±5%: 2/161.
- Runtime/workload pairs with MAD above 10%: 1 of 322. Consult the raw sample file before interpreting small differences.
- Median CPython/Mojo ratio by operation group and operand category:

| Group | Small | Medium | Large | Very large | Binary64 |
|---|---:|---:|---:|---:|---:|
| Construction and normalization | 0.868× | 0.269× | 0.078× | 0.050× | 0.446× |
| Arithmetic | 0.212× | 0.076× | 0.029× | 0.020× | — |
| Comparison | 9.953× | 7.662× | 3.531× | 3.010× | — |
| Powers | 0.101× | 0.030× | 0.007× | 0.002× | — |
| Conversion | 1.619× | 1.241× | 0.676× | 0.429× | — |
| Continued fractions | 0.657× | 0.749× | 0.562× | 0.469× | — |

- Arithmetic median ratios fall from 0.212× (small) to 0.020× (very large), indicating a widening PyroMojo cost gap for these exact BigInt-heavy workloads. The measured API path includes Fraction GCD/cross-cancellation/result normalization and Decimo BigInt work; the suite does not isolate their individual shares.
- Comparisons favor Mojo for every category tested; group medians range from 3.01× to 9.95×. The large and very-large cases include close rational values that require substantial exact ordering work.
- Powers are the largest relative gap at scale: the very-large group median is 0.002×. Repeated arbitrary-precision exponentiation and normalization are candidate cost centers, but this suite does not attribute the gap to one primitive.
- `to_float()`'s ratio decreases from 0.189× at 32 bits to 0.002× at 8,192 bits. This is a clear scaling bottleneck for the current implementation path.
- Floor division is a consistent relative strength in these workloads; individual CPython/Mojo ratios span approximately 2.4×–4.4×. `limit_denominator()` is modestly slower in Mojo for all measured cases (ratios 0.47×–0.81×).
- BigInt operation timings include Fraction algorithm costs (normalization GCD, cross-cancellation, and result normalization) as exercised by the public API; they are not standalone Decimo primitive benchmarks.
- Construction workloads isolate Fraction construction from input BigInt creation; string workloads include parsing. Arithmetic operands are normalized before timing.
- `limit_denominator` cost depends on continued-fraction quotients and loop count; this report records deterministic inputs and hashes, but does not extrapolate to all rational distributions.
- No Fraction implementation optimization was made before this baseline. The initial unprotected capture was invalidated after observing compiler-elided comparison loops; final Mojo inputs use `black_box`. No before/after or universal speedup claim is made.

## Reproduction and limitations

Run from the repository root in the pinned Fractions workspace:

```sh
pixi install --manifest-path libraries/fractions/pixi.toml
pixi run --manifest-path libraries/fractions/pixi.toml python libraries/fractions/benchmarks/run_benchmarks.py
```

The runner requires CPython 3.12.3 and Mojo 1.2.0, verifies each result, and rewrites this report plus `baseline_samples.json`. This captured run used the pre-created workspace environment because the Pixi CLI was unavailable; the Pixi lockfile could not be independently re-resolved in this environment.

The dataset covers 32-, 128-, 1,024-, and 8,192-bit operand categories. Results do not cover every possible numerator/denominator distribution, machine, compiler build, or thermal/load state. Formal statistical significance is not claimed.
