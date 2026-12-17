# PyroMojo Struct v0.1.0

**Release candidate — prepared for publication as `struct-v0.1.0`; not yet tagged or published.**

PyroMojo Struct is a predominantly native Mojo implementation of a documented
subset of CPython 3.12.3's `struct` binary packing and unpacking functionality.
It is an independent implementation with no Python runtime, FFI, or cross-library
runtime dependency, and no CPython source code was copied.

## Main capabilities

- **Typed binary writer and reader:** owned `BinaryWriter` (`List[UInt8]`,
  explicit `Endian`), owned-cursor `BinaryReader` with checked reads and
  seek/remaining/reset, and stateless `read_*_at` / `write_*_at` helpers over
  borrowed spans.
- **Checked scalar encoding and decoding:** all standard integer widths
  (`u8/u16/u32/u64`, `i8/i16/i32/i64`), `f16/f32/f64`, bool, bytes, and
  zero-padding, with explicit little/big-endian conversion.
- **Format compatibility layer:** `StructValue` tagged values, `FieldSpec`
  metadata, reusable `StructFormat`, `calcsize`, `pack`, `unpack`, `pack_into`,
  `unpack_from`, and eager `iter_unpack`.
- **Safety protections:** bounds checks before every access, checked
  repeat-count and total-size arithmetic, validate-before-mutate `pack_into`,
  failed-read cursor preservation, deterministic error categories, and a 1 GiB
  `pack` allocation guard.

## Supported API scope

| Area | v0.1.0 support |
|---|---|
| Prefixes | `=` native byte order/standard sizes/no alignment; `<` little; `>` big; `!` network/big |
| Format codes | `x c b B ? h H i I l L q Q e f d s p` |
| Sizes | Standard sizes only: `b/B/?/c/x` 1, `h/H/e` 2, `i/I/l/L/f` 4, `q/Q/d` 8; `s`/`p` count bytes; no native alignment |
| Module functions | `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`, eager `iter_unpack` |
| Types and methods | `StructValue`, `FieldSpec`, `StructFormat` (`format`, `size`, `fields`, `pack`, `pack_into`, `unpack`, `unpack_from`, `iter_unpack`) |
| Typed layer | `BinaryWriter`, `BinaryReader`, `read_*_at`, `write_*_at`, byte helpers |

## Compatibility notes

The behavioral reference is CPython 3.12.3 at `/usr/bin/python3.12`. The target
is the explicitly supported subset, not universal CPython parity.

Intentional deviations documented in
[`docs/compatibility-matrix.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/struct/docs/compatibility-matrix.md):

- Mojo `Error` values with `format:`, `value:`, `buffer:`, `offset:`, and
  `size:` categories instead of Python exception classes/messages.
- Eager `List[List[StructValue]]` from `iter_unpack` instead of a lazy generator.
- Negative offsets are rejected (`offset:`) rather than applying CPython's
  narrow negative-offset rule.
- `0p` unpacking returns empty bytes and packing writes no bytes, instead of
  CPython 3.12.3's `SystemError` and stray `0xff` `pack_into` write.
- `pack` rejects output above 1 GiB (`MAX_PACK_BYTES`) before allocation; this
  is a native guard, not CPython behavior.
- Format input is `String` only; raw-byte format strings are deferred, and
  non-ASCII formats are rejected as format errors.
- Writable buffers require a mutable `Span[UInt8, _]`; Python's buffer protocol
  and memoryview are unsupported, as is dynamic Python object coercion.
- Native `@` layout/alignment, unprefixed native formats, and native-only `n`,
  `N`, and `P` are deferred and rejected deterministically.
- `FieldSpec` metadata is an additive native extension. There is no `Struct`
  identity/equality contract, global parse cache, lazy generator, or
  compile-time format parsing.
- NaN payload preservation is not guaranteed on binary16 widening; NaN
  classification/sign and canonical NaN pack bytes are validated.

## Validation evidence

Final release-candidate validation confirmed:

- **213 golden vectors** match exact CPython 3.12.3 via
  `/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py --check`.
- **4,000 seeded randomized differential cases** across 9 categories pass
  (integer 500, float 1,000, bool 100, string 300, mixed 500, format 500,
  offset 500, records 300, error 300; seeds `20261231`–`20261239`).
- **36 Python compatibility pytest tests** pass against the exact CPython 3.12.3
  oracle, including error-contract and `pack_into` atomicity checks.
- **28 native Mojo tests** pass across codec (5), I/O (5), value model (3), and
  format/parser (15) suites.
- **137 benchmark workloads** passed validation against CPython 3.12.3 before
  any timing was recorded.
- **Toolchain:** Mojo `1.2.0 (2016d0cd)`; CPython `3.12.3` at
  `/usr/bin/python3.12`.
- Ruff lint/format checks and `git diff --check` passed for the release scope.

## Performance summary

Phase 5 measured 137 deterministic workloads with 5 warm-ups, 7 samples per
run, and 3 runs (21 pooled samples per workload) on one host (AMD Ryzen 7
6800H, Linux 7.0.0-28-generic x86-64). Results are workload-scoped:

- **Typed/scalar APIs:** scalar writes 8.8–83.0× faster (median 18.98×); scalar
  reads 10.5–58.6× faster (median 22.95×); `BinaryReader` 11.3–26.0× faster
  (median 16.98×); `BinaryWriter` median 10.60× overall, with scalar/record
  construction 3.2–93.1× faster.
- **Format API:** reusable `StructFormat.pack` median 0.98× (0.03–3.08×) and
  reusable `StructFormat.unpack` median 0.69× (0.03–1.52×); reusable
  `pack_into` is 1.40–1.93× faster. Module-level `pack`/`unpack` are slower
  (median 0.52×/0.37×) because formats are parsed on every call.
- **Measured regressions:** bulk `write_bytes` is 1.37–1.75 GB/s vs CPython
  4.54–21.55 GB/s (0.08–0.30×); `>4096s` string fields are ~0.03× CPython due
  to byte-at-a-time copies; numeric format `unpack` is 0.53–0.79×.
- **Overall:** Mojo was faster on 90 of 137 workloads and CPython on 47.
- **Memory (process-level peak RSS, full dataset):** Mojo 69,200 KiB vs
  CPython 70,312 KiB; this is not a per-workload or allocator comparison.

No native library optimization was applied in Phase 5. The full methodology,
tables, scaling analysis, memory probe, and limitations are in
[`benchmarks/PERFORMANCE_REPORT.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/struct/benchmarks/PERFORMANCE_REPORT.md).

## Known limitations

- Deferred features listed under Compatibility notes remain unimplemented in
  v0.1.0; native alignment, `n`/`N`/`P`, raw-byte formats, Python buffer
  protocol/memoryview integration, and dynamic Python coercion are not supported.
- Bulk byte copying and large string fields use per-byte loops and are slower
  than CPython; format-layer numeric unpack has per-field dispatch/allocation
  overhead.
- Eager `iter_unpack` materializes all records, increasing memory for large
  inputs compared with a lazy Python iterator.
- Benchmark numbers come from a shared laptop without CPU pinning/frequency
  control; many short workloads show run-to-run variation, and no 1,000,000-record
  stress tier was measured. They are not universal performance guarantees.
- Pixi CLI was unavailable in the development environment: `pixi.toml` is
  present, but no `pixi.lock` was generated or validated. No standalone package
  or binary artifact is published; the release lives as source in the monorepo.
- Write benchmark/compile-time metadata and toolchain versions are recorded in
  `benchmarks/results/baseline.json`; rerunning on another host will produce
  different absolute timings with the same deterministic inputs.

## Links

- [Struct README](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/struct/README.md)
- [Changelog](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/struct/CHANGELOG.md)
- [Compatibility matrix](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/struct/docs/compatibility-matrix.md)
- [Implementation notes](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/struct/IMPLEMENTATION_NOTES.md)
- [Benchmark report](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/struct/benchmarks/PERFORMANCE_REPORT.md)
- [Release checklist](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/struct/RELEASE_CHECKLIST.md)
- [Third-party notices](https://github.com/adarshsoloman/pyromojo/blob/main/THIRD_PARTY_NOTICES.md)
- [Repository license](https://github.com/adarshsoloman/pyromojo/blob/main/LICENSE)

## License and attribution

PyroMojo implementation code is **Apache-2.0**. CPython 3.12.3's
standard-library `struct` is licensed under PSF-2.0 and is used only as a
behavioral reference for tests and comparison; no CPython source code and no
third-party Mojo implementation are copied or redistributed by this library.
See [`THIRD_PARTY_NOTICES.md`](https://github.com/adarshsoloman/pyromojo/blob/main/THIRD_PARTY_NOTICES.md).
