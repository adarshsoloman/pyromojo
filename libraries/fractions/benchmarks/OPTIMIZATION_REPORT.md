# PyroMojo Fractions — Phase 5.1 Optimization Report

Date: 2026-12-11
Target: Mojo 1.2.0 / Decimo 0.16.0
Reference: CPython 3.12.3

## Summary

Four targeted changes were supported by component measurements and retained because they preserve exact results while producing measurable improvements:

1. Move the Euclidean GCD's current divisor instead of copying it on each iteration.
2. Use the addition/subtraction denominator-GCD theorem to reduce only by `gcd(result_numerator, denominator_gcd)` rather than fully normalizing the result.
3. Construct multiplication, division, and integer-power results through a private reduced-pair path after proving cancellation/power invariants.
4. Use Decimo `Rational(raw=True)` for `to_float()` after passing independent copies of the already canonical Fraction numerator and denominator.

The original Phase 5 `PERFORMANCE.md` and `baseline_samples.json` were not overwritten. The full post-change run used the same 161 case IDs and identical input hashes as that baseline. Exact correctness checks passed before and after timing.

## Environment and methodology

- CPU: AMD Ryzen 7 6800H with Radeon Graphics; 8 physical cores / 16 logical threads.
- OS/kernel: Ubuntu 24.04.5 LTS / Linux `7.0.0-28-generic`.
- CPython: 3.12.3.
- Mojo: 1.2.0 (`2016d0cd`); compiler `-O3`, host target defaults.
- Decimo: 0.16.0.
- Pixi CLI: unavailable; the pinned environment's Python and Mojo executables were used directly.
- Benchmark seed: `0xfacade2026`; one warmup batch and seven measured batches.
- Timing used `perf_counter_ns()` around batches. Setup and compilation were excluded from operation samples. Mojo timed inputs retained `std.benchmark.black_box` barriers.
- Focused profile: 64 component workloads (16 operations across 32-, 128-, 1,024-, and 8,192-bit categories), each exact-result validated against CPython before and after timing. The profile included GCD, normalization, arithmetic, powers, constructor variants, and rational/Fraction Float64 conversion.
- Full benchmark: 161 workloads; all case IDs and SHA-256 input hashes matched the Phase 5 baseline; all 161 workloads passed exact preflight and post-timing validation.
- No sampling or compiler instrumentation beyond the timer and black-box barriers was added. Figures include each runtime's batch-loop overhead. The profiles are single-machine evidence, not universal performance claims.

Full new raw data: `phase5_1_after.json` and `OPTIMIZATION_PROFILE_{BEFORE,AFTER}.json`. The Phase 5 capture remains in `baseline_samples.json`.

## Focused component results

`Mojo speedup` below is the pre-change Mojo median divided by its post-change median; it isolates Mojo changes and does not factor in CPython drift. Per-workload medians/MADs and raw samples are in the profile JSON files.

| Component/workload | Size | Before Mojo | After Mojo | Change | MAD before → after |
|---|---:|---:|---:|---:|---:|
| GCD, coprime | 8,192 bits | 2.775 ms | 2.404 ms | 1.15× faster | 1.05% → 0.31% |
| Normalize, coprime | 8,192 bits | 2.708 ms | 2.447 ms | 1.11× faster | 0.71% → 1.19% |
| Add | 8,192 bits | 16.864 ms | 2.459 ms | 6.86× faster | 0.87% → 0.24% |
| Subtract | 8,192 bits | 16.661 ms | 2.458 ms | 6.78× faster | 1.06% → 0.59% |
| Multiply, cross-cancellation case | 8,192 bits | 5.489 ms | 2.470 ms | 2.22× faster | 0.39% → 0.29% |
| True division | 8,192 bits | 20.179 ms | 4.775 ms | 4.23× faster | 3.13% → 0.38% |
| Fraction power, Phase 5 exponent | 8,192-bit base category | 14.146 ms | 19.336 µs | 731.57× faster | 0.79% → 0.32% |
| Fraction `to_float()` | 8,192-bit category | 692.311 µs | 2.515 µs | 275.27× faster | 1.53% → 0.80% |

The profile's raw constructor contrast also supports the Float64 diagnosis: normal Decimo Rational construction required a GCD while `raw=True` on a canonical pair avoided it. The conversion optimization still passes independently copied BigInts, so the raw constructor does not expose or share Fraction-owned storage.

## Full-suite before/after results

This comparison uses matching cases from `baseline_samples.json` and `phase5_1_after.json`. The table reports median Mojo operation time; the speedup convention is old Mojo median ÷ new Mojo median. CPython remained on the same machine and version, but its observed medians shifted modestly in some groups; the speedup column is not a CPython-relative ratio.

| Operation | Size | Before Mojo | After Mojo | Mojo improvement |
|---|---:|---:|---:|---:|
| Add | Small | 2.356 µs | 0.856 µs | 2.75× |
| Add | Medium | 11.504 µs | 3.282 µs | 3.51× |
| Add | Large | 237.251 µs | 48.466 µs | 4.90× |
| Add | Very large | 12.085 ms | 1.395 ms | 8.66× |
| Multiply | Large | 277.019 µs | 101.792 µs | 2.72× |
| Multiply | Very large | 12.685 ms | 3.538 ms | 3.59× |
| True division | Large | 258.647 µs | 92.990 µs | 2.78× |
| True division | Very large | 11.820 ms | 2.840 ms | 4.16× |
| Positive power | Large | 204.798 µs | 1.399 µs | 146.36× |
| Positive power | Very large | 14.294 ms | 21.326 µs | 670.25× |
| `to_float()` | Large | 21.390 µs | 0.579 µs | 36.95× |
| `to_float()` | Very large | 766.972 µs | 4.353 µs | 176.19× |

The full-suite ratios are workload-specific and sometimes differ from the focused component ratios because the case operands and iteration shapes differ. CPython median timings were broadly similar in the same-size arithmetic groups; the large improvement is attributable to reduced Mojo medians, not a claimed CPython slowdown. The full raw file retains the actual per-case samples, MADs, CPython values, and input hashes.

## Root-cause and ownership findings

### GCD and normalization

The former Euclidean loop copied `b` before replacing it with the remainder. Once `a % b` has completed, ownership of `b` can be moved into `a`; this saves one BigInt copy/allocation per Euclidean iteration. The large GCD improvement was measurable but modest, confirming that BigInt division and remainder remain the dominant GCD cost.

For reduced operands `a/b` and `c/d`, let `g = gcd(b, d)`. The sum/difference numerator formed over the least-common denominator can only share factors with that denominator through `g`; therefore reducing by `gcd(result_numerator, g)` is sufficient. Zero is handled explicitly as canonical `0/1`. This replaces a full result GCD on large products with a GCD involving only the original denominator gcd.

### Multiplication, division, and powers

The existing cross-cancellation in multiplication and division proves the resulting numerator and denominator coprime. Powers of a reduced numerator/denominator pair are also coprime. These paths now use `_from_reduced`, which still copies both incoming BigInts to preserve ownership, canonicalizes denominator sign, and handles zero. It intentionally does not recompute a GCD. The only callers are code paths with those proofs; public constructors continue to normalize arbitrary input.

### Float64 conversion

`Fraction` already guarantees a positive denominator and coprime numerator/denominator. Passing copied values to `Rational(..., raw=True)` avoids Decimo's redundant constructor normalization while leaving Decimo's established exact `to_float()` rounding algorithm unchanged. The existing finite/overflow bit check is retained. The exact IEEE-754 differential suite and focused bitwise checks passed.

### Copy classification

- Removed as redundant: copying the current GCD divisor immediately before replacing it; ownership is transferred with a move after remainder calculation.
- Retained as required for immutability/ownership: constructor input copies, accessors' returned copies, result copies in `_from_reduced`, and independent copies passed into `Rational(raw=True)`.
- Not changed: BigInt arithmetic, comparison, and exponentiation APIs. No copy was removed from these paths without evidence that the backend would not mutate or alias operands.

## Validation

- Decimo backend smoke test: passed.
- Native Mojo tests: 9/9 passed, including new reduced-result ownership and canonical-zero regression coverage.
- CPython differential suite: 815 exact comparisons passed; 16 shared invalid/error cases passed. The suite continued to report the documented decimal-scale cap and two string-spelling differences.
- Focused pre/post profile: 64/64 exact workloads passed in both runs; seven samples per runtime/workload.
- Full benchmark: 161/161 matched before timing and after timing; seven samples per runtime/workload; exact input hashes match the original Phase 5 capture.
- Python syntax validation (`py_compile`) for benchmark runners and test runners: passed.
- Mojo diagnostics for the implementation and native tests: no errors or warnings.
- Mojo formatter: attempted, but unavailable in this environment (`mojo format` could not resolve the formatter executable). Ruff: unavailable. Pixi CLI and lockfile re-resolution: unavailable; the environment itself reports CPython 3.12.3, Mojo 1.2.0, and Decimo 0.16.0.

## Optimization assessment

| Change | Classification | Evidence |
|---|---|---|
| Move GCD divisor rather than copy | Measurably beneficial | 1.15× GCD improvement at 8,192 bits; no regression in exact tests |
| GCD-of-numerator with denominator GCD for add/sub | Measurably beneficial | 6.8× focused and up to 8.7× full-suite improvement at the largest size |
| Proven reduced-pair construction for multiply/divide/power | Measurably beneficial | 2.2–4.2× large arithmetic and up to ~731× focused power improvement |
| Raw Decimo Rational for Float64 conversion | Measurably beneficial | 275× focused and 176× full-suite improvement in the very-large category |
| Other BigInt/exponent algorithm changes | Not attempted | The measured dominant cost was repeated normalization; no evidence justified a broader rewrite |

## Remaining limitations and recommendation

Large-operand GCD and the underlying Decimo BigInt division/multiplication remain substantial costs. The targeted changes reduce avoidable Fraction-level work but do not make all large-operand operations faster than CPython. Very-large arithmetic remains workload-dependent, and all reported results are specific to this machine, compiler build, and fixed benchmark set. The format/lint/lock checks unavailable here should be rerun in a tool-complete environment.

**READY FOR PHASE 6**
