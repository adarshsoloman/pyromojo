# Reference audit: CPython 3.12.3 `struct`

This document inventories the public API and observable behavior of CPython
3.12.3's `struct` module. Everything marked **verified** was executed against
the local pinned interpreter `/usr/bin/python3.12`
(`Python 3.12.3 (main, Dec 15 2026, 18:28:39) [GCC 13.3.0]`) on Linux x86-64
(little-endian). CPython v3.12.3 `Lib/struct.py` and `Modules/_struct.c` were
also read for implementation details. Items not probed locally are marked as
source- or documentation-derived.

The companion compatibility matrix — including proposed Mojo behavior,
compatibility levels, difficulty, and v0.1.0 recommendations — is in
[`api-scope.md`](api-scope.md).

## 1. Host and platform facts

| Property | Value (verified) |
|---|---|
| Architecture | `x86_64`, little-endian |
| C `char` / `short` / `int` / `long` / `long long` | 1 / 2 / 4 / 8 / 8 bytes |
| C `float` / `double` | 4 / 8 bytes |
| C `void *` | 8 bytes |
| Python | CPython 3.12.3 at `/usr/bin/python3.12` |

`Lib/struct.py` is a thin re-export layer over the `_struct` C extension. It
defines:

```python
__all__ = [
    "calcsize",
    "pack",
    "pack_into",
    "unpack",
    "unpack_from",
    "iter_unpack",
    "Struct",
    "error",
]

from _struct import *
from _struct import _clearcache
from _struct import __doc__
```

`_clearcache` is importable but not in `__all__`. `Struct` itself is the
C-extension type in 3.12 (probe: `type(struct.Struct)` is `type`; repr is
`<_struct.Struct object at ...>`).

## 2. Public API inventory

### Module-level functions

| Name | Signature (documented) | Verified behavior |
|---|---|---|
| `calcsize` | `calcsize(format)` | Returns size in bytes. Accepts `str` or `bytes`. `calcsize(b">i") == 4`. Non-format argument: `TypeError: Struct() argument 1 must be a str or bytes object, not int`. |
| `pack` | `pack(format, v1, ...)` | Returns `bytes`. Wrong argument count raises `struct.error`. |
| `pack_into` | `pack_into(format, buffer, offset, v1, ...)` | Writes into a writable buffer at `offset`; returns `None`. Read-only `bytes` buffer raises `TypeError` ("argument must be read-write bytes-like object, not bytes"). |
| `unpack` | `unpack(format, buffer)` | Returns a tuple. Requires the buffer length to equal `calcsize(format)` exactly. |
| `unpack_from` | `unpack_from(format, buffer, offset=0)` | Returns a tuple. Requires `len(buffer) >= offset + size`; extra trailing bytes are allowed. Accepts `offset=` keyword; a `format=` keyword is not accepted (`TypeError`). |
| `iter_unpack` | `iter_unpack(format, buffer)` | Returns a lazy iterator (`_struct.unpack_iterator`) of tuples. Buffer length must be a multiple of the struct size; empty buffer yields empty iterator; struct size 0 raises `struct.error: cannot iteratively unpack with a struct of length 0`; non-multiple length raises `struct.error: iterative unpacking requires a buffer of a multiple of N bytes`. |
| `Struct` | `Struct(format)` | Compiled format object with read-only `.format` (always `str`, even when constructed from `bytes`), `.size`, and methods `.pack`, `.unpack`, `.pack_into`, `.unpack_from`, `.iter_unpack`. |
| `error` | exception class | Raised for format errors, range errors, wrong argument counts, and buffer-size errors. |
| `_clearcache` | private helper | Clears the module-level compiled-format cache. |

### Observable object behavior

- `Struct` instances compare by identity: `struct.Struct(">i") == struct.Struct(">i")` is `False` (verified). No value equality or ordering is defined.
- Module-level functions cache compiled `Struct` objects in a dictionary keyed by the format object; `MAXCACHE` is 100 in `Modules/_struct.c` and the cache is cleared when full or via `_clearcache()`.
- `Struct` methods also accept `offset=` keyword for `unpack_from` (verified).
- `Struct(b">i").format` returns `">i"` as `str` (verified).

## 3. Format grammar

### 3.1 Byte-order / alignment prefixes

Only the first character can be a prefix. If the first character is not one of
the five prefixes, the mode defaults to `@` (native). Whitespace is not skipped
before looking for the prefix.

| Prefix | Byte order | Field sizes | Alignment/padding |
|---|---|---|---|
| `@` | native | native C sizes | native alignment, padding inserted |
| `=` | native | standard sizes | none |
| `<` | little-endian | standard sizes | none |
| `>` | big-endian | standard sizes | none |
| `!` | network (big-endian) | standard sizes | none |

Verified prefix/default behavior:

| Format | `calcsize` | Result |
|---|---|---|
| `""` | 0 | empty format is valid |
| `"i"` | 4 | unprefixed defaults to native `@` |
| `"@l"` | 8 | native C `long` is 8 bytes on this host |
| `"=l"` / `"<l"` / `">l"` | 4 | standard `long` is 4 bytes |
| `"  >i"` | error | `error: bad char in struct format` |
| `" >i"` | error | prefix after whitespace is not recognized |
| `"> i"` | 4 | whitespace between prefix and item is optional/allowed |
| `"i i"` | 8 | whitespace between items is ignored |
| `"2 i"` | error | `error: bad char in struct format` |
| `"2\ti"` | error | `error: bad char in struct format` |
| `"i 2"` | error | `error: repeat count given without format specifier` |
| `" i "` | 4 | leading whitespace is ignored when the first character is not a prefix (default `@`) |
| `"\ti\n"` | 4 | tabs/newlines are whitespace |
| `"\ti\ti"` | 8 | whitespace between items ignored |

Source/verified rules:

- Whitespace characters are ignored between format items (including around
  non-prefix items), but not inside a repeat count.
- A prefix is only valid as the very first character; a prefix appearing after
  whitespace is treated as an invalid format character.
- Formats may be `str` or `bytes`. `bytes` formats are decoded as ASCII format
  text; `b"\xffi"` raises `error: bad char in struct format` (verified).
- Repeat counts are decimal integers preceding a format character. Leading
  zeros are allowed (`"02i"` has size 8). A count with no following format
  character (`"0"`, `"i0"`) raises `error: repeat count given without format
  specifier` (verified).
- Formatting errors are `struct.error` (observed class from `_struct`).

### 3.2 Format characters

Standard sizes apply in `=`, `<`, `>`, `!` modes. Native sizes/alignments are
for the verified x86-64 Linux host in `@` mode.

| Char | C type | Standard size | Native size (host) | Native align (host) | Items consumed / produced | Notes |
|---|---|---:|---:|---:|---|---|
| `x` | pad byte | 1 (per count) | 1 | 1 | 0 | Emits `count` zero bytes; consumes `count` bytes; no result entry. |
| `c` | `char` | 1 | 1 | 1 | 1 byte | Pack accepts a bytes-like object of length 1; unpack returns a 1-byte object. |
| `b` | signed char | 1 | 1 | 1 | 1 int | Range `-128..127`. |
| `B` | unsigned char | 1 | 1 | 1 | 1 int | Range `0..255`. |
| `?` | `_Bool` | 1 | 1 | 1 | 1 bool | Pack uses truthiness; unpack maps any nonzero byte to `True`. |
| `h` | short | 2 | 2 | 2 | 1 int | Range `-32768..32767`. |
| `H` | unsigned short | 2 | 2 | 2 | 1 int | Range `0..65535`. |
| `i` | int | 4 | 4 | 4 | 1 int | 32-bit signed. |
| `I` | unsigned int | 4 | 4 | 4 | 1 int | 32-bit unsigned. |
| `l` | long | 4 | **8** | 8 (host) | 1 int | Size differs between standard and native modes. |
| `L` | unsigned long | 4 | **8** | 8 (host) | 1 int | Same size difference. |
| `q` | long long | 8 | 8 | 8 | 1 int | 64-bit signed. |
| `Q` | unsigned long long | 8 | 8 | 8 | 1 int | 64-bit unsigned. |
| `n` | `ssize_t` | not allowed | 8 | 8 | 1 int | Native-only; `>n` raises `error: bad char in struct format`; bare `n` (default `@`) is size 8. |
| `N` | `size_t` | not allowed | 8 | 8 | 1 int | Native-only; same behavior. |
| `e` | IEEE 754 binary16 | 2 | 2 | 2 | 1 float | Half precision. |
| `f` | IEEE 754 binary32 | 4 | 4 | 4 | 1 float | Single precision. |
| `d` | IEEE 754 binary64 | 8 | 8 | 8 | 1 float | Double precision. |
| `s` | `char[count]` | count | count | 1 | 1 bytes | Default count 1. Raw fixed-length byte string. |
| `p` | Pascal string | count | count | 1 | 1 bytes | Default count 1. First byte is content length byte. |
| `P` | `void *` | not allowed | 8 | 8 | 1 int | Native-only; `>P` raises `error: bad char in struct format`. |
| `@` etc. | prefix | — | — | — | — | Only valid as first character. |

Notes:

- `s`, `p`, and `c` use their repeat count as byte length, defaulting to 1 when omitted (`calcsize("s") == 1`, `calcsize("p") == 1`, `calcsize("c") == 1`).
- `s` and `p` do not align in native mode (`@b5s` is 6 bytes).
- `x` aligns like alignment 1 (`@llh0x` is 18, `@llh0i` is 20, `@llh0l` is 24).
- Formats do not accept complex numbers, structured objects, or Python format-spec micro-syntax.

## 4. Native alignment and layout

CPython's `_struct.c` computes field offsets while walking the format:

- In native mode (`@`), before each item the offset is aligned up to the
  item's native alignment. In standard modes (`=`, `<`, `>`, `!`), no padding
  is inserted.
- A zero repeat count still performs the alignment step for its format
  character before adding zero bytes. Verified: `@llh0l` = 24, `@llh0i` = 20,
  `@llh0x` = 18, `@llh0s` = 18. This follows from the source's `align()` call
  before adding the item size.
- CPython does **not** append trailing padding to make the total size a
  multiple of the maximum alignment: `@llh` = 18 (l=0..8, l=8..16, h=16..18).
- Alignment is applied to the offset, not to the final size: `@hl` = 16
  (h at 0..2, l aligned to 8..16), `@bh` = 4, `@bi` = 8, `@bq` = 16, `@be` = 4,
  `@bP` = 16, `@l0x` = 8.

Verified layout examples:

| Format | Size | Derivation |
|---|---:|---|
| `@llh` | 18 | 8 + 8 + 2 |
| `@llh0l` | 24 | after 18, zero-count `l` aligns offset to 24 |
| `@llh0i` | 20 | after 18, zero-count `i` aligns offset to 20 |
| `@llh0x` | 18 | `x` alignment 1 |
| `@llh0s` | 18 | `s` alignment 1 |
| `@b5s` | 6 | 1 + 5, `s` alignment 1 |
| `@bh` | 4 | h aligned to 2 |
| `@bi` | 8 | i aligned to 4 |
| `@bq` | 16 | q aligned to 8 |
| `@be` | 4 | e aligned to 2 |
| `@bP` | 16 | P aligned to 8 |
| `@hl` | 16 | h at 0..2, l aligned to 8 |
| `<bh` | 3 | no padding |
| `<llh0l` | 10 | standard l=4, no alignment |
| `=llh0l` | 10 | standard sizes, no alignment |

The precision of native alignment depends on the host's ABI. CPython queries
the C compiler's `sizeof` and `alignof` at build time. Mojo 1.2.0 exposes
compile-time `size_of` and `align_of` for scalar types; cross-target C `long`,
`ssize_t`, and pointer mapping still needs an explicit portability policy (see
`api-scope.md` and `toolchain-feasibility.md`).

## 5. Pack/unpack semantics by category

### 5.1 Padding (`x`)

- `pack("0x") == b""`; `pack("3x") == b"\x00\x00\x00"`.
- `unpack("3x", b"\x00\x00\x00") == ()`.
- `unpack` still requires a buffer of exactly the calculated size.

### 5.2 Integers

- Pack validates the integer range for the target format and raises
  `struct.error`, never wrapping:
  - `pack(">b", 128)` -> `error: 'b' format requires -128 <= number <= 127`
  - `pack("<H", -1)` -> `error: 'H' format requires 0 <= number <= 65535`
  - `pack(">Q", 2**64)` -> `error: 'Q' format requires 0 <= number <= 18446744073709551615`
- Non-integer arguments that are not index-like raise
  `error: required argument is not an integer` (verified for float passed to an
  integer format). Python's `__index__` protocol and bool-as-integer acceptance
  are Python-object behaviors.
- `q`/`Q` are always 8 bytes; `l`/`L` are 4 in standard modes and native `long`
  in `@` mode (8 on this host).
- There is no implicit truncation or saturation.

### 5.3 Booleans (`?`)

- `pack("?", 5)` -> `b"\x01"`; `pack(">?", object())` succeeds (truthiness)
  and yields a nonzero byte.
- Any nonzero unpacked byte becomes `True`, including values other than 1
  (`unpack("?", b"\x02") == (True,)`).

### 5.4 Floating point (`e`, `f`, `d`)

- Encodings are IEEE 754 binary16 / binary32 / binary64.
- Signed zero is preserved: `-0.0` has the sign bit set.
- Infinities and NaN are encodable and decodable.
- Overflow is rejected for half and single precision rather than saturating:
  - `pack("e", 65520.0)` -> `OverflowError: float too large to pack with e format`
  - `pack("e", 65519.0)` -> `b"\x7b\xff"` (max finite half, 0x7bff)
  - `pack("f", 1e39)` -> overflow error for `f`.
- NaN payload behavior (verified on this host):
  - CPython converts floats through a Python `float` (binary64) on the Python
    side of pack/unpack. Re-packing NaN payloads observed through unpack is not
    payload-preserving in general:
    - binary32 bytes `0100c07f` -> unpack -> pack -> `0100c07f`
    - `0100a07f` -> `0100e07f`
    - `0100807f` -> `0100c07f`
    - binary16 `017e` -> `007e`, `01fe` -> `00fe`, `01fc` -> `00fe`
  - Packing Python's `float('nan')` produced `007e` for `e`, `0000c07f` for
    `f`, and `000000000000f87f` for `d` on this host.
  - CPython does not promise NaN payload preservation; exact payload
    comparisons must be limited to bytes actually observed, and NaN tests
    should validate NaN-ness plus documented canonical bytes where applicable.

### 5.5 Byte strings (`s`), Pascal strings (`p`), and characters (`c`)

`s`:

- `pack("4s", b"ab")` -> `b"ab\x00\x00"` (zero-padded).
- `pack("4s", b"abcdef")` -> `b"abcd"` (truncated).
- `unpack("4s", b"ab\x00\x00")` -> `(b"ab\x00\x00",)` (full field, not
  stripped).
- `pack("0s", b"abc") == b""`; `unpack("0s", b"") == (b"",)`;
  `unpack("0s", b"x")` fails because the buffer must be exactly 0 bytes.
- `s` accepts `bytes` and `bytearray` (verified); `str` and `memoryview` raise
  `error: argument for 's' must be a bytes object`.
- `c` requires a bytes-like object of length 1; unpack returns a 1-byte object.

`p`:

- Default count is 1. With count `N`, the first byte stores the content length,
  clamped to at most 255 and at most `N - 1`; content bytes follow, zero-padded
  to `N` bytes.
- `pack("2p", b"ab")` -> `b"\x01a"`; `pack("5p", b"ab")` -> `b"\x02ab\x00\x00"`.
- `pack("p", b"ab")` -> `b"\x00"` (count 1 leaves zero content bytes).
- `pack("0p", b"ab")` -> `b""`.
- `unpack("5p", b"\xffabcd")` -> `(b"abcd",)` (length byte clamped to `N - 1`).
- `unpack("300p", b"\xff" + bytes(299))` -> 255-byte value (length byte is
  limited to 255 even though the field is 300 bytes).
- `unpack("0p", b"")` -> `SystemError: Negative size passed to
  PyBytes_FromStringAndSize` in CPython 3.12.3 (a reference defect; see
  deviations below).
- `p` accepts `bytes` and `bytearray`; `str` raises
  `error: argument for 'p' must be a bytes object`.

`c`:

- `c` is a one-byte field; size 1 by default.

### 5.6 Whitespace and empty formats

- Empty format `""` has size 0. `pack("") == b""`; `unpack("", b"") == ()`.
- Whitespace may appear between items, including immediately after a prefix
  and before the first format item (`"> i"`), but not before a prefix, not
  inside a repeat count, and not as a substitute for a format character after
  a count (`"2 i"` is invalid).

## 6. Buffer, offset, and iterator behavior

- `unpack(format, buffer)` requires the buffer to be exactly the calculated
  size; short or long buffers raise `struct.error` with messages such as
  `unpack requires a buffer of 4 bytes`.
- `unpack_from(format, buffer, offset=0)` requires at least
  `offset + size` bytes (after offset normalization). Extra bytes after the
  struct are allowed. Error example:
  `unpack_from requires a buffer of at least 4 bytes for unpacking 4 bytes at offset 0 (actual buffer size is 3)`.
- `pack_into(format, buffer, offset, ...)` requires a writable buffer with at
  least `offset + size` bytes, returns `None`, and raises `TypeError` for
  read-only `bytes`. Error example:
  `pack_into requires a buffer of at least 4 bytes for packing 4 bytes at offset 0 (actual buffer size is 3)`.
- Negative offsets in `unpack_from`/`pack_into` (CPython 3.12 C source and
  probes):
  - If `offset + size > 0`, CPython raises an error mentioning the negative
    offset (e.g., `unpack ... at offset -1` / `no space to pack 4 bytes at offset -2`).
  - Otherwise it checks `offset + len(buffer) >= 0`, adds `len(buffer)` to
    `offset`, and performs the operation. Verified: `pack_into(">i",
    bytearray(b"abcdef"), -4, 0x01020304)` writes `b"ab\x01\x02\x03\x04"`;
    `unpack_from(">h", b"abcde", -3)` decodes bytes 2..3 (`0x6364 = 25444`).
  - This is a surprisingly narrow negative-offset rule, not ordinary Python
    negative indexing.
- `unpack`/`unpack_from` accept `bytearray` and `memoryview` as inputs
  (verified).
- `iter_unpack(format, buffer)`:
  - Requires `calcsize(format) > 0`; zero-size struct raises
    `error: cannot iteratively unpack with a struct of length 0`.
  - Buffer length must be a multiple of the struct size; otherwise
    `error: iterative unpacking requires a buffer of a multiple of N bytes`.
  - Empty buffer returns an empty iterator (`list(iter_unpack(">i", b"")) == []`).
  - Returns lazy tuples; the Mojo API uses eager lists (documented native
    difference).

## 7. Error taxonomy observed

| Situation | CPython exception type | Example message |
|---|---|---|
| Bad format character | `struct.error` | `bad char in struct format` |
| Repeat count without format char | `struct.error` | `repeat count given without format specifier` |
| Total size exceeds representation | `struct.error` | `total struct size too long` |
| Integer out of range | `struct.error` | `'b' format requires -128 <= number <= 127` |
| Wrong argument count | `struct.error` | pack expected N items for format |
| Non-integer for integer format | `struct.error` | `required argument is not an integer` |
| Buffer too short/long | `struct.error` | `unpack requires a buffer of N bytes` |
| Wrong buffer type / read-only for pack_into | `TypeError` | `argument must be read-write bytes-like object, not bytes` |
| Bad `calcsize` format argument type | `TypeError` | `Struct() argument 1 must be a str or bytes object, not int` |
| Half-precision overflow | `OverflowError` | `float too large to pack with e format` |
| `unpack("0p", b"")` | `SystemError` | `Negative size passed to PyBytes_FromStringAndSize` |

CPython's exception class hierarchy and exact messages are reference behavior;
the Mojo library is not required to reproduce Python exception classes or
message text (documented in `api-scope.md`).

## 8. Known CPython quirks relevant to the port

1. **`unpack("0p", b"")` raises `SystemError`** instead of returning an empty
   value. This is a CPython 3.12.3 defect; the Mojo port should not reproduce
   a `SystemError` equivalent. Decision needed in Phase 2 (recommended: clean
   `Error` or empty result, documented as an intentional deviation).
2. **Negative-offset semantics are unusual** (`offset + size <= 0` rule).
   Recommended v0.1.0 Mojo behavior: reject negative offsets with a clear
   `Error` and document the difference, unless review decides to reproduce
   CPython's rule exactly.
3. **NaN payloads are not preserved** through Python float round trips in
   several cases; exact byte comparisons must avoid assuming payload
   preservation.
4. **Native `@` mode depends on the host C ABI** (`l`/`L` are 8 on this
   x86-64 Linux host, 4 in standard modes). Standard modes are portable across
   platforms; native alignment/size must be derived from target facts or
   deferred.
5. **`Struct` uses identity equality and no value hashing semantics**; it is
   an object, not a value record.
6. **Module-level compiled-format cache** (`MAXCACHE = 100`, `_clearcache()`)
   affects performance and cache observability, not encoded bytes. A Mojo
   library should expose reusable compiled formats rather than mimic the cache.
7. **`calcsize` accepts `str` and `bytes`** formats; `b"\xffi"` is rejected as
   a bad format character (ASCII interpretation).
8. **Trailing buffer bytes** are rejected by `unpack` and accepted by
   `unpack_from`; `iter_unpack` requires exact divisibility.

## 9. Scope decision pointers

The feature-by-feature compatibility matrix and the v0.1.0 include/defer
decision are in [`api-scope.md`](api-scope.md). In summary, Phase 1 recommends
v0.1.0 supporting explicit standard byte orders `<`, `>`, `=`, `!` and the
standard format character set, while deferring native `@` alignment, unprefixed
native defaults, and `n`/`N`/`P` pointer-sized fields until a target-ABI audit
is performed.
