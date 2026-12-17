# Struct implementation notes

Status: **Phase 6 release candidate prepared — publication pending explicit approval.**
This document records what is implemented, how it is built, and the decisions and
evidence behind the implementation.

## 1. Scope implemented

The package `mojo_struct` under `libraries/struct/mojo/mojo_struct/` provides:

- **Typed layer:** `BinaryWriter`, `BinaryReader`, and stateless
  `read_*_at` / `write_*_at` functions (including byte helpers) over
  `List[UInt8]` and `Span`.
- **Format layer:** `StructValue`, `FieldSpec`, `StructFormat`, `calcsize`,
  `pack`, `unpack`, `pack_into`, `unpack_from`, and eager `iter_unpack`.
- **Supported modes:** explicit standard prefixes `=`, `<`, `>`, `!`; standard
  sizes and no alignment.
- **Supported format codes:** `x c b B ? h H i I l L q Q e f d s p`.

Deferred/unsupported in v0.1.0: native `@` layout/alignment, unprefixed native
formats, native-sized `l`/`L`, `n`/`N`/`P`, raw-byte format strings, CPython's
narrow negative-offset rule, Python buffer-protocol/memoryview integration,
Python runtime or FFI dependencies, Python exception-class/message parity,
lazy Python generators, `Struct` identity/cache semantics, global parse cache,
and compile-time format parsing.

## 2. Module map

| Module | Responsibilities |
|---|---|
| `codec.mojo` | Checked buffer-range helper, integer endian bit conversion, binary16/binary32 conversion and overflow checks, float bit widening, append/write/read bit helpers. |
| `writer.mojo` | `BinaryWriter` (owns `List[UInt8]`, explicit `Endian`) and public `write_*_at` helpers on `Span[mut=True, UInt8, _]`, plus internal `write_zeros_at`. |
| `reader.mojo` | `BinaryReader` (owns moved-in `List[UInt8]`, cursor, `Endian`) and public `read_*_at` helpers on `Span[UInt8, _]`. |
| `value.mojo` | `SV_*` tags and `StructValue` with explicit deep copy/move/deinit and checked accessors. |
| `format.mojo` | Parser, `FieldSpec`, `StructFormat`, validation/packing/unpacking helpers, and module functions. |
| `__init__.mojo` | Public re-exports only (no internal helper leakage). |

`BinaryWriter` exposes public `data` and `endian` fields. `BinaryReader` exposes
public `data`, `position`, and `endian` fields. `StructFormat` exposes methods
`format()`, `size()`, `fields()` (returning an independent copy), and the
pack/unpack operations. Its implementation fields (`original_format`,
`byte_order`, `parsed_fields`, `total_size`) are accessible in Mojo 1.2 and
treated as read-only; mutating them can violate parser invariants (Phase 4).

## 3. Scalar codec and safety

- All byte assembly/disassembly is done from integer bits using explicit
  endian shifts; `Endian` is a runtime value (`endian == Endian.little`).
  No pointer reinterpretation or unaligned memory casts are used.
- Floating-point values are converted through bits: `Float16.to_bits()`,
  `Float32.to_bits()`, `Float64.to_bits()`, typed `from_bits` constructors, and
  `bitcast[DType.float64, 1]` for binary64 decoding. The `to_bits()` results
  are `Scalar` values in Mojo 1.2.0 and are explicitly converted to `UInt16` /
  `UInt32` / `UInt64` where needed.
- Every buffer access is preceded by `check_buffer_range`, which validates
  `offset >= 0`, non-negative width, and `offset + width <= len(buffer)` using
  subtraction-safe arithmetic. This is mandatory because out-of-bounds
  `List`/`Span` indexing aborts the process in Mojo 1.2.0.
- `BinaryReader` read methods call the checked `read_*_at` function first and
  update `position` only after success, so failed reads leave the cursor
  unchanged. `seek` accepts `0..len(data)` and raises `offset:` otherwise.
  `remaining()` relies on that invariant and cannot underflow.
- Stateless `read_*_at` / `write_*_at` validate the full target range before
  reading or mutating. `write_bytes_at` rejects aliasing only via Mojo's
  normal borrow rules; tests use distinct spans.

### Error categories

All raised errors use one of the deterministic category prefixes:

- `format:` — bad format character, deferred native mode/code, repeat-count
  syntax, malformed item.
- `value:` — wrong value count/kind, integer range failure, invalid `c` length,
  float binary16/binary32 overflow, negative capacity/padding count.
- `buffer:` — buffer extent too short/invalid, negative length count, eager
  `iter_unpack` length-zero or non-multiple conditions.
- `offset:` — negative explicit offsets for format operations (and negative
  start offsets in `check_buffer_range`) and invalid `BinaryReader.seek`
  positions. Out-of-range `unpack_from`/`pack_into` extents are reported as
  `buffer:`.
- `size:` — repeat count/digit overflow, total struct size overflow, value-count
  overflow, allocation-limit overflow, writer length overflow.

Message text is intentionally native and not Python exception/message parity.

## 4. Ownership model

- `BinaryWriter` owns one `List[UInt8]` and appends in place; no borrowed span
  escapes.
- `BinaryReader` takes a moved-in `List[UInt8]` using the repository pattern
  `def __init__(out self, var data: List[UInt8], ...): self.data = data^`.
  Callers retaining the source pass `.copy()` or use `read_*_at`.
- Borrowed `Span` values are never stored in a struct. Mojo 1.2.0 rejects
  `var buf: Span[UInt8, _]` as a non-concrete field; reader ownership avoids
  lifetime parameterization.
- `StructValue` implements `__copyinit__` (deep-copies `bytes_value`),
  `__moveinit__` (moves `bytes_value`), and `__deinit__`. `from_bytes` copies
  from a span. `as_bytes()` returns a copy. This gives independent bytes after
  copies and transfers.
- `StructFormat` implements `Copyable`, `Movable`, and `Deinitable`; copying
  deep-copies `parsed_fields`. `fields()` returns another independent copy.
  Moves transfer the original `String` and field list.
- No callbacks/closures exist in this library, so there is no callback-lifetime
  state.

## 5. Float conversion decisions and evidence

`e` (binary16) is included because targeted verification established parity
with CPython 3.12.3 at the tested boundaries:

- `float64_to_f16_bits` checks finite values against the half overflow boundary
  (`|value| >= 65520.0` raises `value: ... e format`), converts via Mojo
  `Float16`, and also rejects a finite conversion that yields an all-ones
  exponent. 65519.0 and 65519.99609375 produce `0x7bff`; 65520.0 raises.
- `float64_to_f32_bits` similarly checks finite values against the binary32
  round-to-nearest overflow threshold
  (`|value| >= 3.4028235677973366e38` raises `value: ... f format`) and rejects
  a finite conversion with an all-ones exponent. This is necessary because
  Mojo 1.2.0 narrowing of out-of-range values is not uniformly infinity (e.g.
  `Float32(3.5e38)` produced NaN bits `0x7f83a7c6` in Phase 1 probing).
- Infinities and NaNs bypass the finite overflow check and use Mojo's
  conversion (`Float16`/`Float32`); positive infinity and canonical NaN bits
  match CPython's observed outputs (`7c00`, `7e00`, `7f800000`, `7fc00000`).
- **Targeted Phase 2 probe:** 426 representative Float64 values (explicit
  boundaries, specials, 400 random bit patterns, and near-threshold deltas)
  compared `float64_to_f16_bits` / `float64_to_f32_bits` against
  `/usr/bin/python3.12` `struct.pack(">e"/">f")`: **0 mismatches** (including
  matching overflow-error acceptance/raising).
- **Unpack probe:** all 65,536 binary16 bit patterns widened to Float64 through
  `Float16(from_bits=...) -> Float64(...)` matched CPython `struct.unpack(">e")`
  widened to double on every non-NaN pattern; NaN payload bits differ because
  CPython canonicalizes half-NaN conversion to `0x7ff8000000000000` while
  Mojo preserves payload bits. NaN payload preservation is therefore not
  claimed; the differential harness compares NaN-ness and sign, plus canonical
  pack bytes.
- Binary64 `pack`/`unpack` writes/reads bits directly; NaN payload comparison
  remains subject to the same documented caveat.

These Phase 2 targeted probes were complemented by the Phase 3 differential
campaign (45 golden float cases and 1,000 seeded randomized float cases).

## 6. Format parser and layout

- The parser requires explicit standard prefixes `=`, `<`, `>`, `!` for every
  non-whitespace-only format. Empty and whitespace-only formats are valid size
  0 layouts. Any non-empty unprefixed format or first-byte `@` raises
  `format: native '@' alignment is deferred; use <, >, =, or !`; unprefixed
  native formats are never silently treated as standard.
- Characters `n`, `N`, `P` produce a `format:` deferred error; unknown or
  non-ASCII characters produce `format: bad char ... at index ...`.
- Whitespace (ASCII space, tab, newline, vertical tab, form feed, carriage
  return) is skipped between items, including after the prefix. Digits are
  parsed as a repeat count with checked 64-bit accumulation; a count at end of
  input raises `format: repeat count given without format specifier`; a count
  followed by whitespace raises `format: bad char ...` (matching CPython's
  observed behavior for formats such as `">2 i"`). Leading zeros are accepted.
- Standard sizes: `b/B/?/c/x` 1, `h/H/e` 2, `i/I/l/L/f` 4, `q/Q/d` 8;
  `s`/`p` use the count as byte length (default 1); `c` repeats one-byte values;
  `x` allocates pad bytes; all other counted fields repeat their values.
- `FieldSpec` records `symbol`, internal `kind`, `count`, `offset`, `size`, and
  `alignment`. Because native alignment is deferred, `alignment` is always 1 in
  standard modes. No padding is inserted (`<llh0l` = 10, etc.).
- Size arithmetic checks `count * width` and cumulative totals against the
  signed 64-bit limit (`size: total struct size too long`). `calcsize` can
  return large valid sizes (e.g. 100000000000 for `>100000000000s`) without
  allocating output.
- **Allocation guard:** `StructFormat.pack` rejects output sizes above
  `MAX_PACK_BYTES = 1073741824` (1 GiB) with `size: ... allocation limit ...`
  before allocating. This is a native DoS protection requested by the Phase 2
  scope and is not CPython behavior; `calcsize` and `pack_into` are unaffected
  (the latter writes to a caller-owned buffer after validation).

## 7. Pack/unpack semantics

- `_validate_values` checks expected value count, value kinds, signed/unsigned
  integer ranges, `c` one-byte length, and binary16/binary32 overflow before
  any packing. `pack_into` additionally validates offset and full destination
  extent before writing, so validation failures do not partially mutate the
  destination.
- Signed/unsigned integer fields require the matching `StructValue` tag
  (`SV_INT` for `b/h/i/l/q`, `SV_UINT` for `B/H/I/L/Q`); wrong tags raise
  `value:`. Range bounds match standard widths (notably standard `l`/`L` are
  signed/unsigned 32-bit).
- Integer and float bytes are written/read through shared codec helpers in
  requested endianness; signed values are encoded from two's-complement bits
  and sign-extended on unpack.
- `s`: pack copies `min(len, count)` bytes and zero-pads to count; unpack returns
  all count bytes.
- `p`: for count > 0, the length byte is
  `min(len(bytes), min(255, count - 1))`; content is copied for
  `min(len(bytes), count - 1)` bytes, remaining bytes are zero. For count 0,
  `pack` and `pack_into` write nothing while still consuming one bytes value;
  `unpack`/`unpack_from` return one empty bytes value (deviation from CPython's
  `SystemError`). CPython's `pack_into` for `0p` instead writes a stray `0xff`
  length byte at the offset despite size 0; native does not. For count > 0,
  unpack returns bytes at offset+1 with length clamped to
  `min(length_byte, count - 1)`.
- `c`: each repetition consumes/returns a one-byte bytes value; pack rejects
  other lengths.
- `?`: pack writes 0/1; unpack interprets any nonzero byte as `True`.
- `x`: pack/`pack_into` zero the pad region (including overwriting nonzero
  destination bytes); unpack skips padding and returns no value.
- `pack` allocates one output list of `total_size`; `unpack` validates exact
  buffer length; `unpack_from` validates non-negative offset and extent and
  allows extra trailing bytes; `iter_unpack` is an eager
  `List[List[StructValue]]`, errors on zero-size structs, and requires a length
  multiple of the struct size.
- Module-level functions parse the format on each call; `StructFormat` exists
  to amortize parsing and owns its parsed field list.

## 8. Compiler and ownership evidence

Phase 1 and Phase 2 probing established the following Mojo 1.2.0 constraints
that shaped the implementation:

- Struct fields cannot hold `Span[UInt8, _]` directly (`'Span[UInt8, _]' is not
  concrete`), so borrowed spans are function parameters and the cursor reader
  owns its byte list.
- Out-of-bounds `List`/`Span` indexing aborts the process with an assert
  (`EXIT_CODE=1`); all library accesses are guarded.
- Runtime narrowing integer casts wrap/truncate; format validation compares
  ranges before conversion.
- Mojo `Float64`/`Float32`/`Float16` narrowing does not raise on overflow and
  produced infinity or NaN bit patterns depending on value; explicit finite
  checks and all-ones-exponent checks are used.
- `to_bits()` returns a `Scalar[...]` type in this toolchain and must be
  explicitly cast to `UInt16`/`UInt32`/`UInt64`.
- `len(String)` is rejected (UTF-8 ambiguity); format parsing uses
  `format.as_bytes()` and its byte length.
- `List` values are not implicitly copyable; `.copy()` and `^` moves are
  explicit. `Span` mutable bindings must be bound to a local before passing to a
  mutable-parameter helper.
- A Mojo 1.2.0 toolchain quirk was observed while probing: directly compiling a
  source file as a main module containing explicit `__copyinit__`/`__moveinit__`
  methods with `out self` produced `'None' has no attributes` at `self` field
  assignments, while importing the same definitions from a module/package
  compiles and works. Existing repository lifecycle types exhibit the same
  behavior when compiled standalone. Tests import through `mojo_struct`, which
  avoids the issue; this quirk is recorded for maintainers and is not worked
  around with unsafe code.

## 9. Build and test commands

Native tests were built and executed with the pinned Mojo 1.2.0 binary:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build libraries/struct/tests/mojo/test_codec.mojo \
  -I libraries/struct/mojo -I libraries/struct/tests/mojo -o /tmp/struct_test_codec
/tmp/struct_test_codec
```

Python compatibility and differential commands (Phase 3):

```bash
# Golden drift check against exact CPython 3.12.3
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py --check

# Differential suite (36 pytest tests)
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python -m pytest -q libraries/struct/tests/python_compat

# Combined library validation (vector drift + pytest + 28 native tests)
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py struct
```

The Phase 3 campaign validated the original 208 golden cases, 4,000 seeded
randomized cases, explicit API/format coverage, and error-contract tests against
the exact `/usr/bin/python3.12` oracle. It found and fixed one native defect:
Pascal pack content was clamped to 255 bytes when the length byte clamped;
content must use `min(len(value), count - 1)` while only the length byte clamps
to 255. `tests/mojo/test_format.mojo` and golden case `p pack count 300 content
clamp` cover the regression.

Phase 4 added five golden cases (213 total) covering negative signed values for
unsigned formats and the expanded `0p` deviation, a native regression test for
zero-length Pascal `pack_into`/`unpack_from` (28 native tests total), and three
harness tests (36 pytest tests total). The golden corpus stores only the
`struct.py` module filename rather than a host-specific absolute path so drift
checks remain reproducible across hosts with the same exact CPython 3.12.3.
Compatibility details and deviations are in
[`docs/compatibility-matrix.md`](docs/compatibility-matrix.md); the Phase 4
review is in [`docs/PHASE4_REVIEW.md`](docs/PHASE4_REVIEW.md). Phase 5 added
the reproducible benchmark suite under `benchmarks/` (137 validated workloads,
see [`benchmarks/README.md`](benchmarks/README.md) and
[`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md)); Phase 6
prepared the v0.1.0 release candidate documentation, changelog, release notes,
and checklist without native implementation changes.

Pixi CLI was unavailable in this environment, so no `pixi.lock`, Pixi solve,
install, or Pixi task execution was validated or fabricated.

## 10. Phase 3/4 validation outcome and remaining risks

- Phase 3 completed differential validation of all public APIs, format/value
  combinations, error categories, offsets, randomized cases, and golden vectors.
  Results are in [`docs/PHASE3_REPORT.md`](docs/PHASE3_REPORT.md).
- NaN payload behavior differs on binary16 widening (see §5); differential tests
  compare NaN-ness/sign and canonical pack bytes rather than arbitrary payload
  equality.
- `pack` allocation guard (1 GiB) and zero-length Pascal (`0p` `unpack`/
  `unpack_from`/`pack_into`) clean behavior are intentional deviations encoded
  explicitly in golden and error-contract tests.
- Error messages are category-stable but not Python message/class parity; tests
  check categories/behavior rather than exact Python exception text.
- Binary16/binary32 conversion matched CPython across the targeted probe,
  golden cases, and 1,000 seeded randomized float cases (excluding documented
  NaN payload preservation).
- Extra native behavior beyond Python (for example `write_zeros_at` internal
  helper, `StructFormat.fields()` metadata, explicit typed APIs) is not part of
  the Python compatibility claim; the Python-compatible surface is tested and
  deviations are documented in [`docs/compatibility-matrix.md`](docs/compatibility-matrix.md).
- Phase 4 reviewed all implementation modules, ownership/lifecycle behavior,
  bounds/overflow arithmetic, parser/string/float semantics, public API, and
  the differential harness. No new native implementation defects were found.
  One new compatibility nuance (`0p` `unpack_from`/`pack_into`) was documented
  and tested; harness input masking was hardened. Details are in
  [`docs/PHASE4_REVIEW.md`](docs/PHASE4_REVIEW.md).
- `StructFormat` exposes mutable implementation fields because Mojo 1.2 fields
  are publicly accessible; callers must use `format()`, `size()`, and
  `fields()` and treat exposed state as read-only. Direct mutation is
  unsupported and can break parser invariants. This is recorded as a Phase 4
  API-hardening finding rather than changed with a breaking rename.
- Native benchmarks (Phase 5) are complete: 137 deterministic workloads, all
  validated against CPython 3.12.3 before timing, with raw results in
  [`benchmarks/results/baseline.json`](benchmarks/results/baseline.json). Phase 6
  release-candidate documentation is prepared in [`CHANGELOG.md`](CHANGELOG.md),
  [`docs/RELEASE_NOTES_v0.1.0.md`](docs/RELEASE_NOTES_v0.1.0.md), and
  [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md); publication and tagging await
  explicit approval.
