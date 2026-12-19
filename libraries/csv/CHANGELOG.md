# Changelog

All notable changes to the `csv` native Mojo port will be documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and
[Semantic Versioning](https://semver.org/).

## [csv-v0.1.0] — 2026-12-20

Initial native Mojo implementation of the approved v0.1.0 subset of CPython
3.12.3's `csv` module, verified differentially against the exact CPython 3.12.3
oracle and benchmarked on 50 workloads. Released as the `csv-v0.1.0` source
tag plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0>).

### Added

- **Native Mojo package** (`libraries/csv/mojo/mojo_csv/`) with public exports
  in `__init__.mojo`:
  - **Constants:** `QUOTE_MINIMAL = 0`, `QUOTE_ALL = 1`,
    `QUOTE_NONNUMERIC = 2`, `QUOTE_NONE = 3`, `QUOTE_STRINGS = 4`,
    `QUOTE_NOTNULL = 5`, `DEFAULT_FIELD_SIZE_LIMIT = 131072`, and
    `MAX_OUTPUT_BYTES = 1073741824` (1 GiB).
  - **Types:** `Dialect` and `ReaderOptions`.
  - **Functions:** `parse_csv`, `write_csv`, `get_dialect`, and
    `list_dialects`.
- **Dialect configuration:** value struct with `delimiter`, optional
  `quotechar` (`has_quotechar`), optional `escapechar` (`has_escapechar`),
  `doublequote`, `skipinitialspace`, `lineterminator`, `quoting`, and `strict`;
  Excel-compatible defaults; validated single Unicode-code-point controls;
  built-in `excel`, `excel-tab`, and `unix` dialects via `get_dialect` and
  `list_dialects`; no global mutable dialect registry.
- **Reader:** `parse_csv(String, dialect, ReaderOptions)` returning owned
  `List[List[String]]`; quoted and unquoted fields, doubled quotes, escape
  characters, `doublequote=False`, embedded newlines in quoted fields, CR/LF/
  CRLF record handling (reader ignores dialect `lineterminator`), empty fields,
  blank-line empty rows, `skipinitialspace`, strict parsing, per-call
  `field_size_limit` counted in Unicode code points (default 131072, exact
  limit allowed), and documented EOF behavior for unterminated quotes and
  trailing escapes. Uses a nine-state parser over `String.codepoints()`.
- **Writer:** `write_csv(List[List[String]], dialect)` returning an owned
  `String`; configurable delimiter, quote character, escape character,
  `doublequote`, and line terminator; `QUOTE_MINIMAL`, `QUOTE_ALL`, and
  `QUOTE_NONE`; quote doubling and escape-character emission; delimiter/quote/
  escape/CR/LF/line-terminator special-character handling; empty records,
  empty fields, single-empty-field rules, space-delimiter behavior, and
  custom/empty line terminators.
- **Safety and error contract:** checked integer addition/multiplication,
  bounds validation before indexing, verified UTF-8 field construction with
  owned buffers, and a checked 1 GiB `MAX_OUTPUT_BYTES` allocation guard
  applied before output allocation; no unsafe pointer operations, Python
  runtime dependency, Python FFI, or third-party CSV implementation.
  Deterministic Mojo `Error` prefixes: `dialect:`, `parse:`, `limit:`,
  `value:`, `size:`. Unsupported quoting modes `QUOTE_NONNUMERIC`,
  `QUOTE_STRINGS`, and `QUOTE_NOTNULL` are exported but rejected with `value:`
  errors rather than behaving as supported modes.
- **Tests and differential harness:** 24 native Mojo tests across five
  executables (`test_dialect` 4, `test_parser` 5, `test_writer` 5, `test_utf8`
  4, `test_safety` 6), 23 Python smoke/differential tests (6 Phase 2 smoke
  tests plus 17 Phase 3 differential, randomized, metamorphic, and adversarial
  tests), 874 deterministic golden cases generated from exact CPython 3.12.3,
  and a private binary-safe framed development CLI with an independent
  CPython 3.12.3 oracle runner.
- **Benchmark infrastructure and results:** 50 deterministic workloads
  (23 parse, 27 write) with a 129,076,169-byte exact byte-for-byte validation
  stream before timing; baseline, writer-optimization experiment, optimized,
  and process peak-RSS result documents under `benchmarks/`.
- **Documentation:** README, Phase 1–5 design/review/benchmark reports,
  compatibility and golden-corpus records, changelog, release notes, release
  checklist, GitHub release draft, and Phase 6 report.

### Compatibility

- **Reference oracle:** exact CPython 3.12.3 `csv`/`_csv` at
  `/usr/bin/python3.12` (PSF-2.0), used only for tests and behavioral/
  differential comparison, never as a runtime dependency. No CPython source is
  vendored or copied.
- **Verified scope:** all supported v0.1.0 reader, writer, dialect, Unicode,
  field-limit, output-guard, and error-category behavior documented in
  [`docs/API_SCOPE.md`](docs/API_SCOPE.md) and
  [`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md). Phase 3
  executed 874 golden cases (drift check clean), 4,654 differential requests
  with 0 mismatches, and randomized, metamorphic, and adversarial campaigns
  within the approved scope. This is not full Python `csv` compatibility.
- **Intentional deviations:** eager UTF-8 `String` input/output and
  `List[List[String]]` rows instead of Python file/iterable/streaming
  protocols; per-call `ReaderOptions.field_size_limit` instead of a global
  setter; built-in-only dialect lookup instead of global registration;
  deterministic Mojo error categories instead of Python exception classes and
  exact messages; 1 GiB tracked output guard bounds estimated logical output
  bytes only, not caller input size or total process memory.
- **Deferred/excluded in v0.1.0:** `DictReader`, `DictWriter`, `Sniffer`/
  `has_header`, global dialect registration, global field-size setter,
  `QUOTE_NONNUMERIC` conversion, `QUOTE_STRINGS`/`QUOTE_NOTNULL` null
  semantics, Python `None`/numeric/heterogeneous values, file-object and
  streaming APIs, `line_num`, Python exception classes/messages, and full
  CPython `csv` compatibility.

### Performance

Measured against CPython 3.12.3 over 50 deterministic workloads (3 runs each;
details in [`docs/BENCHMARK_RESULTS.md`](docs/BENCHMARK_RESULTS.md)):

- **Correctness gate:** 50/50 workloads matched CPython 3.12.3 exactly
  (129,076,169-byte validation stream) before timing.
- **Parsing:** median speedup **0.80×**; Mojo faster on **6/23** workloads
  (large mixed-row scaling up to **2.10×** at 1,000,000 rows; slower on most
  medium profiles, from 0.41× on long fields to 0.99× on narrow rows).
- **Writing:** median speedup **1.03×** after optimization; Mojo faster on
  **15/27** workloads (simple scaling 1.06×–1.93×; quote/escape-heavy and
  custom non-newline-lineterminator workloads remain 0.72×–0.92×).
- **Writer optimization:** precomputed delimiter/quote/escape/lineterminator
  glyphs and a CR/LF-only lineterminator fast path produced a **1.21×** median
  Mojo writer per-operation gain over baseline while preserving exact output
  and all compatibility tests.
- **Memory:** at 1,000,000 rows, measured process peak RSS was ~**2.8× lower**
  for Mojo parsing (183,756 KiB vs 511,716 KiB) and ~**1.7× lower** for writing
  (216,224 KiB vs 358,260 KiB).
- Performance is workload- and environment-dependent; no universal speedup is
  claimed.

### Testing

- `python libraries/csv/tests/run_tests.py`: 24 native Mojo tests passed,
  874 golden cases drift-check clean, 23 Python tests passed,
  `csv: all tests passed`.
- Root library runner integration (`scripts/run_library_tests.py csv` with the
  pinned Mojo on `PATH`) and static checks (Ruff check/format, Python
  compileall, Markdown local-link validation, whitespace, `git diff --check`)
  verified during Phase 6.
- Toolchain: Mojo 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` with
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; CPython 3.12.3 at
  `/usr/bin/python3.12`; Python 3.13.14 at `.venv/bin/python` for suite
  orchestration only; Ruff 0.17.4.
- Pixi CLI is unavailable in this environment (`pixi: not found`); no
  `pixi.lock` is committed and no Pixi solve/install/task validation is
  claimed.

### Known limitations

- No SIMD or byte-level parser rewrite; parser scalar per-code-point state
  dispatch and `String.append(Codepoint)` field building dominate medium-profile
  parsing costs.
- Writer still performs two passes over each field and custom non-CR/LF line
  terminators still require per-character membership checks.
- Performance results are from one shared laptop run (`powersave` governor,
  recorded load); small differences are subject to run-to-run noise.
- Per-workload allocation counts are not instrumented; peak RSS is process-level
  and the 1 GiB output guard was validated arithmetically, not by allocating
  1 GiB.
- Deferred/excluded APIs listed above are not implemented.
- No standalone packaged distribution artifact (wheel/Conda/`.mojopkg`) exists;
  v0.1.0 is a source release inside the PyroMojo monorepo, published as source
  tag `csv-v0.1.0` plus GitHub Release on 2026-12-20.
