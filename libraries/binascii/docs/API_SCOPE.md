# API scope — `binascii` v0.1.0 (approved in Phase 1; implemented in Phase 2)

This document defines the approved frozen v0.1.0 API for `mojo_binascii`. It was
prepared in Phase 1 and implemented natively in Phase 2; see
[`IMPLEMENTATION.md`](IMPLEMENTATION.md) for the implemented state. The
behavioral oracle is CPython 3.12.3 at `/usr/bin/python3.12`; live observations
are recorded in
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json).

## 1. Design principles

- **Byte-oriented and explicit:** inputs are borrowed `Span[UInt8, _]`;
  outputs are owned `List[UInt8]` (or `UInt32`/`UInt16` for CRC functions).
  There is no Python runtime, FFI, buffer-protocol emulation, or `str` input.
  Callers passing ASCII/UTF-8 text use `String.as_bytes()` explicitly.
- **CPython behavior is the oracle:** successes are byte-exact and error
  rejection order matches the Python 3.12.3 oracle for the supported typed
  surface. Deterministic CPython quirks are reproduced unless explicitly
  listed as deviations below.
- **Mojo-idiomatic types:** typed bools/ints/optional byte separator, checked
  size arithmetic, owned output lists, and deterministic `Error` values with
  category prefixes instead of Python exception classes/messages.
- **No hidden mutation:** public allocating functions read the input span and
  return a new list; they never mutate the input or keep borrowed spans.
- **No cross-library dependency:** the implementation is self-contained and
  does not import `mojo_base64`, `std.base64`, or third-party Mojo code.
- **Bounded allocation:** every allocating function computes an upper bound
  with checked arithmetic and enforces the 1 GiB logical output guard before
  allocation (see [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md)).

## 2. Scope matrix

Status key: **Tier 1 / v0.1.0** = planned implementation; **Deferred** = not
in v0.1.0; **Excluded** = intentional API boundary; **Absent in oracle** = not
present in CPython 3.12.3.

| Feature / function | Tier | Rationale / notes |
|---|---|---|
| `a2b_hex`, `unhexlify` | Tier 1 | Core binary hex decode; odd-length/invalid ordering and errors. |
| `b2a_hex`, `hexlify` | Tier 1 | Lowercase hex encode; single-byte separator + `bytes_per_sep` grouping. |
| `a2b_base64` (`strict_mode`) | Tier 1 | Low-level MIME Base64 decode; strict/permissive state machines and padding quirks. |
| `b2a_base64` (`newline`) | Tier 1 | Standard Base64 encode with optional trailing newline. |
| `a2b_uu` | Tier 1 | UU line decode; length-char, zero-fill, trailing rules, CPython empty-input quirk. |
| `b2a_uu` (`backtick`) | Tier 1 | One-line UU encode, max 45 bytes, optional backtick zero character. |
| `a2b_qp` (`header`) | Tier 1 | Lenient quoted-printable decode, soft breaks, header `_` handling. |
| `b2a_qp` (`quotetabs`, `istext`, `header`) | Tier 1 | Quoted-printable encode including header/space/trailing/wrap/dot rules. |
| `crc32` (`crc=0`) | Tier 1 | IEEE CRC-32, incremental initial state, unsigned 32-bit result. |
| `crc_hqx` (`crc` required) | Tier 1 | CRC-16/CCITT-style poly 0x1021 update, unsigned 16-bit result. |
| `hexlify`, `unhexlify` | Tier 1 | Included as explicit named functions (CPython exposes them; they are distinct objects, behavior equivalent). |
| `MAX_OUTPUT_BYTES`, `MAX_UU_BYTES` | Tier 1 | Exported constants: `1073741824`, `45`. |
| `a2b_hqx`, `b2a_hqx`, `rledecode_hqx`, `rlecode_hqx` | Absent in oracle | Not present in verified CPython 3.12.3; no stubs, not part of v0.1.0. |
| `binascii.Error`, `binascii.Incomplete` classes | Excluded | Mojo uses deterministic `Error` categories; no Python exception types. `Incomplete` had no observed raise path in 3.12.3 probes. |
| Python `str`, `bytearray`, `memoryview`, `array`, arbitrary buffers | Excluded | Typed `Span[UInt8, _]` only; contiguous byte span semantics are guaranteed by the type. |
| Python `TypeError`/`ValueError` messages/classes | Excluded | Mojo `Error` with category prefixes (diagnostic facts retained where useful). |
| Arbitrary-precision initial `crc` values and Python bool/float coercion | Excluded | Typed `UInt32`/`UInt16` initial values; callers mask before calling if needed. |
| Non-ASCII `str` separator (`é`, `ÿ`) in `b2a_hex` | Excluded | Byte API accepts a single `UInt8` separator; CPython's Latin-1 `str` quirk is out of scope. |
| `bytes_per_sep` values outside C `int` range | Tier 1 rejection | Validated and rejected with an `overflow:` error to match CPython's `OverflowError` boundary. |
| Public `*_into`/append APIs, streaming encoders/decoders | Deferred | Internal append helpers only if needed by the implementation. |
| SIMD acceleration | Deferred | Scalar baseline for v0.1.0; benchmarking/optimization belongs to Phase 5. |
| Configurable resource limits | Deferred | Fixed documented limits in v0.1.0. |

Exclusions/deferrals are preserved in the compatibility matrix; they are not
silent removals of CPython behavior within the typed surface.

## 3. Approved public API (implemented in Phase 2)

The package root `mojo_binascii/__init__.mojo` re-exports only the public
surface below.

### 3.1 Constants

```mojo
comptime MAX_OUTPUT_BYTES: Int = 1073741824
comptime MAX_UU_BYTES: Int = 45
```

`MAX_OUTPUT_BYTES` is a logical output-size guard (not a process RSS limit).
`MAX_UU_BYTES` is CPython's per-call `b2a_uu` input limit.

### 3.2 Hexadecimal

```mojo
def b2a_hex(
    data: Span[UInt8, _],
    sep: Optional[UInt8] = None,
    bytes_per_sep: Int = 1,
) raises -> List[UInt8]

def hexlify(
    data: Span[UInt8, _],
    sep: Optional[UInt8] = None,
    bytes_per_sep: Int = 1,
) raises -> List[UInt8]

def a2b_hex(data: Span[UInt8, _]) raises -> List[UInt8]

def unhexlify(data: Span[UInt8, _]) raises -> List[UInt8]
```

- `sep=None` means no separator; `sep=Some(byte)` inserts that single byte
  between groups. `bytes_per_sep == 0` also emits no separators.
- Positive `bytes_per_sep` counts from the right; negative counts from the
  left; `|bytes_per_sep| >= len(data)` emits no separators. This matches all
  oracle cases in `hex.sep_matrix` and `hex.sep_position_cases`.
- `bytes_per_sep` must be in `[-2147483648, 2147483647]` (the CPython 3.12.3
  C-int boundary); outside this range raises `Error("overflow: ...")`.
- `hexlify`/`unhexlify` are thin wrappers with identical behavior; `b2a_hex`
  output is lowercase.

### 3.3 Base64

```mojo
def b2a_base64(
    data: Span[UInt8, _],
    newline: Bool = True,
) raises -> List[UInt8]

def a2b_base64(
    data: Span[UInt8, _],
    strict_mode: Bool = False,
) raises -> List[UInt8]
```

Defaults match CPython: `newline=True` appends `\n`; `strict_mode=False` is
permissive. Both CPython parsing modes, including their observed padding and
excess-data edges, are in scope for byte-exact matching.

### 3.4 UU

```mojo
def b2a_uu(
    data: Span[UInt8, _],
    backtick: Bool = False,
) raises -> List[UInt8]

def a2b_uu(data: Span[UInt8, _]) raises -> List[UInt8]
```

- `b2a_uu` rejects inputs longer than `MAX_UU_BYTES` (45) with a `length:`
  error; it always emits exactly one line ending in `\n`.
- `a2b_uu` decodes one line; `backtick` zero characters, LF/CR data mapping,
  zero-fill, trailing-byte rules, and the deterministic empty-input behavior
  (`32` NUL bytes in CPython 3.12.3) are in scope (see §5).

### 3.5 Quoted-printable

```mojo
def b2a_qp(
    data: Span[UInt8, _],
    quotetabs: Bool = False,
    istext: Bool = True,
    header: Bool = False,
) raises -> List[UInt8]

def a2b_qp(
    data: Span[UInt8, _],
    header: Bool = False,
) raises -> List[UInt8]
```

Defaults match CPython. The encoder implements the observed 76-column soft
wrap, first-newline soft-break style, trailing-space/tab/underscore rules, and
lone-dot rule; the decoder is lenient (no malformed-input error path observed
in CPython) and implements escape/soft-break/header behavior described in
[`ALGORITHM_RESEARCH.md`](ALGORITHM_RESEARCH.md).

### 3.6 Checksums

```mojo
def crc32(data: Span[UInt8, _], crc: UInt32 = 0) -> UInt32

def crc_hqx(data: Span[UInt8, _], crc: UInt16) -> UInt16
```

These are total, non-raising functions for typed inputs (no allocation).
`crc32` returns an unsigned 32-bit checksum; `crc_hqx` takes a required
unsigned 16-bit initial state and returns an unsigned 16-bit checksum.
Callers needing CPython's masking of negative/arbitrary-precision Python ints
mask to the appropriate width before calling; see §5.

## 4. Error contract

All fallible public functions raise Mojo `Error` with deterministic category
prefixes. Python exception classes and exact messages are intentionally not
reproduced; diagnostic facts (counts, offending conditions) are retained where
useful.

| Prefix | Meaning | Planned examples / CPython mapping |
|---|---|---|
| `alphabet:` | Byte outside the active alphabet | UU `illegal char`; hex `non-hexadecimal digit found`; Base64 strict `only base64 data is allowed` |
| `padding:` | Base64 padding structure violation | `incorrect padding`; `leading padding not allowed`; `discontinuous padding not allowed`; `excess data after padding` |
| `length:` | Structural length/line violation | hex `odd-length string`; Base64 `invalid base64-encoded string: number of data characters (N) cannot be 1 more than a multiple of 4`; UU `trailing garbage`; UU `at most 45 bytes at once` |
| `overflow:` | Numeric range overflow | `bytes_per_sep out of C int range` (CPython `OverflowError`) |
| `value:` | Invalid option/argument value | Reserved; typed options normally exclude this path; may cover future validated options |
| `size:` | Checked output-size overflow or 1 GiB guard | `encoded output exceeds 1073741824 bytes`; `negative output size`; `invalid size division` |
| `buffer:` | Defensive internal byte-range check | Internal only; public callers should not reach it |

Mapping from CPython exceptions:

- CPython `binascii.Error` (`ValueError` subclass) maps to `alphabet:`,
  `padding:`, `length:`, or `size:` depending on the condition (see
  [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md)).
- CPython `OverflowError` for `bytes_per_sep` maps to `overflow:`.
- CPython `ValueError` for non-ASCII decode `str` and `FileNotFound`-style
  Python `TypeError` paths do not exist in the typed Mojo surface.
- CPython `binascii.Incomplete` is not mapped because no tested 3.12.3 path
  raises it; if future scope introduces a path, it would need an explicit
  category decision.

QP decoding is lenient and has no error path for malformed escapes/soft breaks
in observed CPython behavior; it still enforces the output-size guard. CRC
functions have no error path for typed inputs.

## 5. Explicit compatibility decisions for observed quirks

The following CPython 3.12.3 behaviors were observed live and are handled
explicitly; none are silently normalized away:

1. **`a2b_uu(b"")` → 32 NUL bytes; length-byte formula**
   `((byte - 0x20) & 0x3F)`: planned to **match** CPython 3.12.3 for exact
   differential parity, with a regression test and documentation note. The
   output is bounded (≤63 bytes) and safe to reproduce. This quirk arises from
   an effective zero-valued first byte; it is not a general "empty decodes to
   data" rule for other functions.
2. **`a2b_uu` valid data bytes** are `0x20`–`0x60` plus LF/CR, with space,
   backtick, LF, CR mapping to zero; trailing bytes are accepted only for LF,
   CR, space, and backtick. Planned to match.
3. **`a2b_base64` permissive/strict edges:** permissive ignores non-alphabet
   bytes; accepts excess padding/data after padding; neither mode validates
   zero padding bits; strict accepts trailing `=` after a complete quad but
   rejects excess after a padded group. Planned to match exact oracle cases,
   including error ordering.
4. **`a2b_qp` invalid-escape pairing and `=\r` behavior:** pairs of `=` collapse
   to one; invalid `=` keeps `=` and the following byte (consuming both);
   `=\r` skips through the next LF (or EOF). Planned to match.
5. **`b2a_qp` context rules:** `header` space/underscore mapping, trailing
   space/tab behavior, lone-dot encoding when next byte is NUL/LF/CR/EOF,
   76-column wrapping, and soft-break newline style chosen from the first
   newline in the input. Planned to match; exact golden corpus will pin every
   observed boundary.
6. **`b2a_hex` non-ASCII `str` separator:** CPython accepts Latin-1 single
   characters and inserts the low byte (`"é" → 0xE9`) while rejecting >U+00FF
   with `ValueError: sep must be ASCII.` The Mojo byte API takes
   `Optional[UInt8]`; callers wanting that behavior pass the byte explicitly.
   This is a typed-API deviation, not a byte-semantics difference.
7. **`crc32`/`crc_hqx` Python-int coercion/masking:** CPython masks arbitrary
   Python ints to 32/16 bits and accepts bools. Mojo uses `UInt32`/`UInt16`
   and rejects non-integer types at compile time; callers mask values before
   calling. CRC output values for typed inputs are exact.
8. **Python `str` inputs to decoders:** CPython accepts ASCII `str`; Mojo
   requires bytes (`Span[UInt8, _]`). `String.as_bytes()` supplies the same
   bytes; non-ASCII `str` has no Mojo text-input path.

## 6. Deferred/excluded API details

Not part of v0.1.0:

- Historical HQX functions (absent in 3.12.3).
- Python exception types `binascii.Error`/`Incomplete`.
- Buffer protocol coercion, non-contiguous views, `str` coercion, mutable
  aliasing.
- Configurable limits or stream/chunk APIs (incremental CRC is expressed by
  passing the previous checksum value, matching CPython).
- Public output-append helpers; SIMD or NIF/DFA-style fast paths (the codec
  algorithms are linear scalar state machines).
