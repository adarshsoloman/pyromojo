# Security and complexity analysis — `mojo_re` v0.1.0 (Phase 1)

Regular expressions are widely exposed to untrusted input (logs, user text,
network payloads) and untrusted patterns (configuration, plugins). This
document defines a threat model, analyses known complexity hazards, and
proposes bounded resource behavior for the native Mojo engine. It is part of
the Phase 1 design; no production code exists yet. Limits and error categories
are summarized in [`API_SCOPE.md`](API_SCOPE.md); runtime architecture is in
[`ARCHITECTURE.md`](ARCHITECTURE.md).

## 1. Threat model

Assume:

- The **pattern** may be attacker-controlled or semi-trusted (e.g., loaded
  from configuration).
- The **input string** may be attacker-controlled and large.
- The **replacement string** may be attacker-controlled and may expand output
  size significantly.
- The host is a normal Linux x86-64 process without external time limits;
  callers may not enforce their own budgets.
- No Python runtime, FFI, shell commands, file I/O, or network access exists in
  the library; the attack surface is pattern compilation, matching, and
  result construction.

Non-goals for v0.1.0:

- Hard real-time guarantees or cross-process memory quotas (allocator-level
  memory is outside the library's control).
- Protecting against arbitrary memory unsafety in the compiler/runtime (the
  implementation avoids unsafe pointers and relies on Mojo safety checks).
- Sandboxing untrusted patterns by restricting language features (the syntax
  intentionally includes backreferences/lookaround within v0.1.0 scope).

## 2. Complexity hazards

### 2.1 Catastrophic backtracking / ReDoS

Backtracking engines explore alternatives in priority order. Patterns with
nested quantifiers or ambiguous alternation can require exponential steps on
crafted inputs, e.g., `(a+)+b`, `(a|a)*b`, `([a-z]+)*$`. CPython's `re` is a
backtracking engine with no built-in step budget; bounded live probe timings
for `(a+)+b` on `"a"*n + "c"` were:

| n | CPython result | wall time (subprocess) |
|---:|---|---:|
| 12 | no match | ≈0.0002 s |
| 16 | no match | ≈0.00213 s |
| 20 | no match | ≈0.03451 s |

Larger inputs were not run (would grow exponentially). A library used with
untrusted patterns/input should not inherit unbounded worst-case execution.

**Proposed mitigation:** a deterministic VM step budget
(`MAX_MATCH_STEPS = 100,000,000` per operation) counted for every instruction
(including backtracking/search attempts). Exceeding it raises
`Error("limit: match step budget exceeded")`. This changes behavior only for
pathological cases that would otherwise run unpredictably long; normal
patterns/inputs stay well within budget. The default is fixed in v0.1.0;
configurability is deferred (see Section 6).

### 2.2 Replacement/output amplification

`sub`/`subn` and `Match.expand` can expand each match into a much larger
replacement (e.g., replacing empty matches with a long string). Repeated
expansion can allocate more than the input size.

**Proposed mitigation:** checked arithmetic on every output append; logical
output size guard `MAX_OUTPUT_BYTES = 1,073,741,824` (1 GiB), raising
`Error("size: substitution output exceeds 1073741824 bytes")` before appending
past the budget. The guard is a logical byte estimate, not an allocator limit;
it bounds engine-visible output growth. `findall`/`split`/`finditer` also use
checked estimates for materialized results where practical; see Section 5.

### 2.3 Compilation resource exhaustion

Huge patterns, deeply nested groups, or enormous group counts can consume
memory/time during tokenization/parsing/compilation, or cause recursive
parsers to overflow the stack.

**Proposed mitigations (checked before growth/recursion):**

| Guard | Proposed value | Justification |
|---|---:|---|
| `MAX_PATTERN_CODEPOINTS` | 1,048,576 (1 Mi code points) | Far above typical patterns (CPython compiled 100,000 literal chars in probe); bounds tokenizer/AST/compiler work. Reject with `limit: pattern too long`. |
| `MAX_GROUPS` | 65,535 | CPython allows up to 1,073,741,823 but capture slots (`2*(groups+1)` Ints) and compile metadata grow with groups; 65,535 bounds capture state to ~1 MiB on 64-bit Int. Probe verified 1,000 groups compile in CPython; the cap is far above common use. Reject with `limit: too many groups`. |
| `MAX_NESTING_DEPTH` | 256 | Bounds parser recursion/stack use. CPython succeeded at depth 200 and raised `RecursionError` at 500 in probe. Our 256 cap is deterministic; patterns at depth 257–~400 accepted by CPython may be rejected (`limit:`). |
| Repeat bounds | `< 4,294,967,295` (`MAXREPEAT`) | Mirrors CPython's observed valid max 4,294,967,294 and overflow at 4,294,967,295; prevents giant repeat counters/compile expansion. |
| Compiled instruction/class guard | checked against 1 GiB logical budget | Checked arithmetic before growth; no overflow. |

### 2.4 Large input decoding and result memory

The proposed engine decodes input `String` into owned codepoint and byte-offset
lists (~12–16 logical bytes/codepoint estimate) and materializes captures/results.

**Proposed mitigation:** checked estimate before/while decoding:
`codepoints_len * (16) + overhead <= MAX_OUTPUT_BYTES`, else
`size: decoded input working memory exceeds 1073741824 bytes`. At ~16
bytes/codepoint this permits roughly 67 million codepoints (well above typical
inputs); the exact structural overhead is documented as an estimate, not exact
allocator bytes. `finditer`/`findall`/`split`/`sub` accumulate result-size
budgets and raise `size:` before exceeding the same 1 GiB logical guard where
estimable. Caller-supplied `String` storage itself is outside the guard.

### 2.5 Backreferences, lookaround, conditionals, atomic/possessive

- Backreferences and lookaround can increase worst-case complexity; they are
  included in v0.1.0 core scope because they are high-value Python features.
  They execute in the same bounded VM and count toward `MAX_MATCH_STEPS`, so
  the step budget bounds them too.
- Conditional/atomic/possessive constructs are deferred in v0.1.0; their
  absence reduces VM cut/condition semantics surface. Deferred constructs are
  rejected deterministically rather than reinterpreted.
- Lookbehind is restricted to fixed width, preventing unbounded reverse search
  and matching CPython's restriction.

### 2.6 Infinite loops / empty matches

Empty matches (e.g., `""`, `a*`, `(a?)*`) can loop forever if iteration
does not advance. The engine must implement:

- quantifier empty-progress termination (observed `(a?)*` behavior);
- CPython's must-advance rule in `finditer`/`findall`/`split`/`sub`
  (after an empty match, retry same position for non-empty; otherwise advance
  one code point);
- explicit `pos`/`endpos` bounds and checked loop conditions.

These are correctness and availability requirements; tests include empty
patterns/inputs and nested empty-body repeats.

## 3. Input validation and invalid UTF-8

- Public inputs are Mojo `String` values. Mojo `String` is valid UTF-8 by
  construction in public APIs; invalid UTF-8 cannot be supplied through the
  documented API. Bytes patterns are deferred, so no separate byte-encoding
  validation path exists in v0.1.0.
- Pattern escapes producing codepoints must be validated: `\xHH` 2 hex digits,
  `\uHHHH` 4, `\UHHHHHHHH` 8, value ≤ 0x10FFFF, excluding UTF-16 surrogate
  range; invalid ranges produce `parse:` errors.
- Replacement/group text output is constructed from validated codepoints/bytes
  (`String(from_utf8=...)` after building validated UTF-8 bytes); no unchecked
  conversion of arbitrary integers is planned. If `Codepoint(unsafe_unchecked_codepoint=...)`
  is ever used, range/surrogate validation must precede it (prefer byte
  construction).
- Surrogate code points cannot be represented in Mojo `String`; Python `str`
  can contain lone surrogates, so those inputs are outside the native API
  domain and documented.

## 4. Memory safety and failure isolation

- No unsafe pointer operations, FFI, Python runtime, or external regex library
  dependencies are planned.
- All integer arithmetic used for sizes/counts/indices uses checked helpers or
  explicit range checks; narrowing/indices are validated before use. Mojo
  1.2.0 `List` indexing is bounds-checked; explicit checks remain for
  arithmetic-derived indices.
- Error paths raise Mojo `Error` before returning partially constructed public
  results; `Pattern`/`Match` constructors either complete or error. No partial
  results or borrowed views escape.
- No global mutable state/cache exists; `Pattern`/`Match` are owned values;
  concurrency does not share mutable matching state. (Thread-level guarantees
  are not claimed beyond read-only reuse of `Pattern` with local VM state.)

## 5. Test/harness security (Phase 2/3 considerations)

- The private test CLI (if added in Phase 2/3) should use binary-safe framing
  with explicit input/output lengths rather than delimiter-based framing for
  arbitrary text; errors should be serialized deterministically; empty input
  vs missing options must be distinguishable.
- Differential harness subprocesses must use timeouts and strict exit-code/
  stderr handling; avoid unbounded catastrophic cases. Golden/differential
  campaigns must set explicit case limits and not hide failures.
- Avoid testing the 1 GiB guard by allocating real 1 GiB buffers; use
  arithmetic boundary tests and small configurable test limits/estimates as
  done for previous ports.
- No temporary files or environment-specific paths should be exposed in
  committed results; probe artifacts are lightweight and deterministic.

## 6. Compatibility impact of limits (explicit)

CPython 3.12.3 has no step budget and accepts some inputs outside our limits.
The following deviations are intentional and documented:

- Patterns longer than 1,048,576 codepoints: rejected (`limit:`).
- Patterns with more than 65,535 capturing groups: rejected (`limit:`).
- Patterns nested deeper than 256: rejected (`limit:`); CPython may accept
  depths above 256 until its recursion limit (~500 observed).
- Pathological backtracking exceeding 100,000,000 VM steps: rejected
  (`limit: match step budget exceeded`) instead of running unbounded; CPython
  would continue running.
- Replacement output/decoded working memory above the 1 GiB logical budget:
  rejected (`size:`), before unbounded growth.
- Repeat bounds ≥ 4,294,967,295: rejected deterministically (CPython raises
  `OverflowError`).
- Deferred syntax (`\N`, atomic/possessive/conditional) and unsupported flags:
  rejected (`value:`), not silently interpreted as another construct.

These limits are justified by bounded-resource/availability requirements; they
do not change behavior for normal supported inputs. Phase 3 differential
campaigns must exclude or explicitly classify limit cases and document any
observed differences in [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md).

## 7. Residual risks and future work

- Within the step budget, a pathological pattern can still consume
  substantial CPU (up to 100M VM steps). The budget is deterministic but not a
  wall-clock timeout; callers needing tighter bounds need configurability or
  process-level limits (future work).
- A future prioritized NFA/DFA fast path for regular subsets could avoid
  exponential behavior for patterns without backrefs/lookaround, but it is
  deferred until correctness and benchmarks justify it; two engines would need
  differential parity proofs.
- Unicode tables are generated from CPython 3.12.3/Unicode data; table
  provenance/licensing notice must be recorded in the release phase.
- Future configurable per-call budgets (`max_steps`, pattern limits) are
  deferred; public constants document current fixed values.
- No claims are made about resistance to resource exhaustion via the allocator
  itself or inputs whose mere storage exceeds host memory before the library is
  called.
