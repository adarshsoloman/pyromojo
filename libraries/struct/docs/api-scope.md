# Proposed native Mojo API and v0.1.0 scope

This is the Phase 1 design. The native Phase 2 implementation realizes the
in-scope API described here; implementation deltas and verified evidence are
recorded in [§9](#9-phase-2-implementation-status) and in
[`../IMPLEMENTATION_NOTES.md`](../IMPLEMENTATION_NOTES.md). Phase 3 completed
full differential validation against exact CPython 3.12.3, Phase 4 reviewed
the implementation, harness, and documentation, and Phase 5 added the
137-workload benchmark suite. Phase 6 finalized and published the v0.1.0
release without changing this scope; see [`PHASE3_REPORT.md`](PHASE3_REPORT.md),
[`PHASE4_REVIEW.md`](PHASE4_REVIEW.md), [`compatibility-matrix.md`](compatibility-matrix.md),
[`../benchmarks/PERFORMANCE_REPORT.md`](../benchmarks/PERFORMANCE_REPORT.md), and
[`../RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md).

## 1. Design principles

The port should be Mojo-idiomatic first and CPython-compatible second:

- **Explicit static types and explicit endianness** for direct Mojo use.
- **Owned buffers** (`List[UInt8]`) and borrowed read views (`Span[UInt8, _]`)
  with explicit bounds checks before every access.
- **Errors are Mojo `Error` values** with deterministic, category-prefixed
  messages; not Python exception classes or message text.
- **No hidden dynamic protocol**: callers do not pass arbitrary Python-like
  objects, `__index__` objects, or buffer-protocol objects. Values are either
  statically typed (Tier 1) or represented by an explicit flat `StructValue`
  (Tier 2).
- **Reusable parsed formats** (`StructFormat`) instead of relying on a global
  cache or the generic `Dict` limitation encountered in other PyroMojo ports.
- **No runtime Python dependency** and **no cross-library dependency**.

## 2. Approach comparison

### Approach A — Format-driven API only

A direct CPython-shaped API: a format string describes the record, and a
dynamic value container carries heterogeneous pack/unpack values.

| | Assessment |
|---|---|
| Strengths | Closest behavioral mapping to CPython `struct`; supports runtime format strings; natural fit for golden vectors and differential tests; reusable compiled format. |
| Weaknesses | Requires a dynamic tagged value container (`StructValue`) because Mojo lacks Python's heterogeneous argument passing; format errors move from compile time to runtime; values in `List[StructValue]` are less ergonomic and allocate more than typed calls; cannot express caller-owned move-only byte buffers directly without a value model. |
| Mojo-idiomatic? | Partially: the dynamic container mirrors the existing `mojo_msgpack` `Value` pattern, but a pure format API feels like emulating Python rather than using Mojo's static type system. |

### Approach B — Typed reader/writer only

A native binary cursor API with explicit typed methods, e.g. `write_u32`,
`read_f64`, and an explicit `Endian` selection. No format-string parser.

| | Assessment |
|---|---|
| Strengths | Fully statically typed, zero dynamic dispatch, no tagged value allocations, excellent Mojo ergonomics and predictable performance; direct control of ownership (owned writer buffer, borrowed `Span` reads); compile-time widths eliminate range checks for typed writes. |
| Weaknesses | Does not accept CPython format strings; cannot validate against CPython's format grammar or compute layouts/padding; no single-call `calcsize` for a Python-style format; users must know each field in code. |
| Mojo-idiomatic? | Yes, strongly. |

### Recommended: Approach C — Hybrid

Deliver both layers over one codec core:

1. **Tier 1 core:** typed `BinaryWriter`, `BinaryReader`, and `*_at` free
   functions for zero-copy borrowed-span reads and mutable-span writes.
2. **Tier 2 compatibility:** `StructFormat` + parser + `StructValue` + module
   functions for CPython-compatible format descriptions and differential
   validation.

The format layer delegates scalar conversion to the same codec functions as
the typed layer. This avoids duplicate endian/float logic while giving Mojo
users a statically typed path and CPython users a format-driven path.

## 3. Error contract (all tiers)

- All fallible public functions/methods are `raises` and raise Mojo `Error`
  values (no Python exception hierarchy).
- Messages have deterministic prefixes:
  - `format: ...` — invalid format string, unsupported prefix/character,
    repeat-count syntax, deferred native mode.
  - `value: ...` — wrong value count/kind, integer range, invalid bytes length
    for `c`, float overflow for `e`/`f`. (`s`/`p` accept any bytes length and
    truncate or pad according to the field count.)
  - `buffer: ...` — buffer too short or wrong length for
    `unpack`/`unpack_from`/`pack_into`, read/write past buffer, `iter_unpack`
    non-multiple length or zero struct size.
  - `offset: ...` — negative explicit offsets for format operations and invalid
    `BinaryReader.seek` positions. Out-of-range `unpack_from`/`pack_into`
    extents are reported as `buffer:`.
  - `size: ...` — size arithmetic overflow (`total struct size too long`),
    repeat/digit overflow, and the native 1 GiB `pack` allocation guard.
- Messages are documented and tested by category and behavior, not as Python
  message parity. CPython's zero-length Pascal quirks (`unpack`/`unpack_from`
  `SystemError` and `pack_into` stray `0xff` write for `0p`) are not
  reproduced.

## 4. Tier 1 — Core typed API

### 4.1 Shared types

- Use `Endian` from `std.sys.info` (`Endian.little`, `Endian.big`,
  `Endian.native()`). Do not define a duplicate byte-order enum.
- `Span[UInt8, _]` for borrowed read-only buffers;
  `Span[mut=True, UInt8, _]` for writable buffers.
- `List[UInt8]` for owned byte buffers.

### 4.2 `write_*_at` / `read_*_at` free functions

Stateless helpers in the codec layer, operating on a caller buffer at an
explicit offset:

```text
write_u8_at(mut buffer: Span[mut=True, UInt8, _], offset: Int, value: UInt8) raises
write_u16_at(mut buffer: Span[mut=True, UInt8, _], offset: Int, value: UInt16, endian: Endian) raises
write_u32_at(..., value: UInt32, endian: Endian) raises
write_u64_at(..., value: UInt64, endian: Endian) raises
write_i8_at / write_i16_at / write_i32_at / write_i64_at                    # raises
write_f16_at(..., value: Float16, endian: Endian) raises
write_f32_at / write_f64_at                                                # raises
write_bool_at(..., value: Bool) raises
write_bytes_at(..., bytes: Span[UInt8, _]) raises

read_u8_at(buffer: Span[UInt8, _], offset: Int) raises -> UInt8
read_u16_at(buffer: Span[UInt8, _], offset: Int, endian: Endian) raises -> UInt16
... (same families, including read_bool_at and read_bytes_at returning a copy)
```

Behavior and properties:

- Every offset is validated (`offset >= 0` and
  `offset + width <= len(buffer)`) before indexing; failure raises
  `Error("buffer: ...")`. This prevents process-aborting OOB asserts.
- Scalars are encoded/decoded in the requested `Endian`; `u8`/`i8`/`bool` have
  no endian effect. Boolean encoding uses 0/1; decode treats any nonzero byte
  as `True`.
- Floats use `to_bits()`/`from_bits`/`bitcast` plus integer endian handling;
  no floating `as_bytes` is assumed.
- Allocation: none (writes in place; reads return scalars; `read_bytes_at`
  allocates a copied `List[UInt8]` of `count` bytes).
- Complexity: O(1) per fixed-width scalar; O(count) for byte slices.
- Mojo-idiomatic: yes — explicit offsets, explicit mutability, no hidden copies.

### 4.3 `BinaryWriter`

```text
struct BinaryWriter(Movable):
    var data: List[UInt8]
    var endian: Endian

    def __init__(out self, endian: Endian = Endian.little)
    def __init__(out self, capacity: Int, endian: Endian = Endian.little)
    def write_u8(mut self, value: UInt8)
    def write_u16(mut self, value: UInt16)
    def write_u32(mut self, value: UInt32)
    def write_u64(mut self, value: UInt64)
    def write_i8 / write_i16 / write_i32 / write_i64
    def write_f16(mut self, value: Float16)
    def write_f32 / write_f64
    def write_bool(mut self, value: Bool)
    def write_bytes(mut self, bytes: Span[UInt8, _])
    def write_zeros(mut self, count: Int) raises
    def reset(mut self)
```

- Owns one `List[UInt8]`; append amortized O(1), `write_bytes` O(n),
  `write_zeros` rejects negative count. The `data` field is directly
  inspectable; callers can copy or transfer it using normal Mojo ownership.
- `endian` controls multi-byte methods; it is a public field so a caller can
  switch mode deliberately, but each method is still explicit in behavior.
- No borrowed span escapes the writer; no hidden copies.
- Mojo-idiomatic: yes — statically typed writes avoid range checks (the value
  type already guarantees width).

### 4.4 `BinaryReader`

Because storing a borrowed `Span[UInt8, _]` in a struct failed to compile in
the Mojo 1.2.0 probe (`'Span[UInt8, _]' is not concrete`), the v0.1.0 cursor
reader owns its input buffer (moved in), while zero-copy reads are available
through the stateless `read_*_at` functions:

```text
struct BinaryReader(Movable):
    var data: List[UInt8]
    var position: Int
    var endian: Endian

    def __init__(out self, var data: List[UInt8], endian: Endian = Endian.little)
    def remaining(self) -> Int
    def is_at_end(self) -> Bool
    def seek(mut self, position: Int) raises
    def reset(mut self)
    def read_u8(mut self) raises -> UInt8
    ... (all scalar families; raises on insufficient bytes)
    def read_bytes(mut self, count: Int) raises -> List[UInt8]
```

- Ownership: input `List[UInt8]` is moved into the reader (use the existing
  repository pattern `def __init__(out self, var data: List[UInt8])` with
  `self.data = data^`); callers that need to retain the buffer pass
  `.copy()` or use `read_*_at` on a `Span`.
- Every read checks `position` and `position + width <= len(data)` before
  indexing; on failure it raises `Error("buffer: ...")` and leaves `position`
  unchanged.
- `seek` accepts `0 <= position <= len(data)`; failure raises
  `Error("offset: ...")`.
- `read_bytes(count)` allocates and returns a copied byte list; no span into
  reader-owned memory is exposed.
- Complexity: O(1) per scalar, O(count) for `read_bytes`.
- Mojo-idiomatic: yes — explicit ownership and checked cursor state.

## 5. Tier 2 — Compatibility format API

### 5.1 `StructValue`

A flat tagged value record, following the existing `mojo_msgpack.Value`
pattern, because Mojo does not have a heterogeneous dynamic argument list:

```text
comptime SV_INT: UInt8 = 0
comptime SV_UINT: UInt8 = 1
comptime SV_FLOAT: UInt8 = 2
comptime SV_BOOL: UInt8 = 3
comptime SV_BYTES: UInt8 = 4

struct StructValue(Deinitable, Copyable, Movable):
    var kind: UInt8
    var int_bits: UInt64       # two's-complement bits for SV_INT
    var uint_value: UInt64     # SV_UINT
    var float_value: Float64   # SV_FLOAT
    var bool_value: Bool       # SV_BOOL
    var bytes_value: List[UInt8]  # SV_BYTES; empty for non-byte kinds

    @staticmethod
    def from_int(value: Int64) -> Self
    @staticmethod
    def from_uint(value: UInt64) -> Self
    @staticmethod
    def from_float(value: Float64) -> Self
    @staticmethod
    def from_bool(value: Bool) -> Self
    @staticmethod
    def from_bytes(value: Span[UInt8, _]) -> Self   # copies bytes

    def as_int(self) raises -> Int64
    def as_uint(self) raises -> UInt64
    def as_float(self) raises -> Float64
    def as_bool(self) raises -> Bool
    def as_bytes(self) raises -> List[UInt8]   # copy; kind-checked
```

Copy/move/deinit are implemented explicitly (deep-copying `bytes_value`) so no
aliasing or double-free behavior is left to implicit rules. Scalar values
carry an empty byte list. Conversions in `pack` validate range and kind, so
wrong kinds or out-of-range integers raise `Error("value: ...")`.

### 5.2 `FieldSpec` and `StructFormat`

```text
struct FieldSpec(Copyable, Movable, ImplicitlyCopyable, Equatable):
    var symbol: UInt8       # ASCII format character ('i', 's', 'x', ...)
    var kind: UInt8         # internal field-kind tag
    var count: Int
    var offset: Int
    var size: Int
    var alignment: Int

struct StructFormat(Copyable, Movable, Deinitable):
    def __init__(out self, format: String) raises
    def size(self) -> Int
    def format(self) -> String          # copy of original format string
    def fields(self) -> List[FieldSpec] # copy of parsed layout
    def pack(self, values: Span[StructValue, _]) raises -> List[UInt8]
    def pack_into(
        self,
        mut buffer: Span[mut=True, UInt8, _],
        offset: Int,
        values: Span[StructValue, _],
    ) raises
    def unpack(self, buffer: Span[UInt8, _]) raises -> List[StructValue]
    def unpack_from(self, buffer: Span[UInt8, _], offset: Int = 0) raises -> List[StructValue]
    def iter_unpack(self, buffer: Span[UInt8, _]) raises -> List[List[StructValue]]
```

- Parsing is done once in the constructor; `StructFormat` stores owned fields
  and layout facts. Reuse avoids reparsing and avoids any global dictionary
  cache. `format()` returns a copy; `fields()` returns a copy so callers cannot
  mutate internal layout.
- `pack` validates value count and ranges, writes into a newly allocated
  `List[UInt8]` of `size()` bytes; O(size) time and O(size) output allocation.
- `pack_into` validates offset and writable span extent before writing; no
  output allocation; returns nothing (equivalent to Python `None`).
- `unpack` requires `len(buffer) == size()`; `unpack_from` requires
  `offset >= 0` and `offset + size() <= len(buffer)`. Both return one
  `StructValue` per non-padding item.
- `iter_unpack` is **eager**: it returns a `List[List[StructValue]]` of
  records (one list per record). It requires a nonzero struct size and a
  buffer length divisible by `size()`, matching CPython's conditions;
  an empty buffer yields an empty list. The eager-list difference is
  documented (same convention as Difflib's eager results).
- `StructFormat` is a value/copyable type; copying deep-copies the parsed
  fields. Equality semantics are not intended to mimic Python's identity
  comparison; use the original format string or compare fields if needed.
- Mojo-idiomatic note: `StructFormat` is a compiled layout with explicit
  methods; `StructValue` is the deliberate dynamic boundary required for
  runtime format compatibility.

### 5.3 Module-level functions

```text
calcsize(format: String) raises -> Int
pack(format: String, values: Span[StructValue, _]) raises -> List[UInt8]
unpack(format: String, buffer: Span[UInt8, _]) raises -> List[StructValue]
unpack_from(format: String, buffer: Span[UInt8, _], offset: Int = 0) raises -> List[StructValue]
pack_into(
    format: String,
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    values: Span[StructValue, _],
) raises
iter_unpack(format: String, buffer: Span[UInt8, _]) raises -> List[List[StructValue]]
```

Module functions parse the format on each call (O(format length)); users
packing/unpacking repeatedly should construct a `StructFormat` once. There is
no module-global cache in v0.1.0.

### 5.4 Format grammar supported by v0.1.0

- **Prefix:** explicit standard modes only: `=`, `<`, `>`, `!`. A non-empty
  format without one of these prefixes, or with `@`, is rejected with
  `Error("format: native '@' alignment is deferred; use <, >, =, or !")`.
  The empty format (and whitespace-only format) produces size 0 and no fields.
  (CPython defaults unprefixed formats to `@`; silently treating them as
  standard would be wrong, so v0.1.0 rejects them explicitly.)
- **Character set:** `x c b B ? h H i I l L q Q e f d s p`.
  - Standard sizes: `l`/`L` are 4 bytes in all supported modes; `q`/`Q` are 8;
    `e`/`f`/`d` are 2/4/8; integers are 1/2/4/8; `s`/`p` count bytes; `c` is
    1 byte per repeat; `x` is 1 pad byte per repeat.
  - Default count is 1 for `s`, `p`, `c`; a count preceding `s`/`p` is the
    field length and produces one bytes value. Other counted items produce
    `count` values (repeat semantics); `x` produces no values.
  - Signedness mapping: `b,h,i,l,q` -> `SV_INT` with range checks; `B,H,I,L,Q`
    -> `SV_UINT` with range checks; `?` -> `SV_BOOL`; `e,f,d` -> `SV_FLOAT`;
    `c,s,p` -> `SV_BYTES`; `x` -> no value.
- **Syntax rules:** repeat counts are decimal with optional leading zeros; a
  count without a following format character is an error; whitespace between
  items is ignored; whitespace inside a count is an error; the prefix must be
  the first character; format strings are `String`/ASCII (non-ASCII rejected as
  a bad character). Use checked arithmetic for `count * item_size` and offset
  accumulation; reject totals above `Int64` max with a size-overflow error.
- **Deferred grammar:** `@`/unprefixed native mode, native `l`/`L` size,
  native alignment, `n`/`N`/`P`, and format strings supplied as raw bytes.
- **String/Pascal details:** `s` truncates/zero-pads to count and unpack
  returns all count bytes. `p` stores a length byte clamped to
  `min(255, count - 1)`, truncates/pads, and unpack clamps the length byte to
  count - 1. For `0p`, CPython 3.12.3 raises `SystemError`; v0.1.0 should
  return/raise a clean documented behavior (recommended: `unpack` of a
  zero-length `p` field returns an empty bytes value, and `pack` emits no
  bytes), recorded as an intentional deviation.
- **Value count:** `pack` requires exactly the number of non-`x` output items;
  otherwise `Error("value: pack expected N values, got M")`.
- **`e` / float conversion:** implementations must validate range and
  overflow explicitly where CPython raises (half: finite values with
  magnitude at the rounding-overflow threshold must raise rather than become
  infinity, matching observed CPython 3.12.3 behavior; `f` overflow must also
  be checked explicitly since Mojo `Float32(3.5e38)` produced NaN bits while
  `Float32(1e40)` produced infinity). Exact rounding parity for
  Float16/Float32 must pass differential tests before v0.1.0 ships; if parity
  cannot be established, defer `e` (and/or `f` if unverified) rather than ship
  approximate behavior.

## 6. Feature tiers

| Tier | Features | v0.1.0 decision |
|---|---|---|
| **Tier 1 — Core** | `BinaryWriter`, `BinaryReader`, `write_*_at`/`read_*_at`, explicit `Endian`, bounds-checked offsets, integer widths 8/16/32/64, `Float16`/`Float32`/`Float64` bit encoding, `Bool`, raw bytes, zero padding, mutable-span writes. | **Include.** |
| **Tier 2 — Compatibility** | `StructFormat` parser and reusable layouts, `FieldSpec`, `StructValue`, `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`, eager `iter_unpack`, prefixes `= < > !`, chars `x c b B ? h H i I l L q Q e f d s p`, standard sizes/no alignment, non-negative offsets, repeated records. | **Include.** Gate `e` on verified CPython float parity. |
| **Tier 3 — Advanced** | Native `@` byte order + native alignment and padding; unprefixed native default; native `l`/`L` platform sizes; `n`/`N`/`P` pointer/ssize fields; format input as bytes; CPython-style negative-offset rule; zero-copy borrowed-cursor reader using origin-parameterized `Span` storage; optional parse cache; compile-time format parameters. | **Defer to post-v0.1.0.** Reject `@`/unprefixed and `n`/`N`/`P` clearly in v0.1.0. |
| **Tier 4 — Deferred or unsupported** | Python dynamic object coercion (`__index__`, truthiness on arbitrary objects), arbitrary buffer-protocol/memoryview integration, Python exception classes/messages, lazy generators, `Struct` identity-equality and module cache/`_clearcache` semantics, `SystemError` for `0p` I/O, cross-platform native C ABI parity without an ABI audit. | **Do not implement; document as intentional differences.** |

## 7. Compatibility matrix

Compatibility levels: **Exact** = planned byte/value/layout equivalence in
supported modes; **Numerical** = exact numeric values/bits aside from documented
NaN payload caveat; **Intentional difference** = deliberate native behavior;
**Deferred** = Tier 3/4; **Unsupported** = not planned.

| Feature | CPython behavior | Proposed Mojo behavior | Compatibility level | Technical difficulty | Recommendation for v0.1.0 |
|---|---|---|---|---|---|
| Module functions `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`, `iter_unpack` | Python functions returning tuples/bytes/lazy iterator; errors are `struct.error`/`TypeError`/`OverflowError` | Same names as functions taking `String` format and `Span[StructValue]`; return `List[StructValue]`/`List[UInt8]`/eager list; raise Mojo `Error` | Exact data for supported subset; Intentional difference in signatures/containers/errors | Medium | Include Tier 2 |
| `Struct` compiled format | `Struct(format)` with `.format`, `.size`, `.pack`/`.unpack`/etc.; identity equality; module cache of 100 | `StructFormat(format)` with `.format()`, `.size()`, `.fields()`, same pack/unpack methods; value/copyable type; no global cache | Exact layout/data; Intentional difference in object model | Medium | Include Tier 2 |
| Prefixes `<`, `>`, `!`, `=` | Standard sizes/no alignment; little/big/network/native byte order | Same standard sizes/no padding; `=` uses `Endian.native()` byte order | Exact | Low | Include |
| Prefix `@` and unprefixed formats | Native byte order, native sizes and alignment/padding; default when no prefix | Rejected with a clear deferred-native error (except empty/whitespace-only format as size 0) | Deferred (explicit rejection) | High (ABI/target mapping) | Defer Tier 3; never silently approximate |
| Native alignment and padding | Align before each item (including zero-count items), no trailing pad; host-dependent sizes | Deferred with `@`; standard modes have no padding | Deferred | High | Defer Tier 3 |
| Format chars `x,c,b,B,?,h,H,i,I,l,L,q,Q,e,f,d,s,p` | Sizes/ranges/packing as documented | Same standard-mode sizes and semantics; `l`/`L` always 4; explicit range/overflow errors | Exact / Numerical (`e,f,d`), `p` edge quirks documented | Medium | Include |
| `n`, `N`, `P` | Native-only pointer/ssize types (8 bytes on this host); rejected in standard modes | Rejected in v0.1.0 with clear error | Deferred | High (platform ABI) | Defer Tier 3 |
| Repeat counts and whitespace grammar | Decimal counts (leading zeros OK), whitespace between items; errors for count without item or misplaced whitespace/prefix; size overflow error | Match syntax and errors using Mojo `Error`; checked size arithmetic capped at `Int64` max | Exact behavior; Intentional difference in error type/message | Low/Medium | Include |
| Integer range validation | Raises `struct.error` outside type range; no wrap | Raises `Error("value: ...")` after explicit bounds checks | Exact behavior; Intentional difference in exception type | Low | Include |
| Boolean `?` | Pack truthiness; unpack any nonzero byte → `True` | `StructValue` bool/`Bool`; `write_bool`/`read_bool` 0/1; decode nonzero → `True` | Exact data | Low | Include |
| Floats `e`, `f`, `d` | IEEE binary16/32/64; signed zero; inf/NaN; half overflow error at ≥65520; NaN payload not preserved in general | Bit-exact IEEE encoding via integer bits; same finite overflow rejection if verified; NaNs accepted; payload behavior verified in Phase 3 | Numerical exact within verified cases; NaN caveat | Medium/High for Float16 rounding parity | Include `f`/`d`; include `e` only after Phase 2/3 parity gate |
| `s` fixed byte string | Truncate/zero-pad to count; unpack returns all count bytes; accepts bytes/bytearray; rejects str/memoryview | `StructValue` bytes with same truncation/padding and unpack length; `Span` input | Exact | Low | Include |
| `p` Pascal string | Length byte ≤ min(255, count-1), clamp on unpack; `p` default count 1 yields `b"\x00"`; `0p` unpack raises `SystemError` in CPython 3.12.3 | Same normal behavior; `0p` uses clean documented behavior instead of `SystemError` | Exact except documented `0p` deviation | Low/Medium | Include with deviation documented |
| `c` character | One-byte value; count repeats produce count values | Same one-byte values; validates bytes length 1 | Exact | Low | Include |
| `x` padding | Emits/consumes zero bytes; no result value | Same via `write_zeros`/skip; no `StructValue` produced | Exact | Low | Include |
| Buffer length rules (`unpack` exact, `unpack_from` extra allowed) | `unpack` requires exact length; `unpack_from` requires at least offset+size; `iter_unpack` divisibility and nonzero size | Same validation conditions; raises Mojo `Error("buffer: ...")` before access | Exact semantics; Intentional difference in error type | Low | Include |
| Non-negative offsets for `unpack_from`/`pack_into` | Default offset 0 for `unpack_from`; explicit offset for `pack_into`; bounds checked | Same non-negative offset rules and defaults (for method/function APIs) | Exact semantics | Low | Include |
| Negative offsets | Quirky rule (`offset + size <= 0` allowed, then `offset += len(buffer)`); otherwise error | Rejected with `Error("offset: negative offsets are not supported")` | Intentional difference | Low | Recommend reject in v0.1.0; revisit in Tier 3/open question |
| Writable buffer for `pack_into` | Runtime TypeError for read-only buffers | Compile-time distinction via `Span[mut=True, UInt8, _]`; no runtime TypeError needed | Intentional difference | Low | Include |
| `iter_unpack` laziness | Returns a lazy iterator | Returns eager `List[List[StructValue]]`; same size/multiple errors | Intentional difference (eager) | Low | Include eager; document memory cost |
| Format input types | Accepts `str` or ASCII `bytes` | `String` only in v0.1.0; non-ASCII/bytes formats deferred | Deferred/Intentional difference | Low | Defer bytes format to Tier 3 |
| Module format cache / `_clearcache` | Dict cache capped at 100, clearable | No global cache; reuse `StructFormat` (or defer optional cache) | Intentional difference | Low | Document; no `_clearcache` API |
| Python dynamic objects, `__index__`, buffer protocol, memoryview | Accepted through Python C-API conversions | Not supported; typed values/`Span`/`List[UInt8]` only | Unsupported (intentional) | N/A | Document as native contract |
| Python exception classes/messages | `struct.error`, `TypeError`, `OverflowError`, `SystemError` | Mojo `Error` with category-prefixed messages; no class parity | Intentional difference | N/A | Document explicitly |
| `Struct` equality/identity | Two `Struct` objects compare `False` unless same object | No identity-based equality promise; `StructFormat` is a value type | Intentional difference | Low | Document; do not claim Python identity parity |
| Native C ABI sizes (`@l`, pointers) across platforms | Host C ABI dependent | Deferred in v0.1.0 | Deferred | High | Tier 3 with target audit |

## 8. Explicit v0.1.0 scope decision

### Included

- Tier 1 typed writer/reader/core codec API.
- Tier 2 format parser, `StructFormat`, `FieldSpec`, `StructValue`, module
  convenience functions, standard byte-order prefixes `= < > !`, and standard
  format characters `x c b B ? h H i I l L q Q e f d s p`.
- Non-negative offset handling, buffer bounds checks, range checks, size
  overflow guards, eager repeated-record unpack, documented intentional
  differences.

### Deferred

- `@` native alignment/default, native `l`/`L`/`n`/`N`/`P`, pointer-sized
  fields, format bytes input, CPython negative-offset rule, borrowed-span
  cursor storage, parse cache, compile-time format parameters.
- The explicit deferred API surface is not advertised as implemented.

### Rationale

- Standard byte-order modes (`<`, `>`, `=`, `!`) cover the portable binary
  interchange use case and are deterministic across platforms. Native
  alignment and pointer sizes are host-ABI-dependent and should be added only
  after a target abstraction is designed and verified; rejecting them
  explicitly prevents silently wrong cross-platform layouts.
- The hybrid typed layer provides Mojo-native usage without forcing all users
  through a dynamic value container.

## 9. Phase 2 implementation status

Phase 2 implements the in-scope Tier 1 and Tier 2 APIs. The implemented public
exports are `BinaryWriter`, `BinaryReader`, all `read_*_at` / `write_*_at`
functions (including byte helpers), `StructValue` with `SV_INT`, `SV_UINT`,
`SV_FLOAT`, `SV_BOOL`, `SV_BYTES`, `FieldSpec`, `StructFormat`, `calcsize`,
`pack`, `unpack`, `pack_into`, `unpack_from`, and eager `iter_unpack`. The
typed writer/reader expose public `data`/`endian` (and reader `position`) fields.
`write_zeros_at` is an internal helper not re-exported by `__init__.mojo`.

Phase 2 implementation decisions and deltas from this design:

- `StructFormat.pack` enforces a native 1 GiB allocation guard
  (`MAX_PACK_BYTES = 1073741824`) with a `size:` error; this is a Phase 2 DoS
  protection and is not CPython behavior. `calcsize` still reports valid large
  sizes and `pack_into` writes to a caller-owned buffer without this guard.
- `unpack`/`unpack_from` of `">0p"` return an empty bytes value and
  `pack_into` writes nothing; `pack(">0p", ...)` writes no bytes while
  consuming its bytes value. CPython's `SystemError` and stray `0xff`
  `pack_into` write are not reproduced.
- Negative offsets are rejected with `offset:`; CPython's narrow negative
  offset rule is not reproduced.
- `FieldSpec.alignment` is 1 for all supported standard-mode fields because no
  native alignment exists in v0.1.0.
- `e` (binary16) is included: Phase 2 targeted probes compared binary16 and
  binary32 pack conversion against CPython 3.12.3 on 426 representative values
  with zero mismatches and compared all 65,536 binary16 decode patterns (all
  non-NaN values matched exactly; NaN payload bits differ because CPython
  canonicalizes, so NaN payload equality is not claimed).
- `StructFormat` supports copy/move/deinit and returns independent copies from
  `format()`/`fields()`. `StructValue` deep-copies its byte payload on copy.
- `pack_into` validates offset, extent, and all values before any write, so
  failed calls do not partially mutate the destination.

The compatibility matrix in §7 remains the design target. Phase 3 completed
systematic differential validation against exact `/usr/bin/python3.12`, and
Phase 4 reviewed the implementation, documentation, and harness; current
evidence is in [`PHASE3_REPORT.md`](PHASE3_REPORT.md),
[`PHASE4_REVIEW.md`](PHASE4_REVIEW.md), and
[`compatibility-matrix.md`](compatibility-matrix.md). Deferred items in §8 remain
unimplemented.
