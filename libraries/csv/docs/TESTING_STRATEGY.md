# Testing strategy — CPython 3.12.3 differential validation (Phase 3 executed)

This is the Phase 1 test plan for the native Mojo `csv` port, updated with
Phase 2 status and Phase 3 execution. Phase 2 created native tests under
`tests/mojo/` (5 executables, 24 tests) and a small Python smoke harness under
`tests/python/` (6 pytest tests) with a private framed development CLI. Phase
3 created and executed the golden corpus and differential/metamorphic/
adversarial campaign described in [`DIFFERENTIAL_TESTING.md`](DIFFERENTIAL_TESTING.md),
[`GOLDEN_CORPUS.md`](GOLDEN_CORPUS.md), and
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md). Correctness claims below refer to
executed evidence from exact CPython 3.12.3 within the approved scope.

## 1. Oracle and toolchain requirements

- **Behavioral oracle:** `/usr/bin/python3.12` must report exactly `3.12.3`.
  Every differential/golden generator script must check `sys.version_info[:3]`
  and fail loudly rather than falling back to Python 3.13 or another
  interpreter. The `.venv/bin/python` (3.13.14) may orchestrate pytest, run
  the Mojo CLI, and compare results, but must never produce expected CSV
  behavior.
- **Mojo compiler:** pinned `.pixi/envs/default/bin/mojo` with
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; verified Mojo 1.2.0
  (`2016d0cd`). The system `mojo` on `PATH` must not be used.
- **Test driver:** `.venv/bin/python` for pytest/orchestration only; Ruff
  `.venv/bin/ruff`.
- **Pixi:** CLI unavailable in Phase 1 (`pixi: not found`); no lockfile is
  fabricated and no Pixi validation is claimed. Library tests will be runnable
  directly with the pinned compiler and Python 3.12.3 oracle, following the
  `base64`/`struct` pattern.

## 2. Test layers

1. **Native Mojo tests** (`libraries/csv/tests/mojo/`): fast deterministic
   tests for dialect validation, parser semantics, writer semantics, error
   categories, limits/guards, Unicode handling, and round-trips. Native tests
   are necessary but are **not** proof of CPython compatibility.
2. **Golden vectors** (`libraries/csv/tests/vectors/`): deterministic cases
   generated from exact CPython 3.12.3, stored in JSON, with a generator
   `--check` drift mode. Values are behavioral observations, not copied
   CPython code. Golden cases compare exact output bytes/rows and
   accept/reject behavior (with mapped error categories).
3. **Python compatibility harness** (`libraries/csv/tests/python_compat/`):
   framed Mojo CLI (UTF-8/length-prefixed frames so empty strings, newlines,
   quotes, delimiters, and non-ASCII text survive) + CPython 3.12.3 oracle
   runner + pytest tests for differential, boundary, randomized, regression,
   round-trip/metamorphic, and adversarial safety checks.

Executed Phase 3 layout (Phase 2 created `tests/mojo/`, `tests/python/`, and
its private `tests/python/cli/csv_cli.mojo`; Phase 3 added the oracle/diff
modules and golden corpus under `tests/python/` and `tests/vectors/`):

```text
tests/
├── mojo/
│   ├── test_dialect.mojo
│   ├── test_parser.mojo
│   ├── test_writer.mojo
│   ├── test_utf8.mojo
│   ├── test_safety.mojo
│   └── test_support.mojo
├── vectors/
│   ├── generate_vectors.py       # requires /usr/bin/python3.12 == 3.12.3
│   └── golden_cases.json         # 874 deterministic observations
└── python/
    ├── cli/csv_cli.mojo          # framed request/response CLI
    ├── csv_oracle.py             # CPython 3.12.3 reference core
    ├── csv_oracle_runner.py      # framed oracle subprocess
    ├── csv_diff_support.py       # outcomes, comparison, error mapping
    ├── csv_smoke_support.py      # request encoders + CLI runner
    ├── conftest.py
    ├── test_smoke.py
    ├── test_golden_vectors.py
    ├── test_differential.py
    ├── test_randomized.py
    ├── test_metamorphic.py
    └── test_adversarial.py
```

## 3. Protocol and serialization

- Inputs to the Mojo CLI include: operation id (`parse_csv`/`write_csv`/
  `get_dialect`/`list_dialects`), dialect fields (with explicit flags for
  optional quote/escape, lengths, quoting, strict, booleans), reader field
  limit, and UTF-8 text/row payloads. Payloads are length-prefixed bytes or
  JSON strings escaped deterministically; no newline-based framing (CSV
  itself contains newlines).
- Results: success returns exact output rows (length + each UTF-8 field
  length + bytes) or output string bytes; failure returns an error status and
  the native error message/category prefix. The CPython oracle returns exact
  rows/string or the Python exception class + message.
- Normalization for differential comparison:
  - Compare success/failure and exact outputs/text first.
  - For failures, compare accept/reject and the mapped native category
    (`dialect:`, `parse:`, `limit:`, `value:`, `size:`) against the expected
    CPython failure class/family for the case; exact Python message text is
    not required to match, but condition categories/observed behavior (e.g.
    strict-after-quote vs EOF, field-limit vs syntax) are checked.
  - Never normalize away a success/failure or output-content mismatch, and do
    not make broad exception classes hide meaningful differences.
- Every randomized failure message records seed, case index, dialect, and
  input/rows so failures are reproducible deterministically; golden cases are
  version-controlled under `tests/vectors/golden_cases.json` with an exact
  CPython 3.12.3 `--check` drift mode.

## 4. Deterministic golden vector coverage

Generate vectors from `/usr/bin/python3.12`; include representative and
boundary cases for every v0.1.0 public API. Planned categories (counts will be
recorded only after actual generation; no fabricated numbers):

- **Environment/API smoke:** built-in dialects and defaults; `get_dialect` for
  `excel`/`excel-tab`/`unix`; `list_dialects`; unknown dialect error; invalid
  dialect parameter combinations (empty/multi-codepoint delimiter, quotechar,
  escapechar, invalid quoting 6/-1, missing quotechar with enabled quoting,
  empty lineterminator, equal delimiter/quote/escape).
- **Parser basics:** empty input; single-column; multiple rows; empty fields;
  leading/trailing/repeated delimiters; blank lines (`\n`, `\r\n`, `\r`);
  trailing vs missing final terminator; mixed line endings; custom delimiter
  and quotechar; single codepoint Unicode delimiter/quote/escape; lineterminator
  ignored by reader.
- **Quoting:** quoted/unquoted fields; embedded delimiter; doubled quotes with
  `doublequote=True`; `doublequote=False` literal quotes; quote inside unquoted
  field; characters after closing quote in non-strict vs strict; missing
  closing quote at EOF; empty quoted field; whitespace around quotes; strict
  and non-strict matrix.
- **Escaping:** escapechar in unquoted and quoted fields; escape before
  delimiter/quote/escape/newline/CR/EOF; escaped LF/CR/CRLF sequences; trailing
  escape at EOF; `QUOTE_NONE` reading with escape; `skipinitialspace` with
  quotes/spaces/tabs.
- **Field size limit:** default boundary (field exactly 131072 vs 131073 code
  points—use efficient generated strings if memory allows, or smaller custom
  limit cases); custom limits 0, 1, 2, 9, 10, 11; negative; Unicode code points
  vs UTF-8 byte length (multibyte fields); limit reset/isolation between
  calls; malformed field reaching limit.
- **Writer:** empty rows list; empty row `[]`; single empty field; multiple
  fields with empty strings; all quoting modes 0/1/3; special characters
  (delimiter, quotechar, escapechar, `\r`, `\n`, custom lineterminator chars);
  doubling/escaping; missing escapechar errors; single-empty-field error;
  space delimiter + `skipinitialspace` empty fields; custom single/multi-char
  and empty lineterminators; Unicode fields/controls; output guard arithmetic
  (without real 1 GiB allocation).
- **Deferred modes:** verify explicit `value:` errors for `QUOTE_NONNUMERIC=2`,
  `QUOTE_STRINGS=4`, `QUOTE_NOTNULL=5` in parse/write, while dialect
  validation accepts numeric 0..5 (documented scope).
- **Round trips:** parse(write(rows)) for representative string-only rows
  across all supported dialects, including empty fields/rows, Unicode,
  embedded quotes/newlines/escapes, custom line terminators.

## 5. Randomized differential testing (executed in Phase 3)

Seeded and deterministic; every case records the seed and inputs. Executed
families and generation strategies (actual counts in `PHASE_3_REPORT.md`):

- **Valid payloads:** arbitrary strings over ASCII/Unicode alphabets (short
  and long fields), rows with varying field counts (0–20), empty fields,
  fields containing delimiters/quotes/escapes/newlines/CR, repeated patterns,
  all-zero (`"\x00"` code point) and high-codepoint data, astral characters
  (UTF-8 representable), and boundary lengths (0, 1, 2, 3, 4, 56, 57, 58,
  76, 77, 131071/131072/131073 where feasible).
- **Dialect matrix:** `excel`, `excel-tab`, `unix`, custom ASCII and
  non-ASCII single-codepoint delimiter/quote/escape, `doublequote` true/false,
  `skipinitialspace` true/false, `strict` true/false, `lineterminator` values,
  `quoting` 0/1/3 plus unsupported 2/4/5 error cases.
- **Malformed inputs:** start from valid encoded CSV and apply deterministic
  mutations: delete/insert/replace/truncate quotes, delimiters, escape chars,
  newlines/CR; add extra characters after closing quotes; remove closing
  quotes; escape at EOF; duplicate/drop line terminators; inject NUL/non-ASCII
  characters; vary field-size limits around field lengths. Also generate raw
  arbitrary short strings and delimiter/quotes-only strings.
- **Comparison:** every valid case compares exact rows/bytes against CPython
  3.12.3; malformed cases compare accept/reject and outputs/categories. If a
  mismatch occurs, classify it (implementation defect, harness defect,
  reference assumption error, intentional deviation, environment issue),
  minimal-reproduce, fix genuine implementation defects, add regression test,
  and re-run affected suites. Do not regenerate golden vectors to hide
  defects; regenerate only when CPython 3.12.3 proves an expected value wrong.

## 6. Property-based and metamorphic tests

Independent of CPython differential checks (both required):

- `parse(write(rows)) == rows` for text rows and supported dialects, with
  documented canonicalization where needed (e.g., row with zero vs one empty
  field must be tested carefully; writer emits empty row as terminator vs
  single empty field as `""`).
- `write` output re-parsed by CPython 3.12.3 equals `rows` for generated
  valid rows.
- `QUOTE_ALL` output parses identically to `QUOTE_MINIMAL` output for the
  same rows (ignoring output text differences), and both equal the original
  rows.
- Different line terminators (`\n`, `\r\n`, `\r`) produce equivalent parsed
  rows when used with matching reader newline behavior.
- `charset`/Unicode transformations: encoding fields through writer/parser
  preserves exact code-point sequences (no normalization).
- `field_size_limit`: increasing limit preserves previously valid parses;
  lowering below an observed field length raises `limit:`; exact limit
  boundary monotonicity.
- `strict=True` acceptance is a subset of non-strict acceptance for generated
  inputs; non-strict outputs for accepted strict cases match strict outputs
  (with observed `doublequote=False` strict behavior noted separately).
- Reader ignores `lineterminator`: varying dialect lineterminator does not
  change parse results for the same text/newlines.

## 7. Adversarial and safety testing

- Empty/one-byte/one-codepoint inputs; inputs at every block/boundary length;
  very long fields up to just below/above configured limits (small custom
  limits for routine tests; large sizes only when memory permits).
- Malformed final groups/states: EOF while quoted, EOF after escape, EOF after
  CR/LF, lone quote, only delimiters, repeated quotes/escapes, mixed CR/LF.
- Invalid dialect configurations (empty/multi-codepoint delimiter/quotechar/
  escapechar, quoting outside 0..5, missing quotechar with enabled quoting,
  invalid lineterminator type impossible by typing; check all values).
- Arithmetic guard tests: directly test checked size helpers with boundary
  values (`MAX_OUTPUT_BYTES`, `Int.MAX`, negative values) and overflow paths;
  never allocate 1 GiB to test the guard. Check writer estimates for
  pathological expansion (quotes/escapes/lineterminators).
- Verify malformed ordinary input never aborts the process, never indexes out
  of bounds, and never leaves partially returned output; run each CLI case in
  a bounded subprocess with timeout and capture crash/exit status separately
  from compatibility mismatches. Ensure test harness frame parser rejects
  truncated/oversized/malformed frames cleanly.
- Test repeated malformed inputs and large repeated runs for stability.

## 8. Error normalization and compatibility reporting

- Map CPython outcomes to expected categories before comparing:
  - parser syntax/strict/EOF errors → `parse:` (or `limit:` for size limit);
  - invalid/unknown dialect → `dialect:`;
  - reader/writer unsupported quoting mode → `value:`;
  - writer escaping single-empty-field/missing escapechar errors → mapped
    category to be fixed in Phase 2 and documented in the compatibility matrix;
  - output guard/overflow → `size:`.
- Compare accept/reject and exact outputs first; only then compare categories
  using the documented mapping. A CPython exception class mismatch alone is
  an intentional deviation if the native error category is correct; a changed
  accept/reject result is a real mismatch.
- Preserve raw failure evidence in logs/reports (CPython exception type/message,
  Mojo error string, input options, seed) and classify every mismatch; do not
  silently drop failures.
- Test harness self-checks: oracle version check (exact 3.12.3), framing
  round-trip tests for empty/Unicode/newline payloads, malformed frame
  rejection, CLI timeout/exit handling, deterministic vector sorting and
  drift check.

## 9. Phase 2/3 validation commands (executed)

From repository root:

```bash
/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check
.venv/bin/python libraries/csv/tests/run_tests.py
.venv/bin/python -m pytest -q libraries/csv/tests/python
```

Exact executed results: Phase 2 ran 24 native tests (5 executables) and 6
Python smoke tests. Phase 3 ran 874 golden cases (drift check clean), 3,000
seeded randomized differential operations, 720 metamorphic differential
operations, 20 adversarial differential cases, 40 targeted differential/
scope cases, and 23 Python tests total — all passing with zero compatibility
mismatches. Root-runner integration (`scripts/run_library_tests.py`) remains
outside Phase 3 scope; detailed evidence and commands are in
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md).

## 10. Future performance benchmarking strategy (planned; not executed)

No benchmarks, optimization, or performance claims exist in Phase 1. The
planned benchmark phase must first preserve the scalar correctness baseline
and gate every workload against CPython 3.12.3 before timing.

### Planned workload sizes

- 16 bytes (tiny/overhead-dominated)
- 256 bytes (small records)
- 4 KiB (medium)
- 64 KiB (large)
- 1 MiB (very large)
- 8 MiB (stress, if memory permits)

### Planned data characteristics

- Short fields (e.g. one-character fields)
- Long fields (single large cells and wide rows)
- Many small rows (high row/field count per byte)
- Few large rows (low row overhead)
- Quoted fields and escaped delimiter/quote content
- Embedded newlines inside quoted fields
- Unicode-heavy content (multibyte UTF-8, including non-ASCII dialect controls)
- Delimiter-heavy content (many empty/short fields)

Deterministic payload generation with recorded seeds; benchmark inputs are
generated/validated through exact CPython 3.12.3 and correctness-checked
byte-for-byte (for parse: exact rows/strings; for write: exact UTF-8 text)
before any timing sample is recorded.

### Planned metrics and comparisons

- Parsing (`parse_csv`) and serialization (`write_csv`) measured separately.
- Throughput (MiB/s of input text or output text, plus fields/rows per second
  where meaningful) and latency per operation.
- Scaling across payload sizes and field shapes; median and dispersion over
  repeated samples after warmup; batch multiple operations for tiny inputs to
  reduce timer noise.
- Memory observations: process-level peak RSS where feasible, output/file
  growth behavior, and allocation/copy hypotheses; per-allocation counting is
  not claimed unless instrumentation exists.
- Equivalent CPython 3.12.3 stdlib (`csv.reader`/`csv.writer` over
  `io.StringIO`) workloads; report Mojo vs CPython medians and speedup ratio
  (`CPython median / Mojo median`, >1 means Mojo faster), including losses.
- Separation of process/CLI/frame/compile overhead from steady-state codec
  timing; never benchmark optimization candidates before correctness gates.
- Potential hotspots to investigate later (hypotheses, not measured): UTF-8
  codepoint iteration and field `String` appends, per-row/field allocations,
  dialect validation repeated per call, quoting-scan branches, large-input
  growth, and possible ASCII fast paths/SIMD/SWAR evaluation (only if
  supported and measurably beneficial with scalar fallback preserved).
