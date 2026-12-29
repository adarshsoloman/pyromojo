# Code review — `mojo_binascii` v0.1.0 (Phase 4)

Independent engineering review of the native Mojo `binascii` implementation.
Detail on individual findings is in [`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md);
phase results are in [`PHASE_4_REPORT.md`](PHASE_4_REPORT.md).

## 1. Review scope

- Repository: `main` @ `40635a6385ee0037c621735548005916b601400b`; initial
  working tree contained only `?? libraries/binascii/` (no unrelated changes).
- Toolchain verified: `.pixi/envs/default/bin/mojo` = `Mojo 1.2.0 (2016d0cd)`
  with `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; oracle
  `/usr/bin/python3.12` = CPython 3.12.3; driver `.venv/bin/python` = 3.13.14;
  `.venv/bin/ruff` = 0.17.4; `pixi` CLI unavailable (no Pixi validation claimed).
- Production files inspected line-by-line:
  - `mojo/mojo_binascii/__init__.mojo` (8 lines)
  - `mojo/mojo_binascii/common.mojo` (60 lines)
  - `mojo/mojo_binascii/hex.mojo` (101 lines)
  - `mojo/mojo_binascii/base64.mojo` (156 lines)
  - `mojo/mojo_binascii/uu.mojo` (103 lines)
  - `mojo/mojo_binascii/qp.mojo` (204 lines)
  - `mojo/mojo_binascii/crc.mojo` (44 lines)
- Test infrastructure inspected: `tests/mojo/` (7 executables + support),
  `tests/python/` (framed CLI, `smoke_support.py`, `phase3_support.py`,
  `oracle_cli.py`, `generate_golden.py`, `run_phase3.py`, `golden/`, `reports/`),
  and `tests/run_tests.py`.
- Documentation inspected: `README.md` and all `docs/` files, including Phase
  1–3 reports and the living compatibility/error/implementation/security docs.

## 2. Review methodology

1. Static line-by-line control-flow, arithmetic, ownership, and bounds review of
   all seven production modules.
2. Cross-check of public signatures/defaults/exports against `API_SCOPE.md`,
   `README.md`, `IMPLEMENTATION.md`, and `COMPATIBILITY_MATRIX.md`.
3. Independent targeted edge-case differential probing using the pinned private
   Mojo CLI and CPython 3.12.3 oracle (below), designed separately from the
   Phase 3 generator logic.
4. Re-execution of native tests, Python smoke tests, the complete Phase 3
   suite, and tooling validation (accepted Phase 3 counts were preserved).
5. Documentation consistency scan and local Markdown link validation.

Independent edge probes executed during this review (all matched CPython
3.12.3; **232,279 cases, 0 mismatches**; temporary harness, not added to the
Phase 3 report counts):

| Probe | Cases |
|---|---:|
| Base64 all strings len ≤ 6 over `{A,=,!,\n}`, both strict/permissive | 10,922 |
| QP decode all strings len ≤ 5 over `{=,A,\r,\n,_}`, both header modes | 7,812 |
| QP encode all strings len ≤ 4 over same alphabet, all 8 option combos | 6,248 |
| UU all strings len ≤ 4 over the 7-byte set {0x23, 0x21, 0x20, 0x60, 0x0A, 0x09, 0x30} | 2,801 |
| Hex all strings len ≤ 3 over `{0,f,F,g,space,\n}` | 259 |
| Hex separator matrix: lengths 0–20 × bps −25…25 × 3 separator bytes | 3,213 |
| CRC-HQX all 65,536 initial values on `b"abc"` and on empty input | 131,072 |
| UU all 256 first bytes × 14 trailing patterns | 3,584 |
| CRC-32 initial values 0–65,535 on `b"abc"` | 65,536 |
| QP encode wrap-boundary matrix (lengths 70–82, 8 patterns, all options) | 832 |

## 3. Security review

- **Composition:** production modules import only `std.collections.List` and
  `std.utils.StaticTuple`; no FFI, Python runtime, unsafe pointers, global
  mutable state, or external dependencies.
- **Resource guards:** every allocating API computes an upper bound with
  checked arithmetic and calls `allocate_output` (or equivalent checked
  multiply/add) before `List[UInt8](capacity=...)`. `MAX_OUTPUT_BYTES =
  1,073,741,824` is a logical output guard, not an RSS limit; no fixed RSS
  ceiling or general DoS immunity is claimed.
- **Expansion bounds:** hex ≤ `2n + (n-1)` with separator; Base64 encode
  `4*ceil(n/3)+1`; Base64 decode `3*ceil(n/4)`; UU encode ≤ 62 bytes (input
  ≤ 45); UU decode ≤ 63 bytes (or 32-NUL empty quirk); QP decode ≤ `n`;
  QP encode conservative `4n + 8` (actual ≤ ~3.1n); CRC outputs O(1).
- **Bounds safety:** every index is derived from validated lengths or
  guarded (`index + 1 < length`, `pos < length`, `offset + k < length`); no
  unchecked slice/negative index. `bytes_per_sep` is validated to the C-int
  range `[-2147483648, 2147483647]` before negation/grouping.
- **Determinism:** all errors use fixed category strings and input-derived
  diagnostics (Base64 data count); no pointer/time/environment data.
- Verified adversarial framing guard in the private CLI rejects frame lengths
  above 64 MiB before allocation (Phase 3, re-run in Phase 4 validation).

## 4. Arithmetic and overflow review

- `common.mojo::checked_output_mul`: rejects negative inputs first; handles
  zero; checks `a > MAX_OUTPUT_BYTES // b` before multiplying (`b > 0`), so
  `a * b` cannot exceed the guard and cannot overflow `Int`.
- `common.mojo::checked_output_add`: rejects negative inputs; checks
  `a > MAX_OUTPUT_BYTES - b`; both operands non-negative and `MAX_OUTPUT_BYTES`
  is small, so the subtraction cannot overflow `Int` and the check is
  equivalent to `a + b > MAX_OUTPUT_BYTES` (including huge `b`).
- `common.mojo::ceil_div`: requires `n >= 0`, `d > 0`; computes `n // d` and
  adds 1 only when remainder nonzero; for `n = Int_max` a remainder of 0 when
  `d = 1`, and for `d > 1` the quotient is strictly less than `n`, so no
  addition overflow.
- Per-module arithmetic:
  - `hex.mojo`: separator count `(length - 1) // step` with `step = |bps|`;
    `bps` is C-int-bounded (±2^31) so negation is safe in 64-bit `Int`;
    output loop matches the computed separator count exactly. `a2b_hex` checks
    `length % 2` before pairs; `(high << 4) | low` fits `UInt8`.
  - `base64.mojo`: `groups = ceil_div(length, 3)`; `4*groups + newline` checked;
    decode capacity `3 * ceil_div(length, 4)` is a proved upper bound; all
    shifts/masks fit `UInt32`/`UInt8`; `value` ranges 0–63.
  - `uu.mojo`: `length > 45` rejected before encode size; `groups = ceil_div(n,3)`;
    `(Int(data[0]) + 224) & 63` stays 0–63; decoder `leftbits` bounded 0–11,
    `leftchar` masked to ≤5 bits after each emitted byte; `bin_len` output
    allocation ≤63; no unchecked arithmetic.
  - `qp.mojo`: `4*length` and `+8` use checked helpers; `linelen` bounded by
    wrapping resets; `index + 1` guarded before lookahead; decode capacity
    `length` bounds output; `(high << 4) | low` fits `UInt8`.
  - `crc.mojo`: all operations on `UInt32`/`UInt16`; masks/shift casts explicit;
    table index masked to 0xFF; no signed narrowing; CRC-HQX stays 16-bit.
- Numeric narrowing: C-integer boundary enforced at API boundary; Mojo `Int`
  is 64-bit; explicit `UInt8` conversions occur only on proven 0–255 results.

## 5. Memory and ownership review

- Inputs are borrowed read-only `Span[UInt8, _]` parameters; no struct or
  closure stores a span beyond the call.
- Every allocating function creates a fresh `List[UInt8]` and returns it by
  transfer (`out^`); errors discard the local list before return; no partially
  built output escapes.
- No binary data passes through `String`/UTF-8: `String` is used only for
  error messages and dynamic Base64 data count; outputs are raw bytes.
- Embedded NUL/high bytes preserved; 0x00–0xFF verified exhaustively in Phase 3
  and independently.
- CRC-32 allocates only a local 256-entry table; CRC-HQX no heap allocation.
- Existing native tests covered encode output independence; Phase 4 review
  identified a native test gap for decode output independence/input
  immutability and added `test_decode_output_independence_and_input_immutability`
  in `tests/mojo/test_safety.mojo`. No production memory defect was found.

## 6. API review

- `__init__.mojo` re-exports exactly the 12 approved functions/aliases
  (`a2b_uu`, `b2a_uu`, `a2b_base64`, `b2a_base64`, `a2b_qp`, `b2a_qp`,
  `a2b_hex`, `b2a_hex`, `hexlify`, `unhexlify`, `crc32`, `crc_hqx`) and the two
  constants (`MAX_OUTPUT_BYTES`, `MAX_UU_BYTES`); no internal helpers or
  constants are exported.
- Signatures/defaults match `API_SCOPE.md`: `backtick=False`, `newline=True`,
  `strict_mode=False`, `header=False`, `quotetabs=False`, `istext=True`,
  `sep=None`, `bytes_per_sep=1`, `crc=0` (crc32), required `crc` (crc_hqx).
- `hexlify`/`unhexlify` delegate to `b2a_hex`/`a2b_hex`; behavior verified
  equivalent in Phase 3 and independent probes.
- No `Incomplete`/`Error` symbol or class is exported. This matches the approved
  Phase 1 scope (`API_SCOPE.md` §2/§6 explicitly excludes Python exception
  types) and the documented typed deviation; the Phase 4 brief's mention of an
  `Incomplete` symbol is recorded as documentation/specification wording in
  `REVIEW_FINDINGS.md` CR-01. Adding a symbol would expand the frozen API, so
  no code change was made; docs now state the absence explicitly.
- Return types match docs: owned `List[UInt8]`; `UInt32` (`crc32`), `UInt16`
  (`crc_hqx`), total/non-raising.

## 7. Error-handling review

- Deterministic prefixes implemented: `alphabet:`, `padding:`, `length:`,
  `overflow:`, `size:`, and internal `buffer:` (the brief's phrase "internal
  buffer:" refers to this `buffer:` prefix; see CR-07). `value:` is documented
  as reserved and unreachable in v0.1.0.
- Category consistency: hex invalid → `alphabet:`; odd → `length:`; Base64
  strict invalid → `alphabet:`; padding/leading/discontinuous/excess →
  `padding:`; length-1-mod-4 → `length:` with `(N)` detail; UU illegal →
  `alphabet:`; UU trailing/limit → `length:`; separator overflow →
  `overflow:`; output guards → `size:`.
- Ordering preserved: hex odd-length before digit validation; Base64
  leading→alphabet→discontinuous→excess→end-state; UU illegal-only-while-emitting
  then trailing garbage; `bytes_per_sep` validated before allocation/grouping.
- No silent fallback/truncation; QP malformed inputs are intentionally lenient
  as in CPython with no data error path; `size:` never truncates output.
- Internal `buffer:` errors are unreachable through public typed inputs (used by
  defensive `require_range` helper only; tested in `test_safety.mojo`).

## 8. Test coverage review

- Phase 3 suite (executed and re-run in Phase 4): golden 6,920; drift 5/5;
  curated differential 6,920; single-byte 5,888; two-byte 1,507,328; three-byte
  partition 62,192; randomized 4,800 (4 seeds); metamorphic 960 assertions;
  adversarial 1,242 cases; private-CLI framing 10 checks. **Zero mismatches.**
- Coverage qualification: the complete 16,777,216-input three-byte space was
  **not** exhausted; only the deterministic 2,704-input partition was run. Do
  not describe three-byte coverage as exhaustive.
- Native tests: 7 executables, **35 tests** after Phase 4 (all passing).
- Python smoke: 5 pytest tests (all passing).
- Golden drift: `generate_golden.py --check` reports no drift.
- Independent review probes: 232,279 additional targeted cases, 0 mismatches
  (table in §2).
- Resource-limit coverage: checked arithmetic helpers and `MAX_UU_BYTES`
  boundary tested natively; `MAX_OUTPUT_BYTES` guard not triggered end-to-end
  (would require ~1 GiB allocation / >64 MiB CLI frame); no claim of full
  process-RSS verification in Phase 4.

## 9. Maintainability review

- Module boundaries are clear and match `ARCHITECTURE.md` (one module per codec
  family plus `common` and `crc`); no cross-library imports or circular
  dependencies.
- Internal helpers are small and private; public surface is minimal.
- Accepted observations (no change in Phase 4):
  - `_hex_digit_value` in `hex.mojo` and `_qp_hex_value` in `qp.mojo` are
    identical 9-line nibble decoders; duplication is small and both are covered
    by exhaustive tests; sharing was deferred to avoid unrelated refactoring
    (CR-03).
  - `crc32` rebuilds its local 256-entry table per call to preserve zero global
    state; correctness is verified and optimization belongs to Phase 5 (CR-04).
  - `require_range` and the `value:` category are documented internal/reserved
    surfaces with no public code path (CR-06).
- Comments/docstrings accurately describe non-obvious state rules (Base64
  state machine, QP first-newline/dot rules, UU bit packing).
- Living documentation was updated to remove stale Phase 2/3 status, paths,
  validation counts, and `Incomplete` symbol wording; historical phase reports
  remain historical records.

## 10. Final findings summary

| Severity | Count | IDs |
|---|---:|---|
| Critical | 0 | — |
| High | 0 | — |
| Medium | 0 | — |
| Low | 3 | CR-02 (fixed, test), CR-03 (accepted, no change), CR-05 (fixed, docs) |
| Informational | 4 | CR-01, CR-04, CR-06, CR-07 |

- **Production Mojo files changed:** none.
- **Code/test edits:** one native regression test added
  (`tests/mojo/test_safety.mojo`), native count 34 → 35.
- **Documentation edits:** README, `ERRORS.md`, `IMPLEMENTATION.md`,
  `TESTING_STRATEGY.md`, `ARCHITECTURE.md`, `SECURITY_ANALYSIS.md`,
  `COMPATIBILITY_MATRIX.md`; new `CODE_REVIEW.md`, `REVIEW_FINDINGS.md`,
  `PHASE_4_REPORT.md`.
- **Review conclusion:** implementation is structurally sound, bounds-safe,
  deterministic, and accurately documented within the approved typed scope; it
  is safe to proceed to Phase 5 performance benchmarking.
