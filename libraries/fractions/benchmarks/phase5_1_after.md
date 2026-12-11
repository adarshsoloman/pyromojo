# PyroMojo Fractions Phase 5.1 Post-Optimization Performance Capture

Benchmark date: 2026-12-11T22:37:37+05:30

## Environment

- CPU: AMD Ryzen 7 6800H with Radeon Graphics
- Cores / threads: 8 physical / 16 logical
- RAM: 15528944 kB total; 5711604 kB available; swap 4194300 kB total / 352956 kB free at capture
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
- Samples are reported as median and median absolute deviation (MAD); no samples were discarded. Raw batch timings and input hashes are in `phase5_1_after.json`.
- The benchmark is single-threaded. CPU frequency scaling, background load, thermal state, and the captured swap usage may affect results; these numbers describe this machine/run, not universal performance.

## Startup and compilation (separate from operation timings)

- Mojo compile/link wall time summed across size batches: 132.747 s.
- Executable wall time summed across size batches (startup + timed batches + output): 3.139 s.
- CPython process startup/imports are outside operation samples because the Python benchmark runs in the already-started harness process.

## Results

The ratio column is `CPython median ns/op ÷ Mojo median ns/op`: values above 1 indicate Mojo was faster for that measured workload; values below 1 indicate CPython was faster. This is a per-workload observation, not a general speedup claim.

### Construction and normalization

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `construct_integer` | 32 (small) | positive integer | 5,000 | 207.5 ± 2.5 ns/op (1.2% MAD) | 9.6 ± 0.0 ns/op (0.1% MAD) | 21.69× |
| `construct_pair_reduced` | 32 (small) | already reduced | 5,000 | 399.9 ± 2.9 ns/op (0.7% MAD) | 893.2 ± 32.1 ns/op (3.6% MAD) | 0.45× |
| `construct_string_rational` | 32 (small) | reduced rational text | 2,000 | 1,985.7 ± 364.4 ns/op (18.4% MAD) | 1,218.0 ± 14.2 ns/op (1.2% MAD) | 1.63× |
| `construct_decimal` | 32 (small) | exact finite decimal | 2,000 | 1,595.9 ± 2.7 ns/op (0.2% MAD) | 728.1 ± 5.4 ns/op (0.7% MAD) | 2.19× |
| `normalize_reducible` | 32 (small) | large shared factor | 1,000 | 372.0 ± 1.2 ns/op (0.3% MAD) | 537.8 ± 4.5 ns/op (0.8% MAD) | 0.69× |
| `normalize_already_reduced` | 32 (small) | coprime pair | 1,000 | 409.0 ± 5.2 ns/op (1.3% MAD) | 974.2 ± 5.2 ns/op (0.5% MAD) | 0.42× |
| `construct_integer` | 128 (medium) | positive integer | 2,000 | 209.0 ± 1.4 ns/op (0.7% MAD) | 13.1 ± 0.0 ns/op (0.1% MAD) | 15.90× |
| `construct_pair_reduced` | 128 (medium) | already reduced | 2,000 | 677.2 ± 7.7 ns/op (1.1% MAD) | 4,747.4 ± 8.7 ns/op (0.2% MAD) | 0.14× |
| `construct_string_rational` | 128 (medium) | reduced rational text | 500 | 1,830.7 ± 3.3 ns/op (0.2% MAD) | 5,169.1 ± 10.5 ns/op (0.2% MAD) | 0.35× |
| `construct_decimal` | 128 (medium) | exact finite decimal | 500 | 1,686.0 ± 4.1 ns/op (0.2% MAD) | 932.6 ± 4.8 ns/op (0.5% MAD) | 1.81× |
| `normalize_reducible` | 128 (medium) | large shared factor | 400 | 715.5 ± 2.4 ns/op (0.3% MAD) | 2,783.5 ± 11.6 ns/op (0.4% MAD) | 0.26× |
| `normalize_already_reduced` | 128 (medium) | coprime pair | 400 | 673.9 ± 4.4 ns/op (0.6% MAD) | 4,581.2 ± 19.6 ns/op (0.4% MAD) | 0.15× |
| `construct_integer` | 1024 (large) | positive integer | 200 | 348.4 ± 3.3 ns/op (0.9% MAD) | 96.6 ± 4.8 ns/op (5.0% MAD) | 3.61× |
| `construct_pair_reduced` | 1024 (large) | already reduced | 200 | 4,071.0 ± 16.1 ns/op (0.4% MAD) | 65,831.1 ± 203.0 ns/op (0.3% MAD) | 0.06× |
| `construct_string_rational` | 1024 (large) | reduced rational text | 50 | 7,535.7 ± 30.6 ns/op (0.4% MAD) | 71,129.3 ± 77.5 ns/op (0.1% MAD) | 0.11× |
| `construct_decimal` | 1024 (large) | exact finite decimal | 50 | 3,054.2 ± 8.8 ns/op (0.3% MAD) | 3,046.8 ± 7.4 ns/op (0.2% MAD) | 1.00× |
| `normalize_reducible` | 1024 (large) | large shared factor | 40 | 3,399.0 ± 14.8 ns/op (0.4% MAD) | 38,636.9 ± 23.8 ns/op (0.1% MAD) | 0.09× |
| `normalize_already_reduced` | 1024 (large) | coprime pair | 40 | 4,042.5 ± 2.5 ns/op (0.1% MAD) | 65,726.1 ± 28.8 ns/op (0.0% MAD) | 0.06× |
| `construct_integer` | 8192 (very_large) | positive integer | 10 | 216.4 ± 6.0 ns/op (2.8% MAD) | 686.3 ± 86.2 ns/op (12.6% MAD) | 0.32× |
| `construct_pair_reduced` | 8192 (very_large) | already reduced | 10 | 93,045.9 ± 45.0 ns/op (0.0% MAD) | 2,962,177.5 ± 537,396.1 ns/op (18.1% MAD) | 0.03× |
| `construct_string_rational` | 8192 (very_large) | reduced rational text | 5 | 160,157.8 ± 78.2 ns/op (0.0% MAD) | 2,480,871.4 ± 11,705.8 ns/op (0.5% MAD) | 0.06× |
| `construct_decimal` | 8192 (very_large) | exact finite decimal | 5 | 37,022.4 ± 36.0 ns/op (0.1% MAD) | 25,397.2 ± 272.6 ns/op (1.1% MAD) | 1.46× |
| `normalize_reducible` | 8192 (very_large) | large shared factor | 2 | 103,752.0 ± 140.5 ns/op (0.1% MAD) | 1,968,753.0 ± 12,423.5 ns/op (0.6% MAD) | 0.05× |
| `normalize_already_reduced` | 8192 (very_large) | coprime pair | 2 | 92,836.5 ± 20.0 ns/op (0.0% MAD) | 2,424,759.0 ± 6,207.0 ns/op (0.3% MAD) | 0.04× |
| `construct_from_float` | 53 (binary64) | exact IEEE-754 input | 2,000 | 573.1 ± 9.6 ns/op (1.7% MAD) | 1,233.6 ± 7.1 ns/op (0.6% MAD) | 0.46× |

### Arithmetic

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `add` | 32 (small) | coprime | 5,000 | 562.7 ± 4.7 ns/op (0.8% MAD) | 1,197.1 ± 5.9 ns/op (0.5% MAD) | 0.47× |
| `sub` | 32 (small) | coprime | 5,000 | 731.0 ± 104.3 ns/op (14.3% MAD) | 1,152.6 ± 3.2 ns/op (0.3% MAD) | 0.63× |
| `mul` | 32 (small) | coprime | 1,000 | 515.6 ± 3.9 ns/op (0.8% MAD) | 2,207.5 ± 21.7 ns/op (1.0% MAD) | 0.23× |
| `truediv` | 32 (small) | coprime | 1,000 | 596.2 ± 5.0 ns/op (0.8% MAD) | 1,741.5 ± 17.0 ns/op (1.0% MAD) | 0.34× |
| `floordiv` | 32 (small) | coprime | 1,000 | 270.9 ± 1.0 ns/op (0.4% MAD) | 59.9 ± 0.1 ns/op (0.2% MAD) | 4.52× |
| `mod` | 32 (small) | coprime | 1,000 | 806.7 ± 1.6 ns/op (0.2% MAD) | 1,667.1 ± 4.8 ns/op (0.3% MAD) | 0.48× |
| `divmod` | 32 (small) | coprime | 1,000 | 862.0 ± 0.8 ns/op (0.1% MAD) | 1,622.1 ± 7.4 ns/op (0.5% MAD) | 0.53× |
| `add` | 32 (small) | cross_cancel | 5,000 | 450.3 ± 8.1 ns/op (1.8% MAD) | 514.3 ± 1.0 ns/op (0.2% MAD) | 0.88× |
| `sub` | 32 (small) | cross_cancel | 5,000 | 547.8 ± 98.9 ns/op (18.1% MAD) | 515.7 ± 1.3 ns/op (0.3% MAD) | 1.06× |
| `mul` | 32 (small) | cross_cancel | 1,000 | 509.4 ± 8.4 ns/op (1.6% MAD) | 1,343.5 ± 4.7 ns/op (0.3% MAD) | 0.38× |
| `truediv` | 32 (small) | cross_cancel | 1,000 | 548.6 ± 6.2 ns/op (1.1% MAD) | 832.3 ± 14.1 ns/op (1.7% MAD) | 0.66× |
| `floordiv` | 32 (small) | cross_cancel | 1,000 | 241.1 ± 1.1 ns/op (0.5% MAD) | 66.3 ± 1.3 ns/op (2.0% MAD) | 3.64× |
| `mod` | 32 (small) | cross_cancel | 1,000 | 670.3 ± 7.4 ns/op (1.1% MAD) | 1,788.8 ± 15.4 ns/op (0.9% MAD) | 0.37× |
| `divmod` | 32 (small) | cross_cancel | 1,000 | 713.0 ± 2.7 ns/op (0.4% MAD) | 1,802.3 ± 8.9 ns/op (0.5% MAD) | 0.40× |
| `add` | 128 (medium) | coprime | 2,000 | 799.7 ± 3.4 ns/op (0.4% MAD) | 4,513.2 ± 13.3 ns/op (0.3% MAD) | 0.18× |
| `sub` | 128 (medium) | coprime | 2,000 | 813.7 ± 1.3 ns/op (0.2% MAD) | 4,520.4 ± 5.3 ns/op (0.1% MAD) | 0.18× |
| `mul` | 128 (medium) | coprime | 400 | 1,040.9 ± 4.7 ns/op (0.5% MAD) | 8,618.7 ± 21.2 ns/op (0.2% MAD) | 0.12× |
| `truediv` | 128 (medium) | coprime | 400 | 1,073.5 ± 5.5 ns/op (0.5% MAD) | 8,868.3 ± 38.8 ns/op (0.4% MAD) | 0.12× |
| `floordiv` | 128 (medium) | coprime | 400 | 247.6 ± 0.7 ns/op (0.3% MAD) | 76.0 ± 1.8 ns/op (2.4% MAD) | 3.26× |
| `mod` | 128 (medium) | coprime | 400 | 1,296.4 ± 2.2 ns/op (0.2% MAD) | 693.0 ± 4.5 ns/op (0.6% MAD) | 1.87× |
| `divmod` | 128 (medium) | coprime | 400 | 1,322.6 ± 4.3 ns/op (0.3% MAD) | 698.6 ± 3.6 ns/op (0.5% MAD) | 1.89× |
| `add` | 128 (medium) | cross_cancel | 2,000 | 682.7 ± 3.9 ns/op (0.6% MAD) | 2,050.0 ± 5.1 ns/op (0.2% MAD) | 0.33× |
| `sub` | 128 (medium) | cross_cancel | 2,000 | 686.4 ± 3.2 ns/op (0.5% MAD) | 2,020.5 ± 8.2 ns/op (0.4% MAD) | 0.34× |
| `mul` | 128 (medium) | cross_cancel | 400 | 980.2 ± 4.4 ns/op (0.4% MAD) | 4,070.9 ± 23.0 ns/op (0.6% MAD) | 0.24× |
| `truediv` | 128 (medium) | cross_cancel | 400 | 913.8 ± 0.6 ns/op (0.1% MAD) | 3,409.2 ± 18.7 ns/op (0.5% MAD) | 0.27× |
| `floordiv` | 128 (medium) | cross_cancel | 400 | 313.1 ± 0.1 ns/op (0.0% MAD) | 111.9 ± 0.4 ns/op (0.4% MAD) | 2.80× |
| `mod` | 128 (medium) | cross_cancel | 400 | 1,090.8 ± 7.0 ns/op (0.6% MAD) | 6,862.8 ± 16.0 ns/op (0.2% MAD) | 0.16× |
| `divmod` | 128 (medium) | cross_cancel | 400 | 1,134.1 ± 1.5 ns/op (0.1% MAD) | 7,226.6 ± 18.3 ns/op (0.3% MAD) | 0.16× |
| `add` | 1024 (large) | coprime | 200 | 6,137.6 ± 10.5 ns/op (0.2% MAD) | 68,930.0 ± 89.5 ns/op (0.1% MAD) | 0.09× |
| `sub` | 1024 (large) | coprime | 200 | 6,143.2 ± 12.1 ns/op (0.2% MAD) | 69,118.8 ± 77.0 ns/op (0.1% MAD) | 0.09× |
| `mul` | 1024 (large) | coprime | 40 | 9,093.8 ± 7.5 ns/op (0.1% MAD) | 134,948.2 ± 277.5 ns/op (0.2% MAD) | 0.07× |
| `truediv` | 1024 (large) | coprime | 40 | 8,815.5 ± 63.1 ns/op (0.7% MAD) | 132,655.6 ± 79.1 ns/op (0.1% MAD) | 0.07× |
| `floordiv` | 1024 (large) | coprime | 40 | 1,931.6 ± 4.5 ns/op (0.2% MAD) | 706.3 ± 1.0 ns/op (0.1% MAD) | 2.73× |
| `mod` | 1024 (large) | coprime | 40 | 15,525.4 ± 330.9 ns/op (2.1% MAD) | 73,156.4 ± 213.7 ns/op (0.3% MAD) | 0.21× |
| `divmod` | 1024 (large) | coprime | 40 | 15,686.8 ± 83.6 ns/op (0.5% MAD) | 70,184.6 ± 99.4 ns/op (0.1% MAD) | 0.22× |
| `add` | 1024 (large) | cross_cancel | 200 | 5,032.8 ± 29.3 ns/op (0.6% MAD) | 28,002.1 ± 38.6 ns/op (0.1% MAD) | 0.18× |
| `sub` | 1024 (large) | cross_cancel | 200 | 3,746.8 ± 29.7 ns/op (0.8% MAD) | 28,107.9 ± 47.4 ns/op (0.2% MAD) | 0.13× |
| `mul` | 1024 (large) | cross_cancel | 40 | 5,504.9 ± 7.0 ns/op (0.1% MAD) | 68,635.0 ± 48.1 ns/op (0.1% MAD) | 0.08× |
| `truediv` | 1024 (large) | cross_cancel | 40 | 5,293.3 ± 4.0 ns/op (0.1% MAD) | 53,325.1 ± 35.6 ns/op (0.1% MAD) | 0.10× |
| `floordiv` | 1024 (large) | cross_cancel | 40 | 2,564.7 ± 2.2 ns/op (0.1% MAD) | 953.0 ± 12.5 ns/op (1.3% MAD) | 2.69× |
| `mod` | 1024 (large) | cross_cancel | 40 | 8,068.4 ± 124.4 ns/op (1.5% MAD) | 99,503.4 ± 182.3 ns/op (0.2% MAD) | 0.08× |
| `divmod` | 1024 (large) | cross_cancel | 40 | 7,931.4 ± 46.8 ns/op (0.6% MAD) | 95,814.9 ± 102.2 ns/op (0.1% MAD) | 0.08× |
| `add` | 8192 (very_large) | coprime | 10 | 172,473.7 ± 315.6 ns/op (0.2% MAD) | 2,314,086.0 ± 2,263.1 ns/op (0.1% MAD) | 0.07× |
| `sub` | 8192 (very_large) | coprime | 10 | 172,491.7 ± 164.3 ns/op (0.1% MAD) | 2,322,876.4 ± 7,558.1 ns/op (0.3% MAD) | 0.07× |
| `mul` | 8192 (very_large) | coprime | 2 | 237,789.0 ± 671.5 ns/op (0.3% MAD) | 4,724,411.5 ± 6,943.0 ns/op (0.1% MAD) | 0.05× |
| `truediv` | 8192 (very_large) | coprime | 2 | 236,838.0 ± 741.0 ns/op (0.3% MAD) | 4,761,641.0 ± 25,126.5 ns/op (0.5% MAD) | 0.05× |
| `floordiv` | 8192 (very_large) | coprime | 2 | 54,736.5 ± 55.5 ns/op (0.1% MAD) | 22,512.0 ± 125.5 ns/op (0.6% MAD) | 2.43× |
| `mod` | 8192 (very_large) | coprime | 2 | 407,848.5 ± 906.5 ns/op (0.2% MAD) | 2,368,600.0 ± 8,190.0 ns/op (0.3% MAD) | 0.17× |
| `divmod` | 8192 (very_large) | coprime | 2 | 407,182.5 ± 220.5 ns/op (0.1% MAD) | 2,383,748.0 ± 22,787.0 ns/op (1.0% MAD) | 0.17× |
| `add` | 8192 (very_large) | cross_cancel | 10 | 101,220.1 ± 266.5 ns/op (0.3% MAD) | 475,847.0 ± 1,153.2 ns/op (0.2% MAD) | 0.21× |
| `sub` | 8192 (very_large) | cross_cancel | 10 | 101,879.2 ± 207.3 ns/op (0.2% MAD) | 477,245.6 ± 3,129.8 ns/op (0.7% MAD) | 0.21× |
| `mul` | 8192 (very_large) | cross_cancel | 2 | 148,950.5 ± 165.5 ns/op (0.1% MAD) | 2,351,789.0 ± 9,653.0 ns/op (0.4% MAD) | 0.06× |
| `truediv` | 8192 (very_large) | cross_cancel | 2 | 131,633.0 ± 245.0 ns/op (0.2% MAD) | 918,414.0 ± 5,019.0 ns/op (0.5% MAD) | 0.14× |
| `floordiv` | 8192 (very_large) | cross_cancel | 2 | 112,332.5 ± 125.0 ns/op (0.1% MAD) | 29,394.5 ± 215.5 ns/op (0.7% MAD) | 3.82× |
| `mod` | 8192 (very_large) | cross_cancel | 2 | 262,450.0 ± 485.5 ns/op (0.2% MAD) | 2,911,532.5 ± 17,979.0 ns/op (0.6% MAD) | 0.09× |
| `divmod` | 8192 (very_large) | cross_cancel | 2 | 264,118.0 ± 581.5 ns/op (0.2% MAD) | 2,893,239.0 ± 10,690.0 ns/op (0.4% MAD) | 0.09× |

### Comparison

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `eq` | 32 (small) | same reduced value | 5,000 | 235.9 ± 0.5 ns/op (0.2% MAD) | 8.3 ± 0.0 ns/op (0.0% MAD) | 28.47× |
| `eq` | 32 (small) | equivalent unreduced source pair | 5,000 | 248.8 ± 13.2 ns/op (5.3% MAD) | 8.3 ± 0.0 ns/op (0.0% MAD) | 30.02× |
| `lt` | 32 (small) | close values; large cross-products | 5,000 | 319.8 ± 4.3 ns/op (1.4% MAD) | 33.4 ± 0.0 ns/op (0.1% MAD) | 9.58× |
| `ne` | 32 (small) | independent large cross-products | 5,000 | 257.4 ± 0.3 ns/op (0.1% MAD) | 2.5 ± 0.0 ns/op (0.1% MAD) | 104.34× |
| `le` | 32 (small) | independent large cross-products | 5,000 | 316.6 ± 1.5 ns/op (0.5% MAD) | 32.8 ± 0.8 ns/op (2.4% MAD) | 9.65× |
| `ge` | 32 (small) | independent large cross-products | 5,000 | 317.6 ± 2.9 ns/op (0.9% MAD) | 32.2 ± 0.0 ns/op (0.0% MAD) | 9.85× |
| `gt` | 32 (small) | close values; reversed operands | 5,000 | 337.2 ± 14.1 ns/op (4.2% MAD) | 33.9 ± 0.1 ns/op (0.2% MAD) | 9.95× |
| `lt` | 32 (small) | independent large cross-products | 5,000 | 318.5 ± 3.1 ns/op (1.0% MAD) | 32.2 ± 0.2 ns/op (0.6% MAD) | 9.89× |
| `eq` | 128 (medium) | same reduced value | 2,000 | 234.7 ± 1.4 ns/op (0.6% MAD) | 8.7 ± 0.0 ns/op (0.1% MAD) | 26.83× |
| `eq` | 128 (medium) | equivalent unreduced source pair | 2,000 | 234.9 ± 1.2 ns/op (0.5% MAD) | 8.7 ± 0.0 ns/op (0.1% MAD) | 26.86× |
| `lt` | 128 (medium) | close values; large cross-products | 2,000 | 347.6 ± 0.4 ns/op (0.1% MAD) | 48.3 ± 0.0 ns/op (0.1% MAD) | 7.20× |
| `ne` | 128 (medium) | independent large cross-products | 2,000 | 258.1 ± 1.1 ns/op (0.4% MAD) | 4.5 ± 0.0 ns/op (0.1% MAD) | 57.51× |
| `le` | 128 (medium) | independent large cross-products | 2,000 | 345.5 ± 1.8 ns/op (0.5% MAD) | 46.8 ± 0.2 ns/op (0.4% MAD) | 7.39× |
| `ge` | 128 (medium) | independent large cross-products | 2,000 | 347.2 ± 2.1 ns/op (0.6% MAD) | 47.3 ± 0.5 ns/op (1.0% MAD) | 7.34× |
| `gt` | 128 (medium) | close values; reversed operands | 2,000 | 347.5 ± 2.9 ns/op (0.8% MAD) | 47.9 ± 0.1 ns/op (0.3% MAD) | 7.25× |
| `lt` | 128 (medium) | independent large cross-products | 2,000 | 347.8 ± 2.2 ns/op (0.6% MAD) | 46.9 ± 0.2 ns/op (0.5% MAD) | 7.41× |
| `eq` | 1024 (large) | same reduced value | 200 | 229.9 ± 1.1 ns/op (0.5% MAD) | 28.6 ± 0.1 ns/op (0.2% MAD) | 8.05× |
| `eq` | 1024 (large) | equivalent unreduced source pair | 200 | 229.7 ± 0.7 ns/op (0.3% MAD) | 28.6 ± 0.0 ns/op (0.0% MAD) | 8.05× |
| `lt` | 1024 (large) | close values; large cross-products | 200 | 1,795.8 ± 6.9 ns/op (0.4% MAD) | 545.5 ± 0.6 ns/op (0.1% MAD) | 3.29× |
| `ne` | 1024 (large) | independent large cross-products | 200 | 244.6 ± 0.2 ns/op (0.1% MAD) | 2.4 ± 0.0 ns/op (2.1% MAD) | 103.86× |
| `le` | 1024 (large) | independent large cross-products | 200 | 1,755.5 ± 1.6 ns/op (0.1% MAD) | 531.2 ± 0.2 ns/op (0.0% MAD) | 3.30× |
| `ge` | 1024 (large) | independent large cross-products | 200 | 1,760.8 ± 5.4 ns/op (0.3% MAD) | 530.7 ± 0.1 ns/op (0.0% MAD) | 3.32× |
| `gt` | 1024 (large) | close values; reversed operands | 200 | 1,787.8 ± 18.1 ns/op (1.0% MAD) | 545.5 ± 1.1 ns/op (0.2% MAD) | 3.28× |
| `lt` | 1024 (large) | independent large cross-products | 200 | 1,768.3 ± 3.5 ns/op (0.2% MAD) | 531.5 ± 0.1 ns/op (0.0% MAD) | 3.33× |
| `eq` | 8192 (very_large) | same reduced value | 10 | 249.4 ± 3.9 ns/op (1.6% MAD) | 205.4 ± 0.0 ns/op (0.0% MAD) | 1.21× |
| `eq` | 8192 (very_large) | equivalent unreduced source pair | 10 | 248.5 ± 4.0 ns/op (1.6% MAD) | 204.4 ± 0.1 ns/op (0.0% MAD) | 1.22× |
| `lt` | 8192 (very_large) | close values; large cross-products | 10 | 54,049.9 ± 54.1 ns/op (0.1% MAD) | 17,994.4 ± 26.1 ns/op (0.1% MAD) | 3.00× |
| `ne` | 8192 (very_large) | independent large cross-products | 10 | 261.5 ± 1.0 ns/op (0.4% MAD) | 6.1 ± 0.0 ns/op (0.0% MAD) | 42.87× |
| `le` | 8192 (very_large) | independent large cross-products | 10 | 53,617.1 ± 132.3 ns/op (0.2% MAD) | 17,822.1 ± 9.0 ns/op (0.1% MAD) | 3.01× |
| `ge` | 8192 (very_large) | independent large cross-products | 10 | 53,861.6 ± 235.4 ns/op (0.4% MAD) | 17,840.1 ± 31.1 ns/op (0.2% MAD) | 3.02× |
| `gt` | 8192 (very_large) | close values; reversed operands | 10 | 53,762.3 ± 50.1 ns/op (0.1% MAD) | 17,956.3 ± 38.0 ns/op (0.2% MAD) | 2.99× |
| `lt` | 8192 (very_large) | independent large cross-products | 10 | 53,637.1 ± 73.1 ns/op (0.1% MAD) | 17,929.2 ± 19.0 ns/op (0.1% MAD) | 2.99× |

### Powers

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `pow_small_positive` | 32 (small) | exponent 2 | 5,000 | 491.3 ± 4.3 ns/op (0.9% MAD) | 382.2 ± 2.3 ns/op (0.6% MAD) | 1.29× |
| `pow_small_negative` | 32 (small) | exponent -2 | 5,000 | 565.4 ± 9.2 ns/op (1.6% MAD) | 391.7 ± 4.4 ns/op (1.1% MAD) | 1.44× |
| `pow_large_positive` | 32 (small) | exponent 16 | 500 | 750.4 ± 0.5 ns/op (0.1% MAD) | 1,350.9 ± 6.7 ns/op (0.5% MAD) | 0.56× |
| `pow_large_negative` | 32 (small) | exponent -16 | 500 | 837.0 ± 1.1 ns/op (0.1% MAD) | 1,347.2 ± 4.5 ns/op (0.3% MAD) | 0.62× |
| `pow_small_positive` | 128 (medium) | exponent 2 | 2,000 | 547.7 ± 10.9 ns/op (2.0% MAD) | 417.8 ± 1.2 ns/op (0.3% MAD) | 1.31× |
| `pow_small_negative` | 128 (medium) | exponent -2 | 2,000 | 1,091.2 ± 47.8 ns/op (4.4% MAD) | 428.1 ± 3.3 ns/op (0.8% MAD) | 2.55× |
| `pow_large_positive` | 128 (medium) | exponent 8 | 80 | 1,935.1 ± 34.2 ns/op (1.8% MAD) | 1,428.0 ± 10.3 ns/op (0.7% MAD) | 1.36× |
| `pow_large_negative` | 128 (medium) | exponent -8 | 80 | 1,850.5 ± 44.5 ns/op (2.4% MAD) | 1,431.2 ± 12.5 ns/op (0.9% MAD) | 1.29× |
| `pow_small_positive` | 1024 (large) | exponent 2 | 200 | 1,347.1 ± 5.2 ns/op (0.4% MAD) | 1,399.2 ± 11.9 ns/op (0.8% MAD) | 0.96× |
| `pow_small_negative` | 1024 (large) | exponent -2 | 200 | 1,429.7 ± 7.0 ns/op (0.5% MAD) | 1,402.3 ± 15.0 ns/op (1.1% MAD) | 1.02× |
| `pow_large_positive` | 1024 (large) | exponent 4 | 5 | 4,410.2 ± 14.0 ns/op (0.3% MAD) | 3,907.2 ± 78.2 ns/op (2.0% MAD) | 1.13× |
| `pow_large_negative` | 1024 (large) | exponent -4 | 5 | 4,492.4 ± 16.2 ns/op (0.4% MAD) | 3,893.2 ± 74.2 ns/op (1.9% MAD) | 1.15× |
| `pow_small_positive` | 8192 (very_large) | exponent 2 | 10 | 35,416.5 ± 237.4 ns/op (0.7% MAD) | 21,325.6 ± 329.5 ns/op (1.5% MAD) | 1.66× |
| `pow_small_negative` | 8192 (very_large) | exponent -2 | 10 | 35,110.8 ± 106.2 ns/op (0.3% MAD) | 21,177.3 ± 484.9 ns/op (2.3% MAD) | 1.66× |
| `pow_large_positive` | 8192 (very_large) | exponent 2 | 1 | 35,536.0 ± 150.0 ns/op (0.4% MAD) | 19,576.0 ± 90.0 ns/op (0.5% MAD) | 1.82× |
| `pow_large_negative` | 8192 (very_large) | exponent -2 | 1 | 35,606.0 ± 120.0 ns/op (0.3% MAD) | 19,586.0 ± 30.0 ns/op (0.2% MAD) | 1.82× |

### Conversion

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `to_int` | 32 (small) | signed coprime rational | 5,000 | 118.2 ± 0.8 ns/op (0.7% MAD) | 56.6 ± 0.2 ns/op (0.3% MAD) | 2.09× |
| `to_float` | 32 (small) | signed coprime rational | 5,000 | 138.3 ± 0.1 ns/op (0.1% MAD) | 271.2 ± 0.3 ns/op (0.1% MAD) | 0.51× |
| `floor` | 32 (small) | signed coprime rational | 5,000 | 110.6 ± 0.2 ns/op (0.2% MAD) | 35.9 ± 0.2 ns/op (0.6% MAD) | 3.08× |
| `ceil` | 32 (small) | signed coprime rational | 5,000 | 106.8 ± 0.9 ns/op (0.9% MAD) | 80.6 ± 1.3 ns/op (1.6% MAD) | 1.33× |
| `round` | 32 (small) | signed coprime rational | 5,000 | 251.9 ± 0.2 ns/op (0.1% MAD) | 117.8 ± 4.6 ns/op (3.9% MAD) | 2.14× |
| `to_string` | 32 (small) | signed coprime rational | 2,000 | 164.8 ± 2.8 ns/op (1.7% MAD) | 166.0 ± 0.7 ns/op (0.4% MAD) | 0.99× |
| `to_int` | 128 (medium) | signed coprime rational | 2,000 | 104.6 ± 0.2 ns/op (0.2% MAD) | 65.7 ± 0.2 ns/op (0.3% MAD) | 1.59× |
| `to_float` | 128 (medium) | signed coprime rational | 2,000 | 372.1 ± 4.4 ns/op (1.2% MAD) | 366.3 ± 1.4 ns/op (0.4% MAD) | 1.02× |
| `floor` | 128 (medium) | signed coprime rational | 2,000 | 164.9 ± 0.3 ns/op (0.2% MAD) | 61.4 ± 0.2 ns/op (0.4% MAD) | 2.69× |
| `ceil` | 128 (medium) | signed coprime rational | 2,000 | 248.2 ± 1.8 ns/op (0.7% MAD) | 128.3 ± 0.5 ns/op (0.4% MAD) | 1.93× |
| `round` | 128 (medium) | signed coprime rational | 2,000 | 342.6 ± 7.9 ns/op (2.3% MAD) | 140.7 ± 0.9 ns/op (0.7% MAD) | 2.43× |
| `to_string` | 128 (medium) | signed coprime rational | 500 | 429.0 ± 3.8 ns/op (0.9% MAD) | 881.7 ± 8.6 ns/op (1.0% MAD) | 0.49× |
| `to_int` | 1024 (large) | signed coprime rational | 200 | 78.2 ± 0.4 ns/op (0.5% MAD) | 92.0 ± 4.3 ns/op (4.7% MAD) | 0.85× |
| `to_float` | 1024 (large) | signed coprime rational | 200 | 333.1 ± 1.2 ns/op (0.4% MAD) | 578.9 ± 0.6 ns/op (0.1% MAD) | 0.58× |
| `floor` | 1024 (large) | signed coprime rational | 200 | 84.4 ± 0.5 ns/op (0.5% MAD) | 61.7 ± 1.2 ns/op (2.0% MAD) | 1.37× |
| `ceil` | 1024 (large) | signed coprime rational | 200 | 68.5 ± 0.8 ns/op (1.1% MAD) | 162.9 ± 0.1 ns/op (0.1% MAD) | 0.42× |
| `round` | 1024 (large) | signed coprime rational | 200 | 199.2 ± 0.2 ns/op (0.1% MAD) | 208.9 ± 0.1 ns/op (0.0% MAD) | 0.95× |
| `to_string` | 1024 (large) | signed coprime rational | 50 | 2,209.9 ± 1.4 ns/op (0.1% MAD) | 4,782.5 ± 50.3 ns/op (1.1% MAD) | 0.46× |
| `to_int` | 8192 (very_large) | signed coprime rational | 10 | 860.6 ± 5.0 ns/op (0.6% MAD) | 1,849.4 ± 44.0 ns/op (2.4% MAD) | 0.47× |
| `to_float` | 8192 (very_large) | signed coprime rational | 10 | 1,406.6 ± 6.0 ns/op (0.4% MAD) | 4,353.1 ± 4.1 ns/op (0.1% MAD) | 0.32× |
| `floor` | 8192 (very_large) | signed coprime rational | 10 | 846.6 ± 6.0 ns/op (0.7% MAD) | 1,852.5 ± 72.2 ns/op (3.9% MAD) | 0.46× |
| `ceil` | 8192 (very_large) | signed coprime rational | 10 | 1,171.2 ± 16.0 ns/op (1.4% MAD) | 3,047.6 ± 56.0 ns/op (1.8% MAD) | 0.38× |
| `round` | 8192 (very_large) | signed coprime rational | 10 | 1,364.6 ± 6.1 ns/op (0.4% MAD) | 4,020.4 ± 854.5 ns/op (21.3% MAD) | 0.34× |
| `to_string` | 8192 (very_large) | signed coprime rational | 5 | 119,200.4 ± 405.0 ns/op (0.3% MAD) | 98,801.4 ± 951.8 ns/op (1.0% MAD) | 1.21× |

### Continued fractions

| Operation | Operand bits | Workload shape | Iterations/sample | CPython median ± MAD | Mojo median ± MAD | CPython/Mojo |
|---|---:|---|---:|---:|---:|---:|
| `limit_denominator_10` | 32 (small) | signed coprime rational | 100 | 825.5 ± 1.6 ns/op (0.2% MAD) | 879.1 ± 16.4 ns/op (1.9% MAD) | 0.94× |
| `limit_denominator_1000` | 32 (small) | signed coprime rational | 100 | 1,536.3 ± 18.2 ns/op (1.2% MAD) | 2,143.6 ± 9.0 ns/op (0.4% MAD) | 0.72× |
| `limit_denominator_10` | 128 (medium) | signed coprime rational | 25 | 1,752.0 ± 38.9 ns/op (2.2% MAD) | 1,178.6 ± 4.4 ns/op (0.4% MAD) | 1.49× |
| `limit_denominator_1000` | 128 (medium) | signed coprime rational | 25 | 3,017.6 ± 6.0 ns/op (0.2% MAD) | 2,235.4 ± 6.4 ns/op (0.3% MAD) | 1.35× |
| `limit_denominator_10` | 1024 (large) | signed coprime rational | 4 | 891.8 ± 27.8 ns/op (3.1% MAD) | 1,820.8 ± 2.8 ns/op (0.2% MAD) | 0.49× |
| `limit_denominator_1000` | 1024 (large) | signed coprime rational | 4 | 2,472.0 ± 37.5 ns/op (1.5% MAD) | 3,899.8 ± 12.8 ns/op (0.3% MAD) | 0.63× |
| `limit_denominator_10` | 8192 (very_large) | signed coprime rational | 1 | 7,284.0 ± 111.0 ns/op (1.5% MAD) | 14,907.0 ± 40.0 ns/op (0.3% MAD) | 0.49× |
| `limit_denominator_1000` | 8192 (very_large) | signed coprime rational | 1 | 9,878.0 ± 160.0 ns/op (1.6% MAD) | 20,789.0 ± 19.0 ns/op (0.1% MAD) | 0.48× |

## Analysis

- Workloads where Mojo's median was >5% lower: 74/161; CPython's median was >5% lower: 81/161; within ±5%: 6/161.
- Runtime/workload pairs with MAD above 10%: 6 of 322. Consult the raw sample file before interpreting small differences.
- Median CPython/Mojo ratio by operation group and operand category:

| Group | Small | Medium | Large | Very large | Binary64 |
|---|---:|---:|---:|---:|---:|
| Construction and normalization | 1.161× | 0.306× | 0.097× | 0.059× | 0.465× |
| Arithmetic | 0.508× | 0.254× | 0.094× | 0.117× | — |
| Comparison | 9.918× | 7.399× | 3.323× | 2.999× | — |
| Powers | 0.953× | 1.333× | 1.074× | 1.738× | — |
| Conversion | 1.707× | 1.764× | 0.713× | 0.421× | — |
| Continued fractions | 0.828× | 1.418× | 0.562× | 0.482× | — |

- Arithmetic median ratios fall from 0.508× (small) to 0.117× (very large), indicating a widening PyroMojo cost gap for these exact BigInt-heavy workloads. The measured API path includes Fraction GCD/cross-cancellation/result normalization and Decimo BigInt work; the suite does not isolate their individual shares.
- Comparisons favor Mojo for every category tested; group medians range from 3.00× to 9.92×. The large and very-large cases include close rational values that require substantial exact ordering work.
- Powers are the largest relative gap at scale: the very-large group median is 1.738×. Repeated arbitrary-precision exponentiation and normalization are candidate cost centers, but this suite does not attribute the gap to one primitive.
- `to_float()`'s ratio decreases from 0.510× at 32 bits to 0.323× at 8,192 bits. This is a clear scaling bottleneck for the current implementation path.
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
