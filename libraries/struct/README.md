# Struct (Mojo port)

## Status: Phase 5 performance benchmarking complete — Phase 6 release pending

This directory contains the native Mojo implementation of a practical subset
of CPython 3.12.3's `struct` module. It is an independent implementation of a
hybrid typed binary API and a CPython-compatible explicit-standard format API.
Phase 3 validated the supported subset against the exact CPython 3.12.3 oracle
with seeded randomized cases, explicit API/format tests, and error-contract
tests; Phase 4 reviewed the implementation and expanded the golden corpus to
213 cases and the pytest suite to 36 tests; Phase 5 added a reproducible
benchmark suite (137 validated workloads) and measured the implementation
against CPython 3.12.3. It is **not** a released package, and full CPython
parity is not claimed for deferred features.

- **Target:** Mojo 1.2.0 (`2016d0cd`)
- **Reference:** CPython 3.12.3 `struct` (behavioral reference only; PSF-2.0)
- **Package:** `mojo_struct` under `libraries/struct/mojo/mojo_struct/`
- **License:** Apache-2.0 for PyroMojo implementation code
- **Reference interpreter:** `/usr/bin/python3.12` (verified 3.12.3)
- **Pixi status:** CLI unavailable in the development environment; no
  `pixi.lock` was generated or validated. A `pixi.toml` workspace manifest is
  present, and tests were built directly with the pinned Mojo binary.

## Implemented API

### Typed binary layer

| API | Behavior |
|---|---|
| `BinaryWriter(endian=Endian.little)`, `BinaryWriter(capacity, endian=Endian.little)` | Owns a `List[UInt8]`; appends `u8/u16/u32/u64`, `i8/i16/i32/i64`, `f16/f32/f64`, bool, bytes, and zero padding in explicit byte order. Supports `reset()`. Negative capacity or zero count raises `Error("value: ...")`. |
| `BinaryReader(data, endian=Endian.little)` | Owns a moved-in `List[UInt8]` and cursor; checked `read_*` methods, `seek`, `remaining`, `is_at_end`, `reset`. Failed reads raise `Error("buffer: ...")` without advancing the cursor; invalid `seek` raises `Error("offset: ...")`. |
| `read_*_at` / `write_*_at` | Stateless functions on borrowed `Span[UInt8, _]` / mutable `Span[mut=True, UInt8, _]` with explicit offsets, widths, endianness where applicable, and pre-access bounds checks. Includes byte helpers (`read_bytes_at`, `write_bytes_at`). |

### Format compatibility layer

| API | Behavior |
|---|---|
| `StructValue` | Flat tagged value model with tags `SV_INT`, `SV_UINT`, `SV_FLOAT`, `SV_BOOL`, `SV_BYTES`; constructors `from_int`, `from_uint`, `from_float`, `from_bool`, `from_bytes`; checked `as_*` accessors; explicit deep copy/move/deinit. |
| `FieldSpec` | Parsed field metadata: `symbol` (ASCII byte), `kind` (internal numeric classification), `count`, `offset`, `size`, `alignment` (always 1 in v0.1.0 standard modes). |
| `StructFormat(format)` | Parses once and owns field metadata; exposes `format()`, `size()`, `fields()`, `pack`, `pack_into`, `unpack`, `unpack_from`, eager `iter_unpack`. Copyable and movable. Its internal state fields (`original_format`, `byte_order`, `parsed_fields`, `total_size`) are accessible in Mojo 1.2 and must be treated as read-only; use `format()`, `size()`, and `fields()` instead. |
| `calcsize(format)`, `pack(format, values)`, `unpack(format, buffer)`, `unpack_from(format, buffer, offset=0)`, `pack_into(format, buffer, offset, values)`, `iter_unpack(format, buffer)` | Module-level convenience functions. Formats are parsed per call; reuse `StructFormat` for repeated work. |

### Supported format grammar

- **Prefixes:** explicit standard modes only: `=` (native byte order, standard
  sizes, no alignment), `<` (little), `>` (big), `!` (network/big).
- **Format codes:** `x c b B ? h H i I l L q Q e f d s p`.
  Standard sizes apply: `l`/`L` are 4 bytes, `q`/`Q` are 8, `e`/`f`/`d` are
  2/4/8; `s`/`p` use their count as byte length; `c` repeats one-byte values;
  `x` emits zero padding bytes.
- **Grammar:** decimal repeat counts with optional leading zeros; whitespace
  between items is ignored; whitespace inside a count is an error; a count with
  no format character is an error; empty and whitespace-only formats have size
  0; size/count arithmetic is checked against the signed 64-bit limit.
- **Format input:** `String` only; non-ASCII bytes are rejected as bad format
  characters. Raw-byte format strings are deferred.
- **Offsets:** non-negative offsets only; CPython's narrow negative-offset rule
  is not reproduced.
- **Buffer rules:** `unpack` requires exact size; `unpack_from` allows extra
  bytes after the offset; `pack_into` validates offset, destination extent, and
  all values before writing any byte; `iter_unpack` is eager (`List[List[StructValue]]`)
  and requires a nonzero struct size and a length divisible by the size.
- **Strings/Pascal:** `s` truncates/zero-pads and unpacks the full field; `p`
  uses a length byte clamped to `min(255, count - 1)`, preserves content up to
  `min(len(value), count - 1)` bytes on pack, and clamps on unpack.
  `unpack`/`unpack_from` of `">0p"` return an empty bytes value instead of
  reproducing CPython 3.12.3's `SystemError`, and `pack_into` of `">0p"` writes
  no bytes (CPython writes a stray `0xff` length byte despite size 0).
- **Floats:** `e`/`f` convert through integer bit patterns and reject finite
  values that overflow binary16/binary32 (`value: ... format`), matching
  CPython's observed overflow boundaries. Signed zero, infinities, and NaNs are
  accepted. NaN payload preservation is not guaranteed; CPython canonicalizes
  NaN payloads on decode and Mojo preserves some payload bits on binary16
  widening — compare NaN-ness rather than payload bits in differential tests.
- **Allocation guard:** `pack` rejects output sizes above 1 GiB
  (`MAX_PACK_BYTES`) with `Error("size: ...")`; this is a native DoS guard and
  is not CPython behavior.

### Error contract

All errors are Mojo `Error` values with category prefixes: `format:`, `value:`,
`buffer:`, `offset:`, and `size:`. Message text is deterministic within the
implementation but intentionally not Python exception-class/message parity.
Native code never relies on unchecked buffer indexing; offsets, widths, counts,
ranges, and size arithmetic are validated before access.

### Explicitly deferred / unsupported in v0.1.0

- Native `@` layout, native alignment/padding, unprefixed native formats, and
  native-sized `l`/`L`.
- Native-only `n`, `N`, `P` fields, and raw-byte format strings.
- CPython's negative-offset rule, Python buffer protocol/memoryview inputs,
  dynamic Python object coercion (`__index__`, truthiness on arbitrary objects),
  lazy Python-style generators, Python exception classes/messages, `Struct`
  identity/cache semantics, global format cache, and compile-time format
  parsing.
- Release packaging and publication (Phase 6) remain future work. Performance
  measurements are reported scope-by-scope in
  [`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md) and are
  not a claim of universal speedup.

## Quick example

```mojo
from std.collections import List
from std.sys.info import Endian

from mojo_struct import (
    BinaryReader,
    BinaryWriter,
    StructFormat,
    StructValue,
    calcsize,
    pack,
    unpack,
)

def main() raises:
    # Typed layer
    var writer = BinaryWriter(Endian.big)
    writer.write_u16(0x1234)
    writer.write_f64(1.5)
    var reader = BinaryReader(writer.data.copy(), Endian.big)
    var value = reader.read_u16()
    var real = reader.read_f64()
    print(value, real)

    # Format layer
    print(calcsize("<iHq"))  # 14
    var values = List[StructValue]()
    values.append(StructValue.from_int(-2))
    values.append(StructValue.from_uint(0x1234))
    values.append(StructValue.from_int(0))
    var encoded = pack("<iHq", Span(values))
    var decoded = unpack("<iHq", Span(encoded))
    print(decoded[0].as_int(), decoded[1].as_uint())
```

## Testing

Native tests live in `tests/mojo/` and cover the codec, typed I/O, value model,
parser/layout, pack/unpack, offsets, errors, ownership, and overflow protection
(28 tests). The CPython 3.12.3 differential suite lives in
`tests/python_compat/` and compares the native CLI against the exact
`/usr/bin/python3.12` oracle using golden vectors, seeded randomized cases, and
error-contract tests (36 pytest tests). Golden vectors are generated and
drift-checked by `tests/vectors/generate_vectors.py` against exact CPython
3.12.3 (213 cases).

With an active Mojo 1.2.0 environment (or the repository's `.pixi/envs/default`
toolchain), the library test task is:

```bash
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py struct
```

This runs the golden drift check (213 cases), the Python compatibility suite
(36 pytest tests), and the 28 native Mojo tests. Direct focused commands:

```bash
# Golden drift check against exact CPython 3.12.3
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py --check

# Differential suite only
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python -m pytest -q libraries/struct/tests/python_compat

# One native test with the pinned Mojo binary
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build libraries/struct/tests/mojo/test_format.mojo \
  -I libraries/struct/mojo -I libraries/struct/tests/mojo -o /tmp/struct_test_format
/tmp/struct_test_format
```

Pixi is unavailable here, so no `pixi.lock` or Pixi solve/install validation is
claimed.

## Performance snapshot

Phase 5 measured 137 validated workloads on the pinned Mojo 1.2.0 build and
`/usr/bin/python3.12` (CPython 3.12.3), using 5 warm-ups, 7 samples per run, and
3 runs (21 pooled samples per workload). Full methodology, tables, and
limitations are in [`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md)
and [`benchmarks/results/baseline_tables.md`](benchmarks/results/baseline_tables.md).
Measured highlights, scoped to these workloads:

- Typed/stateless scalar APIs: scalar writes 8.8–83.0× faster (median 18.98×);
  scalar reads 10.5–58.6× faster (median 22.95×); `BinaryReader` 11.3–26.0×
  faster; `BinaryWriter` scalar/record workloads 3.2–93.1× faster.
- Format API: reusable `StructFormat.pack` median 0.98× (0.03–3.08×), reusable
  `unpack` median 0.69× (0.03–1.52×), reusable `pack_into` 1.40–1.93× faster;
  module-level `pack`/`unpack` median 0.52×/0.37× because formats are parsed per
  call.
- Known measured regressions: byte-at-a-time bulk `write_bytes` (1.37–1.75 GB/s
  vs CPython 4.54–21.55 GB/s) and large `s` fields (`>4096s`, ~0.03× CPython)
  due to per-byte copy loops; format `unpack` is slower on numeric records
  (0.53–0.79×).
- Overall: Mojo was faster on 90 of 137 workloads and CPython on 47. No native
  library optimization was applied in Phase 5; the report lists evidence-backed
  future candidates and measurement limitations.

Run the benchmark suite with the pinned environment:

```bash
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python libraries/struct/benchmarks/scripts/run_benchmarks.py --runs 3
```

## Documentation

| Document | Contents |
|---|---|
| [`IMPLEMENTATION_NOTES.md`](IMPLEMENTATION_NOTES.md) | Implementation details, ownership/codec decisions, float verification, and known limitations |
| [`docs/compatibility-matrix.md`](docs/compatibility-matrix.md) | Supported subset and every intentional deviation from CPython 3.12.3 |
| [`docs/PHASE3_REPORT.md`](docs/PHASE3_REPORT.md) | Differential harness architecture, coverage, toolchain versions, results, defects, and remaining risks |
| [`docs/PHASE4_REVIEW.md`](docs/PHASE4_REVIEW.md) | Phase 4 review findings, ownership/safety audit, test-quality review, documentation changes, and final validation |
| [`benchmarks/README.md`](benchmarks/README.md) | Benchmark architecture, workload matrix, commands, methodology, and limitations |
| [`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md) | Phase 5 measured performance report, scaling and memory analysis, bottlenecks, and recommendations |
| [`docs/reference-audit.md`](docs/reference-audit.md) | CPython 3.12.3 `struct` API, format characters, byte order, alignment, edge cases, and probe evidence |
| [`docs/mojo-capability-audit.md`](docs/mojo-capability-audit.md) | Verified Mojo 1.2.0 byte, integer, float, buffer, and ownership capabilities |
| [`docs/ecosystem-audit.md`](docs/ecosystem-audit.md) | Standard-library and community overlap, including existing PyroMojo codecs |
| [`docs/api-scope.md`](docs/api-scope.md) | Native API, feature tiers, compatibility matrix, explicit v0.1.0 scope, and implementation status |
| [`docs/architecture.md`](docs/architecture.md) | Directory layout, component boundaries, ownership, error strategy, and implementation status |
| [`docs/testing-strategy.md`](docs/testing-strategy.md) | Native tests, CPython differential validation, golden vectors, randomized and adversarial testing |
| [`docs/benchmark-design.md`](docs/benchmark-design.md) | Planned workloads, timing methodology, and comparison rules |
| [`docs/toolchain-feasibility.md`](docs/toolchain-feasibility.md) | Exact toolchain versions, compiler probes, and verified versus unverified capabilities |
| [`docs/PHASE1_REPORT.md`](docs/PHASE1_REPORT.md) | Executive summary, scope recommendation, risks, open questions, and Phase 2 sequence |

## Phase status

Phase 2 implements the hybrid design: the typed `BinaryWriter`/`BinaryReader`
and stateless `*_at` layer plus the format-driven compatibility layer for
`=`/`<`/`>`/`!` and the standard format characters. Native `@` alignment,
unprefixed native formats, `n`/`N`/`P`, and the other explicitly deferred items
remain unimplemented.

Phase 3 completed CPython 3.12.3 differential validation for the supported
subset. Phase 4 reviewed architecture, ownership, bounds/overflow safety, float
and integer semantics, parser behavior, public API, and the test harness; it
documented one additional zero-length Pascal deviation (`unpack_from` and
`pack_into`), hardened harness integer input checking, and expanded the golden
corpus to 213 cases and the pytest suite to 36 tests. No new native library
defects were found in Phase 4. Documented deviations are listed in
[`docs/compatibility-matrix.md`](docs/compatibility-matrix.md). Phase 5 built
the reproducible 137-workload benchmark suite, validated all workloads against
CPython 3.12.3 before timing, and produced
[`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md) with
machine-readable results in [`benchmarks/results/baseline.json`](benchmarks/results/baseline.json);
no native library optimization was applied. Phase 6 (release preparation) has
not been started. See [`docs/PHASE4_REVIEW.md`](docs/PHASE4_REVIEW.md),
[`docs/PHASE3_REPORT.md`](docs/PHASE3_REPORT.md), and
[`docs/PHASE1_REPORT.md`](docs/PHASE1_REPORT.md) for the review evidence and
historical blueprint.
