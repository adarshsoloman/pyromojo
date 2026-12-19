# Architecture — native Mojo `csv` package (Phase 2 implemented; Phase 3 differential verified)

This document records the Phase 1 architecture, the Phase 2 native
implementation, and Phase 3 verification status. The six production modules
exist under `libraries/csv/mojo/mojo_csv/` and compile with pinned Mojo 1.2.0;
Phase 3 CPython 3.12.3 differential validation is complete (see
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md)). The separation of shared types,
dialect validation, parsing, reading, and writing is preserved as designed.

## 1. Module layout (implemented)

```text
libraries/csv/mojo/mojo_csv/
├── __init__.mojo     # public exports only
├── common.mojo       # constants, checked size arithmetic, shared small helpers
├── dialect.mojo      # Dialect, validation, built-in dialect helpers
├── parser.mojo       # private reader state machine and row/field assembly
├── reader.mojo       # ReaderOptions + parse_csv public API
└── writer.mojo       # write_csv public API and quoting/escaping logic
```

Documentation and test layout (Phase 2/3):

```text
libraries/csv/
├── README.md
├── docs/
│   └── (this Phase 1 set)
├── mojo/mojo_csv/...
├── tests/
│   ├── mojo/                 # native Mojo test executables + support
│   ├── python_compat/        # framed Mojo CLI + pytest differential/oracle tests
│   └── vectors/              # CPython 3.12.3 generator + golden corpus
└── benchmarks/               # planned Phase 5 (not created in Phase 1)
```

Dependency direction (acyclic):

```text
common ──▶ dialect ──▶ parser ──▶ reader
   │           │
   └──────────▶ writer
all ──────────▶ __init__ (re-export only)
```

- `common.mojo` owns constants (`QUOTE_*`, `DEFAULT_FIELD_SIZE_LIMIT`,
  `MAX_OUTPUT_BYTES`) and checked size helpers; it must not know parsing rules.
- `dialect.mojo` owns the `Dialect` value type, built-in constructors
  (`excel`, `excel_tab`, `unix`), `get_dialect`, `list_dialects`, and
  validation. It does not read input or produce output.
- `parser.mojo` implements the reader state machine as private helpers and
  returns validated rows; it depends only on common/dialect types (or accepts
  a validated dialect snapshot).
- `reader.mojo` owns `ReaderOptions` and `parse_csv`; it validates public
  arguments and delegates to the parser.
- `writer.mojo` owns `write_csv` and all quoting/escaping decisions; it does
  not import `parser.mojo` or `reader.mojo` (no circular dependency).
- `__init__.mojo` imports and re-exports the public surface only; private
  helpers (leading `_`) and module internals are not re-exported.

This structure matches the repository's `libraries/<name>/mojo/mojo_<name>/`
convention and mirrors the module separation used by `mojo_base64` and
`mojo_struct`. The actual tree also contains `tests/mojo/`, `tests/python/`
(with a private development CLI, CPython 3.12.3 oracle runner, and Phase 3
differential/metamorphic/adversarial tests), `tests/vectors/`
(golden generator + 874-case corpus), and `pixi.toml` (no lockfile; Pixi CLI
was unavailable).

## 2. Data model and ownership

### 2.1 Inputs and outputs

| Operation | Input | Output | Ownership |
|---|---|---|---|
| `parse_csv` | `text: String` (borrowed during call), `Dialect`, `ReaderOptions` | `List[List[String]]` | Returned rows and all field `String`s are owned by the caller; parser locals are discarded on return/error. |
| `write_csv` | `rows: List[List[String]]` (read-only borrow), `Dialect` | `String` | Output is a newly built owned `String`; input rows are never mutated. |
| `get_dialect` | `name: String` | `Dialect` | Fresh value copy; no global state. |
| `list_dialects` | none | `List[String]` | Fresh owned list of built-in names. |

- **No borrowed views escape:** `StringSlice`/`Codepoint` views into `text` or
  row fields are used only inside the call; each returned field is a new owned
  `String` built from accumulated data. No `Span` is stored in a public
  struct in v0.1.0.
- **Whole-input borrow:** `parse_csv` takes `text` by borrowed parameter and
  iterates its code points; it does not require copying the complete input to
  a second buffer. Individual field contents are copied into owned fields
  (necessary because quotes/escapes are removed and fields are returned after
  the input may be dropped).
- **Row nesting:** Mojo 1.2.0 probes verified `List[List[String]]`, lists of
  structs owning `List[String]`, moves with `^`, and explicit `List.copy()`
  independence. The v0.1.0 public row type is the plain
  `List[List[String]]`/`List[String]` nesting; no wrapper row struct adds
  allocation or API surface.
- **Options:** `ReaderOptions` contains only `field_size_limit: Int`; no
  spans or owned lists. `Dialect` contains small `String` control fields and
  `Bool`/`Int` values, derives `Copyable, Movable, ImplicitlyCopyable`, and is
  copied by value when passed. Caller mutation of a copy cannot alias another
  copy (verified with value-struct probe).
- **Temporary storage:** parser field accumulation uses a local field builder
  (owned `String` or byte buffer; the exact append-byte primitive is a Phase 2
  micro-decision after a small probe). Writer uses one local output builder
  per `write_csv` call. Temporary buffers never escape and are dropped on
  error.

### 2.2 Ownership failure behavior

- Public functions allocate only their local result after validating dialect,
  options, and (for writer) size bounds. If a parse or write error occurs, no
  result object is returned; all local output is discarded.
- Internal private `*_append`-style helpers are allowed to mutate a
  caller-owned local buffer for performance, but are not public and are never
  invoked with user-visible partial results. This follows the PyroMojo
  convention of keeping `*_into` helpers internal in v0.1.0.
- There are no unsafe pointers, raw address operations, or unchecked casts in
  the implemented design. All indexing is through validated ranges or iterator
  traversal.

## 3. Parser state machine (reader)

### 3.1 State set

The Phase 1 prompt sketched five states (`START_FIELD`, `IN_FIELD`,
`IN_QUOTED_FIELD`, `AFTER_QUOTE`, `ESCAPED_CHAR`). Reconnaissance of CPython
3.12.3 behavior shows that five states are **not sufficient** to represent all
required cases (escaped newlines, escape inside quotes, doubled-quote
lookahead, CR/LF/CRLF record boundaries/blank lines, EOF flushing). The
native parser therefore uses an independent nine-state machine
corresponding to the observed behavior (implemented anew, not copied from
CPython source):

| State | Meaning |
|---|---|
| `START_RECORD` | At beginning of a record; a line terminator produces an empty row `[]`. |
| `START_FIELD` | At beginning of a field; applies `skipinitialspace`, delimiter (empty field), quote start, escape, or starts an unquoted field. |
| `IN_FIELD` | Inside an unquoted field; delimiter saves field; escape moves to `ESCAPED_CHAR`; quote is literal; line terminator ends record. |
| `IN_QUOTED_FIELD` | Inside a quoted field; quote closes or enters `AFTER_QUOTE` (doublequote handling); escape enters `ESCAPE_IN_QUOTED_FIELD`; delimiter/newlines/content are literal field data. |
| `AFTER_QUOTE` | Immediately after a closing quote (`QUOTE_IN_QUOTED_FIELD` semantics): a doubled quote when `doublequote=True` appends one quote and returns to `IN_QUOTED_FIELD`; delimiter/line-end/EOF ends field; other characters are appended in non-strict mode or raise `parse:` in strict mode. With `doublequote=False`, closing quote enters `IN_FIELD` instead, so strict behavior matches the verified CPython case. |
| `ESCAPED_CHAR` | Character after `escapechar` in an unquoted field/start field; appends the escaped character (line-ending handling follows the after-escaped-newline transition); returns to `IN_FIELD`. |
| `ESCAPE_IN_QUOTED_FIELD` | Character after `escapechar` inside quotes; appends it (newline handling as above); returns to `IN_QUOTED_FIELD`. |
| `AFTER_ESCAPED_CRNL` | After an escaped line-ending character; consumes/ignores the end-of-line boundary or resumes the field on the next content, reproducing CPython's escaped-newline behavior. |
| `EAT_CRNL` | After a record line terminator, handles CR/LF/CRLF consumption and transitions to `START_RECORD`; invalid continuation in a line-chunked stream is a CPython chunk-misuse error, while the native whole-text parser models correctly newline-handled input (see deviations). |

### 3.2 Input iteration and record boundaries

- Native parser iterates `text.codepoints()` (verified Mojo API) and uses an
  explicit end-of-input sentinel to flush pending fields/states, reproducing
  CPython's EOL/EOF sentinel semantics (`parse_process_char(EOL)` equivalent)
  without relying on per-line iterator chunks.
- `\r`, `\n`, and `\r\n` are record terminators outside quoted fields;
  `\r\n` counts as one terminator, while lone `\r`/`\n` each terminate a
  record. `dialect.lineterminator` is ignored by the reader (CPython behavior).
- A line consisting only of a terminator yields an empty row `[]` (CPython
  `reader` behavior); a final terminator ends the last record without creating
  an extra empty row beyond what the line semantics require. The exact matrix
  (`""`, `"\n"`, `"\n\n"`, `"a\n"`, `"a\n\n"`, `"a,b\r\nc,d"`, mixed CR/LF,
  embedded newlines in quotes) is a mandatory golden/differential test set.
- `skipinitialspace=True` skips ASCII space (`' '`) only in `START_FIELD`,
  including at the start of the first field (verified live).
- Dialect controls are matched by Unicode code point:
  `delimiter`, optional `quotechar`, and optional `escapechar` are validated
  to exactly one code point and compared against `Int(codepoint)` values
  (probe verified `Codepoint` → `Int` and `String(codepoint)` conversion);
  content bytes/codepoints are preserved unchanged in field `String`s.
- Field-size limit: increment the current field's code-point count on each
  appended data code point; check `count >= field_size_limit` **before**
  appending a code point (so exactly `limit` is allowed and `limit+1` raises
  `limit:`), matching CPython's `_csv` parser. The check occurs before append
  so no oversized field is built. Empty fields are allowed even with limit 0.
- Error handling: strict after-quote character and strict EOF inside a quoted
  field raise `parse:`; non-strict EOF saves the partial field; a trailing
  escape character at EOF follows verified CPython behavior (contributes a
  literal newline to the field) and is explicitly covered by golden tests.
  Parser helpers validate any range before indexing; codepoints are consumed
  by iterator so no OOB input index exists.

### 3.3 Parsing error ordering

Documented validation order for `parse_csv`:

1. Validate `dialect` structure/defaults (`dialect:` errors).
2. Reject unsupported quoting modes `2/4/5` (`value:` error), before reading
   input.
3. Validate/derive parser parameters (field limit is an `Int`; no invalid
   representation; no allocation).
4. Parse input code points; parser state errors (`parse:`) and field-limit
   errors (`limit:`) occur in input scan order; strict checks occur at the
   point the invalid character is seen.
5. Enforce output budget (`size:`), if aggregate accounting reaches
   `MAX_OUTPUT_BYTES`.

This ordering aligns with CPython's constructor-time dialect validation
followed by iteration-time errors; Phase 3 differential tests verified
ordering for combined-invalid cases.

## 4. Writer architecture

- `write_csv` validates the dialect (`dialect:`) and quoting support
  (`value:`) before processing rows. It builds one local output `String`
  (amortized append; no intermediate list of lines) and returns it.
- For each row, for each field (iterating `List[String]` by borrowed
  reference), determine `quoted` and escape decisions according to
  `dialect.quoting`:
  - **Special character set:** delimiter, quotechar (if enabled), escapechar
    (if enabled), `\r`, `\n`, and any code point present in
    `lineterminator`. Membership in `lineterminator` is checked by code-point
    equality (matching CPython's character-search behavior, not substring
    matching).
  - **`QUOTE_MINIMAL`:** quote a field if any special code point occurs;
    embedded quotechar is doubled when `doublequote=True`, otherwise escaped
    with `escapechar`; escapechar itself is escaped; if `escapechar` is absent
    where escaping is required, raise `value:`/`dialect:` error (exact
    category fixed in Phase 2; CPython raises `_csv.Error: need to escape, but
    no escapechar set`).
  - **`QUOTE_ALL`:** same escaping rules, but every field is quoted (including
    empty fields).
  - **`QUOTE_NONE`:** no quotes; each special code point must be prefixed by
    `escapechar`; missing escapechar raises; a single empty field record
    raises `value:`/`parse:` (category to be finalized) matching CPython's
    `single empty field record must be quoted`.
  - **Empty-field handling:** an empty field with delimiter `' '` and
    `skipinitialspace=True` is quoted under modes allowing quotes and raises
    under `QUOTE_NONE` (CPython rule); a row with one empty field is emitted as
    `""` under `QUOTE_MINIMAL`/`QUOTE_ALL`; an empty row `[]` emits only
    `lineterminator`.
- `lineterminator` is appended to every row, including empty rows and rows
  with a custom multi-codepoint/empty terminator. `\r`/`\n` in fields are
  special regardless of `lineterminator`, matching CPython's special set.
- Output size policy: the writer uses incremental checked accounting of exact
  emitted UTF-8 bytes before each append; the parser charges the documented
  structural output estimate when saving fields/rows. Both use
  `checked_output_add`/`checked_output_mul` against `MAX_OUTPUT_BYTES`
  (1 GiB). Checks avoid `Int` overflow and never narrow unchecked. Exceeding
  the guard raises `size:` without appending the rejected output. The guard
  tracks logical output only and does not bound caller input size, container
  capacity, allocator overhead, or process RSS. No real 1 GiB allocation is
  used in tests; arithmetic/guard logic is unit-tested directly.
- Writer does not mutate input rows; failures discard the local output. No
  borrowed slice of input escapes in output.

## 5. Error-handling architecture

- All fallible public functions are `raises`; failures are Mojo `Error` with
  deterministic prefixes from `API_SCOPE.md` (`dialect:`, `parse:`, `limit:`,
  `value:`, `size:`). Error constructors are centralized in private helpers to
  keep messages consistent.
- Internal helpers propagate errors with `raises`; no process-aborting
  indexing is used for ordinary malformed input. Iteration over input strings
  avoids unchecked indexed access; any index used for output/list access is
  preceded by an explicit bounds/limit check.
- CPython exception classes and exact messages are intentionally not
  reproduced; differential testing compares accept/reject and mapped
  categories, plus normalized condition facts where specified in the matrix.

## 6. Memory, allocation, and lifetime notes

- **Input lifetime:** borrowed for the duration of the call; returned fields
  are copies, so callers may drop input immediately after `parse_csv` returns.
- **Output growth:** the writer starts from an empty owned `String` and grows
  it through appends while enforcing checked accounting on emitted UTF-8
  bytes; the parser appends fields to owned rows. `List` capacity/growth was
  probed in Mojo 1.2.0 (`List[UInt8](capacity=n)`, append, nested lists).
  Internal capacity/growth is not precisely predicted in v0.1.0. The Phase 5
  writer precomputes single-codepoint delimiter/quote/escape glyphs and the
  lineterminator glyph list at construction (avoiding per-emission String
  copies) and records whether the lineterminator is CR/LF-only to skip a
  redundant membership scan; see `BENCHMARK_RESULTS.md`.
- **Output guard scope:** `MAX_OUTPUT_BYTES` bounds tracked logical output
  bytes only (exact emitted UTF-8 bytes for the writer; 16-byte per-field and
  per-row structural estimates plus field UTF-8 bytes for the parser). It
  does not cap caller input size, `String`/`List` reservoir capacity,
  allocator metadata, or total process RSS; callers must bound input size.
- **No aliasing/paths through interior pointers:** no unsafe pointer operations
  are used; no `Span` field is stored in public value structs.
- **Potential performance hotspots to measure in Stage 5 (not claims):**
  code-point iteration and per-code-point `String` construction for field
  building/escaping; dialect validation per call; repeated `String` appends;
  `List[List[String]]` overhead for many small rows. A later ASCII/byte fast
  path can be considered only after correctness validation and measurement;
  v0.1.0 remains scalar and correctness-first.

## 7. Parser/writer invariants for Phase 2 review

1. Every returned row/field is terminated/flushed exactly once; no partial
   public row is returned on error.
2. Field-length counter is code-point based and checked before each append.
3. `\r\n` is one terminator outside quotes; `\r`/`\n` inside quotes are literal.
4. `skipinitialspace` only affects `START_FIELD` and only ASCII space.
5. Quoting mode dispatch occurs after dialect validation; mode 2/4/5 gives a
   deterministic unsupported-mode error in v0.1.0.
6. Writer special-character set and empty-field/single-empty-record rules are
   implemented from the verified behavior matrix, not a simplified CSV recipe.
7. All size arithmetic uses checked helpers; no `Int` overflow wraps, no
   unchecked narrowing, and no OOB indexing.
8. No production code imports Python, another CSV implementation, or unrelated
   PyroMojo libraries.


## 8. Phase 2 implementation outcome

- `common.mojo`: constants (`QUOTE_*`, `DEFAULT_FIELD_SIZE_LIMIT`,
  `MAX_OUTPUT_BYTES`, output overhead constants), `checked_output_add`,
  `checked_output_mul`, UTF-8 byte-length/codepoint helpers and unsupported-
  quoting check. `checked_output_add/mul` reject negative values and values
  over 1 GiB before arithmetic that could wrap; Mojo 1.2.0 silent wrapping and
  narrowing were avoided with explicit guards.
- `dialect.mojo`: `Dialect` value struct (defaults/`excel`/`excel_tab`/
  `unix`), `validate()` (code-point count validation, quoting `0..5`,
  quotechar-required check), `get_dialect`, `list_dialects`.
- `parser.mojo`: private `_Parser` with all nine states and private
  `parse_records`. Streams `text.codepoints()`, handles CR/LF/CRLF line
  boundaries with a pending-CR state, flushes fields/rows on EOL, implements
  EOF strict/non-strict behavior, tracks code-point field length before append,
  and tracks estimated output budget. Field building uses `String.append
  (Codepoint)`; saved strings are moved into `List[String]` rows.
- `reader.mojo`: `ReaderOptions` (default 131072, builder) and public
  `parse_csv`; performs dialect validation, quoting-mode support check, then
  parser delegation. No borrowed input view escapes.
- `writer.mojo`: private `_Writer` with two-pass field quote planning plus
  emission, delimiter/escape/quote/newline/lineterminator handling, empty-row
  and single-empty-field rules, space-delimiter behavior, and exact emitted
  UTF-8 output budget accounting; public `write_csv`.
- `__init__.mojo`: exports exactly the approved public API. No Python/FFI,
  pointers, or third-party code.

Testing status: 24 native Mojo tests pass across `test_dialect`,
`test_parser`, `test_writer`, `test_utf8`, and `test_safety`; 23 Python tests
pass (6 Phase 2 smoke + 17 Phase 3 differential/oracle/metamorphic/adversarial)
through the private framed development CLI and exact CPython 3.12.3 oracle;
874 golden cases pass drift check. See
[`DIFFERENTIAL_TESTING.md`](DIFFERENTIAL_TESTING.md) and
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md).
