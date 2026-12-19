# Reconnaissance — CPython 3.12.3 `csv` → native Mojo

> **Historical Phase 1 record.** Phase 2 implemented the native CSV package
> and Phase 3 completed CPython 3.12.3 differential verification. Current
> status and results are in [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md),
> [`COMPATIBILITY_REPORT.md`](COMPATIBILITY_REPORT.md), and (after Phase 4)
> [`CODE_REVIEW.md`](CODE_REVIEW.md)/[`PHASE_4_REPORT.md`](PHASE_4_REPORT.md).

Phase 1 reconnaissance for the PyroMojo `csv` port (Port #12, v0.1.0). This
document records verified environment facts, CPython 3.12.3 behavioral
observations, Mojo ecosystem findings, and licensing conclusions. No
production code was written in Phase 1.

Evidence labels:

- **Verified live** — executed in this checkout on 2026-12-19 using the pinned
  toolchain and `/usr/bin/python3.12`.
- **Static source** — read from the installed CPython 3.12.3 `Lib/csv.py` or
  the pinned upstream `v3.12.3` `Doc/library/csv.rst` / `Modules/_csv.c`.
- **Unverified / planned (at Phase 1)** — design intent for Phase 2; later
  implemented or resolved as recorded in the Phase 2/3 documents.

## 1. Live environment (verified)

| Item | Verified value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main` at `183432d` (`docs(base64): mark v0.1.0 release as published`) |
| Working tree | Only pre-existing `M TIMESTAMP.md`; preserved |
| OS / kernel / arch | Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic`, x86-64 |
| CPU / RAM | AMD Ryzen 7 6800H, 16 logical CPUs; ~14 GiB RAM visible |
| Pinned Mojo | `.pixi/envs/default/bin/mojo` → **`Mojo 1.2.0 (2016d0cd)`** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → **Python 3.12.3** |
| Python driver | `.venv/bin/python` → Python 3.13.14 (pytest/orchestration only) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi CLI | `pixi: not found` — no solve/install/lock validation claimed |
| `mojo` on `PATH` | Potentially 1.0.0; **not used** |

## 2. Repository conventions inspected

- Native packages follow `libraries/<name>/mojo/mojo_<name>/` (for example
  `libraries/base64/mojo/mojo_base64/`, `libraries/struct/mojo/mojo_struct/`).
  The proposed CSV package is `libraries/csv/mojo/mojo_csv/`, package name
  `mojo_csv` to avoid collision with Python's `csv` module.
- Phase 1 design documents live under `libraries/<name>/docs/` for `base64`
  and `struct`; this port follows that convention, with a top-level
  `libraries/csv/README.md`.
- Planned test layout follows `base64`: `tests/mojo/`,
  `tests/python_compat/` (framed Mojo CLI + pytest orchestration), and
  `tests/vectors/` (deterministic CPython 3.12.3 generator + golden JSON).
- Library manifest `pixi.toml` and root runner integration (`scripts/`,
  root `pixi.toml`, root README catalog) are **deferred to Phase 2** and were
  not created/modified in Phase 1. No lockfile was fabricated.
- Error convention in existing ports: Mojo `Error` with deterministic category
  prefixes, not Python exception classes/messages. Allocation and size
  arithmetic are checked before allocation/indexing.

## 3. CPython 3.12.3 implementation structure (static source + live)

`/usr/lib/python3.12/csv.py` is the Python wrapper layer; `_csv` is a builtin
extension (no `__file__`). `csv.__version__` is `"1.0"`. `csv.py` imports
`reader`, `writer`, `Error`, `Dialect`, dialect registry functions,
`field_size_limit`, and quote constants from `_csv`, then defines the
user-facing `Dialect`, `excel`, `excel_tab`, `unix_dialect`, `DictReader`,
`DictWriter`, and `Sniffer` classes.

- `csv.Dialect` is a Python placeholder/subclass wrapper; `_csv.Dialect` is an
  immutable C type with attributes `delimiter`, `quotechar`, `escapechar`,
  `doublequote`, `skipinitialspace`, `lineterminator`, `quoting`, and `strict`.
  `csv.excel`, `csv.excel_tab`, and `csv.unix_dialect` are Python subclasses
  registered under `"excel"`, `"excel-tab"`, and `"unix"` at import time.
- `reader()`/`writer()` are `_csv` builtins taking an iterable/file object and
  a dialect name/class/instance plus keyword overrides.
- `DictReader`/`DictWriter` and `Sniffer` are pure-Python wrappers in `csv.py`
  using the `_csv` reader/writer and regular expressions for sniffing.
- `_csv` holds module state: the dialect registry dictionary (insertion-ordered
  in CPython), the field-size limit (`128 * 1024 = 131072` code points), the
  `Error` type, and reader/writer/dialect C types.
- `line_num` increments once per input line item consumed; a record spanning
  multiple physical lines reports the last line number.

## 4. Public API inventory (verified live)

`csv.__all__`:

```text
QUOTE_MINIMAL, QUOTE_ALL, QUOTE_NONNUMERIC, QUOTE_NONE, QUOTE_STRINGS,
QUOTE_NOTNULL, Error, Dialect, __doc__, excel, excel_tab,
field_size_limit, reader, writer, register_dialect, get_dialect,
list_dialects, Sniffer, unregister_dialect, __version__, DictReader,
DictWriter, unix_dialect
```

Verified constants and defaults:

| Item | Verified value |
|---|---|
| `QUOTE_MINIMAL` | `0` |
| `QUOTE_ALL` | `1` |
| `QUOTE_NONNUMERIC` | `2` |
| `QUOTE_NONE` | `3` |
| `QUOTE_STRINGS` | `4` |
| `QUOTE_NOTNULL` | `5` |
| `field_size_limit()` | `131072` (code points; setter accepts any exact `int`, including `0`/negative) |
| `csv.__version__` | `"1.0"` |
| Registered dialects at import | `['excel', 'excel-tab', 'unix']` |

Dialect defaults (verified live):

| Dialect | delimiter | quotechar | escapechar | doublequote | skipinitialspace | lineterminator | quoting |
|---|---|---|---|---|---|---|---|
| `excel` | `,` | `"` | `None` | `True` | `False` | `\r\n` | `QUOTE_MINIMAL` |
| `excel-tab` | `\t` | `"` | `None` | `True` | `False` | `\r\n` | `QUOTE_MINIMAL` |
| `unix` | `,` | `"` | `None` | `True` | `False` | `\n` | `QUOTE_ALL` |

`strict` defaults to `False` on reader/writer dialects returned by
`_csv.Dialect` (the Python placeholder classes do not define `strict`; `_csv`
accepts a `strict` fmtparam).

### API signatures / behaviors

- `reader(csvfile, dialect='excel', **fmtparams)` → iterator yielding
  `list[str]` (or `float` for unquoted fields with `QUOTE_NONNUMERIC`).
  Attributes: `dialect` (read-only `_csv.Dialect`), `line_num`.
  `csvfile` must be an iterable of `str`; non-`str` items raise
  `_csv.Error` (`iterator should return strings, not ...`). File objects
  should be opened with `newline=''`.
- `writer(csvfile, dialect='excel', **fmtparams)` → object with
  `writerow(row)` (returns the underlying `write()` result; accepts any
  iterable, non-strings converted with `str`, `None` written as empty) and
  `writerows(rows)` (returns `None`), attribute `dialect`.
- `DictReader(f, fieldnames=None, restkey=None, restval=None,
  dialect='excel', *args, **kwds)` — fieldnames may be an iterator (coerced
  to list); lazy header read sets `fieldnames`; rows are `dict`; extra fields
  stored under `restkey` (default `None` key); missing fields filled with
  `restval` (default `None`); `line_num` mirrors reader; blank rows (`[]`)
  are skipped by the row loop; duplicate header names overwrite earlier keys.
  Verified edge: a blank line before the header makes `fieldnames == []` and
  data rows keyed under `None` with the whole row as value.
- `DictWriter(f, fieldnames, restval='', extrasaction='raise',
  dialect='excel', *args, **kwds)` — `extrasaction` lowercased and validated
  to `'raise'`/`'ignore'` (`ValueError` otherwise); `writeheader()` writes
  fieldnames as a row and returns `writerow`'s return; missing keys use
  `restval`; extra keys raise `ValueError` or are ignored.
- `Dialect()` base class: constructing it raises `csv.Error` wrapping
  `_csv` TypeError (e.g. `"delimiter" must be string, not NoneType`).
  Custom subclasses must define dialect attributes and are validated.
- `register_dialect(name[, dialect[, **fmtparams]])` stores/overwrites a
  dialect under a string name; `unregister_dialect(name)`;
  `get_dialect(name)` returns immutable `_csv.Dialect` or raises
  `csv.Error("unknown dialect")`; `list_dialects()` returns registered names.
  Name must be a string; `None` raises TypeError; arbitrary strings (including
  empty/newline in probes) were accepted by `_csv` in 3.12.3.
- `field_size_limit([new_limit])` returns old limit; if set, requires exact
  `int` (`bool`/`float`/`str` raise TypeError); applies globally to all readers
  (counts Unicode code points; field of length exactly limit is allowed,
  limit+1 raises `_csv.Error: field larger than field limit (N)`).
- `Sniffer().sniff(sample, delimiters=None)` returns a `Dialect` subclass;
  `has_header(sample)` uses a type/length heuristic. Both are heuristics and
  can produce false positives/negatives (live probes: comma/semicolon/tab
  detection worked; single-column `"single\nvalue\n"` sniffed delimiter `l`).
- `Error` is a subclass of `Exception` used for CSV parsing/writing/dialect
  errors; some argument validation raises `TypeError`, `ValueError`, or
  `AssertionError` (details below).

## 5. Parsing semantics (live probes + `_csv.c` source)

CPython `_csv.c` implements a state machine with nine parser states:
`START_RECORD`, `START_FIELD`, `ESCAPED_CHAR`, `IN_FIELD`,
`IN_QUOTED_FIELD`, `ESCAPE_IN_QUOTED_FIELD`, `QUOTE_IN_QUOTED_FIELD`,
`EAT_CRNL`, and `AFTER_ESCAPED_CRNL`. Each input iterable element is processed
character-by-character, then an end-of-line sentinel (`EOL`) is processed.

Verified parsing behavior:

- **Basic/empty:** `""` → `[]` rows (no records); `"\n"` → `[[]]`;
  `"\n\n"` → `[[], []]`; `"a,b\n"` → `[['a','b']]`; `"a,b"` (no terminator)
  → `[['a','b']]`; `",,\n"` → `[['','','']]`; `"a,b,\n"` →
  `[['a','b','']]`; `",\n"` → `[['','']]`; a single-column row works.
- **Newlines:** reader hard-codes `\r`, `\n`, and `\r\n` as line endings and
  ignores `dialect.lineterminator`. `\r`, `\n`, and `\r\n` all terminate
  records. A blank line yields an empty row `[]`. With a whole text equivalent
  to a file opened `newline=''`, `"a,b\r\rc,d"` → `[['a','b'], [], ['c','d']]`.
- **Quoting:** `"a,b"` → field `a,b`; `"c""d"` (doublequote=True) → `c"d`;
  quoted fields may contain `\n` or `\r\n` verbatim (e.g.
  `'"a\r\nb",c'` → `[['a\r\nb','c']]`); `""` → empty field.
- **Quote in unquoted field:** `a"b,c` parses as `a"b` / `c` in both strict
  and non-strict modes (no strict error).
- **After closing quote:** non-strict `"a"b,c` → `ab` / `c`;
  `"a" ,b` → `a ` / `b`; strict mode raises `_csv.Error` (`',' expected after
  '"'`) for both. `"a",b` is valid in strict mode. With `doublequote=False`,
  `"a"x` appends `x` to the field and strict mode does **not** raise (the
  strict check only applies when a doubled quote is allowed); `"a""b"` with
  `doublequote=False` → `a"b"` (the quote chars are literals after the closing
  quote).
- **Unterminated quoted field:** non-strict returns the accumulated content
  (including any newline seen inside quotes); strict raises `_csv.Error:
  unexpected end of data` at EOF (e.g. `"abc` / `"a\n`).
- **Escaping:** with `escapechar='\\'`, `a\,b,c` with `QUOTE_NONE` →
  `a,b` / `c`; `"a\"b",c` with `doublequote=False` → `a"b` / `c`; escaped
  characters work in unquoted and quoted fields; a trailing escape character
  at EOF yields a literal newline in the field (`a\` → `[['a\n']]`) — a
  verified CPython 3.12.3 quirk that must be reproduced or explicitly
  documented in Phase 2. Escaped line endings behave specially: `a\\\nb`
  (escape + LF + b) → `[['a\nb']]`; `a\\\r\nb` → `[['a\r'], ['b']]`;
  `a\\\rb` → `[['a\rb']]`.
- **skipinitialspace:** only ASCII space `' '` is skipped at field start
  (including the first field: `" a , b "` with `skipinitialspace=True` →
  `[['a ','b ']]`); quote after skipped spaces starts a quoted field; tabs are
  not skipped.
- **QUOTE_NONE reader:** quote character is literal (`a"b` stays `a"b`);
  escapechar still works.
- **QUOTE_NONNUMERIC reader:** unquoted non-empty fields are converted with
  Python float conversion (`1,2.5` → `[1.0, 2.5]`; `"1",2` → `['1', 2.0]`;
  empty unquoted field stays `''`); invalid float raises `ValueError:
  could not convert string to float: ...`. `1,\\2,3` with escape and
  skipinitialspace cases were probed; escaped unquoted fields are converted if
  the saved field starts unquoted. (Planned deferred in v0.1.0; see
  `API_SCOPE.md`.)
- **QUOTE_STRINGS / QUOTE_NOTNULL reader:** `csv.rst` in 3.12 claims reader
  conversion of empty unquoted fields to `None`; **live CPython 3.12.3
  behavior does not do this**: `quoting=4` and `quoting=5` returned `str`
  values for `a,,b`, `a,"",b`, `1,2` (no `None`, no float conversion). The
  installed `_csv.c` checks only `QUOTE_NONNUMERIC` in the reader
  (`parse_process_char` / `parse_save_field`). The oracle behavior governs any
  later compatibility claims; v0.1.0 defers these modes.
- **Line-chunk error:** passing a single string containing multiple logical
  records (`csv.reader(['a,b\nc,d\n'])`) raises `_csv.Error: new-line
  character seen in unquoted field - do you need to open the file with
  newline=''?` because each iterable item is treated as one line. Passing
  proper line items or `StringIO(..., newline='')` works. The planned native
  whole-string parser models the correctly newline-handled stream, not this
  caller misuse error (documented deviation).
- **Field-size limit:** default `131072` code points; enforced on reader field
  accumulation (`field_len >= limit` before appending a char; exact-limit field
  allowed, limit+1 raises `_csv.Error: field larger than field limit (limit)`).

## 6. Writer semantics (live probes + `_csv.c`)

- `writerow(iterable)` converts non-`str` fields with `str`, writes `None` as
  an empty field, and returns the underlying file's `write()` return value.
  `writerows(rows)` returns `None`. Empty row `[]` writes only the line
  terminator; empty `rows` list emits nothing.
- **Special characters** for a field are: delimiter, quotechar, escapechar,
  `\n`, `\r`, or any character appearing in `lineterminator`.
  - `QUOTE_MINIMAL`: quote the whole field if any special character is
    present; double embedded quotechars when `doublequote=True`, otherwise
    escape with `escapechar`; escapechars themselves are escaped; under
    `QUOTE_NONE`, no quoting occurs and every special character must be
    escaped with `escapechar`.
  - `QUOTE_ALL`: quote every field.
  - `QUOTE_NONE`: never quote; missing escapechar for a special character
    raises `_csv.Error: need to escape, but no escapechar set`; a single
    empty field record raises `_csv.Error: single empty field record must be
    quoted` (also for `None`); `['','']` writes `,`.
  - `QUOTE_NONNUMERIC`: quotes non-numeric Python values (strings including
    `''`/`None` in probe: q2 output was `1,1.5,"2","x","",""` for
    `[1, 1.5, '2', 'x', '', None]`), but the native v0.1.0 string-only row
    model cannot distinguish numbers/None.
  - `QUOTE_STRINGS`/`QUOTE_NOTNULL`: quote strings/non-None respectively;
    `None` writes empty unquoted; single `None`/empty corner raises `single
    empty field record must be quoted` for `None` records; deferred in
    v0.1.0 because native rows are strings only.
- **Single empty field:** under modes other than `QUOTE_NONE`, writerow([''])
  or writerow([None]) outputs `""` (quoted), e.g. `""\r\n`; `['','']`
  outputs `,\r\n`.
- **Space delimiter + skipinitialspace:** when `delimiter == ' '` and
  `skipinitialspace=True`, empty fields must be quoted; with `QUOTE_NONE`
  or null fields in `QUOTE_STRINGS`/`QUOTE_NOTNULL`, writer raises `_csv.Error:
  empty field must be quoted if delimiter is a space and skipinitialspace is
  true`; other modes quote empty fields.
- **Line terminator:** appended verbatim after each record; can be multi-char
  (`END`), custom (`|`), or empty (`""` allowed); fields containing any
  character of it are quoted/escaped. `\r\n` is default. Reader ignores the
  configured terminator (still recognizes `\r`/`\n`).
- **Dialect validation (live):** delimiter must be a 1-character string
  (`''`/`';;'`/None rejected); quotechar/escapechar must be 1-character string
  or `None`; `lineterminator=None` raises `lineterminator must be set`,
  empty string allowed; `quoting` must be exact int `0..5` (`True`/`None`/
  `-1`/`6` raise TypeError); `quotechar=None` with unspecified `quoting`
  defaults dialect to `QUOTE_NONE=3`; `quotechar=None` with enabled quoting
  raises `quotechar must be set if quoting enabled`; bool fields use truthiness
  in Python (native typed `Bool`). Same character allowed for delimiter,
  quotechar, escapechar.
- `writerows` returns `None`; `writerow` returns the write call's result
  (e.g. character count for `StringIO`), not CSV text.

## 7. Dictionary APIs and Sniffer (live probes)

- `DictReader`: verified ordinary header/data, extra fields (`restkey` default
  `None`, list value), short rows (`restval` default `None`), explicit
  `fieldnames` (first row treated as data), duplicate header names (last value
  wins in dict), blank data rows skipped (`while row == []`), iterator
  fieldnames coerced once, `line_num`, and blank-before-header edge producing
  empty fieldnames and `{None: [...]}` rows. `restkey` colliding with a header
  overwrites that key (probe `restkey='a'` produced `{'a': ['3'], 'b': '2'}`).
- `DictWriter`: field order follows `fieldnames`; missing keys use `restval`
  (default `''`); extra keys raise `ValueError: dict contains fields not in
  fieldnames: ...` unless `extrasaction` is `'ignore'` (case-insensitive,
  validated); `writeheader()` writes field names and returns `writerow`
  result. Requires `fieldnames`.
- `Sniffer`: heuristic regex/type analysis in pure Python; not deterministic
  grammar inference. Planned deferred from v0.1.0.

## 8. Error and exception observations (live)

- `_csv.Error` (exposed as `csv.Error`) for syntax/writer/dialect lookup/limit
  failures, including `',' expected after '"'`, `unexpected end of data`,
  `field larger than field limit (N)`, `need to escape, but no escapechar set`,
  `single empty field record must be quoted`, `empty field must be quoted if
  delimiter is a space and skipinitialspace is true`, `unknown dialect`, and
  `iterator should return strings, not ...`.
- `TypeError` for invalid fmtparams/fields types (`"delimiter" must be a
  1-character string`, invalid quoting kwarg message, bad quoting value).
- `ValueError` for `QUOTE_NONNUMERIC` float conversion failures and
  `DictWriter` invalid `extrasaction`/extra fields.
- `field_size_limit` non-exact-int raises `TypeError: limit must be an
  integer`.
- Native design will not reproduce Python exception classes or exact text;
  planned deterministic categories are documented in `API_SCOPE.md`.

## 9. Mojo ecosystem and duplicate-implementation audit

Official Modular Mojo 1.2.0 standard library: inspected the cached compiler
environment (`.pixi/envs/default/lib/mojo/std.mojoc`, `share/max`) and searched
for CSV/delimited APIs; **no official CSV reader/writer module was found**.
Mojo stdlib has string/collection primitives (`String`, `StringSlice`,
`List`, `Dict`, `Span`, `Optional`), not a CSV library. Modular's official
ecosystem therefore does not provide a CSV implementation to reuse or
differentiate from.

Community audit (GitHub repository search `csv language:Mojo`, checked
2026-12-19; metadata via GitHub API; READMEs inspected; no third-party code
copied or used as a dependency):

| Repository | License / status | Functionality and approach | Relevance / influence |
|---|---|---|---|
| [Phelsong/mojo_csv](https://github.com/Phelsong/mojo_csv) | MIT; active (`pushed 2026-12-17`), ~8 MB, 1 star | Pure Mojo CSV library with `CsvReader`/`CsvWriter`, path/string/in-memory input, row/column indexing, dict reader module, threaded parsing; README notes temporary Max dependency for parallelize. Not a CPython-compatible dialect API. | Demonstrates streaming/indexed API and threading; overlaps CSV basics but not CPython dialect compatibility. No code used; design not copied. |
| [amarbaro/mojo-csv](https://github.com/amarbaro/mojo-csv) (moved to [amarbaro/mojo-libs/libs/csv](https://github.com/amarbaro/mojo-libs/tree/main/libs/csv)) | Apache-2.0 plus `LICENSE-PSF` (portions from `Modules/_csv.c`); archived; monorepo active (`pushed 2026-12-13`) | Byte-buffer `Reader(Dialect.excel(), Span(input))` / `write_all`; CPython 3.14 quoting rules; `OwnedField`; unquoted fields view input, quoted/escaped fields use retained row scratch; invalid UTF-8 pass-through; None/empty distinct in STRINGS/NOTNULL; numeric modes validate ASCII floats; controls are bytes; field limit 131072 bytes; excludes file APIs, Sniffer, DictReader/DictWriter, non-byte controls. | Closest scope overlap; informs our separation of dialect/parser/reader/writer, field-limit config, and documented exclusions. **Do not copy**: contains CPython-derived PSF portions and uses a different byte/Unicode model. No dependency or code used. |
| [Mojo-Mania/mm_csv](https://github.com/Mojo-Mania/mm_csv) | MIT; active (`pushed 2026-09-16`), 141 KB, 0 stars | RFC 4180 reader/writer: `CsvBuilder`, `CsvTable` (one-pass indexed field offsets, borrowed `StringSlice` fields, SIMD scan default, 2 GiB document cap), streaming `CsvFields`; single separator, no CPython dialect options. | Useful performance/ownership ideas for later benchmarking/SIMD discussion; API and scope are RFC-4180-oriented, not CPython-compatible. No code used. |
| [Mojo-Mania/mm_csv_gpu](https://github.com/Mojo-Mania/mm_csv_gpu) | MIT; `pushed 2026-09-16`, 101 KB | GPU CSV field scanning (`GpuCsvTable`, `GpuCsvScanner`); device/bandwidth focused. | Out of v0.1.0 scope (no GPU/SIMD; scalar baseline first). No code used. |
| [millfolio/csv.mojo](https://github.com/millfolio/csv.mojo) | Apache-2.0; created 2026-06-11, `pushed 2026-08-29`, 80 KB | Small from-scratch RFC 4180 parser (`parse`, `read`), UTF-8-safe codepoint state machine, embedded commas/newlines, escaped quotes, CRLF/LF, blank lines dropped, unquoted fields trimmed; no dialect/writer API documented. | UTF-8-safe parsing confirms codepoint-level feasibility; fixed behavior differs from CPython (trimming, blank-line dropping, no writer). No code used. |
| [theneth/mojo-16-csv-viewer-filter](https://github.com/theneth/mojo-16-csv-viewer-filter) | No license; 2 KB starter project; created `2026-07-26` | Mojo learning starter for a CSV viewer/filter. | Not a reusable library; no license; excluded from design influence. |
| [mzaks/mojo-csv](https://github.com/mzaks/mojo-csv) | MIT; created 2023-10-27, `pushed 2025-08-03`, 2.6 MB, 54 stars | `CsvBuilder` (column count/names, typed/numeric push, escaping) and `CsvTable` (SIMD tokenization, `get`); RFC 4180-focused; no CPython dialect/quoting parity or recent CPython validation. | Builder API and performance experiments are informative only; not CPython-compatible and stale. No code used. |
| [msaelices/mojo-csv](https://github.com/msaelices/mojo-csv) | MIT; created 2024-09-24, `pushed 2024-10-19`, 480 KB, 2 stars | Early-stage Mojo nightly `reader`/`writer`, dialect module, file-open style API, custom delimiters/quotes/line terminators, validation; `magic`/mojoproject packaging. | Shows CPython-like API feasibility but targets old nightly Mojo and is unmaintained; API/behavior not a compatibility oracle. No code used. |

Additional references: the `mojicians/awesome-mojo` catalog lists Mzaks' CSV
article and related Mojo resources but no official CSV standard-library
module. Key takeaway: multiple community implementations exist, with differing
scope, license, and target Mojo versions; none provides verified CPython
3.12.3 dialect compatibility, so an independently implemented, oracle-verified
port is justified. To avoid duplication and licensing contamination, we use
none of these as a code dependency or copy source.

## 10. Licensing and attribution

- Root `LICENSE` is Apache-2.0; PyroMojo CSV implementation code will be
  Apache-2.0.
- CPython 3.12.3 `csv`/`_csv` are PSF-2.0. They are used only as a behavioral
  and testing oracle; no CPython source code is copied into the implementation.
  Phase 2 must keep any probe/vector generation scripts independent and record
  derived golden data as behavioral observations.
- Community implementations are MIT/Apache-2.0 or unlicensed; none is imported,
  vendored, or copied. `amarbaro/mojo-csv` contains PSF-2.0-derived portions and
  is explicitly excluded from code reuse.
- `THIRD_PARTY_NOTICES.md` currently has no CSV entry (checked in Phase 1);
  Phase 2 release/documentation must add an accurate PSF-2.0 behavioral
  reference notice without claiming copied code. No licensing blocker was
  identified for the planned independent implementation; CSV/ASCII/UTF-8
  format rules used are published/documented standards and observed behavior.
