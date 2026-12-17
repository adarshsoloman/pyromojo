# Architecture — native Mojo `base64` package (implemented)

This document describes the Stage 1 architecture blueprint, the Stage 2
implementation as built, and the Stage 5 scalar optimizations. All eight
production modules exist and compile with the pinned Mojo 1.2.0 toolchain. See
`IMPLEMENTATION_NOTES.md` for a module-by-module implementation record and
`PERFORMANCE_REPORT.md` for Stage 5 measurements.

## 1. Directory layout (implemented)

```text
libraries/base64/
├── README.md
├── IMPLEMENTATION_NOTES.md
├── pixi.toml                      # added Stage 2 (Pixi CLI unavailable; no lockfile)
├── docs/
│   ├── RECONNAISSANCE.md
│   ├── API_SCOPE.md
│   ├── ARCHITECTURE.md
│   ├── COMPATIBILITY_MATRIX.md
│   ├── TESTING_STRATEGY.md
│   ├── TOOLCHAIN_FEASIBILITY.md
│   ├── IMPLEMENTATION_PLAN.md
│   ├── DIFFERENTIAL_TEST_REPORT.md
│   ├── COMPATIBILITY_SIGNOFF.md
│   ├── CODE_REVIEW_REPORT.md
│   ├── CODE_REVIEW_CHECKLIST.md
│   ├── PERFORMANCE_REPORT.md
│   └── PERFORMANCE_CHECKLIST.md
├── mojo/
│   └── mojo_base64/
│       ├── __init__.mojo          # public exports only
│       ├── common.mojo            # checked arithmetic, allocation, range checks
│       ├── tables.mojo            # compile-time alphabets and reverse maps
│       ├── base16.mojo            # b16encode / b16decode
│       ├── base32.mojo            # b32*, b32hex*, B32DecodeOptions
│       ├── base64.mojo            # b64*, standard_*, urlsafe_*, B64 options
│       ├── base85.mojo            # b85*, a85*, A85 options
│       └── multiline.mojo         # encodebytes/decodebytes, constants
├── tests/
│   ├── mojo/                      # 7 native test executables + test_support
│   ├── python_compat/             # framed CLI, support modules, pytest smoke
│   └── vectors/                   # generator + 4,125-case golden JSON
└── benchmarks/
    ├── README.md
    ├── datasets/                  # README + .gitignore (workloads.bin generated)
    ├── mojo/benchmark_base64.mojo
    ├── python/benchmark_base64.py
    ├── scripts/                   # workloads/generator/orchestrator/compare/validate/memory
    └── results/                   # baseline, optimized, memory, experiment JSON + tables
```

No other library's code is imported or modified. Public package name
`mojo_base64` avoids collision with `std.base64` and follows the
`mojo_<library>` convention.

## 2. Module responsibilities (implemented)

| Module | Actual responsibility | Does not do |
|---|---|---|
| `__init__.mojo` | Re-exports public functions, constants, and options structs only. | Leak private helpers or tables. |
| `common.mojo` | `MAX_OUTPUT_BYTES`, `checked_output_mul`, `checked_output_add`, `ceil_div`, `allocate_output`, `require_range`, `size_error`. Enforces the 1 GiB guard and checked sizing. | Know alphabets or run codec loops. |
| `tables.mojo` | Compile-time alphabets (`B16/B32/B32HEX/B64/B85_ALPHABET`) and 256-entry signed reverse maps (`B32/B32HEX/B64/B85_DECODE` with `-1` sentinel) plus `UINT32_MASK`. (Base16 uses arithmetic nibble mapping; `B16_DECODE` was removed in Stage 5.) Generated independently from RFC 4648 / RFC 1924 definitions. | Copy tables from CPython/third-party code; perform I/O. |
| `base16.mojo` | `b16encode`/`b16decode` with uppercase output, optional casefold of ASCII `a-f`, single-pass arithmetic even-length decode, validation-before-odd-length ordering. | Couple to Base64/Base32 logic. |
| `base32.mojo` | `B32DecodeOptions`, shared `_b32encode`/`_b32decode`, Base32 and Base32hex entry points; 40-bit quantum packing, padding, casefold, map01. | Share mutable global state; allocate per quantum. |
| `base64.mojo` | `B64EncodeOptions`, `B64DecodeOptions`, `_b64encode_with`/`_b64encode_append`/`_b64decode_with`, standard/urlsafe/altchars wrappers; arithmetic clean-quad and permissive streaming fast paths with the original scalar state machine as fallback. | Call Python/FFI or depend on multiline. |
| `base85.mojo` | `A85EncodeOptions`, `A85DecodeOptions`, `B85_POWERS`, RFC 1924 Base85 and Ascii85 encode/decode with all options and sentinel/overflow rules. | Reuse a Base64 core with wrong radix assumptions. |
| `multiline.mojo` | `encodebytes`/`decodebytes`, `MAXLINESIZE`/`MAXBINSIZE`; 57-byte chunks, 76-column layout, direct chunk append via `_b64encode_append`; delegates Base64 work to `base64.mojo`. | Duplicate Base64 codec logic. |

Private helpers (`_b64encode_with`, `_b64encode_append`, `_b64_char`,
`_b64decode_with`, `_b64decode_scalar`, `_b64_value_fast`,
`_alt_decode_value`, `_fast_path_allowed`, `_b64_permissive_fast`, `_b16_value`,
`_b32encode`, `_b32decode`, `_append_b85_group`, `_append_a85_group`,
`_wire_value`, `_translate_alt`) live in their family module and are not
exported. There are no public `*_into` functions in v0.1.0.

## 3. Buffer and ownership model (implemented)

- **Input:** borrowed `Span[UInt8, _]`; read only; once a decoder needs to
  normalize (altchars/map01/casefold), it translates per byte during the scan
  rather than copying the whole input.
- **Output:** owned `List[UInt8]` created with `List[UInt8](capacity=expected)`
  followed by `append`; returned with `^` transfer. Pre-sizing avoids growth
  reallocations in hot loops.
- **No borrowed span fields:** `var data: Span[UInt8, _]` in a struct fails to
  compile in Mojo 1.2.0 (live-verified). Options structs contain only scalars
  and `StaticTuple` masks, never spans or owned `List` fields.
- **Options copying:** all options structs derive `Copyable, Movable,
  ImplicitlyCopyable`; `A85DecodeOptions.ignore_mask` is
  `StaticTuple[UInt64, 4]`, so copying is value semantics and independent.
- **No pointer/unsafe access in v0.1.0:** checked `Span`/`List` indexing only.
  Out-of-bounds indexing aborts the process in Mojo 1.2.0 (live-verified), so
  every loop bound is derived from validated lengths. `common.require_range`
  provides an explicit checked-range helper for defensive code and tests.
- **No hidden mutation:** public functions return new lists. Public allocating
  functions discard their local output list on error; failed internal helpers
  may leave previously appended bytes in a caller-provided temporary list (this
  was probed and is why internal helpers are not public).

## 4. Data flow and encoding algorithms (implemented)

### 4.1 Base16

- Encode: precompute `2 * n`; each byte emits high nibble then low nibble via
  `B16_ALPHABET` (`0-9A-F`).
- Decode: `_b16_value` maps ASCII `0-9` to 0–9 and `A-F` (or folded `a-f` when
  `casefold=True`) to 10–15 arithmetically. For even lengths, one pass validates
  and packs pairs; an invalid byte raises `alphabet:` (`length:` cannot apply).
  For odd lengths, every byte is validated first and then `length: odd-length
  string` is raised, preserving live-observed CPython ordering. Empty input
  yields empty output.

### 4.2 Base32 / Base32hex

- Encode: `ceil_div(length, 5)` groups; each group accumulates up to 5 bytes
  into a `UInt64` (zero-extended), emits 5-bit symbols from the selected
  32-symbol alphabet, and appends `=` padding (`take=1 -> 2 symbols + 6 '='`,
  `2 -> 4+4`, `3 -> 5+3`, `4 -> 7+1`, `5 -> 8+0`). Capacity
  `8 * ceil_div(n, 5)`.
- Decode:
  1. Require `len % 8 == 0` first (`padding: incorrect padding`).
  2. If `map01` is allowed and present, require `map01_length == 1` (`value:
     map01 must have length 1`). This check happens after length divisibility,
     matching CPython's ordering (`b32decode(b"abc", map01=b"LL")` reports
     padding first).
  3. Apply transform-then-rstrip (Stage 3 refinement): `_b32_translate` applies
     map01 translation (`0` -> `O`, `1` -> configured byte) then optional ASCII
     `a-z` casefold. Use the helper both to count/strip trailing `=` in the
     transformed stream and to decode data chunks up to 8 symbols; invalid ->
     `alphabet: non-base32 digit found`. A partial final quantum is
     left-shifted to 40 bits.
  4. Emit `5/4/3/2/1` bytes for quantum data lengths `8/7/5/4/2` (other
     residual data lengths emit zero bytes and are caught by the padding check
     or length constraints).
  5. Validate pad count only after scanning data bytes; allowed counts are
     `{0, 1, 3, 4, 6}`, otherwise `padding: incorrect padding` (preserves
     CPython precedence where a bad digit is reported before bad padding).
- Base32hex shares `_b32encode`/`_b32decode` with `B32HEX_*` tables and
  `allow_map01=False`.

### 4.3 Base64

- Encode: `ceil_div(n, 3)` groups; standard fast path unrolls full 3-byte
  groups and emits four `_b64_char` bytes directly, with 1/2-byte tails padded
  by `=`; `altchars` remaps values 62/63 via `_wire_value` (`alt0`/`alt1`).
  Capacity is `4 * ceil_div(n, 3)`. `_b64encode_append` writes into a caller
  list and is shared with `encodebytes` to avoid temporary per-chunk lists.
- Decode has a three-layer design in `_b64decode_with`:
  1. **Clean-quad fast path** (`len % 4 == 0`, allowed altchars): decodes four
     characters per iteration with branchless arithmetic `_b64_value_fast` /
     `_alt_decode_value`, handling final `xx==`/`xxx=` directly. Any unusual
     value/padding makes it fall through rather than guessing.
  2. **Permissive streaming fast path** (`not has_altchars and not validate`):
     skips non-alphabet bytes (newlines/whitespace/other ignored bytes), keeps
     the four-phase state, handles completed padding by returning early, and
     falls back on any ambiguous padding/value pattern.
  3. **Scalar state machine** (`_b64decode_scalar`, the original Stage 2/3
     implementation): single pass with `quad_pos`, `leftchar`, `pads`, and
     `padding_started`, using `_translate_alt` (checks `alt1` before `alt0`,
     matching `bytes.maketrans` last-write-wins and URL-safe standard-char
     acceptance).
  - Permissive behavior preserved by the fallback: non-alphabet bytes skipped,
    padding stops at completed quad (`YWJj====`, `YQ==YQ==` -> `a`), leftover
    `quad_pos == 1` is a `length:` error, other incomplete quads are
    `padding: incorrect padding`. Strict behavior preserved: leading padding,
    non-alphabet, discontinuous padding, excess data errors; `YWJj====` strict
    accepted, `YQ===` strict rejected, etc.
- Standard and URL-safe wrappers share the encode/decode entry points; only
  the standard encode fast path uses arithmetic `_b64_char` (altchars and
  URL-safe encode continue through `_wire_value`).

### 4.4 Base85 (RFC 1924)

- `B85_POWERS = (85^4, 85^3, 85^2, 85, 1)` as `StaticTuple[UInt64, 5]`.
- Encode: groups of up to 4 bytes load into a `UInt32` accumulator (big-endian
  left shift). Without `pad`, a partial final group emits `take + 1` digits;
  with `pad=True`, every group emits 5 digits (input is implicitly zero-padded).
  Digits are extracted via divide/modulo against `B85_POWERS`. No `z` shorthand.
  Capacity matches the exact output size (checked).
- Decode: groups of up to 5 chars; every slot is validated first using a `~`
  (byte 126) sentinel for short final groups to preserve CPython's bad-char
  precedence. Accumulates into `UInt64` (`85^5` exceeds 32 bits), then rejects
  `value > 0xFFFFFFFF` with `overflow: base85 overflow in hunk starting at byte
  N` before narrowing to `UInt32`. Partial final group emits `take - 1` bytes
  from the high-order side. `~` is both a valid digit and the sentinel, so
  `b85decode(b"|")` overflows rather than reporting a bad character.

### 4.5 Ascii85 (`a85`)

- `_append_a85_group(mut raw, acc, take, pad, foldspaces)`:
  - all-zero word: if `not pad and take < 4`, append `take + 1` `!` bytes
    (CPython expands to `!!!!!` then truncates padding); otherwise append `z`
    (even when `pad=True`);
  - if `foldspaces` and `acc == 0x20202020`, append `y`;
  - otherwise emit 5 digits (`33 + digit`) or `take + 1` when
    `not pad and take < 4`.
- `a85encode`: builds raw payload, then handles framing/wrapping:
  - `wrapcol == 0`: return raw, or wrap `<~` + raw + `~>` when `adobe`;
  - `wrapcol != 0`: clamp width to min `1` (or `2` when `adobe`); if `adobe`,
    prefix `<~` and count its 2 bytes toward line length; insert `\n` when the
    line is full; before closing `~>`, emit `\n` if `line_length + 2 > width`.
  - Capacity uses `2 * encoded_max + 8` for wrapped output.
- `a85decode`:
  - Adobe mode requires the input to end with `~>` (`padding: ascii85 stream
    must end with ~>`), strips optional `<~` prefix and `~>` suffix, and
    processes the payload;
  - scans payload plus four `u` (byte 117) sentinel bytes so residual tuples
    flush; accumulates up to 5 bytes (`33..117`) into `UInt64`, rejects
    `> 0xFFFFFFFF` (`overflow: ascii85 overflow`), emits 4 big-endian bytes;
  - `z` emits four zero bytes only when not inside a 5-tuple; `y` emits four
    spaces only when `foldspaces` and not inside a 5-tuple; otherwise bytes
    accepted by the ignore mask are skipped, others raise `alphabet:
    non-ascii85 digit found`;
  - after the sentinel loop, trailing partial group bytes are dropped by
    computing `padding = 4 - len(current)` and resizing output to
    `max(0, len(out) - padding)`.
- `A85DecodeOptions.ignore_mask` is a 256-bit mask defaulting to space/tab/
  newline/CR/VT (not form feed); `from_ignorechars` builds an arbitrary mask.

### 4.6 Multiline

- `encodebytes`: empty input -> empty list; otherwise `ceil_div(n, 57)` chunks,
  each appended directly into the final output via `_b64encode_append` (57-byte
  chunk -> 76 chars) followed by `\n`; capacity is
  `4 * ceil_div(n, 3) + ceil_div(n, 57)`.
- `decodebytes`: permissive `b64decode` over the entire span; newlines and
  other non-alphabet bytes are skipped by the permissive fast path or scalar
  fallback, and decoding stops at completed padding.

## 5. Lookup tables and sizing (implemented)

- **Tables:** `comptime StaticTuple` literals. Reverse maps are 256-entry
  `Int8` tables with `-1` sentinel for Base32/Base32hex/Base64/Base85; live-
  verified Stage 2 with a full 256-entry table and runtime `UInt8`/`Int`
  indexing (see `TOOLCHAIN_FEASIBILITY.md`). Stage 5 microbenchmarks found
  per-byte `StaticTuple` lookup overhead; Base16 decode and Base64 arithmetic
  fast paths therefore avoid tables (Base64 keeps `B64_DECODE` for scalar
  fallback/altchars validation; `B16_DECODE` was removed).
- **Alphabet tables:** `UInt8` `StaticTuple`s of size 16/32/32/64/85.
- **Power/mask constants:** `B85_POWERS` in `base85.mojo`; `UINT32_MASK` in
  `tables.mojo`. (`B64_MASK`/`B32_MASK` were removed in Stage 4 as unused.)
- **Checked sizing:** `checked_output_mul`/`checked_output_add` enforce the
  1 GiB `MAX_OUTPUT_BYTES` limit and reject negative inputs; `ceil_div` checks
  non-negative numerator/positive denominator; `allocate_output` re-checks the
  limit and creates `List[UInt8](capacity=size)`.
- **Integer widths:** Base32/Base85/Ascii85 accumulators use `UInt64` to avoid
  32-bit overflow (`85^5 = 4,437,053,125 > 2^32-1`); narrowing to `UInt32`
  occurs only after an explicit `<= 0xFFFFFFFF` check.

## 6. Error strategy and safety (implemented)

- Every fallible public function is `raises`; internal loops derive bounds from
  validated lengths and use explicit checks before indexing.
- `base16decode` validates all characters before assignment; Base32 validates
  map01/input length before decoding; Base64 strict validates padding state as
  it scans; Base85 validates all five hunk characters before overflow checks;
  Ascii85 validates framing and handles sentinels.
- Allocating public functions discard their local lists on error, so callers
  never observe partially returned output. Internal helpers are private and may
  leave appended bytes on error (verified by probe).
- No `unsafe_ptr`, `unsafe_memcpy`, or LLVM intrinsics in v0.1.0; scalar checked
  implementation only.
- No global mutable caches; tables are `comptime` constants.

## 7. SIMD strategy (deferred, unchanged)

**Deferred in v0.1.0; Stage 5 measured the scalar baseline and scalar
optimizations only.** Verified in Mojo 1.2.0:
- `SIMD[DType.uint8, N]`, `iota`, elementwise arithmetic, `.gt(...).select(...)`
  work; `simd_byte_width()` returns 32 on this host.
- `SIMD.shuffle` requires a compile-time `IndexList` mask (a runtime mask fails
  with `cannot use a dynamic value in a parameter list`); a helper returning
  `IndexList[8]` in a compile-time parameter works.
- `std.base64` already implements a SIMD Base64 encoder using these primitives
  and Muła/Lemire papers; its public API is String-oriented and behavior is not
  CPython-compatible. We do not copy its source.

Stage 5 assessment (`PERFORMANCE_REPORT.md` §14): scalar fast paths delivered
3–6× gains on measured compatibility bottlenecks, no SIMD prototype was
validated, and the `std.simd` API changed between Mojo 1.2 and 1.3. SIMD/SWAR
remains a future candidate for the remaining C-`binascii`-limited Base64/Base16
paths and Base32 decode; any future implementation must be independently
written, version-targeted, scalar-fallback-backed, and differentially
re-validated.

## 8. Repository integration (completed in Stage 2)

- `libraries/base64/pixi.toml` follows `libraries/struct/pixi.toml`
  (Python 3.12.3, Mojo 1.2.0, pytest, `test`/`test-python` tasks). No
  `pixi.lock` was created; Pixi CLI is unavailable, so Pixi solve/run
  validation is not claimed.
- Registered native suites in `scripts/run_all_tests.py` (`MOJO_SUITES`) and
  vector drift command/exact-oracle check in `scripts/run_library_tests.py`.
- Root `pixi.toml` gains `test-base64` and includes it in the `test`
  dependency list.
- Python compatibility harness lives under `tests/python_compat/` (framed CLI,
  support modules, exact `/usr/bin/python3.12` oracle check, pytest smoke).
- Root `README.md` was not modified in Stages 2–5; release catalog integration
  is deferred to Stage 6. Stage 4 added the missing base64 attribution entry to
  `THIRD_PARTY_NOTICES.md`; Stage 2 made no notice change.

## 9. Stage 5 performance work (implemented)

- **Benchmark harness:** `benchmarks/` now contains deterministic workload
  generation (`scripts/workloads.py`, `scripts/generate_dataset.py` under exact
  CPython 3.12.3), native and CPython timing/validation drivers, orchestrator,
  table renderer, result validator, and process-level memory probe. Dataset
  and result formats are documented in `benchmarks/datasets/README.md` and
  `benchmarks/results/README.md`.
- **Scalar optimization architecture:** the original scalar state machines
  remain in place as exact fallbacks (`_b64decode_scalar`, Base64 `_wire_value`
  altchars path, Base16 validation-before-length odd path). Added private
  arithmetic fast paths for Base16 decode (`_b16_value`) and Base64 decode
  (`_b64_value_fast`, `_alt_decode_value`, `_fast_path_allowed`, clean-quad
  loop, `_b64_permissive_fast`); Base64 standard encode uses `_b64_char` and
  `_b64encode_append`, shared with `encodebytes` direct chunk append. No unsafe
  pointers, no new dependencies, no public API/error changes.
- **Memory:** all fast paths preserve the existing checked size calculations
  and `MAX_OUTPUT_BYTES` guard; `encodebytes` eliminates incremental per-chunk
  list allocations; Base16 remove its reverse table. Process-level peak RSS
  measured for the full benchmark dataset (Mojo 163.1 MiB vs CPython 512.5 MiB)
  is in `benchmarks/results/memory.json`; per-workload allocation counts are not
  instrumented.
- **Results and validation:** baseline and optimized 200-workload JSON/tables,
  six experiment result files, and `docs/PERFORMANCE_REPORT.md` /
  `docs/PERFORMANCE_CHECKLIST.md`. Every production change was followed by
  golden drift check (4,125 cases), 46 pytest tests, 24 native tests, and
  benchmark exact byte validation; all are recorded in the Stage 5 report.
