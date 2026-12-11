# Fractions v0.1.0 — Native Mojo Exact Rational Arithmetic Library

**Release status:** Approved for publication.

PyroMojo Fractions v0.1.0 is the initial native Mojo implementation of exact rational arithmetic, using Decimo 0.16.0's arbitrary-precision `BigInt` backend.

## Included

- Canonically normalized `Fraction` values with positive, nonzero denominators, coprime numerator/denominator, and unique zero representation `0/1`.
- Exact addition, subtraction, multiplication, true division, floor division, modulo, `divmod`, integer powers, unary operations, and rational comparisons.
- Integer, numerator/denominator, rational-string, exact decimal/scientific-string, and explicit finite-Float64 construction.
- Independent numerator/denominator accessors, `as_integer_ratio()`, `is_integer()`, text/debug representations, Float64 conversion, truncating integer conversion, floor, ceiling, ties-to-even `round()`, and continued-fraction `limit_denominator()`.
- Native Mojo invariant/operation tests and a deterministic CPython 3.12.3 differential harness.
- Reproducible Phase 5 benchmark artifacts and Phase 5.1 before/after optimization report.

## Validation

The Phase 6 release-preparation run on 2026-12-11 passed:

- Decimo backend smoke test and native Mojo tests: 9 Fraction tests passed.
- CPython 3.12.3 differential suite: 815 exact comparisons and 16 invalid/error cases passed.
- Full benchmark correctness: 161/161 workloads before and after timing; seven samples per runtime/workload.
- Focused after-profile correctness: 64/64 component workloads; seven samples per runtime/workload. The preserved Phase 5.1 before/after profiles each contain 64 validated workloads.
- Python syntax, JSON/TOML integrity, Ruff lint, and Ruff format checks passed for the release scope.

See `benchmarks/PERFORMANCE.md`, `benchmarks/phase5_1_after.md`, `benchmarks/OPTIMIZATION_REPORT.md`, and `benchmarks/phase6_validation_run.md` for methods, environment, raw data, and workload-specific analysis. Performance results are not universal speedup claims.

## Known limitations

This release does not claim full CPython `fractions.Fraction` compatibility. In particular:

- Decimal exponents and effective powers-of-ten scales are capped at magnitude 10,000.
- Rational strings with signed denominators (including strings with both components signed) are accepted here but rejected by CPython 3.12.3.
- CPython exception classes/messages, the `numbers.Rational` protocol, arbitrary numeric constructor dispatch, all CPython string spellings, and `round(ndigits)` are not supported guarantees.
- Exponents use an `Int64` interface.
- Very-large-operand performance remains constrained by GCD and Decimo BigInt division costs; benchmark figures are specific to the recorded machine and workloads.

## Install and test

From the repository root, install and run the isolated workspace:

```sh
pixi install --manifest-path libraries/fractions/pixi.toml
pixi run --manifest-path libraries/fractions/pixi.toml test
```

The manifest pins CPython 3.12.3 for the oracle, Mojo 1.2.0, and Decimo 0.16.0. The Pixi lockfile contains Linux x86-64, Linux ARM64, and macOS ARM64 resolutions; execution was verified on Linux x86-64 only.

The repository's project code is licensed under Apache-2.0. Decimo's installed conda package metadata and the pinned lock record identify its license as Apache-2.0. CPython is used as a behavioral reference only; no CPython implementation source is vendored. See `../../THIRD_PARTY_NOTICES.md`.
