# Compatibility matrix — `csv` v0.1.0 (Phase 3 CPython 3.12.3 differential verified)

Reference oracle: CPython 3.12.3 at `/usr/bin/python3.12` (live-verified in
Phase 1 and used for the executed Phase 3 differential campaign). Phase 3
validation is complete: results and evidence are recorded in
[`COMPATIBILITY_REPORT.md`](COMPATIBILITY_REPORT.md),
[`DIFFERENTIAL_TESTING.md`](DIFFERENTIAL_TESTING.md),
[`GOLDEN_CORPUS.md`](GOLDEN_CORPUS.md), and
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md). Status values in this document are:
**Implemented — CPython 3.12.3 differential verified** — native behavior
matched exact CPython 3.12.3 acceptance/output and documented error categories
within the approved v0.1.0 scope; **Deferred** — not in v0.1.0; **Excluded /
intentional deviation** — deliberately different native API/behavior;
**Python-verified** — behavior observed in CPython 3.12.3.

## 1. API-by-API scope and behavior

| CPython 3.12.3 API | Python-verified behavior / signature | Implemented native v0.1.0 | Status |
|---|---|---|---|
| `reader(csvfile, dialect='excel', **fmtparams)` | Returns iterator of rows (`list[str]`, or `float` for `QUOTE_NONNUMERIC` unquoted fields); attrs `dialect`, `line_num`; `csvfile` iterable of `str` lines, file should use `newline=''`. | `parse_csv(text: String, dialect: Dialect = Dialect(), options: ReaderOptions = ReaderOptions()) raises -> List[List[String]]` | **Implemented — CPython 3.12.3 differential verified** for whole-text core semantics; file/iterable protocol excluded; `line_num` deferred. |
| `writer(csvfile, dialect='excel', **fmtparams)` | Returns writer with `writerow(row)` (iterable; returns file write result) and `writerows(rows)` (returns `None`); attrs `dialect`; non-str values stringified, `None` as empty. | `write_csv(rows: List[List[String]], dialect: Dialect = Dialect()) raises -> String` | **Implemented — CPython 3.12.3 differential verified** for whole-row text writing; file protocol and writerow return value excluded; `List[String]` only (no `None`/numeric objects). |
| `DictReader(f, fieldnames=None, restkey=None, restval=None, dialect='excel', *args, **kwds)` | Lazy header; `fieldnames`, `line_num`; extra fields under `restkey` (default `None`), missing values `restval` (default `None`); blank rows skipped; duplicate header keys last-wins; iterator fieldnames coerced. | None | **Deferred** (needs ordered mapping + null/heterogeneous value model). |
| `DictWriter(f, fieldnames, restval='', extrasaction='raise', dialect='excel', *args, **kwds)` | `writeheader()`; `writerow`/`writerows`; missing keys use `restval`; extras raise `ValueError` or `ignore` (case-insensitive validated); requires fieldnames. | None | **Deferred**. |
| `Dialect` base class / `_csv.Dialect` attributes | Immutable C dialect with `delimiter`, `quotechar`, `escapechar`, `doublequote`, `skipinitialspace`, `lineterminator`, `quoting`, `strict`; Python `Dialect()` base raises `csv.Error`. | `Dialect(Copyable, Movable, ImplicitlyCopyable)` value struct with same attributes plus `has_quotechar`/`has_escapechar` flags, defaults, and `validate()`; mutable value copy semantics. | **Implemented — CPython 3.12.3 differential verified**; immutable-class and base-class errors excluded; validation categories `dialect:`. |
| `excel`, `excel_tab`, `unix_dialect` | Defaults verified: excel `,` `"` no escape `doublequote=True` `skipinitialspace=False` `\r\n` MINIMAL; excel-tab delimiter `\t`; unix `\n`, QUOTE_ALL. Registered names `excel`, `excel-tab`, `unix`. | `Dialect.excel()`, `Dialect.excel_tab()`, `Dialect.unix()` (and `Dialect()` Excel defaults). | **Implemented — CPython 3.12.3 differential verified**; value factories instead of class hierarchy. |
| `register_dialect(name[, dialect[, **fmtparams]])` | Stores/overwrites dialect in process-global registry; name must be str; fmtparams override class/attrs. | None | **Deferred** — Mojo 1.2.0 has no module-level mutable variables; future explicit `DialectRegistry` value type possible. |
| `unregister_dialect(name)` | Deletes registry entry; missing name raises `_csv.Error: unknown dialect`. | None | **Deferred** (same reason). |
| `get_dialect(name)` | Returns immutable `_csv.Dialect` or raises `unknown dialect`. | `get_dialect(name: String) raises -> Dialect` for fixed built-ins only (`excel`, `excel-tab`, `unix`); unknown raises `Error("dialect: unknown dialect")`. | **Implemented — CPython 3.12.3 differential verified** for built-ins; custom names **Deferred**; returns mutable value copy (deviation). |
| `list_dialects()` | Returns registry keys in insertion order (built-ins `['excel','excel-tab','unix']` at import). | `list_dialects() -> List[String]` returning `["excel","excel-tab","unix"]`. | **Implemented — CPython 3.12.3 differential verified** for built-ins; user entries **Deferred**. |
| `field_size_limit([limit])` | Get/set process-global limit; default `131072` code points; exact-int check; negative/0 accepted; applies to reader fields (exact limit allowed; limit+1 `_csv.Error`). | `ReaderOptions.field_size_limit` per call, default `131072`; `DEFAULT_FIELD_SIZE_LIMIT`; checked with `limit:` errors. | **Implemented — CPython 3.12.3 differential verified** per-reader behavior; global getter/setter **Excluded** (no module globals), documented deviation. |
| `QUOTE_*` constants | `QUOTE_MINIMAL=0`, ALL=1, NONNUMERIC=2, NONE=3, STRINGS=4, NOTNULL=5. | Same constants exported. | **Implemented — CPython 3.12.3 differential verified** values. Supported modes 0/1/3; modes 2/4/5 **Deferred**. |
| `Error` exception | Subclass of `Exception`; used for parser/writer/dialect lookup/limit; separate `ValueError`/`TypeError` cases. | Mojo `Error` with categories `dialect:`, `parse:`, `limit:`, `value:`, `size:`. | **Excluded / intentional deviation** (categories mapped, exceptions/messages not reproduced). |
| `Sniffer`, `Sniffer.sniff`, `has_header` | Heuristic regex/type inference; can misdetect (verified single-column sample `"single\nvalue\n"` sniffed delimiter `l`); `has_header` samples up to 20 rows. | None | **Deferred** (non-core heuristic). |
| `__version__` | `"1.0"` | None; package version `0.1.0` in project metadata. | **Excluded** (no Python module emulation). |
| `__doc__`, `__all__` registry etc. | Python module metadata | Native package exports per `__init__.mojo` / `API_SCOPE.md` | Not applicable / native packaging. |
| Legacy Python dynamic coercion / file objects / buffer protocol | Accepts Python iterables/file objects, arbitrary row iterables, `str()` conversion, `None` special cases. | No Python runtime; `String`/nested `List[String]` only. | **Excluded** in v0.1.0; documented deviations. |

## 2. Dialect parameter matrix

| Parameter | CPython 3.12.3 (live/static) | Implemented native | Status |
|---|---|---|---|
| `delimiter` | 1-character string; default `,`; type/length errors `TypeError`; same char as quote/escape accepted. | `String`; exactly 1 Unicode code point (count code points, not bytes); default `,`; invalid raises `dialect:`. | Implemented (Phase 3 CPython 3.12.3 differential verified) for Unicode code-point validation; error class differs (intentional). |
| `quotechar` | 1-character string or `None`; default `"`; `None` + unspecified quoting defaults dialect to `QUOTE_NONE`; `None` + enabled quoting raises `TypeError: quotechar must be set if quoting enabled`. | `has_quotechar: Bool = True` + `String` `quotechar`; when true exactly 1 code point; when false requires `quoting == QUOTE_NONE` or `dialect:` error (no "unspecified" tracking). | Implemented (Phase 3 CPython 3.12.3 differential verified); auto-fallback shorthand is documented deviation. |
| `escapechar` | 1-character string or `None`; default `None`. | `has_escapechar: Bool = False` + `String` escapechar; exactly 1 code point when enabled. | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `doublequote` | Truthy/falsy Python value; default `True`; controls `""` handling and writer quote escaping. | `Bool` default `True`; typed only. | Implemented (Phase 3 CPython 3.12.3 differential verified) semantics; bool coercion excluded. |
| `skipinitialspace` | Truthy/falsy; default `False`; skips ASCII spaces at field start (verified including first field). | `Bool` default `False`; same ASCII-space-only behavior. | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `lineterminator` | String, default `\r\n`; `None` raises TypeError; empty string accepted; writer appends it and considers its characters special; reader ignores it. | `String`, default `\r\n`; empty allowed; same writer/reader split. | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `quoting` | Exact int 0..5; invalid raises TypeError; reader honors QUOTE_NONNUMERIC conversion; actual 3.12.3 reader treats modes 4/5 like non-numeric/string without None conversion. | `Int` default `QUOTE_MINIMAL`; validate 0..5 else `dialect:`; parse/write support 0/1/3; 2/4/5 raise `value:`. | Implemented (Phase 3 CPython 3.12.3 differential verified) core; modes 2/4/5 deferred. |
| `strict` | Truthy/falsy; default `False`; errors only in `AFTER_QUOTE`-style bad-character state and EOF-inside-quote; does not reject quote in unquoted field; `doublequote=False` suppresses after-quote strict error. | `Bool` default `False`; same parser behavior. | Implemented (Phase 3 CPython 3.12.3 differential verified) against quirks in §4. |

## 3. Parser behavior matrix (reader)

All CPython entries below were verified live unless marked static source.

| Input/feature | CPython 3.12.3 behavior | Implemented native `parse_csv` | Status |
|---|---|---|---|
| Empty input `""` | `[]` rows | `[]` | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Single/blank lines | `"\n"` → `[[]]`; `"\n\n"` → `[[], []]`; `"a,b\n"` → `[['a','b']]`; blank line yields empty row `[]` | Same whole-text line semantics; trailing terminator not an extra row | Implemented (Phase 3 CPython 3.12.3 differential verified); exact boundary corpus mandatory. |
| Basic fields | `a,b` → `['a','b']`; `,,\n` → `['','','']`; trailing delimiter adds empty field | Same | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Line endings | `\r`, `\n`, `\r\n` all terminate records; reader ignores `lineterminator`; correctly newline-handled `"a,b\r\rc,d"` → `[['a','b'], [], ['c','d']]` | `\r`, `\n`, and CRLF single terminator; blank lines preserved; same intended sequence | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Quoted fields | `"a,b"`, `"c""d"` (doublequote=True), embedded `\n`/`\r\n` preserved verbatim; `""` → empty | Same code-point content handling | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Quote in unquoted field | `a"b,c` → `['a"b','c']` in strict and non-strict | Same (quote is literal outside quoted state) | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| After closing quote | Non-strict `"a"b,c` → `['ab','c']`; `"a" ,b` → `['a ','b']`; strict raises `_csv.Error` (`',' expected after '"'`); `"a",b` valid strict | Same; strict raises `parse:`; non-strict appends char and continues | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `doublequote=False` | Closing quote ends quoted mode; `"a""b"` → `a"b"`; `"a"x` → `ax`; strict does not raise after quote | Same state transitions; strict suppressed when doublequote false | Implemented (Phase 3 CPython 3.12.3 differential verified); important quirk for tests. |
| Unterminated quote | Non-strict returns accumulated text (including newlines seen in quotes); strict raises `_csv.Error: unexpected end of data` | Same; strict `parse:` | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Escape char | Escapes next char in unquoted/quoted fields; `QUOTE_NONE` reader still honors escape; escaped newline behavior verified (`a\\\nb` → `a\nb`; `a\\\r\nb` → rows `a\r` and `b`; `a\\\rb` → `a\rb`); trailing escape at EOF → literal `\n` appended | Same rules, including EOF newline quirk; exact state coverage included | Implemented (Phase 3 CPython 3.12.3 differential verified); high-risk quirk set. |
| `skipinitialspace` | Skips only ASCII space at field start, including first field; not tabs; quote after spaces enters quoted field | Same | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `QUOTE_NONE` | Quote characters are ordinary data; escape still active | Same | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `QUOTE_NONNUMERIC` | Unquoted non-empty fields converted to Python `float`; quoted fields stay `str`; empty unquoted stays `''`; invalid float `ValueError` | Not implemented; `parse_csv` raises `value:` | **Deferred**; documented deviation. |
| `QUOTE_STRINGS`/`QUOTE_NOTNULL` reader | Live 3.12.3 returned strings/no conversion/`None` despite docs claiming null conversion; only `QUOTE_NONNUMERIC` checked in `_csv.c` reader | Not implemented; `value:` error | **Deferred**; behavior recorded for future work. |
| Field-size limit | Default 131072 code points; exactly limit allowed; limit+1 raises `_csv.Error`; limit checked before append; 0/negative means any non-empty field fails | `ReaderOptions.field_size_limit` same code-point counting/check; raises `limit:` | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Multi-line string passed as one line item | Raises `_csv.Error: new-line character seen in unquoted field ...` due to iterable-of-lines contract | Whole `String` input treats newlines as normal record separators; no chunk-misuse error | **Intentional API difference** (native corresponds to correctly newline-handled stream). |
| Non-`str` input item | `_csv.Error: iterator should return strings, not ...` | Not applicable: native input is typed `String` (compile-time type checking) | Excluded protocol difference. |
| `line_num` | Increments per input line item, including lines inside quoted fields | Not exposed in eager API | **Deferred** with streaming. |

## 4. Writer behavior matrix

| Feature | CPython 3.12.3 behavior (live verified) | Implemented native `write_csv` | Status |
|---|---|---|---|
| Empty rows list | Writes nothing | Returns `""` | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Empty row `[]` | Writes `lineterminator` only (`\r\n` default) | Same | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Basic join | `['a','b']` → `a,b\r\n` (default) | Same | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `QUOTE_MINIMAL` | Quotes field when it contains delimiter, quotechar, escapechar, `\r`, `\n`, or any char of `lineterminator`; doubles quotechar if `doublequote=True`; escapes escapechar; quotes empty single-field record as `""`; empty fields in multi-field records unquoted unless space-delimiter rule | Same | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `QUOTE_ALL` | Quotes every field, including empty; same escaping/doubling rules | Same | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `QUOTE_NONE` | Never quotes; escapes specials with escapechar; error `need to escape, but no escapechar set`; single empty/None field raises `single empty field record must be quoted`; `['','']` → `,\r\n` | Same text-only behavior; errors mapped to `value:`/`parse:` | Implemented (Phase 3 CPython 3.12.3 differential verified); category mapping verified. |
| `QUOTE_NONNUMERIC` | Quotes non-numeric Python values; ints/floats unquoted; strings incl. empty quoted; `None` quoted in probe | Not supported for `List[String]`; raises `value:` | **Deferred**; documented. |
| `QUOTE_STRINGS`/`QUOTE_NOTNULL` | Quote strings/non-None respectively; `None` writes empty; single `None` error for NOTNULL/STRINGS | Not supported; raises `value:` | **Deferred**; documented. |
| Empty single field | Under modes 0/1/2: `['']` and `[None]` → `""\r\n`; under `QUOTE_NONE`: error | Modes 0/1: `['']` → `""` + terminator; mode 3 error; `None` not representable | Implemented (Phase 3 CPython 3.12.3 differential verified); `None` difference documented. |
| Space delimiter + `skipinitialspace=True` | Empty fields must be quoted: modes 0/1/2/4/5 quote empty fields (`"" ""` etc.); `QUOTE_NONE` raises `empty field must be quoted if delimiter is a space and skipinitialspace is true`; `QUOTE_STRINGS`/`NOTNULL` null fields also raise | Same for modes 0/1; mode 3 raises; text-only rows cover empty `''` cases | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| `lineterminator` | Any string including empty/multi-char/custom; appended after every row; each of its characters is treated as special for quoting/escaping; `\r`/`\n` always special | Same membership check per code point; append verbatim | Implemented (Phase 3 CPython 3.12.3 differential verified). |
| Field values | Python non-str converted with `str()`, `None` as empty | `String` fields only; no `str()`/None conversion | **Excluded / v0.1.0 value-model deviation**. |
| `writerow`/`writerows` return | `writerow` returns underlying `write()` result; `writerows` returns `None` | `write_csv` returns serialized `String`; no per-row return or file method | **Intentional API difference**. |
| Output guard | No library-level output cap | `MAX_OUTPUT_BYTES = 1 GiB` with `size:` error/checked arithmetic | **Intentional native safety deviation**. |

## 5. Quirks that must be preserved or explicitly decided

These CPython 3.12.3 observations (live verified) are high-risk for a naive
CSV implementation. They are collected here for golden/differential test
coverage in Phase 2/3:

1. Strict mode rejects `"a"b,c` and `"a" ,b` with `',' expected after '"'`,
   but accepts `"a",b` and does **not** reject a quote inside an unquoted field
   (`a"b,c`).
2. Strict mode raises `unexpected end of data` at EOF inside a quoted field;
   non-strict saves the accumulated content, including embedded newlines.
3. `doublequote=False` changes after-quote behavior: `"a""b"` → `a"b"`, and
   strict mode does not reject `"a"x` / `"a" `.
4. A trailing escape character at EOF contributes a literal newline to the
   field (e.g. `a\` → `'a\n'`); escaped LF/CR behavior differs from ordinary
   line endings (`a\\\nb` vs `a\\\r\nb` vs `a\\\rb`).
5. Blank input lines yield empty rows `[]`; a trailing terminator does not
   add an extra row beyond the line structure.
6. Reader ignores `lineterminator`, but writer uses it and treats each of its
   code points as quoting-triggering/escapable.
7. `skipinitialspace` skips only ASCII spaces, including before the first
   field.
8. Single-empty-field records are quoted (`""`) except under `QUOTE_NONE`
   (error); space delimiter + `skipinitialspace` forces empty fields quoted
   or errors.
9. `QUOTE_NONE` still treats configured `quotechar` as a character requiring
   escaping (observed: `a"b` with escapechar `\` wrote `a\"b`; with
   `quotechar=None` wrote `a"b`).
10. `QUOTE_STRINGS`/`QUOTE_NOTNULL` reader behavior in actual Python 3.12.3
    differs from the 3.12 documentation (no None conversion observed);
    document/verify before implementing later.
11. `QUOTE_NONNUMERIC` reader converts only unquoted non-empty fields to float;
    quoted fields stay strings; invalid floats raise `ValueError`.
12. Dialect validation allows equal delimiter/quotechar/escapechar; empty
    `lineterminator` is valid; `quotechar=None` with unspecified quoting
    defaults to QUOTE_NONE, with enabled quoting raises TypeError.

## 6. Planned intentional deviations summary

See `API_SCOPE.md` §5 for rationale. The main documented differences are:
whole `String` eager API instead of file/iterable streaming protocols; UTF-8
`String` only (no lone surrogates/invalid bytes); `List[String]` rows only (no
Python `None`/numbers/dynamic objects); per-call `field_size_limit` option
instead of global setter; built-in-only dialect lookup instead of mutable
global registry; support only quoting modes 0/1/3; Mojo `Error` categories
instead of Python exception classes/messages; 1 GiB checked output guard; no
`DictReader`/`DictWriter`/`Sniffer`/streaming classes/`line_num` in v0.1.0.

## 7. Phase 3 compatibility claim prerequisites (satisfied)

Completed in Phase 3 before marking rows "differential verified" (evidence
in §9 and [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md)):

1. Build the native package with pinned Mojo 1.2.0 and run native tests.
2. Generate deterministic golden vectors with `/usr/bin/python3.12`
   (exact 3.12.3; no 3.13 fallback) and verify drift checks.
3. Pass seeded randomized valid/malformed differential cases, boundary-size
   tests, round-trip/metamorphic tests, adversarial safety tests, and
   error-category mapping tests.
4. Add regression tests for every discovered implementation defect; never
   weaken expected values to make tests pass.
5. Re-audit this matrix with executed evidence; deferred items remain
   explicitly marked and are not advertised as compatible.


## 8. Phase 2 implementation status (historical; verified in §9)

Implemented in `libraries/csv/mojo/mojo_csv/` and covered by Phase 2 native
tests (`24` tests across 5 executables) and `6` Python smoke tests:

- Public constants, `Dialect` value type and validation, built-in
  `get_dialect`/`list_dialects`, `ReaderOptions`, `parse_csv`, `write_csv`.
- Core parser states/quirks listed in Sections 2–5 (blank lines, CR/LF/CRLF,
  quoted fields, doubled quotes, doublequote=False behavior, escaping, EOF
  escape newline, `skipinitialspace`, strict errors, code-point field limits,
  Unicode single-codepoint controls).
- Writer quoting modes 0/1/3, escaping, empty/single-empty-field/space-
  delimiter rules, custom line terminators, output guard.
- Deferred features in Section 1 remain unimplemented; unsupported quoting
  modes 2/4/5 raise deterministic `value:` errors.

The Phase 2 smoke tests above used hardcoded expectations from a small sample
and did not by themselves establish full CPython compatibility. Phase 3
subsequently executed the golden, randomized, metamorphic, adversarial, and
drift-check campaigns recorded in §9 and in
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md).

## 9. Phase 3 differential verification results (executed)

Environment: pinned Mojo 1.2.0 (`2016d0cd`) and exact CPython 3.12.3 oracle
(`/usr/bin/python3.12`). Test driver `.venv/bin/python` 3.13.14 orchestrated
tests only and never produced expected CSV behavior.

- **Golden corpus:** 874 deterministic CPython 3.12.3 cases (714 handcrafted +
  160 seeded generated). 862 supported-scope cases matched exact native
  output or documented rejection category; 12 unsupported-quoting scope cases
  confirmed native `value:` rejection. Drift check:
  `874 cases, drift check clean`.
- **Seeded randomized differential:** 3,000 operations / 2,700 cases across
  1,200 raw parse, 800 random write, 300 guaranteed-valid write→parse
  workflows, and 400 guaranteed-malformed strict cases; 0 mismatches.
- **Metamorphic differential:** 720 operations covering write→parse
  round-trips, `QUOTE_ALL`/`QUOTE_MINIMAL` parsed equivalence, and
  LF/CR/CRLF/no-trailing equivalence; 0 mismatches; 4 payloads × 5 repeat
  requests byte-identical.
- **Targeted differential:** 40 cases covering default 131072/131073
  field-limit boundaries (ASCII and astral), documented quirks, deferred-mode
  rejection, and dialect validation ordering; all passed.
- **Adversarial:** 20 differential cases plus malformed CLI framing, invalid
  UTF-8 rejection, and post-error request isolation; all passed without crash.
- **Suites:** 24 native Mojo tests pass; 23 Python tests pass (6 smoke + 17
  Phase 3).
- **Production defects found/fixed:** none; no production module changed.
- **Not verified as supported:** deferred features in Section 1 and
  intentional deviations in Section 6 remain outside v0.1.0 compatibility.
- **Pixi:** unavailable (`pixi: not found`); no Pixi validation or lockfile.
