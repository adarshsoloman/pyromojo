# Proposed architecture

**Implementation status:** the native package, native tests, differential
harness, golden vectors, benchmark suite, and release-candidate documentation
are implemented through Phase 6. The layout below matches the implementation
with the refinements recorded in [§10](#10-phase-2-implementation-status).
Phase 5 benchmarks are complete (137 validated workloads); Phase 6 release
candidate documentation is prepared but publication is pending approval.
`pixi.lock` is absent because the Pixi CLI was unavailable and no lockfile was
fabricated.

## 1. Proposed directory layout

```text
libraries/struct/
├── README.md                  # status + documentation index (Phase 1)
├── docs/                      # Phase 1 audit/blueprint documents
├── mojo/
│   └── mojo_struct/           # native library package (Phase 2)
│       ├── __init__.mojo      # public exports only
│       ├── codec.mojo         # scalar endian/bit conversion helpers
│       ├── writer.mojo        # BinaryWriter + write_*_at
│       ├── reader.mojo        # BinaryReader + read_*_at
│       ├── value.mojo         # StructValue tagged model
│       └── format.mojo        # StructFormat, FieldSpec, parser, module functions
├── tests/
│   ├── mojo/                  # native unit/invariant tests
│   ├── python_compat/         # CPython 3.12.3 differential harness + CLI
│   └── vectors/               # deterministic golden vector generator/JSON
├── benchmarks/
│   ├── README.md
│   ├── mojo/
│   ├── python/
│   ├── scripts/
│   └── results/
├── pixi.toml                  # isolated workspace (0.1.0)
├── CHANGELOG.md               # release changelog
├── RELEASE_CHECKLIST.md       # release candidate checklist + tag metadata
├── docs/RELEASE_NOTES_v0.1.0.md
└── (pixi.lock only after real resolution; absent here because Pixi was unavailable)
```

No additional module is proposed beyond those listed. If implementation
experience shows that `writer.mojo`/`reader.mojo` or `value.mojo`/`format.mojo`
are clearer merged, that is a Phase 2 refinement, not a Phase 1 commitment.
The package name is `mojo_struct` because `struct` is a Mojo keyword and
because it matches the `mojo_<library>` convention.

The Python compatibility CLI lives under `tests/python_compat/` (setter/CLI
pattern used by existing libraries) and is not part of the public package API.
The package must not import test or benchmark code.

## 2. Component responsibilities

| Component | Responsibility | Must not do |
|---|---|---|
| `codec.mojo` | Encode/decode fixed-width integers and floats to/from bytes for an explicit `Endian`; checked buffer-range helper; binary16/binary32 conversion with CPython-compatible overflow checks; float bit widening; checked arithmetic helpers. | Own caller buffers or know about format strings. |
| `writer.mojo` | `BinaryWriter` (owned `List[UInt8]` + `Endian` cursorless append writer) and `write_*_at` functions operating on `Span[mut=True, UInt8, _]`, including internal `write_zeros_at`. | Allocate per scalar, rely on unchecked indexing, or store borrowed spans. |
| `reader.mojo` | `BinaryReader` (owns moved-in `List[UInt8]`, cursor position, endian) and `read_*_at` functions on borrowed `Span[UInt8, _]`. | Return spans into reader-owned memory or mutate position on failure. |
| `value.mojo` | `StructValue` flat tagged model, kind constants, constructors/accessors, explicit `__copyinit__`, `__moveinit__`, `__deinit__`. | Interpret formats or perform I/O. |
| `format.mojo` | Format parser, `FieldSpec`, `StructFormat` layout/reuse, `pack`/`unpack`/`pack_into`/`unpack_from`/`iter_unpack`, `calcsize`, validation-before-mutation, and the 1 GiB pack allocation guard. | Expose parser internals or duplicate scalar endian logic. |
| `__init__.mojo` | Export only the documented public API (types and functions). | Leak internal helper functions or `FieldKind` internals beyond documented constants if not intended. |

## 3. Data flow

### 3.1 Typed write

```text
caller --value--> BinaryWriter.write_u32
                       |
                       v
                 codec: encode integer bits in self.endian
                       |
                       v
                 append 4 bytes to owned List[UInt8]
```

`write_*_at` follows the same codec path but writes into a caller-provided
`Span[mut=True, UInt8, _]` after validating the offset.

### 3.2 Typed read

```text
caller --Span[UInt8,_]--> read_u32_at(buffer, offset, endian)
                              |
                              v
                       bounds check: offset >= 0 and offset+4 <= len
                              |
                       codec: assemble bits in requested endian
                              |
                              v
                            UInt32
```

`BinaryReader.read_*` performs the same bounds check against its owned buffer
at `self.position`, then advances `self.position` only after a successful
decode.

### 3.3 Format compile

```text
format: String
   |
   v
parser: require explicit prefix = < > !; scan whitespace/count/char
   |
   +--> FieldSpec list: symbol, kind, count, offset, size, alignment
   +--> total size (checked, <= Int64 max)
   |
   v
StructFormat { format, endian, fields, size }
```

### 3.4 Format pack/unpack

```text
pack:   values: Span[StructValue] -> validate count/kind/range
                                  -> write each field through codec
                                  -> output List[UInt8] or caller buffer

unpack: buffer: Span[UInt8]       -> validate buffer extent
                                  -> decode each field through codec
                                  -> List[StructValue]
```

Both directions use the same `FieldSpec` offsets and codec functions as the
typed API; there is one source of truth for endian and float bit handling.

## 4. Buffer abstraction and memory safety

- **Owned bytes:** `List[UInt8]` (verified `append`, `resize`, `copy`, length,
  slicing).
- **Borrowed read bytes:** `Span[UInt8, _]` (verified as function parameter and
  local; not storable as a non-concrete struct field).
- **Borrowed write bytes:** `Span[mut=True, UInt8, _]` (verified writes reflect
  into the owning `List`).
- **No custom buffer type** in v0.1.0; wrapping a buffer would add abstraction
  without adding capability.
- **Mandatory explicit bounds checks.** Out-of-bounds `List`/`Span` indexing
  aborts the process in Mojo 1.2.0 (verified probe). Every read/write path must
  validate:
  - `offset >= 0`
  - `width >= 0`
  - `offset + width <= len(buffer)` with overflow-safe arithmetic
  before any indexing operation.
- **No pointer or `unsafe_get` use in the v0.1.0 design** unless a later
  implementation phase can justify it with tests; checked indexing on `Span`
  and `List` is sufficient.
- **Endian conversion** uses verified integer primitives (`to_endian` /
  `from_endian` / shifts and masks); float bytes go through `to_bits` /
  `from_bits` / `bitcast`, never through floating-point text.

## 5. Ownership model

### Lists

- `List` copies must be explicit (`.copy()`) for independent ownership;
  transfers use `^` (`var d = c^` verified in probes).
- Struct fields owning `List` follow the existing repository pattern:
  `def __init__(out self, var data: List[UInt8]): self.data = data^` as used by
  `mojo_msgpack.IntegerDecoder`. Passing a borrowed variable into a value
  parameter may emit a borrow warning and copy semantics; Phase 2 must use the
  declared ownership pattern consistently.
- `BinaryReader` moves its input `List[UInt8]` into the struct; callers that
  must keep the original use `.copy()` or use `read_*_at` on a `Span`.
- `BinaryWriter` owns its output `List[UInt8]`; callers can inspect the public
  `data` field or copy it. No borrowed span points into writer storage.
- `StructValue` owns its `bytes_value: List[UInt8]`; `__copyinit__` deep-copies
  it and `__moveinit__` transfers it with `^`, mirroring `mojo_msgpack.Value`.
  `__deinit__` only needs to satisfy the compiler; fields destroy themselves.
- `StructFormat` owns its parsed `List[FieldSpec]`; copying a format deep-copies
  the field list. Users are encouraged to construct once and reuse by
  reference/span where applicable.
- `FieldSpec` contains only scalars (`UInt8`/`Int`) and is an
  `ImplicitlyCopyable` value record.
- No callback storage or closure state exists in this library, so there is no
  callback lifetime problem.

### Borrowed spans

Storing a borrowed `Span` in a struct was not verified in Mojo 1.2.0:

```text
error: 'Span[UInt8, _]' is not concrete, use '[]' to bind missing parameters
```

The architecture avoids that uncertainty entirely:

- functions receive `Span[UInt8, _]` / `Span[mut=True, UInt8, _]` as arguments;
- cursor state lives in `BinaryReader`, which owns its byte list;
- zero-copy reads use stateless `read_*_at` functions;
- no span ever escapes a function or struct.

A borrowed-span `BinaryReader` can be explored in Tier 3 only after origin /
lifetime parameterization is verified.

### Temporary allocations and destruction

- Per-scalar typed operations allocate nothing.
- `BinaryWriter` grows one list amortized; no temporary per-scalar lists.
- `pack` allocates one output list of the exact struct size (or writes into the
  caller's buffer with `pack_into`, allocating nothing for the output).
- `unpack` allocates one `StructValue` per non-padding value and one bytes list
  per `c`/`s`/`p` value; `iter_unpack` allocates one nested list per record.
- No manual memory management; `List` deinitializers run with their owning
  structs, and no unsafe pointer ownership is used.

## 6. Error and validation strategy

- Public fallible functions are `raises` and use Mojo `Error` with the
  category-prefixed messages defined in `api-scope.md`.
- **Validate before mutate.**
  - `BinaryReader`: failed read leaves `position` unchanged.
  - `pack_into`: validate value count, every value's kind/range, and buffer
    extent before writing the first byte, so a failed call does not leave a
    partially rewritten caller buffer. The implementation uses this two-pass
    validate-then-write order, and the tests assert no partial writes.
  - `unpack`/`unpack_from`: validate extent before decoding so no partial
    `StructValue` allocations escape on failure (local allocations are
    destroyed by normal scope exit).
- **Checked arithmetic:** `count * item_size`, `offset + width`, and total size
  use checked helpers; total size overflow raises `Error("size: total struct
  size too long")`. Repeat count parsing guards integer overflow while
  accumulating digits.
- **Range checks:** format-driven pack validates signed/unsigned ranges before
  narrowing casts because Mojo runtime casts truncate/wrap (verified). Typed
  API width is enforced by parameter types.
- **Float overflow:** explicit detection for half/single precision if CPython
  compatibility is required; Mojo narrowing is not trustworthy for overflow
  (verified: `Float16(65520.0)` produced infinity, `Float32(3.5e38)` produced
  NaN bits `0x7f83a7c6`, `Float32(1e40)` produced infinity).
- **No Python exception parity:** document categories; do not claim
  `struct.error`/`TypeError`/`OverflowError` identity.
- **DoS guards:** bounds and size arithmetic are checked; huge counts cannot
  overflow into small allocations silently. `calcsize` may legitimately return
  a very large `Int` (matching CPython's accepted large sizes); pack/unpack
  then attempt allocation/checking only as requested, with tests for overflow
  and malformed inputs.

## 7. Format parser architecture

The parser is a small single-pass scanner over ASCII bytes of a `String`:

1. **Prefix handling**
   - Empty or whitespace-only format -> size 0, no fields (valid).
   - First byte `=`, `<`, `>`, `!` selects standard mode and endian.
   - First byte `@`: raise `Error("format: native '@' alignment is deferred; use <, >, =, or !")`.
   - Any other first byte (including whitespace followed by an item, or an item
     directly) on a non-whitespace-only format: raise the same deferred-native
     error (because CPython would interpret it as native `@`). This rejects
     unprefixed formats explicitly instead of silently assuming standard
     layout.
2. **Item loop**
   - Skip whitespace characters.
   - Read an optional decimal repeat count with checked overflow. A count at
     end of input raises `format: repeat count given without format specifier`.
     A count followed immediately by whitespace raises `format: bad char in
     struct format at index ...` (matching CPython's `">2 i"` rejection).
   - Require a supported format character. `n`, `N`, `P` get dedicated deferred
     errors; an item-position `@` or unknown/non-ASCII characters get
     `format: bad char ...`.
   - Compute field size from standard size rules:
     - `s`/`p`: `count` bytes, one bytes value; default count 1.
     - `c`: 1 byte per repetition, `count` one-byte values.
     - `x`: 0 stored data per repetition in value terms, `count` pad bytes.
     - Fixed-width types: `count * width` bytes, `count` values.
   - Offset is the running total (no alignment in standard modes). Append a
     `FieldSpec` (including `alignment` for future native support).
   - Accumulate total size with checked arithmetic; raise
     `Error("size: total struct size too long")` on overflow.
3. **Post-parse**
   - Require `count` values to be compatible with the declared format; no
     trailing junk.
   - Store `format`, endian, fields, and size in `StructFormat`.

Native `@` alignment is deliberately absent from the parser in v0.1.0. Adding
it later requires only a mode flag and a host-derived alignment table
(`size_of`/`align_of` verified for scalar types), plus a cross-target policy
for native `l`/`L`/`n`/`N`/`P`. Keeping the parser structured around
`FieldSpec` avoids rewriting the rest of the library when that lands.

## 8. Dependency and boundary policy

- **Runtime dependencies:** Mojo standard library only. No Python, CPython
  FFI, subprocess calls, or other PyroMojo libraries in `mojo_struct`.
- **Python usage:** tests, vector generation, the differential oracle, and
  benchmarks only; the oracle is `/usr/bin/python3.12` (exact 3.12.3).
- **Test transport:** a framed, length-prefixed CLI under `tests/python_compat/`
  (in the style of existing libraries) carries requests/responses between the
  independent Python oracle and the native binary. The protocol is not part of
  the public package API and its I/O is excluded from timed regions.
- **Licensing:** implementation code is Apache-2.0; CPython is a PSF-2.0
  behavioral reference only. No third-party Mojo implementation is vendored.
  When implementation starts, record the CPython reference in
  `THIRD_PARTY_NOTICES.md` following the existing per-library entries.

## 9. Key risks and mitigations

| Risk | Mitigation in this design |
|---|---|
| Process abort from Mojo OOB indexing | Mandatory checked bounds before all `Span`/`List` indexing; adversarial tests. |
| Silent integer wrapping on narrowing casts | Explicit range validation in format pack; typed API uses exact-width parameters. |
| Float16 conversion mismatch with CPython | Treat `e` as gated: differential tests over boundary, subnormal, tie-rounding, signed zero, inf/NaN before shipping; otherwise defer `e`. |
| NaN payload differences | Document CPython's non-guarantee; compare NaN-ness and documented canonical bytes, not arbitrary payload preservation. |
| Native alignment/ABI mismatch across platforms | Defer `@`/`n`/`N`/`P` and unprefixed formats; reject explicitly rather than approximate. |
| Borrowed-span lifetime complexity | Do not store spans in structs; use owned reader buffer and stateless span functions. |
| Size/count DoS and arithmetic overflow | Checked arithmetic and size limit; malformed/huge-input tests. |
| Partial mutation on failed `pack_into` | Validate all inputs and target bounds before writing. |
| Duplicate implementation overlap (`amarbaro/mojo-struct`) | Independent implementation; pinned CPython 3.12.3 oracle; no code copied; no dependency. |

## 10. Phase 2 implementation status

- **Implemented package:** `libraries/struct/mojo/mojo_struct/` contains
  `__init__.mojo`, `codec.mojo`, `writer.mojo`, `reader.mojo`, `value.mojo`, and
  `format.mojo` as planned. No additional production module or cross-library
  import was added.
- **Public surface:** `__init__.mojo` re-exports the typed writer/reader and
  `*_at` helpers, `StructValue` with `SV_*` tags, `FieldSpec`, `StructFormat`,
  and the module compatibility functions. `write_zeros_at` is an internal
  writer helper used by padding and is not part of the public package exports.
- **Ownership details:** `BinaryWriter` exposes public `data` and `endian`
  fields; `BinaryReader` exposes public `data`, `position`, and `endian` fields
  and owns a moved-in list; `StructValue` and `StructFormat` implement explicit
  deep copy/move/deinit. No borrowed span is stored in a struct.
- **Buffer/offset details:** `read_bytes_at(buffer, offset, count)` and
  `write_bytes_at(buffer, offset, bytes)` are the byte helpers. Negative
  offsets are rejected with `offset:`. `StructFormat.pack_into` validates the
  full destination range and all values before writing. `unpack(">0p", b"")`
  returns an empty bytes value instead of reproducing CPython's `SystemError`.
- **Allocation protection:** `StructFormat.pack` adds a native
  `MAX_PACK_BYTES = 1073741824` (1 GiB) guard raising `size: ... allocation
  limit ...` before allocating; `calcsize` and `pack_into` are not limited by
  that guard. This is an intentional Phase 2 DoS protection not present in
  CPython.
- **Layout refinement:** because native alignment is deferred,
  `FieldSpec.alignment` is recorded as 1 for all standard-mode fields; offsets
  are contiguous and no padding is inserted.
- **Float16 gate:** `e` is implemented after a targeted Phase 2 comparison of
  426 representative Float64 values (zero mismatches for both binary16 and
  binary32 conversion, including overflow acceptance/raising) and a complete
  binary16 decode sweep (all 65,536 patterns matched CPython for every non-NaN
  value; NaN payload bits differ because CPython canonicalizes, so payload
  equality is not claimed). See `toolchain-feasibility.md` §7 and
  `IMPLEMENTATION_NOTES.md` §5.
- **Tests/integration (updated through Phase 6):** native suites live under
  `tests/mojo/` (28 tests), the CPython 3.12.3 differential harness lives under
  `tests/python_compat/` (36 pytest tests, private framed Mojo CLI, 4,000 seeded
  randomized cases), and `tests/vectors/generate_vectors.py` generates/drift
  checks 213 golden cases. The suite is registered in `scripts/run_all_tests.py`
  and `scripts/run_library_tests.py`; `pixi.toml` defines `test` and
  `test-python` tasks. `pixi.lock` is absent because Pixi was unavailable and no
  lockfile was fabricated. Phase 3 found and fixed one Pascal-content clamping
  defect; Phase 4 documented the zero-length Pascal `unpack_from`/`pack_into`
  deviation and hardened harness input checking. Phase 5 added the 137-workload
  benchmark suite (137/137 validation checks before timing) and report; Phase 6
  prepared the v0.1.0 release candidate, changelog, release notes, and checklist
  without modifying the implementation. See
  [`PHASE3_REPORT.md`](PHASE3_REPORT.md), [`PHASE4_REVIEW.md`](PHASE4_REVIEW.md),
  and [`../benchmarks/PERFORMANCE_REPORT.md`](../benchmarks/PERFORMANCE_REPORT.md).
- **Compiler quirk recorded:** direct compilation of a top-level file with
  explicit `__copyinit__`/`__moveinit__` and `out self` triggered
  `'None' has no attributes` in Mojo 1.2.0 probes, while package imports compile
  normally; all library code is exercised through package imports. Details are
  in `IMPLEMENTATION_NOTES.md` §8.
