# Compatibility report — `csv` v0.1.0 (Phase 3)

## 1. Executive summary

Phase 3 differential validation against exact **CPython 3.12.3** is complete
for the approved v0.1.0 scope.

- **4,654 differential requests executed; 0 mismatches.**
  - 874 golden cases (including 12 explicit unsupported-mode scope checks);
  - 40 targeted handcrafted differential/scope cases;
  - 3,000 seeded randomized differential operations (2,700 cases; the 300
    valid round-trip cases exercise both write and parse);
  - 720 metamorphic differential operations;
  - 20 adversarial differential cases, plus native-only framing and
    determinism checks.
- **23 Python tests pass** (6 existing smoke + 17 Phase 3) and **24 native
  Mojo tests pass**.
- **874 golden cases, drift check clean** with exact CPython 3.12.3.
- **No native implementation compatibility defects were discovered.** No
  production module was modified in Phase 3.
- Error compatibility is verified at the documented accept/reject and
  deterministic category level; Python exception classes and exact messages
  are intentionally not reproduced.
- Deferred features remain unimplemented and are not advertised as
  compatible: `DictReader`, `DictWriter`, `Sniffer`, global dialect
  registration/unregistration, global `field_size_limit()` setter,
  `QUOTE_NONNUMERIC` conversion, `QUOTE_STRINGS`/`QUOTE_NOTNULL` null
  semantics, Python `None`/numeric/dynamic row values, file/iterable/streaming
  APIs, `line_num`, and Python exception classes/messages.

## 2. Oracle and environment

| Item | Verified value |
|---|---|
| Oracle | `/usr/bin/python3.12` — CPython **3.12.3** (`main, Dec 15 2026, 18:28:39`, GCC 13.3.0) |
| Test driver | `.venv/bin/python` — Python 3.13.14 (pytest/orchestration only; never oracle) |
| Mojo | `.pixi/envs/default/bin/mojo` — **1.2.0 (`2016d0cd`)** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic` x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H, 16 logical CPUs; 14 GiB RAM |
| Pixi CLI | unavailable (`pixi: not found`); no Pixi validation claimed |

Both the oracle runner and golden generator refuse to execute unless
`sys.version_info[:3] == (3, 12, 3)`. The system `mojo` on `PATH` is never
used.

## 3. Verified behavior by category

### 3.1 Public API and constants

- Exported constants `QUOTE_MINIMAL=0`, `QUOTE_ALL=1`, `QUOTE_NONNUMERIC=2`,
  `QUOTE_NONE=3`, `QUOTE_STRINGS=4`, `QUOTE_NOTNULL=5`,
  `DEFAULT_FIELD_SIZE_LIMIT=131072`, `MAX_OUTPUT_BYTES=1073741824` verified by
  native `test_safety` and golden/differential API behavior.
- Built-in dialect values (`excel`, `excel-tab`, `unix`) match CPython 3.12.3
  attributes exactly; `list_dialects()` order matches; unknown/empty/Unicode
  names reject with `dialect:`.
- Dialect validation accepts quoting values 0..5, requires single Unicode
  code points for delimiter and enabled quote/escape controls, and rejects
  missing quotechar with enabled quoting (`dialect:`). Unsupported runtime
  modes 2/4/5 reject with `value:` before processing input.

### 3.2 Reader (`parse_csv`)

All supported reader behavior matched CPython 3.12.3 in output rows or
acceptance/category:

| Area | Status |
|---|---|
| Empty input, blank lines, CR/LF/CRLF, mixed line endings, trailing terminator | Verified |
| Empty fields, trailing delimiters, single/multi-column rows | Verified |
| Quoted fields, embedded delimiter/newline/CR/CRLF, doubled quotes | Verified |
| Quote characters inside unquoted fields tolerated in strict and non-strict | Verified |
| Characters after closing quote: non-strict append, strict `parse:` error | Verified |
| `doublequote=False` transitions and strict suppression | Verified |
| Unterminated quotes: strict `parse:` error, non-strict accumulated content | Verified |
| Escape characters in quoted/unquoted/`QUOTE_NONE` fields | Verified |
| Escaped LF/CR/CRLF state transitions and trailing escape at EOF newline quirk | Verified |
| `skipinitialspace` ASCII-space-only behavior, including first field and quote after spaces | Verified |
| Reader ignores dialect `lineterminator` for record splitting | Verified |
| Custom Unicode/astral/combining single-code-point controls and equal controls | Verified |
| Field-size limit counted in Unicode code points, exact limit allowed, limit+1 rejected as `limit:` | Verified, including default 131072/131073 and astral boundary |
| Dialect configuration and unsupported-mode rejection ordering | Verified |

### 3.3 Writer (`write_csv`)

| Area | Status |
|---|---|
| Empty rows list, empty row, empty fields, single-empty-field record rules | Verified |
| `QUOTE_MINIMAL`, `QUOTE_ALL`, `QUOTE_NONE` exact output bytes | Verified |
| Delimiter/quotechar/escapechar/CR/LF/lineterminator-character handling | Verified |
| Doubled quotes vs `doublequote=False` escape requirement | Verified |
| Missing escapechar and single-empty-field errors mapped to `value:` | Verified |
| Space delimiter + `skipinitialspace` empty-field quoting/error rules | Verified |
| Custom, empty, and multi-character line terminators; terminator code points treated as special | Verified |
| Unicode, astral, combining characters and controls | Verified |
| Output allocation guard (`size:`) via native checked-arithmetic tests; no 1 GiB allocation performed | Verified by native safety tests |

### 3.4 Error categories

| Native prefix | Verified triggers |
|---|---|
| `dialect:` | Invalid delimiter/quote/escape length, quoting outside 0..5, missing quotechar with enabled quoting, unknown dialect name |
| `parse:` | Strict after-quote errors, strict EOF inside quote, syntax/state errors |
| `limit:` | Field exceeds code-point `field_size_limit` |
| `value:` | Unsupported quoting modes 2/4/5; writer missing escapechar; single empty-field record under `QUOTE_NONE`; space-delimiter empty-field error |
| `size:` | Checked output arithmetic boundaries/overflow |

## 4. Confirmed CPython 3.12.3 quirks retained

The differential campaign confirmed the Phase 1 quirks remain matched:

1. Strict mode rejects characters after closing quotes and EOF inside quotes,
   but tolerates quote characters inside unquoted fields.
2. `doublequote=False` changes after-quote transitions and suppresses strict
   after-quote rejection.
3. Trailing escape at EOF appends a literal newline; escaped CR/LF/CRLF paths
   are byte-sensitive and match CPython.
4. Blank input lines produce empty rows; trailing terminators do not add an
   extra row.
5. Reader ignores `lineterminator`; writer uses it and treats its character
   set as special.
6. `skipinitialspace` skips only ASCII space at field start.
7. Single-empty-field records are quoted in modes 0/1 and error in mode 3;
   space delimiter + `skipinitialspace` empty-field rules match.
8. `QUOTE_NONE` still escapes a configured quote character.
9. Dialect validation permits equal control characters; writer/parser quirks
   for those configurations matched CPython outputs and errors.

## 5. Remaining differences and deferred scope

These are deliberate, documented v0.1.0 boundaries, not Phase 3 failures:

- Whole-`String` eager API instead of Python file/iterable streaming
  protocols; no `line_num`.
- UTF-8 `String` only; invalid UTF-8/lone surrogates excluded.
- `List[String]` rows only; no Python `None`, numbers, or arbitrary objects.
- Per-call `ReaderOptions.field_size_limit` instead of Python process-global
  setter.
- Built-in-only `get_dialect`/`list_dialects`; no mutable global registry.
- Supported runtime quoting modes only 0/1/3; constants 2/4/5 exported but
  rejected with `value:`.
- `DictReader`, `DictWriter`, `Sniffer`/`has_header`, streaming classes, and
  Python exception classes/messages excluded/deferred.
- 1 GiB checked output guard is a native safety policy with no CPython
  equivalent.
- Error category prefixes replace Python exception class/message parity.

## 6. Evidence summary

| Suite | Result |
|---|---:|
| Golden corpus | 874/874 cases consistent with CPython 3.12.3 and native outcomes (862 supported matched; 12 unsupported scope rejected with `value:`) |
| Golden drift check | `874 cases, drift check clean` |
| Handcrafted differential | 40/40 cases passed |
| Randomized differential | 3,000/3,000 operations passed (1,200 raw parse, 800 write, 300 valid write+parse workflows, 400 guaranteed malformed) |
| Metamorphic differential | 720/720 operations passed |
| Adversarial differential | 20/20 cases passed plus native framing/error-isolation checks |
| Determinism | 4 request payloads × 5 repetitions byte-identical |
| Native Mojo tests | 24/24 passed (5 executables) |
| Python tests | 23/23 passed |

## 7. Phase 3 decision

**PHASE 3 COMPLETE — READY FOR PHASE 4** (within the documented native scope
and intentional deviations). Do not start Phase 4 without explicit approval.
