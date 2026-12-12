# PyroMojo Difflib v0.1.0

**Release status:** Published.

PyroMojo Difflib v0.1.0 is the first native Mojo source release of this port. It
is released inside the PyroMojo monorepo; no standalone package or binary
artifact is provided. The annotated source tag is `difflib-v0.1.0`.

## Overview

The release implements CPython 3.12.3's `SequenceMatcher` matching-block model
and a practical subset of `difflib` around it: typed matcher operations, exact
ratio bounds, String close matching, and eager unified/context line diffs. It is
an independent native implementation, not a vendored copy of CPython code.

The public API is a typed Mojo API over homogeneous `List[T]` values
(`T: Equatable & ImplicitlyCopyable & Deinitable`) and `List[String]` lines. It
is not a drop-in replacement for Python's dynamic sequence protocol, lazy
generators, or exception classes.

## Features

- `Match(a, b, size)` and `Opcode(tag, i1, i2, j1, j2)` value records with range
  validation.
- `SequenceMatcher(isjunk, a, b, autojunk=True)` over owned copies of two typed
  sequences, with `set_seq1`, `set_seq2`, and `set_seqs`.
- `find_longest_match`, `get_matching_blocks` (including the terminal sentinel),
  `get_opcodes`, and eager `get_grouped_opcodes`.
- `ratio`, `quick_ratio`, and `real_quick_ratio` as `Float64`, including the
  empty/empty `1.0` case.
- CPython's autojunk threshold and runtime `isjunk` callbacks for verified
  forms.
- `get_close_matches` for String candidates, with CPython-compatible filtering,
  ranking, and tie ordering.
- Eager `unified_diff` and `context_diff` over `List[String]` lines, preserving
  content lines exactly (including missing final newlines).

Deferred and not advertised as implemented: `Differ`, `ndiff`, `restore`,
`HtmlDiff`, and `diff_bytes`.

## Compatibility

The behavioral reference is CPython 3.12.3. For the supported surface, Phase 3
and Phase 4 differential runs established exact equality for matching blocks,
opcodes, grouped opcodes, ratios (exact `Float64`), close-match results, and
unified/context lines, including autojunk, junk callbacks, setters, Unicode
scalar text, CRLF/missing-newline inputs, and invalid-argument contracts.

Known intentional differences:

- Diff and grouping APIs return eager lists, not Python generators.
- `find_longest_match` uses `-1`, not `None`, for an omitted upper bound.
- CPython's observable cached-opcode mutation in `get_grouped_opcodes` is not
  reproduced.
- Errors use Mojo `Error`; Python exception classes and exact messages are not
  guaranteed.
- `get_close_matches` supports String candidates only.
- The anchor/frequency index uses linear equality lookup; behavior is
  compatible, performance is not uniform.
- Lone Unicode surrogate code points are not representable and are unsupported.

## Validation

The release-preparation run validated:

- Native Mojo suite: **19 tests passed** (10 SequenceMatcher, 5 text diff, 4
  close matches).
- CPython 3.12.3 differential suite: **9 pytest tests passed**, covering **43
  golden vectors** (including setter and Unicode cases), **620 seeded randomized
  requests** (core matcher, autojunk, text diff, close matching, and String
  callbacks), and **5 native error-contract cases**.
- Golden-vector drift check against exact CPython 3.12.3: up to date.
- Benchmark correctness: **81/81 workloads** matched CPython exactly before
  timing; benchmark inputs are deterministic.
- Ruff lint, Ruff format check, and `git diff --check`: passed for the release
  scope.

Pixi was unavailable in the development shell. The library lockfile is copied
from the Statistics workspace (identical dependency set: Python 3.12.3, Mojo
1.2.0, pytest). No Pixi solve, install, or lockfile validation is claimed.

## Performance

Phase 5 measured 81 deterministic workloads with 3 independent runs × 7 samples
(21 samples per workload) on one host. The results are workload-scoped:

- Native is substantially faster on low-distinct inputs: `ratio` 19–48×, close
  matches 4.4–6.5×, grouped opcodes 13.6× median, find/blocks/opcodes/grouped/
  ratio reuse with a fixed `b` 46–48× (quick and real-quick reuse 3–5×), and
  near-identical/repetitive matcher operations 14–48×.
- Native is substantially slower on high-distinct inputs: 10,000-element
  all-distinct construction 0.03×, `find_longest_match` 0.05×, matching blocks
  0.09×. The high-entropy scaling series grows roughly 3.8–5.1× per doubling of
  input size (quadratic) versus CPython's near-linear growth.
- Process-level peak RSS for the full dataset was about 17.3 MiB (Mojo) versus
  39.4 MiB (CPython 3.12.3).

The cause is the documented linear keyed index, retained deliberately for
v0.1.0 rather than replaced with an unvalidated optimization. These numbers are
not universal speedup claims. See
[`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md) for
methodology, environment, per-workload tables, scaling, memory, and limitations.

## Known limitations

- Eager lists instead of Python generators.
- `-1` upper-bound sentinel instead of `None`.
- CPython's cached-opcode mutation behavior is not reproduced.
- Mojo `Error` semantics, not Python exception classes/messages.
- `get_close_matches` accepts String candidates only.
- Generic keyed lookup is linear; high-distinct inputs are quadratic and slower
  than CPython.
- Lone Unicode surrogate code points are unsupported.
- Runtime `isjunk` callbacks are native Mojo function values; captured state
  must remain valid while the matcher is used, and the documented Mojo 1.2.0
  ownership limits apply.
- `Differ`, `ndiff`, `restore`, `HtmlDiff`, and `diff_bytes` are deferred.

## Installation and usage

The library is a source package. From the repository root, compile against its
package root:

```bash
mojo build your_program.mojo -I libraries/difflib/mojo -o /tmp/your_program
```

Minimal example:

```mojo
from std.collections import List
from mojo_difflib import SequenceMatcher, no_junk, unified_diff

def main() raises:
    var a = List[String]()
    a.append("one\n")
    a.append("two\n")
    var b = List[String]()
    b.append("one\n")
    b.append("three\n")

    var matcher = SequenceMatcher(no_junk[String], a, b)
    print(matcher.get_opcodes())
    print(unified_diff(a, b, "old.txt", "new.txt"))
```

Run the native and differential suites:

```bash
python scripts/run_library_tests.py difflib
```

Or use the isolated workspace where Pixi is available:

```bash
pixi install --manifest-path libraries/difflib/pixi.toml
pixi run --manifest-path libraries/difflib/pixi.toml test
```

The differential checks require exact CPython 3.12.3 (set
`PYROMOJO_DIFFLIB_ORACLE` if it is not `/usr/bin/python3.12`).

## Licensing

The PyroMojo implementation is Apache-2.0. CPython 3.12.3's standard-library
`difflib` (PSF-2.0) is used only as a behavioral reference for tests and fixed
expected values; no CPython source is vendored. See
[`../../THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md).
