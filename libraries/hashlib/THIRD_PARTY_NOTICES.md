# Third-party notices — PyroMojo hashlib (`mojo_hashlib`)

This library-local notice records licensing and provenance for the `hashlib`
native Mojo port. The repository-root [`THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md)
covers the wider PyroMojo monorepository; this file records the hashlib-specific
attribution within the Phase 6 library release scope.

## Implementation license

PyroMojo `mojo_hashlib` code is provided under the Apache License, Version 2.0.
See the repository-root [`LICENSE`](../../LICENSE). The Mojo implementation,
tests, probes, scripts, and documentation under `libraries/hashlib/` are
original PyroMojo work unless otherwise noted.

## Behavioral reference

- **CPython 3.12.3 standard-library `hashlib`**, licensed under the Python
  Software Foundation License Version 2 (PSF-2.0).
- CPython is used only as a behavioral/differential oracle and test reference
  at `/usr/bin/python3.12`. It is not a runtime dependency of `mojo_hashlib`.
- No CPython source code (including `Modules/_hashopenssl.c`, `_blake2`, or
  Python `hashlib.py`) was copied, vendored, or translated into this
  implementation. The digest algorithms were implemented independently from
  public specifications and verified against published test vectors and
  observed CPython 3.12.3 behavior.

## Algorithm specifications

Implemented independently from the following public specifications:

- **MD5:** RFC 1321, *The MD5 Message-Digest Algorithm*.
- **SHA-1 and SHA-2 (SHA-224/256/384/512 and SHA-512/224, SHA-512/256):**
  FIPS PUB 180-4, *Secure Hash Standard (SHS)*.
- **SHA-3 (SHA3-224/256/384/512) and SHAKE (SHAKE-128/SHAKE-256):**
  FIPS PUB 202, *SHA-3 Standard: Permutation-Based Hash and Extendable-Output
  Functions*.
- **BLAKE2b and BLAKE2s:** RFC 7693, *The BLAKE2 Cryptographic Hash and
  Message Authentication Code (MAC)*.

No third-party Mojo cryptographic implementation is copied, imported, linked,
or used as a dependency. No OpenSSL FFI binding or external runtime
cryptographic library is used by `mojo_hashlib`.

## Test vectors and derived data

- `tests/python/vectors/official_vectors.json` contains 59 published
  known-answer vectors with source labels: RFC 1321 (7 MD5), FIPS 180-4 (26
  SHA-1/SHA-2), FIPS 202 (16 SHA-3 and 4 SHAKE), and RFC 7693 (6 BLAKE2
  vectors, including keyed construction cases cross-checked against CPython
  3.12.3). The vectors are public standard test data; their expected digests
  are verified against the pinned toolchain and CPython 3.12.3.
- `python_reference/results/hashlib_behavior_results.json`,
  `probes/results/mojo_probe_results.json`,
  `tests/python/differential/results.json`,
  `tests/python/vectors/results.json`, and files under
  `benchmarks/results/` are derived data recorded from observed CPython 3.12.3
  behavior or pinned-toolchain test/benchmark runs.
- `benchmarks/results/workloads.bin` is produced deterministically by
  `benchmarks/scripts/generate_dataset.py` from `benchmarks/workloads.py`;
  `benchmarks/results/bin/` is generated at run time and is not part of the
  source release.

## Notes

- No legal certification or warranty is provided beyond the Apache-2.0 license
  terms.
- If any attribution concern is identified, open an issue on the PyroMojo
  repository before redistribution.
