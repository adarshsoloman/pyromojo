# CSV (Mojo port)

**Status:** Phase 1 reconnaissance and design complete — **no production code
has been written**. This directory contains the approved Phase 1 design record
for a native Mojo implementation of the text surface of CPython 3.12.3's `csv`
module. Phase 2 requires explicit approval.

- **Target compiler:** Mojo 1.2.0 (`2016d0cd`) at
  `.pixi/envs/default/bin/mojo`.
- **Behavioral reference:** CPython 3.12.3 `csv` / `_csv` at
  `/usr/bin/python3.12` (PSF-2.0; reference and differential-test oracle only,
  never a runtime dependency).
- **Planned package:** `mojo_csv` under `libraries/csv/mojo/mojo_csv/`.
- **Version:** `v0.1.0` (planned).
- **License:** Apache-2.0 for PyroMojo implementation code (root `LICENSE`).

## What this port is planned to be

A native, self-contained Mojo implementation of a deliberately scoped subset of
CPython 3.12.3's `csv` behavior, independently designed from the documented CSV
dialect rules and verified against exact CPython 3.12.3. It will not import
Python, wrap another CSV implementation, copy CPython or third-party source, or
depend on another PyroMojo library.

Planned v0.1.0 scope (details in [`docs/API_SCOPE.md`](docs/API_SCOPE.md)):

- `Dialect` value type with CPython's dialect parameters and defaults
  (`delimiter`, optional `quotechar`, optional `escapechar`, `doublequote`,
  `skipinitialspace`, `lineterminator`, `quoting`, `strict`), plus built-in
  `excel`, `excel-tab`, and `unix` dialect constructors.
- Reader function `parse_csv` from a `String` (UTF-8 text) to
  `List[List[String]]`: quoted/unquoted fields, doubled quotes, escape
  characters, embedded newlines, CR/LF/CRLF line endings, empty fields and
  blank lines, `skipinitialspace`, `strict`, and a per-call field-size limit
  (default 131,072 Unicode code points, matching CPython's default).
- Writer function `write_csv` from `List[List[String]]` to `String`:
  delimiter joining, quoting modes `QUOTE_MINIMAL`, `QUOTE_ALL`, and
  `QUOTE_NONE` (with escaping and CPython's empty-field/empty-record rules),
  configurable line terminators, and checked output allocation.
- Constants `QUOTE_MINIMAL = 0`, `QUOTE_ALL = 1`, `QUOTE_NONNUMERIC = 2`,
  `QUOTE_NONE = 3`, `QUOTE_STRINGS = 4`, `QUOTE_NOTNULL = 5`,
  `DEFAULT_FIELD_SIZE_LIMIT = 131072`, and `MAX_OUTPUT_BYTES = 1073741824`.
- Deterministic Mojo `Error` categories instead of Python exception classes:
  `dialect:`, `parse:`, `limit:`, `value:`, `size:`.

Explicitly deferred or excluded from v0.1.0 (see
[`docs/API_SCOPE.md`](docs/API_SCOPE.md)): `DictReader`/`DictWriter`, `Sniffer`,
process-global dialect registration, `QUOTE_NONNUMERIC` reader numeric
conversion, `QUOTE_STRINGS`/`QUOTE_NOTNULL` null semantics, Python
`None`/numeric/heterogeneous row values, file-object and iterator/streaming
reader/writer classes, and Python exception-class/message parity.

## Phase 1 documents

- [`docs/RECONNAISSANCE.md`](docs/RECONNAISSANCE.md) — verified environment,
  CPython 3.12.3 `csv`/`_csv` study, live behavioral probes, ecosystem and
  licensing audit.
- [`docs/API_SCOPE.md`](docs/API_SCOPE.md) — proposed v0.1.0 public API,
  option defaults, frozen scope matrix, deferred features, intentional
  deviations, and value representation.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — proposed module layout,
  parser state machine, writer design, ownership/memory model, and error
  handling.
- [`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md) — CPython
  3.12.3 behavior versus planned Mojo behavior, observed quirks, status, and
  known deviations.
- [`docs/TESTING_STRATEGY.md`](docs/TESTING_STRATEGY.md) — exact-oracle
  differential testing, golden vectors, randomized/adversarial/property tests,
  and test infrastructure plan.
- [`docs/TOOLCHAIN_FEASIBILITY.md`](docs/TOOLCHAIN_FEASIBILITY.md) — live
  Mojo 1.2.0 probes, verified capabilities, limitations, and design
  consequences.
- [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) — Phase 2
  module-by-module sequence, gates, dependencies, and completion criteria.

## Proposed directory layout (Phase 1 only creates documentation)

```text
libraries/csv/
├── README.md                    # this file (created Phase 1)
├── docs/                        # Phase 1 design documents (created Phase 1)
├── mojo/mojo_csv/               # planned Phase 2 native package
│   ├── __init__.mojo
│   ├── common.mojo
│   ├── dialect.mojo
│   ├── parser.mojo
│   ├── reader.mojo
│   └── writer.mojo
├── tests/
│   ├── mojo/                    # planned native tests
│   ├── python_compat/           # planned CPython 3.12.3 differential harness
│   └── vectors/                 # planned golden vectors/generator
├── benchmarks/                  # planned Phase 5 benchmark suite
└── pixi.toml                    # planned Phase 2 manifest (no lockfile fabricated)
```

No production Mojo modules, tests, manifests, or root-runner changes were
created in Phase 1. Root `README.md`, `pixi.toml`, `scripts/`, and unrelated
libraries remain untouched; the pre-existing `TIMESTAMP.md` modification was
preserved.
