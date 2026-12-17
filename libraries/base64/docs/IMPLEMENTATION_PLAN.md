# Implementation plan — `base64` v0.1.0

This plan records the Stage 2 implementation sequence and its outcome. Stage 2
implements the frozen API in `API_SCOPE.md` against CPython 3.12.3, following
`ARCHITECTURE.md` and `TESTING_STRATEGY.md`. Stage 3 (full differential campaign
and compatibility sign-off) is complete — see `DIFFERENTIAL_TEST_REPORT.md`
and `COMPATIBILITY_SIGNOFF.md`. Stage 4 (review) is complete — see
`CODE_REVIEW_REPORT.md` / `CODE_REVIEW_CHECKLIST.md`. Stage 5 (benchmarking and
controlled scalar optimization) is complete — see `PERFORMANCE_REPORT.md`,
`PERFORMANCE_CHECKLIST.md`, and `benchmarks/`; Stage 6 release preparation is
pending.

## 1. Preconditions (verified)

- Pinned toolchain verified: `Mojo 1.2.0 (2016d0cd)` at
  `.pixi/envs/default/bin/mojo` with `MODULAR_HOME=.pixi/envs/default/share/max`.
- Exact CPython oracle `/usr/bin/python3.12` = 3.12.3 (verified live).
- Repository working tree: existing `M TIMESTAMP.md` preserved; other libraries
  and unrelated files untouched.
- `pixi` CLI unavailable: `libraries/base64/pixi.toml` created following
  `struct`; no `pixi.lock` fabricated; no Pixi solve/run validation claimed.

## 2. Module breakdown and dependencies (implemented)

```text
mojo/mojo_base64/
├── common.mojo      # checked arithmetic, MAX_OUTPUT_BYTES, range helper
├── tables.mojo      # alphabets/reverse maps (depends on nothing)
├── base16.mojo      # depends on common, tables
├── base32.mojo      # depends on common, tables
├── base64.mojo      # depends on common, tables
├── base85.mojo      # depends on common, tables (b85 + a85)
├── multiline.mojo   # depends on common, base64 (encodebytes/decodebytes)
└── __init__.mojo    # exports public API only (depends on all family modules)
```

Dependency order used:
`tables`/`common` → `base16` → `base64` → `multiline` → `base32` → `base85`
(B85/A85) → `__init__` exports → CLI/harness/tests.

Internal helpers live in family modules as private functions (leading `_`) and
are not exported. There is no separate `*_into` module; no second consumer
justified one.

## 3. Stage 2 implementation sequence — status

### Phase 2a — Scaffold and shared foundations — **Implemented**

1. Created `libraries/base64/mojo/mojo_base64/` with `common.mojo`,
   `tables.mojo`, `__init__.mojo` and shared helpers.
2. Completed Stage 1/Stage 2 probes (recorded in `TOOLCHAIN_FEASIBILITY.md`):
   - 256-entry `StaticTuple` table and runtime `UInt8`/`Int` indexing verified.
   - `A85DecodeOptions` ownership issue resolved by storing a 256-bit
     `StaticTuple[UInt64, 4]` ignore mask and deriving `ImplicitlyCopyable`
     (no owned `List` field).
   - Error message construction and helper propagation verified; failed private
     helper leaves appended bytes in local destination, so helpers stay private.
   - `@staticmethod` options builders with `Span` parameters verified.
3. Implemented checked length helpers and `MAX_OUTPUT_BYTES` guard in `common`.
4. Added `tests/mojo/test_safety.mojo`; passes (2 tests).

**Gate 2a:** met — probes compile/run; size math/range validation tests pass.

### Phase 2b — Base16 and Base64 (core must-have) — **Implemented**

1. Implemented `base16.mojo` (`b16encode`, `b16decode`) with error ordering and
   casefold.
2. Implemented `base64.mojo`:
   - `B64EncodeOptions`, `B64DecodeOptions` with validating `with_altchars`
     and `with_validate`;
   - standard/urlsafe wrappers;
   - scalar encode;
   - state-machine permissive/strict decode matching live-observed cases,
     including `"YWJj===="` strict accepted and `"YQ==="` strict rejected.
3. Added `test_base16.mojo` (3 tests) and `test_base64.mojo` (4 tests).
4. Added golden cases for Base16/Base64 and generated golden JSON with exact
   oracle.

**Gate 2b:** met — native tests pass; vector drift check clean; pytest
differential smoke matches CPython 3.12.3.

### Phase 2c — Multiline and Base32/Base32hex — **Implemented**

1. Implemented `multiline.mojo` (`encodebytes`, `decodebytes`, constants) using
   `b64encode`/`b64decode`; verified lengths 0/1/56/57/58/114/115.
2. Implemented `base32.mojo` with shared `_b32encode`/`_b32decode`, Base32 and
   Base32hex alphabets, padding checks, `map01` before `casefold`,
   `B32DecodeOptions`.
3. Added `test_multiline.mojo` (2 tests), `test_base32.mojo` (5 tests), golden
   cases, and differential coverage for padding/casefold/map01 ordering.

**Gate 2c:** met — Base32/base32hex/multiline representative differential cases
match; `generate_vectors.py --check` passes.

### Phase 2d — Base85 and Ascii85 — **Implemented**

1. Implemented `b85encode`/`b85decode` (RFC 1924) with `pad`, bad-char position
   and overflow-hunk diagnostics, `UInt64` overflow checks.
2. Implemented `A85EncodeOptions`, `A85DecodeOptions` (256-bit ignore mask),
   `a85encode`/`a85decode` with `z`/`y` rules, `u` sentinel flush, Adobe
   framing, wrapcol (including negative nonzero clamp), pad handling and
   last-zero-word expansion before truncation.
3. Added `test_base85.mojo` (4 tests), `test_options.mojo` (4 tests), golden
   cases for every option/special sequence, and differential smoke cases.

**Gate 2d:** met for Stage 2 representative coverage; Stage 3 subsequently
completed the full Base85/Ascii85 gate (passed; see
`DIFFERENTIAL_TEST_REPORT.md`).

### Phase 2e — Differential harness, error contract, integration — **Implemented (Stage 2 scope)**

1. Added `tests/python_compat/cli/base64_cli.mojo` framed CLI and `support/`
   modules following `struct` conventions; builds with pinned Mojo.
2. Added `conftest.py`, `test_environment.py`, `test_golden_vectors.py`,
   `test_differential.py`, `test_error_contract.py`, `test_harness.py`
   (13 pytest tests initially; 46 after Stage 3 expansion).
3. Golden generator/JSON created (195 cases in Stage 2; expanded to 4,125 in
   Stage 3, drift-clean). Seeded randomized sweep was ad hoc in Stage 2;
   Stage 3 committed the formal seeded randomized suite (120,000 cases).
4. Registered base64 in `scripts/run_all_tests.py` and
   `scripts/run_library_tests.py`; added `libraries/base64/pixi.toml` and root
   `test-base64` task; ran vector `--check`, native tests, pytest, Ruff, and
   `git diff --check` (final results in Stage 2 report).
5. Reviewed against `COMPATIBILITY_MATRIX.md`; recorded deviations in
   `IMPLEMENTATION_NOTES.md`.

**Gate 2e (Stage 2 subset):** met — native + pytest smoke + vector suites pass;
no unverified compatibility claims; no OOB crashes; deviations documented.
Stage 3 subsequently produced the full randomized/differential campaign and
formal compatibility sign-off (`DIFFERENTIAL_TEST_REPORT.md`,
`COMPATIBILITY_SIGNOFF.md`), including the Base32 map01 fix.

## 4. Stage 4/5 validation and benchmark dependencies (completed)

Stage 5 benchmarking dependency plan and outcomes:
- Correctness gate 2e passed for every v0.1.0 format/option; Stage 3/4
  validation complete.
- Implemented a deterministic 200-workload benchmark dataset generator and
  pre-timing exact correctness gate (`benchmarks/scripts/generate_dataset.py`,
  `run_benchmarks.py`); every baseline/optimized/experiment workload output was
  compared byte-for-byte against exact CPython 3.12.3 before timing.
- Comparison plan executed:
  - CPython 3.12.3 stdlib for all formats (C `binascii` for Base64/Base16;
    pure-Python Base32/Base85/Ascii85 — reported honestly per workload);
  - optional `std.base64` native baseline: **not measured** (documented; not a
    compatibility oracle);
  - native Mojo scalar implementation (baseline and optimized scalar fast
    paths).
- Workloads: encode/decode separately, all formats and option modes, sizes
  16 B, 256 B, 4 KiB, 64 KiB, 1 MiB, and 8 MiB stress; payload patterns
  random/zeros/repeated/sequential/text/spaces; repeated operations; median
  plus dispersion; warm-up/sample profile per size; compile/process/I/O
  excluded; process peak RSS measured (one full-dataset run per implementation).
- SIMD decision: no SIMD implemented in Stage 5; scalar arithmetic fast paths
  addressed the measured Base64/Base16 decode and multiline bottlenecks.
  SIMD/SWAR remains a future candidate subject to fresh API probing
  (Mojo 1.2 `IndexList` masks vs 1.3 `Array` masks), compatibility validation,
  and scalar fallback. Full analysis in `PERFORMANCE_REPORT.md` §14.
- Results: `benchmarks/results/baseline.json`, `optimized.json`, `memory.json`,
  `experiment_*.json`, and generated tables; no baseline result was overwritten
  and no performance claim is made without measured evidence.

## 5. Integration actions — completed Stage 2

- Added `libraries/base64/pixi.toml` modeled on `libraries/struct/pixi.toml`
  (Python 3.12.3, Mojo 1.2.0, pytest, `test`/`test-python` tasks); no
  fabricated lockfile.
- Registered in `scripts/run_all_tests.py` (`MOJO_SUITES`, exact-oracle vector
  drift check) and `scripts/run_library_tests.py` (`VECTOR_COMMANDS` and
  exact-version check). Root `pixi.toml` gains `test-base64` and includes it in
  the `test` dependency list.
- Root `README.md` and `THIRD_PARTY_NOTICES.md` were intentionally not modified
  in Stage 2; no release/catalog change is claimed.
- No commits/tags/push/release performed.

## 6. Risks and outcome

| Risk | Mitigation / Stage 2 outcome |
|---|---|
| Strict Base64 padding quirks mismatch | State machine + dedicated cases; `YWJj====` strict / `YQ===` strict verified in native/golden tests |
| Base32 map01/casefold/padding subtle bug | Ordering preserved (`len % 8` first, map01 length, apply map01 then casefold); tests pass |
| Ascii85 `u` sentinel / `z`/`y` / padding bug | Golden + native cases for special sequences/options; representative smoke passes |
| Large `StaticTuple` compile issues | Probed: 256-entry table compiles/runs (~0.93 s full probe); used in tables.mojo |
| OOB abort from unchecked indexing | Loops bounded by validated lengths; range helper tested; no crashes observed |
| Overflow in 85^5 accumulation / sizing | `UInt64` accumulators + explicit `> 0xFFFFFFFF`; checked size math |
| Options struct `List` ownership bugs | Resolved: 256-bit mask and scalar fields; copy probe shows independent values |
| Scope too large (Base85/A85) | Implemented scalar with representative Stage 2 coverage; Stage 3 differential gate passed (see `DIFFERENTIAL_TEST_REPORT.md` §10) |
| Pixi unavailable | Manifest created following convention; no lockfile/solve validation claimed; direct pinned toolchain used |

Stage 2 ended here; Stage 3 subsequently completed the full differential
campaign, fixed the Base32 `map01` ordering defect, added regression/property/
adversarial coverage (46 pytest tests, 120k randomized cases, 4,125 golden
cases), and produced `DIFFERENTIAL_TEST_REPORT.md` and
`COMPATIBILITY_SIGNOFF.md`.

Stage 4 (code review) completed with 0 Critical/0 High findings, 2 Medium and
6 Low findings resolved/documented (`CODE_REVIEW_REPORT.md`,
`CODE_REVIEW_CHECKLIST.md`).

Stage 5 completed the reproducible benchmark harness, 200-workload dataset,
exact pre-timing correctness gate (200/200 byte-exact), scalar baseline and
optimized result documents, process-level memory measurement, and six
controlled scalar optimization experiments (Base64 decode fast path, Base64
encode unroll/arithmetic mapping, `encodebytes` direct append, Base16 decode
arithmetic path, permissive Base64 streaming fast path). Full results and
before/after comparisons are in `PERFORMANCE_REPORT.md`; validation checklist
in `PERFORMANCE_CHECKLIST.md`; machine-readable artifacts in
`benchmarks/results/`. After every production change, golden drift check
(4,125 cases), 46 pytest tests, and 24 native tests passed.

Stage 6 release preparation remains pending and has not been started.
