# PyroMojo CSV v0.1.0

**Status:** Prepared GitHub Release draft — **not published**. Publishing
requires explicit authorization at Checkpoint C after the commit/push and tag
checkpoints. Source-only release (no assets uploaded).

Tag: `csv-v0.1.0` · Title: `PyroMojo CSV v0.1.0` · Release type: stable ·
Repository: <https://github.com/adarshsoloman/pyromojo>

## Overview

PyroMojo CSV is an independent native Mojo implementation of the approved
v0.1.0 subset of CPython 3.12.3's `csv` standard-library module. It provides
eager CSV parsing and writing with configurable dialects, quoting and escaping,
CR/LF/CRLF handling, Unicode code-point processing, per-call field-size limits,
checked output-size accounting, and deterministic error categories.

This is a source release inside the PyroMojo monorepo; no standalone package
artifact (wheel/Conda/`.mojopkg`) is published. Compatibility is scoped to the
approved API and documented limitations; this is **not** full CPython `csv`
compatibility.

## Public API

Package: `mojo_csv` (`libraries/csv/mojo/mojo_csv/`).

- **Constants:** `QUOTE_MINIMAL = 0`, `QUOTE_ALL = 1`,
  `QUOTE_NONNUMERIC = 2`, `QUOTE_NONE = 3`, `QUOTE_STRINGS = 4`,
  `QUOTE_NOTNULL = 5`, `DEFAULT_FIELD_SIZE_LIMIT = 131072`,
  `MAX_OUTPUT_BYTES = 1073741824`.
- **Types:** `Dialect`, `ReaderOptions`.
- **Functions:** `parse_csv`, `write_csv`, `get_dialect`, `list_dialects`.
- **Built-in dialects:** `excel`, `excel-tab`, `unix`.
- **Implemented runtime quoting modes:** `QUOTE_MINIMAL`, `QUOTE_ALL`,
  `QUOTE_NONE`. The advanced constants `QUOTE_NONNUMERIC`, `QUOTE_STRINGS`,
  and `QUOTE_NOTNULL` are exported but rejected with deterministic `value:`
  errors.

## Features

- Native Mojo parser and writer with eager UTF-8 `String` /
  `List[List[String]]` APIs; no Python runtime or FFI dependency.
- Quoted/unquoted fields, doubled quotes, escape characters,
  `doublequote=False`, embedded newlines, CR/LF/CRLF record handling, empty
  fields/records, `skipinitialspace`, and strict parsing.
- Code-point-based per-call field-size limit (default 131072) and checked 1 GiB
  tracked output-size guard.
- Writer `QUOTE_MINIMAL`/`QUOTE_ALL`/`QUOTE_NONE` with quote doubling or
  escaping, custom line terminators, empty-field and space-delimiter behavior.
- Deterministic error prefixes: `dialect:`, `parse:`, `limit:`, `value:`,
  `size:`. Python exception classes and exact messages are not reproduced.

## Compatibility

- **Oracle:** exact CPython 3.12.3 at `/usr/bin/python3.12` (PSF-2.0;
  behavioral reference only, never a runtime dependency).
- **Phase 3 differential verification:** 874 golden cases generated from
  CPython 3.12.3 (drift check clean) and 4,654 differential requests with
  **0 mismatches**, plus seeded randomized, metamorphic, and adversarial
  campaigns within the approved scope.
- **Current tests:** 24 native Mojo tests (5 executables), 23 Python tests,
  874 golden cases.

### Deferred features (not implemented in v0.1.0)

`DictReader`, `DictWriter`, `Sniffer`/`has_header`, global dialect
registration, global field-size setter, `QUOTE_NONNUMERIC` numeric conversion,
`QUOTE_STRINGS`/`QUOTE_NOTNULL` null semantics, Python `None`/numeric/
heterogeneous values, file-object/streaming classes, `line_num`, Python
exception classes/exact messages, and full CPython `csv` compatibility.

### Known limitations

- No SIMD or byte-level parser rewrite; medium-profile parsing is slower than
  CPython's C `_csv` parser in several workloads (0.41×–0.99×).
- Writer still scans fields twice; quote/escape-heavy and custom non-newline
  lineterminator workloads remain slower (0.72×–0.92×).
- Performance figures come from one shared Linux x86-64 laptop (`powersave`
  governor, recorded load) and are workload-scoped, not universal speedup
  claims.
- Process peak RSS is measured at process level, not per-allocation; the 1 GiB
  guard bounds tracked logical output bytes only, not caller input or total
  process memory.
- Pixi CLI is unavailable in the development environment; no `pixi.lock` is
  committed and no Pixi solve/install/task validation is claimed.

## Performance summary

50 deterministic workloads (23 parse, 27 write; 3 runs each) validated
byte-for-byte against CPython 3.12.3 before timing (129,076,169-byte validation
stream):

| Operation | Workloads | Median speedup | Mojo faster |
|---|---:|---:|---:|
| `parse_csv` | 23 | 0.80× | 6/23 (up to 2.10× at 1M mixed rows) |
| `write_csv` | 27 | 1.03× | 15/27 (1.06×–1.93× simple scaling) |
| All | 50 | 0.90× | 21/50 |

At 1,000,000 rows, measured peak RSS was ~2.8× lower for Mojo parsing
(183,756 KiB vs 511,716 KiB) and ~1.7× lower for writing (216,224 KiB vs
358,260 KiB). The Phase 5 writer optimization (precomputed glyphs + CR/LF-only
lineterminator fast path) produced a 1.21× median Mojo writer per-operation
gain over baseline while preserving exact compatibility. Full methodology and
caveats: `libraries/csv/docs/BENCHMARK_RESULTS.md` and
`libraries/csv/docs/BENCHMARK_METHODOLOGY.md`.

## Usage

From the repository root with the pinned Mojo 1.2.0 compiler:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/csv/mojo app.mojo
```

```mojo
from std.collections import List
from mojo_csv import Dialect, ReaderOptions, parse_csv, write_csv

def main() raises:
    var rows = parse_csv("name,note\r\nAda,\"first, and foremost\"\r\n")
    print(write_csv(rows))   # name,note\r\nAda,"first, and foremost"\r\n
```

Run the tests:

```bash
.venv/bin/python libraries/csv/tests/run_tests.py

/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check

PATH="$PWD/.pixi/envs/default/bin:$PATH" \
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
.venv/bin/python scripts/run_library_tests.py csv
```

## Toolchain

Mojo 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` with
`MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; exact CPython 3.12.3 at
`/usr/bin/python3.12` for the oracle/golden vectors; Python 3.13.14 at
`.venv/bin/python` for orchestration only; Ruff 0.17.4. The system `mojo`
executable must not be used.

## License and attribution

- **Implementation:** Apache-2.0 (`LICENSE`).
- **Behavioral reference:** CPython 3.12.3 standard-library `csv`/`_csv`
  (PSF-2.0); tests/behavioral comparison only, no CPython source vendored or
  copied.
- **Independent implementation:** no third-party Mojo/CSV implementation is
  copied, imported, or used as a dependency.
- **Notices:** `THIRD_PARTY_NOTICES.md`.

## Links

- Repository: <https://github.com/adarshsoloman/pyromojo>
- Source directory: `libraries/csv/`
- Documentation: `libraries/csv/README.md`
- Changelog: `libraries/csv/CHANGELOG.md`
- Release notes: `libraries/csv/docs/RELEASE_NOTES_v0.1.0.md`
- Compatibility report: `libraries/csv/docs/COMPATIBILITY_REPORT.md`
- Benchmark results: `libraries/csv/docs/BENCHMARK_RESULTS.md`

*Draft — not published. Publication awaits explicit authorization
(Checkpoint C).*
