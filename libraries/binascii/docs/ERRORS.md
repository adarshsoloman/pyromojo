# Errors and error categories — `mojo_binascii` v0.1.0

This document records the implemented error model for the native Mojo
`binascii` package. Failures raise Mojo's built-in `Error` with deterministic
category prefixes; Python exception classes and exact Python messages are not
reproduced (see [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) and
[`API_SCOPE.md`](API_SCOPE.md) for the Phase 1 contract).

## 1. Implemented error categories

| Prefix | Meaning | Implemented messages / conditions |
|---|---|---|
| `alphabet:` | Input byte is not in the active alphabet | `alphabet: illegal char` (UU invalid data byte); `alphabet: non-hexadecimal digit found` (hex bad byte); `alphabet: only base64 data is allowed` (Base64 `strict_mode=True` non-alphabet byte) |
| `padding:` | Base64 padding structure violation | `padding: incorrect padding`; `padding: leading padding not allowed`; `padding: discontinuous padding not allowed`; `padding: excess data after padding` |
| `length:` | Structural length/line violation | `length: odd-length string` (hex); `length: trailing garbage` (UU); `length: at most 45 bytes at once` (UU encode); `length: invalid base64-encoded string: number of data characters (N) cannot be 1 more than a multiple of 4` (Base64 length 1 mod 4; N is tracked data character count) |
| `overflow:` | Numeric range overflow | `overflow: bytes_per_sep out of C int range` (`b2a_hex`/`hexlify`; valid range `[-2147483648, 2147483647]`) |
| `size:` | Checked output-size overflow or 1 GiB logical guard | `size: encoded output exceeds 1073741824 bytes`; `size: negative output size`; `size: invalid size division` |
| `buffer:` | Defensive internal byte-range validation | `buffer: negative byte range`; `buffer: byte range exceeds input` (internal helpers/tests; no public codec path expected to trigger) |
| `value:` | Reserved for invalid option/argument values | No public v0.1.0 path raises `value:`; typed arguments and validated `bytes_per_sep` cover current option errors |

Every failure message begins with `<category>: ` followed by a deterministic
detail. Error categories and conditions align with the Phase 1 mapping; Python
`type(exc).__name__`, `ValueError` subclassing, and exact CPython message
copy-paste are intentionally not reproduced.

## 2. Per-function invalid-input behavior

### Hex (`a2b_hex`, `unhexlify`)

- Empty input → empty output.
- Odd length → `length: odd-length string` **before** any digit validation;
  `0g0` and `g` are odd → length error; ` 000` is even length and reports
  `alphabet:`; `0g` is even → `alphabet:`.
- Even length with any byte outside `0-9`, `A-F`, `a-f` → `alphabet:
  non-hexadecimal digit found` (checked in pair order before appending).
- `b2a_hex`/`hexlify`: `bytes_per_sep` outside C-int range → `overflow:
  bytes_per_sep out of C int range` before allocation/grouping. `sep` is typed
  `Optional[UInt8]`, so wrong separator types/lengths cannot occur.
- Output size checked by `checked_output_mul`/`checked_output_add` and
  `MAX_OUTPUT_BYTES` before allocation (`size:` on overflow).

### Base64 (`a2b_base64`, `b2a_base64`)

- Encode has no input-dependent error path besides the output size guard
  (`size:`); `newline` is typed `Bool`.
- Decode permissive mode (`strict_mode=False`): skips non-alphabet bytes; does
  not error on invalid input bytes; padding/excess behavior follows the CPython
  state machine. Errors only occur for structural short/invalid lengths:
  `padding: incorrect padding` (`quad_pos` 2 or 3 at end) or `length: invalid
  base64-encoded string: number of data characters (N) cannot be 1 more than a
  multiple of 4` (`quad_pos == 1`). `Incomplete` is never raised.
- Decode strict mode (`strict_mode=True`): checks in CPython-observed order:
  - first byte `=` → `padding: leading padding not allowed`;
  - any byte outside standard Base64 alphabet/`=` → `alphabet: only base64 data
    is allowed`;
  - a data byte after any `=` → `padding: discontinuous padding not allowed`;
  - completion of a padded quad with any remaining byte → `padding: excess
    data after padding`;
  - end-state errors as above (`padding: incorrect padding` /
    `length: ... (N) ...`).
- No zero-padding-bit validation (e.g. `YR==` decodes successfully), matching
  CPython 3.12.3.
- Output capacity `3 * ceil(n/4)` is checked before allocation; `size:` can
  trigger on huge inputs.

### UU (`a2b_uu`, `b2a_uu`)

- `b2a_uu`: `len(data) > 45` → `length: at most 45 bytes at once` before
  output allocation. No other input error path.
- `a2b_uu`:
  - data character outside `0x20..0x60` excluding LF/CR → `alphabet: illegal
    char` (checked only while output bytes remain);
  - after output is complete, any byte other than space (32), backtick (96),
    LF (10), CR (13) → `length: trailing garbage`;
  - short/missing data is zero-filled, not an error; empty input yields 32 NUL
    bytes (CPython 3.12.3 quirk, intentionally matched);
  - trailing validation runs over remaining input bytes after output
    completion; outputs are bounded ≤63 bytes (or 32 for empty).

### Quoted-printable (`a2b_qp`, `b2a_qp`)

- No malformed-input error paths: CPython 3.12.3 is lenient for `a2b_qp` and
  `b2a_qp` has no data-dependent error. Invalid escapes/soft breaks produce
  deterministic output; `a2b_qp` output length is bounded by input length.
- Both functions can raise only `size:` from the logical output guard/checked
  arithmetic (QP encode uses conservative `4*n + 8` capacity). No output
  truncation or panic path is used.

### Checksums (`crc32`, `crc_hqx`)

- Total functions for typed `Span[UInt8,_]`, `UInt32`/`UInt16` inputs: no
  error path and no allocation (CRC-32 uses an immutable `comptime
  StaticTuple[UInt32, 256]` lookup table; CRC-HQX uses scalar bit operations).
  Results are unsigned 32/16-bit values.

## 3. Bounds and checked arithmetic behavior

- All output-size calculations use checked helpers in `common.mojo`:
  - negative operands → `size: negative output size`;
  - division by non-positive/invalid denominator in `ceil_div` → `size:
    invalid size division`;
  - multiplication/addition beyond `MAX_OUTPUT_BYTES` (1,073,741,824) → `size:
    encoded output exceeds 1073741824 bytes`.
- Allocation guard is evaluated before `List[UInt8](capacity=...)`; no giant
  allocation is performed to test the guard.
- `require_range` validates start/count against length for defensive internal
  use (`buffer:` errors); production loops derive indices from validated
  lengths.
- `bytes_per_sep` is validated before computing grouping; range is the
  CPython 3.12.3 C-int boundary on this platform.
- No silent truncation, clamping, or fallback occurs for public errors.

## 4. Determinism

- Error category and message text depend only on input/options; no wall-clock,
  pointer, allocator address, or environment-dependent content is included.
- Repeated malformed inputs produce identical error messages (covered by tests).
- Error paths discard local partial output lists by raising before return; no
  partially constructed result is exposed.

## 5. Compatibility differences and exception-symbol status

- **CPython `binascii.Error`:** a `ValueError` subclass. Mojo has no Python
  exception inheritance model; `mojo_binascii` raises built-in `Error` with the
  category prefixes above. Mapping from CPython condition to category is
  recorded in [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) §3.
- **CPython `binascii.Incomplete`:** an `Exception` subclass (not a
  `binascii.Error`/`ValueError`), never raised by any probed CPython 3.12.3
  path (2,801 exhaustive short Base64 inputs, UU/hex/QP/CRC probes, and the
  complete Phase 3 corpus). Per the Phase 1 approved scope, neither `Error` nor
  `Incomplete` is exported as a Python-style class or compatibility symbol;
  there is no Mojo raise path for `Incomplete` and no artificial behavior is
  invented.
- **Python `TypeError`/`ValueError`/`OverflowError`:** typed Mojo inputs
  eliminate `str`/buffer/type coercion errors; `bytes_per_sep` overflow is
  represented by `overflow:`. Exact Python messages/classes are not claimed.
- **CPython exceptions vs Mojo errors:** tests compare success/failure and the
  mapped category, not raw Python exception text. Unsupported Python features
  are not silently accepted; they are unrepresentable in the typed API or
  documented as excluded.
