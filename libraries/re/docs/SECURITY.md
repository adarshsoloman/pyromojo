# Security, resource limits, and safety — `mojo_re` v0.1.0

This document describes the security properties and residual limitations of
the native Mojo regex engine as implemented in Phase 2 and reviewed/hardened in
Phase 4. It does **not** claim ReDoS immunity or hard process-memory bounds.
The engine is a bounded backtracking virtual machine: it makes resource use
predictable and deterministic, but worst-case backtracking remains superlinear
until the execution budget stops it.

## 1. Threat model

The public API accepts caller-supplied pattern `String`s and input `String`s
and returns owned `Pattern`, `Match`, and result values. There is no file,
network, shell, Python, FFI, or system call access in the library. Risks
considered:

- pathological patterns causing excessive compile-time time/memory;
- catastrophic backtracking (ReDoS) consuming CPU;
- unbounded or overflowing size/index arithmetic;
- malformed AST/bytecode causing out-of-bounds access;
- invalid Unicode scalars or byte offsets during output construction;
- unbounded replacement/output growth;
- unbounded recursion or stack growth;
- ownership/lifetime errors (dangling references, aliasing).

## 2. Resource limits and enforcement

| Limit | Value | Enforcement point |
|---|---:|---|
| `MAX_PATTERN_CODEPOINTS` | 1,048,576 | `Tokenizer.__init__` and `parse_pattern` codepoint collection reject longer patterns with `limit: pattern too long`. |
| `MAX_GROUPS` | 65,535 | `Parser._open_group` rejects the 65,536th group with `limit: too many groups (limit 65535)`. |
| `MAX_NESTING_DEPTH` | 256 | `Parser.parse_sub` rejects depth > 256 with `limit: pattern nesting depth exceeds 256`; bounds parser and compiler recursion. |
| `MAX_MATCH_STEPS` | 100,000,000 | `MatchBudget.tick` on every VM instruction and failure; raises `limit: match step budget exceeded`. |
| `MAX_OUTPUT_BYTES` | 1,073,741,824 (1 GiB) | Checked output/working-memory arithmetic: `checked_output_add` in `append_output` (`sub`/`subn`/`Match.expand`) and `checked_working_add` in `DecodedText`; `checked_output_mul` is a checked helper covered by native tests. Raises `size: ...`. |
| Repeat bound | values must be `< MAX_REPEAT` (`4,294,967,295`) | Tokenizer decimal scanner detects overflow; parser raises `limit: repetition number too large`. |
| Lookbehind width | fixed width, `<= 100,000,000` | Compiler raises `parse: look-behind requires fixed-width pattern` or `limit: look-behind too wide`. |

Limits are centralized in `common.mojo` and are exported as public constants
(except `MAX_REPEAT`, which is internal `_sre.MAXREPEAT`-equivalent behavior).

## 3. Execution budget and ReDoS

The matching VM is a bounded backtracking bytecode machine. Backtracking can
still be exponential in the worst case for adversarial patterns; the budget
turns unbounded CPU consumption into a deterministic `limit:` error.

How the budget is applied:

- Each `Pattern.search`, `Pattern.match`, `Pattern.fullmatch` creates one
  `MatchBudget` for the operation.
- `Pattern.finditer`, `findall`, `split`, `sub`, and `subn` share a **single**
  budget across all matches/positions in that operation.
- `OP_ASSERT` subprograms receive the same mutable budget; lookahead and
  lookbehind cannot reset or bypass the step count.
- `MatchBudget.tick()` is charged at the start of every VM instruction and on
  failed-branch backtracks. Exhaustion immediately raises
  `limit: match step budget exceeded`.
- On exhaustion the operation stops and raises; it never falls back to an
  unbounded path and never silently returns "no match".

Important limitations:

- The budget bounds steps, not wall-clock time. 100,000,000 steps can still
  take noticeable CPU time depending on hardware and workload; the budget is
  not configurable through the public v0.1.0 API (tests use the internal
  `MatchBudget(limit)` seam). Applications processing untrusted input should
  bound input size, choose patterns carefully, and apply external timeouts if
  needed.
- The engine does **not** guarantee linear-time matching. It is not immune to
  catastrophic backtracking; it only bounds it. A pathological pattern still
  consumes up to the step budget and returns a deterministic limit error.
- Worst-case matching cost can be more than proportional to the step budget
  because each step may do small list operations, table binary searches, or
  backreference/class scans proportional to field/group length. Backreference
  comparison and class range matching are bounded by input/pattern size, not
  counted per codepoint in the budget.
- `finditer`/`findall`/`split`/`sub` with empty matches can produce O(n)
  matches over n input codepoints; both budget and result memory grow with n.

## 4. Memory behavior

Measured logical limits:

- `DecodedText` tracks working memory at 16 bytes per codepoint plus UTF-8
  byte offsets through `checked_working_add`; both accumulators are bounded by
  `MAX_OUTPUT_BYTES` (1 GiB). This bounds logical accounting, not actual
  allocator capacity.
- Replacement/output accumulation (`append_output`, `expand_into`) updates a
  checked output byte counter before each append, bounded by
  `MAX_OUTPUT_BYTES`. This guard covers `DecodedText` tracked working memory
  and `sub`/`subn`/`Match.expand` output only.
- Checked integer helpers reject negative values and overflow; width
  arithmetic uses capped addition/multiplication (`WIDTH_INFINITY`), and the
  compiler validates all jump/slot/table indices before execution.

Explicit non-guarantees:

- The 1 GiB guard bounds **tracked logical bytes**, not total process RSS,
  allocator overhead, `String`/`List` capacity growth, compiled pattern
  memory, or retained `Match`/`findall`/`finditer` result objects.
- Caller-owned input `String` size is not capped by `MAX_OUTPUT_BYTES` itself;
  very large inputs can be decoded until the working-memory guard trips (up to
  roughly 64 million codepoints at 16 tracked bytes per codepoint, and 1 GiB of
  byte offsets), and the lists themselves also occupy process memory.
- Pattern compilation memory scales with pattern length, group count, repeat
  count, class ranges, and emitted instructions. Limits bound these
  structural dimensions but do not impose a fixed byte budget on compiled
  programs; a maximum-length pattern can still allocate substantial memory.
- A `Match` owns copies of captured substrings (no input borrow);
  `_make_match` materializes the whole match plus all group texts, so nested
  capturing groups can copy overlapping spans and amplify memory (roughly
  captured groups × span size). Holding many matches can likewise use memory
  proportional to captured text. Eager `finditer` and `findall` return lists
  sized to the number of matches. `split` result pieces, `findall`/`finditer`
  result lists, and `Match` captured-text materialization are **not** covered
  by `MAX_OUTPUT_BYTES`.
- No attempt is made to count or cap internal temporary allocations inside
  table lookups, backtracking stacks, undo logs, or template parsing beyond
  the checked arithmetic and structural limits above.
- Callers should bound input size and retained results for untrusted data.
  There is no configurable lower budget in the public v0.1.0 API.

## 5. Parser, compiler, and VM safety

- **No unbounded recursion**: parser recursion depth is capped at
  `MAX_NESTING_DEPTH = 256`; compiler recursion follows the bounded AST
  depth; VM matching is iterative for concatenation, alternation, quantifiers,
  and backtracking. The only VM recursion is nested assertion subprograms,
  bounded by parser nesting depth. Repetition loops are iterative with an
  explicit empty-progress rule (`count > 0 and pos == last_start and count >=
  min_rep`) so zero-width bodies cannot loop forever.
- **Validated bytecode**: `Compiler._validate` checks jump targets, repeat
  indices and stop targets, assertion indices, class indices, capture slot
  bounds, and backreference indices before returning a `Program`. Phase 4
  extended it to validate capture-slot layout, repeat slot ranges/bounds,
  assertion direction/width, subprogram start/continuation, and assertion
  termination. The VM also bounds-checks instruction pointer, match region,
  class/repeat/assert indices, slot reads, capture spans, backreferences, and
  match spans at runtime, raising `match:` errors instead of performing
  out-of-bounds access. Malformed programs and metadata are covered by native
  tests.
- **Deterministic errors**: parser/compiler/runtime failures use the
  documented categories (`parse:`, `compile:`, `match:`, `limit:`,
  `replacement:`, `value:`, `size:`); unsupported/deferred syntax is rejected
  rather than misinterpreted as literals. No broad exception swallowing; no
  fallback that silently disables limits.
- **Ownership and lifetimes**: `Pattern` owns its program/metadata; `Match`
  owns spans and copied captured text; `DecodedText`/undo logs/stacks are
  operation-local; no borrowed input view escapes. Mojo's ownership checking
  is used throughout.
- **No unsafe memory access**: no unsafe pointers, no unmanaged memory, no
  CPython FFI, no Python runtime, and no third-party regex implementation.
  Unicode scalar validation precedes `codepoint` construction; non-Latin-1
  output is encoded to validated UTF-8 bytes and constructed with
  `String(from_utf8=Span(bytes))`. Tables are bounds-checked binary searches or
  linear scans over immutable `StaticTuple` data.
- **No global mutable state**: flags/limits/tables are `comptime` or immutable;
  there is no compiled-pattern cache (`purge` deferred), so concurrent
  operations do not share mutable engine state. `Pattern` methods borrow the
  compiled program; each operation allocates its own VM state.

## 6. Limitations and residual risks

| Risk | Status / mitigation |
|---|---|
| Catastrophic backtracking / ReDoS | Bounded by `MAX_MATCH_STEPS`; can still consume up to 100M steps of CPU and return `limit:` error. Not linear-time; not immune. |
| Huge pattern compilation memory/time | Bounded structurally by 1,048,576 pattern codepoints, 65,535 groups, depth 256, repeat bounds; no fixed compile-byte budget. Callers should cap pattern size. |
| Large input decoding | Guarded by 1 GiB tracked working/offset memory; actual process RSS can exceed tracked logical bytes; input size is caller responsibility. |
| Eager result accumulation | `finditer`/`findall`/`split`/`sub` allocate result objects proportional to matches/output. `MAX_OUTPUT_BYTES` guards only `DecodedText` tracked working memory and `sub`/`subn`/`Match.expand` output; `split` pieces, `findall`/`finditer` lists, and `Match` captured text (including nested-group amplification) are not covered. |
| Malformed internal `Program` metadata | Compiler validates repeat/assert metadata and slot layout; VM checks match region, slot reads, capture spans, and assertion direction/width at runtime (Phase 4 defense in depth; public API inputs cannot construct malformed programs). |
| Backreference/class comparison cost | Not per-codepoint budgeted; bounded by input/group/class size. |
| Lookbehind width | Must be fixed and <= 100,000,000; wider/variable forms rejected deterministically. |
| Unicode coverage gaps | Tables cover Unicode 15.0.0 predicates/simple folding and CPython extra cases; not full `casefold()`, no `\N{name}`, no locale modes. |
| Untrusted pattern quality | Syntax errors/deferred constructs are deterministic; deeply nested/backtracking patterns remain the caller's responsibility within limits. |

## 7. Security test coverage

Native tests (`libraries/re/tests/native/`):

- `test_security.mojo`: checked arithmetic and output/working guards; exact
  nesting/group boundaries; quantifier/flag boundaries; step-budget exhaustion
  including backtracking, search-position scanning, and assertions; malformed
  bytecode defense in depth.
- `test_parser.mojo`: deferred-syntax rejection (`\N`, atomic, possessive,
  conditional, unsupported flags), invalid escapes/ranges/group names/refs.
- `test_api.mojo`: replacement errors, invalid group access, flag validation,
  safe ownership/lifetime usage.
- `test_vm.mojo`: deterministic empty-match progression, bounded match checks,
  invalid span/position errors.

## 8. Phase 3 adversarial validation results

Executed 2026-12-27 with pinned Mojo 1.2.0 (`2016d0cd`) and CPython 3.12.3
oracle; no production security/limit code changes were required.

**Python adversarial suite (`tests/python/adversarial/test_adversarial.py`):**
57/57 cases passed (0 failed):

| Group | Cases | Passed | Coverage |
|---|---:|---:|---|
| Limits | 10 | 10 | Pattern length exact/over 1,048,576; groups exact/over 65,535; nesting exact/over 256; repeat bounds 4,294,967,294/4,295/overflow/min>max |
| Budget | 11 | 11 | Nested quantifiers, ambiguous alternation, repeated branches, empty quantifier, lookahead assertion, backreference-heavy, search-position scanning, zero limit; success/no-match distinguishability; zero-width loop progress |
| Output guard | 5 | 5 | Exact 1 GiB boundary arithmetic, multibyte over-limit, small output, negative accounting using checked append seam (no 1 GiB allocation) |
| Malformed inputs | 27 | 27 | Malformed classes/ranges/escapes/references/quantifiers/comments/flags, replacement templates, group access |
| Long input | 2 | 2 | 5,000-character search with span check; 10,000-character no-match |
| Nested assertions | 2 | 2 | 100-deep nested lookahead compile and search |

Budget exhaustion tests use the private CLI's internal small-budget seam; all
designed pathological cases terminate with deterministic
`limit: match step budget exceeded`, while budget-exhaustion errors are
distinguished from ordinary status-0 `{"matched":false}` results. Output
accounting uses the checked append seam without allocating a 1 GiB buffer.
Native security tests (`tests/native/test_security.mojo`, 5 tests) continue to
cover checked arithmetic, exact limit boundaries, malformed bytecode
(instruction pointer, split fallback, unknown opcode, class/repeat/assert/slot/
backreference indices), and shared budget enforcement including assertions.

**Unicode table integrity (Phase 3):** generator run twice deterministically;
71,306 bytes / 10 tables byte-for-byte identical to checked-in
`unicode_tables.mojo`; metadata confirmed Unicode 15.0.0 and CPython 3.12.3.

**Unicode compatibility:** 611 golden cases and 19,232 live differential
matrix operations (2,709 boundary codepoints, all 1,433 lower pairs and 56
extra pairs) passed; see [`PHASE_3_COMPATIBILITY_REPORT.md`](PHASE_3_COMPATIBILITY_REPORT.md).

These results validate deterministic enforcement of the documented limits.
They do not change the residual risks in Sections 3–6: the engine remains a
bounded backtracking engine, is **not ReDoS-immune**, the step budget is not
publicly configurable in v0.1.0, and the 1 GiB guards bound tracked logical
bytes rather than total process RSS.

Detailed results: [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md) and
[`../tests/reports/phase3_results.json`](../tests/reports/phase3_results.json).

## 9. Phase 4 review results

Phase 4 found no Critical/High security issue in the public API and made two
defense-in-depth hardening changes (findings CR-002 and CR-003):

- Compiler validation and VM runtime guards now cover malformed internal
  `Program` metadata (repeat/assertion slots and bounds, assertion direction
  and width, match-region entry, capture-span bounds, group/last-slot layout).
  Public API inputs cannot construct malformed `Program` values, so this is
  defense in depth; native regression tests in `test_compiler.mojo` and
  `test_security.mojo` cover each new guard.
- `parse_pattern` enforces `MAX_PATTERN_CODEPOINTS` while collecting pattern
  codepoints instead of constructing a full over-limit list first. The
  `Tokenizer` limit remains defense in depth.

A public lookup defect (`Match.group_named("")`) was fixed (CR-001); oracle
tooling gained pinned-Python guards (CR-004). Documentation corrections
(CR-005–CR-007) make the output/result-memory boundaries and error-category
mapping explicit. The residual risks and non-guarantees in Sections 3–6 remain
unchanged; no ReDoS immunity or process-RSS bound is claimed.

See [`CODE_REVIEW.md`](CODE_REVIEW.md) and
[`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md) for the complete review record.
