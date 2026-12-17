# Mojo 1.2.0 capability audit

This document records only capabilities that were actually compiled and
executed with the pinned Mojo 1.2.0 toolchain, plus explicitly marked
unverified gaps. Probe sources and full toolchain details are in
[`toolchain-feasibility.md`](toolchain-feasibility.md).

## 1. Toolchain and host

| Item | Verified value |
|---|---|
| Mojo binary | `.pixi/envs/default/bin/mojo` |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| Environment | `MODULAR_HOME="$PWD/.pixi/envs/default/share/max"` |
| Python reference | `/usr/bin/python3.12` (CPython 3.12.3) |
| Host | Linux x86-64, little-endian, AMD Ryzen 7 6800H, 16 logical CPUs, ~14.8 GiB RAM |
| Pixi CLI | Not on `PATH`; no Pixi solve/install/lock validation was performed |

The system `mojo` on `PATH` reports 1.0.0 and was **not** used. Mojo 1.2.0
language syntax observed during probes:

- `fn` was removed; declarations must use `def` (`error: 'fn' has been removed;
  use 'def' instead`).
- Local declarations require `var` (`error: implicit declaration of 'x' is not
  allowed; add 'var'`).
- Struct initializers use `out self`.
- Constructors that take ownership of a `List` field follow the existing
  repository pattern: `def __init__(out self, var data: List[UInt8]): self.data = data^`
  (verified in `libraries/msgpack/mojo/mojo_msgpack/integer.mojo` and its
  tests). Constructor parameter syntax is not uniform across all forms; for
  example `owned data: ...` was rejected by the parser.

## 2. Verified scalar types and sizes

Probe (`/tmp/mojo_probe_final.mojo`, `/tmp/mojo_probe_own2.mojo`) output:

```text
span len: 4 bytes: 17 68
after mut span write: 170
slice len: 2 first: 170
from Array LE: 287454020 BE: 1144201745
to_endian big: 1144201745
from_endian back: 287454020
float64 roundtrip: 1.5
string bytes len: 2 104
resize len: 4
sizes: 1 2 4 8 2 4 8
```

Additional probe output:

```text
cast UInt8(300): 44
cast Int8(200): -56
cast UInt64(Int64(-1)): 18446744073709551615
cast Int64(Int8(-1)): -1
align_of U8/U16/U32/U64/F16/F32/F64: 1 2 4 8 2 4 8
size_of Int/Int64/UInt64: 8 8 8
Float16(65519) bits: 31743
Float16(65520) bits: 31744
Float16(-0.0) bits: 32768
Float32(max) bits: 2139095039
Float32(3.5e38) bits: 2139334598
Float16(from_bits=0x7e00): nan
byte_swap u32: 1144201745
byte_swap u16: 13330
byte_swap u8: 18
```

Verified implications:

- `UInt8`, `UInt16`, `UInt32`, `UInt64` have sizes 1, 2, 4, 8 bytes and
  alignments 1, 2, 4, 8.
- `Float16`, `Float32`, `Float64` have sizes 2, 4, 8 bytes and alignments 2,
  4, 8. `Float16` exists and is usable.
- `Int` is 8 bytes on this host; `Int64` and `UInt64` are 8 bytes.
- Runtime integer conversions truncate/wrap silently (`UInt8(300) == 44`,
  `Int8(200) == -56`, `UInt64(Int64(-1))` is max `UInt64`, while
  `Int64(Int8(-1)) == -1`). A compatibility API must perform explicit range
  validation before narrowing.
- `Float16(value)` converts out-of-range finite values to infinity without
  raising (`Float16(65520)` has bits `31744`, the half infinity pattern),
  whereas CPython `pack("e", 65520.0)` raises `OverflowError`. Overflow range
  checks must be explicit if CPython behavior is required.

## 3. Byte-order, bit, and memory primitives

Verified:

- `from std.sys.info import size_of, Endian` and `from std.sys import align_of`
  compile and work. `Endian.little`, `Endian.big`, and `Endian.native()` exist;
  host is little-endian. (`is_little_endian()` was observed as deprecated in
  an earlier probe; use `Endian.native()` or `Endian.little`/`Endian.big`.)
- `std.bit.byte_swap(value)` works on runtime scalar integer values
  (`byte_swap(UInt32(0x11223344)) == 1144201745`, `byte_swap(UInt16(0x1234)) == 13330`).
- `std.simd` endian methods work:
  - `x.to_endian[Endian.big]()` on `UInt32(0x11223344)` returns `1144201745`.
  - `UInt32.from_endian[Endian.big](value)` reverses it back.
  - `UInt32.from_bytes[endian=Endian.little](arr)` and
    `[endian=Endian.big]` decode a fixed `Array[UInt8, 4]` into the expected
    values (`0x11223344` and `0x11223344` byte-reversed respectively).
- Important restriction: `from_bytes`/`as_bytes` are **integral-only** and
  `from_bytes` accepts a compile-time-sized `Array[UInt8, N]`. Passing a
  runtime `Span[UInt8, _]` failed to compile:
  `value passed to 'bytes' cannot be converted from 'Span[UInt8, origin_of(arr)]'
  to 'Array[UInt8, bytes.length]', it depends on an unresolved parameter
  'bytes.length'`. The previous attempt `UInt32.from_bytes(endian=...)(arr)`
  failed because `endian` is a compile-time parameter (`from_bytes[endian=...](arr)`),
  not a runtime keyword argument.
- Floats do **not** support `as_bytes`/`from_bytes` (constraint requires an
  integral type). Verified bit paths:
  - `Float16(1.0).to_bits() == 15360`; `Float16(from_bits=UInt16(0x3c00)) == 1.0`.
  - `Float32(1.0).to_bits() == 1065353216`; `Float32(from_bits=...)` and
    `to_bits()` exist.
  - `Float64(-0.0).to_bits() == 0x8000000000000000`; `Float64` does not expose
    `from_bits` in the same way, but `bitcast[DType.float64, 1](bits)` returned
    the scalar `1.5` for the bit pattern of `1.5` (verified round trip).
  - `Float16(from_bits=UInt16(0x7e00))` produces `nan`.
- `std.memory.bitcast` exists; `to_bits`/`from_bits` plus integer
  endian handling is the verified portable path for floating-point wire bytes.

## 4. Buffer and string primitives

Verified with `List[UInt8]`, `Span[UInt8, _]`, and `Span[mut=True, UInt8, _]`:

- `List[UInt8](capacity=N)` construction, `append`, `len`, `resize(count, value)`,
  `copy()`, indexing, and slicing (`l[1:3]` returned a usable length-2 value).
- `Span(l)` creates a read-only span; `Span[mut=True](l)` creates a mutable
  span; writing through the mutable span updates the owning `List`.
- A `List` copy via `.copy()` is independent: after `var b = a.copy()`,
  appending to `b` does not change `a` (`copy indep: 2 3 1 3`).
- A move transfer (`var d = c^`) transfers ownership (`moved d: 1`).
- Passing `a^` to a by-value constructor that copies inside produced a warning
  (`this value is borrowed here, so the transfer has no effect and can be
  removed`), and the original remained usable. Ownership transfer should follow
  the repository's `var data` constructor pattern where a move is intended.
- `String.as_bytes()` returns an indexable byte view (`String("hi").as_bytes()`
  has length 2; first byte 104).
- There is no `ByteString` type observed; `List[UInt8]` / `Span[UInt8, _]` are
  the byte-buffer convention across PyroMojo libraries.

Verified safety limitation:

```text
before
At: /tmp/mojo_probe_oob.mojo:7:12: Assert Error: index 5 is out of bounds, valid range is 0 to 1
...
mojo: error: execution crashed
EXIT_CODE=1
```

Indexing a `List` / `Span` out of bounds **aborts the process** with an assert
and is not a catchable `Error`. Every public library operation must perform
explicit bounds checks (`offset >= 0`, `offset + size <= len(buffer)`) before
indexing.

Borrowed-span lifetime limitation observed during probing:

- `Span[UInt8, _]` is usable as a function parameter (as in existing libraries)
  and in local variables.
- Declaring a struct field `var buf: Span[UInt8, _]` failed to compile:
  `'Span[UInt8, _]' is not concrete, use '[]' to bind missing parameters`.
  Attempting to import `Origin` from `std.memory` also failed.
- Storing a borrowed span in a struct (with the appropriate origin/lifetime
  parameterization) was **not verified** in Mojo 1.2.0. The proposed
  architecture avoids this by passing `Span[UInt8, _]` into stateless functions
  and by giving the reader an owned byte list (moved in) for cursor use.

## 5. Standard-library functionality inventory

| Area | Verified existing capability | Notes |
|---|---|---|
| Fixed-width integers | `Int8/16/32/64`, `UInt8/16/32/64`, `Int` | `size_of`/`align_of` available at compile time. |
| Floating point | `Float16`, `Float32`, `Float64` | Bit access via `to_bits`/`from_bits`/`bitcast`; no float `as_bytes`. |
| Endianness | `Endian.little`, `Endian.big`, `Endian.native()`, `to_endian`, `from_endian`, `byte_swap` | `from_bytes`/`as_bytes` integral-only, fixed `Array` input. |
| Byte buffers | `List[UInt8]`, `Span[UInt8, _]`, `Span[mut=True, UInt8, _]`, slices, `resize`, `copy` | No built-in bounds-checked cursor or format-aware reader/writer. |
| Strings | `String`, `String.as_bytes()` | No `ByteString` type observed. |
| Memory | `std.memory.bitcast` | Direct unaligned/pointer reinterpretation probes were not performed. |
| Standard library `struct` equivalent | None found in verified probes | No `struct`/format-pack module surfaced in compiler diagnostics or stdlib imports. |

## 6. Functionality requiring composition

The library must build these from the verified primitives:

1. **Endian-aware scalar byte encoding/decoding.** For integers, assemble bytes
   with shifts/masks or `to_endian` + byte extraction; for floats, use
   `to_bits()` to obtain integer bits, apply endian conversion, then split into
   bytes. For decoding, assemble integer bits, reverse endian if needed, then
   `from_bits` / `bitcast`.
2. **Explicit bounds checking.** All offsets, lengths, and read/write extents
   must be checked against buffer lengths before indexing, because OOB aborts
   the process.
3. **Range checking for narrow integer targets.** Because runtime casts wrap,
   format-driven packing must compare against `Int64`/`UInt64` bounds before
   converting to `Int8`/`UInt16`/etc.
4. **Float16/Float32 overflow detection.** Because `Float16(value)` silently
   yields infinity for out-of-range inputs and `Float32(3.5e38)` produced NaN
   bits (probe: `0x7f83a7c6`) while `Float32(1e40)` produced infinity bits,
   compatibility packing must detect finite-to-out-of-range overflow explicitly
   if CPython's `OverflowError` behavior is to be mirrored as a Mojo `Error`.
5. **Format parser and layout planner.** Parsing prefixes, repeat counts,
   whitespace, validation, field list, offsets, size arithmetic with overflow
   guards, and deferred native-alignment policy.
6. **Dynamic value representation for format-driven APIs.** Mojo has no
   heterogeneous list/tuple without a tagged representation; a flat
   `StructValue` (tag + `Int64`/`UInt64`/`Float64`/`Bool` + owned `List[UInt8]`)
   is required for format-driven pack/unpack, analogous to the existing
   `mojo_msgpack` `Value` model.
7. **Mutable-buffer writes.** Writes into a caller-supplied mutable buffer use
   `Span[mut=True, UInt8, _]` with checked offsets; read-only spans are passed
   as `Span[UInt8, _]`.

## 7. Genuinely missing or unverified functionality

### Missing from the verified toolchain surface

- No standard-library, format-string-driven binary packing module.
- No runtime-sized `UInt*.from_bytes`/`as_bytes` for arbitrary `Span` slices.
- No floating-point `as_bytes`/`from_bytes` (must use bit conversion).
- No built-in bounds-checked cursor/reader abstraction or format layout object.
- No Python exception-class parity; Mojo errors are `Error` values.

### Unverified and requiring Phase 2 probes

- Exact `Float16`/`Float32` IEEE rounding parity (nearest-even ties,
  subnormals, overflow threshold) between Mojo conversions and CPython's
  `_PyFloat_Pack2`/`Pack4`; only the boundary values 65519/65520 and a few
  bit patterns were probed. Observed overflow conversion produced NaN bits
  for `Float32(3.5e38)` and infinity for `Float32(1e40)`; overflow handling
  also needs dedicated probes.
- NaN payload preservation through Mojo `to_bits`/`from_bits` and narrowing
  Float64 -> Float16/Float32 conversions.
- Cross-target size/alignment of C `long`, `ssize_t`, and pointers; the host is
  LP64 x86-64 but no cross-target compilation was attempted.
- Storage of borrowed spans in a struct using origin/lifetime parameters.
- Memory allocation failure semantics and peak-memory behavior of `List`
  growth.
- Compile-time format strings (`comptime` parsing) and their interaction with
  code generation; not explored because the Phase 1 scope is a runtime format
  parser plus typed APIs.
- Whether Mojo's generic `Dict` has ownership limitations relevant to a
  compiled-format cache; the design avoids requiring a global cache by exposing
  reusable `StructFormat` objects.
