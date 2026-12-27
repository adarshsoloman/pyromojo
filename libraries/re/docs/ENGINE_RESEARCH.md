# Regex engine architecture research

Phase 1 reconnaissance for PyroMojo `re` v0.1.0. This document compares
backtracking, Thompson NFA, DFA, and hybrid engines and recommends an
architecture grounded in the approved compatibility goal: matching observed
CPython 3.12.3 `re` behavior within the proposed v0.1.0 syntax scope, with
predictable resource behavior and maintainable native Mojo code.

## 1. What CPython 3.12.3 does (behavioral/static overview)

CPython 3.12.3's `re` is a layered implementation:

1. `re/__init__.py` wraps compiled patterns and caches them.
2. `re/_parser.py` tokenizes the pattern and recursively descends into an AST
   of `(opcode, argument)` tuples (`SubPattern`), tracking flags, groups,
   widths, and lookbehind context.
3. `re/_compiler.py` lowers that AST into a flat instruction list, selecting
   case-insensitive variants, optimizing character sets, and emitting an
   `INFO` block with a literal/charset prefix for search acceleration.
4. `_sre` (a C extension) executes the compiled bytecode as a **backtracking
   virtual machine**. Capture positions live in a mark array; quantifiers,
   alternation, lookaround assertions, backreferences, conditionals,
   atomic/possessive constructs, and anchors are specialized VM operations.
   Ambiguity is resolved by ordered backtracking (leftmost-first; greedy and
   lazy preference determined by opcode/priority).

Observed consequences that an architecture must reproduce for compatibility:

- Ordered alternation and greedy/lazy priority (including captures from the
  last iteration).
- Empty-body loop termination (`(a?)*` semantics) and zero-width iteration
  progression (`|a`, `x*|y`).
- Capture retention in positive lookaround, discard in negative lookaround,
  and `lastindex`/`lastgroup` closure order.
- Context-sensitive backreferences and lookbehind fixed-width validation.
- Unicode categories and case-insensitive mapping (simple lowercase plus
  CPython's 50 `_EXTRA_CASES` entries), ASCII vs Unicode flags.
- Anchors/boundaries with `pos`/`endpos` clamping and final-newline `$`.
- Repeat bounds, nesting, and error behaviors (probed in
  [`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)).

We do **not** copy CPython source. The implementation will use independently
written parser/compiler/VM modules and own bytecode/opcode definitions.

## 2. Candidate architectures

### A. Backtracking engine

A VM (or recursive matcher) that explores alternatives in priority order and
undoes state on failure. Captures are mark slots modified with an undo log or
saved on stack frames. Quantifiers and alternation push choice points; lookaround
runs a subprogram and restores/keeps captures per polarity; backreferences
compare captured text; conditionals inspect whether a capture slot is set.

- **Strengths:** natural match for CPython semantics, full feature set
  (backrefs, lookaround, conditionals, atomic/possessive), straightforward
  compiler from AST, captures and failure rollback are explicit.
- **Weaknesses:** worst-case exponential time/memory on crafted patterns
  (ReDoS/catastrophic backtracking), and a naive implementation can build
  large stacks or undo logs on controversial inputs.
- **Mitigation:** explicit instruction/backtracking step budget
  (`MAX_MATCH_STEPS`) raising a deterministic `limit:` error; compile limits;
  no recursion for VM execution (iterative stack); checked arithmetic.

### B. Thompson NFA / prioritized Pike VM

Compile the AST to an epsilon-NFA, simulate the active state set across input
positions (NFA subset simulation or prioritized Pike VM). Capturing groups are
tracked per thread (tagged/slot threads). Time is roughly O(n·m) with no
catastrophic backtracking for regular constructs.

- **Strengths:** predictable linear-ish time; no ReDoS on regular patterns;
  good memory behavior for automata; amenable to SIMD/literal prefilters later.
- **Weaknesses:** backreferences are not regular (requires backtracking or
  special extension); lookaround/conditionals/atomic/possessive either cannot
  be expressed directly or need auxiliary backtracking; CPython's leftmost-first
  capture priority and empty-loop edge semantics must be reproduced carefully.
  Implementing both NFA and backtracking paths increases complexity and creates
  a risk that two engines diverge on subtle inputs.

### C. DFA and hybrid engines

DFAs give fast matching for regular patterns but lose capture-group and
backreference information; full DFA compilation can explode in states; lazy
DFAs bound state memory at the cost of runtime determinization. Hybrid engines
select a DFA/NFA fast path for regular patterns and fall back to a backtracker
for captures/backrefs/lookaround/conditionals. The external `mojo-regex`
project's README describes exactly such a hybrid architecture; `EmberRegex`
describes a compile-time multi-engine ladder. These are useful design
references but not drop-in CPython 3.12.3 `str` compatibility targets.

### D. Constrained engine with a smaller syntax subset

Drop backreferences/lookaround/conditionals/atomic/possessive and use only a
Pike VM or DFA. This is simpler to make resource-safe but leaves a large
compatibility gap: named groups/backrefs/lookaround are high-value Python
features. It remains a fallback option if Phase 2 feasibility changes.

## 3. Comparison

| Criterion | Backtracking VM | Thompson NFA / Pike VM | Hybrid (NFA/DFA fast path + backtracker) |
|---|---|---|---|
| Basic literal/class matching | Natural | Natural | Natural |
| Alternation | Natural; ordered priority via backtracking | Yes (prioritized threads can preserve leftmost-first) | Yes (fast path must preserve priority) |
| Quantifiers (greedy/lazy) | Natural; captures tied to actual path | Yes with priority and empty-progress handling | Yes; two priority implementations must agree |
| Capture groups | Straightforward with mark slots + undo log | Yes with per-thread slots; more bookkeeping | Yes, but capture semantics across paths need care |
| Backreferences | Yes (context-sensitive) | No (not regular) | Only via backtracker fallback |
| Lookahead/lookbehind | Yes (subprogram assertion) | Difficult/auxiliary; lookbehind fixed width helps | Backtracker fallback |
| Conditionals/atomic/possessive | Yes (deferred in our v0.1.0 scope, but architecture supports them) | Not naturally regular | Backtracker fallback |
| Worst-case behavior | Exponential on crafted patterns; bounded by step budget | Polynomial; no catastrophic backtracking | Fast path bounded; fallback bounded by budget |
| Implementation complexity | Moderate (AST/compiler/VM) | Moderate–high (thread sets, priority, slots) | High (two engines, selection criteria, semantic parity) |
| Memory requirements | Capture slots + undo log + backtracking stack; grows with explored paths | State sets/threads per input position; bounded by program size | Both, plus caches/state sets |
| Mojo 1.2.0 suitability | High: flat lists/arenas, explicit stacks, no recursive structs needed | High, but state-set/thread algorithms are more complex | Medium; more code to test and maintain |
| CPython 3.12.3 fidelity risk | Lowest if carefully modeled | Medium–high on captures/empty loops/lookaround | Highest unless both engines are exhaustively equated |
| Performance potential | Good for typical patterns; worst-case bad | Good/linear on adversarial inputs; overhead for captures | Best potential; highest engineering cost |

(CPython's `re` itself is a backtracking bytecode VM; matching its observable
semantics is most direct with a backtracking VM.)

## 4. Recommendation: bounded backtracking bytecode VM for v0.1.0

**Recommended:** implement a native Mojo backtracking bytecode VM with an
explicit stack and capture-undo log, compiled from an independent AST, with a
fixed match-step budget and compile-time resource limits.

Rationale:

1. **Compatibility first.** The proposed v0.1.0 scope includes backreferences
   and lookaround, which a pure NFA/DFA cannot express; the project's
   correctness goal favors one engine whose semantics can be checked
   differentially against CPython 3.12.3.
2. **Predictable resource behavior without a second engine.** A step budget
   turns pathological backtracking into a deterministic `limit:` error. The
   budget is a documented compatibility boundary for adversarial inputs, not
   silent divergence.
3. **Maintainability.** A backtracking VM has one compiler and one execution
   path; tests can target tokenizer/parser/AST/compiler/VM layers separately.
   Adding a Pike VM/DFA fast path later would double the semantic surface
   prematurely.
4. **Mojo constraints.** Flat arenas (`List` of index-linked nodes), `List`
   stacks, `Dict` metadata, and `Optional` results are all verified in Mojo
   1.2.0; recursive value structs and `enum`/`union` are not required. VM
   execution is iterative, avoiding recursion-depth hazards.
5. **Future optimization path.** If Phase 5/6 benchmarks show a need, a hybrid
   fast path can be added later for patterns without backrefs/lookaround,
   preserving the backtracking VM as the reference semantic engine. Literal
   prefiltering/SIMD is an independent optimization and is not in v0.1.0.

### Why not NFA/DFA now?

- Pure Thompson NFA cannot execute backreferences; lookaround cannot be
  represented as a regular automaton; CPython's capture priorities and
  empty-loop behavior require additional tagged/priority machinery.
- DFA loses captures/backrefs and risks state explosion; a lazy DFA adds
  runtime complexity.
- A constrained NFA-only subset would drop major Python features and still
  require careful semantic work; it is retained as a fallback if Phase 2
  implementation risk proves too high, not as the primary plan.

## 5. VM design consequences (planned for Phase 2)

- **Instruction representation:** flat `List[Instruction]` or parallel arrays;
  opcodes as `comptime Int` constants (no `enum` in Mojo 1.2.0).
- **Program metadata:** character-class arena, group count/names, flags,
  compiled width/lookbehind data; immutable after compilation.
- **State:** capture slots (`2 * (groups + 1)` values, `-1` unmatched),
  backtracking frames (pc, position, undo mark, loop state), undo log for
  capture/loop mutations, step counter. All bounds checked before indexing.
- **Search:** `match_prefix` anchors at `pos`; `fullmatch` requires the region
  end; `search` scans start positions `pos..endpos` with step accounting.
  `findall`/`finditer`/`split`/`sub` implement CPython's must-advance rule for
  empty matches.
- **Lookaround:** run a subprogram at the current position; positive assertion
  commits captures (and preserves them), negative discards; lookbehind runs at
  `pos - fixed_width` and must consume exactly back to the current position.
- **Quantifiers:** greedy/lazy priority; explicit empty-progress rule matching
  observed CPython behavior; repeat counts bounded (`MAXREPEAT` valid max
  4294967294).
- **Limits:** `MAX_PATTERN_CODEPOINTS`, `MAX_GROUPS`, `MAX_NESTING_DEPTH`,
  `MAX_MATCH_STEPS`, `MAX_OUTPUT_BYTES`; see
  [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md).
- **No unsafe pointers:** input decoded to owned codepoint/offset lists;
  captured text copied into owned `Match` values before temporary buffers are
  released.

## 6. Open architecture questions / future work

- Exact step-budget default and whether a later release exposes a configurable
  budget or time-step policy.
- Whether to add a prioritized NFA/DFA fast path for regular-pattern subsets
  after Phase 5 profiling; any such path must be differentially proven against
  the backtracking VM.
- Literal-prefix / first-byte search prefilters and SIMD scans are future
  optimizations, not v0.1.0 correctness requirements.
- `\N{name}` table support, atomic/possessive/conditional constructs, and
  bytes patterns are deferred features with clear syntax/error boundaries.
