# PyroMojo binascii v0.1.0

**Release status:** Published 2026-12-29 (2026-12-29T18:16:09Z UTC) as
source tag `binascii-v0.1.0` and source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/binascii-v0.1.0>).
Tag: `binascii-v0.1.0` · Title: `PyroMojo binascii v0.1.0` · Release type:
initial stable source release · Repository:
<https://github.com/adarshsoloman/pyromojo>.

## Overview

PyroMojo binascii is an independent native Mojo implementation of the approved
v0.1.0 surface of CPython 3.12.3's `binascii` module. It provides UU, Base64,
quoted-printable, and hexadecimal byte codecs plus CRC-32 and CRC-HQX
checksums in a self-contained package under
`libraries/binascii/mojo/mojo_binascii/`. It does not invoke Python at runtime,
use CPython FFI, copy CPython/third-party implementation code, or depend on
another library.

This is a source release inside the PyroMojo monorepo; no standalone package
artifact (wheel/Conda/`.mojopkg`) is published for v0.1.0. Compatibility is
deliberately scoped to the approved typed API and documented limitations; this
is **not** full CPython `binascii` compatibility.

## Public API

Package: `mojo_binascii` (`libraries/binascii/mojo/mojo_binascii/`). Exports
from `__init__.mojo`:

- **Constants:** `MAX_OUTPUT_BYTES = 1073741824`, `MAX_UU_BYTES = 45`.
- **UU:** `a2b_uu`, `b2a_uu(data, backtick=False)`.
- **Base64:** `a2b_base64(data, strict_mode=False)`,
  `b2a_base64(data, newline=True)`.
- **Quoted-printable:** `a2b_qp(data, header=False)`,
  `b2a_qp(data, quotetabs=False, istext=True, header=False)`.
- **Hexadecimal:** `a2b_hex`, `b2a_hex`, `hexlify` (optional single-byte
  `sep: Optional[UInt8]`, `bytes_per_sep: Int = 1`), `unhexlify`.
- **Checksums:** `crc32(data, crc=0) -> UInt32`,
  `crc_hqx(data, crc) -> UInt16`.

Inputs are borrowed `Span[UInt8, _]` spans; codec outputs are owned
`List[UInt8]` lists; checksums return `UInt32`/`UInt16`. All byte values
`0x00`–`0xFF` and embedded NUL bytes are preserved; arbitrary binary data never
passes through Unicode conversion. No Python runtime, FFI, or `std.base64`
dependency is used.

## Compatibility and validation

- Oracle: exact CPython 3.12.3 `binascii` at `/usr/bin/python3.12` (PSF-2.0;
  behavioral reference only, never a runtime dependency).
- Golden corpus: **6,920 / 6,920** cases (drift check: 5/5 files clean).
- Curated live differential: **6,920 / 6,920**.
- Exhaustive single-byte: **5,888 / 5,888** (256 values × 23 configurations).
- Exhaustive ordered two-byte: **1,507,328 / 1,507,328** (65,536 pairs × 23
  configurations).
- Deterministic three-byte partition: **62,192 / 62,192** (2,704 triples × 23
  configurations). The complete 16,777,216-input three-byte space was **not**
  exhausted.
- Randomized differential: **4,800 / 4,800** (four fixed seeds).
- Metamorphic properties: **960 / 960** assertions.
- Adversarial: **1,242 / 1,242** cases and **10 / 10** private-CLI framing
  checks.
- In-scope mismatches: **0**.
- Phase 4 independent review: 232,279 additional edge-case probes matched
  CPython 3.12.3 (0 mismatches; not part of Phase 3 counts).

### CPython quirks and intentional deviations

Preserved quirks include UU empty input → 32 NUL bytes, the observed UU length
formula, lax UU trailing bytes, Base64 permissive/strict state machines,
unchecked Base64 pad bits, `Incomplete` never raised, quoted-printable
lenient escape/`=\r`/header/option behavior, hex odd-length precedence, signed
`bytes_per_sep` grouping, and exact CRC vectors/incremental semantics.

Intentional typed deviations: no Python `str`/buffer protocol/non-contiguous
memoryview inputs; no Python exception classes or exact Python messages
(deterministic Mojo error categories `alphabet:`, `padding:`, `length:`,
`overflow:`, `size:`, internal `buffer:` instead); no Latin-1 `str`
separator; no arbitrary-int CRC masking/coercion; historical HQX functions are
absent from CPython 3.12.3 and not implemented.

## Performance summary

152 deterministic, correctness-gated workloads (5,679,002-byte dataset,
SHA-256
`070c8992e22d891eba347bef265a0077f0aa181341f340fc392df5f9e5a627f0`; 5 runs;
152/152 byte-exact vs CPython 3.12.3 before timing; speedup = CPython median ÷
Mojo median, >1 means Mojo faster):

- Family medians: hex 0.33×, base64 0.31×, UU 3.20×, quoted-printable 0.78×,
  checksum 1.00×.
- CPython is faster in bulk for hex, Base64, CRC-32 at ≥256 B, and most
  quoted-printable workloads. Mojo is faster for UU encoding (3.2–4.3×) and
  most 16-byte operands; CRC-HQX and large quoted-printable encode are near
  parity.
- Phase 5 replaced per-call CRC-32 table construction with an immutable
  `comptime StaticTuple` table: 16 B batch latency 160.81 ns → 12.92 ns
  (12.44× Mojo; vs CPython 0.56× → 6.91×). API and CRC semantics unchanged.

These are single-host, workload-scoped measurements, not universal speedup
claims. Full methodology and tables:
[`docs/PERFORMANCE.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/docs/PERFORMANCE.md)
and
[`benchmarks/results/optimized_tables.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/benchmarks/results/optimized_tables.md).

## Known limitations

- Compatibility is validated only for the tested CPython 3.12.3 behavior
  within the documented v0.1.0 typed API; no full CPython compatibility or
  drop-in replacement is claimed.
- The full three-byte input space is not exhausted (deterministic partition
  only).
- `MAX_OUTPUT_BYTES` is a logical output guard, not a process RSS ceiling or a
  denial-of-service immunity claim.
- Pixi CLI was unavailable in the development environment; no Pixi lockfile,
  solve/install, or Pixi task execution validation is claimed.
- No standalone distribution artifact (wheel/Conda/`.mojopkg`) is produced.

## Toolchain

- Mojo **1.2.0 (`2016d0cd`)** at `.pixi/envs/default/bin/mojo` (system `mojo`
  never used).
- CPython **3.12.3** oracle at `/usr/bin/python3.12`.
- Python **3.13.14** driver at `.venv/bin/python` (tests/orchestration only).
- Ruff **0.17.4**.
- Platform: Ubuntu 24.04.5 LTS, Linux x86-64, AMD Ryzen 7 6800H (16 logical
  CPUs), ~14 GiB RAM.

## License and provenance

- **PyroMojo implementation:** Apache-2.0.
- **Behavioral reference:** CPython 3.12.3 standard-library `binascii`
  (PSF-2.0), tests/behavioral comparison only; no CPython source vendored or
  copied.
- Golden corpus, probe results, and benchmark results are derived data recorded
  from observed CPython 3.12.3 behavior or pinned-toolchain runs; the generated
  benchmark dataset is gitignored and regenerated deterministically.
- Full notices:
  [`THIRD_PARTY_NOTICES.md`](https://github.com/adarshsoloman/pyromojo/blob/main/THIRD_PARTY_NOTICES.md).

## Documentation

- [Library README](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/README.md)
- [Implementation](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/docs/IMPLEMENTATION.md)
- [Compatibility matrix](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/docs/COMPATIBILITY_MATRIX.md)
- [Errors](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/docs/ERRORS.md)
- [Performance](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/docs/PERFORMANCE.md)
- [Optimization report](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/docs/OPTIMIZATION_REPORT.md)
- [Changelog](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/CHANGELOG.md)
- [Release notes](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/RELEASE_NOTES.md)
- [Release checklist](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/docs/RELEASE_CHECKLIST.md)
- [Phase 6 report](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/binascii/docs/PHASE_6_REPORT.md)
