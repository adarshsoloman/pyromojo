# Mojo 1.2.0 feasibility — verified probes for `mojo_binascii`

Phase 1 probes were executed on 2026-12-29 with the pinned toolchain:
`Mojo 1.2.0 (2016d0cd)` at `.pixi/envs/default/bin/mojo` with
`MODULAR_HOME="$PWD/.pixi/envs/default/share/max"`. Probe sources are under
[`../probes/mojo/`](../probes/mojo/) and are reconnaissance artifacts, not
production code.

### Probe invocation pattern

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run \
  libraries/binascii/probes/mojo/<probe>.mojo
```

All six committed probes compiled and ran successfully (exit code 0) under the
pinned compiler. Earlier temporary probes were used to test imports and
deliberately observe out-of-bounds behavior; those findings are recorded below.

## 1. Probe inventory and verified outputs

| Probe | Verified behavior / recorded output |
|---|---|
| `probe_binary_buffers.mojo` | `List[UInt8]` capacity 256 with all values 0–255; `Span[UInt8,_]` function input; sum 32640; slice `[10:14]` yields four values; `copy()` independent; `Span[mut=True]` mutates backing list (mutated first 255, copy first 0); nibble shifts/masks/`UInt8` reconstruction (0xAB → high 10, low 11, rejoined 171); empty list sum 0. |
| `probe_options.mojo` | Default/positional/keyword arguments work (`add_default(1, y=5)` → 6); `Optional[UInt8]` default `None` and `sep=UInt8(66)` work; plain options struct with default constructor and `with_sep` builder works; copy independence verified (`custom.bytes_per_sep=2`, `copy=-3`). |
| `probe_tables_arithmetic.mojo` | `comptime StaticTuple[UInt8, 8]` runtime indexing works; runtime `List[UInt32]` CRC table builds; CRC-32 table entries and full CRC-32 match CPython (`crc32_123456789: 3421780262`); `crc_hqx` match CPython (`123456789`, init 0 → `12739`; init 0xFFFF → `10673`); empty CRC 0. |
| `probe_checked_sizes.mojo` | `size_of[Int]() == 8`, `UInt64 == 8`, `UInt8 == 1`; checked multiply/add guard patterns raise deterministic `Error` (`size: ...`); negative-size and byte-range errors work; no huge allocation attempted. |
| `probe_string_bytes.mojo` | `String.as_bytes()` length/first byte; valid UTF-8 reconstruction (`"héllo"` byte length 6, codepoint count 5); invalid UTF-8 byte `0xff` is **rejected** by `String(from_utf8=...)` with `Cannot construct a String from invalid UTF-8 data`; arbitrary all-256-byte `List[UInt8]` works without String. |
| `probe_stdlib_base64.mojo` | `std.base64` imports/runs (`b64encode`/`b64decode`/`b16encode`/`b16decode`); `std.bit.byte_swap` and `std.sys.info.size_of` work. Confirms stdlib overlap but different API/semantics. |

## 2. Binary representation decision (verified)

- **Input:** borrowed `Span[UInt8, _]` (read-only). The type guarantees a
  contiguous byte sequence and lets `List[UInt8]` and `String.as_bytes()` be
  passed without copying or Unicode conversion.
- **Output:** owned `List[UInt8]` created with capacity and returned by value.
  Public codecs never alias or mutate the input. Owned lists allow safe
  arbitrary byte values 0–255, including NUL and invalid UTF-8.
- **CRC:** `UInt32` (CRC-32) and `UInt16` (CRC-HQX) outputs/initial states;
  fixed-width arithmetic was verified on the reference vectors in
  `probe_tables_arithmetic.mojo`.
- **Why not `String`:** Mojo `String` is validated UTF-8 text (invalid byte
  `0xff` is rejected by `String(from_utf8=...)`). Binary encoded/decoded data
  cannot be represented as `String`; only caller-supplied valid text may use
  `String.as_bytes()`. Unicode classification/case APIs are not needed.
- **Why not `DType.uint8` tensors:** `List[UInt8]`/`Span[UInt8,_]` are the
  existing repository convention for byte codecs, need no tensor runtime/
  layout assumptions, and support the simple append/index/slice operations
  verified above.
- **Why not Python `bytes`/`bytearray`/buffer protocol:** no Python runtime or
  FFI is used; `Span` is the native contiguous-view abstraction. Non-contiguous
  memoryview rejection and Python `str` coercion are therefore outside the
  typed Mojo API (documented in [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md)).

## 3. Options and calling conventions (verified)

Mojo 1.2.0 supports:

- Default-valued arguments (`def add_default(x: Int, y: Int = 2)`).
- Keyword arguments at call sites (`add_default(1, y=5)`).
- `Optional[UInt8]` with `None` default, truthiness check, and `.value()`.
- Plain options structs with default constructor and static builders; copied
  structs are independent (value semantics).

This makes direct CPython-style default parameters viable for v0.1.0:

```mojo
def b2a_uu(data: Span[UInt8, _], backtick: Bool = False) raises -> List[UInt8]
def b2a_base64(data: Span[UInt8, _], newline: Bool = True) raises -> List[UInt8]
def a2b_base64(data: Span[UInt8, _], strict_mode: Bool = False) raises -> List[UInt8]
def a2b_qp(data: Span[UInt8, _], header: Bool = False) raises -> List[UInt8]
def b2a_qp(data: Span[UInt8, _], quotetabs: Bool = False, istext: Bool = True,
           header: Bool = False) raises -> List[UInt8]
def b2a_hex(data: Span[UInt8, _], sep: Optional[UInt8] = None,
            bytes_per_sep: Int = 1) raises -> List[UInt8]
```

The base64 library convention uses options structs when a non-scalar option
(such as `altchars` span) needs presence tracking; `binascii` options are
scalars, so direct parameters mirror CPython names and remain simple. Phase 2
may still add a small options struct if the compiler exposes an issue, but no
such issue was found in probes.

## 4. Tables and arithmetic (verified)

- `comptime StaticTuple[UInt8, 8]` with runtime `Int` index works; a 256-entry
  `StaticTuple` is a viable compile-time alphabet table if desired.
- Runtime-built `List[UInt32]` tables work; CRC-32 and CRC-HQX algorithms in
  `probe_tables_arithmetic.mojo` produced exact CPython vectors:
  - CRC-32(`b"123456789"`) = `3421780262` (`0xCBF43926`)
  - CRC-HQX(`b"123456789"`, 0) = `12739` (`0x31C3`)
  - CRC-HQX(`b"123456789"`, 0xFFFF) = `10673` (`0x29B1`)
- Unsigned bitwise operations, shifts, casts, and masks on `UInt8`/`UInt16`/
  `UInt32` work in the probe. Phase 2 should still make every narrowing
  conversion explicit and verify overflow/wrap behavior at boundary inputs
  (e.g., CRC-HQX `crc << 1` with high bit set) rather than relying on implicit
  assumptions.
- `Int` is 8 bytes in this build; checked size arithmetic uses `Int` guards
  before multiplication/addition and raises `Error("size: ...")`; no full
  allocation is required to test the guard.

## 5. Bounds and safety findings

- List indexing is checked by the runtime, and an out-of-bounds index aborts
  execution. A temporary probe (`probe_tables.mojo`) indexed a 16-entry
  `List[UInt32]` at index `158`; the runtime printed
  `Assert Error: index 158 is out of bounds, valid range is 0 to 15` and
  exited with `execution crashed`. Therefore production loops must derive
  every index from validated lengths or explicit range checks; no public path
  may rely on unchecked indexing.
- `List` slicing (`buffer[10:14]`) returned a usable list of four values;
  `.copy()` produced an independent list as verified by mutation.
- No unsafe pointers, recursion, or FFI are required for any planned codec.

## 6. Stdlib and ecosystem surface (verified live)

- `from std.base64 import b64encode, b64decode, b16encode, b16decode` imports
  and runs: `b64encode(b"foo") == "Zm9v"`, `b64decode(...)` → length 3 first
  102; `b16encode("AbC") == "416243"`; `b16decode("414243")` → length 3 first
  65. This stdlib is String/StringSlice-oriented and has different decode
  whitespace/padding rules (see [`ECOSYSTEM_AUDIT.md`](ECOSYSTEM_AUDIT.md)); it
  is not a dependency and is not used for binascii compatibility.
- `std.bit.byte_swap`, `std.sys.info.size_of`, `std.memory.bitcast` imports
  are available; `std.memory.bitcast` requires a `DType`-generic SIMD signature
  (a direct `bitcast[UInt32](Float32(0.0))` probe failed to compile), which is
  irrelevant to byte codecs.
- Compile diagnostics verified:
  - `from std.hash import crc32` → `package 'hash' does not contain 'crc32'`
  - `from std.hash import crc_hqx` → `package 'hash' does not contain
    'crc_hqx'`
  - `from std.hex import hexlify` → `unable to locate module 'hex'`
  - `import std.hash` alone compiles, so `std.hash` exists but has no
    CRC-32/CRC-HQX API under those names.
- No Mojo stdlib or local PyroMojo helper provides the planned `binascii`
  surface; see [`ECOSYSTEM_AUDIT.md`](ECOSYSTEM_AUDIT.md).

## 7. Feasibility verdict

All planned v0.1.0 functions are feasible with native Mojo 1.2.0 using only
`List[UInt8]`, `Span[UInt8, _]`, scalar unsigned arithmetic, compile-time
tables, checked size arithmetic, and `Error`/`raises`. No blocker was found.
The remaining work is exact behavioral replication (especially QP/Base64/UU
quirks), which is an implementation/testing task for Phase 2/3, not a language
feasibility issue.
