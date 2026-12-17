# Struct compatibility matrix (v0.1.0)

**Release status:** final compatibility matrix for `v0.1.0`, published as
`struct-v0.1.0`. Phase 5 benchmarking and Phase 6 release preparation introduced
no new behavior or compatibility deviations.

This matrix compares the native Mojo `mojo_struct` implementation with the
behavioral reference, CPython 3.12.3 `struct` at `/usr/bin/python3.12`. It
records both the intentionally supported subset and every intentional
deviation established by the Phase 3 differential campaign and Phase 4 review.

The target is compatibility for the explicitly supported subset, not a claim of
universal CPython parity.

## Supported v0.1.0 surface

- **Prefixes:** `=` (native byte order, standard sizes, no alignment), `<`
  (little), `>` (big), `!` (network/big).
- **Format codes:** `x c b B ? h H i I l L q Q e f d s p`.
- **Module functions:** `calcsize`, `pack`, `unpack`, `pack_into`,
  `unpack_from`, eager `iter_unpack`.
- **Types and methods:** `StructValue`, `FieldSpec`, `StructFormat` with
  `format()`, `size()`, `fields()`, `pack`, `pack_into`, `unpack`,
  `unpack_from`, eager `iter_unpack`.
- **Typed layer:** `BinaryWriter`, `BinaryReader`, and borrowed-buffer
  `read_*_at`/`write_*_at` helpers.

## Intentional deviations

| # | Area | CPython 3.12.3 behavior | Native Mojo behavior | Reason | Intentional | Acceptable for v0.1.0 |
|---|---|---|---|---|---|---|
| 1 | Error model | Raises Python exception classes (`struct.error`, `TypeError`, `OverflowError`, etc.) with CPython messages | Raises Mojo `Error` with deterministic category prefixes `format:`, `value:`, `buffer:`, `offset:`, `size:` | Native library has no Python runtime/FFI dependency | Yes | Yes |
| 2 | `iter_unpack` | Returns a lazy iterator; errors surface when iterated | Returns an eager `List[List[StructValue]]`; validates and materializes immediately | Mojo has no Python generator protocol; eager list matches other PyroMojo ports | Yes | Yes |
| 3 | Negative offsets | `unpack_from`/`pack_into` accept a narrow negative-offset rule relative to buffer end (for example offset `-4` with byte size 4) | Rejects every negative offset with `offset:` before access | Simpler, safer explicit offset contract | Yes | Yes |
| 4 | Zero-length Pascal strings (`0p`) | `unpack`/`unpack_from` of `0p` raise `SystemError: Negative size passed to PyBytes_FromStringAndSize`; `pack_into` writes a stray `0xff` length byte at the offset despite declaring size 0 (when the destination has room) | `unpack`/`unpack_from` return one empty bytes value; `pack_into` writes no bytes and leaves the destination unchanged | CPython 3.12.3's zero-size Pascal behavior is a runtime `SystemError`/stray-write artifact, not useful semantics; native follows the declared size 0 and preserves `pack_into` atomicity | Yes | Yes |
| 5 | Pack allocation guard | Attempts to allocate the declared packed size | `pack` rejects output above 1 GiB (`MAX_PACK_BYTES`) with `size:` before allocation | Native denial-of-service guard requested by the Phase 2 scope; `calcsize` and `pack_into` are unaffected | Yes | Yes |
| 6 | Format input type | Accepts `str` and bytes-like format strings (CPython encodes `str` as ASCII; bytes are accepted directly) | Accepts `String` only; raw-byte format strings are deferred; non-ASCII input reports `format:` | `String` is the idiomatic Mojo text type; bytes formats add an unnecessary overload for v0.1.0 | Yes | Yes |
| 7 | Writable buffers | `pack_into` accepts any writable buffer-protocol object | Requires a mutable `Span[mut=True, UInt8, _]` over caller-owned bytes | Mojo has no Python buffer protocol; explicit mutable span is the safe native contract | Yes | Yes |
| 8 | Metadata extension | `struct.Struct` exposes `format` and `size`; field metadata is not a public API | `StructFormat.fields()` returns `FieldSpec` metadata (`symbol`, `kind`, `count`, `offset`, `size`, `alignment`) | Native extension used by tests and useful for layout inspection; additive, not replacing CPython behavior | Yes | Yes |
| 9 | Dynamic Python coercion | Integer formats accept objects with `__index__`; `?` uses truthiness of arbitrary objects | `StructValue` requires the matching explicit tag (`SV_INT`/`SV_UINT`/`SV_BOOL`/`SV_FLOAT`/`SV_BYTES`); wrong tags raise `value:` | Native tagged value model; no Python object protocol | Yes | Yes |
| 10 | Buffer protocol / memoryview | Accepts bytes, bytearray, memoryview, and other buffer objects | Accepts `Span[UInt8, _]` / `Span[mut=True, UInt8, _]` only | No Python runtime and no buffer-protocol abstraction in Mojo 1.2.0 | Yes | Yes |
| 11 | Lazy generators | `iter_unpack` is lazy | Eager list result | Same as deviation 2 | Yes | Yes |
| 12 | `Struct` identity/cache semantics | `struct.Struct` objects have identity, equality, and internal format caching; `struct` caches recently parsed formats | `StructFormat` is an explicit owned value with deep-copy semantics; no global parse cache or `Struct` identity/equality contract | Native value types and explicit ownership; module functions parse per call | Yes | Yes |
| 13 | Native `@` layout | `@` and unprefixed formats use native byte order, native sizes, and native alignment/padding | `@` and unprefixed non-empty formats raise `format: native '@' alignment is deferred; use <, >, =, or !` | Native alignment is platform-dependent and not implemented in v0.1.0 | Yes | Yes |
| 14 | `n`, `N`, `P` | `n`/`N` are platform `ssize_t`/`size_t`; `P` is `void *`; behavior depends on native mode | Rejected with `format: native format code '...' is deferred` | Pointer- and platform-sized fields are outside the standard-mode subset | Yes | Yes |
| 15 | Non-ASCII format strings | CPython raises `UnicodeEncodeError` while encoding the format as ASCII | Raises `format: bad char in struct format ...` | Native parser rejects the invalid UTF-8/ASCII byte as a format error; both implementations reject the input | Yes | Yes |
| 16 | `q`/`Q` out-of-64-bit and negative unsigned inputs | Python `int` can be arbitrarily large and negative; `pack` rejects values outside each format's signed/unsigned range | `StructValue` stores `Int64`/`UInt64`; values inside the full 64-bit ranges agree. Python integers outside 64 bits are not representable, and unsigned fields require `SV_UINT` (non-negative), so negative inputs are rejected with `value:` | Native fixed-width value model | Yes | Yes |
| 17 | NaN payloads | CPython canonicalizes some NaN payloads when widening binary16/binary32 to Python `float` | Native conversion may preserve payload bits for binary16 widening; pack of canonical NaN inputs agrees | Mojo float conversion preserves payload bits; NaN classification and sign are preserved | Yes | Yes |

## Deviations verified by the differential harness

- Deviations 1, 3, 4, 5, 6, 13, 14, 15, and 16 have dedicated golden,
  randomized, or error-contract checks in `tests/python_compat/`.
- The zero-length Pascal deviation was extended in Phase 4 after targeted
  probes confirmed the `unpack_from` `SystemError` and `pack_into` stray-write
  behavior; golden cases and native tests cover both module and `StructFormat`
  paths.
- Deviation 2 is a type-level contract; the CLI compares materialized records
  and error behavior, while the API documentation states the eager return type.
- Deviation 17 is handled in `support/serialization.py` by comparing NaN
  classification and sign rather than arbitrary payload bits. Canonical NaN
  pack outputs are still compared byte-for-byte.

## Behavioral defects found and fixed

### Phase 3

- **Pascal-string packing clamp:** for counts above 256, the packed content
  must retain `min(len(value), count - 1)` bytes while only the length byte is
  clamped to 255. The implementation previously clamped the copied content to
  255 bytes as well. This was fixed in `format.mojo`; a native regression
  assertion and golden case `p pack count 300 content clamp` cover it.
- No other native library mismatches were found across the 208 golden cases,
  4,000 seeded randomized cases, and explicit error-contract cases.

### Phase 4

- No new native library defects were found. Targeted edge-case probes expanded
  the documented zero-length Pascal deviation to `unpack_from` and `pack_into`
  (see row 4 above); native behavior was retained as safe and coherent.
- The differential harness was hardened to reject out-of-range signed/unsigned
  integers instead of masking them into the binary protocol; see
  [`PHASE4_REVIEW.md`](PHASE4_REVIEW.md).
