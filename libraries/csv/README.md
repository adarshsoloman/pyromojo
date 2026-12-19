# CSV (Mojo port)

**Status:** Published 2026-12-20 as source tag `csv-v0.1.0` plus source-only
GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0>). This
directory contains a native, scalar Mojo implementation of the approved
v0.1.0 CSV scope, native Mojo tests, the Phase 3 CPython 3.12.3 oracle/
differential harness with an 874-case golden corpus, the Phase 4 review
records, the Phase 5 benchmark infrastructure/results, and the Phase 6
release-preparation artifacts (changelog, release notes, checklist, and
GitHub release draft). Compatibility results are scoped to the documented
API and intentional deviations; no SIMD optimization is used, and deferred
features remain unimplemented.

- **Target compiler:** Mojo 1.2.0 (`2016d0cd`) at
  `.pixi/envs/default/bin/mojo`, `MODULAR_HOME` set to
  `.pixi/envs/default/share/max`.
- **Behavioral reference:** CPython 3.12.3 `csv` / `_csv` at
  `/usr/bin/python3.12` (PSF-2.0; reference/oracle only, not a runtime
  dependency). Runtime code does not invoke Python or link Python/CPython FFI.
- **Package:** `mojo_csv` under `libraries/csv/mojo/mojo_csv/`.
- **Version:** `v0.1.0`.
- **License:** Apache-2.0 for PyroMojo implementation code (root `LICENSE`).

## Implemented scope (v0.1.0)

Public exports from `mojo_csv` (`libraries/csv/mojo/mojo_csv/__init__.mojo`):

- **Constants:** `QUOTE_MINIMAL = 0`, `QUOTE_ALL = 1`,
  `QUOTE_NONNUMERIC = 2`, `QUOTE_NONE = 3`, `QUOTE_STRINGS = 4`,
  `QUOTE_NOTNULL = 5`, `DEFAULT_FIELD_SIZE_LIMIT = 131072`,
  `MAX_OUTPUT_BYTES = 1073741824` (1 GiB).
- **Types:** `Dialect`, `ReaderOptions`.
- **Functions:** `parse_csv`, `write_csv`, `get_dialect`, `list_dialects`.

Behavior implemented:

- **Dialect:** value struct with `delimiter`, optional `quotechar`
  (`has_quotechar` flag), optional `escapechar` (`has_escapechar` flag),
  `doublequote`, `skipinitialspace`, `lineterminator`, `quoting`, `strict`;
  Excel-compatible defaults; `Dialect.excel()`, `Dialect.excel_tab()`,
  `Dialect.unix()`; `Dialect.validate()` with `dialect:` errors. Single
  Unicode-code-point controls are validated by code-point count (not bytes),
  including multibyte and astral characters.
- **Built-in lookup:** `get_dialect("excel"|"excel-tab"|"unix")` returns a fresh
  value copy; `list_dialects()` returns the three built-in names. Unknown names
  raise `dialect: unknown dialect`. No global mutable dialect registry exists.
- **Reader `parse_csv(text, dialect, options)`:** complete UTF-8 `String` to
  owned `List[List[String]]`; quoted/unquoted fields, doubled quotes,
  `doublequote=False` behavior, escape characters, embedded CR/LF/CRLF inside
  quotes, record terminators `\r`/`\n`/`\r\n` (reader ignores `lineterminator`),
  empty fields and blank-line `[]` rows, `skipinitialspace`, `strict` mode,
  EOF-inside-quote and trailing-escape behavior, and per-call code-point
  `ReaderOptions.field_size_limit` (default 131072; exact limit allowed). The
  parser scans `String.codepoints()` (no OOB input indexing) and builds owned
  fields with `String.append(Codepoint)`.
- **Writer `write_csv(rows, dialect)`:** owned `String` output with delimiter
  joining, `QUOTE_MINIMAL`, `QUOTE_ALL`, and `QUOTE_NONE`; quote doubling or
  escaping; escaping of delimiter/quotechar/escapechar/CR/LF/lineterminator
  characters; empty rows/fields; single-empty-field handling; space-delimiter
  plus `skipinitialspace` empty-field rules; custom/empty line terminators;
  checked `MAX_OUTPUT_BYTES` guard.
- **Errors:** Mojo `Error` with deterministic prefixes `dialect:`, `parse:`,
  `limit:`, `value:`, `size:`. CPython exception classes and exact message text
  are intentionally not reproduced.

Deferred/excluded in v0.1.0 (not advertised as implemented): `DictReader`,
`DictWriter`, `Sniffer`/`has_header`, global `register_dialect`/
`unregister_dialect`, global `field_size_limit()` getter/setter, Python
`None`/numeric/arbitrary-object values, `QUOTE_NONNUMERIC` reader float
conversion and writer type distinctions, `QUOTE_STRINGS`/`QUOTE_NOTNULL` null
semantics, file-object/iterable reader/writer classes, `line_num`, streaming
APIs, Python exception classes/messages, and Python buffer-protocol inputs.
Dialect validation still accepts quoting values `0..5`; `parse_csv`/`write_csv`
reject unsupported modes `2`, `4`, and `5` with `value:` errors.

Intentional deviations: whole UTF-8 `String` input/output instead of Python
file/iterable protocols; `List[String]` rows only; per-call field limit instead
of a process-global setter; built-in-only dialect lookup instead of a mutable
global registry; Mojo `Error` categories instead of Python exceptions; 1 GiB
checked output guard (writer exact emitted UTF-8 byte accounting; parser
estimates 16 bytes per field plus field UTF-8 bytes plus 16 bytes per row).
The guard bounds tracked logical output bytes only; it does not cap caller
input size, `String`/`List` capacity growth, allocator metadata, or total
process memory, so callers must bound input size themselves.

## Quick start (verified with pinned Mojo 1.2.0)

Save the snippet below as a temporary file (for example
`/tmp/csv_example.mojo`), then from the repository root run:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/csv/mojo /tmp/csv_example.mojo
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

Exact default output of `write_csv(rows)` from the example is
`name,note\r\nAda,"first, and foremost"\r\n`.

## Implementation modules

```text
libraries/csv/mojo/mojo_csv/
├── __init__.mojo     # public exports only
├── common.mojo       # constants, checked size arithmetic, Unicode helpers
├── dialect.mojo      # Dialect, validation, built-in dialect helpers
├── parser.mojo       # private nine-state parser and output-row assembly
├── reader.mojo       # ReaderOptions + parse_csv
└── writer.mojo       # write_csv, quoting/escaping, output guard
```

No Python runtime, Python FFI, or third-party CSV implementation is used or
imported by production modules. No unsafe pointer operations are used.

## Native and smoke tests

Pinned toolchain commands from the repository root:

```bash
# Native tests + golden drift check + Python tests through the local runner
.venv/bin/python libraries/csv/tests/run_tests.py

# Golden corpus drift check with exact CPython 3.12.3
/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check

# Individual native tests (example)
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build \
  libraries/csv/tests/mojo/test_parser.mojo \
  -I libraries/csv/mojo -I libraries/csv/tests/mojo -o /tmp/test_parser
/tmp/test_parser

# Python smoke tests only
.venv/bin/python -m pytest -q libraries/csv/tests/python
```

Current Phase 3 result: **24 native Mojo tests pass** across five executables
(`test_dialect` 4, `test_parser` 5, `test_writer` 5, `test_utf8` 4,
`test_safety` 6) and **23 Python tests pass** (6 Phase 2 smoke tests + 17
Phase 3 differential/metamorphic/adversarial tests). The golden corpus has
**874 cases** generated and drift-checked with exact CPython 3.12.3
(`/usr/bin/python3.12`). Differential execution covered **4,654 requests with
0 mismatches** within the approved scope. Tests use a private binary-safe
framed development CLI at `tests/python/cli/csv_cli.mojo` and oracle runner
`tests/python/csv_oracle_runner.py`.

`libraries/csv/pixi.toml` follows per-library conventions and delegates
testing to the root library runner (`test = "python
../../scripts/run_library_tests.py csv"`,
`test-python = "python -m pytest -q tests/python"`); the root `pixi.toml`
exposes the matching `test-csv` task. CSV is also integrated into root
`scripts/run_library_tests.py` and `scripts/run_all_tests.py` (native suite
and exact-CPython-3.12.3 golden-vector drift check), cataloged in the root
`README.md`, and covered by `THIRD_PARTY_NOTICES.md`. The Pixi CLI is
unavailable in this environment (`pixi: not found`); no `pixi.lock` is
committed and no Pixi solve/install/task validation is claimed. Root
integration was validated directly with the pinned toolchain. The v0.1.0
release is published as source tag `csv-v0.1.0` plus GitHub Release on
2026-12-20:
<https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0>
(source-only release; 0 assets).

## Documentation

- [`docs/RECONNAISSANCE.md`](docs/RECONNAISSANCE.md) — Phase 1 CPython 3.12.3
  study, probes, ecosystem and licensing audit.
- [`docs/API_SCOPE.md`](docs/API_SCOPE.md) — frozen v0.1.0 API, defaults,
  implemented behavior, error contract, deferred features, deviations.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — implemented module layout,
  parser state machine, writer, ownership/memory safety, errors.
- [`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md) — CPython
  behavior matrix and Phase 3 differential verification status.
- [`docs/TESTING_STRATEGY.md`](docs/TESTING_STRATEGY.md) — executed Phase 3
  differential strategy and future benchmark plan.
- [`docs/DIFFERENTIAL_TESTING.md`](docs/DIFFERENTIAL_TESTING.md) — Phase 3
  oracle/harness architecture, comparison rules, campaigns, and counts.
- [`docs/GOLDEN_CORPUS.md`](docs/GOLDEN_CORPUS.md) — 874-case golden corpus
  format, coverage, counts, drift policy, and regeneration rules.
- [`docs/COMPATIBILITY_REPORT.md`](docs/COMPATIBILITY_REPORT.md) — executed
  compatibility results, verified categories, and remaining differences.
- [`docs/PHASE_3_REPORT.md`](docs/PHASE_3_REPORT.md) — full Phase 3 execution
  report, validation commands, limitations, and completion decision.
- [`docs/CODE_REVIEW.md`](docs/CODE_REVIEW.md) — Phase 4 engineering review,
  findings severity, and remediation status.
- [`docs/PHASE_4_REPORT.md`](docs/PHASE_4_REPORT.md) — Phase 4 review summary,
  fixes, validation results, and deferred low-severity items.
- [`docs/BENCHMARK_METHODOLOGY.md`](docs/BENCHMARK_METHODOLOGY.md) — Phase 5
  benchmark datasets, correctness gate, timing/RSS methodology, reproducibility.
- [`docs/BENCHMARK_RESULTS.md`](docs/BENCHMARK_RESULTS.md) — Phase 5 parsing,
  writing, scaling, memory, optimization experiments, and limitations.
- [`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md) — full Phase 5 execution
  report, before/after results, modified files, and completion decision.
- [`docs/TOOLCHAIN_FEASIBILITY.md`](docs/TOOLCHAIN_FEASIBILITY.md) — verified
  Mojo 1.2.0 probes and limitations.
- [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) — Phase 2 plan
  and execution outcome.
- [`CHANGELOG.md`](CHANGELOG.md) — v0.1.0 release changelog.
- [`docs/RELEASE_NOTES_v0.1.0.md`](docs/RELEASE_NOTES_v0.1.0.md) — v0.1.0
  release notes, compatibility scope, measured performance, and limitations.
- [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md) — release-readiness
  audit and verified publication record.
- [`docs/GITHUB_RELEASE_DRAFT.md`](docs/GITHUB_RELEASE_DRAFT.md) — published
  GitHub Release description for tag `csv-v0.1.0` (source-only).
- [`docs/PHASE_6_REPORT.md`](docs/PHASE_6_REPORT.md) — full Phase 6
  release-preparation report, verification results, and publication record.

Benchmark infrastructure and machine-readable results are under
[`benchmarks/`](benchmarks/README.md).
