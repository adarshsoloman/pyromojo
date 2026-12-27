# Architecture — `mojo_re` v0.1.0 (Phase 1 proposal)

This is the proposed Phase 1 architecture for the native Mojo `re` engine. It
is a design proposal; no production modules exist yet. Public definitions are
in [`API_SCOPE.md`](API_SCOPE.md); engine research and trade-offs are in
[`ENGINE_RESEARCH.md`](ENGINE_RESEARCH.md); security limits are in
[`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md).

> **Phase 4 implementation note:** this Phase 1 proposal is preserved as design
> history. The implemented module for `Match` is `match_result.mojo` (not
> `match.mojo`), the generated extra-case table has 56 pairs (not 50), and final
> source-level architecture/validation is documented in
> [`IMPLEMENTATION.md`](IMPLEMENTATION.md); review results are in
> [`CODE_REVIEW.md`](CODE_REVIEW.md) and [`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md).

## 1. Module structure

```text
libraries/re/
├── README.md
├── docs/                       # Phase 1–6 design/review/benchmark records
├── probes/                     # Phase 1 reconnaissance artifacts (not production)
│   ├── cpython_behavior_probes.py
│   ├── cpython_behavior_results.json
│   └── mojo/                   # isolated Mojo 1.2.0 feasibility probes
└── mojo/
    └── mojo_re/
        ├── __init__.mojo       # public exports only
        ├── common.mojo         # flags, limits, error helpers, checked math
        ├── unicode.mojo        # generated Unicode tables + predicates/case
        ├── tokens.mojo         # tokenizer
        ├── ast.mojo            # flat AST arena + width analysis
        ├── parser.mojo         # recursive-descent parser + group metadata
        ├── compiler.mojo       # AST -> flat bytecode Program + char classes
        ├── engine.mojo         # decoded input + bounded backtracking VM
        ├── match.mojo          # owned Match value type + accessors
        ├── pattern.mojo        # immutable compiled Pattern + operations
        ├── replacement.mojo    # replacement template parser/expander
        └── api.mojo            # top-level public functions
```

A Phase 2 `pixi.toml` and tests (`tests/mojo/`, `tests/python/`,
`tests/vectors/`, and a private test CLI if needed) are not created in
Phase 1. The module split above is the minimum for a clean
tokenizer → parser → compiler → engine pipeline; no additional modules are
planned unless implementation proves a need.

### Dependency direction

```text
common ──► unicode ──► tokens
   │          │          │
   │          ├──► replacement
   │          ▼          │
   │        ast ◄── parser
   │          │          │
   │          ▼          ▼
   └────► compiler ──► engine
                          │
                          ▼
                       match ──► pattern ──► api ──► __init__
                          │                    ▲
                          └──► replacement ────┘
```

Dependencies are acyclic for the planned design:

- `common` has no `mojo_re` dependencies.
- `unicode` depends only on `common` (tables/helpers).
- `tokens` depends on `common` (and token structs; may use `unicode` for
  identifier checks if desired, or parser performs those checks).
- `ast` depends on `common` (node tag constants, width structs).
- `replacement` depends on `common` (and `unicode` for codepoint validation);
  it accepts group texts/names as plain lists and does not import `match`.
- `parser` depends on `common`, `unicode`, `tokens`, `ast`.
- `compiler` depends on `common`, `unicode`, `ast`.
- `engine` depends on `common`, `unicode`, `compiler` types.
- `match` depends on `common`, `replacement` (for `expand`).
- `pattern` depends on `common`, `unicode`, `parser`, `compiler`, `engine`,
  `match`.
- `api` depends on `pattern`, `match`, `replacement`, `common`.
- `__init__` imports only public symbols from `common`, `match`, `pattern`,
  and `api`.

## 2. High-level architecture

```mermaid
graph TD
    P[Pattern String and flags] --> T[Tokenizer]
    T --> AST[Parser to flat AST arena]
    AST --> C[Compiler to flat bytecode Program]
    C --> PAT[Pattern struct]
    IN[Input String] --> DEC[DecodedText codepoints and byte offsets]
    PAT --> VM[Bounded backtracking VM]
    DEC --> VM
    VM --> RAW[Raw match spans and captures]
    RAW --> M[Owned Match value]
    M --> OUT[Match or List or String results]
    REPL[Replacement template] --> TP[Template parser]
    TP --> M
    TP --> SUB[sub and subn output]
    M --> SUB
```

The pipeline is eager per call: `Pattern` owns compiled code; each operation
decodes the input into owned codepoint/offset arrays, runs the VM with bounded
state, copies captured text into `Match` values, and returns owned results.
No borrowed input slice or pointer escapes the call.

## 3. Module responsibilities

### 3.1 `common.mojo`

- Public flag constants and safety/limit constants.
- Checked integer arithmetic helpers (`checked_add`, `checked_mul`,
  checked output-size accumulation) that never rely on wrapping/overflow.
- Deterministic error constructors for categories `parse:`, `value:`,
  `limit:`, `size:`.
- Small shared helpers (e.g., codepoint byte length, `MAXREPEAT` handling).
- No dependencies on other `mojo_re` modules; no mutable global state.

### 3.2 `unicode.mojo`

- Generated, checked-in lookup tables (Phase 2, from the pinned CPython
  3.12.3 / Unicode data):
  - Unicode `\d` decimal ranges (64), `\w` alphanumeric+underscore ranges
    (748), `\s` whitespace ranges (10), linebreak ranges (4).
  - ASCII ranges/predicates (`0-9`, `A-Z`, `a-z`, `_`, ASCII whitespace).
  - Simple lowercase mapping table (1,433 differences from
    `_sre.unicode_tolower`) and 56 extra-case pairs (`_EXTRA_CASES`).
  - Identifier start/continue ranges for group-name validation (667/775
    ranges).
- Predicates: `is_decimal`, `is_word`, `is_space`, `is_linebreak`,
  `is_identifier_start`, `is_identifier_continue`, `is_ascii_*`.
- Case helpers: `simple_lower(cp)`, `case_insensitive_equals(pattern_cp,
  input_cp, ascii_mode)`, class membership under ignore-case.
- UTF-8 helpers: codepoint byte length; safe encoding for constructing output
  bytes (use `String(from_utf8=...)` after building `List[UInt8]`; avoid
  unchecked codepoint construction where possible).
- Table provenance/version comments; tables are static `comptime` or
  read-only module data, never computed at runtime via Python.
- `\N{NAME}` name table is deferred (143,041 names; not in v0.1.0 tables).

### 3.3 `tokens.mojo`

- Tokenizer over pattern codepoints with an explicit index/position; token
  kinds: ordinary char, escaped pair (`\` + char), special punctuation, end.
- Tracks code-point positions for deterministic `parse:` errors.
- Handles trailing backslash error; no regex semantics beyond lexical
  tokenization.
- Designed to be testable independently (`Tokenizer` probes in Phase 2).

### 3.4 `ast.mojo`

- Mojo 1.2.0 cannot hold recursive structs (`List[Node]` inside `Node` is not
  `Deinitable`, verified); the AST is a **flat arena**:

```mojo
struct Node(Movable):
    var kind: Int          # comptime node-tag constant
    var value: Int         # literal/codepoint/group id/flags/width data
    var first_child: Int   # index or -1
    var next_sibling: Int  # index or -1
    var aux: Int           # range end/category/flag payload
    var min_width: Int     # computed later
    var max_width: Int
```

- Node kinds: `EMPTY`, `LITERAL`, `ANY`, `CLASS_REF` (index into class
  table), `CONCAT`, `BRANCH`, `GROUP`, `REPEAT`, `ASSERT` (lookaround with
  direction/polarity), `AT` (anchor/boundary), `GROUPREF`, maybe
  `GROUPREF_IGNORE` handled by flags/compiler.
- `Ast` owns `List[Node]` and a `NodeWidth` (min/max/fixed) computation
  helper used for lookbehind validation. No recursive traversal via value
  nesting; traversals use indices and explicit stacks/recursion with depth
  limit.
- Node tag and width constants are `comptime Int`; no `enum`/`union` reliance
  (not parsed at file scope in Mojo 1.2.0 probes).

### 3.5 `parser.mojo`

- Independent recursive-descent implementation of the CPython 3.12.3 observable
  grammar within v0.1.0 scope (not a copy of `_parser.py` code):
  - literals/escapes/octal/hex/Unicode escapes;
  - character classes/ranges/negation/shorthands;
  - quantifiers (greedy/lazy/invalid-brace fallback/`{,m}`);
  - alternation with prefix/class optimization optional;
  - anchors/boundaries;
  - groups (capturing/non-capturing/named), backreferences, comments;
  - lookahead/lookbehind (records direction/polarity; width validated later);
  - inline global/scoped flags and verbose mode.
- `ParserState` tracks flags, group count (bounded by `MAX_GROUPS`), group
  names in insertion order (for `groupindex`), group widths, open-group
  references, lookbehind context, and nesting depth (`MAX_NESTING_DEPTH`).
- Group names validated with `unicode.is_identifier_start/continue` (Unicode
  identifiers like CPython 3.12.3).
- Explicit deterministic errors for deferred constructs (atomic `(?>...)`,
  possessive quantifiers, conditional `(?(...)...)`, `\N{...}`) with
  `value:` and for malformed syntax with `parse:`.
- Returns a `ParsedPattern` containing the AST arena, original pattern text,
  effective flags, group metadata/names, and `groupindex` data.

### 3.6 `compiler.mojo`

- `CharClass` struct: negation flag, flattened range pairs, category
  flags/bits (digit/word/space/linebreak, ASCII/Unicode variants), and
  ignore-case handling; ranges stored in a `List[Int]`/vector arena.
- `Instruction` struct (opcode + operands) and `Program` struct owning the
  instruction list, class table, group count/names, flags, and metadata.
- Lowers AST to bytecode with opcodes such as:
  - `SUCCESS`, `FAILURE`, `LITERAL`, `LITERAL_IGNORE`, `ANY`, `ANY_ALL`,
    `CLASS`, `CLASS_IGNORE`, `JUMP`, `SPLIT`/`BRANCH`, `SAVE` (capture
    boundary), `REPEAT`/`REPEAT_CHECK` (or equivalent bounded/greedy/lazy
    repeat ops), `AT` (anchor/boundary with ASCII/Unicode/multiline variants),
    `BACKREF`, `ASSERT`/`ASSERT_NOT`, `ATOMIC`/`POSSESSIVE` if added later.
  - Exact opcode encoding is a Phase 2 implementation detail; the architecture
    requires explicit min/max repeat state, empty-progress handling, and
    capture save/restore.
- Computes fixed widths for lookbehind and rejects non-fixed widths
  (`parse: look-behind requires fixed-width pattern`).
- Compiles character sets with Unicode/ASCII category references and
  case-folding expansion consistent with observed CPython behavior.
- Enforces instruction/class growth with checked arithmetic and the 1 GiB
  logical guard; no allocation overflow.
- No input string is present at compile time; the program is immutable and
  reusable.

### 3.7 `engine.mojo`

- `DecodedText`: owns `List[Int]` codepoints and `List[Int]` byte offsets
  (length `n+1`), built from a `String` with checked growth and a 1 GiB
  working-memory guard (`size:`). `slice_codepoints(start, end)` returns an
  owned `String` via byte-offset slicing; used to create Match group texts
  before decoded buffers are dropped.
  - Alternative representation considered: matching directly on UTF-8 bytes
    (as `bytes` `re` semantics); rejected for v0.1.0 because CPython `str`
    spans/classes/case semantics are code-point based and `.`/\w/\s must not
    split UTF-8 characters. Byte patterns are deferred.
- `Matcher`/VM state: program reference (borrowed), decoded text reference
  (borrowed during call), `captures: List[Int]`, backtracking `frames:
  List[Frame]`, `undo: List[Int]` pairs, `steps: Int`.
- Execution:
  - iterative instruction loop over a backtracking stack (no deep recursion
    for matching);
  - `SAVE` updates capture slots with undo log entries; failed branches roll
    back captures/loop state;
  - capture slots record start/end (and group-close order for
    `lastindex`/`lastgroup`);
  - `search` scans starts with step accounting; `match_prefix` anchors at
    `pos`; `fullmatch` requires region end; `findall`/`finditer`/`split`/`sub`
    use the must-advance empty-match rule;
  - lookaround executes subprogram(s) at current/derived positions with
    capture save/restore (positive commits, negative discards; lookbehind
    fixed width);
  - backreference compares group spans/text with optional ignore-case simple
    lower comparison;
  - anchors/boundaries implement observed `^ $ \A \Z \b \B` and ASCII/Unicode
    rules, including empty-region boundary failure and final-newline `$`;
  - every instruction/steps counts toward `MAX_MATCH_STEPS`; exceeding raises
    `limit: match step budget exceeded`.
- Returns raw match data (spans for group 0 and captures, group close order)
  to `pattern`/`match` layer, which builds owned `Match` values. No borrowed
  input view leaves this module.

### 3.8 `match.mojo`

- `Match` struct owning:
  - `spans: List[Int]` flattened `(start, end)` pairs for groups 0..N (`-1`
    unmatched);
  - `texts: List[Optional[String]]` owned captured strings (`None` unmatched);
  - `names: List[String]` aligned group names (`""` unnamed);
  - `lastindex: Int`, `lastgroup: Optional[String]`, `pos`, `endpos`.
- Implements `group`, `group_named`, `groups`, `groupdict`, `start`, `end`,
  `span`, `regs`, `expand`; bounds-checked group indices with `value:` errors;
  returns copies/owned Strings so callers cannot observe dangling storage.
- `expand` delegates to `replacement` with its stored texts/names.
- No `.string`, `.re`, `__getitem__`, multi-arg `group` in v0.1.0 (documented
  deferrals).

### 3.9 `pattern.mojo`

- `Pattern` owns original pattern string, effective flags, group count,
  groupindex dictionary, names list, and compiled `Program`.
- Methods borrow `self` (immutable after compile); each method decodes input,
  invokes `engine`, builds `Match`/list/string outputs, and propagates
  deterministic errors.
- `findall` builds `List[List[String]]`; `finditer` builds eager
  `List[Match]`; `split` builds `List[Optional[String]]`; `sub`/`subn` use
  `replacement` and output-size checks; `search`/`match`/`fullmatch` return
  `Optional[Match]`.
- `Pattern` is reusable; no mutable state in it.

### 3.10 `replacement.mojo`

- Replacement template parser producing a template representation (literals,
  group references by number/name, escapes/octal) with `parse:`/`value:` error
  contracts matching the proposed API.
- `expand_template(...)` appends to a checked output `String` with
  `MAX_OUTPUT_BYTES` guard (`size:`); unmatched groups expand to `""`;
  `\g<0>` expands whole match; invalid references/escapes raise.
- Used by `Match.expand`, `Pattern.sub`, `Pattern.subn` and top-level
  equivalents.
- No callable replacement support (deferred).

### 3.11 `api.mojo` and `__init__.mojo`

- `api.mojo` implements top-level functions by compiling a `Pattern` and
  delegating (no global cache); exports `compile`, `search`, `match_prefix`,
  `fullmatch`, `findall`, `finditer`, `split`, `sub`, `subn`, `escape`.
- `__init__.mojo` re-exports only the approved constants, `Pattern`, `Match`,
  and public functions; private modules/helpers are not re-exported.
- No `purge`, `template`, `Scanner`, `RegexFlag` in v0.1.0.

## 4. Data flow and example pipeline

Example: pattern `(?i)(a+?)(b|c)` applied to input `"AAAbb"`.

1. **Pattern input:** `Pattern` string `(?i)(a+?)(b|c)`, flags `0`.
2. **Tokenizer:** emits tokens for `(` `?` `i` `)` `(` `a` `+` `?` `)` `(`
   `b` `|` `c` `)`; positions recorded in code points.
3. **Parser/AST:** global flag `i` sets effective flags; AST arena contains a
   repeat node (lazy `a+?`) with `SUBPATTERN`/group 1, followed by a branch
   (`b|c`) with group 2; group metadata: `groups=2`, `groupindex={}`;
   widths computed (repeat min 1/max∞, branch width 1).
4. **Compiler/Program:** emits flat instructions for flag setting (global
   `IGNORECASE` affects literal/class opcodes), save markers for group 1,
   lazy repeat loop, class/alternation for `b|c`, save markers for group 2,
   success; program owns class table and metadata.
5. **Input decoding:** `"AAA b"` → codepoints `[65,65,65,32,98]` with byte
   offsets `[0,1,2,3,4,5]` (all ASCII); memory guard checked.
6. **VM execution (search):** use input `"AAAbb"`. The lazy repeat tries one
   `A`; `(b|c)` then fails at the next `A`, so the VM backtracks into the lazy
   repeat and expands to `AAA`; `b` then matches group 2 at index 3. The match
   span is `0..4`, group 1 is `"AAA"` (span `0..3`), group 2 is `"b"` (span
   `3..4`). This illustrates lazy expansion, capture bookkeeping, and
   backtracking.
7. **Match construction:** the engine returns spans for group 0 and captures;
   `Match` copies `"AAAb"` (group 0), `"AAA"`, and `"b"` into owned strings
   and stores codepoint spans `(0,4)`, `(0,3)`, `(3,4)`, names `["", "", ""]`,
   `pos=0`, `endpos=5`, `lastindex=2`, `lastgroup=None`.

The same pipeline is used for `findall`/`finditer` (iterate with must-advance),
`split`/`sub` (iterate + replacement template expansion), and `Pattern`
methods vs top-level functions (only compilation/caching policy differs).

## 5. Ownership and memory model

- **Public inputs:** borrowed `String` parameters during a call; no stored
  borrowed references in `Pattern`/`Match`.
- **Pattern:** owns pattern text, flags, metadata, compiled program; immutable
  and reusable; methods borrow `self`; `Pattern` is movable; copying requires
  explicit `.copy()` (Mojo value semantics, verified `List` is not implicitly
  copyable).
- **Decoded text:** owned by the operation (`List[Int]` codepoints + byte
  offsets); dropped at return; `Match` texts are copied before drop.
- **VM state:** owned mutable lists local to the call; explicit capture undo
  log; no global state.
- **Match:** self-contained owned spans/texts/names; safe to store/return;
  `finditer` list may hold many `Match` values; memory proportional to
  captured text + captures, not a full input copy per match.
- **Output guards:** checked arithmetic and `MAX_OUTPUT_BYTES` guard for
  decoded working memory, replacement output, and materialized result
  estimates; errors before allocation/growth where feasible.
- **Mojo constraints:** no recursive value structs (flat arena); no
  `enum`/`union` reliance (tag constants + structs); explicit `^`/`.copy()`
  where non-copyable values move; no unsafe pointer operations planned.

## 6. Limits and error handling in the architecture

| Limit | Location | Proposed behavior |
|---|---|---|
| `MAX_PATTERN_CODEPOINTS` | Pattern decode/compile | check before/while decoding; `limit:` error |
| `MAX_NESTING_DEPTH` | Parser/recursion | deterministic `limit:` error (no stack overflow) |
| `MAX_GROUPS` | Parser group creation/compiler | checked before capture-slot allocation; `limit:` |
| `MAXREPEAT` | Parser/compiler | repeat >= 4294967295 rejected; `limit:`/`value:` |
| `MAX_MATCH_STEPS` | VM instruction loop | increment per step; `limit:` when exceeded |
| `MAX_OUTPUT_BYTES` | DecodedText, sub output, result materialization | checked logical bytes; `size:` |

Error categories are detailed in [`API_SCOPE.md`](API_SCOPE.md) and threat
analysis is in [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md).

## 7. Export contract

`__init__.mojo` exports exactly:

- Constants: flag constants + aliases and safety limit constants.
- Types: `Pattern`, `Match`.
- Functions: `compile`, `search`, `match_prefix`, `fullmatch`, `findall`,
  `finditer`, `split`, `sub`, `subn`, `escape`.

No private parser/compiler/engine helpers, opcodes, tables, or test CLI
entrypoints are exported from `mojo_re`. Phase 2 will compile a small external
usage example importing only `mojo_re` under pinned Mojo 1.2.0 to verify the
public package boundary.
