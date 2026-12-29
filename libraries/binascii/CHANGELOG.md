# Changelog

All notable changes to the `binascii` native Mojo port will be documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and
[Semantic Versioning](https://semver.org/).

## [binascii-v0.1.0] — 2026-12-29 (released)

Initial native Mojo implementation of the approved v0.1.0 surface of CPython
3.12.3's `binascii` module, verified differentially against the exact CPython
3.12.3 oracle and benchmarked on 152 workloads. Released 2026-12-29 as source
tag `binascii-v0.1.0` plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/binascii-v0.1.0>;
published 2026-12-29T18:16:09Z UTC).

### Added

- **Native Mojo package** (`libraries/binascii/mojo/mojo_binascii/`) with public
  exports in `__init__.mojo`:
  - **Constants:** `MAX_OUTPUT_BYTES = 1073741824` (1 GiB logical output
    guard), `MAX_UU_BYTES = 45`.
  - **UU:** `a2b_uu`, `b2a_uu` (`backtick = False`).
  - **Base64:** `a2b_base64` (`strict_mode = False`), `b2a_base64`
    (`newline = True`).
  - **Quoted-printable:** `a2b_qp` (`header = False`), `b2a_qp`
    (`quotetabs = False`, `istext = True`, `header = False`).
  - **Hexadecimal:** `a2b_hex`, `b2a_hex`, `hexlify`, `unhexlify`; optional
    single-byte `sep: Optional[UInt8]` and `bytes_per_sep: Int = 1` with
    positive/negative grouping and C-int range validation.
  - **Checksums:** `crc32(data, crc: UInt32 = 0) -> UInt32`,
    `crc_hqx(data, crc: UInt16) -> UInt16`.
- **Binary-safe typed API:** borrowed `Span[UInt8, _]` inputs, owned
  `List[UInt8]` outputs, and `UInt32`/`UInt16` checksum results. All byte
  values `0x00`–`0xFF`, embedded NUL bytes, and invalid UTF-8 sequences are
  preserved; arbitrary binary data never passes through Mojo `String` or
  Unicode conversion. No Python runtime, CPython FFI, or `std.base64`
  dependency is used.
- **CPython 3.12.3 quirks reproduced and tested:** UU empty input → 32 NUL
  bytes, UU length formula `(byte + 224) & 63`, lax UU trailing-byte
  handling, Base64 permissive skipping and strict membership/ordering checks,
  unchecked Base64 pad bits, `Incomplete` never raised, quoted-printable
  lenient escape/`=\r`/header semantics and all eight `quotetabs`/`istext`/
  `header` option combinations, hex odd-length precedence over invalid digits,
  signed `bytes_per_sep` grouping, and exact CRC-32/CRC-HQX vectors and
  incremental semantics.
- **Deterministic Mojo error categories:** `alphabet:`, `padding:`, `length:`,
  `overflow:`, `size:`, and internal `buffer:` prefixes instead of Python
  exception classes. Python `binascii.Error`/`Incomplete` classes are not
  exported; `Incomplete` had no raise path in probed CPython 3.12.3 behavior.
- **Checked arithmetic and resource guards:** checked multiply/add/ceil
  helpers, allocation-size validation before `List[UInt8]` allocation, bounds-
  checked byte access, and explicit `bytes_per_sep` C-int range checks. The
  1 GiB guard bounds tracked logical output bytes, not process RSS.
- **Native Mojo tests:** seven executables (`test_hex`, `test_base64`, `test_uu`,
  `test_quoted_printable`, `test_checksum`, `test_errors`, `test_safety`), 35
  tests, covering empty/single/all-256-byte inputs, binary round trips, known
  vectors, error categories, numeric boundaries, and safety helpers.
- **Python test infrastructure:** private framed CLI built from the native
  package, five pytest smoke tests, deterministic golden corpus (6,920 cases
  across five categories) with drift check, pinned CPython 3.12.3 oracle, live
  differential runner, exhaustive single-byte (5,888) and ordered two-byte
  (1,507,328) coverage, deterministic three-byte partition (62,192; full 16.7M
  space not exhausted), randomized (4,800 across four seeds), metamorphic
  (960), adversarial (1,242 + 10 CLI framing) suites, and machine-readable
  reports.
- **Benchmark harness and results:** 152 deterministic correctness-gated
  workloads across all 12 functions/aliases, five operand sizes (16 B–1 MiB;
  UU capped at 45 B per call), and five data patterns; shared CPython-generated
  dataset (5,679,002 bytes, SHA-256
  `070c8992e22d891eba347bef265a0077f0aa181341f340fc392df5f9e5a627f0`);
  baseline and optimized result documents with byte-exact 152/152 validation.
- **Documentation:** Phase 1 design artifacts, Phase 2 implementation/error
  documentation, Phase 3 compatibility report and matrix, Phase 4 code review
  and findings, Phase 5 performance and optimization reports, and Phase 6
  release documentation.

### Changed

- **CRC-32 lookup table (Phase 5):** replaced per-call dynamic table
  construction with an immutable `comptime StaticTuple[UInt32, 256]` table
  generated from the reflected polynomial `0xEDB88320`. 16 B batch latency
  improved from 160.81 ns to 12.92 ns (12.44× Mojo; CPython/Mojo speedup 0.56×
  → 6.91×), with smaller gains at 256 B–1 MiB. API, error behavior, ownership,
  and checksum semantics are unchanged; `crc_hqx` is untouched.
- **Release integration (Phase 6):** added the library to root `README.md`,
  `THIRD_PARTY_NOTICES.md`, `pixi.toml`, `scripts/run_all_tests.py`, and
  `scripts/run_library_tests.py`; library `pixi.toml` `test` task delegates to
  `scripts/run_library_tests.py binascii`.

### Known limitations

- Compatibility is scoped to the tested CPython 3.12.3 behavior within the
  documented typed v0.1.0 API; there is no claim of full CPython `binascii`
  compatibility or drop-in replacement behavior.
- No Python `str`/buffer protocol/non-contiguous memoryview inputs; no Python
  exception classes or exact Python exception messages; no Latin-1 `str`
  separator quirk; no arbitrary-int CRC masking/type coercion.
- Historical HQX functions (`a2b_hqx`, `b2a_hqx`, `rledecode_hqx`,
  `rlecode_hqx`) are absent from CPython 3.12.3 and are not implemented.
- The complete 16,777,216-input three-byte space was not exhausted; a
  deterministic 2,704-input partition was used.
- Benchmark results are single-host and workload-scoped; CPython remains faster
  in bulk for hex, Base64, CRC-32 at ≥256 B, and most quoted-printable
  workloads. A 1 GiB logical output limit does not guarantee a process RSS
  ceiling or general denial-of-service immunity.
- Pixi CLI is unavailable in the development environment; no Pixi lockfile,
  solve/install, or Pixi task execution validation is claimed.
- No standalone package artifact (wheel/Conda/`.mojopkg`) is produced; v0.1.0
  is a source release inside the PyroMojo monorepo.

### License

Apache-2.0 for PyroMojo code; CPython 3.12.3 `binascii` is a PSF-2.0 behavioral
reference only. See [`THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md) and
[`docs/LICENSING_PROVENANCE.md`](docs/LICENSING_PROVENANCE.md).
