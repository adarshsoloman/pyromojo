# Security, resource limits, and safety — `mojo_re` v0.1.0

This document describes the security properties and residual limitations of
the native Mojo regex engine as implemented in Phase 2. It does **not** claim
ReDoS immunity or hard process-memory bounds. The engine is a bounded
backtracking virtual machine: it makes resource use predictable and
deterministic, but worst-case backtracking remains superlinear until the
execution budget stops it.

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
| `MAX_PATTERN_CODEPOINTS` | 1,048,576 | `Tokenizer.__init__` rejects longer pattern codepoint lists with `limit: pattern too long`. |
| `MAX_GROUPS` | 65,535 | `Parser._open_group` rejects the 65,536th group with `limit: too many groups (limit 65535)`. |
| `MAX_NESTING_DEPTH` | 256 | `Parser.parse_sub` rejects depth > 256 with `limit: pattern nesting depth exceeds 256`; bounds parser and compiler recursion. |
| `MAX_MATCH_STEPS` | 100,000,000 | `MatchBudget.tick` on every VM instruction and failure; raises `limit: match step budget exceeded`. |
| `MAX_OUTPUT_BYTES` | 1,073,741,824 (1 GiB) | Checked output/working-memory arithmetic (`checked_output_add/mul`, `append_output`, `DecodedText` guards); raises `size: ...`. |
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
  `MAX_OUTPUT_BYTES`.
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
- A `Match` owns copies of captured substrings (no input borrow); holding many
  matches can use memory proportional to captured text. Eager `finditer` and
  `findall` return lists sized to the number of matches.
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
  bounds, and backreference indices before returning a `Program`. The VM also
  bounds-checks instruction pointer, class/repeat/assert indices, slots,
  backreferences, and match spans at runtime, raising `match:` errors instead
  of performing out-of-bounds access. Malformed programs are covered by native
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
| Eager result accumulation | `finditer`/`findall`/`split`/`sub` allocate result objects proportional to matches/output; output guard covers accumulated output bytes in `split`/`sub`/`replace` only via `append_output` for substitution; `findall`/`finditer` lists and matches are not covered by the output-byte guard. |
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

Phase 3 will add the full CPython 3.12.3 differential, golden-corpus,
randomized, metamorphic, and adversarial validation campaigns.
