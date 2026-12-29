# Implementation plan — `binascii` Phase 2 and later

This is the proposed Phase 2 plan derived from Phase 1 findings. **Phase 1 does
not create production modules, tests, manifests, or root integration.** Wait
for explicit Phase 1 acceptance before starting Phase 2.

## 1. Fixed design decisions carried into Phase 2

- Package: `libraries/binascii/mojo/mojo_binascii/` with modules `__init__`,
  `common`, `hex`, `base64`, `uu`, `qp`, `crc`.
- Inputs: borrowed `Span[UInt8, _]`; outputs: owned `List[UInt8]`; CRC returns
  `UInt32`/`UInt16`. No Python runtime/FFI, no `std.base64`, no cross-library
  imports.
- Options: direct typed default parameters (`backtick`, `newline`,
  `strict_mode`, `header`, `quotetabs`, `istext`, `sep: Optional[UInt8] =
  None`, `bytes_per_sep: Int = 1`); keyword calls verified in Mojo 1.2.0.
- Exports: all 12 functions/aliases plus `MAX_OUTPUT_BYTES` and `MAX_UU_BYTES`.
- Error categories: `alphabet:`, `padding:`, `length:`, `overflow:`, `value:`,
  `size:` (+ internal `buffer:`), mapping defined in
  [`API_SCOPE.md`](API_SCOPE.md) and
  [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md).
- CPython quirks to match (golden-pinned): UU empty-input 32-NULs and
  length-byte formula/trailing rules; Base64 strict/permissive padding and
  excess rules, pad-bit non-validation, no `Incomplete`; QP decode
  invalid-escape pairing/`=\r` skip/header fallback; QP encode all option
  rules, lone-dot next-byte rule, 76-column wrap and first-newline soft-break
  style; hex separator grouping and C-int range; CRC vector/incremental
  behavior.
- Explicit typed deviations: no Python `str`/buffer protocol, no Python
  exception classes, single `UInt8` separator (non-ASCII Latin-1 str quirk out
  of scope), typed CRC initial values (no arbitrary-int/bool/float coercion),
  fixed 1 GiB logical output guard.

## 2. Phase 2 implementation sequence

### Step 2.1 — Package skeleton and common helpers

- Create `mojo/mojo_binascii/common.mojo` with:
  - `MAX_OUTPUT_BYTES = 1073741824`, `MAX_UU_BYTES = 45`;
  - checked `mul`/`add`/ceiling division and `size:` error helpers;
  - checked output allocation helper;
  - defensive byte-range helper;
  - only truly shared ASCII/hex helpers (avoid over-abstraction).
- Create `__init__.mojo` exports (initially stubs not allowed; add exports as
  functions are implemented).
- Add `tests/mojo/test_support.mojo` and `test_safety.mojo` for size/range
  arithmetic without giant allocations.
- Gate: all modules compile with pinned Mojo 1.2.0; safety tests pass.

### Step 2.2 — Hexadecimal (`hex.mojo`)

- Implement `b2a_hex`, `hexlify`, `a2b_hex`, `unhexlify` with lowercase output,
  exact odd-before-digit validation ordering, optional single-byte separator,
  positive/negative/zero grouping, and `bytes_per_sep` C-int range check
  (`overflow:`).
- Output guard: `2n` without separator / `3n` conservative (or exact) with
  separator using checked arithmetic.
- Tests (`test_hex.mojo`): all 256 bytes, all valid/invalid ASCII inputs,
  empty/odd/ordering, separator positions/boundaries, C-int boundaries,
  alias equality, output independence.
- Gate: native tests pass; no OOB.

### Step 2.3 — Base64 (`base64.mojo`)

- Implement `b2a_base64` (newline default true; empty cases) with checked
  `4*ceil(n/3)+1` bound.
- Implement `a2b_base64` with explicit strict/permissive state machine
  reproducing probe cases:
  - permissive ignore-all-non-alphabet behavior (64 data bytes alter data;
    others ignored; `=` handling/excess acceptance);
  - strict alphabet/whitespace/leading/discontinuous/excess rules and
    observed trailing-`=` edge;
  - no pad-bit validation; no `Incomplete`; exact error categories/order.
- Output bound `3*ceil(n/4)` checked before allocation.
- Tests (`test_base64.mojo`): encode sizes/all bytes/newline; decode named
  matrix; 0..8 × 0..4 padding matrix; 256 strict alphabet/injection maps;
  2,801 exhaustive short cases (or equivalent deterministic native loop);
  error ordering.
- Gate: native tests pass; all 2,801 short inputs match oracle expectations.

### Step 2.4 — UU (`uu.mojo`)

- Implement `b2a_uu` (max 45; length char; 6-bit data; backtick zero; newline).
- Implement `a2b_uu`: length-byte formula, 67-valid-char map (space/backtick/
  LF/CR = 0), zero-fill of missing chars, trailing allowed `{10,13,32,96}`,
  `illegal char` / `trailing garbage`, explicit empty-input 32-NUL quirk.
- Tests (`test_uu.mojo`): encode 0–46/default+backtick; single-byte maps;
  roundtrip 0–45; first-byte length map; data-char map; trailing map;
  truncations; multi-line/trailing errors; empty quirk.
- Gate: native tests pass; no unbounded allocation (output ≤63).

### Step 2.5 — Quoted-printable (`qp.mojo`)

- Implement `a2b_qp` lenient decoder: escape hex, `=\n`/`=\r\n`, `=\r`
  skip-to-LF, `=` pairing/fallback, header `_`/`=5F`, raw high/NUL pass-through,
  trailing `=` drop; output ≤ input length; guaranteed forward progress.
- Implement `b2a_qp` encoder: safe-byte classification, all option combos,
  space/tab/trailing/istext/header/underscore rules, lone-dot next-byte rule
  (`0`, `10`, `13`, EOF), 76-column wrapping with soft-break reserve and
  first-newline style (LF/CRLF), CR/LF handling; conservative checked output
  bound; no data error path.
- Tests (`test_qp.mojo`): all 2,048 single-byte option outputs; decode named
  cases, equals runs, invalid escapes, soft breaks, header; wrap/dot/soft-break
  cases; no panic on malformed sequences.
- Gate: native tests pass; all probe QP matrices match; no quadratic behavior.

### Step 2.6 — Checksums (`crc.mojo`)

- Implement `crc32(data, crc: UInt32 = 0) -> UInt32` with generated 256-entry
  table or comptime table; initial/final XOR; incremental semantics.
- Implement `crc_hqx(data, crc: UInt16) -> UInt16` with poly `0x1021`, explicit
  masking/width handling, high-bit boundary correctness.
- Tests (`test_crc.mojo`): vectors (`abc`, `123456789`, empty, all 256,
  init/ffff), incremental splits, output ranges, typed initial states.
- Gate: native vectors match CPython exactly.

### Step 2.7 — API, manifest, docs, and smoke

- Export all planned public symbols in `__init__.mojo`.
- Add `libraries/binascii/pixi.toml` following repository conventions (no
  fabricated lockfile; Pixi CLI unavailable).
- Update `README.md`/docs to reflect implemented status honestly; preserve
  Phase 1 documents.
- Add minimal Python smoke tests if following repository convention; do not
  start Phase 3 differential campaigns yet.
- Gate: full native suite passes; all production modules compile with pinned
  toolchain; no root files modified until release/integration phases.

## 3. Phase 2 acceptance criteria

- All seven production modules compile with `Mojo 1.2.0 (2016d0cd)` and
  contain no dead stubs/unimplemented exports.
- All planned public functions and constants exported; no unsupported HQX
  stubs.
- Native tests cover every function, option combination, observed quirk,
  boundary, and size guard; all pass.
- Error categories and exact output behavior match every Phase 1 probe case
  selected as native/regression vectors.
- No unsafe pointers, no Python/FFI, no cross-library imports, no hidden state.
- Checked arithmetic guards all allocations; no reachable OOB/panic paths.
- Documentation accurately describes implemented behavior; no false claims of
  Phase 3 compatibility verification.

## 4. Phase 3+ outline (future, not started)

- **Phase 3:** golden corpus from CPython 3.12.3 with drift check; framed Mojo
  CLI; differential runner/comparator; fixed-seed randomized campaigns;
  round-trip/metamorphic properties; adversarial/error tests; compatibility
  report with actual counts; no Unicode table matrix (byte-only library, stated
  explicitly).
- **Phase 4:** code review focused on QP/Base64/UU state machines, CRC overflow
  masks, bounds, error mapping, tests/docs accuracy.
- **Phase 5:** correctness-gated benchmarks per
  [`BENCHMARKING_STRATEGY.md`](BENCHMARKING_STRATEGY.md); memory/RSS
  methodology; no premature SIMD/architecture changes.
- **Phase 6:** release manifest/notices/README/changelog/tag/release with
  explicit approval; root integration conventions.

## 5. Known uncertainties/risks to resolve in Phase 2

1. **QP exact state machine:** The most intricate behavior. Phase 1 recorded
   extensive maps/cases, but Phase 2 must prove the implementation reproduces
   every map boundary (wrap reservation, first-newline style, trailing-space
   header interaction, invalid `=` fallback, `=\r` skip). If any edge remains
   ambiguous, extend probes and document; do not guess.
2. **Base64 strict edge correctness:** Reproduce exact matrix behavior,
   including acceptance of trailing `=` after complete quads and rejection of
   excess padding; run exhaustive short checks in native and Phase 3.
3. **UU empty-input quirk:** Confirm explicit matching behavior is acceptable
   and covered; it is deterministic/bounded.
4. **Mojo narrowing/overflow:** Verify UInt16/UInt32 shift/xor behavior with
   explicit masks; test high-bit CRC-HQX cases and large input values.
5. **Performance of QP/Base64 encoding:** Keep scalar simple first; optimize
   only in Phase 5 with evidence. No SIMD/architecture change in Phase 2.
6. **API ergonomics:** Direct default parameters were verified; if compiler
   edge cases arise, use a small options struct only where necessary and
   document.

## 6. Immediate next action

Await explicit acceptance of Phase 1. Then begin Step 2.1 under the pinned
toolchain, preserving all Phase 1 artifacts and unrelated working-tree changes.
