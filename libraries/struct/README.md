# Struct (Mojo port)

**Version:** `0.1.0` — release candidate prepared; publication pending.
This is a native Mojo implementation of a documented subset of CPython 3.12.3's
`struct` binary data packing and unpacking functionality. It is an independent
implementation of a hybrid typed binary API and an explicit-standard
format-driven API.

- **Target compiler:** Mojo 1.2.0 (`2016d0cd`)
- **Behavioral reference:** CPython 3.12.3 `struct` at `/usr/bin/python3.12`
  (PSF-2.0; tests/comparison only, not a runtime dependency)
- **Mojo package:** `mojo_struct` under `libraries/struct/mojo/mojo_struct/`
- **Repository:** <https://github.com/adarshsoloman/pyromojo>
- **License:** Apache-2.0 for PyroMojo implementation code

## Why a native Mojo struct port?

Binary layouts are common at data-ingestion, protocol, telemetry, and file-format
boundaries. CPython's `struct` is convenient because a format string describes
fixed-width fields, endianness, padding, strings, and repeated records in one
compact spec. A native Mojo implementation gives Mojo programs two complementary
interfaces without invoking a Python runtime:

1. A statically typed `BinaryWriter`/`BinaryReader` layer for known layouts and
   direct, checked byte access.
2. A CPython-compatible format layer (`StructFormat`, `StructValue`, `pack`,
   `unpack`, and related functions) for runtime format strings and verified
   compatibility with CPython 3.12.3's standard-mode behavior.

The implementation is predominantly native Mojo. The native library does not
import Python, use FFI, or call subprocesses; Python is used only for reference
validation, test-vector generation, and differential benchmarking.

## Status and compatibility

- **Supported format prefixes:** `=` (native byte order, standard sizes, no
  alignment), `<` (little-endian), `>` (big-endian), `!` (network/big-endian).
- **Supported format codes:** `x c b B ? h H i I l L q Q e f d s p`.
- **Standard sizes, no native alignment:** `b/B/?/c/x` are 1 byte; `h/H/e` are
  2; `i/I/l/L/f` are 4; `q/Q/d` are 8; `s`/`p` use the repeat count as byte
  length; `c` repeats one-byte values; `x` emits zero padding.
- **Not implemented in v0.1.0:** native `@` layout/alignment, unprefixed native
  formats, native-sized `l`/`L`, native-only `n`/`N`/`P`, raw-byte format
  strings, CPython's negative-offset rule, Python buffer-protocol/memoryview
  inputs, dynamic Python object coercion, lazy generators, Python
  exception-class/message parity, `Struct` identity/cache semantics, a global
  parse cache, and compile-time format parsing.
- **Validation:** 213 golden vectors, 4,000 seeded randomized differential
  cases, 36 Python compatibility tests, and 28 native Mojo tests pass against
  the exact `/usr/bin/python3.12` (3.12.3) oracle on Mojo 1.2.0. This is
  compatibility evidence for the explicitly supported subset, not a claim of
  universal CPython parity. See the [compatibility matrix](docs/compatibility-matrix.md).

## Installation and workspace integration

This library is a source package inside the PyroMojo monorepo; no standalone
Mojo package, wheel, or binary artifact is published. Compile programs against
its package root:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build your_program.mojo \
  -I libraries/struct/mojo -o /tmp/your_program
```

Import the public API from `mojo_struct`:

```mojo
from mojo_struct import BinaryWriter, BinaryReader, StructFormat, StructValue, pack, unpack
```

The workspace manifest is `libraries/struct/pixi.toml` (version `0.1.0`). It
declares Python 3.12.3, Mojo 1.2.0, and pytest, with `test` and `test-python`
tasks. The Pixi CLI was unavailable in the development environment, so this
library has **no committed `pixi.lock`**, and no Pixi solve, install, or
lockfile validation is claimed. Tests were executed directly with the pinned
`.pixi/envs/default/bin/mojo` and `/usr/bin/python3.12` toolchain. If Pixi is
available in your environment:

```bash
pixi install --manifest-path libraries/struct/pixi.toml
pixi run --manifest-path libraries/struct/pixi.toml test
```

## Typed binary API

`BinaryWriter` owns a `List[UInt8]`; `BinaryReader` owns a moved-in
`List[UInt8]` and a cursor. Both accept an explicit `Endian` from
`std.sys.info`.

```mojo
from std.collections import List
from std.sys.info import Endian

from mojo_struct import BinaryReader, BinaryWriter, read_u16_at, write_u16_at


def main() raises:
    var writer = BinaryWriter(Endian.big)
    writer.write_u16(0x1234)
    writer.write_i32(-7)
    writer.write_f32(1.5)

    var reader = BinaryReader(writer.data.copy(), Endian.big)
    print(reader.read_u16())
    print(reader.read_i32())
    print(reader.read_f32())
    print(reader.remaining())

    var raw = List[UInt8](capacity=4)
    raw.resize(4, 0)
    var raw_span = Span[mut=True](raw)
    write_u16_at(raw_span, 1, UInt16(0xABCD), Endian.little)
    print(read_u16_at(Span(raw), 1, Endian.little))
```

Typed API summary:

| API | Behavior |
|---|---|
| `BinaryWriter(endian=Endian.little)` / `BinaryWriter(capacity, endian=...)` | Owns an output `List[UInt8]`; appends `u8/u16/u32/u64`, `i8/i16/i32/i64`, `f16/f32/f64`, `Bool`, bytes, and zero padding; `reset()` clears output. Writes use explicit endianness. |
| `BinaryReader(data, endian=Endian.little)` | Owns a moved-in `List[UInt8]`; `read_u8/16/32/64`, `read_i8/16/32/64`, `read_f16/32/64`, `read_bool`, `read_bytes(count)`; `seek(position)`, `remaining()`, `is_at_end()`, `reset()`. Failed reads raise without advancing the cursor. |
| `read_*_at(buffer, offset, [endian])` / `write_*_at(mut buffer, offset, value, [endian])` | Stateless checked helpers over `Span[UInt8, _]` and `Span[mut=True, UInt8, _]`, including `read_bytes_at`/`write_bytes_at`. Every access is bounds-checked before indexing. |

Ownership notes: `BinaryReader` takes ownership of the moved-in list; pass
`writer.data.copy()` if you need to retain the writer's bytes. Use the
stateless `*_at` helpers when you already own a buffer and want a copy-free
borrow.

## Format-compatible API

`StructValue` is a flat tagged value (`SV_INT`, `SV_UINT`, `SV_FLOAT`,
`SV_BOOL`, `SV_BYTES`) with checked constructors and accessors. `StructFormat`
parses a format once and owns its field metadata; module-level functions parse
on each call.

```mojo
from std.collections import List

from mojo_struct import (
    StructFormat,
    StructValue,
    calcsize,
    iter_unpack,
    pack,
    pack_into,
    unpack,
    unpack_from,
)


def main() raises:
    print(calcsize("<iHq"))

    var values = List[StructValue]()
    values.append(StructValue.from_int(-2))
    values.append(StructValue.from_uint(0x1234))
    values.append(StructValue.from_int(1))
    var encoded = pack("<iHq", Span(values))
    var decoded = unpack("<iHq", Span(encoded))
    print(decoded[0].as_int(), decoded[1].as_uint(), decoded[2].as_int())

    var layout = StructFormat(">h4s")
    print(layout.size())
    var text = List[UInt8](capacity=4)
    text.append(97)
    text.append(98)
    text.append(99)
    text.append(100)
    var layout_values = List[StructValue]()
    layout_values.append(StructValue.from_int(-12))
    layout_values.append(StructValue.from_bytes(Span(text)))
    var layout_bytes = layout.pack(Span(layout_values))
    var layout_decoded = layout.unpack(Span(layout_bytes))
    print(layout_decoded[0].as_int())

    var destination = List[UInt8](capacity=12)
    destination.resize(12, 0)
    var destination_span = Span[mut=True](destination)
    pack_into(">h4s", destination_span, 2, Span(layout_values))
    var from_values = unpack_from(">h4s", Span(destination), 2)
    print(from_values[0].as_int())

    var pair_values = List[StructValue]()
    pair_values.append(StructValue.from_int(3))
    pair_values.append(StructValue.from_int(4))
    var two_records = pack(">2h", Span(pair_values))
    var records = iter_unpack(">h", Span(two_records))
    print(len(records), records[0][0].as_int(), records[1][0].as_int())
```

Format API summary:

| API | Behavior |
|---|---|
| `StructValue` | `from_int`, `from_uint`, `from_float`, `from_bool`, `from_bytes`; checked `as_int`, `as_uint`, `as_float`, `as_bool`, `as_bytes`. Copies deep-copy byte payloads; moves transfer them. |
| `FieldSpec` | Parsed field metadata: `symbol` (ASCII byte), `kind` (internal numeric classification), `count`, `offset`, `size`, `alignment` (always `1` in v0.1.0 standard modes). |
| `StructFormat(format)` | Parses and validates once. Exposes `format()`, `size()`, `fields()` (independent copy), `pack(values)`, `pack_into(buffer, offset, values)`, `unpack(buffer)`, `unpack_from(buffer, offset=0)`, and eager `iter_unpack(buffer)`. Copyable and movable. Its exposed state fields should be treated as read-only; use the methods. |
| `calcsize(format)` | Returns the standard-mode layout size. |
| `pack(format, values)` | Returns `List[UInt8]`; rejects output above `MAX_PACK_BYTES` (1 GiB) with `size:`. |
| `unpack(format, buffer)` | Requires an exact-size buffer (`Span[UInt8, _]`) and returns `List[StructValue]`. |
| `pack_into(format, mut buffer, offset, values)` | Validates offset, destination extent, and all values before writing; rejected calls leave the destination unchanged. |
| `unpack_from(format, buffer, offset=0)` | Allows trailing bytes after the offset; negative offsets are rejected. |
| `iter_unpack(format, buffer)` | Returns an eager `List[List[StructValue]]`; requires a nonzero struct size and a buffer length divisible by that size. |

## Format grammar and behavior

- **Prefixes:** explicit standard modes only (`=`, `<`, `>`, `!`). `@` and
  unprefixed non-empty formats raise `format: native '@' alignment is deferred;
  use <, >, =, or !`.
- **Repeat counts and whitespace:** decimal counts with optional leading zeros;
  whitespace between items is skipped; whitespace inside a count, a count with no
  format character, unknown/non-ASCII characters, and overflow produce
  deterministic `format:`/`size:` errors. Empty and whitespace-only formats have
  size 0.
- **Strings and Pascal strings:** `s` copies/truncates/zero-pads to the field
  size and unpacks the full field. `p` uses a length byte clamped to
  `min(255, count - 1)`, preserves content up to `min(len(value), count - 1)`
  bytes, and clamps on unpack. `unpack`/`unpack_from` of `0p` return empty bytes
  instead of CPython 3.12.3's `SystemError`; `pack_into` of `0p` writes nothing
  (CPython writes a stray `0xff` length byte).
- **Floats:** `e`/`f`/`d` support binary16/32/64 conversion; finite overflow at
  the verified CPython thresholds raises `value:`. Signed zero, infinities, and
  NaNs are accepted. NaN payload preservation is not guaranteed; compare NaN-ness
  and sign (canonical NaN pack bytes are compared exactly).
- **Buffers and offsets:** non-negative offsets only. `unpack` requires exact
  size; `unpack_from` allows trailing bytes; `pack_into` validates all inputs
  before mutating; `iter_unpack` is eager.
- **Allocation guard:** `pack` rejects output sizes above 1 GiB (`MAX_PACK_BYTES`)
  with `size:` before allocation; `calcsize` and `pack_into` are unaffected.

## Error handling

Fallible APIs are `raises` and produce Mojo `Error` values with deterministic
category prefixes:

| Prefix | Meaning |
|---|---|
| `format:` | Invalid format prefix/character, malformed repeat count, deferred native mode/code. |
| `value:` | Wrong value count/kind, integer range error, invalid `c` length, float overflow for `e`/`f`, negative capacity/padding count. |
| `buffer:` | Buffer too short/wrong size, out-of-range extents, invalid `iter_unpack` size/length. |
| `offset:` | Negative explicit offsets and invalid `BinaryReader.seek` positions. |
| `size:` | Repeat/size overflow, value-count overflow, allocation guard, writer length overflow. |

Messages are native and intentionally not Python exception-class/message parity.
There is no Python runtime, FFI, or cross-library runtime dependency.

## Compatibility deviations and limitations

The complete intentional-deviation table is in
[`docs/compatibility-matrix.md`](docs/compatibility-matrix.md). Key v0.1.0
differences from CPython 3.12.3:

- Mojo `Error` categories instead of Python exception classes/messages.
- Eager `iter_unpack` (`List[List[StructValue]]`) instead of a lazy generator.
- Negative offsets rejected with `offset:`; CPython's narrow negative-offset
  rule is not reproduced.
- Zero-length Pascal `0p` returns empty bytes / writes nothing rather than
  CPython's `SystemError` / stray `0xff` write.
- Native 1 GiB `pack` allocation guard (`size:`).
- Format input is `String` only; raw-byte format strings and non-ASCII formats
  are rejected/deferred.
- Writable buffers require `Span[mut=True, UInt8, _]`; Python's buffer protocol
  and memoryview are unsupported; arbitrary Python object coercion (`__index__`,
  truthiness) is unsupported.
- `StructFormat.fields()` metadata (`FieldSpec`) is a native additive extension.
- Native `@` alignment/unprefixed formats and native-sized `n`/`N`/`P` are
  deferred; standard `l`/`L` are 4 bytes.
- NaN payload bits may be preserved differently on binary16 widening; canonical
  NaN pack bytes still match.
- No `Struct` identity/equality contract, global parse cache, lazy generators,
  or compile-time format parsing.

## Testing

Native tests live in `tests/mojo/` (28 tests) and cover the codec, typed I/O,
value ownership, parser/layout, pack/unpack, strings/Pascal strings, padding,
offsets, errors, allocation guard, and overflow protection. The CPython 3.12.3
differential suite lives in `tests/python_compat/` (36 pytest tests) and
includes 213 golden vectors plus 4,000 seeded randomized cases across nine
categories and an error-contract suite. Golden vectors are generated and
drift-checked by `tests/vectors/generate_vectors.py`.

Run the combined validation with the pinned toolchain:

```bash
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py struct
```

Focused commands:

```bash
# Golden vector drift check against exact CPython 3.12.3
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py --check

# Python compatibility tests only
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python -m pytest -q libraries/struct/tests/python_compat

# One native test with the pinned Mojo binary
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build libraries/struct/tests/mojo/test_format.mojo \
  -I libraries/struct/mojo -I libraries/struct/tests/mojo -o /tmp/struct_test_format
/tmp/struct_test_format
```

The exact reference must be `/usr/bin/python3.12` (Python 3.12.3); the harness
refuses other versions. Pixi CLI is unavailable here, so no `pixi.lock`, Pixi
solve, or root Pixi task validation is claimed.

## Benchmarking

Phase 5 added a reproducible 137-workload benchmark suite comparing this
implementation with CPython 3.12.3 using the exact oracle, identical inputs,
and a validation gate before timing. Results are in
[`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md), with raw
machine-readable data in [`benchmarks/results/baseline.json`](benchmarks/results/baseline.json)
and generated tables in [`benchmarks/results/baseline_tables.md`](benchmarks/results/baseline_tables.md).

Run the benchmark campaign with the pinned environment:

```bash
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python libraries/struct/benchmarks/scripts/run_benchmarks.py --runs 3
```

Measured highlights, scoped to those workloads and the benchmark host (AMD
Ryzen 7 6800H, 3 runs × 7 samples, 21 pooled samples/workload):

- **Typed/scalar APIs:** scalar writes 8.8–83.0× faster (median 18.98×); scalar
  reads 10.5–58.6× faster (median 22.95×); `BinaryReader` 11.3–26.0× faster;
  `BinaryWriter` scalar/record constructor workloads 3.2–93.1× faster.
- **Format API:** reusable `StructFormat.pack` median 0.98× (0.03–3.08×),
  reusable `unpack` median 0.69× (0.03–1.52×), reusable `pack_into`
  1.40–1.93× faster; module-level `pack`/`unpack` median 0.52×/0.37× because
  formats are parsed per call.
- **Measured regressions:** byte-at-a-time bulk `write_bytes` is 1.37–1.75 GB/s
  vs CPython 4.54–21.55 GB/s; large `s` fields (`>4096s`) are ~0.03× CPython
  due to per-byte copy loops; numeric format `unpack` is 0.53–0.79×.
- **Overall:** Mojo was faster on 90 of 137 workloads and CPython on 47. No
  native library optimization was applied in Phase 5; the report documents
  measurement noise, process-level memory (69,200 KiB Mojo vs 70,312 KiB
  CPython), and the lack of a 1M-record stress tier. These are workload-scoped
  measurements, not universal speedup claims.

## Version, release information, and license

- **Version:** `0.1.0` (release candidate; not yet tagged or published).
- **Proposed tag:** `struct-v0.1.0` — see [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md)
  for proposed tag metadata and the approval gate.
- **Changelog:** [`CHANGELOG.md`](CHANGELOG.md)
- **Release notes:** [`docs/RELEASE_NOTES_v0.1.0.md`](docs/RELEASE_NOTES_v0.1.0.md)
- **Attribution:** CPython 3.12.3 `struct` (PSF-2.0) is a behavioral reference
  only; no CPython source was copied, and no third-party Mojo implementation was
  copied or used. See [`../../THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md).
- **License:** PyroMojo implementation code is Apache-2.0; see
  [`../../LICENSE`](../../LICENSE).

## Documentation index

| Document | Contents |
|---|---|
| [`CHANGELOG.md`](CHANGELOG.md) | Release changelog entry for `struct-v0.1.0` |
| [`docs/RELEASE_NOTES_v0.1.0.md`](docs/RELEASE_NOTES_v0.1.0.md) | Copy-ready v0.1.0 release description |
| [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md) | Release candidate audit checklist, proposed tag metadata, and approval gate |
| [`IMPLEMENTATION_NOTES.md`](IMPLEMENTATION_NOTES.md) | Implementation details, ownership/codec decisions, float verification, and known limitations |
| [`docs/compatibility-matrix.md`](docs/compatibility-matrix.md) | Supported subset and every intentional deviation from CPython 3.12.3 |
| [`docs/PHASE3_REPORT.md`](docs/PHASE3_REPORT.md) | Differential harness architecture, coverage, results, defects, and remaining risks |
| [`docs/PHASE4_REVIEW.md`](docs/PHASE4_REVIEW.md) | Phase 4 review findings, safety/ownership audit, test-quality review, and validation |
| [`benchmarks/README.md`](benchmarks/README.md) | Benchmark architecture, workload matrix, commands, methodology, and limitations |
| [`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md) | Phase 5 performance report, scaling/memory analysis, bottlenecks, and recommendations |
| [`docs/reference-audit.md`](docs/reference-audit.md) | CPython 3.12.3 `struct` API, format characters, byte order, alignment, edge cases, and probe evidence |
| [`docs/mojo-capability-audit.md`](docs/mojo-capability-audit.md) | Verified Mojo 1.2.0 byte, integer, float, buffer, and ownership capabilities |
| [`docs/ecosystem-audit.md`](docs/ecosystem-audit.md) | Standard-library and community overlap, including existing PyroMojo codecs |
| [`docs/api-scope.md`](docs/api-scope.md) | Native API, feature tiers, explicit v0.1.0 scope, and implementation status |
| [`docs/architecture.md`](docs/architecture.md) | Directory layout, component boundaries, ownership, error strategy, and implementation status |
| [`docs/testing-strategy.md`](docs/testing-strategy.md) | Native tests, CPython differential validation, golden vectors, randomized and adversarial testing |
| [`docs/benchmark-design.md`](docs/benchmark-design.md) | Planned workload matrix, timing methodology, and comparison rules |
| [`docs/toolchain-feasibility.md`](docs/toolchain-feasibility.md) | Exact toolchain versions, compiler probes, and verified versus unverified capabilities |
| [`docs/PHASE1_REPORT.md`](docs/PHASE1_REPORT.md) | Executive summary, scope recommendation, risks, open questions, and initial blueprint |

## Phase status

Phases 1–4 produced the design, native implementation, CPython 3.12.3
differential validation, and code review. Phase 5 added the reproducible
137-workload benchmark suite and measured the implementation against CPython
3.12.3; no native library optimization was applied. Phase 6 has prepared this
release candidate, changelog, release notes, validation evidence, and release
checklist; **no commit, push, tag, or GitHub release has been performed for
Phase 6**. Publication awaits explicit approval as described in
[`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md).
