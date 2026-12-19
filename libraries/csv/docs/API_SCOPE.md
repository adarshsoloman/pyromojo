# API scope — `csv` v0.1.0 native Mojo API (Phase 3 differential verified)

This document records the frozen Phase 1 API design, the Phase 2 native
implementation, and the Phase 3 differential verification status. The
behavioral reference is CPython 3.12.3 `csv`/`_csv` at `/usr/bin/python3.12`;
the executed Phase 3 campaign is recorded in
[`COMPATIBILITY_REPORT.md`](COMPATIBILITY_REPORT.md),
[`DIFFERENTIAL_TESTING.md`](DIFFERENTIAL_TESTING.md),
[`GOLDEN_CORPUS.md`](GOLDEN_CORPUS.md), and
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md). Evidence and limitations remain in
`TOOLCHAIN_FEASIBILITY.md`, `RECONNAISSANCE.md`, and
`COMPATIBILITY_MATRIX.md`.

## 0. Phase 2 implementation status

The approved public API, constants, defaults, and return types below are
implemented in `libraries/csv/mojo/mojo_csv/` (`common`, `dialect`, `parser`,
`reader`, `writer`, `__init__`).

- **Exports:** `QUOTE_MINIMAL`, `QUOTE_ALL`, `QUOTE_NONNUMERIC`, `QUOTE_NONE`,
  `QUOTE_STRINGS`, `QUOTE_NOTNULL`, `DEFAULT_FIELD_SIZE_LIMIT`,
  `MAX_OUTPUT_BYTES`, `Dialect`, `ReaderOptions`, `parse_csv`, `write_csv`,
  `get_dialect`, `list_dialects`. No private parser/writer helpers are
  re-exported.
- **Validation/error order:** `Dialect.validate()` checks quoting range,
  delimiter code-point count, quotechar code-point count (when enabled),
  escapechar code-point count (when enabled), and quotechar-required-for-
  quoting; `parse_csv`/`write_csv` then reject unsupported quoting modes
  `2`/`4`/`5` with `value:` before processing data.
- **Reader:** `parse_csv` scans UTF-8 code points with explicit CR/LF/CRLF line
  handling and EOF finalization; field-size limits count code points and check
  before append (`limit:`). Output budget accounting charges 16 bytes plus the
  field's UTF-8 byte length per saved field and 16 bytes per row (`size:` if
  the estimated aggregate exceeds `MAX_OUTPUT_BYTES`); this is a native safety
  estimate, not exact allocator overhead.
- **Writer:** `write_csv` validates dialect/mode first, computes the quoted /
  escaped decision in a first pass over each field, then emits UTF-8 bytes with
  exact `MAX_OUTPUT_BYTES` byte accounting before each append (`size:`). Errors
  for missing escapechar, empty fields under space delimiter plus
  `skipinitialspace`, and single empty-field records use `value:`.
- **Tests:** 24 native tests across 5 executables and 23 Python tests (6
  Phase 2 smoke + 17 Phase 3 differential/metamorphic/adversarial) pass with
  pinned Mojo 1.2.0 and exact CPython 3.12.3. The development CLI under
  `tests/python/cli/csv_cli.mojo` is test-only and not an exported API.
- **Phase 3 result:** 874 golden cases (drift clean) and 4,654 differential
  requests passed with zero mismatches; no production compatibility defect
  was found and no production module changed. Deferred features in Section 5
  remain unimplemented and unsupported modes raise `value:`. Performance
  benchmarking remains a later phase.

## 1. Design principles

- **Text-native and explicit:** public text is Mojo `String` (UTF-8, validated
  by the Mojo type). Inputs and outputs are owned values; no Python runtime,
  FFI, `str` coercion, or buffer-protocol emulation.
- **Mojo-idiomatic first, CPython-compatible behavior second:** value structs
  (`Dialect`, `ReaderOptions`), normal Mojo ownership/move semantics, explicit
  checked errors, and no process-global mutable state.
- **Deliberate v0.1.0 subset:** core dialect-driven reading and writing are
  included; dynamic Python value types, dictionary wrappers, sniffing,
  streaming/file APIs, global registration, and Python exception classes are
  explicitly deferred or excluded (Section 5).
- **Safety before behavior:** all output-size arithmetic is checked and any
  allocation budget is enforced before allocating; parser bounds and
  field-size limits are validated before indexing/appending; no unsafe
  pointers or unchecked narrowing. Mojo 1.2.0 integer overflow wraps and
  narrowing casts truncate (verified live in `TOOLCHAIN_FEASIBILITY.md`), so
  checks are explicit.
- **Errors are Mojo `Error` values** with deterministic category prefixes;
  CPython exception classes and exact message text are not reproduced.
- **Independent implementation:** no Python import, no `std.csv`/community CSV
  wrapper, no copied CPython or third-party code.

## 2. Public API (implemented v0.1.0 target)

All fallible functions/methods are `raises`; a call can raise Mojo `Error`.
The package root `mojo_csv/__init__.mojo` will export exactly the items below
plus constants.

### 2.1 Constants

```mojo
comptime QUOTE_MINIMAL: Int = 0
comptime QUOTE_ALL: Int = 1
comptime QUOTE_NONNUMERIC: Int = 2
comptime QUOTE_NONE: Int = 3
comptime QUOTE_STRINGS: Int = 4
comptime QUOTE_NOTNULL: Int = 5
comptime DEFAULT_FIELD_SIZE_LIMIT: Int = 131072
comptime MAX_OUTPUT_BYTES: Int = 1073741824   # 1 GiB
```

`QUOTE_*` numeric values match CPython 3.12.3 (verified live).
`QUOTE_NONNUMERIC`, `QUOTE_STRINGS`, and `QUOTE_NOTNULL` are exported for
forward-compatible dialect configuration, but v0.1.0 reader/writer operations
support only `QUOTE_MINIMAL`, `QUOTE_ALL`, and `QUOTE_NONE` and raise
`Error("value: ...")` for the other three (Section 5).

### 2.2 `Dialect`

```mojo
struct Dialect(Copyable, Movable, ImplicitlyCopyable):
    """CSV dialect configuration and validation (value type)."""

    var delimiter: String          # default ",", exactly one Unicode codepoint
    var quotechar: String          # default "\"", used only when has_quotechar
    var has_quotechar: Bool        # default True
    var escapechar: String         # default "", used only when has_escapechar
    var has_escapechar: Bool       # default False
    var doublequote: Bool          # default True
    var skipinitialspace: Bool     # default False
    var lineterminator: String     # default "\r\n" (writer only; reader ignores)
    var quoting: Int               # default QUOTE_MINIMAL
    var strict: Bool               # default False

    def __init__(out self)                    # excel-compatible defaults
    @staticmethod
    def excel() -> Self                       # delimiter ",", lineterminator "\r\n", quoting QUOTE_MINIMAL
    @staticmethod
    def excel_tab() -> Self                   # delimiter "\t", otherwise excel
    @staticmethod
    def unix() -> Self                        # delimiter ",", lineterminator "\n", quoting QUOTE_ALL

    def validate(self) raises                # dialect: on invalid configuration
```

`Dialect()` and `Dialect.excel()` both provide the `excel` defaults:
delimiter `","`, quotechar `"\""`, no escapechar, `doublequote=True`,
`skipinitialspace=False`, lineterminator `"\r\n"`, quoting `QUOTE_MINIMAL`,
`strict=False`. `Dialect.excel_tab()` changes delimiter to `"\t"`.
`Dialect.unix()` changes lineterminator to `"\n"` and quoting to `QUOTE_ALL`.

Validation rules (to be implemented in Phase 2, matching CPython's structural
rules with native typed errors):

- `delimiter` must contain exactly one Unicode code point (byte length alone
  is not sufficient; validation uses `String.codepoints()`).
- If `has_quotechar`, `quotechar` must contain exactly one code point; if
  `has_escapechar`, `escapechar` must contain exactly one code point.
- `lineterminator` may be any `String`, including empty (CPython allows empty;
  `None` is not representable in this typed API).
- `quoting` must be an integer in `0..5`; any other value raises `dialect:`.
- If `has_quotechar=False` and `quoting != QUOTE_NONE`, raise `dialect:`
  (`quotechar must be set if quoting enabled` semantics). Because the native
  struct does not track "unset" quoting, callers omitting the quote character
  must set `quoting = QUOTE_NONE` explicitly; CPython's automatic
  `quotechar=None` → `QUOTE_NONE` shorthand is a documented deviation.
- Boolean fields are typed `Bool` (unlike Python truthiness coercion).
- `quotechar`/`escapechar`/`delimiter` equality is allowed (CPython allows
  it; Phase 2 tests must cover interactions).

Dialect is a mutable value struct during construction; it is copied by value
when passed or stored (verified copy behavior for `Copyable,
ImplicitlyCopyable` structs with `String` fields in Mojo 1.2.0). Public
attempts to change a dialect returned by `get_dialect` affect only the caller's
copy, not any global state.

### 2.3 Dialect helpers

```mojo
def get_dialect(name: String) raises -> Dialect
def list_dialects() -> List[String]
```

- `get_dialect` recognizes the CPython built-in names `"excel"`,
  `"excel-tab"`, and `"unix"` and returns a fresh `Dialect` value; any other
  name raises `Error("dialect: unknown dialect")`. No user-registered names
  exist in v0.1.0.
- `list_dialects` returns `["excel", "excel-tab", "unix"]` in that fixed
  order (insertion/registration order in CPython with built-ins only).
- `register_dialect`/`unregister_dialect` and arbitrary process-global state
  are **deferred**; Mojo 1.2.0 has no module-level mutable variables (verified
  compile probe), and a caller-owned `DialectRegistry` value type can be added
  later without breaking this API.

### 2.4 Reader options and parser

```mojo
struct ReaderOptions(Copyable, Movable, ImplicitlyCopyable):
    var field_size_limit: Int      # default 131072 Unicode code points

    def __init__(out self)         # field_size_limit = 131072
    @staticmethod
    def with_field_size_limit(limit: Int) -> Self

def parse_csv(
    text: String,
    dialect: Dialect = Dialect(),
    options: ReaderOptions = ReaderOptions(),
) raises -> List[List[String]]
```

- `text` is complete UTF-8 CSV text. The parser reads Unicode code points and
  returns owned rows; a row is `List[String]`, and an empty row (`[]`)
  represents a blank input line (CPython reader behavior).
- Empty input `""` returns no rows (`[]`). A trailing line terminator does not
  create a spurious extra row; a trailing blank line does yield an empty row
  as CPython does for line-oriented input (exact boundary behavior is a Phase 2
  differential-test requirement; see `COMPATIBILITY_MATRIX.md`).
- `field_size_limit` is per-call/per-reader state (native deviation from
  CPython's module-global `field_size_limit()`). It counts Unicode code points,
  matching CPython's parser (`Py_UCS4` field length). The default is 131,072.
  Any `Int` is accepted; a non-empty field becomes an error once the limit
  would be exceeded (`field_len >= limit` before append, matching CPython;
  a field of exactly `limit` code points is allowed; 0 or negative limits
  reject any field containing a character). Limit failures raise
  `Error("limit: field larger than field size limit (...)")`.
- The reader ignores `dialect.lineterminator` and recognizes `\r`, `\n`, and
  `\r\n` as record terminators, matching CPython's documented hard-coded
  reader newline behavior.
- Parsing validates `dialect` first (`dialect:` errors), then reads `text`.
  Malformed input behavior in `strict`/non-strict modes follows CPython
  3.12.3 (see `COMPATIBILITY_MATRIX.md`), including the EOF escape-character
  newline quirk and `doublequote=False` strict behavior; parser errors use
  `Error("parse: ...")`.
- Unsupported quoting modes (`QUOTE_NONNUMERIC`, `QUOTE_STRINGS`,
  `QUOTE_NOTNULL`) raise `Error("value: ...")` before parsing/returning rows.
- No variables/rows are returned partially on error; all output is built in
  local buffers and discarded on failure.

### 2.5 Writer

```mojo
def write_csv(
    rows: List[List[String]],
    dialect: Dialect = Dialect(),
) raises -> String
```

- Each row is serialized as fields joined by `delimiter`, with quoting and
  escaping rules selected by `dialect.quoting`, then `dialect.lineterminator`
  appended. An empty row `[]` writes just the line terminator; an empty outer
  `rows` list returns an empty `String`.
- v0.1.0 supports `QUOTE_MINIMAL`, `QUOTE_ALL`, and `QUOTE_NONE` for
  `List[String]` fields; `QUOTE_NONNUMERIC`/`QUOTE_STRINGS`/`QUOTE_NOTNULL`
  raise `value:` (no Python numeric/None distinctions exist in the v0.1.0 row
  model).
- CPython writer corner cases are in scope and must be matched by differential
  tests: special characters include delimiter, quotechar, escapechar, `\r`,
  `\n`, and every code point in `lineterminator`; doubled quotechar when
  `doublequote=True`; escapechar escaping when `QUOTE_NONE` or
  `doublequote=False`; missing escapechar error; single-empty-field record
  (`""`) handling; and the space-delimiter + `skipinitialspace` empty-field
  rule.
- Output size is checked with `MAX_OUTPUT_BYTES` (1 GiB) and checked arithmetic
  before/while building the output; overflow/limit raises `Error("size: ...")`.
  The guard bounds tracked logical output bytes (writer: exact emitted UTF-8;
  parser: documented structural estimate); it is not a cap on caller input
  size, internal container capacity, allocator overhead, or process RSS.
- `writerow` return value of Python file objects is not modeled; `write_csv`
  returns the serialized `String` directly. No file handle is accepted in
  v0.1.0.

### 2.6 Proposed native value/type choices

- **Input:** `String` (UTF-8 text), not `Span[UInt8]`, because CPython's CSV
  API operates on Unicode text, Mojo `String` enforces valid UTF-8, and
  codepoint iteration is available without lossy byte/string conversions.
  `Span[UInt8]` inputs and invalid-UTF-8 byte streams are out of v0.1.0 scope
  (a future byte adapter can validate UTF-8 and call `String(from_utf8=...)`).
- **Output/rows:** owned `List[List[String]]` (the probe verified nested
  lists, row structs, and move semantics in Mojo 1.2.0). No borrowed
  `StringSlice` escapes the parser; fields own their `String` data.
- **Fields:** `String` only in v0.1.0. Python `None`, float/numeric values,
  and heterogeneous rows are not represented; `None` cannot be distinguished
  from the empty string in this row type, so null/numeric quoting modes are
  deferred. A future frozen native value type (`CsvValue` with explicit kind
  and text/number/null payloads) is the planned extension point; it is not
  part of the v0.1.0 API.
- **Streaming/iterators:** eager complete-`String` functions in v0.1.0.
  Mojo 1.2.0 supports custom `__iter__`/`__next__` and origin-parameterized
  span-holding structs (probed), so a streaming `CsvReader`/`CsvWriter` API
  can be added later; it is deferred to avoid lifetime/ownership API breadth
  in the first release.
- **Options/structs:** `Dialect` and `ReaderOptions` are value structs with
  `Copyable, Movable, ImplicitlyCopyable`; optional characters use explicit
  `has_*` flags rather than `Optional[...]` to keep defaults/validation
  explicit and match PyroMojo option-struct conventions.

## 3. Error contract (implemented; categories verified in Phase 3)

Mojo `Error` values with deterministic prefixes; Python exception class/message
parity is not promised.

| Prefix | Meaning | Examples |
|---|---|---|
| `dialect:` | Invalid or unknown dialect configuration/name | two-character delimiter; empty/None quotechar with quoting enabled; quoting outside 0..5; unknown built-in dialect name |
| `parse:` | Malformed CSV input rejected by parser rules | strict character after closing quote; unexpected EOF inside a quoted field in strict mode; invalid record state |
| `limit:` | Field exceeds configured `field_size_limit` | field of length limit+1 code points |
| `value:` | Unsupported/invalid option value for an operation | `QUOTE_NONNUMERIC`/`QUOTE_STRINGS`/`QUOTE_NOTNULL` in v0.1.0 parse/write; invalid builder argument |
| `size:` | Checked size overflow or `MAX_OUTPUT_BYTES` guard | writer output > 1 GiB or arithmetic would overflow |

Internal parser/writer helpers may use a private `buffer:`/`internal:` helper
category, but it must not be reachable from ordinary validated public inputs
and is not a public contract. Diagnostic details (field limit value, offending
code point if useful) may appear after the prefix; no exact Python message text
is required.

## 4. Frozen v0.1.0 scope matrix

Status key: **Required** (v0.1.0 implementation target); **Optional** (may be
implemented only if required for correctness; not promised); **Deferred**
(post-v0.1.0); **Excluded / not suitable** (intentional difference).

| Capability / API | Status | Rationale |
|---|---|---|
| `Dialect` value type + validation + `excel`, `excel-tab`, `unix` defaults | **Required** | Core configuration; verified Mojo struct/codepoint/slice capabilities support it. |
| `get_dialect`/`list_dialects` for built-in names | **Required** | Useful read-only subset; no global mutable state; fixed built-ins verified. |
| `register_dialect`, `unregister_dialect`, arbitrary registry | **Deferred** | Mojo 1.2.0 has no module-level mutable variables; add caller-owned `DialectRegistry` later if needed. |
| Configurable `delimiter`, optional `quotechar`/`escapechar`, `doublequote`, `skipinitialspace`, `lineterminator` (writer), `quoting`, `strict` | **Required** | Core CPython dialect semantics; Unicode single-codepoint controls are supported via codepoint iteration on valid UTF-8 `String`s. |
| `parse_csv` from `String` to `List[List[String]]` | **Required** | Core reader; covers quoted/unquoted, doubled quotes, escapes, embedded newlines, CR/LF/CRLF, empty fields, blank lines, strict mode. |
| `write_csv` from `List[List[String]]` to `String` | **Required** | Core writer; covers quoting modes `QUOTE_MINIMAL`, `QUOTE_ALL`, `QUOTE_NONE`, escaping, empty/space rules, custom line terminators. |
| `field_size_limit` as per-call `ReaderOptions.field_size_limit` (default 131072) | **Required** | Core safety/behavior; per-reader value replaces unavailable global setter; codepoint limit matches CPython parser. |
| `MAX_OUTPUT_BYTES = 1 GiB` and checked size arithmetic | **Required** | Native safety policy bounding tracked logical writer/parser output bytes and arithmetic overflow; does not cap caller input size, container capacity, allocator overhead, or total process RSS. |
| Quoting modes `QUOTE_MINIMAL`, `QUOTE_ALL`, `QUOTE_NONE` | **Required** | Sufficient for core text-only CSV v0.1.0; all CPython text-only edge cases included. |
| `QUOTE_NONNUMERIC` numeric float reader conversion / numeric writer distinctions | **Deferred** | Requires heterogeneous value type and Python float grammar/formatting parity; Python `float()` accepts details not verified in Mojo; avoid silent approximation. Constants exported. |
| `QUOTE_STRINGS` / `QUOTE_NOTNULL` null (`None`) semantics | **Deferred** | Requires distinct null vs empty string field representation; actual CPython 3.12.3 reader behavior was probed and differs from docs; no v0.1.0 row type for null. Constants exported. |
| Python `None`, numeric values, arbitrary Python objects, `str()` conversion | **Excluded / deferred** | Mojo has no Python dynamic objects; v0.1.0 rows are `String` only. A future tagged `CsvValue` can extend this. |
| `DictReader` | **Deferred** | Requires mapping/order semantics, missing/extra field policies, `None`/restkey representation; not needed for core text CSV. |
| `DictWriter` | **Deferred** | Requires mapping lookup/iteration and ordered fieldnames; can be built over `write_csv` later. |
| `Sniffer` / `has_header` | **Deferred** | Heuristic regex/type analysis is non-core and produces false positives; not needed for v0.1.0 compatibility core. |
| `reader()`/`writer()` file-object/iterable factories, streaming `CsvReader`/`CsvWriter`, `line_num` | **Deferred** | Native eager `String`/row API avoids file/iterator protocol; streaming requires ownership/lifetime design; probes confirm feasibility later. |
| Python file objects, iterables/generators, `StringIO`, buffer protocol, `bytes` lines | **Excluded** (v0.1.0) | No Python runtime/protocol; callers pass `String`; invalid UTF-8/bytes not accepted. |
| Python `_csv.Error`/`ValueError`/`TypeError` classes and exact messages | **Excluded** | Replace with Mojo `Error` category prefixes; accept/reject behavior and category mapping tested, not messages. |
| Python module-global `field_size_limit()` getter/setter | **Deferred / not suitable** | Global mutable state unsupported in Mojo 1.2.0 probe; per-call `ReaderOptions` is intentional native equivalent. |
| Exact `csv.__version__ = "1.0"` attribute | **Excluded** | Package version tracked by PyroMojo manifest; no Python module simulation. |

## 5. Intentional deviations from CPython

1. **Whole `String` input/output instead of file/iterator objects.** CPython
   `reader`/`writer` consume/write file-like objects and iterate lines;
   v0.1.0 functions take/return complete `String`/rows. The CPython error for
   passing a multi-line string as one line (`new-line character seen in
   unquoted field`) is not applicable to the native whole-text parser; native
   behavior corresponds to correctly newline-split input.
2. **UTF-8 `String` only.** Lone surrogates and invalid UTF-8 byte streams
   cannot be represented; Mojo `String(from_utf8=...)` rejects invalid bytes
   (verified). Python `str` can contain lone surrogates; unsupported values
   raise/are excluded rather than silently replaced.
3. **String-only rows (`List[String]`).** Python `None`, numbers, arbitrary
   objects and `QUOTE_NONNUMERIC`/`QUOTE_STRINGS`/`QUOTE_NOTNULL` distinctions
   are not represented in v0.1.0; those modes raise `value:` until a tagged
   value type is added. `None` written by Python default modes behaves like an
   empty string for default quoting; that specific case is outside the native
   input model.
4. **Per-call field limit vs module-global setter.** `ReaderOptions.
   field_size_limit` (default 131072 code points) replaces
   `csv.field_size_limit()` global state; unsupported globals are not
   emulated.
5. **Read-only built-in dialect registry.** `get_dialect`/`list_dialects`
   cover built-ins only; `register_dialect`/`unregister_dialect` are deferred
   (no module globals in Mojo 1.2.0); dialect objects are mutable value structs
   rather than immutable `_csv.Dialect` objects.
6. **Quoting modes.** v0.1.0 accepts dialect validation values 0..5 but
   supports only modes 0/1/3 in parse/write; modes 2/4/5 constants are exported
   and rejected with `value:` on use.
7. **Boolean/option types.** Typed `Bool`/`Int`/`String` replace Python
   truthiness/coercion rules (e.g. `doublequote=0` or non-bool objects are not
   accepted). `quotechar=None` shorthand requiring automatic quoting fallback
   is represented by `has_quotechar=False` + `quoting=QUOTE_NONE`; a
   missing quotechar without explicit `QUOTE_NONE` raises `dialect:`.
8. **Errors.** Categories (`dialect:`, `parse:`, `limit:`, `value:`, `size:`)
   replace Python exception classes/messages; exact exception compatibility is
   not claimed.
9. **Allocation guard.** Allocating APIs enforce `MAX_OUTPUT_BYTES = 1 GiB`
   with checked arithmetic on tracked logical output bytes (writer exact
   emitted UTF-8 bytes; parser documented structural estimate). CPython has no
   such library-level cap, and this guard is not a total-memory or input-size
   limit; callers must bound input size.
10. **No streaming/dictionary/heuristic APIs in v0.1.0.** `DictReader`,
    `DictWriter`, `Sniffer`, `line_num`, writer `writerow` return values, and
    file-object factories are deferred/excluded as listed above.

## 6. Questions resolved for Phase 1 and implementation decisions

Resolved design decisions:

- Input/output model: `String` → `List[List[String]]` (parse); `List[List[
  String]]` → `String` (write), with `Dialect`/`ReaderOptions` value structs.
- v0.1.0 includes core reader/writer, dialect defaults/validation, built-in
  dialect lookup, per-call field-size limit, and guarded allocation; defers
  Python dynamic values, dictionary APIs, Sniffer, global registry, and
  streaming.
- Output-size limit: `MAX_OUTPUT_BYTES = 1 GiB`, checked arithmetic only;
  never allocate to test the guard.
- Public `*_into`/append APIs: none in v0.1.0; parser/writer internals may
  use private append helpers and must leave no partially returned public
  result on error.

Open questions to settle with Phase 2 probes/differential evidence:

- Exact row/field aggregation of `MAX_OUTPUT_BYTES` (field UTF-8 bytes plus
  structural accounting) must be fixed before implementation and tested with
  arithmetic probes, not a real 1 GiB allocation.
- Confirm CPython EOF invariants against the whole-String parser for every
  terminal state (quote, escape, escaped CR/LF, trailing delimiter) and codify
  them as golden cases.
- Confirm Unicode single-codepoint dialect controls and multi-codepoint
  `lineterminator` membership matching in native iteration; test astral
  characters and combining marks (codepoint vs grapheme semantics).
- Decide whether `Dialect` mutability needs validation helpers beyond
  `validate()`; ensure failed validation leaves no global/shared state.
- Validate error-category mapping for writer/dialect/parser cases against
  CPython accept/reject outcomes in the differential harness; do not claim
  exception-class parity.


## 7. Phase 2 implementation decisions recorded

- The nine-state parser in `parser.mojo` (state names documented in
  `ARCHITECTURE.md`) was implemented over `String.codepoints()` with explicit
  EOF handling and no sentinel code point. CRLF line handling is performed by
  a pending-CR scanner that injects an end-of-line transition per logical input
  line, matching the verified CPython reader behavior for correctly
  newline-split text.
- Field construction uses `String.append(Codepoint)` directly (`String`
  verified in Phase 1/2 probes), avoiding per-codepoint `String` allocation;
  field content owns its UTF-8 bytes and no input view escapes `parse_csv`.
- Writer quoting uses a two-pass field scan: decide quoted/escape requirements
  (and validate missing escapechar) before appending output bytes. Output byte
  accounting uses checked add helpers and increments by codepoint UTF-8 length;
  no real 1 GiB allocation is performed in tests.
- Parser output budget uses documented native structural estimates (16 bytes
  per field and 16 bytes per row, plus field UTF-8 bytes) because exact Mojo
  allocator overhead is not observable. This is an intentional native guard,
  separate from CPython's lack of an output cap.
- `get_dialect` returns a fresh mutable value copy for the three fixed built-in
  names only; `list_dialects` returns the fixed list. No module-global mutable
  state is used (Mojo 1.2.0 rejects global variables).
- The Python smoke harness lives at `tests/python/` (not `tests/python_compat`)
  as required by the Phase 2 instructions; its CLI is private and development-
  only. Phase 3 added the oracle/differential modules and `tests/vectors/`
  golden corpus under repository conventions (see Phase 3 report).
