# Difflib implementation notes

Verified toolchain: **Mojo 1.2.0 (`2016d0cd`)**, invoked from the cached Pixi
environment. The system `mojo` is 1.0.0 and was not used for implementation
evidence. Behavioral reference and differential oracle: **CPython 3.12.3**.

These notes describe how the native port is built and why. The user-facing API,
compatibility matrix, and measured boundaries live in `README.md`; this file
does not repeat them.

## Module architecture

```text
model.mojo            Match, Opcode (validated value records)
        ^
sequence_matcher.mojo SequenceMatcher: input ownership, index, caching, ratios
        ^
text_diff.mojo        unified_diff / context_diff (eager line lists)
close_matches.mojo    get_close_matches (String ranking)
```

`__init__.mojo` re-exports only `Match`, `Opcode`, `SequenceMatcher`, `no_junk`,
`get_close_matches`, `unified_diff`, and `context_diff`. The `_PositionIndex`,
`_CountIndex`, `_ScoredMatch`, `_format_range_*`, and `_has_*_side` helpers are
module-private by naming convention and are not re-exported.

## Matching-block algorithm

The core follows CPython's Ratcliff/Obershelp-style contiguous-match heuristic,
not a Myers minimal-edit diff.

- **Second-sequence index.** `_rebuild_b_index` mirrors CPython's `_chain_b`: it
  counts every `b` value, classifies junk and (for `len(b) >= 200`) popular
  values, then inserts the positions of the remaining values into `b2j` in
  ascending index order.
- **Longest-match dynamic program.** `find_longest_match` scans each `a` position
  and the candidate `b` positions from `b2j`. `j2len`/`new_j2len` track the
  longest common suffix ending at each `b` position, using
  `previous = j2len[j - 1]` and `size = previous + 1`. The strict `size >
  best_size` test combined with ascending `i`/`j` iteration yields CPython's
  earliest-`a`, then earliest-`b` tie-breaking.
- **Boundary extension.** After the DP pass, the match is extended left and right
  first over equal non-junk elements, then over equal junk elements, exactly as
  CPython does. Popular (non-junk) elements may be pulled in by the first pair of
  loops; junk elements by the second pair.
- **Partitioning.** `get_matching_blocks` uses an explicit work stack of
  `(alo, ahi, blo, bhi)` regions. Each region contributes its longest match and
  its two residual regions. Regions are disjoint, so the final set is
  independent of stack order.
- **Merge and sentinel.** Blocks are insertion-sorted by `(a, b, size)` and
  adjacent blocks are collapsed, then the `(len(a), len(b), 0)` sentinel is
  appended. `get_opcodes` walks the blocks and emits `replace`/`delete`/`insert`
  for gaps and `equal` for non-empty blocks.

`get_matching_blocks` and `get_opcodes` cache their results behind readiness
flags and always return copies, so callers cannot mutate matcher state. The
matching/search algorithms are unchanged from the Phase 2 implementation; Phase 4
added only the context-size clamp described below. Phase 3 and Phase 4
differential runs compared blocks, opcodes, grouped opcodes, ratios, and
`find_longest_match` results directly against CPython.

A very large `n` (context size) is clamped to `len(a) + len(b)` inside
`get_grouped_opcodes`. Any request at or above that bound is already "unlimited
context" in CPython, and clamping prevents overflow in the `n + n` and
`i1 + n` arithmetic for extreme `Int` values.

## Autojunk

Autojunk is computed only from `b`. When `autojunk` is true and
`len(b) >= 200`, a value is popular when its occurrence count is greater than
`len(b) // 100 + 1`. Junk values are never added to `bpopular`. Popular values
are excluded from `b2j` but remain in the full frequency count and may still be
absorbed by the extension loops, matching CPython.

## Ownership and copying

- `a` and `b` are borrowed parameters; the matcher copies them into its own
  `List` fields on construction and on every setter. The caller keeps ownership
  of its lists.
- Generic storage requires `T: Equatable & ImplicitlyCopyable & Deinitable`.
  Stored values are copied at insertion time and whenever a list accessor is
  returned.
- The `isjunk` predicate is moved into the matcher. Mojo lambdas capture
  referenced variables, so a stored predicate observes the captured state that
  exists when the second-sequence index is rebuilt. Captured values therefore
  must remain valid for the matcher's lifetime; this is documented in the
  README and covered by the native callback test.
- No generic `Dict` key is ever required. The implementation uses equality only,
  so it makes no hashing assumption beyond the documented generic contract.

## Cache invalidation

| Operation | Second-sequence data (`b2j`, `fullbcount`, `bjunk`, `bpopular`) | `matching_blocks` | `opcodes` |
|---|---|---|---|
| construct | built | cleared | cleared |
| `set_seq1` | retained (only `a` changed) | cleared | cleared |
| `set_seq2` | rebuilt | cleared | cleared |
| `set_seqs` | rebuilt | cleared | cleared |

`ratio()` reads the matching-block cache; `quick_ratio()` reads the frequency
cache (`fullbcount`), which is rebuilt only when `b` changes;
`real_quick_ratio()` uses lengths only. `get_grouped_opcodes` operates on the
copy returned by `get_opcodes`, so its context trimming never mutates the cached
opcode list. `set_seq1` intentionally does not rebuild `b`, which preserves
CPython's "build `b` once, vary `a`" usage pattern.

## Unicode representation

- Generic matching compares whatever `T: Equatable` values the caller supplies;
  for `List[String]`, equality is byte/code-point equality for valid UTF-8.
- `get_close_matches` converts each string to a `List[String]` of one-code-point
  values so the matcher can compare Unicode scalar sequences.
- Valid Unicode scalar values are supported, including supplementary planes and
  combining marks. Lone surrogate code points cannot be represented by Mojo
  `String`/`Codepoint`, so Python's lone-surrogate string behavior is out of
  scope.

## Compiler findings

- Generic `List[T]` ownership, copying, and methods compile with
  `T: Equatable & ImplicitlyCopyable & Deinitable`.
- A generic `Dict[T, List[Int]]` index does **not** pass the ownership checker:
  `Dict` lookup methods consume a key without requiring the key type to be
  destroyable, so `value in dict`, `dict.get(value)`, and `dict[value]` produce
  "abandoned without being explicitly destroyed" diagnostics even when `T` is
  constrained to `Deinitable`. The matcher uses insertion-ordered parallel
  `List[T]`/`List[List[Int]]` storage with linear equality lookup instead. The
  running match-length map uses the same linear-backed count index for
  uniformity; this is conservative. The Phase 5 benchmark report
  (`benchmarks/PERFORMANCE_REPORT.md`) measures the anchor/frequency index as
  the dominant cost on high-distinct inputs and the main source of the
  low-distinct/high-distinct performance split.
- Runtime captured closures work as inferred function arguments. A matcher can
  store a `def(T) -> Bool` operand and invoke it later; the closure observes
  captured state as expected. `no_junk[T]` is passed explicitly because a thin
  function is not implicitly convertible to the closure type.
- `Codepoint` cannot be used directly as a `Dict` key. String similarity uses
  one-code-point `String` values, which preserve valid Unicode scalar text.
- A source file outside the repository can be compiled with the cached
  environment by passing an absolute `-I` path and placing `-I` before the
  source path; `MODULAR_HOME` must point at `<env>/share/max`, not `<env>`.
- Mojo 1.2.0 rejects an **Int** captured-closure matcher when the matcher is
  moved into a helper function and then mutated (`get_matching_blocks` fails
  with a rebind/ownership diagnostic). The same pattern with `String` compiles,
  and the native test suite covers a local String callback. Differential
  callback validation therefore uses String elements.

## Compatibility notes

- CPython 3.12.3 `get_grouped_opcodes` mutates the cached opcode list while
  trimming leading/trailing equal groups. This implementation returns
  independent eager lists and does not reproduce that observable mutation.
- `unified_diff` and `context_diff` are eager native list APIs. Content lines are
  copied exactly, including missing final newlines; `lineterm` affects generated
  control/header lines only.
- `find_longest_match` uses `-1` instead of `None` for an omitted upper bound;
  invalid ranges raise Mojo `Error`.
- Errors are Mojo `Error` values with stable messages. Python exception classes
  and exact Python messages are not reproduced.
- `Differ`, `ndiff`, `restore`, `HtmlDiff`, and `diff_bytes` are deferred; no
  partial compatibility is claimed for them.

## Differential verification notes

- Exact oracle: `/usr/bin/python3.12` reports CPython **3.12.3**. The cached Pixi
  interpreter reports **3.12.16** and is used only to run pytest; the oracle
  runner executes in a separate 3.12.3 process.
- The differential harness uses two private CLIs. The main CLI handles no-junk
  matcher calls, text diffs, close matches, and setters. The callback CLI uses a
  String runtime predicate and returns blocks/opcodes/grouped/ratios in one
  response.
- CPython's `get_grouped_opcodes` can mutate its cached opcode list; the
  reference runner constructs a fresh matcher for grouped comparisons so the
  oracle does not accidentally compare this internal mutation against the native
  eager-list design.
- Phase 4 re-ran the native suites, the 43-vector drift check, the 9 pytest
  compatibility tests (620 seeded requests), and an additional uncommitted
  review sweep of 3,520 seeded differential cases with no mismatches.

## Environment limitation

Pixi CLI was unavailable in the working shell, so `pixi.toml` was not solved
locally. The copied lockfile comes from the Statistics workspace, whose manifest
requests the same Python 3.12.3, Mojo 1.2.0, and pytest set; the two lockfiles
are byte-identical. Native and differential tests were executed with the cached
Mojo 1.2.0 environment. Re-run `pixi install --manifest-path
libraries/difflib/pixi.toml` where Pixi is available before claiming a fresh
solve.
