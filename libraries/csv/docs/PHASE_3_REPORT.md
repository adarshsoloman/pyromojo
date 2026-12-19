# Phase 3 report — `csv` v0.1.0 CPython differential testing

## 1. Outcome

**PHASE 3 COMPLETE — READY FOR PHASE 4** within the approved v0.1.0 scope and
documented intentional deviations. Phase 4, benchmarking, release preparation,
and publication were not started.

- Native implementation: unchanged during Phase 3 (no production compatibility
  defect found).
- Differential requests executed: **4,654**; mismatches: **0**.
- Golden corpus: **874** deterministic CPython 3.12.3 cases; drift check clean.
- Python test suite: **23 passed** (6 Phase 2 smoke + 17 Phase 3 tests).
- Native Mojo tests: **24 passed** across 5 executables.
- Supported runtime behavior: reader/writer/dialect behavior covered by the
  frozen scope matched exact CPython 3.12.3 output or deterministic category.
- Deferred features remain unimplemented and are not advertised as compatible.

## 2. Environment used

| Item | Verified value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main`; `45ca479 intitial commit: csv, phase-1` |
| Mojo compiler | `.pixi/envs/default/bin/mojo` — **Mojo 1.2.0 (2016d0cd)** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` — **Python 3.12.3** (`main, Dec 15 2026, 18:28:39`, GCC 13.3.0) |
| Pytest driver | `.venv/bin/python` — Python 3.13.14 (orchestration only) |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic` x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H with Radeon Graphics, 16 logical CPUs; 14 GiB RAM |
| Pixi CLI | unavailable (`pixi: not found`); no Pixi validation claimed |

The oracle subprocess and golden generator both enforce
`sys.version_info[:3] == (3, 12, 3)` and fail otherwise. Python 3.13 is never
used as an oracle. The system `mojo` executable is never used.

## 3. Harness and oracle methodology

- **Protocol:** existing Phase 2 binary-safe framed development CLI protocol
  (`tests/python/cli/csv_cli.mojo`): 4-byte length-prefixed request frames,
  explicit opcodes for parse/write/get_dialect/list_dialects, dialect flags,
  UTF-8 length-prefixed strings, i64 quoting/limit, and framed response
  status/payload. No newline-based framing.
- **Native path:** batch requests are sent to one compiled native CLI
  subprocess; helpers enforce exit code 0, no stderr, complete response count,
  and exact payload decoding.
- **Oracle path:** `csv_oracle.py` executes CPython `csv.reader`/`csv.writer`
  over `io.StringIO` with equivalent explicit dialect kwargs and
  set/restore of `csv.field_size_limit`. `csv_oracle_runner.py` runs under
  literal `/usr/bin/python3.12` and emits the same framed wire format for
  success results and JSON error records for failures.
- **Comparison gate:** every differential case requires accept/reject parity;
  exact rows/text/dialect/list equality on success; and documented native
  category prefix on rejection (`parse:`, `limit:`, `dialect:`, `value:`,
  `size:`). Unsupported quoting modes 2/4/5 must be rejected with `value:` and
  are not compared as supported runtime parity.

Details: [`DIFFERENTIAL_TESTING.md`](DIFFERENTIAL_TESTING.md).

## 4. Coverage and counts

### 4.1 Golden corpus (`tests/vectors/golden_cases.json`)

- **874 deterministic cases**: 714 handcrafted + 160 seeded generated
  (100 parse with seed `0x5EED1001`, 60 write with seed `0x5EED1002`).
- 862 supported-scope cases (695 oracle-accepted, 167 oracle-rejected) +
  12 unsupported-quoting scope markers.
- Operations: 452 parse, 413 write, 8 get_dialect, 1 list_dialects.
- Oracle errors observed: `_csv.Error` 140, `builtins.TypeError` 27,
  `builtins.ValueError` 1.
- `--check` result: **`874 cases, drift check clean`**.
- All 874 cases passed native-vs-oracle and stored-oracle checks.

Details: [`GOLDEN_CORPUS.md`](GOLDEN_CORPUS.md).

### 4.2 Seeded randomized campaigns (deterministic)

| Campaign | Seed | Cases | Differential operations | Result |
|---|---:|---:|---:|---|
| Raw parse | `0xC5A1` | 1,200 | 1,200 | 0 mismatches |
| Random write | `0xC5A2` | 800 | 800 | 0 mismatches |
| Valid generated write→parse | `0xC5A3` | 300 | 600 (300 write + 300 parse) | 0 mismatches; all valid round trips recovered rows |
| Guaranteed malformed strict inputs | `0xC5A4` | 400 | 400 | 0 mismatches; all rejected by both |

- Valid generated cases: **300** guaranteed-valid workflows.
- Guaranteed malformed cases: **400** (134 unterminated quote, 133 bad
  character after closing quote, 133 field-limit exceeded).
- Raw parse/write campaigns include both accepted and rejected generated cases.
- Every failure message would include seed, case index, dialect, and input;
  none failed.

### 4.3 Metamorphic and property campaigns

| Property | Cases | Differential operations | Result |
|---|---:|---:|---|
| Write→parse round trip across 8 dialect shapes (tricky fields: delimiters, quotes, escapes, CR/LF, NUL, Unicode) | 120 | 240 | 0 mismatches; CPython and native both round-trip |
| `QUOTE_ALL` vs `QUOTE_MINIMAL` parsed equivalence | 60 | 240 | 0 mismatches |
| LF / CR / CRLF / no-trailing record equivalence | 60 row sets | 240 | 0 mismatches; all variants equal |
| Repeated identical request determinism | 4 payloads × 5 | native-only | byte-identical responses |

### 4.4 Targeted and adversarial checks

- Targeted handcrafted differential/scope cases: **40** (default
  131072/131073 ASCII and astral field-limit boundaries; CPython parser/writer
  quirks; deferred modes; dialect queries/validation ordering).
- Adversarial differential edge cases: **12** (repeated quotes/escapes,
  thousands of empty fields, thousands of rows, embedded newlines, NUL and
  Unicode, equal control characters) plus 8 oracle-compared batch isolation
  cases and native-only malformed CLI framing checks.
- Malformed CLI frames tested: truncated header/body, oversized declaration,
  unknown opcode, missing/truncated dialect and string data, trailing request
  bytes, implausible row count, and invalid UTF-8 payload. All returned
  deterministic error frames without process crashes.
- Error isolation: invalid dialect, strict parse error, field limit,
  unsupported mode, writer error, and unknown dialect requests returned the
  documented categories; subsequent valid requests in the same batch succeeded.

## 5. Defects, fixes, and regressions

- **Production compatibility defects found: 0.**
- **Production files modified in Phase 3: none.**
- The Phase 2 parser fix for `AFTER_ESCAPED_CRNL` strict EOF behavior remained
  intact and passed all differential cases.
- Test-harness/generation issues corrected during development (no production
  behavior change):
  1. Oracle failure encoding cannot carry CPython float fields from
     `QUOTE_NONNUMERIC` parse; the 12 unsupported-mode golden cases use quoted
     fields or record the oracle error while asserting native `value:` scope
     rejection.
  2. Valid round-trip domains exclude CPython's own writer errors
     (`QUOTE_NONE` single empty field, space-delimiter empty rules), custom
     non-newline line terminators not recognized by the reader, and
     escapechar-equals-delimiter ambiguity; those remain covered by
     differential output/error cases.
  3. Guaranteed-malformed quote cases open the quote at field start; a quote
     occurring after unquoted field characters is literal in CPython.
- No expected golden observation was altered to make the native
  implementation pass.

## 6. Remaining compatibility differences and deferred features

Intentional v0.1.0 deviations remain as documented in
[`API_SCOPE.md`](API_SCOPE.md) §5 and
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md):

- Whole-`String` eager API instead of file/iterable streaming; no `line_num`.
- UTF-8 `String` only (no invalid UTF-8/lone surrogates).
- `List[String]` rows only (no Python `None`, numeric, or arbitrary objects).
- Per-call `ReaderOptions.field_size_limit` instead of process-global setter.
- Built-in-only dialect lookup (`get_dialect`/`list_dialects`); no global
  registration/unregistration.
- Runtime quoting modes 0/1/3 only; constants 2/4/5 exported but rejected with
  `value:`.
- `DictReader`, `DictWriter`, `Sniffer`/`has_header`, streaming classes,
  Python exception classes/messages excluded/deferred.
- Native 1 GiB checked output guard has no CPython equivalent.
- Error prefixes replace Python exception class/message parity.

## 7. Validation commands and exact results

Run from the repository root:

```bash
.venv/bin/python libraries/csv/tests/run_tests.py
# -> 24 native tests pass (5 executables)
# -> 874 cases, drift check clean
# -> 23 Python tests passed
# -> csv: all tests passed

/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check
# -> 874 cases, drift check clean

.venv/bin/python -m pytest -q libraries/csv/tests/python
# -> 23 passed

.venv/bin/ruff check libraries shared scripts
# -> All checks passed!

.venv/bin/ruff format --check libraries shared scripts
# -> 350 files already formatted

.venv/bin/python -m compileall -q libraries/csv/tests
# -> exit 0

# Markdown local-link validation (scripts below): 34 local links in 12 docs, 0 broken
# Whitespace validation: clean
# git --no-pager diff --check: clean
```

Additional validation notes:

- **Pixi:** unavailable (`pixi: not found`), so Pixi solve/install/task
  validation and lockfile generation were not performed or claimed.
- **Mojo formatter probe:** `mojo format` (pinned 1.2.0) has no `--check`
  option. Running it on temporary copies showed stylistic rewrites in
  pre-existing Phase 2 Mojo files (quote style, trait ordering, line wrapping).
  Formatting was not applied in Phase 3 to avoid broad changes to the
  validated implementation/tests; this remains a Phase 4 style-review item.
- **Output guard:** `MAX_OUTPUT_BYTES` boundary arithmetic is covered by the
  native `test_safety` unit tests; no real 1 GiB allocation was attempted.
- **Performance:** not measured in Phase 3.

## 8. Files created / modified in Phase 3

Created:

- `libraries/csv/docs/DIFFERENTIAL_TESTING.md`
- `libraries/csv/docs/GOLDEN_CORPUS.md`
- `libraries/csv/docs/COMPATIBILITY_REPORT.md`
- `libraries/csv/docs/PHASE_3_REPORT.md`
- `libraries/csv/tests/python/csv_oracle.py`
- `libraries/csv/tests/python/csv_oracle_runner.py`
- `libraries/csv/tests/python/csv_diff_support.py`
- `libraries/csv/tests/python/conftest.py`
- `libraries/csv/tests/python/test_golden_vectors.py`
- `libraries/csv/tests/python/test_differential.py`
- `libraries/csv/tests/python/test_randomized.py`
- `libraries/csv/tests/python/test_metamorphic.py`
- `libraries/csv/tests/python/test_adversarial.py`
- `libraries/csv/tests/vectors/generate_vectors.py`
- `libraries/csv/tests/vectors/golden_cases.json`

Modified:

- `libraries/csv/tests/run_tests.py` (golden drift check with exact Python
  3.12.3 before pytest)
- `libraries/csv/README.md`
- `libraries/csv/docs/API_SCOPE.md`
- `libraries/csv/docs/ARCHITECTURE.md`
- `libraries/csv/docs/COMPATIBILITY_MATRIX.md`
- `libraries/csv/docs/IMPLEMENTATION_PLAN.md`
- `libraries/csv/docs/TESTING_STRATEGY.md`
- `libraries/csv/docs/TOOLCHAIN_FEASIBILITY.md`

Pre-existing uncommitted Phase 2 implementation/test files under
`libraries/csv/` (production Mojo modules, native tests, smoke harness,
`pixi.toml`, and Phase 1/2 docs) were preserved. Unrelated repository working
tree modifications (including `TIMESTAMP.md`) were not touched. No commit,
push, tag, or publication was performed.

## 9. Limitations

- Pixi unavailable: no Pixi validation or lockfile.
- Root runner/release integration remains outside Phase 3 scope.
- Differential parser error mapping checks categories, not CPython exception
  message/class parity.
- Golden corpus and campaigns validate text-only `String`/`List[String]` scope
  only; deferred dynamic value, dictionary, sniffer, and streaming APIs are
  not implemented or tested as supported.
- The CLI used by tests is private development infrastructure, not a public
  API.
- The 1 GiB output budget is tested via arithmetic boundaries, not a real
  1 GiB allocation.

## 10. Phase 3 decision

**PHASE 3 COMPLETE — READY FOR PHASE 4.**

Stop here; wait for explicit approval before Phase 4 code review or any later
phase.
