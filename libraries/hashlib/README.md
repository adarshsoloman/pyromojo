# hashlib (Mojo port)

**Status:** v0.1.0 — published 2026-12-31 as source tag `hashlib-v0.1.0` plus
source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0>).
`mojo_hashlib` implements the approved v0.1.0 digest/XOF API natively in Mojo,
has passed the Phase 3 CPython 3.12.3 differential suite, completed the Phase 4
review, completed the Phase 5 benchmark suite, and completed Phase 6 release
verification.

This directory contains the native Mojo port of CPython 3.12.3 `hashlib` digest
operations:

- **Reference:** CPython 3.12.3 `hashlib` at `/usr/bin/python3.12`.
- **Mojo package:** `mojo_hashlib` under
  `libraries/hashlib/mojo/mojo_hashlib/`.
- **Target compiler:** Mojo 1.2.0 (`2016d0cd`) at
  `.pixi/envs/default/bin/mojo`.
- **Release:** `v0.1.0` (`hashlib-v0.1.0`) — source release in the PyroMojo
  monorepository, published 2026-12-31 as a source-only GitHub Release
  (<https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0>).
  No standalone wheel, Conda package, or `.mojopkg` artifact is published.
- **License:** Apache-2.0 for PyroMojo code; CPython is a PSF-2.0 behavioral
  reference only. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Requirements and source usage

This is a source-repository release only; there is no verified standalone
package install flow (`pip install`, wheel, Conda, or `.mojopkg`). From the
repository root, use the pinned Mojo toolchain (`Mojo 1.2.0`, build
`2016d0cd`), `MODULAR_HOME=.pixi/envs/default/share/max`, and the package
include path `-I libraries/hashlib/mojo`:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .pixi/envs/default/bin/mojo run \
  -I libraries/hashlib/mojo path/to/your_program.mojo
```

Tests and benchmarks are orchestrated with `.venv/bin/python` and never use
Python 3.13 as the compatibility oracle; CPython 3.12.3 at
`/usr/bin/python3.12` is the behavioral reference only and is not a runtime
dependency of `mojo_hashlib`. `libraries/hashlib/pixi.toml` defines the
library test tasks; the Pixi CLI was unavailable in the development
environment, so no `pixi.lock` is committed or claimed.

## Implemented v0.1.0 scope

All approved digest algorithms are implemented natively without OpenSSL, FFI,
Python runtime calls, or copied third-party implementation source:

- MD5, SHA-1.
- SHA-224, SHA-256, SHA-384, SHA-512.
- SHA-512/224 and SHA-512/256 through `new()` and `algorithms_available()`.
- SHA3-224, SHA3-256, SHA3-384, SHA3-512.
- SHAKE-128 and SHAKE-256 (variable-length output).
- BLAKE2b and BLAKE2s, including keyed hashing, salt, personalization, digest
  size, and tree parameters.

Public API:

- `Hash` with `update`, `digest`, `hexdigest`, `copy`, `name`, `digest_size`,
  and `block_size`.
- Constructors: `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha512`,
  `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`, `shake_128`, `shake_256`,
  `blake2b`, `blake2s`.
- `new(name)` and `new(name, data)` with an explicit CPython-compatible alias
  table.
- `algorithms_guaranteed()` (14 names) and `algorithms_available()` (16 names).
- `Blake2bOptions` and `Blake2sOptions` with span-copy helpers.
- Constants `MAX_OUTPUT_BYTES`, `BLAKE2B_*`, and `BLAKE2S_*`.

Explicitly excluded from v0.1.0:

- `pbkdf2_hmac()` and `scrypt()`.
- `file_digest()`.
- Host/OpenSSL-dependent `md5-sha1`, `ripemd160`, and `sm3`.
- Python exception-class identity and Python buffer/string coercion.

## Usage

Inputs are binary-safe borrowed `Span[UInt8, _]` values. Digest results are
owned `List[UInt8]` values; `hexdigest()` returns lowercase hexadecimal ASCII
`String`. Arbitrary binary data does not pass through Unicode conversion.

```mojo
from std.collections import List
from mojo_hashlib import Blake2bOptions, blake2b, sha256

var data = List[UInt8]()
var text = String("abc")
for byte in text.as_bytes():
    data.append(byte)

var h = sha256(Span(data))
var digest = h.digest()
var hex_text = h.hexdigest()

h.update(Span(data))
var streaming = h.copy()
var branch_hex = streaming.hexdigest()

var options = Blake2bOptions()
options.digest_size = 32
var key = List[UInt8]()
key.append(107)
options.set_key(Span(key))
var keyed = blake2b(Span(data), options)
```

SHAKE requires an explicit output length:

```mojo
from mojo_hashlib import shake_128

var xof = shake_128()
var out32 = xof.digest(32)
var out_hex = xof.hexdigest(32)
```

`digest()` and `hexdigest()` finalize a copy of the state and do not mutate the
hash object. Repeated digest calls and hashing after digest finalization follow
the same semantics as CPython for the supported operations.

## Package structure

```text
libraries/hashlib/
├── README.md
├── CHANGELOG.md
├── RELEASE_NOTES.md
├── THIRD_PARTY_NOTICES.md
├── pixi.toml             # library test tasks (no committed lockfile)
├── docs/                 # Phase 1-6 design, implementation, and release reports
├── mojo/mojo_hashlib/
│   ├── __init__.mojo
│   ├── common.mojo
│   ├── state.mojo
│   ├── md5.mojo
│   ├── sha1.mojo
│   ├── sha2.mojo
│   ├── sha3.mojo
│   ├── blake2.mojo
│   └── hash.mojo
├── benchmarks/           # Phase 5 native/CPython drivers, runner, and results
├── probes/               # isolated Mojo 1.2.0 feasibility probes + results
├── python_reference/     # pinned CPython 3.12.3 probes + results
└── tests/
    ├── run_tests.py
    ├── mojo/             # native vector, API, ownership and safety tests
    └── python/           # private framed CLI and smoke tests
```

`state.mojo` is an internal module added during implementation to hold the
fixed-size `HashState` storage shared by algorithm modules and the public
`Hash` wrapper.

## Testing

Run the native Mojo test suite and Python smoke tests:

```bash
.venv/bin/python libraries/hashlib/tests/run_tests.py
```

Run only the Python smoke tests:

```bash
.venv/bin/python -m pytest -q libraries/hashlib/tests/python
```

The native suite covers standard vectors, CPython 3.12.3 reference vectors,
1 MiB inputs, single-byte all-256 aggregate coverage for every algorithm,
incremental updates, copy independence, SHAKE lengths, BLAKE2 parameters and
keyed hashing, deterministic errors, input immutability, and output ownership.

Phase 1 probe results can be reproduced with:

```bash
/usr/bin/python3.12 libraries/hashlib/python_reference/cpython_behavior_probes.py --check
.venv/bin/python libraries/hashlib/probes/run_probes.py --check
```

Run the Phase 3 CPython 3.12.3 differential suite:

```bash
.venv/bin/python libraries/hashlib/scripts/run_differential.py
```

Run the published known-answer vector suite (no CPython runtime dependency):

```bash
.venv/bin/python libraries/hashlib/scripts/run_official_vectors.py
```

Phase 3 results are stored in
[`tests/python/differential/results.json`](tests/python/differential/results.json)
and [`tests/python/vectors/results.json`](tests/python/vectors/results.json).
The report is [`docs/PHASE_3_REPORT.md`](docs/PHASE_3_REPORT.md).

## Performance benchmarking

Phase 5 benchmarks cover all 16 algorithms across 584 workloads (one-shot,
incremental, SHAKE output/absorption, BLAKE2 configurations, construction,
copy, and repeated hashing) and validate digest bytes against CPython 3.12.3
before accepting measurements. Run from the repository root:

```bash
.venv/bin/python libraries/hashlib/benchmarks/run_benchmarks.py --runs 3
.venv/bin/python libraries/hashlib/benchmarks/analyze_results.py
.venv/bin/python libraries/hashlib/benchmarks/generate_report.py
```

Results are stored in
[`benchmarks/results/raw_results.json`](benchmarks/results/raw_results.json),
[`benchmarks/results/summary.json`](benchmarks/results/summary.json), and
[`benchmarks/results/regression_checks.json`](benchmarks/results/regression_checks.json).
The report is [`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md).

Headline findings on the pinned host: the scalar Mojo implementation is slower
than OpenSSL-backed CPython for bulk hashing (one-shot 1 MiB median ratio
0.04× across algorithms), while Mojo is faster for empty/small hash
construction and for 1-byte incremental updates due to lower per-call overhead.
These are host-specific API-level measurements, not a performance claim; no
production optimization was applied in Phase 5.

## Security considerations

- **Compatibility is not a security endorsement.** MD5 and SHA-1 are
  collision-broken legacy algorithms implemented only for compatibility.
- The native digest implementations have no constant-time claim. See
  [`docs/SECURITY_ANALYSIS.md`](docs/SECURITY_ANALYSIS.md).
- BLAKE2 keyed mode is a MAC, not a password hashing/KDF construction. Key
  material is copied into owned state; best-effort clearing of the temporary
  state block after finalization is implemented, but secure erasure and locked
  memory are not guaranteed.
- `usedforsecurity` is accepted as a typed compatibility no-op; no FIPS mode is
  implemented.
- `MAX_OUTPUT_BYTES = 1073741824` bounds logical SHAKE/hex output allocation;
  it is not a process RSS ceiling or a complete DoS guarantee.
- No OpenSSL, FFI, external runtime cryptographic dependency, or global mutable
  secrets are used.

## Known limitations

- `pbkdf2_hmac`, `scrypt`, and `file_digest` are not implemented.
- `md5-sha1`, `ripemd160`, and `sm3` are not implemented.
- Python `str` and arbitrary buffer-protocol objects are not accepted; use
  `Span[UInt8, _]`.
- `Hash` metadata fields are Mojo fields and are mutable by language
  convention; callers must treat `name`, `digest_size`, and `block_size` as
  read-only.
- BLAKE2 option fields are typed: `node_offset` is `UInt64` (negative values
  are not representable), and `last_node` is `Bool`.
- Error behavior uses deterministic Mojo `Error` categories, not Python
  exception classes.

## Documentation

- [`CHANGELOG.md`](CHANGELOG.md) — v0.1.0 change history.
- [`RELEASE_NOTES.md`](RELEASE_NOTES.md) — v0.1.0 release notes.
- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — licensing and provenance
  for the hashlib port.
- [`docs/API_SCOPE.md`](docs/API_SCOPE.md) — implemented API and exclusions.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — implemented modules, state
  layout, ownership, and backend decision.
- [`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md) — CPython
  observations vs implemented Mojo behavior.
- [`docs/ERRORS.md`](docs/ERRORS.md) — observed CPython errors and implemented
  deterministic Mojo error categories.
- [`docs/SECURITY_ANALYSIS.md`](docs/SECURITY_ANALYSIS.md) — algorithm status,
  key handling, and security limitations.
- [`docs/PHASE_1_REPORT.md`](docs/PHASE_1_REPORT.md) — historical Phase 1
  reconnaissance record.
- [`docs/PHASE_2_REPORT.md`](docs/PHASE_2_REPORT.md) — Phase 2 implementation
  and validation report.
- [`docs/PHASE_3_REPORT.md`](docs/PHASE_3_REPORT.md) — Phase 3 differential
  testing and compatibility report.
- [`docs/PHASE_4_REPORT.md`](docs/PHASE_4_REPORT.md) — Phase 4 review,
  corrections, and validation report.
- [`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md) — Phase 5 performance
  benchmarking, analysis, and limitations report.
- [`docs/PHASE_6_REPORT.md`](docs/PHASE_6_REPORT.md) — Phase 6 release
  preparation, verification, and publication report.
- [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md) — release gate,
  tag, and publication verification checklist.
- [`probes/README.md`](probes/README.md) — Mojo probe methodology.
- [`python_reference/results/hashlib_behavior_results.json`](python_reference/results/hashlib_behavior_results.json)
  — recorded CPython 3.12.3 oracle results.
- [`probes/results/mojo_probe_results.json`](probes/results/mojo_probe_results.json)
  — recorded Mojo 1.2.0 probe results.
