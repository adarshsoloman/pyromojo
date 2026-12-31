# PyroMojo hashlib v0.1.0

**Release:** `hashlib-v0.1.0` — published 2026-12-31
(2026-12-31T09:17:00Z UTC) as source tag `hashlib-v0.1.0` plus source-only
GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0>;
0 assets attached). Release commit:
`7d4cd405096d124591ee8e30b9cca0acb3de6f99`; annotated tag object:
`010c08d3c0c9a9028107be5c393d38a6cabe4f25`.
**Repository:** <https://github.com/adarshsoloman/pyromojo>.
**Library directory:** `libraries/hashlib/` · **Mojo package:** `mojo_hashlib`.
**License:** Apache-2.0 (implementation); CPython 3.12.3 is a PSF-2.0
behavioral reference only.

## Overview

PyroMojo hashlib is an independent native Mojo implementation of the approved
v0.1.0 subset of CPython 3.12.3's `hashlib` module. It provides 16 fixed-output
digest algorithms, SHAKE variable-length XOFs, and BLAKE2b/BLAKE2s with typed
parameter options, all implemented natively in Mojo without OpenSSL FFI, Python
runtime calls, external cryptographic dependencies, or copied third-party
implementation code.

This is a **source release inside the PyroMojo monorepository**. No standalone
Python wheel, Conda package, or `.mojopkg` artifact is published for v0.1.0.
The implementation is deliberately scoped to the documented typed API and is
not a drop-in replacement for all CPython `hashlib` functionality.

## Supported algorithms

| Family | Algorithms |
| --- | --- |
| MD5 | `md5` |
| SHA-1 | `sha1` |
| SHA-2 | `sha224`, `sha256`, `sha384`, `sha512`, `sha512_224`, `sha512_256` |
| SHA-3 | `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512` |
| SHAKE | `shake_128`, `shake_256` |
| BLAKE2 | `blake2b`, `blake2s` |

`sha512_224` and `sha512_256` are reachable through `new()` and the
`algorithms_available()` metadata list. `algorithms_guaranteed()` returns the
14-name guaranteed set; `algorithms_available()` returns all 16 native names.

## Features

- **Public API:** `Hash`, constructors `md5`, `sha1`, `sha224`, `sha256`,
  `sha384`, `sha512`, `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`,
  `shake_128`, `shake_256`, `blake2b`, `blake2s`, plus `new`,
  `algorithms_guaranteed`, `algorithms_available`, `Blake2bOptions`, and
  `Blake2sOptions`.
- **Hash object:** `update()`, `digest()`, `hexdigest()`, `copy()`, `name`,
  `digest_size`, and `block_size`.
- **Incremental hashing:** stream updates through a fixed-size state and block
  buffer; one-shot and any valid incremental update sequence produce the same
  digest. Borrowed input spans are not retained after `update()` returns.
- **Digest semantics:** `digest()` and `hexdigest()` finalize a copy of the
  state and do not mutate the original hash object. Repeated calls are
  deterministic and updates after digest generation remain valid.
- **Independent copying:** `copy()` creates independent value-copied state;
  updating the original or copy does not affect the other.
- **SHAKE:** explicit output length for `digest(length)`/`hexdigest(length)`,
  including zero-length output, deterministic repeated calls, and pre-
  allocation rejection above `MAX_OUTPUT_BYTES = 1073741824`.
- **BLAKE2 options:** typed `digest_size`, `key`, `salt`, `person`, `fanout`,
  `depth`, `leaf_size`, `node_offset`, `node_depth`, `inner_size`, and
  `last_node`; keyed hashing, salt/personalization, custom digest sizes, and
  tree parameters are implemented and differentially tested.
- **Deterministic errors:** Mojo `Error` categories with `algorithm:`,
  `value:`, `overflow:`, `length:`, `size:`, and `buffer:` prefixes.

## Validation

- **44 native Mojo tests** across seven executables (`test_md5`, `test_sha1`,
  `test_sha2`, `test_sha3`, `test_blake2`, `test_api`, `test_safety`).
- **4 Python smoke tests** exercising the native implementation through the
  project test interface.
- **5,190 CPython 3.12.3 differential cases:** 5,181 passed, 9 documented
  expected scope/typed deviations, 0 failures.
- **300 deterministic randomized differential cases** (fixed seeds; included
  in the 5,190 total).
- **4/4 SHAKE output-guard checks.**
- **59/59 official known-answer vectors** from RFC 1321 (MD5), FIPS 180-4
  (SHA-1/SHA-2 including SHA-512/t), FIPS 202 (SHA-3/SHAKE), and RFC 7693
  (BLAKE2b/BLAKE2s).
- **584 benchmark workloads** (16 algorithms; one-shot 0 B–16 MiB, incremental
  chunk sizes 1 B–64 KiB, SHAKE output 0 B–1 MiB, BLAKE2 configurations,
  construction, copy, and repeated hashing) with exact-byte validation against
  CPython 3.12.3 before timing; 3 independent timing runs per implementation.
- Static validation: Ruff check/format, Python byte-compilation, JSON/TOML
  parsing, Markdown local-link validation, probe `--check` runs, and
  `git diff --check` all passed.

## Performance

Benchmark results are host-specific measurements from the pinned development
environment (AMD Ryzen 7 6800H, Mojo 1.2.0 `2016d0cd`, CPython 3.12.3 with
OpenSSL 3.0.13). On those 584 validated workloads × 3 runs:

- **CPython's OpenSSL-backed implementation outperformed the scalar Mojo
  implementation for all 16 algorithms at 1 MiB one-shot hashing.** The median
  CPython/Mojo latency ratio was **0.04×** (range 0.02×–0.17×).
- Mojo was faster for empty hash construction across all 16 algorithms
  (2.52×–6.70×), `copy()` (30 ns vs CPython medians of 156–185 ns), small-input
  MD5/SHA-1/SHA-224/SHA-256 cases at 0 B and 16 B, and 1-byte incremental
  updates for 14/16 algorithms where CPython per-update overhead dominates.
- SHAKE output throughput at 1 MiB output was 20.26 MB/s (Mojo) vs 583.74 MB/s
  (CPython). BLAKE2 configurations were effectively equal within each
  implementation at 1 MiB; keyed/default latency ratio was ~1.00×.
- No production optimization was applied in Phase 5. The measured bottlenecks
  and future optimization opportunities are documented in
  [`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md).

These ratios describe the reported benchmark environment and workload matrix.
They are not universal performance claims and do not imply a Mojo performance
advantage for bulk hashing.

## Compatibility limitations

- `pbkdf2_hmac()` and `scrypt()` are not implemented; `file_digest()` is not
  implemented.
- Host/OpenSSL-dependent algorithms `md5-sha1`, `ripemd160`, and `sm3` are not
  implemented.
- Inputs are borrowed `Span[UInt8, _]` values. Python `str`, arbitrary Python
  buffer-protocol objects, and Python exception classes are not supported;
  arbitrary binary data never passes through Unicode conversion.
- BLAKE2 option fields are typed: `node_offset` is `UInt64` and `last_node` is
  `Bool`. Python dynamic coercion is not reproduced; negative `node_offset` is
  not representable.
- Error behavior uses deterministic Mojo `Error` categories, not Python
  `ValueError`/`TypeError` identities.
- `MAX_OUTPUT_BYTES = 1073741824` bounds logical SHAKE/hex output allocation;
  it is not a process RSS ceiling or complete DoS guarantee.
- The implementation is a scalar, unvectorized Mojo implementation; see the
  Phase 5 report for measured performance characteristics.

## Security limitations

- **Compatibility is not a security endorsement.** MD5 and SHA-1 are
  collision-broken legacy algorithms provided only for compatibility.
- No constant-time guarantee is claimed for keyed BLAKE2 or other operations.
- BLAKE2 keyed mode is a MAC, not a password hashing/KDF construction. Key
  material is copied into owned state; best-effort clearing of temporary state
  is implemented, but secure erasure and locked memory are not guaranteed.
- `usedforsecurity` is accepted as a typed compatibility no-op; no FIPS mode
  or FIPS provider validation is implemented.
- No OpenSSL, FFI, external runtime cryptographic dependency, or global mutable
  secrets are used.
- See [`docs/SECURITY_ANALYSIS.md`](docs/SECURITY_ANALYSIS.md) for the full
  security analysis and explicit non-claims.

## Installation and usage

This is a **source-repository release only**. There is no verified standalone
package installation flow (no wheel, Conda package, or `.mojopkg`); do not use
`pip install` or expect a PyPI package for v0.1.0.

From the repository root, with the pinned Mojo toolchain
(`Mojo 1.2.0`, build `2016d0cd`) and package include path
`-I libraries/hashlib/mojo`:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .pixi/envs/default/bin/mojo run \
  -I libraries/hashlib/mojo path/to/your_program.mojo
```

The package source lives at `libraries/hashlib/mojo/mojo_hashlib/`. Example
program:

```mojo
from std.collections import List
from mojo_hashlib import Blake2bOptions, blake2b, sha256

var data = List[UInt8]()
for byte in String("abc").as_bytes():
    data.append(byte)

var h = sha256(Span(data))
var digest = h.digest()
var hex_text = h.hexdigest()

var options = Blake2bOptions()
options.digest_size = 32
var key = List[UInt8]()
key.append(107)
options.set_key(Span(key))
var keyed = blake2b(Span(data), options)
```

SHAKE requires an explicit output length:

```mojo
var xof = shake_128()
var out32 = xof.digest(32)
var out_hex = xof.hexdigest(32)
```

Run the library tests and benchmarks from the repository root:

```bash
.venv/bin/python libraries/hashlib/tests/run_tests.py
.venv/bin/python libraries/hashlib/scripts/run_differential.py
.venv/bin/python libraries/hashlib/scripts/run_official_vectors.py
.venv/bin/python libraries/hashlib/benchmarks/run_benchmarks.py --runs 3
.venv/bin/python libraries/hashlib/benchmarks/analyze_results.py
.venv/bin/python libraries/hashlib/benchmarks/generate_report.py
```

The compatibility oracle is exact CPython 3.12.3 at `/usr/bin/python3.12`.
CPython is never a runtime dependency of `mojo_hashlib`.

## License and provenance

- **Implementation license:** Apache-2.0; see the repository root
  [`LICENSE`](../../LICENSE).
- **Behavioral reference:** CPython 3.12.3 `hashlib`, PSF-2.0; used only for
  tests and differential comparison. No CPython source code was vendored or
  copied.
- **Algorithm sources:** RFC 1321 (MD5), FIPS 180-4 (SHA-1/SHA-2 including
  SHA-512/t), FIPS 202 (SHA-3/SHAKE), and RFC 7693 (BLAKE2). Implemented
  independently from the specifications and verified against published
  vectors and observed CPython 3.12.3 behavior.
- **Third-party notice:** see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Documentation

- [`README.md`](README.md) — library overview, usage, and development commands.
- [`CHANGELOG.md`](CHANGELOG.md) — version history.
- [`docs/API_SCOPE.md`](docs/API_SCOPE.md) — API scope and decisions.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — module structure and state
  design.
- [`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md) — CPython vs
  Mojo behavior.
- [`docs/SECURITY_ANALYSIS.md`](docs/SECURITY_ANALYSIS.md) — security status and
  limitations.
- [`docs/PHASE_1_REPORT.md`](docs/PHASE_1_REPORT.md),
  [`docs/PHASE_2_REPORT.md`](docs/PHASE_2_REPORT.md),
  [`docs/PHASE_3_REPORT.md`](docs/PHASE_3_REPORT.md),
  [`docs/PHASE_4_REPORT.md`](docs/PHASE_4_REPORT.md),
  [`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md),
  [`docs/PHASE_6_REPORT.md`](docs/PHASE_6_REPORT.md) — phase reports.
- [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md) — release gate and
  publication verification.
