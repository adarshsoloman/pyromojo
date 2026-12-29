# Review findings — `mojo_binascii` v0.1.0 (Phase 4)

Findings from the independent Phase 4 engineering review. Methodology and
review-area evidence are in [`CODE_REVIEW.md`](CODE_REVIEW.md); validation and
Git status are in [`PHASE_4_REPORT.md`](PHASE_4_REPORT.md).

Summary: **0 Critical, 0 High, 0 Medium, 3 Low, 4 Informational**. No production
Mojo behavior was changed. One Low test-coverage finding was fixed with a native
regression test; one Low documentation finding was fixed across living docs;
remaining Low/Informational items were accepted or deferred with rationale.

---

## CR-01 — Informational — `Incomplete` compatibility symbol is not exported (brief vs approved scope)

- **Severity:** Informational (specification/documentation reconciliation; no
  runtime defect).
- **Description:** The Phase 4 assignment lists `Incomplete` under "Constants
  and compatibility symbols" and says the symbol is preserved but never raised.
  The repository's approved Phase 1 contract explicitly excludes
  `binascii.Error`/`binascii.Incomplete` Python classes, and
  `mojo_binascii/__init__.mojo` exports neither a class nor a symbol named
  `Incomplete` (only the 12 approved functions/aliases and the two constants).
- **Root cause:** Phase 1 scope decision (`API_SCOPE.md` §2/§6) chose
  deterministic Mojo `Error` categories instead of Python exception types;
  `Incomplete` had no raise path in any CPython 3.12.3 probe, Phase 3 suite, or
  Phase 4 independent probe. The Phase 4 brief's wording does not match that
  approved contract.
- **Affected files:** `mojo/mojo_binascii/__init__.mojo`; docs
  `API_SCOPE.md`, `ERRORS.md`, `IMPLEMENTATION.md`, `COMPATIBILITY_MATRIX.md`,
  `README.md` (documentation only).
- **Reproduction:** inspect `__init__.mojo` export statements; grep for
  `Incomplete` in production modules (none); CPython 3.12.3 never raised
  `Incomplete` in Phase 1 probes (2,801 exhaustive short Base64 inputs) or
  Phase 3 exhaustive/randomized/adversarial suites.
- **Potential impact:** reader/API expectation mismatch only; no incorrect
  output or error path exists. Adding a symbol in Phase 4 would expand the
  frozen v0.1.0 API without an approved type or semantics.
- **Recommended fix:** do not add a Python-style exception symbol in Phase 4;
  state the absence explicitly in living documentation while preserving the
  Phase 1 contract.
- **Resolution:** updated `ERRORS.md` §5, `IMPLEMENTATION.md` §3/§12,
  `COMPATIBILITY_MATRIX.md` row, and `README.md` to state explicitly that no
  `Error`/`Incomplete` class or compatibility symbol is exported and that
  `Incomplete` has no Mojo raise path. No production code change.
- **Regression test:** existing
  `tests/mojo/test_errors.mojo::test_public_exports_and_constants` verifies the
  approved exports/constants; Phase 3 and independent probes verify `Incomplete`
  behavior (never expected).
- **Remaining status:** Closed as accepted documentation/spec clarification.

---

## CR-02 — Low — Native tests lacked direct decode-output-independence and input-immutability coverage

- **Severity:** Low (test-coverage gap; no current production defect).
- **Description:** Existing native tests directly mutated returned encode output
  lists to verify independence (`test_hex_output_independence`,
  `test_base64_output_independence`, `test_uu_errors_and_output_independence`,
  `test_qp_output_independence`), but no native test directly mutated decoder
  results or snapshotted decoder/checksum inputs before and after calls.
  Code inspection confirmed all decoders allocate fresh `List[UInt8]` values and
  never retain/mutate inputs, and Phase 3 repeated calls passed; however a
  future regression in ownership could have escaped the native suite.
- **Root cause:** Phase 2 native tests exercised ownership mainly on encode
  paths.
- **Affected files:** `tests/mojo/test_safety.mojo` (test coverage only);
  reviewed production `hex.mojo::a2b_hex`, `base64.mojo::a2b_base64`,
  `uu.mojo::a2b_uu`, `qp.mojo::a2b_qp`, `crc.mojo::crc32`/`crc_hqx`.
- **Reproduction:** grep native tests for output-independence assertions; only
  encode functions were directly mutated; decoder outputs were compared to
  expected values but not re-called after mutation.
- **Potential impact:** latent ownership regression could go undetected in the
  native suite; no user-visible defect at review time.
- **Recommended fix:** add one native regression test covering decode outputs
  (mutate result, re-call, verify output and input unchanged) for hex, Base64
  both modes, UU, QP, plus input immutability for CRC-32/CRC-HQX.
- **Resolution:** added
  `test_decode_output_independence_and_input_immutability` to
  `tests/mojo/test_safety.mojo`; native suite increased from 34 to **35 tests**.
- **Regression test:**
  `tests/mojo/test_safety.mojo::test_decode_output_independence_and_input_immutability`.
- **Remaining status:** Fixed (test-only change; native suite passes 35/35).

---

## CR-03 — Low — Duplicate ASCII hex-nibble decoder in `hex.mojo` and `qp.mojo`

- **Severity:** Low (maintainability).
- **Description:** `hex.mojo::_hex_digit_value` (lines 20–28) and
  `qp.mojo::_qp_hex_value` (lines 13–21) contain identical mappings for
  `0-9`, `A-F`, `a-f`, returning `-1` otherwise.
- **Root cause:** independent private helpers written per module during Phase 2.
- **Affected files:** `mojo/mojo_binascii/hex.mojo`,
  `mojo/mojo_binascii/qp.mojo`.
- **Reproduction:** compare the two helper bodies; both yield the same values
  for every byte 0–255 (Phase 3 exhaustive 2-byte and independent probes cover
  both code paths).
- **Potential impact:** future nibble/alphabet rule change could be applied to
  one helper and missed in the other; no current behavioral mismatch.
- **Recommended fix:** optionally share one helper through `common.mojo`.
- **Resolution:** accepted without change. The duplication is small (9 lines of
  pure lookup logic), both modules are independently tested exhaustively, and
  Phase 4 avoids unrelated production refactoring/risk. Revisit only if a
  third consumer appears or alphabet semantics change.
- **Regression test:** Phase 3 golden/exhaustive/differential suites and Phase 4
  independent small-alphabet probes cover both helpers; no defect.
- **Remaining status:** Open/accepted (informational low-risk duplication).

---

## CR-04 — Informational — CRC-32 table rebuilt on every call

- **Severity:** Informational (performance observation; no correctness or
  safety issue).
- **Description:** `crc.mojo::crc32` calls `_crc32_table()` for every invocation,
  allocating and filling a 256-entry `List[UInt32]` (1 KiB) per call. CRC-HQX
  uses scalar bit steps with no allocation.
- **Root cause:** Phase 2 chose local per-call table construction to avoid
  global mutable state/caches; no cross-call cache is retained.
- **Affected files:** `mojo/mojo_binascii/crc.mojo` (lines 11–26).
- **Reproduction:** read `crc32`; each call constructs a fresh table; Phase 3
  and Phase 4 verify results and determinism only (no performance measurement
  in Phase 4).
- **Potential impact:** repeated-call CPU/allocation overhead; output values
  remain exact and unsigned. Correctness is unaffected.
- **Recommended fix:** consider Phase 5 benchmarking of table reuse/static
  construction if measurements justify it; do not optimize speculatively in
  Phase 4.
- **Resolution:** no change in Phase 4; already documented as a Phase 5
  optimization candidate in `IMPLEMENTATION.md` §8/§12.
- **Regression test:** native and Phase 3 CRC vectors/incremental tests plus
  Phase 4 all-65,536 initial-value probes; no behavior change needed.
- **Remaining status:** Accepted/deferred to Phase 5.

---

## CR-05 — Low — Living documentation drifted from Phase 3/4 implementation state

- **Severity:** Low (documentation accuracy).
- **Description:** Several living documents contained stale or incomplete
  statements after Phase 3:
  - `IMPLEMENTATION.md` architecture tree described `tests/python/` as only
    framed CLI/smoke tests and validation section covered Phase 2 only;
  - `TESTING_STRATEGY.md` still said "No production test suite exists yet";
  - `ARCHITECTURE.md` layout referenced planned `tests/python_compat/` and
    `tests/vectors/` paths instead of implemented `tests/python/` + `golden/`;
  - `SECURITY_ANALYSIS.md` still framed limits as proposed without an
    implemented/reviewed status note;
  - `ERRORS.md` §2 contained an awkward/ambiguous sentence around odd/even hex
    examples;
  - `README.md` status and documentation list still pointed to Phase 3 as latest
    and listed 34 native tests;
  - `COMPATIBILITY_MATRIX.md` did not reference the Phase 4 review/independent
    probes or explicitly note `Incomplete` symbol absence.
- **Root cause:** documentation was authored incrementally per phase; Phase 1
  design documents and historical reports were appropriately preserved, but
  living docs were not all updated after Phase 3/4.
- **Affected files:** `README.md`, `docs/IMPLEMENTATION.md`,
  `docs/TESTING_STRATEGY.md`, `docs/ARCHITECTURE.md`, `docs/SECURITY_ANALYSIS.md`,
  `docs/ERRORS.md`, `docs/COMPATIBILITY_MATRIX.md`.
- **Reproduction:** compare document statements/paths/counts with actual
  `tests/` tree and Phase 3/4 executed results.
- **Potential impact:** contributor/user confusion; no code or behavior impact.
- **Recommended fix:** update living docs while preserving historical Phase 1–3
  reports verbatim as historical records.
- **Resolution:** updated all listed living docs with accurate paths, phase
  status, test counts (35 native), review/independent-probe evidence, explicit
  symbol absence, and link targets; added Phase 4 documents and README links.
  Phase 1/2/3 reports were not rewritten.
- **Regression test:** Markdown local link scan and `ruff format --check`
  (Markdown code blocks) in Phase 4 validation; zero missing links.
- **Remaining status:** Fixed.

---

## CR-06 — Informational — `require_range` helper and `buffer:` category are internal-only; `value:` is reserved

- **Severity:** Informational.
- **Description:** `common.mojo::require_range` (lines 55–60) is not called by
  any public codec path; it is exercised only by `tests/mojo/test_safety.mojo`.
  The `buffer:` category is emitted only by that helper, and `value:` is listed
  in `ERRORS.md` as reserved but never raised in v0.1.0.
- **Root cause:** Phase 1 architecture intentionally included a defensive
  range-check helper for non-public loops/tests; `value:` was reserved for
  future validated options.
- **Affected files:** `mojo/mojo_binascii/common.mojo`, `docs/ERRORS.md`,
  `tests/mojo/test_safety.mojo`.
- **Reproduction:** grep `require_range(` and `"buffer:` across production
  modules (only `common.mojo` definition); grep `value:` (none in production).
- **Potential impact:** none; no public caller can trigger `buffer:` with typed
  spans, and no hidden internal errors leak from public functions.
- **Recommended fix:** keep as documented internal helper/reserved category, or
  remove only if future cleanup prefers; not a defect.
- **Resolution:** retained; documentation already describes
  `buffer:` as internal/defensive and `value:` as reserved. No change.
- **Regression test:** `test_safety.mojo::test_allocation_range_and_uu_limit`
  exercises `require_range` success/error paths.
- **Remaining status:** Accepted informational.

---

## CR-07 — Informational — Error-prefix wording differs between brief ("internal buffer:") and implementation (`buffer:`)

- **Severity:** Informational (terminology/documentation).
- **Description:** The Phase 4 brief lists the internal category as
  `internal buffer:`; the approved Phase 1 API (`API_SCOPE.md` §4) and the
  implemented/documented prefix is `buffer:`. No public codec path raises it.
- **Root cause:** descriptive wording in the brief vs the frozen literal error
  prefix chosen in Phase 1.
- **Affected files:** `mojo/mojo_binascii/common.mojo` (lines 58, 60);
  `docs/API_SCOPE.md`, `docs/ERRORS.md`.
- **Reproduction:** inspect `common.mojo` error literals
  (`buffer: negative byte range`, `buffer: byte range exceeds input`) and
  `ERRORS.md` §1.
- **Potential impact:** documentation/terminology only; no public API consumer
  sees this prefix because public loops derive validated bounds.
- **Recommended fix:** retain the approved `buffer:` literal to avoid a
  compatibility change; clarify wording in docs/report.
- **Resolution:** no code change; CODE_REVIEW/PHASE_4_REPORT note that
  `buffer:` is the implemented and documented prefix.
- **Regression test:** `test_safety.mojo` asserts `buffer:` for `require_range`
  boundary failures.
- **Remaining status:** Accepted informational.

---

## Finding status summary

| ID | Severity | Area | Status |
|---|---|---|---|
| CR-01 | Informational | `Incomplete` symbol vs scope | Documented, no code change |
| CR-02 | Low | Decode output ownership tests | **Fixed** (native test added; 35 tests) |
| CR-03 | Low | Duplicate hex-nibble helper | Accepted, no change |
| CR-04 | Informational | CRC-32 per-call table | Deferred to Phase 5 |
| CR-05 | Low | Living documentation drift | **Fixed** (docs updated) |
| CR-06 | Informational | Internal helper/reserved category | Accepted |
| CR-07 | Informational | `buffer:` vs "internal buffer:" wording | Accepted, clarified |
