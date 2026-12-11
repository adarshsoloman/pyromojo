# PyroMojo Fractions benchmarks

This directory contains the Phase 5 performance harness and its captured baseline:

- `run_benchmarks.py` — deterministic CPython-vs-Mojo runner with exact-result preflight, warmups, batched timers, and sequential Mojo compilation by operand-size category.
- `PERFORMANCE.md` — environment, methodology, per-workload medians/MAD, analysis, and limitations.
- `baseline_samples.json` — all measured batch durations, input hashes, sample summaries, and environment metadata.

The baseline compares this Fractions API implementation against CPython 3.12.3. It is not a claim of universal performance or a formal statistical significance test. Results are specific to the recorded machine, software versions, deterministic operands, and compiler settings.

## Reproduce

From the repository root, create/use the pinned workspace environment and run:

```sh
pixi install --manifest-path libraries/fractions/pixi.toml
pixi run --manifest-path libraries/fractions/pixi.toml python libraries/fractions/benchmarks/run_benchmarks.py
```

The runner refuses CPython versions other than 3.12.3 and Mojo versions other than 1.2.0. Decimo is pinned to 0.16.0 in `pixi.toml` and `pixi.lock`. Pixi is required to create the environment; on systems where it is unavailable, invoke the runner with the Python executable from the already provisioned Fractions environment. When running without Pixi, lockfile re-resolution/consistency validation is not performed.

By default, the runner uses seed `0xFACADE2026`, seven measured batches per workload, and one warmup batch. Use `--samples N` for at least three measured batches. `--report PATH` and `--raw PATH` can redirect generated artifacts. Each run overwrites the selected report and raw sample paths.

The runner performs exact Python and Mojo correctness preflight before collecting timed samples, then checks timed results again. Rational values are compared as exact normalized numerator/denominator pairs; Float64 values are compared by IEEE-754 bit pattern. If a correctness check fails, the runner exits without writing a new report.

## Phase 5.1 focused optimization profiles

`profile_bottlenecks.py` measures BigInt copy/multiply, GCD, normalization, Fraction addition/subtraction/multiplication/division/powers, and Decimo Rational/Fraction Float64 conversion. It runs four deterministic operand-size classes (32, 128, 1,024, and 8,192 bits), validates exact outputs, warms up each runtime, then records seven batched samples with Mojo `black_box` barriers. Compiler time and generated setup are outside operation timing. The runner requires CPython 3.12.3 and Mojo 1.2.0.

```sh
pixi run --manifest-path libraries/fractions/pixi.toml python libraries/fractions/benchmarks/profile_bottlenecks.py --label before
pixi run --manifest-path libraries/fractions/pixi.toml python libraries/fractions/benchmarks/profile_bottlenecks.py --label after
```

The labels write separate `OPTIMIZATION_PROFILE_BEFORE.json` and `OPTIMIZATION_PROFILE_AFTER.json` artifacts by default. Pass `--output PATH` for a new capture without replacing either labeled profile. The Phase 5 baseline files remain unchanged. `OPTIMIZATION_REPORT.md` records the measured comparison and optimization conclusions; `phase5_1_after.json` and `phase5_1_after.md` retain the complete 161-workload post-change run.

## Methodology and interpretation

- The fixed workload set covers 32-, 128-, 1,024-, and 8,192-bit categories, plus exact binary64 construction. It includes construction/normalization, arithmetic, all six comparisons, powers, conversions, and `limit_denominator()`.
- Operands are generated deterministically from the documented seed. Workload records include a SHA-256 digest of the inputs; the runner regenerates the same cases from the seed.
- Construction and string parsing are timed as the operation under test; input values and arithmetic operands are otherwise prepared outside timed regions.
- Both runtimes perform the same iteration count for each workload. `perf_counter_ns()` measures batches, not isolated calls; medians and median absolute deviations are reported from all samples.
- Mojo compiles with `-O3` in sequential operand-size batches. The harness applies `std.benchmark.black_box` to each Mojo input on each iteration to prevent constant folding and loop-invariant code motion. That barrier has a proportionally greater impact on extremely short operations, so treat tiny-operation comparisons cautiously.
- Compilation and executable startup are excluded from per-operation samples. The report records summed compile/link time and summed Mojo executable wall time separately. Python startup/import time is also excluded.
- The run is single-threaded and does not pin CPU frequency or isolate the machine from background load. RAM/swap pressure, thermal state, compiler build, and other machine conditions can affect the result. Re-run on an otherwise idle machine before using these measurements for decisions.

The Phase 5 capture is the pre-optimization baseline; the separate Phase 5.1 follow-on and its measurements are documented above. The initial capture without a compiler barrier was discarded after comparison loops were found to be optimized away; `baseline_samples.json` is the rerun with the black-boxed inputs. No formal performance claim should be inferred beyond the measured workloads.
