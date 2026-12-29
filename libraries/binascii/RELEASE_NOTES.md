# PyroMojo binascii v0.1.0

**Release status:** Published 2026-12-29 (2026-12-29T18:16:09Z UTC) as source
tag `binascii-v0.1.0` plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/binascii-v0.1.0>; no
assets uploaded). See [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md)
for verified publication details.

## Overview

PyroMojo binascii is an independent native Mojo implementation of the approved
v0.1.0 surface of CPython 3.12.3's `binascii` standard-library module. It
provides UU, Base64, quoted-printable, and hexadecimal byte codecs plus CRC-32
and CRC-HQX checksums in a self-contained package under
`libraries/binascii/mojo/mojo_binascii/`.

It does not invoke Python at runtime, use CPython FFI, copy CPython or
third-party implementation code, or depend on another library. Compatibility
claims are deliberately scoped to the documented v0.1.0 typed API and
limitations; this is **not** full CPython `binascii` compatibility.

## Key features

- Native Mojo byte operations over borrowed `Span[UInt8, _]` inputs with owned
  `List[UInt8]` outputs; checksums return `UInt32` (`crc32`) and `UInt16`
  (`crc_hqx`).
- All byte values `0x00`–`0xFF`, embedded NUL bytes, and invalid UTF-8 input
  are preserved; no arbitrary binary data passes through `String` or Unicode
  conversion.
- CPython 3.12.3 quirks reproduced and tested, including UU empty input → 32
  NUL bytes, the UU length formula, Base64 permissive/strict state machines,
  quoted-printable option combinations and `=\r`/header behavior, hex
  odd-length error precedence and signed separator grouping, and exact CRC
  vectors/incremental semantics.
- Deterministic Mojo error categories (`alphabet:`, `padding:`, `length:`,
  `overflow:`, `size:`, internal `buffer:`) rather than Python exception
  classes; `binascii.Error`/`Incomplete` are not exported.
- Checked output-size arithmetic, bounds-checked byte access, C-int range
  validation for `bytes_per_sep`, and a 1 GiB logical output guard
  (`MAX_OUTPUT_BYTES = 1073741824`; `MAX_UU_BYTES = 45`).
- Immutable `comptime StaticTuple[UInt32, 256]` CRC-32 lookup table (Phase 5
  optimization), preserving API and checksum semantics.

## Supported public API

Exports from `mojo_binascii` (`libraries/binascii/mojo/mojo_binascii/__init__.mojo`):

- **Constants:** `MAX_OUTPUT_BYTES = 1073741824`, `MAX_UU_BYTES = 45`.
- **UU:** `a2b_uu(data)`, `b2a_uu(data, backtick=False)`.
- **Base64:** `a2b_base64(data, strict_mode=False)`,
  `b2a_base64(data, newline=True)`.
- **Quoted-printable:** `a2b_qp(data, header=False)`,
  `b2a_qp(data, quotetabs=False, istext=True, header=False)`.
- **Hexadecimal:** `a2b_hex(data)`, `b2a_hex(data, sep=None, bytes_per_sep=1)`,
  `hexlify(data, sep=None, bytes_per_sep=1)`, `unhexlify(data)`.
- **Checksums:** `crc32(data, crc=0) -> UInt32`,
  `crc_hqx(data, crc) -> UInt16`.

`sep` is `Optional[UInt8]` (`None` means no separator). Inputs are
`Span[UInt8, _]`; outputs are owned `List[UInt8]`. For text-only callers,
`String.as_bytes()` can supply UTF-8/ASCII bytes explicitly; binary results
remain `List[UInt8]` and must not be round-tripped through UTF-8.

## Compatibility scope

- **Oracle:** exact CPython 3.12.3 `binascii` at `/usr/bin/python3.12`
  (PSF-2.0; behavioral reference only).
- **Validated claim:** validated compatibility with tested CPython 3.12.3
  behavior within the documented v0.1.0 typed API.
- **Differential results (Phase 3):** golden corpus 6,920/6,920 (drift 5/5
  files clean); curated live differential 6,920/6,920; exhaustive single-byte
  5,888/5,888; exhaustive ordered two-byte 1,507,328/1,507,328; deterministic
  three-byte partition 62,192/62,192; randomized 4,800/4,800 (four fixed
  seeds); metamorphic 960/960 assertions; adversarial 1,242/1,242 cases plus
  10/10 CLI framing checks; **0 in-scope mismatches**.
- **Coverage qualification:** the complete 16,777,216-input three-byte space was
  **not** exhausted; a deterministic 2,704-input partition was used. Phase 4
  ran 232,279 additional independent edge-case probes (0 mismatches; not part
  of Phase 3 counts).
- **Intentional typed deviations:** no Python `str`/buffer protocol/
  non-contiguous memoryview parity; no Python exception classes or exact
  Python exception messages; no Latin-1 `str` separator; no arbitrary-int CRC
  masking/coercion; `Incomplete` is not exported and never raised by probed
  CPython 3.12.3 paths; historical HQX functions are absent from CPython
  3.12.3 and not implemented.

## Known limitations

- The typed API is not a drop-in replacement for Python `binascii`; callers
  must adapt ownership/type conventions.
- `MAX_OUTPUT_BYTES` is a logical output-size guard, not a process RSS ceiling
  or a claim of denial-of-service immunity.
- Large-input performance remains slower than CPython for hex, Base64, CRC-32
  at ≥256 B, and most quoted-printable workloads (see below).
- Pixi CLI is unavailable in the development environment (`pixi: not found`);
  the manifest follows repository conventions, but no Pixi solve/install/lock
  or task execution validation is claimed.
- No standalone wheel/Conda/`.mojopkg` distribution artifact exists; v0.1.0 is
  a source release inside the PyroMojo monorepo.

## Performance summary

Correctness-gated benchmarks on 152 deterministic workloads (5,679,002-byte
dataset, SHA-256
`070c8992e22d891eba347bef265a0077f0aa181341f340fc392df5f9e5a627f0`; 5 runs;
152/152 byte-exact vs CPython 3.12.3 before timing; speedup = CPython median ÷
Mojo median, >1 means Mojo faster):

| Family | Workloads | Median speedup | Notes |
|---|---:|---:|---|
| hex | 45 | 0.33× | CPython C faster in bulk; Mojo faster at 16 B |
| base64 | 28 | 0.31× | CPython C faster in bulk; Mojo faster at 16 B |
| uu | 13 | 3.20× | Mojo faster for encode; 45 B payload cap |
| quoted_printable | 46 | 0.78× | Mojo faster at 16 B; parity near 1× for large encode |
| checksum | 20 | 1.00× | CRC-HQX parity; CRC-32 fixed overhead optimized |

The Phase 5 CRC-32 table change improved 16 B batch latency from 160.81 ns to
12.92 ns (12.44× Mojo; vs CPython 0.56× → 6.91×). These are single-host,
workload-scoped measurements, not universal performance claims. Full tables:
[`docs/PERFORMANCE.md`](docs/PERFORMANCE.md) and
[`benchmarks/results/optimized_tables.md`](benchmarks/results/optimized_tables.md).

## Toolchain requirements (verified)

| Component | Value |
|---|---|
| Mojo | 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` — 3.12.3 |
| Python driver | `.venv/bin/python` — 3.13.14 (tests/orchestration only) |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, Linux x86-64; AMD Ryzen 7 6800H, 16 logical CPUs, ~14 GiB RAM |
| Pixi CLI | unavailable (`pixi: not found`) |

The system `mojo` executable is never used. Python 3.13 is never used as the
compatibility oracle.

## Testing commands

From the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/binascii/tests/run_tests.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/binascii/tests/python/run_phase3.py
/usr/bin/python3.12 libraries/binascii/tests/python/generate_golden.py --check
```

Expected baseline: 35 native Mojo tests, 5 Python smoke tests, and the Phase 3
suite counts listed above.

## Documentation

- [`README.md`](README.md) — overview, quick start, API, tests, benchmarks.
- [`docs/IMPLEMENTATION.md`](docs/IMPLEMENTATION.md) — architecture, algorithms,
  ownership, error model, resource limits, and release metadata.
- [`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md) — per-function
  compatibility and deviations.
- [`docs/ERRORS.md`](docs/ERRORS.md) — deterministic error categories.
- [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md) — benchmark methodology and
  results.
- [`docs/OPTIMIZATION_REPORT.md`](docs/OPTIMIZATION_REPORT.md) — CRC-32
  optimization and rejected/deferred candidates.
- [`docs/PHASE_1_REPORT.md`](docs/PHASE_1_REPORT.md) through
  [`docs/PHASE_6_REPORT.md`](docs/PHASE_6_REPORT.md) — phase history.
- [`CHANGELOG.md`](CHANGELOG.md) — release changelog.

## License and provenance

- **PyroMojo implementation code:** Apache-2.0 (root [`LICENSE`](../../LICENSE)).
- **Behavioral reference:** CPython 3.12.3 standard-library `binascii`
  (PSF-2.0), used only for tests and behavioral/differential comparison; no
  CPython source code is vendored or copied.
- **Derived data:** golden corpus files, probe results, and benchmark results
  are derived from observed CPython 3.12.3 behavior or pinned-toolchain runs;
  the generated benchmark dataset `benchmarks/datasets/workloads.bin` is
  gitignored and regenerated deterministically.
- **Full notices:** root [`THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md).
