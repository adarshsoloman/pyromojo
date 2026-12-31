# Changelog

All notable changes to the `hashlib` native Mojo port will be documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and
[Semantic Versioning](https://semver.org/).

## [hashlib-v0.1.0] — 2026-12-31 (released)

Initial native Mojo implementation of the approved v0.1.0 surface of CPython
3.12.3's `hashlib` digest/XOF module, verified differentially against the exact
CPython 3.12.3 oracle and benchmarked on 584 workloads. Released 2026-12-31 as
source tag `hashlib-v0.1.0` (tag object
`010c08d3c0c9a9028107be5c393d38a6cabe4f25`, release commit
`7d4cd405096d124591ee8e30b9cca0acb3de6f99`) plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0>;
published 2026-12-31T09:17:00Z UTC, 0 assets).

### Added

- **Native Mojo package** (`libraries/hashlib/mojo/mojo_hashlib/`) with public
  exports in `__init__.mojo`:
  - **Algorithms (16):** MD5, SHA-1, SHA-224, SHA-256, SHA-384, SHA-512,
    SHA-512/224, SHA-512/256 (`new()` and `algorithms_available()`),
    SHA3-224, SHA3-256, SHA3-384, SHA3-512, SHAKE-128, SHAKE-256, BLAKE2b,
    and BLAKE2s.
  - **Public API:** `Hash`, `md5`, `sha1`, `sha224`, `sha256`, `sha384`,
    `sha512`, `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`, `shake_128`,
    `shake_256`, `blake2b`, `blake2s`, `new`, `algorithms_guaranteed`,
    `algorithms_available`, `Blake2bOptions`, `Blake2sOptions`.
  - **Constants:** `MAX_OUTPUT_BYTES = 1073741824`, `BLAKE2B_*` and
    `BLAKE2S_*` parameter bounds.
- **Hash object:** `update()`, `digest()`, `hexdigest()`, `copy()`, `name`,
  `digest_size`, and `block_size` with value semantics and independent state
  copying; digest/finalization preserves the original hash state.
- **Incremental hashing:** fixed-size state and block buffer supporting
  arbitrary update chunking without input-proportional allocation; borrowed
  input spans are never retained after `update()` returns.
- **SHAKE variable-length output:** explicit non-negative output length,
  zero-length output, deterministic repeated calls, and a pre-allocation
  `MAX_OUTPUT_BYTES` guard.
- **BLAKE2b/BLAKE2s parameters:** typed `Blake2bOptions`/`Blake2sOptions` with
  `digest_size`, `key`, `salt`, `person`, `fanout`, `depth`, `leaf_size`,
  `node_offset`, `node_depth`, `inner_size`, and `last_node`; keyed hashing,
  salt/personalization, custom digest lengths, and tree parameters.
- **Algorithm name resolution:** explicit CPython-compatible alias table in
  `new()`; `algorithms_guaranteed()` returns 14 names and
  `algorithms_available()` returns 16 names.
- **Deterministic error model:** Mojo `Error` categories with `algorithm:`,
  `value:`, `overflow:`, `length:`, `size:`, and `buffer:` prefixes instead
  of Python exception classes.
- **Native Mojo tests:** 44 tests across seven executables (`test_md5`,
  `test_sha1`, `test_sha2`, `test_sha3`, `test_blake2`, `test_api`,
  `test_safety`), plus 4 Python smoke tests.
- **CPython 3.12.3 differential validation:** 5,190 cases — 5,181 passed,
  9 documented expected scope/typed deviations, 0 failures — including 300
  deterministic randomized cases and 4/4 SHAKE guard checks.
- **Official known-answer vectors:** 59/59 vectors from RFC 1321 (MD5),
  FIPS 180-4 (SHA-1/SHA-2, including SHA-512/t), FIPS 202 (SHA-3 and SHAKE),
  and RFC 7693 (BLAKE2b/BLAKE2s).
- **Benchmark harness and results:** native Mojo and CPython 3.12.3 drivers,
  deterministic 584-workload dataset, 3 independent runs per implementation,
  raw and summary JSON results, regression checker, and generated Phase 5
  report.
- **Documentation:** README, API scope, architecture, compatibility matrix,
  errors, security analysis, Phase 1–5 reports, Phase 6 release report,
  release checklist, changelog, release notes, and library-local third-party
  notice.

### Performance (v0.1.0 baseline)

Host-specific benchmark results on the pinned environment (AMD Ryzen 7 6800H,
Mojo 1.2.0, CPython 3.12.3 with OpenSSL 3.0.13; 584 workloads × 3 runs, all
outputs validated against CPython):

- CPython's OpenSSL-backed implementation outperformed the scalar Mojo
  implementation for all 16 algorithms at 1 MiB one-shot hashing; the median
  CPython/Mojo latency ratio was 0.04× (range 0.02×–0.17×).
- Mojo was faster for small-input MD5/SHA-1/SHA-224/SHA-256 one-shot cases
  (0 B and 16 B), empty hash construction across all 16 algorithms
  (2.52×–6.70×), `copy()` (30 ns vs 156–185 ns), and 1-byte incremental
  updates for 14/16 algorithms.
- No production optimization was applied in Phase 5; bottlenecks and future
  optimization opportunities are documented in
  [`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md).
- These are single-host, workload-scoped measurements and are not universal
  performance claims.

### Compatibility and scope decisions

- Excluded from v0.1.0: `pbkdf2_hmac()`, `scrypt()`, `file_digest()`.
- Excluded host/OpenSSL-dependent algorithms: `md5-sha1`, `ripemd160`, `sm3`.
- Inputs are borrowed `Span[UInt8, _]` values; Python `str`, arbitrary Python
  buffer-protocol objects, and Python exception classes are not supported.
- BLAKE2 option fields are typed: `node_offset` is `UInt64` (`last_node` is
  `Bool`), so negative `node_offset` values are not representable.
- Errors use deterministic Mojo `Error` prefixes rather than Python exception
  identities.
- SHAKE and hexadecimal output are bounded by the logical
  `MAX_OUTPUT_BYTES = 1073741824` guard; this is not a process memory ceiling
  and not a complete DoS guarantee.
- `usedforsecurity` is accepted as a typed compatibility no-op; no FIPS mode
  is implemented.
- MD5 and SHA-1 are collision-broken legacy algorithms provided only for
  compatibility. No constant-time or secure-erasure guarantee is claimed.

### Distribution

- **Source release only** in the PyroMojo monorepository. No standalone
  Python wheel, Conda package, or `.mojopkg` artifact is published for v0.1.0.
- No external runtime cryptographic dependency, OpenSSL FFI binding, or
  third-party Mojo crypto implementation is used.

### Documentation and provenance

- License: Apache-2.0 for PyroMojo code (root [`LICENSE`](../../LICENSE)).
- CPython 3.12.3 is a PSF-2.0 behavioral reference only; no CPython source code
  was copied or vendored. See
  [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
- Algorithm specifications and vector sources: RFC 1321, FIPS 180-4, FIPS 202,
  and RFC 7693.
