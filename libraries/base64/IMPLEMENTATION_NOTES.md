# Implementation notes — `base64` v0.1.0 (Stages 2–5)

This document records what was actually implemented in Stage 2, the Stage 3
compatibility fix and validation, the Stage 4 review fixes, the Stage 5
performance work, how it works, and where it intentionally differs from the
Stage 1 blueprint. Stage 1 research findings remain in
`docs/RECONNAISSANCE.md` and the design documents; Stage 5 measurements are in
`docs/PERFORMANCE_REPORT.md`.

## 1. Implemented modules and public API

Package root: `libraries/base64/mojo/mojo_base64/`.

| Module | Contents |
|---|---|
| `__init__.mojo` | Re-exports `b16encode`, `b16decode`, `b32encode`, `b32decode`, `b32hexencode`, `b32hexdecode`, `B32DecodeOptions`, `b64encode`, `b64decode`, `standard_b64encode`, `standard_b64decode`, `urlsafe_b64encode`, `urlsafe_b64decode`, `B64EncodeOptions`, `B64DecodeOptions`, `b85encode`, `b85decode`, `a85encode`, `a85decode`, `A85EncodeOptions`, `A85DecodeOptions`, `encodebytes`, `decodebytes`, `MAXLINESIZE`, `MAXBINSIZE`, `MAX_OUTPUT_BYTES`. |
| `common.mojo` | `MAX_OUTPUT_BYTES = 1073741824`, `size_error`, `checked_output_mul`, `checked_output_add`, `ceil_div`, `allocate_output`, `require_range`. |
| `tables.mojo` | Compile-time `StaticTuple` alphabets `B16_ALPHABET`, `B32_ALPHABET`, `B32HEX_ALPHABET`, `B64_ALPHABET`, `B85_ALPHABET`; 256-entry `Int8` reverse maps `B32_DECODE`, `B32HEX_DECODE`, `B64_DECODE`, `B85_DECODE`; `UINT32_MASK`. (`B16_DECODE` was removed in Stage 5 after Base16 decode moved to arithmetic nibble mapping; `B64_MASK`/`B32_MASK` were removed in Stage 4.) |
| `base16.mojo` | `_b16_value`, `b16encode`, `b16decode` (single-pass arithmetic even-length decode; validation-before-length for odd input). |
| `base32.mojo` | `B32DecodeOptions`, `_b32encode`, `_b32decode`, `b32encode`, `b32decode`, `b32hexencode`, `b32hexdecode`. |
| `base64.mojo` | `B64EncodeOptions`, `B64DecodeOptions`, `_wire_value`, `_b64_char`, `_b64encode_append`, `_b64encode_with`, `_b64_value_fast`, `_alt_decode_value`, `_fast_path_allowed`, `_b64decode_scalar`, `_b64_permissive_fast`, `_b64decode_with`, `b64encode`, `b64decode`, `standard_b64encode`, `standard_b64decode`, `urlsafe_b64encode`, `urlsafe_b64decode`. |
| `base85.mojo` | `B85_POWERS`, `A85EncodeOptions`, `A85DecodeOptions`, `_append_b85_group`, `b85encode`, `b85decode`, `_append_a85_group`, `a85encode`, `a85decode`. |
| `multiline.mojo` | `MAXLINESIZE = 76`, `MAXBINSIZE = 57`, `encodebytes` (direct chunk append via `_b64encode_append`), `decodebytes`. |

No public `*_into` APIs, streaming classes, file-object helpers, or CLI entry
points exist in v0.1.0.

## 2. Options structs and ownership

All option structs derive `Copyable, Movable, ImplicitlyCopyable` and hold only
scalar or `StaticTuple` fields (spans cannot be struct fields in Mojo 1.2.0).

- `B64EncodeOptions`: default constructor (`has_altchars=False`), static
  `with_altchars(altchars)` validates length 2 and raises
  `value: altchars must have length 2`.
- `B64DecodeOptions`: default constructor (`validate=False`,
  `has_altchars=False`), static `with_altchars(altchars)` (same validation),
  static `with_validate(validate)`.
- `B32DecodeOptions`: `casefold`, `has_map01`, `map01`, `map01_length`; default
  constructor; `with_casefold`; `with_map01(map01)` records the length/first
  byte without raising.
- `A85EncodeOptions`: `foldspaces`, `wrapcol`, `pad`, `adobe`; default
  constructor; static `with_pad`, `with_adobe`, `with_foldspaces` (each returns
  a fresh options value with that single flag set; callers combine by setting
  fields directly).
- `A85DecodeOptions`: `foldspaces`, `adobe`, `ignore_mask: StaticTuple[UInt64,
  4]`; default mask has bits for space (32), tab (9), newline (10), CR (13), and
  vertical tab (11), and **not** form feed (12); static `with_adobe`,
  `with_foldspaces`, `from_ignorechars(chars)`; method `ignores(byte)`.
  Copying is value semantics; no owned `List` is involved.

Inputs are borrowed `Span[UInt8, _]`; outputs are owned `List[UInt8]` returned
with `^`. Public functions return new lists only; no destination is mutated on
success or failure.

## 3. Internal algorithms

### Base16

- Encode precomputes `2 * n`, emits high then low nibble via `B16_ALPHABET`.
- Decode (Stage 5 arithmetic fast path): `_b16_value` maps ASCII `0-9` to
  0–9 and `A-F` (optionally folded `a-f` when `casefold=True`) to 10–15
  without a reverse table. For even lengths, a single pass validates and packs
  pairs into bytes; invalid bytes raise `alphabet: non-base16 digit found`.
  For odd lengths, all characters are validated first and then
  `length: odd-length string` is raised, preserving CPython's ordering
  (`casefold=True` also preserves the observed lowercase odd-input ordering).
  Empty input yields empty output.

### Base32 / Base32hex

- Encode processes 5-byte groups into a `UInt64` accumulator (zero-extended),
  emits 5-bit digits from the alphabet, and appends `=` padding based on the
  partial-group length (1 -> 2 digits + 6 `=`, 2 -> 4+4, 3 -> 5+3, 4 -> 7+1,
  5 -> 8+0). Output capacity is `8 * ceil_div(n, 5)`.
- Decode first requires `len % 8 == 0` (`padding: incorrect padding`); then, for
  standard Base32 only, rejects `map01_length != 1` with
  `value: map01 must have length 1` (after the length check, matching CPython's
  ordering). Stage 3 refined this to match CPython's transform-then-rstrip
  order: a shared `_b32_translate` helper applies map01 (`0` -> `O`, `1` ->
  configured byte) followed by optional ASCII `a-z` casefold to each byte; the
  helper is used both to count trailing `=` in the transformed stream and to
  decode data groups up to 8 symbols through the reverse table into a `UInt64`
  accumulator. This matters when map01 itself is `=` (e.g. trailing `1` becomes
  padding). Partial final quanta are left-shifted to 40 bits and emit
  `5/4/3/2/1` bytes for data lengths `8/7/5/4/2`. Pad counts are validated
  after data digits, allowing only `{0, 1, 3, 4, 6}`; otherwise
  `padding: incorrect padding` (preserves CPython's digit-before-padding
  precedence).
- Base32hex uses the same engine with `B32HEX_*` tables and no map01.

### Base64

- Encode (`_b64encode_with` -> `_b64encode_append`): standard encode processes
  full 3-byte groups directly without the earlier accumulator/inner loops,
  maps digits 0–63 with `_b64_char` arithmetic, and handles 1/2-byte tails with
  `=` padding. `altchars` encoding keeps the `_wire_value` mapping over
  `B64_ALPHABET`; capacity is `4 * ceil_div(n, 3)`. `_b64encode_append` is
  shared with `encodebytes` so chunks are appended directly into the final
  list.
- Decode (`_b64decode_with`) has three layers, all producing CPython-exact
  results:
  1. **Clean-quad fast path** for `len % 4 == 0` when altchars are absent or
     non-alphabet (`_fast_path_allowed`): decodes 4 chars per iteration using
     `_b64_value_fast` / `_alt_decode_value` branchless arithmetic and handles
     a final `xx==` or `xxx=` quad directly. Any unusual byte, padding form, or
     mid-stream '=' sets `ok=False` and falls through.
  2. **Permissive streaming fast path** (`_b64_permissive_fast`) for
     `not has_altchars and not validate` when the clean path did not succeed:
     skips any non-alphabet bytes (including newlines/spaces), decodes phases
     0–3, accepts only completed padding forms (returning early at padding
     completion exactly like the scalar state machine), and returns false to
     fall back for anything unusual.
  3. **Scalar state machine** (`_b64decode_scalar`, the Stage 2/3 original):
     single pass with `quad_pos`, `leftchar`, `pads`, `padding_started` and
     `_translate_alt`; handles strict/permissive quirks, altchars overlap
     last-write-wins, all error ordering, and malformed inputs.
  - The scalar path preserves observed CPython rules: permissive skips
    non-alphabet bytes, accepts `YWJj====`, `YQ==YQ==` -> `a`; strict rejects
    leading padding, non-alphabet bytes, discontinuous padding, and excess data
    after completed padding, while accepting `YWJj====` and rejecting `YQ===`.
- Standard/URL-safe wrappers share `_b64encode_with`/`_b64decode_with`; only
  the standard alphabet encode fast path uses `_b64_char` (altchars/URL-safe
  encode continue through `_wire_value`).

### Base85 (RFC 1924)

- `B85_POWERS = StaticTuple[UInt64, 5](52200625, 614125, 7225, 85, 1)`.
- Encode: big-endian groups of up to 4 bytes; without `pad`, a partial group
  emits `take + 1` digits; with `pad`, every group emits 5 digits. Digits are
  extracted by division/modulo by powers of 85 against `B85_ALPHABET`. No `z`
  shorthand. Capacity matches exact output size.
- Decode: groups of up to 5 characters; each slot is validated first (using `~`
  byte 126 as the short-final-group sentinel) so a bad character wins over
  overflow, then accumulated in `UInt64` with `acc = acc * 85 + digit`. Values
  above `0xFFFFFFFF` raise `overflow: base85 overflow in hunk starting at byte
  N` before narrowing to `UInt32`; partial groups emit `take - 1` high-order
  bytes.

### Ascii85

- `_append_a85_group`:
  - all-zero word: with `not pad and take < 4`, appends `take + 1` `!` bytes
    (CPython expands to `!!!!!` then truncates); otherwise appends `z` (even
    when `pad=True`);
  - `foldspaces` + `acc == 0x20202020` appends `y`;
  - otherwise emits 5 (or `take + 1` unpadded partial) digits `33 + digit`.
- `a85encode` builds the raw payload, then:
  - `wrapcol == 0`: returns raw, or `<~` + raw + `~>` when `adobe`;
  - `wrapcol != 0`: clamps width to at least 1 (at least 2 when `adobe`), counts
    `<~` against line length in Adobe mode, inserts `\n` when a line is full,
    and before `~>` inserts `\n` if `line_length + 2 > width`.
  - Wrapped capacity is conservatively `2 * encoded_max + 8`.
- `a85decode`:
  - Adobe mode requires a suffix `~>` (`padding: ascii85 stream must end with
    ~>`), strips optional `<~` prefix and `~>` suffix, and processes payload.
  - Scans payload plus four `u` (117) sentinel bytes so residual tuples flush.
    `33..117` bytes accumulate into a 5-tuple; full tuples accumulate in
    `UInt64`, reject `> 0xFFFFFFFF` (`overflow: ascii85 overflow`), and emit 4
    big-endian bytes.
  - `z` emits four zero bytes only outside a 5-tuple; `y` emits four spaces
    only with `foldspaces` and outside a 5-tuple; bytes accepted by the ignore
    mask are skipped; anything else raises `alphabet: non-ascii85 digit found`.
  - Drops trailing padding bytes with `padding = 4 - len(current); keep =
    max(0, len(out) - padding); out.resize(keep, 0)`.

### Multiline

- `encodebytes` returns an empty list for empty input; otherwise chunks at
  `MAXBINSIZE = 57`, appends each chunk's Base64 output directly to the final
  list via `_b64encode_append` (no temporary per-chunk `List` allocation), and
  appends `\n` after every chunk (including the last). Capacity is
  `4 * ceil_div(n, 3) + ceil_div(n, 57)`.
- `decodebytes` delegates to permissive `b64decode` over the whole span. With
  the Stage 5 permissive fast path, newline-bearing valid input is decoded by
  the streaming scanner; weird padding/values still fall back to the scalar
  state machine, preserving `decodebytes(b"YQ==\nYWI=\n") == b"a"` and all
  malformed behavior.

## 4. Lookup-table decisions

- Tables are written as literal `comptime StaticTuple` entries in `tables.mojo`
  (and `B85_POWERS` in `base85.mojo`), independently derived from RFC 4648,
  RFC 1924, and Ascii85 definitions. No CPython or third-party table source was
  copied.
- Reverse maps are `Int8` arrays of length 256 with `-1` for invalid bytes;
  runtime indexing always uses `Int(byte)` after bounds are structurally
  guaranteed (`UInt8` -> 0..255). Current reverse maps are used by Base32,
  Base32hex, Base64 scalar decode/altchars validation, and Base85.
- A 256-entry table and runtime `UInt8`/`Int` indexing were probed live on Mojo
  1.2.0 in Stage 2 (full probe run 0.93 s on this host). Stage 5 microbenchmarks
  showed runtime `StaticTuple` indexing overhead dominates tight decode loops
  when used per byte (bounds-checked indexing and signed conversion), so the
  hot Base16 decode and Base64 fast paths use branchless arithmetic mapping
  instead. Base16's reverse map was removed; Base64 keeps its reverse map for
  the scalar fallback and altchars validation.
- Only `UINT32_MASK` remains from the earlier mask constants (used by Base85/
  Ascii85). Ascii85 ignore sets use a 256-bit `StaticTuple[UInt64, 4]` mask
  rather than a byte list.

## 5. Memory ownership and bounds safety

- No unsafe pointers or intrinsics. Only `Span`/`List` indexing with loops whose
  bounds are derived from validated lengths (`for range(...)` or `while offset <
  length` with `take <= remaining`).
- Mojo out-of-bounds indexing aborts the process, not a catchable error
  (verified); all codec loops avoid OOB by construction. `common.require_range`
  provides explicit checked validation and is tested in `test_safety.mojo`.
- Narrowing casts (`UInt64 -> UInt32`, `UInt32 -> UInt8`) occur only after
  explicit range/value checks or with known ranges; Base85/Ascii85 overflow is
  checked against `UINT32_MASK` before narrowing.
- Base64/Base32/Base85/Ascii85 decode capacity is computed before allocation
  with checked helpers; Base64/Base32/etc. rely on appends without resizing in
  loops.
- Internal append helpers accept `mut List[UInt8]`; a probe confirmed that a
  raising helper leaves bytes appended before the error. Public functions
  discard the local list on error, so no partial result escapes.

## 6. Error handling and allocation policy

- Error prefixes implemented: `alphabet:`, `padding:`, `length:`, `overflow:`,
  `value:`, `size:`, plus internal `buffer:` from `require_range` (tested, not
  reachable from public codec calls with valid loop bounds).
- Messages keep useful diagnostic facts (Base85 bad char position and overflow
  hunk start byte) but are lowercase/native strings, not Python exception text.
- `MAX_OUTPUT_BYTES = 1073741824` (1 GiB). `checked_output_mul` checks
  `a > MAX_OUTPUT_BYTES // b`; `checked_output_add` checks
  `a > MAX_OUTPUT_BYTES - b`; both reject negative inputs; `ceil_div` validates
  non-negative numerator and positive denominator; `allocate_output` re-checks
  bounds before `List[UInt8](capacity=size)`. Public allocating APIs call these
  before allocation. Giant allocations near 1 GiB are not exercised in tests;
  the guard is tested via arithmetic/range paths and small inputs.

## 7. Validation performed in Stage 2 (historical)

Executed with the pinned Mojo 1.2.0 (`2016d0cd`) and exact CPython 3.12.3:

- `scripts/run_library_tests.py base64`:
  - golden vector drift check: 195 cases, clean;
  - pytest: 13 passed;
  - native builds/runs: `test_base16` (3), `test_base32` (5), `test_base64` (4),
    `test_base85` (4), `test_multiline` (2), `test_options` (4), `test_safety`
    (2) — 24 tests passed.
- `ruff check libraries/base64` and `ruff format --check libraries/base64` —
  clean (after formatting pass if needed; see final Stage 2 report).
- `git diff --check` — clean.
- Ad-hoc 2,000-case seeded sweep via `/tmp` script — 0 failures (not committed,
  not formal Stage 3 coverage).
- README quick-start example compiled and ran with pinned compiler; output
  matched.
- `pixi` CLI unavailable; manifest added but not Pixi-validated; no lockfile.

## 8. Known limitations and deferred work

- Scalar implementation only; no SIMD paths (Stage 5 executed the scalar
  baseline and optimization experiments; SIMD remains deferred as a future
  candidate — see `docs/PERFORMANCE_REPORT.md` §14).
- No public `*_into`, streaming APIs, legacy file-object `encode`/`decode`, or
  CLI.
- Errors are `MessageError`/Mojo `Error` strings with category prefixes, not
  Python exception classes or exact messages.
- 1 GiB output guard is an intentional Mojo-specific deviation from CPython;
  huge allocations were not exercised, and async/streaming memory behavior is
  out of scope.
- Input is `Span[UInt8, _]` only; no Python `str`/buffer-protocol coercion.
- Historical Stage 2 status: golden vectors were representative (195 cases) and
  the full differential campaign was pending; **Stage 3 completed this** (see
  §10, `DIFFERENTIAL_TEST_REPORT.md`, `COMPATIBILITY_SIGNOFF.md`).
- Historical Stage 2 status: Base85/Ascii85 release gate pending; **passed in
  Stage 3** (see §10).
- Stage 5 benchmarks and memory measurements now exist under
  `benchmarks/results/` (`baseline.json`, `optimized.json`, `memory.json`, and
  experiment files); see `docs/PERFORMANCE_REPORT.md`. Process peak RSS is
  full-dataset only (not per-workload); exact allocation counts are not
  instrumented.
- `libraries/base64/pixi.toml` exists for convention but Pixi tooling was not
  available to validate it.

## 9. Deviations from the Stage 1 design (updated through Stage 3)

1. **`A85DecodeOptions` representation:** Stage 1 planned an owned
   `List[UInt8] ignorechars` with copy/move details to verify. Mojo 1.2 probes
   hit an ownership/compiler issue (`'None' has no attributes` with explicit
   copy/move in a top-level probe), so the implementation uses a 256-bit
   `StaticTuple[UInt64, 4] ignore_mask` and `ImplicitlyCopyable`. Behavior is
   equivalent (distinct empty/custom/default sets) and copying is independent.
2. **`B32DecodeOptions.with_map01`:** Stage 1 said the options constructor would
   raise on invalid length. To preserve CPython's input-length-first ordering
   (`b32decode(b"abc", map01=b"LL")` returns `Incorrect padding`), the builder
   records `map01_length` and `b32decode` raises `value:` after checking
   `len % 8 == 0`. The `COMPATIBILITY_MATRIX.md` map01 deviation row was
   removed accordingly.
3. **Internal helper naming/abstraction:** Stage 1/architecture mentioned
   `_b64encode_append`-style helpers and internal `*_into`-style helpers. The
   implementation uses private `_b64encode_with`, `_b64decode_with`,
   `_b32encode`, `_b32decode`, `_append_b85_group`, `_append_a85_group`,
   `_wire_value`, `_translate_alt`; no `*_into` public or standalone module was
   needed. A failed private helper may leave partial bytes in its destination,
   so helpers are not exposed.
4. **Base64 decode implementation:** chosen as a single-pass state machine with
   explicit `padding_started`/`pads`/`quad_pos` logic and altchars translation
   order `alt1` then `alt0` (matching `bytes.maketrans` last-write-wins). This
   was needed to reproduce observed quirks (`YWJj====` strict accepted,
   `YQ===` strict rejected, etc.).
5. **Base85/Ascii85 helpers and bounds:** implementation uses a `UInt64` powers
   tuple and sentinel-byte techniques (`~` for Base85 short hunks, `u` bytes for
   Ascii85 flushing), with exact/conservative capacity formulas recorded in
   `API_SCOPE.md` §5. Ascii85 wrap capacity is conservative
   (`2 * encoded_max + 8`) rather than exact, to avoid under-allocation.
6. **`A85EncodeOptions` builders:** added `with_pad`, `with_adobe`,
   `with_foldspaces` static helpers; each sets one flag on default options.
   `A85DecodeOptions` also exposes `with_adobe`, `with_foldspaces`,
   `from_ignorechars`, and `ignores`.
7. **`MAX_OUTPUT_BYTES` export:** exported from `__init__.mojo` (Stage 1 listed
   it as a constant; implementation exposes it publicly).
8. **Multiline `encodebytes`:** returns empty list for empty input (matching
   CPython) and appends `\n` after each non-empty chunk including the final one;
   `decodebytes` is a direct permissive `b64decode`.
9. **Repository integration:** added `libraries/base64/pixi.toml` (no
   `pixi.lock`) and registered base64 in the two test runner scripts and root
   `pixi.toml`; root `README.md`/`THIRD_PARTY_NOTICES.md` were not modified in
   Stage 2.
10. **Formatting:** `libraries/base64` Python files were checked/formatted with
    Ruff as part of Stage 2 validation; no production behavior changed as a
    result.
11. **Stage 3 Base32 decoder refinement:** added `_b32_translate` and changed
    padding counting to inspect transformed bytes, matching CPython's
    translate→casefold→rstrip order (regression covered by native and Python
    tests for all 256 single-byte `map01` values).
12. **Stage 5 scalar optimizations:** added private `_b64_char`,
    `_b64encode_append`, `_b64_value_fast`, `_alt_decode_value`,
    `_fast_path_allowed`, `_b64_permissive_fast`, and `_b16_value`; removed
    unused `B16_DECODE` from `tables.mojo`. Public API, option structs, error
    categories, and output behavior are unchanged; all fast paths fall back to
    the original scalar state machines for unusual inputs. See §12.

## 10. Stage 3 differential validation and fix

Executed with pinned `Mojo 1.2.0 (2016d0cd)` and exact CPython 3.12.3:

- Expanded golden corpus to **4,125** deterministic cases
  (`golden_cases.json`; 3,502 success / 623 rejection expected results,
  drift-check clean).
- Seeded randomized campaign: **10,000 valid + 10,000 malformed per family × 6
  families = 120,000 cases**, 0 mismatches after the fix; 60,000 valid all
  accepted by the oracle, 14,799/60,000 malformed still accepted under
  permissive rules.
- Boundary matrix: **608** cases (38 lengths × 16 operations), all matched.
- Large payloads: **256 KiB** valid/malformed cases across families matched.
- Round-trip/metamorphic: 300 payloads per round-trip test family and 150 per
  metamorphic test; all properties passed.
- Adversarial/safety: 162 empty/single-byte cases, 518 extreme-option cases,
  181 edge-error cases, 10 raw malformed CLI-frame scenarios, 1,500 repeated
  malformed cases; no crashes/aborts; native size-guard arithmetic tests pass.
- Native tests: 24/24 pass; Python compatibility suite: **46 passed**.
- **Defect found and fixed:** Base32 `map01` translation/casefold must happen
  before trailing `=` stripping (e.g. `map01=b"="`). Implemented via
  `_b32_translate`; regression tests added in `test_base32.mojo` and
  `test_regressions.py` (all 256 single-byte map01 values).
- Harness hardened: error comparison now checks normalized condition detail
  (e.g. leading vs discontinuous vs excess padding, Base85 position/hunk) and
  guards CPython wrapper `validate` semantics.
- Pixi CLI remains unavailable; no lockfile/solve validation claimed.
- Stage 4 code review and Stage 5 benchmarking were not started as of Stage 3;
  Stage 5 was completed later (see §12 and `PERFORMANCE_REPORT.md`).

## 11. Stage 4 code review changes

Formal review (`docs/CODE_REVIEW_REPORT.md`, `docs/CODE_REVIEW_CHECKLIST.md`)
found **0 Critical, 0 High, 2 Medium, 6 Low** findings. Applied fixes:

- Corrected the native Base85/Ascii85 test expectation for Adobe `<~~>`:
  CPython 3.12.3 returns empty, not an alphabet error (Stage 3 golden and
  differential evidence already matched the implementation).
- Added direct native and Python CLI coverage for the documented
  `standard_b64decode`/`urlsafe_b64decode` optional `validate` extension,
  including strict/error behavior and equivalence with `b64decode` altchars.
- Clamped the Ascii85 Adobe payload length when markers overlap (`<~>`), so
  the payload-plus-four-sentinel invariant always holds (no observable
  behavior change; covered by native/adversarial tests).
- Fixed the native test helper `bytes_from_hex` to accept uppercase `A-F` as
  well as lowercase; added a regression assertion.
- Removed unused `B64_MASK`/`B32_MASK` constants and corrected the
  `tables.mojo` mask comment.
- Added the missing `base64` entry to root `THIRD_PARTY_NOTICES.md` per
  repository policy.
- Cleaned stale Stage 2 test naming/docstrings and layout checks; updated docs
  for Stage 4 status. Root `README.md` catalog/license table remains deferred
  to Stage 6 release catalog integration.

Validation after fixes: golden artifacts remain 4,125 cases and drift-clean
(golden files unchanged); 46 pytest tests and 24 native tests pass; Ruff,
compile, link, whitespace, and `git diff --check` checks are clean.

## 12. Stage 5 performance work

Stage 5 added a reproducible benchmark harness under `benchmarks/`, generated
a 200-workload dataset with exact CPython 3.12.3, validated every workload
byte-for-byte before timing, measured a scalar baseline, ran six controlled
scalar optimization experiments, and stored baseline/optimized/experimental
results separately. Full analysis is in `docs/PERFORMANCE_REPORT.md`; the
verification checklist is `docs/PERFORMANCE_CHECKLIST.md`; machine-readable
results are under `benchmarks/results/`.

Summary of applied production changes (all scalar, no new dependencies, no
unsafe pointer operations, no public API/error changes):

- **Base64 decode fast paths** (`base64.mojo`): clean-quad branchless
  arithmetic decode for standard/altchars inputs with valid structure, plus a
  permissive streaming scanner for newline/whitespace-bearing standard inputs,
  with the original `_b64decode_scalar` state machine as the exact fallback.
  Measured gain: 6.18× at 1 MiB (`b64decode` 15.64 ms → 2.53 ms), 4.88× URL-safe,
  4.85× altchars, 6.26× strict; `decodebytes` 3.63× (15.89 ms → 4.38 ms).
- **Base16 decode arithmetic path** (`base16.mojo`): single pass for even
  lengths, validation-before-length for odd lengths. Measured gain: 3.29× at
  1 MiB (26.90 ms → 8.17 ms), 8.52× for the 4 KiB casefold workload.
- **Base64 encode** (`base64.mojo`): unrolled 3-byte groups and arithmetic
  alphabet mapping for the standard path, plus shared `_b64encode_append`.
  Measured gain: 1.27× at 1 MiB (2.81 ms → 2.22 ms).
- **`encodebytes`** (`multiline.mojo`): direct chunk append into the final
  output list (no per-57-byte temporary list). Measured gain: 1.60× at 1 MiB
  (3.78 ms → 2.36 ms) and 1.64× at 8 MiB (30.37 ms → 18.55 ms).
- **Cleanup**: removed the now-unused `B16_DECODE` reverse table from
  `tables.mojo` (the Stage 4 removal of `B64_MASK`/`B32_MASK` remains).

All experiment results are preserved in `benchmarks/results/experiment_*.json`
(filtered subsets; baseline never overwritten). After every production change,
`generate_vectors.py --check` remained `4125 cases, drift check clean`, 46
pytest tests and 24 native tests passed, and benchmark validation compared
exact output bytes against CPython 3.12.3. The final optimized campaign
validated 200/200 workloads byte-exact. No SIMD path was added; the Stage 5
SIMD assessment and remaining scalar optimization candidates (Base32 decode
absolute throughput, Base64 encode beyond 1.27×, Base16 encode, Ascii85
allocation/buffer hypotheses) are documented in `PERFORMANCE_REPORT.md`.

## 13. Stage 6 release preparation

Stage 6 prepared and published the v0.1.0 release:

- Completed root `README.md` catalog and reference-license-table integration
  for Base64 (row 12, v0.1.0 status, PSF-2.0 behavioral reference-only entry,
  benchmark note, repository tree, and Pixi lockfile notes).
- Added `CHANGELOG.md`, `docs/RELEASE_NOTES_v0.1.0.md`,
  `docs/RELEASE_CHECKLIST.md`, and `docs/GITHUB_RELEASE_DRAFT.md`; updated the
  library README status, installation/usage note, and document index.
- Re-verified the release gates with pinned Mojo 1.2.0 and exact CPython
  3.12.3: golden drift clean (4,125 cases), 46 pytest tests, 24 native tests,
  benchmark baseline/optimized/memory artifacts intact (200 workloads each,
  exact validation), Ruff/format, compileall, Markdown links, whitespace, and
  `git diff --check`.
- No production codec behavior, public API, dependency, or benchmark result
  file was changed in Stage 6 (production source and golden vectors unchanged;
  baseline/optimized JSON were not overwritten).
- **Published with explicit maintainer approval:** release commit
  `c4f0a48 feat(base64): release native Mojo implementation v0.1.0`, source tag
  `base64-v0.1.0`, and GitHub Release
  <https://github.com/adarshsoloman/pyromojo/releases/tag/base64-v0.1.0>
  (2026-12-18), followed by a documentation commit recording publication
  status. Details and evidence are in `docs/RELEASE_CHECKLIST.md`.
