# Changelog

All notable changes to the `struct` native Mojo port will be documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and
[Semantic Versioning](https://semver.org/).

## [struct-v0.1.0] — 2026-12-18 (release candidate; pending publication)

Initial native Mojo implementation of a documented subset of CPython 3.12.3's
`struct` binary packing and unpacking functionality, verified against the exact
CPython 3.12.3 oracle and benchmarked on 137 workloads.

### Added

- **Scalar codec** (`mojo/mojo_struct/codec.mojo`) — checked buffer-range
  helper, explicit little/big-endian integer encoding, binary16/binary32
  conversion with CPython-compatible finite-overflow checks, binary16/32/64
  bit widening, and append/read/write bit helpers.
- **Typed binary layer** (`writer.mojo`, `reader.mojo`) — `BinaryWriter`
  (owned `List[UInt8]`, explicit `Endian`, all integer/float widths, bool,
  bytes, zero padding, `reset`), `BinaryReader` (owned moved-in list, cursor,
  checked reads, `seek`, `remaining`, `is_at_end`, `reset`), and stateless
  `read_*_at` / `write_*_at` helpers over borrowed `Span` buffers.
- **Tagged value model** (`value.mojo`) — `StructValue` with `SV_INT`,
  `SV_UINT`, `SV_FLOAT`, `SV_BOOL`, `SV_BYTES`; checked constructors,
  accessors, deep-copy/move/deinit semantics, and independent byte payloads.
- **Format compatibility layer** (`format.mojo`) — `FieldSpec`, reusable
  `StructFormat`, `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`, and
  eager `iter_unpack` for explicit standard prefixes `=`, `<`, `>`, `!` and
  format codes `x c b B ? h H i I l L q Q e f d s p` (standard sizes, no
  alignment).
- **Safety and error handling** — pre-access bounds validation, checked
  repeat-count/size arithmetic, validate-before-mutate `pack_into`, cursor
  preservation on failed reads, deterministic `format:`/`value:`/`buffer:`/
  `offset:`/`size:` Mojo `Error` categories, and a native 1 GiB `pack`
  allocation guard (`MAX_PACK_BYTES`).
- **Tests and differential harness** — 28 native Mojo tests across
  `tests/mojo/`, a framed Mojo CLI, independent CPython 3.12.3 reference
  runner, 36 pytest tests, 213 golden vectors, 4,000 seeded randomized
  differential cases (9 categories with distinct seeds), and error-contract
  tests.
- **Benchmarks** — deterministic 137-workload Mojo-vs-CPython 3.12.3 benchmark
  suite with a mandatory correctness-validation gate, raw samples, generated
  tables, process-level peak RSS probe, and performance report
  (`benchmarks/PERFORMANCE_REPORT.md`, `benchmarks/results/`).
- **Release documentation** — finalized README, `docs/RELEASE_NOTES_v0.1.0.md`,
  and `RELEASE_CHECKLIST.md`.

### Compatibility

- Supported behavior targets CPython 3.12.3 standard modes `=`, `<`, `>`, `!`
  with standard sizes and no native alignment. Native `@`/unprefixed formats
  and native-only `n`/`N`/`P` are deferred and rejected deterministically.
- Intentional deviations documented in
  [`docs/compatibility-matrix.md`](docs/compatibility-matrix.md): Mojo `Error`
  categories instead of Python exceptions; eager `iter_unpack`; negative
  offsets rejected; `0p` empty-bytes/no-write behavior; 1 GiB `pack` guard;
  `String`-only format input; mutable-`Span` writable buffers; no Python buffer
  protocol/memoryview or dynamic coercion; additive `FieldSpec` metadata; NaN
  payload caveat; no `Struct` identity/cache semantics or global parse cache.
- Field semantics match CPython for supported inputs: `s`/`p` truncate, pad,
  and clamp as documented; `c`, `?`, `x`, and all integer widths use standard
  sizes and explicit endian conversion.

### Performance

- 137 workloads validated against CPython 3.12.3 before timing (5 warm-ups,
  7 samples/run, 3 runs = 21 pooled samples/workload on the recorded host).
- Mojo was faster on 90/137 workloads and CPython on 47. Scalar writes/reads
  were 8.8–83.0×/10.5–58.6× faster (medians 18.98×/22.95×), `BinaryReader`
  11.3–26.0×, and `BinaryWriter` scalar/record construction 3.2–93.1× faster.
  Module-level `pack`/`unpack` (median 0.52×/0.37×), numeric `unpack`
  (0.53–0.79×), bulk byte writes (0.08–0.30×), and 4096-byte `s` fields (~0.03×)
  were slower. No native optimization was applied in Phase 5; full results and
  limitations are in [`benchmarks/PERFORMANCE_REPORT.md`](benchmarks/PERFORMANCE_REPORT.md).

### Toolchain

- Mojo **1.2.0 (`2016d0cd`)** via `.pixi/envs/default/bin/mojo` with
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`.
- Behavioral oracle: CPython **3.12.3** at `/usr/bin/python3.12`.
- Host pytest/ruff driver: repository `.venv` Python; Ruff 0.17.4.
- Pixi CLI was unavailable; no `pixi.lock`, solve, install, or lockfile
  validation is claimed. A `pixi.toml` workspace manifest is present.

### License

- PyroMojo implementation code: Apache-2.0.
- Reference: CPython 3.12.3 standard-library `struct` (PSF-2.0), used only for
  behavioral validation and benchmarking. No CPython or third-party Mojo
  implementation source was copied. See [`../../THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md).
