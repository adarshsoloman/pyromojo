# PyroMojo Fractions

A native Mojo implementation of exact rational arithmetic backed by Decimo's
arbitrary-precision `BigInt`. Version `0.1.0` targets Mojo 1.2.0 and is tested
against CPython 3.12.3 within the API documented here. This is **not** a claim
of full CPython `fractions.Fraction` compatibility.

## Status

- Mojo toolchain: `1.2.0`
- Decimo backend: `0.16.0` (pinned in `pixi.toml` and `pixi.lock`)
- Arithmetic uses a PyroMojo-owned `Fraction` representation. Decimo's `Rational`
  is used only for `Float64` conversion, not as the stored/public type.
- Project code is under the repository's Apache-2.0 license. Decimo 0.16.0 is
  declared Apache-2.0 by its installed package metadata; see the repository
  [third-party notices](../../THIRD_PARTY_NOTICES.md). The CPython standard
  library is a behavioral reference only; its source is not vendored.

## Install and test

From the repository root, install the library's isolated Pixi workspace and run
the native and CPython differential suites:

```sh
pixi install --manifest-path libraries/fractions/pixi.toml
pixi run --manifest-path libraries/fractions/pixi.toml test
```

The `test` task delegates to the shared root library runner, which runs the
Decimo backend smoke test, native Mojo tests, and
`tests/python_compat/run_differential.py`. The differential runner verifies
CPython 3.12.3 and Mojo 1.2.0, then checks exact ratios, booleans, Float64 bit
patterns, conversions, and deterministic generated operation sequences. The
root Pixi task `test-fractions` delegates to this isolated workspace so the
pinned Decimo dependency does not leak into the shared root environment.

## Representation and invariants

`Fraction` stores two Decimo `BigInt` values. Construction reduces them by a
local Euclidean GCD and canonicalizes the sign. Every instance has:

- A nonzero, positive denominator.
- Coprime numerator and denominator.
- `0/1` as the sole representation of zero.

The `numerator()`, `denominator()`, and `as_integer_ratio()` accessors return
independent `BigInt` copies. Constructors and the explicit copy initializer
also copy their inputs, avoiding shared mutable storage.

## Initial API

```mojo
from mojo_fractions import Fraction

var half = Fraction(1, 2)
var reduced = Fraction("6/8")
var decimal = Fraction("1.25e1")
var exact_float = Fraction.from_float(0.1)

var total = half + Fraction(1, 3)
var quotient = total / Fraction(2)
var q_and_r = Fraction(-7, 3).__divmod__(Fraction(2, 3))
```

Implemented constructors: zero, integer/`BigInt`, numerator-denominator, a
rational string (`"numerator/denominator"`), exact decimal/scientific decimal
strings, and explicit finite `Float64` conversion through `from_float`. The
string decimal path is exact and uses powers of ten. It rejects an explicit
scientific exponent or effective power-of-ten scale whose magnitude exceeds
10,000. `from_float` reconstructs the exact IEEE-754 binary ratio and rejects
infinities and NaNs. `to_float()` performs exact rational-to-IEEE-754 `Float64` rounding and rejects
overflow to infinity with a Mojo `Error`.

Implemented operations and methods:

- Exact rational `+`, `-`, `*`, and `/`; floor `//`; `%` and `divmod` with
  Python-compatible floor semantics. The remainder has the divisor's sign and
  satisfies `a == (a // b) * b + (a % b)`.
- Integer powers (including negative powers), unary `+`/`-`, and `abs`.
- Exact normalized equality and ordering, including comparisons to integer
  literals/`BigInt`; comparisons never convert to floating point.
- `numerator()`, `denominator()`, `as_integer_ratio()`, and `is_integer()`.
- `to_string()`, `__str__()`, `__repr__()`, and Mojo writer support.
- `to_float()`, `to_int()` (truncation toward zero), `floor()`, `ceil()`, and
  `round()` (nearest integer, ties to even).
- `limit_denominator(max_denominator)` using continued fractions; the bound
  must be at least 1.

## Deliberate limitations

This is a bounded initial API, not complete CPython behavior:

- No Python `numbers.Rational` protocol or constructor dispatch for arbitrary
  user-defined numeric types.
- No CPython exception-class or message compatibility; invalid operations raise
  Mojo `Error` values.
- `from_float` is explicit rather than an overloaded float constructor.
- Exponent arguments are `Int64`; exponents outside that range are not
  supported.
- Both explicit decimal exponents and effective powers-of-ten scales are limited
  to magnitude 10,000. CPython accepts larger exponents/scales; effective scale
  is the fractional digit count minus the explicit exponent. For example,
  `"1.0e-10000"` exceeds the effective-scale limit even though its explicit
  exponent is at the boundary.
- Mojo accepts rational strings with a signed denominator (for example,
  `"6/-8"`), while CPython 3.12.3 rejects those spellings. This also applies to
  strings with both components signed. Whitespace,
  underscores, and every other CPython-accepted string spelling are not
  promised even though the current probes found matching results for whitespace
  and underscore examples.
- No `round(ndigits)` overload or other compatibility conveniences beyond the
  documented methods above.
- `tests/python_compat/run_differential.py` uses fixed seed `0x5eed2026` and
  deterministic hand-written and generated cases. It is scoped to the API above.

- Performance results are workload- and machine-specific, not universal claims.
  See the [Phase 5 baseline](benchmarks/PERFORMANCE.md) and
  [Phase 5.1 optimization report](benchmarks/OPTIMIZATION_REPORT.md).

## Layout

```text
fractions/
├── mojo/mojo_fractions/       Fraction implementation
├── tests/mojo/                Native invariant and operation tests
├── tests/python_compat/       CPython 3.12.3 differential harness
├── benchmarks/                Baseline, profiles, and optimization report
├── RELEASE_NOTES.md           v0.1.0 release summary (unpublished)
├── pixi.toml                  Mojo 1.2.0 + Decimo 0.16.0 workspace
└── pixi.lock                  Resolved workspace dependencies
```
