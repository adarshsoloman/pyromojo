# Implementation plan — `csv` v0.1.0 (Phase 2 plan)

Phase 1 is complete with documentation only. This plan describes the proposed
Phase 2 implementation work against the frozen scope in `API_SCOPE.md` and
architecture in `ARCHITECTURE.md`; it has not been executed. Phase 2 should
not begin until the design is approved.

## 1. Preconditions and environment

- Pinned toolchain verified live in Phase 1: Mojo **1.2.0 (`2016d0cd`)** at
  `.pixi/envs/default/bin/mojo`, `MODULAR_HOME=.pixi/envs/default/share/max`;
  exact CPython oracle `/usr/bin/python3.12` = **3.12.3**; test driver
  `.venv/bin/python` (3.13.14) for pytest/orchestration only; Ruff 0.17.4.
- `pixi` CLI is unavailable (`pixi: not found`): Phase 2 creates
  `libraries/csv/pixi.toml` following convention but must not fabricate a
  `pixi.lock` or claim Pixi validation. Existing repository `TIMESTAMP.md`
  modification and unrelated files must remain preserved.
- Frozen v0.1.0 API and intentional deviations in `API_SCOPE.md` are
  authoritative; any design change discovered during implementation must be
  documented in `IMPLEMENTATION_NOTES.md` and reflected in API/compatibility
  docs rather than silently applied.
- Root integration (`scripts/run_library_tests.py`, `scripts/run_all_tests.py`,
  root `pixi.toml`, root `README.md`, `THIRD_PARTY_NOTICES.md`) is **not**
  modified in Phase 1. Phase 2 may add the library-level manifest/tests and
  integrate with repository runners following existing conventions, without
  modifying unrelated libraries.

## 2. Module breakdown and dependencies

```text
libraries/csv/mojo/mojo_csv/
├── __init__.mojo     # re-exports public symbols only
├── common.mojo       # constants (QUOTE_*, DEFAULT_FIELD_SIZE_LIMIT, MAX_OUTPUT_BYTES),
│                     # checked add/mul/size helpers, error-message helpers
├── dialect.mojo      # Dialect value struct, defaults/factories, validation,
│                     # get_dialect/list_dialects built-ins
├── parser.mojo       # private 9-state parser over String codepoints,
│                     # field-size accounting, output row assembly
├── reader.mojo       # ReaderOptions value struct + parse_csv public entry
└── writer.mojo       # write_csv public entry, quoting/escaping logic,
                      # line-terminator and space-delimiter rules, size guard
```

Dependency order: `common` → `dialect` → (`parser` → `reader`) and `writer`;
`__init__` imports only public exports. No parser/writer cross-imports; no
dependency on Python, stdlib CSV, or another PyroMojo library. No public
`*_into` functions; internal helpers remain module-private (`_` prefix) and
tested through public APIs or targeted private test seams only if necessary.

## 3. Sequence and gates

### Phase 2a — Scaffold, constants, shared safety, and dialect

1. Create `libraries/csv/mojo/mojo_csv/` with `common.mojo`, `dialect.mojo`,
   `__init__.mojo`, and a minimal compile check.
2. Implement constants and checked arithmetic helpers:
   - `QUOTE_*` values, `DEFAULT_FIELD_SIZE_LIMIT = 131072`,
     `MAX_OUTPUT_BYTES = 1073741824`.
   - Non-negative checked multiply/add helpers with explicit overflow checks
     (do not rely on Mojo `Int` wrap; verified live).
   - Allocation guard helpers that validate before `List`/`String` capacity
     growth.
3. Implement `Dialect`:
   - Default Excel fields and `excel()`, `excel_tab()`, `unix()` factories.
   - Codepoint-count validation for `delimiter`, `quotechar` (when
     `has_quotechar`), `escapechar` (when `has_escapechar`) using
     `String.codepoints()`; `lineterminator` any String; quoting range 0..5;
     `has_quotechar=False` requiring `QUOTE_NONE`; `dialect:` errors with
     deterministic messages.
   - `get_dialect`/`list_dialects` built-ins and unknown-name error.
4. Add native tests:
   `test_dialect.mojo` (defaults/factories, valid/invalid dialect matrix,
   Unicode single-codepoint controls, multibyte rejection, quoting range,
   quotechar flags, dialect copy independence, built-in lookup/unknown error).
5. Compile all modules and run native dialect tests with pinned Mojo.

**Gate 2a:** package compiles; dialect tests pass; no OOB/abort; constants and
error categories match `API_SCOPE.md`.

### Phase 2b — Reader state machine and `parse_csv`

1. Implement private parser in `parser.mojo` using the nine-state design in
   `ARCHITECTURE.md` (independent implementation of observed behavior, not
   copied CPython source):
   - Iterate `text.codepoints()` with explicit EOF sentinel flush.
   - Record/field assembly, delimiter/quote/escape/doublequote/skipinitialspace/
     strict transitions; CR/LF/CRLF handling and blank-line `[]` rows;
     embedded newlines in quotes; quoted/unquoted/escape edge behavior.
   - Code-point field-size accounting checked before append (`limit:`),
     including negative/zero limits, exact boundary, Unicode content.
   - Error propagation with `parse:`/`limit:` categories; no partial public
     rows on error.
2. Implement `ReaderOptions` + `parse_csv` in `reader.mojo`:
   - Validate dialect first (`dialect:`), reject unsupported quoting modes
     (`value:`), then parse. Ensure deterministic validation ordering.
   - Enforce checked output budget (`size:`) without unbounded allocation.
   - Return `List[List[String]]`; no input mutation; no borrowed views escape.
3. Add native tests `test_parser.mojo` covering:
   - Empty input, blank lines (`\n`, `\r\n`, `\r`), trailing/no trailing
     terminator, mixed line endings, basic fields/trailing delimiters.
   - Quoted fields, doubled quotes, `doublequote=False`, quotes in unquoted
     fields, after-quote characters non-strict/strict, unterminated quotes,
     strict EOF errors.
   - Escape characters (normal, before delimiter/quote/newline/CR/EOF),
     escaped newline state transitions, trailing escape EOF newline quirk,
     `QUOTE_NONE` reader behavior.
   - `skipinitialspace` spaces/tabs/first-field/quoted-after-space.
   - Custom and Unicode single-codepoint delimiters/quote/escape; custom
     `lineterminator` ignored by reader; strict/non-strict acceptance matrix.
   - Field-limit boundaries (0, negative, exact, limit+1, codepoints vs bytes),
     dialect errors, unsupported modes, failure leaves no partial result.
4. Compile and run native reader tests.

**Gate 2b:** native parser tests pass across core semantics and edge quirks;
at least a representative CPython 3.12.3 comparison is available in the
harness before moving on (full campaign deferred to Phase 3).

### Phase 2c — Writer (`write_csv`)

1. Implement `write_csv(rows, dialect)` in `writer.mojo`:
   - Validate dialect/mode before writing (`dialect:`/`value:`).
   - Build output using bounded/checked capacity estimation and checked size
     accounting (`size:`); no overflow or unchecked narrowing; no partial
     public result on error.
   - Emit rows with delimiter joining; quote/escape decisions for
     `QUOTE_MINIMAL`, `QUOTE_ALL`, `QUOTE_NONE` matching verified CPython
     rules: special-character set, doublequote doubling, escapechar escaping,
     missing escapechar errors, single-empty-field quoting/error, empty row
     line terminator, space delimiter + `skipinitialspace` empty-field rule,
     custom/empty/multi-codepoint lineterminators, Unicode content/controls.
2. Add native tests `test_writer.mojo`:
   - Empty rows/rows with empty fields/single/multiple fields; all supported
     modes; special characters; quote/escape combinations; `doublequote`
     true/false; `QUOTE_NONE` with/without escapechar; empty field rules;
     space delimiter + skipinitialspace; custom line terminators (including
     chars in fields and empty terminator); Unicode fields and control chars;
     invalid dialect/mode errors; size helper/guard arithmetic probes without
     allocating 1 GiB.
3. Add simple native round-trip tests (`parse_csv(write_csv(rows))`) for
   representative supported dialects/rows; full property testing planned for
   Phase 3.

**Gate 2c:** native writer/round-trip tests pass; writer behavior agrees with
all Phase 1 reference probe cases; no unchecked arithmetic/OOB paths.

### Phase 2d — Python compatibility harness and golden corpus (Stage 2 scope)

1. Create `tests/python_compat/` following `base64`/`struct` conventions:
   - `cli/csv_cli.mojo`: framed binary-safe CLI with opcodes for `parse_csv`,
     `write_csv`, `get_dialect`, `list_dialects`; encodes dialect/options and
     UTF-8 payloads with length prefixes; emits exact rows/string or
     error-category frames; rejects malformed frames without crashing.
   - `support/oracle.py`: enforce `/usr/bin/python3.12` == `3.12.3`; execute
     only that interpreter for CPython behavior.
   - `support/serialization.py`, `mojo_runner.py`, `reference_runner.py`,
     `campaign.py`, `generators.py`, `reproduce.py`.
   - `conftest.py` and initial pytest files: `test_environment.py`,
     `test_harness.py`, `test_golden_vectors.py`, `test_differential.py`,
     `test_roundtrip.py`, error-category checks, and smoke regressions.
2. Create `tests/vectors/generate_vectors.py` requiring exact CPython 3.12.3,
   generating deterministic golden JSON covering the Phase 1 matrix
   categories with representative/boundary/edge cases; support `--check`
   drift validation. Commit the generated corpus (data observations only);
   never copy CPython source.
3. Create `libraries/csv/pixi.toml` following repository convention (pinned
   Python 3.12.3, Mojo 1.2.0, pytest, `test`/`test-python` tasks) **without**
   a fabricated lockfile; document Pixi unavailability.
4. Integrate the library with root runner files only after library tests
   compile/pass, following existing repository convention and preserving
   unrelated working-tree changes. Do not modify unrelated libraries.
5. Run initial validation (Phase 2 completion gates):
   - compile all production modules with pinned Mojo 1.2.0;
   - native Mojo tests pass;
   - pytest harness smoke/differential/golden tests pass;
   - golden `--check` clean with exact CPython 3.12.3;
   - Ruff check/format, Python compileall, Markdown local links, whitespace
     check, `git diff --check`;
   - document actual counts/results and any limitations. Do not claim full
     CPython compatibility yet (Phase 3 differential campaign is later).

**Gate 2d:** Phase 2 completed implementation, native tests, initial
differential harness/golden vectors, manifest/integration, and documentation
consistent with frozen scope; no unimplemented feature advertised.

## 4. Documentation deliverables for Phase 2

- `libraries/csv/IMPLEMENTATION_NOTES.md` — implemented modules, public API,
  internal algorithms/state table, ownership/bounds/error behavior, allocation
  policy, deviations from Phase 1 design, limitations.
- `libraries/csv/README.md` — status, installation/usage examples that compile
  with pinned Mojo, supported scope, options/defaults, errors, limitations.
- Update design docs where implementation makes decisions concrete; do not
  erase Phase 1 research (retain historical labels).
- `THIRD_PARTY_NOTICES.md` Base64-style notice for CSV CPython PSF-2.0
  behavioral reference only; no copied source; no third-party Mojo code.
- Library `pixi.toml` and, when authorized, root README catalog entry and
  test-runner integration.

## 5. Risks and unresolved implementation questions

1. **Parser edge semantics:** EOF/escape/CRLF/doublequote/strict combinations
   are numerous; implement from the verified behavior matrix and immediately
   compare against CPython 3.12.3 for every probe case. Golden/differential
   tests catch hidden assumptions.
2. **Field-builder performance/semantics:** per-codepoint `String` appends may
   allocate; the exact UTF-8 append primitive should be chosen with a small
   probe. Correctness/ownership first; no SIMD/optimization in Phase 2.
3. **Output guard accounting:** define and test aggregate `MAX_OUTPUT_BYTES`
   accounting (writer exact/upper-bound; parser field bytes + bounded row/field
   accounting) without a real 1 GiB test allocation.
4. **Unicode edge cases:** `String` rejects invalid UTF-8/lone surrogates;
   codepoint iteration for astral characters/combining marks and
   multi-codepoint lineterminator membership must be verified in Phase 2 tests.
5. **Error category mapping:** strict/parser/writer/dialect/limit errors have
   different CPython exception types (`Error`, `ValueError`, `TypeError`);
   finalize deterministic native categories and test accept/reject mapping
   without claiming exception-class/message parity.
6. **Deferred feature boundaries:** `QUOTE_NONNUMERIC`/`QUOTE_STRINGS`/
   `QUOTE_NOTNULL`, `DictReader`/`DictWriter`, `Sniffer`, streaming classes,
   registry, and file protocols must remain explicitly deferred; no partial
   API should silently behave like CPython for unsupported modes.
7. **Pixi unavailable:** manifest and integration must be tested directly with
   the pinned toolchain; do not fabricate lockfile/solve validation.
