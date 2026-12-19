# PyroMojo CSV v0.1.0

**Release status:** Published 2026-12-20 as source tag `csv-v0.1.0` plus
source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0>; no
assets uploaded).

## Overview

PyroMojo CSV is an independent native Mojo implementation of the approved
v0.1.0 subset of CPython 3.12.3's `csv` standard-library module. It provides
eager CSV parsing and writing with configurable dialects, quoting and escaping,
CR/LF/CRLF handling, Unicode code-point processing, per-call field-size limits,
checked output-size accounting, and deterministic error categories.

The implementation is written in native Mojo under
`libraries/csv/mojo/mojo_csv/`. It does not invoke Python at runtime, use
Python FFI, copy CPython or third-party CSV implementation code, or depend on
another library. Compatibility claims are deliberately scoped to the approved
API and documented limitations; this is **not** full CPython `csv`
compatibility.

## Features

- Native eager CSV reader for UTF-8 `String` input, returning owned
  `List[List[String]]` rows.
- Native writer for `List[List[String]]` rows, returning an owned UTF-8
  `String`.
- Configurable `Dialect` with delimiter, quote character, escape character,
  `doublequote`, `skipinitialspace`, `lineterminator`, `quoting`, and `strict`.
- Built-in `excel`, `excel-tab`, and `unix` dialects through `get_dialect` and
  `list_dialects` (fresh value copies; no mutable global registry).
- Reader support for quoted and unquoted fields, doubled quotes, escape
  characters, `doublequote=False`, embedded newlines in quoted fields, CR/LF/
  CRLF record recognition, empty fields, blank-line empty rows,
  `skipinitialspace`, strict parsing, EOF edge cases, and per-call
  code-point-counted field-size limits.
- Writer support for `QUOTE_MINIMAL`, `QUOTE_ALL`, and `QUOTE_NONE`, quote
  doubling or escaping, empty records and fields, single-empty-field rules,
  space-delimiter behavior, and custom or empty line terminators.
- Unicode-aware dialect validation (single code point including multibyte and
  astral characters) and code-point-based field-size accounting.
- Checked integer arithmetic, explicit bounds validation, and a 1 GiB
  `MAX_OUTPUT_BYTES` guard applied before allocation; no unsafe pointer
  operations.

## Public API

Package: `mojo_csv` under `libraries/csv/mojo/mojo_csv/`.

Constants exported by `__init__.mojo`:

| Constant | Value | v0.1.0 status |
|---|---:|---|
| `QUOTE_MINIMAL` | `0` | Implemented |
| `QUOTE_ALL` | `1` | Implemented |
| `QUOTE_NONNUMERIC` | `2` | Exported; runtime rejected (`value:`) |
| `QUOTE_NONE` | `3` | Implemented |
| `QUOTE_STRINGS` | `4` | Exported; runtime rejected (`value:`) |
| `QUOTE_NOTNULL` | `5` | Exported; runtime rejected (`value:`) |
| `DEFAULT_FIELD_SIZE_LIMIT` | `131072` | Implemented default (code points) |
| `MAX_OUTPUT_BYTES` | `1073741824` | Implemented tracked-output guard (1 GiB) |

Types:

- `Dialect`: `delimiter`, `quotechar` (`has_quotechar`), `escapechar`
  (`has_escapechar`), `doublequote`, `skipinitialspace`, `lineterminator`,
  `quoting`, `strict`; `Dialect.excel()`, `Dialect.excel_tab()`,
  `Dialect.unix()`, and `validate()`.
- `ReaderOptions`: field-size-limit configuration with
  `ReaderOptions.with_field_size_limit(...)`.

Functions:

- `parse_csv(text: String, dialect: Dialect = Dialect(), options: ReaderOptions = ReaderOptions())` → owned `List[List[String]]`
- `write_csv(rows: List[List[String]], dialect: Dialect = Dialect())` → owned `String`
- `get_dialect(name: String)` → `Dialect` (`excel`, `excel-tab`, `unix`)
- `list_dialects()` → built-in dialect names

See [`API_SCOPE.md`](API_SCOPE.md) for exact signatures, defaults, and
validation rules.

## Usage

From the repository root, with the pinned Mojo 1.2.0 compiler:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/csv/mojo app.mojo
```

```mojo
from std.collections import List

from mojo_csv import Dialect, ReaderOptions, parse_csv, write_csv


def main() raises:
    var rows = parse_csv("name,note\r\nAda,\"first, and foremost\"\r\n")
    print(len(rows), rows[1][1])       # 2 first, and foremost
    print(write_csv(rows))             # default \r\n terminator, minimal quoting
    print(write_csv(rows, Dialect.excel_tab()))

    var limited = parse_csv(
        "a,b\n",
        Dialect(),
        ReaderOptions.with_field_size_limit(1),
    )
    print(len(limited), limited[0][1])

    var rows_to_write = List[List[String]]()
    var row = List[String]()
    row.append("x,y")
    row.append("z")
    rows_to_write.append(row^)
    print(write_csv(rows_to_write))    # "x,y",z
```

The default output of `write_csv(rows)` in this example is
`name,note\r\nAda,"first, and foremost"\r\n`.

There is no standalone package artifact (wheel/Conda/`.mojopkg`) for v0.1.0;
this is a source release inside the PyroMojo monorepo. See the
[library README](../README.md) for more examples and testing instructions.

## Supported behavior

### Reader

- Record separation by CR, LF, or CRLF regardless of dialect
  `lineterminator`.
- Quoted fields with embedded delimiters, newlines, and doubled quote
  characters; `doublequote=False` behavior; escape-character handling.
- Empty fields, trailing delimiters, blank lines producing empty rows, and
  quoted trailing empty fields.
- `skipinitialspace` and strict parsing.
- Unterminated quoted fields and trailing escape at EOF follow observed
  CPython 3.12.3 behavior for the supported scope.
- Field-size limit counted in Unicode code points; exact limit accepted.

### Writer

- `QUOTE_MINIMAL`, `QUOTE_ALL`, and `QUOTE_NONE` serialization with configured
  delimiter, quote character, escape character, and line terminator.
- Quote doubling when `doublequote=True`; deterministic `value:` rejection
  when quoting/escaping is required but no usable escape mechanism exists.
- Empty records, empty fields, single-empty-field rules, space-delimiter
  handling, and custom line terminators.
- Checked output-size accounting against `MAX_OUTPUT_BYTES` before allocation.

### Errors

Mojo `Error` values use deterministic prefixes: `dialect:`, `parse:`,
`limit:`, `value:`, and `size:`. Python exception classes and exact exception
message text are intentionally not reproduced.

## Compatibility scope

- **Oracle:** exact CPython 3.12.3 at `/usr/bin/python3.12` (PSF-2.0;
  behavioral reference only, never a runtime dependency).
- **Phase 3 differential validation:** 874 deterministic golden cases generated
  from CPython 3.12.3 (drift check clean) and 4,654 differential requests with
  **0 mismatches**, plus seeded randomized, metamorphic, and adversarial
  campaigns within the approved scope.
- **Current test suite:** 24 native Mojo tests (5 executables) and 23 Python
  tests pass.
- **Compatibility records:** [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md),
  [`COMPATIBILITY_REPORT.md`](COMPATIBILITY_REPORT.md),
  [`DIFFERENTIAL_TESTING.md`](DIFFERENTIAL_TESTING.md), and
  [`GOLDEN_CORPUS.md`](GOLDEN_CORPUS.md).
- **Intentional deviations / boundaries:** eager UTF-8 `String` and
  `List[List[String]]` API instead of Python file/iterable/streaming objects;
  per-call field limit instead of global setter; built-in dialect lookup
  instead of global registration; Mojo error categories instead of Python
  exceptions; tracked 1 GiB output guard; no Python `None`, numeric, or
  heterogeneous values. The guard bounds tracked logical output bytes only,
  not caller input size, allocator overhead, or total process memory.

### Deferred features (not implemented in v0.1.0)

`DictReader`, `DictWriter`, `Sniffer`/`has_header`, global dialect
registration, global field-size setter, `QUOTE_NONNUMERIC` numeric conversion,
`QUOTE_STRINGS`/`QUOTE_NOTNULL` null semantics, Python `None`/numeric/
heterogeneous values, file-object and iterable streaming classes, `line_num`,
Python exception classes/exact messages, and full CPython CSV compatibility.
The constants `QUOTE_NONNUMERIC`, `QUOTE_STRINGS`, and `QUOTE_NOTNULL` are
exported for API completeness but unsupported runtime modes fail with
deterministic `value:` errors.

## Performance summary

Measured against CPython 3.12.3 over **50 deterministic workloads** (23 parse,
27 write; 3 runs each) with exact byte-for-byte correctness validation of a
129,076,169-byte validation stream before timing. Machine-readable results and
methodology are in [`BENCHMARK_RESULTS.md`](BENCHMARK_RESULTS.md) and
[`BENCHMARK_METHODOLOGY.md`](BENCHMARK_METHODOLOGY.md).

| Operation | Workloads | Median speedup | Mojo faster | Notable cases |
|---|---:|---:|---:|---|
| `parse_csv` | 23 | **0.80×** | 6/23 | Up to **2.10×** at 1M mixed rows; 0.41× on long fields |
| `write_csv` | 27 | **1.03×** | 15/27 | 1.06×–1.93× on simple scaling; 0.72× on custom non-newline terminators |
| All | 50 | **0.90×** | 21/50 | Range 0.41×–2.22× |

At 1,000,000 rows, measured process peak RSS was approximately **2.8× lower**
for Mojo parsing (183,756 KiB vs CPython 511,716 KiB) and **1.7× lower** for
writing (216,224 KiB vs CPython 358,260 KiB). The Phase 5 writer optimization
(precomputed glyphs and a CR/LF-only lineterminator fast path) yielded a
1.21× median Mojo writer per-operation gain over baseline while preserving all
compatibility tests.

Performance is strongly workload- and environment-dependent. Values were
recorded on one shared Linux x86-64 host (AMD Ryzen 7 6800H, 16 logical CPUs,
~15 GiB RAM, `powersave` governor) and are not universal speedup claims;
medium-profile parsing and quote/escape/custom-terminator writing remain slower
than CPython.

## Test coverage

```bash
# Native Mojo tests + golden drift check + Python tests
.venv/bin/python libraries/csv/tests/run_tests.py

# Golden corpus drift check with exact CPython 3.12.3
/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check

# Root library-runner integration (pinned Mojo on PATH)
PATH="$PWD/.pixi/envs/default/bin:$PATH" \
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
.venv/bin/python scripts/run_library_tests.py csv

# Python smoke/differential tests only
.venv/bin/python -m pytest -q libraries/csv/tests/python
```

Expected current results: 24 native Mojo tests passed across 5 executables,
`874 cases, drift check clean`, 23 Python tests passed, and
`csv: all tests passed`.

## Toolchain requirements

| Component | Required value |
|---|---|
| Mojo | 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | exact 3.12.3 at `/usr/bin/python3.12` (never 3.13) |
| Python test driver | `.venv/bin/python` (3.13.14; orchestration only) |
| Ruff | `.venv/bin/ruff` 0.17.4 |

Pixi CLI is unavailable in this environment (`pixi: not found`); no
`pixi.lock` is committed and no Pixi solve/install/task validation is claimed.
The system `mojo` executable must not be used.

## License and attribution

- **PyroMojo implementation code:** Apache-2.0 (root [`LICENSE`](../../../LICENSE)).
- **Behavioral reference:** CPython 3.12.3 standard-library `csv` and `_csv`
  (PSF-2.0), used only for tests and behavioral/differential comparison. No
  CPython source code is vendored or copied.
- **Independent implementation:** no third-party Mojo/CSV implementation is
  copied, imported, or used as a dependency.
- **Golden vectors and benchmark data:** derived data recorded from observed
  CPython 3.12.3 behavior; the generated benchmark dataset file is gitignored.
- Full notices: [`THIRD_PARTY_NOTICES.md`](../../../THIRD_PARTY_NOTICES.md).

## Repository and documentation links

- Library overview: [`libraries/csv/README.md`](../README.md)
- Changelog: [`libraries/csv/CHANGELOG.md`](../CHANGELOG.md)
- Release checklist: [`libraries/csv/docs/RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md)
- GitHub release draft: [`libraries/csv/docs/GITHUB_RELEASE_DRAFT.md`](GITHUB_RELEASE_DRAFT.md)
- Phase 6 report: [`libraries/csv/docs/PHASE_6_REPORT.md`](PHASE_6_REPORT.md)
- API scope: [`libraries/csv/docs/API_SCOPE.md`](API_SCOPE.md)
- Architecture: [`libraries/csv/docs/ARCHITECTURE.md`](ARCHITECTURE.md)
- Compatibility report: [`libraries/csv/docs/COMPATIBILITY_REPORT.md`](COMPATIBILITY_REPORT.md)
- Benchmark results: [`libraries/csv/docs/BENCHMARK_RESULTS.md`](BENCHMARK_RESULTS.md)
- GitHub Release: <https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0>
- Repository: <https://github.com/adarshsoloman/pyromojo>

*Published 2026-12-20 as source tag `csv-v0.1.0` plus GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0>).*
