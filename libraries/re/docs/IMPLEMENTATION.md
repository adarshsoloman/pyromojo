# Implementation — `mojo_re` v0.1.0 (final; Phase 2 implementation, Phase 4 reviewed)

This document describes the native Mojo implementation under
`libraries/re/mojo/mojo_re/`. It is an implementation record; the frozen
public behavior contract remains [`API_SCOPE.md`](API_SCOPE.md), and the
Phase 1 design rationale remains [`ARCHITECTURE.md`](ARCHITECTURE.md).

The implementation is a native Mojo regex engine: tokenizer, recursive-descent
parser over a flat AST arena, bytecode compiler, and a bounded backtracking
virtual machine with explicit capture rollback. It has no Python runtime
dependency, no CPython FFI, no external regex library, no unsafe pointers, and
no mutable global state. Phase 4 reviewed the implementation and test
infrastructure; the review record is in [`CODE_REVIEW.md`](CODE_REVIEW.md) and
[`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md).

## 1. Module map

| Module | Responsibility |
|---|---|
| `__init__.mojo` | Public exports only: flag/limit constants, `Pattern`, `Match`, public functions. |
| `common.mojo` | Flag constants and aliases, resource-limit constants, deterministic error constructors, checked integer/output arithmetic, flag validation (`validate_raw_flags`, `finalize_flags`, `validate_flags`), Unicode scalar and UTF-8 length helpers. |
| `unicode_tables.mojo` | Generated compact tables (Unicode 15.0.0 / CPython 3.12.3): `WORD_RANGES`, `DIGIT_RANGES`, `SPACE_RANGES`, `LINEBREAK_RANGES`, `LOWER_PAIRS`, `PREIMAGE_PAIRS`, `EXTRA_FWD_PAIRS`, `EXTRA_INV_PAIRS`, `XID_START_RANGES`, `XID_CONTINUE_RANGES`. |
| `unicode.mojo` | Range-table binary search, category predicates, simple lower/ASCII case helpers, case-insensitive literal/class matching (including CPython `_EXTRA_CASES`), identifier checks, UTF-8 string append/copy helpers. |
| `tokens.mojo` | Codepoint tokenizer with source positions; `TOK_CHAR`, `TOK_ESCAPE`, `TOK_END`; `get`, `is_char`, `match_char`, `seek`, digit/hex/octal scanners, `getuntil`. Enforces `MAX_PATTERN_CODEPOINTS`. |
| `ast.mojo` | Flat AST arena `Node` with integer child/sibling links, `ClassDesc`, `ParsedPattern`, node/anchor tags (`NK_*`, `AK_*`), capped width arithmetic (`WIDTH_INFINITY = 1_000_000_000`). |
| `parser.mojo` | Recursive-descent parser mirroring CPython 3.12.3 behavior for the approved syntax; produces `ParsedPattern` with groups, names, `groupindex`, flags, widths; validates nesting/group/repeat/identifier limits; rejects deferred syntax deterministically. |
| `compiler.mojo` | Lowers `ParsedPattern` to `Program`: flat `Instruction` list, `CharClass` table, `RepeatInfo` table, `AssertInfo` table; validates jump/class/repeat/assert/slot/backref indices; validates fixed-width lookbehind. |
| `engine.mojo` | `DecodedText` (owned codepoint list + byte offsets), `MatchBudget`, `VMScratch` reusable VM buffers, `_run_vm` iterative backtracking VM, anchor/boundary/class/backref/assert execution, `match_at_scratch`/`search_first_scratch`, `match_at`/`search_first` compatibility wrappers, capture undo log, slice-to-`String`. |
| `match_result.mojo` | Owned `Match` value type and accessors (`group`, `group_named`, `groups`, `groupdict`, `start`, `end`, `span`, `regs`, `expand`). |
| `pattern.mojo` | Reusable `Pattern` value and operations (`search`, `match`, `fullmatch`, `finditer`, `findall`, `split`, `sub`, `subn`), position clamping, iteration progression, match construction, output accounting. |
| `replacement.mojo` | Replacement-template parser (`\g<name>`, `\g<number>`, `\g<0>`, numeric refs, octal, standard escapes, preserved unknown escapes), `Template`, guarded output append/expansion. |
| `api.mojo` | Module-level public functions: `compile`, `search`, `match_prefix`, `fullmatch`, `findall`, `finditer`, `split`, `sub`, `subn`, `escape`. |

Dependency direction is acyclic:

```text
common -> unicode_tables / unicode -> tokens / ast / replacement
       -> parser -> compiler -> engine -> match_result / pattern -> api -> __init__
```

`tokens` imports `unicode` only for error-message character formatting;
`replacement` imports `unicode` for UTF-8 output. No pattern/engine imports
`api`. Public exports are limited to what `__init__.mojo` re-exports.

### Deliberate Mojo adaptations

- The module is named `match_result.mojo`, not `match.mojo`: `match` is a
  keyword in Mojo import syntax, so `from mojo_re.match import ...` is not
  viable.
- The module-level `match` operation is exported as `match_prefix`;
  `Pattern.match` provides the Python-style method name. Top-level `def match`
  is not viable in this Mojo context.
- AST nodes use a flat `List[Node]` arena with integer `first_child` /
  `next_sibling` links instead of recursive value structs.
- Non-ASCII output characters are appended through validated UTF-8 byte
  construction (`String(from_utf8=Span(bytes))`); Latin-1 range codepoints use
  `Codepoint(UInt8)` only after scalar validation. No unsafe constructor or
  pointer is used.

## 2. Processing pipeline

```mermaid
flowchart LR
    P[Pattern String] --> T[Tokenizer]
    T --> A[Parser -> flat AST]
    A --> C[Compiler -> Program]
    C --> M[VM execution]
    I[Input String] --> D[DecodedText]
    D --> M
    M --> R[RawMatch]
    R --> O[Match (owned)]
    TPL[Replacement template] --> E[Template expander]
    O --> E
```

1. `parse_pattern` validates raw flags, converts the pattern `String` to a
   `List[Int]` of codepoints, constructs a `Tokenizer`, and runs the parser.
   The parser records group names/numbering, computes capped min/max widths,
   checks group references and lookbehind-context rules, enforces nesting and
   group limits, and rejects deferred syntax.
2. `compile_pattern` lowers the AST arena into a flat `Program` with validated
   indices. Character classes are compiled into `CharClass` entries with
   flags captured at that point in the pattern (inline/scoped flags).
3. A `Pattern` owns the compiled `Program` and metadata. Each operation
   decodes the caller's `String` into `DecodedText` (codepoints plus UTF-8
   byte offsets) and runs the VM.
4. The VM returns a `RawMatch` containing match start/end and capture spans.
   `Pattern._make_match` slices owned captured text into a `Match`.
5. `split`/`sub`/`subn`/`finditer`/`findall` drive repeated `search_first`
   calls with the CPython `must_advance` rule after empty matches.
6. `sub`/`subn`/`Match.expand` parse the replacement template into owned
   `TemplatePart` entries and expand captures into a guarded output `String`.

## 3. Tokenizer and parser

- The tokenizer has three token kinds: `TOK_CHAR`, `TOK_ESCAPE`, `TOK_END`.
  A backslash plus following codepoint is emitted as one `TOK_ESCAPE` token;
  a trailing backslash raises `parse: bad escape (end of pattern) at
  position N`. Token positions are codepoint indices in the pattern.
- `Tokenizer` constructor rejects patterns longer than
  `MAX_PATTERN_CODEPOINTS = 1,048,576` with `limit: pattern too long`.
  `parse_pattern` also enforces the limit while collecting pattern codepoints
  (Phase 4), so an over-limit pattern is rejected before a full codepoint list
  is built; the tokenizer guard remains defense in depth.
- The parser mirrors CPython's recursive-descent structure:
  `parse_sub` (alternation) → `parse_sequence` (concatenation/quantifiers) →
  group/class/escape handlers. Group metadata is recorded on discovery:
  - `names` is a `List[String]` indexed by group number (`names[0] = ""`);
  - `groupindex` maps names to 1-based group numbers;
  - `group_width_min/max` and `group_closed` support backreference width and
    open-group validation.
- Group numbers are assigned in opening-parenthesis order; named groups use
  the same numbering. Duplicate names, invalid identifiers, unknown names,
  references to open groups, and references to groups defined in the same
  lookbehind are rejected.
- `MAX_NESTING_DEPTH = 256` is enforced at `parse_sub` entry: top level is
  depth 0, each group/lookaround/scoped-flag group increments depth; depth
  greater than 256 raises `limit: pattern nesting depth exceeds 256`.
- Quantifiers accept `*`, `+`, `?`, `{m}`, `{m,n}`, `{m,}`, `{,m}`, `{,}` and
  lazy `?` variants. Malformed braces fall back to literal `{`/`}` as in
  CPython; `min > max` raises `parse: min repeat greater than max repeat`;
  values `>= MAX_REPEAT` overflow/limit raise `limit: repetition number too
  large`. Possessive `+` suffixes are rejected with `value: unsupported
  possessive quantifier`.
- Width analysis is computed during parsing and capped at `WIDTH_INFINITY`.
  The compiler validates fixed-width lookbehind (`min_width == max_width`,
  finite); variable alternations or quantified bodies raise
  `parse: look-behind requires fixed-width pattern`. Lookbehinds wider than
  100,000,000 raise `limit: look-behind too wide`.
- Deferred constructs are rejected instead of approximated: `\N{...}`,
  atomic `(?>...)`, possessive quantifiers, conditional `(?(...)...)`,
  inline `L`/`t` flags, and `LOCALE`/`TEMPLATE`/`DEBUG` flags.

## 4. Bytecode program

`Program` owns:

- `instructions: List[Instruction]` — flat instruction stream;
- `classes: List[CharClass]` — negated/ranges/categories/ignorecase/ascii mode;
- `repeats: List[RepeatInfo]` — `count_slot`, `start_slot`, `min_rep`,
  `max_rep`, `lazy`;
- `asserts: List[AssertInfo]` — `sub_start`, `continue_pc`, `direction`
  (`+1` lookahead, `-1` lookbehind), `positive`, `width`;
- `groups`, `names`, `flags`, `num_slots`, `last_slot`.

Capture slots use `2 * (group - 1)` for start and `2 * (group - 1) + 1` for
end. `last_slot = 2 * groups` stores the last closed group index. Each repeat
allocates two additional slots (`count_slot`, `start_slot`) starting after
the capture slots and `last_slot`.

### Instruction set

| Opcode | Value | Operands | Semantics |
|---|---:|---|---|
| `OP_MATCH` | 0 | — | Success; respects `require_full`, `require_end`, `require_nonempty`. |
| `OP_FAIL` | 1 | — | Fail and backtrack. |
| `OP_LITERAL` | 2 | `arg1 = codepoint` | Match one exact codepoint. |
| `OP_LITERAL_ICASE_UNI` | 3 | `arg1 = codepoint` | Unicode simple-fold literal match. |
| `OP_LITERAL_ICASE_ASCII` | 4 | `arg1 = codepoint` | ASCII-fold literal match. |
| `OP_ANY` | 5 | — | Match any codepoint except `\n`. |
| `OP_ANY_ALL` | 6 | — | Match any codepoint (DOTALL). |
| `OP_CLASS` | 7 | `arg1 = class index` | Match a `CharClass`. |
| `OP_AT` | 8 | `arg1 = anchor kind`, `arg2 = ascii_mode` | Zero-width anchor/boundary assertion. |
| `OP_JUMP` | 9 | `arg1 = target pc` | Unconditional jump. |
| `OP_SPLIT` | 10 | `arg1 = fallback pc` | Push backtrack frame for `arg1`; continue at `pc + 1` (first alternative). |
| `OP_SAVE_START` | 11 | `arg1 = start slot`, `arg2 = group id` | Record capture start position. |
| `OP_SAVE_END` | 12 | `arg1 = end slot`, `arg2 = group id` | Record capture end and update `last_slot`. |
| `OP_BACKREF` | 13 | `arg1 = group id` | Exact backreference match. |
| `OP_BACKREF_ICASE_UNI` | 14 | `arg1 = group id` | Unicode simple-fold backreference match. |
| `OP_BACKREF_ICASE_ASCII` | 15 | `arg1 = group id` | ASCII-fold backreference match. |
| `OP_REPEAT_BEGIN` | 16 | `arg1 = repeat index` | Initialize repeat counter to 0 and last-start to `-1`. |
| `OP_REPEAT_CHECK` | 17 | `arg1 = repeat index`, `arg2 = stop pc` | Enforce bounds, empty-progress rule, greedy/lazy branch frames. |
| `OP_REPEAT_MARK` | 18 | `arg1 = repeat index` | Increment counter and record iteration start position. |
| `OP_ASSERT` | 19 | `arg1 = assertion index` | Run lookahead/lookbehind subprogram. |

Anchor kinds: `AT_BEGINNING` (0), `AT_END` (1), `AT_BEGINNING_STRING` (2),
`AT_END_STRING` (3), `AT_BOUNDARY` (4), `AT_NON_BOUNDARY` (5),
`AT_BEGINNING_LINE` (6), `AT_END_LINE` (7).

Character-class category bits: `CAT_DIGIT`, `CAT_NOT_DIGIT`, `CAT_SPACE`,
`CAT_NOT_SPACE`, `CAT_WORD`, `CAT_NOT_WORD`, `CAT_LINEBREAK`,
`CAT_NOT_LINEBREAK`.

### Repeat lowering

A repeat `(...){m,n}` lowers to:

```text
OP_REPEAT_BEGIN rid
loop:
OP_REPEAT_CHECK rid, stop
OP_REPEAT_MARK rid
<body>
OP_JUMP loop
stop:
```

- `REPEAT_CHECK` stops when `count >= max_rep`, or when an iteration made no
  progress after satisfying the minimum (`count > 0 and pos == last_start and
  count >= min_rep`) to prevent empty loops.
- Greedy: once `count >= min_rep`, push a frame for `stop` before matching
  another iteration.
- Lazy: once `count >= min_rep`, push a frame for the body (`pc + 1`) and
  continue at `stop`; backtracking expands the repeat.
- Each repeat's `count_slot` and `start_slot` are ordinary slots recorded by
  the undo log, so backtracking restores repeat counters as well as captures.

### Assertion lowering

`(?=...)`, `(?!...)`, `(?<=...)`, `(?<!...)` emit `OP_ASSERT aidx` followed by
the assertion subprogram and an `OP_MATCH`, then the continuation. The
`AssertInfo` entry is reserved **before** compiling the subprogram so nested
assertions receive distinct indices. Positive lookahead runs the subprogram
starting at the current position; positive lookbehind starts at
`pos - width` and requires the subprogram to end exactly at `pos`. Positive
assertion captures are committed through the slot/undo machinery; negative
assertion captures are discarded.

The compiler validates every jump target, class/repeat/assertion index,
capture slot bound, and backreference index before returning a `Program`. In
Phase 4 it was extended to validate capture-slot layout, repeat slot ranges and
bounds, assertion direction/width, subprogram start, continuation bounds, and
the required terminating `OP_MATCH`, so malformed compiler output is rejected
with `compile:` errors. The VM also checks instruction pointer, region bounds,
class, repeat, assertion, slot, capture-span, and backreference bounds at
runtime as defense in depth (`match:` errors).

## 5. VM execution and capture rollback

`_run_vm` is fully iterative:

- State: `pc`, input `pos`, `slots: List[Int]` (initialized to `-1`), explicit
  backtrack stacks `frames_pc`, `frames_pos`, `frames_undo`, and the undo log
  `undo_idx`/`undo_val`. Since Phase 5, these buffers live in a per-operation
  `VMScratch` value created by `Pattern` and reused across search positions and
  repeated matches; `_run_vm` resets them in place.
- Every slot mutation goes through `_set_slot`, which validates the slot
  index and appends the previous value to the undo log before changing it.
- Phase 4 hardening: `_run_vm` validates the initial `start_pos`/`endpos`
  region, repeat/backreference slot reads go through `_require_slot`, capture
  spans are bounded against `DecodedText.length`, and `_raw_from_result`
  validates group/last-slot layout. Assertion direction and non-negative width
  are checked at runtime. These guards protect against malformed internal
  `Program` values; compiler-generated programs satisfy the invariants.
- `OP_SPLIT`, greedy/lazy `REPEAT_CHECK` branches push `(pc, pos, undo_mark)`
  frames.
- On any failure, the VM pops the most recent frame and calls `_restore_slots`
  down to its undo mark, restoring captures, `last_slot`, and repeat counters
  exactly as they were at the branch point.
- `OP_REPEAT_CHECK` uses the empty-progress rule above; lazy/greedy ordering is
  represented entirely by branch frame order.
- `OP_ASSERT` runs `_run_vm` recursively on the assertion subprogram with the
  shared `MatchBudget`. Recursion depth is bounded by parser nesting depth
  (<= 256). Positive assertion replaces changed slots through `_set_slot`
  (recorded in the outer undo log); negative assertions never commit slots.
  Nested assertion subprograms use their own local buffers and read the
  subprogram's final slots on success; the shared `MatchBudget` bounds them.
- On success, capture slots remain in the `VMScratch` buffers; `VMRunResult`
  carries only `end_pos`, and `_raw_from_result` reads spans/lastindex from
  the scratch slots. Phase 5 removed the per-success slot-vector copy this way.
- `OP_AT` honors `MULTILINE`, `DOTALL`-independent anchor rules, ASCII vs
  Unicode word-boundary membership, and end-position region semantics.
- `search_first` tries start positions from `search_start` through `endpos`.
  For `must_advance` (CPython empty-match iteration rule), it first requires a
  non-empty match at the current position, then advances one codepoint and
  resumes normal searching. The scratch-taking entry points are
  `search_first_scratch`/`match_at_scratch`; `search_first`/`match_at` remain
  thin wrappers allocating a local `VMScratch` for internal/native-test
  compatibility.
- `MatchBudget` ticks at every instruction and on failure; every match attempt,
  search position, iteration, and assertion shares the operation's budget.
  Exhaustion raises `limit: match step budget exceeded`; it never returns a
  silent no-match.

`Match` construction (`Pattern._make_match`) produces an owned result:
`spans` (whole match + per-group spans in codepoint indices), `texts`
(`Optional[String]` per group including group 0), copied `names`, `lastindex`,
`lastgroup`, clamped `pos`/`endpos`. Slicing uses `DecodedText.byte_offsets`
to convert codepoint spans to UTF-8 byte boundaries, and returns owned
`String`s. No borrowed view of the input string escapes the operation.

## 6. Unicode behavior and provenance

`tools/gen_unicode_tables.py` is a development-time generator run with the
pinned CPython 3.12.3 interpreter. It derives tables from CPython 3.12.3
(`unicodedata` Unicode 15.0.0, `_sre.unicode_tolower`,
`re._casefix._EXTRA_CASES`, and `str.isdecimal` / `str.isspace` /
`str.isidentifier`). The generated `unicode_tables.mojo` records
`UNICODE_VERSION = "15.0.0"`, `CPYTHON_ORACLE_VERSION = "3.12.3"`, and
`TABLE_SOURCE`. CPython source is a behavioral reference only under PSF-2.0;
Unicode Character Database data is under the Unicode License (see
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)
and the Phase 1 reconnaissance for licensing context; the root
[`THIRD_PARTY_NOTICES.md`](../../../THIRD_PARTY_NOTICES.md) records the
reference, generated-table provenance, and Unicode License notice in Phase 6).

Lookup behavior:

- `\d`: `is_decimal` — Unicode decimal digits (`str.isdecimal`), not all
  numeric characters (superscript `²` is excluded but is a word character).
- `\w`: `is_word` — Unicode alphanumeric plus `_` (`str.isalnum` or `_`).
- `\s`: `is_space` — `str.isspace`, including `\x1c`–`\x1f`, `\x85`, and
  Unicode spaces.
- Linebreak anchor set: `\n \x0b \x0c \r \x1c \x1d \x1e \x85 \u2028 \u2029`
  (table `LINEBREAK_RANGES`).
- Case-insensitive matching uses CPython simple lowercase mapping plus the
  `_EXTRA_CASES` equivalence pairs (`s`/`ſ`, `k`/`K`, `i`/`İ`/`ı`,
  `ß`/`ẞ`, Greek final sigma, etc.). Literals and classes use the extra-case
  maps; backreferences compare simple-lowered codepoints, matching observed
  CPython behavior (`(?i)(s)\1` matches `sS` but not `sſ`; `(?i)(k)\1` matches
  `kK`; `(?i)(σ)\1` matches `σΣ` but not `σς`).
- ASCII mode restricts word/digit/space/word-boundary classes and case folding
  to ASCII ranges.
- Group names are validated with XID start/continue tables matching Python
  identifier checks.
- Non-ASCII string output (`append_codepoint`) validates Unicode scalar values
  (excluding surrogates) and builds UTF-8 bytes without unsafe constructors.

Known Unicode compatibility boundary: this is CPython's simple case-fold model
for `str`, not full Unicode `casefold()` multi-character folding; `\N{...}`
named escapes and locale-aware behavior are deferred. The covered tables and
behavior were validated in Phase 3 (611 golden Unicode cases and 19,232 matrix
operations); Phase 4 re-verified generator determinism and table provenance.
Root `THIRD_PARTY_NOTICES.md` integration was completed in Phase 6, including
the CPython behavioral-reference notice and Unicode License attribution.

## 7. Replacement processing

`parse_template(template, names)` scans replacement codepoints and produces
owned `TemplatePart` entries:

- `\g<name>` (validated identifier, lookup in group `names`), `\g<number>`
  (`\g<0>` whole match), numeric backreferences `\1`–`\99` with CPython's
  octal disambiguation rules (`\0`, `\0oo`, and three-octal-digit handling),
  standard escapes `\a\b\f\n\r\t\v\\`, and unknown non-ASCII-letter escapes
  preserved verbatim (`\&`, `\é`) as observed in CPython.
- Invalid group references, unknown names, malformed `\g`, bad escapes, and
  out-of-range octal values raise `replacement:` errors.
- `append_output` and `expand_into` update a caller-owned output byte counter
  with `checked_output_add` before appending, enforcing `MAX_OUTPUT_BYTES`
  (`size:` errors). Unmatched groups expand to empty strings; callable
  replacement is deferred.
- `Match.expand` uses the same template parser/expander.

## 8. Limits and safety properties

| Limit | Value | Enforced in |
|---|---:|---|
| `MAX_PATTERN_CODEPOINTS` | 1,048,576 | `Tokenizer.__init__`, `parse_pattern` codepoint collection |
| `MAX_GROUPS` | 65,535 | `Parser._open_group` |
| `MAX_NESTING_DEPTH` | 256 | `Parser.parse_sub` |
| `MAX_MATCH_STEPS` | 100,000,000 | `MatchBudget` shared across each operation |
| `MAX_OUTPUT_BYTES` | 1,073,741,824 | `checked_output_add` (`append_output`), `checked_working_add` (`DecodedText`); related checked helpers unit-tested |
| Repeat bound | `< MAX_REPEAT` (`4,294,967,295`) | parser quantifier validation |

All calculations that could grow with user input use checked arithmetic or
capped width analysis; the VM uses list bounds checks and explicit error
paths. See [`SECURITY.md`](SECURITY.md) for threat model and residual risks.

## 9. Worked pipeline example

Pattern: `(?P<w>ab|c)+` — one named capturing group repeated greedily once or
more.

1. **Tokens**: `(` `?` `P` `<` `w` `>` CHAR `a` `b` `|` `c` `)` `+`.
2. **AST (flat arena)**:
   - root `NK_REPEAT(min=1, max=MAX_REPEAT, lazy=false)`
   - child `NK_GROUP(value=1, name="w")`
   - child `NK_BRANCH`
     - alt 1 `NK_CONCAT` → `LITERAL 'a'`, `LITERAL 'b'`
     - alt 2 `LITERAL 'c'`
3. **Compiled program** (group 1; repeat allocations `count_slot=3`,
   `start_slot=4`; `last_slot=2`; `num_slots=5`):

   ```text
   0  OP_REPEAT_BEGIN 0
   1  OP_REPEAT_CHECK 0, 11      ; stop target = 11
   2  OP_REPEAT_MARK 0
   3  OP_SAVE_START 0, 1
   4  OP_SPLIT 8                 ; first alt continues at 5; fallback alt2 at 8
   5  OP_LITERAL 'a'
   6  OP_LITERAL 'b'
   7  OP_JUMP 9
   8  OP_LITERAL 'c'
   9  OP_SAVE_END 1, 1
   10 OP_JUMP 1
   11 OP_MATCH
   ```

4. **Matching `"abc"`**: start at 0. Iteration 1 matches `ab` (group
   `(0,2)`); iteration 2 matches `c` (group `(2,3)`); iteration 3 fails and
   backtracks to the greedy stop frame recorded at position 3, restoring the
   state from iteration 2. `OP_MATCH` succeeds.
5. **Result**: whole match `(0,3)` `"abc"`; group 1 `"c"` at `(2,3)`;
   `lastindex=1`, `lastgroup="w"`; owned by `Match` independent of the input.

## 10. Phase 4 review updates

Phase 4 fixed one in-scope public-API defect and hardened internal invariants
without changing the approved v0.1.0 scope or compatibility boundary:

- `Match.group_named("")` now raises `value: no such group` instead of
  matching the first unnamed group (unnamed slots store `""` as a name
  sentinel). See finding CR-001.
- Compiler validation and VM runtime guards cover malformed repeat/assertion
  metadata, slot bounds, capture spans, and match regions (CR-002).
- `parse_pattern` enforces the pattern codepoint limit during codepoint
  collection (CR-003).
- Oracle tooling enforces the pinned CPython 3.12.3 interpreter (CR-004).
- Unused imports/dead helper cleanup and documentation corrections (CR-005 to
  CR-007).

No bytecode format change, parser grammar change, or public API addition was
made. Detailed findings and regression coverage are in
[`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md); validation results are in
[`PHASE_4_REPORT.md`](PHASE_4_REPORT.md).

## 11. Phase 5 performance updates

Phase 5 measured the engine against CPython 3.12.3 and made one focused,
correctness-preserving production optimization based on measured per-position
allocation overhead in search/scaling workloads:

- Added `VMScratch` (reusable `slots`, `frames_pc`, `frames_pos`,
  `frames_undo`, `undo_idx`, `undo_val`, `initial_slots`) and
  `_prepare_scratch` in `engine.mojo`. One scratch is created per `Pattern`
  operation and passed to `match_at_scratch`/`search_first_scratch`.
- `_run_vm` resets buffers in place (slot index overwrite; `List.clear()` for
  non-empty frame/undo buffers), returns `VMRunResult` with only `end_pos`,
  and leaves capture slots in the scratch for `_raw_from_result` to read. No
  slot-vector copy is performed on success.
- `match_at`/`search_first` keep their previous signatures as wrappers that
  allocate a local `VMScratch`, preserving the internal contract used by
  native tests; `Pattern` methods use the scratch-taking entry points.
- Nested lookaround execution uses local buffers and the shared `MatchBudget`;
  capture rollback and matching semantics are unchanged.
- No bytecode, parser, compiler, Unicode, replacement, public API, or
  resource-limit changes were made. The full Phase 3 compatibility suite and
  native tests were rerun after the change and passed.

Measured results, the rejected buffer-reallocation attempt, before/after
tables, and bottleneck limitations are documented in
[`PERFORMANCE.md`](PERFORMANCE.md) and
[`PHASE_5_REPORT.md`](PHASE_5_REPORT.md).
