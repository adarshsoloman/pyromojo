# Difflib (Mojo port)

## Release status

- **Version:** v0.1.0
- **Status:** `difflib-v0.1.0` source release; no package artifact is provided.
- **Target:** Mojo 1.2.0 (`2016d0cd`)
- **Reference:** CPython 3.12.3 `difflib`

This is a native Mojo library inspired by Python's `difflib`. It implements the `SequenceMatcher` matching-block model and a practical subset of text-diff helpers. It is not a complete drop-in replacement for Python's dynamic sequence protocol, generators, or exception classes.

## Implemented API

| API | Behavior |
|---|---|
| `Match(a, b, size)` | Value record for a contiguous equal region. |
| `Opcode(tag, i1, i2, j1, j2)` | Value record for `equal`, `replace`, `delete`, or `insert`; validates range shape. |
| `SequenceMatcher(isjunk, a, b, autojunk=True)` | Owns copies of two homogeneous `List[T]` sequences and preprocesses `b` for matching. |
| `find_longest_match(alo=0, ahi=-1, blo=0, bhi=-1)` | Finds the longest contiguous match with CPython's earliest-`a`, then earliest-`b` tie-breaking. `-1` means the sequence end. |
| `get_matching_blocks()` | Returns ordered, merged blocks and the terminal `(len(a), len(b), 0)` sentinel. |
| `get_opcodes()` | Returns operations covering both sequences in order. |
| `get_grouped_opcodes(n=3)` | Returns eager groups with up to `n` equal items of context. Negative `n` raises. |
| `ratio()` | Exact `2*M/(len(a)+len(b))`; empty/empty is `1.0`. |
| `quick_ratio()` | Multiset-intersection upper bound preserving duplicate counts. |
| `real_quick_ratio()` | Length-only upper bound; empty/empty is `1.0`. |
| `get_close_matches(word, possibilities, n=3, cutoff=0.6)` | Ranked string candidates using the quick bounds before exact ratios. |
| `unified_diff(a, b, fromfile, tofile, fromfiledate, tofiledate, n=3, lineterm="\n")` | Eager UTF-8 line-list unified diff. |
| `context_diff(...)` | Eager UTF-8 line-list context diff. |

`set_seq1`, `set_seq2`, and `set_seqs` replace matcher inputs and invalidate match-derived caches. Inputs are copied into matcher-owned storage. Accessors return owned lists.

## Compatibility matrix

The matrix records measured evidence from the Phase 3 differential campaign, not assumptions. The oracle is CPython 3.12.3 at `/usr/bin/python3.12`.

| API | CPython parity | Known deviation | Test coverage |
|---|---|---|---|
| `Match`, `Opcode` | Exact structural values and tags | Zero-length `equal` is representable for grouped output; Python uses plain tuples | Native tests; 43 golden vectors |
| `SequenceMatcher` construction/state | Exact matching results for copied owned sequences | Python stores references and accepts arbitrary dynamic sequences; Mojo copies typed `List[T]` | Golden setters; 240 seeded core cases; native tests |
| `find_longest_match` | Exact valid-range results and tie-breaking | `-1` instead of `None` for omitted upper bounds; invalid ranges raise Mojo `Error` | Golden bounds; 240 random core cases |
| `get_matching_blocks` | Exact ordered blocks, merged adjacency, sentinel | Returns an independent list copy | Golden/random blocks; native invariants |
| `get_opcodes` | Exact tags and ranges | Does not reproduce CPython's cached-list mutation | Golden/random opcodes; native tests |
| `get_grouped_opcodes` | Exact normal API output for tested contexts | Eager list-of-lists; negative `n` raises; CPython cache mutation not reproduced | Golden n=0/1 and random n∈{0,1,3,8} |
| `ratio`, `quick_ratio`, `real_quick_ratio` | Exact Float64 equality in all executed cases | Values are computed eagerly; no Python float subclass behavior | Golden ratios; 240 + 40 random cases |
| Autojunk | Exact `len(b) >= 200` and `count > len(b)//100 + 1` behavior | None observed in tested cases | Golden 199/200/limit/over/disabled; 40 large random cases |
| Runtime `isjunk` | String callbacks match CPython blocks, opcodes, grouped opcodes, and ratios | Int captured-closure matchers hit a Mojo 1.2.0 ownership-checker limitation across helper boundaries; String callbacks are validated | 3 golden callbacks; 80 seeded callback cases |
| `get_close_matches` | Exact String filtering/ranking/tie behavior in tested cases | String candidates only; native `Error` messages | 5 golden; 80 seeded cases |
| `unified_diff` | Exact lines for tested empty, replacement, insertion, deletion, multi-hunk, CRLF, missing-newline, custom metadata, and `lineterm` cases | Eager list, not a generator; negative `n` raises | 9 golden; 180 random unified/context requests |
| `context_diff` | Exact lines for tested families | Eager list; same `n` policy | 4 golden; 180 random unified/context requests |
| Unicode text | Matching uses Unicode code points; supplementary and combining text tested | Lone surrogate code points are not representable in Mojo strings | Unicode golden and random close/callback cases |
| Error behavior | Native contract is enforced | Mojo `Error`/messages are not Python exception classes/messages | Native tests; differential error-contract test |
| `Differ`, `ndiff`, `restore`, `HtmlDiff`, `diff_bytes` | Not implemented | Deferred; no compatibility claim | Not covered |

## Differential validation

Phase 3 compares the native library against exact CPython 3.12.3 through a private framed batch CLI. The Python oracle never imports or calls the Mojo implementation.

The committed campaign contains:

- **43 golden vectors** in `tests/vectors/golden_cases.json`, generated by `/usr/bin/python3.12` and drift-checked on every test task.
- **620 seeded randomized requests**: 240 core matcher, 40 large-autojunk, 180 text-diff, 80 close-match, and 80 String-callback cases.
- **5 native error-contract cases** for invalid close-match arguments, negative context, and invalid ranges.
- **9 pytest tests**, all passing in the Phase 4 re-run.

Seeds are fixed in `tests/python_compat/test_differential.py` (`20261215`–`20261219`) and golden generation uses `20261214`. Failures print category, label, seed, case index, inputs, configuration, expected CPython value, and actual Mojo value. The Phase 4 review re-ran the native suite, this drift check, and the 9 pytest tests; all passed.

## Example

The library is a source package; no package artifact is produced. Compile
against its package root by adding `-I libraries/difflib/mojo` (or an equivalent
absolute path) to `mojo build`/`mojo run`, then import from `mojo_difflib`.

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

To supply a runtime junk predicate, pass a Mojo lambda or callable as the first constructor argument:

```mojo
var blank = String("")
var matcher = SequenceMatcher(
    lambda (line: String) -> Bool: line == blank, a, b
)
```

The callback is stored and invoked by the matcher. Use `no_junk[T]` when nothing should be ignored. A callback is a native Mojo function value; Python callables and Python protocol callbacks are not accepted.

A lambda that references local variables captures their state, and the matcher reads that state whenever it builds or rebuilds the second-sequence index (construction, `set_seq2`, `set_seqs`). Mutating a captured variable is therefore observed on the next rebuild; keep captured values valid for as long as the matcher is used. The native callback test exercises this mutation behavior.

## Types, matching, and compatibility boundaries

- Supported sequences are homogeneous Mojo `List[T]` values where `T: Equatable & ImplicitlyCopyable & Deinitable`.
- The generic internal keyed lookups (the `b` anchor index, the running match-length map, and the frequency map) use insertion-ordered lists with linear equality lookup rather than `Dict[T, ...]`. Mojo 1.2.0's `Dict` consumes lookup keys in a way that prevents a generic keyed matcher from passing the ownership checker. This is a correctness-first implementation choice. Benchmarking (`benchmarks/PERFORMANCE_REPORT.md`) shows that the number of distinct values dominates this cost: the native implementation is faster on low-distinct inputs and slower on high-distinct inputs. Optimization is deferred pending profiling.
- CPython's `isjunk` and autojunk semantics are implemented: junk applies to `b` anchors, popularity applies only to `b`, at `len(b) >= 200`, when a value's count exceeds `len(b)//100 + 1`.
- `find_longest_match` uses `-1`, not `None`, for omitted upper bounds. Invalid ranges raise Mojo `Error`.
- `get_opcodes` does not reproduce the CPython implementation detail where `get_grouped_opcodes` mutates the cached opcode list while trimming context. Mojo returns independent eager lists.
- `get_grouped_opcodes`, `unified_diff`, and `context_diff` are eager `List` APIs, not Python generators. Unified/context content lines are preserved exactly, including missing final newlines; `lineterm` affects generated control/header lines only.
- Character-level `get_close_matches` compares Unicode code points. Valid Unicode scalar text is supported; lone-surrogate code points cannot be represented by Mojo `String`/`Codepoint` and are not supported.
- Errors use Mojo `Error` with stable messages. Python `ValueError`, exception classes, and exact messages are not promised.
- This is not a port of `Differ`, `ndiff`, `restore`, `HtmlDiff`, or `diff_bytes`.

## Deferred functionality

- `Differ`, `ndiff`, and `restore` (intraline formatting and reversible delta grammar).
- `HtmlDiff` (HTML output, escaping rules, and a larger security surface).
- `diff_bytes` (arbitrary-byte/surrogateescape round trips).
- Python generator laziness, arbitrary Python iterables, dynamic mixed-type sequences, named-tuple protocol behavior, and Python exception-class parity.

## Performance

v0.1.0 accepts a measured performance limitation rather than an unvalidated
optimization. On the Phase 5 matrix (81 deterministic workloads), the native
implementation is substantially faster when the number of distinct values in
`b` is small — for example `ratio` 19–48×, `get_close_matches` 4.4–6.5×, and
near-identical or repetitive matcher operations 14–48× — and substantially
slower when it is large — for example 10,000-element all-distinct construction
0.03×, `find_longest_match` 0.05×, and matching blocks 0.09×. The controlling
factor is the documented linear keyed index; the high-entropy path grows
roughly quadratically while CPython's dictionary index stays near-linear.

These figures are scoped to the recorded host, toolchains, and workloads; they
are not universal speedup claims and do not imply superiority on all inputs.
Methodology, environment, per-workload tables, scaling analysis, and memory
measurements: [`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md).

## Development and tests

From the repository root, the native suite is built against the local Mojo package:

```bash
mojo build libraries/difflib/tests/mojo/test_sequence_matcher.mojo \
  -I libraries/difflib/mojo -o /tmp/difflib_test_sequence_matcher
/tmp/difflib_test_sequence_matcher

mojo build libraries/difflib/tests/mojo/test_text_diff.mojo \
  -I libraries/difflib/mojo -o /tmp/difflib_test_text_diff
/tmp/difflib_test_text_diff

mojo build libraries/difflib/tests/mojo/test_close_matches.mojo \
  -I libraries/difflib/mojo -o /tmp/difflib_test_close_matches
/tmp/difflib_test_close_matches
```

The Pixi workspace follows the repository's library-local pattern:

```bash
pixi install --manifest-path libraries/difflib/pixi.toml
pixi run --manifest-path libraries/difflib/pixi.toml test
```

The test task builds both private differential CLIs, runs the native suite, runs the exact-oracle pytest differential suite, and checks golden-vector drift. The oracle must be CPython 3.12.3; set `PYROMOJO_DIFFLIB_ORACLE` if it is not `/usr/bin/python3.12`:

```bash
/usr/bin/python3.12 libraries/difflib/tests/vectors/generate_vectors.py --check
```

The committed native suite contains 19 tests across SequenceMatcher, text
formatting, and close matches. The committed Python compatibility suite adds
9 compatibility tests (8 differential + 1 environment check) over 43 golden
vectors, 620 seeded randomized requests, and 5 native error-contract cases, all
executed against exact CPython 3.12.3.

`pixi.lock` was copied from the Statistics workspace because both manifests request the same Python 3.12.3, Mojo 1.2.0, and pytest dependency set. Pixi was unavailable in the development shell used for this phase, so the lock was not newly solver-validated. Re-run `pixi install --manifest-path libraries/difflib/pixi.toml` where Pixi is available.

Performance benchmarks and their measured analysis are in `benchmarks/PERFORMANCE_REPORT.md`. The suite is reproducible with `python libraries/difflib/benchmarks/scripts/run_benchmarks.py --runs 3` and requires Mojo 1.2.0 plus exact CPython 3.12.3; it validates every workload against the oracle before timing.

## Reference and licensing

CPython 3.12.3's standard-library `difflib` (PSF-2.0) is used as a behavioral reference. No CPython source is vendored. The implementation is native Mojo; the `SequenceMatcher` algorithm and formatting rules are independently implemented from the reference behavior and documentation.
