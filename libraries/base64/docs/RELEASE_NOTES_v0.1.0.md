# PyroMojo Base64 v0.1.0

**Release status:** Published as `base64-v0.1.0` (source release in the PyroMojo monorepo).
GitHub Release: <https://github.com/adarshsoloman/pyromojo/releases/tag/base64-v0.1.0>

## Overview

PyroMojo Base64 is an independent native Mojo implementation of the
byte-oriented surface of CPython 3.12.3's `base64` module. It implements the
approved v0.1.0 scope: Base16, Base32, Base32hex, Base64 (standard, URL-safe,
alternative alphabets, strict/permissive), multiline helpers, Base85
(RFC 1924), and Ascii85 (including Adobe framing, folding, wrapping, padding,
and ignore rules). It is written against the published encoding standards and
verified differentially against exact CPython 3.12.3; it does not import
Python, wrap `std.base64`, copy CPython/third-party source, or depend on
another PyroMojo library.

## Supported codecs and public API

Package: `mojo_base64` under `libraries/base64/mojo/mojo_base64/`.

| Family | Public functions / symbols |
|---|---|
| Base16 | `b16encode`, `b16decode(casefold=False)` |
| Base32 | `b32encode`, `b32decode(options)` with `B32DecodeOptions` (`casefold`, `map01`) |
| Base32hex | `b32hexencode`, `b32hexdecode(casefold=False)` |
| Base64 | `b64encode(data, options)`, `b64decode(data, options)` with `B64EncodeOptions`/`B64DecodeOptions` (`altchars`, `validate`), `standard_b64encode`, `standard_b64decode(validate=False)`, `urlsafe_b64encode`, `urlsafe_b64decode(validate=False)` |
| Multiline | `encodebytes`, `decodebytes`, `MAXLINESIZE = 76`, `MAXBINSIZE = 57` |
| Base85 | `b85encode(data, pad=False)`, `b85decode(data)` |
| Ascii85 | `a85encode(data, options)`, `a85decode(data, options)` with `A85EncodeOptions` (`foldspaces`, `wrapcol`, `pad`, `adobe`) and `A85DecodeOptions` (`foldspaces`, `adobe`, 256-bit ignore mask with `from_ignorechars`) |
| Safety constant | `MAX_OUTPUT_BYTES = 1073741824` (1 GiB output guard) |

Inputs are borrowed `Span[UInt8, _]` and outputs are owned `List[UInt8]`.
Options structs are documented in [`API_SCOPE.md`](API_SCOPE.md); the full
public export list is verified against `__init__.mojo` in
[`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md).

## Key implementation characteristics

- **Native, scalar, self-contained:** all codec logic is Mojo-native; no
  Python runtime, FFI, buffer protocol, or `std.base64` dependency.
- **CPython-compatible behavior targets:** strict/permissive Base64 padding
  quirks, Base32 `map01` ordering, error-category/ordering behavior, and
  Ascii85/Base85 special sequences are preserved and verified against the
  oracle.
- **Scalar fast paths with exact fallbacks:** Stage 5 added arithmetic
  Base64/Base16 decode fast paths, a permissive Base64 streaming fast path,
  arithmetic/unrolled Base64 standard encoding, and direct `encodebytes`
  chunk append. Unusual/invalid inputs fall back to the original scalar state
  machines, preserving documented behavior. No SIMD path was added.
- **Safety:** checked output-size arithmetic, bounds validation before
  indexing, explicit overflow checks for Base85/Ascii85 32-bit bounds, no
  unsafe pointer operations, and a 1 GiB allocation guard on public allocating
  APIs.
- **Error contract:** deterministic Mojo `Error` prefixes `alphabet:`,
  `padding:`, `length:`, `overflow:`, `value:`, `size:` (plus internal
  `buffer:` range helper), with normalized condition details. Python exception
  classes and exact messages are intentionally not reproduced.

## CPython 3.12.3 compatibility status

The behavioral reference is exact **CPython 3.12.3** at `/usr/bin/python3.12`
(PSF-2.0; oracle/comparison only, not a runtime dependency). Every supported
public function is documented in
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) and
[`COMPATIBILITY_SIGNOFF.md`](COMPATIBILITY_SIGNOFF.md) as **Exact behavior
verified**, except the two documented wrapper API extensions:

- `standard_b64decode` / `urlsafe_b64decode` accept an optional
  `validate: Bool = False` parameter in Mojo; CPython wrappers accept only the
  input. With `validate=False` (default), behavior matches CPython exactly.
- Intentional native/API differences: `Span`/`List` types, Mojo error model,
  1 GiB allocation guard, controlled `value:` errors for invalid option
  lengths, and absence of Python buffer/`str` coercion or memoryview checks.
  See `COMPATIBILITY_MATRIX.md` for the complete list.

Deferred/excluded from v0.1.0: legacy file-object `encode`/`decode`,
`python -m base64` CLI, public `*_into` APIs, streaming encoder/decoder
classes, SIMD paths, and Python dynamic/buffer-protocol inputs.

## Stage 3 differential-testing evidence

- **Golden vectors:** 4,125 deterministic cases generated from exact CPython
  3.12.3 (3,502 expected successes, 623 expected rejections);
  `generate_vectors.py --check` reports `golden vectors: 4125 cases, drift
  check clean` (unchanged in Stage 6).
- **Seeded randomized differential campaign:** 10,000 valid + 10,000 malformed
  cases per family × 6 families = **120,000 cases**; 0 mismatches after the
  Stage 3 fix (14,799 malformed cases accepted under permissive rules, all
  matched).
- **Additional campaigns:** 608 boundary-length cases, 256 KiB large-payload
  cases, round-trip/metamorphic properties, extreme options, malformed CLI
  frames, repeated malformed inputs, and all 256 single-byte Base32 `map01`
  values.
- **Defect fixed in Stage 3:** Base32 `map01` translation/case folding must
  occur before trailing `=` stripping; regression tests cover all 256
  `map01` bytes.
- **Base85/Ascii85 release gate:** PASSED; no remaining incompatibilities.
- **Current suite:** 46 pytest tests and 24 native Mojo tests pass; full details
  are in [`DIFFERENTIAL_TEST_REPORT.md`](DIFFERENTIAL_TEST_REPORT.md) and
  [`COMPATIBILITY_SIGNOFF.md`](COMPATIBILITY_SIGNOFF.md).

## Stage 5 benchmark highlights

Measured against CPython 3.12.3 over **200 deterministic workloads** (18 core
operations at 16 B, 256 B, 4 KiB, 64 KiB, 1 MiB, and 8 MiB; payload patterns;
option variants) with a mandatory exact-equality correctness gate before
timing. **200/200 baseline** and **200/200 optimized** workloads matched
CPython 3.12.3 byte-for-byte. Machine-readable results are under
[`../benchmarks/results/`](../benchmarks/results/README.md); full methodology
and limitations are in [`PERFORMANCE_REPORT.md`](PERFORMANCE_REPORT.md).

- **Overall:** median speedup **1.43×**; Mojo faster on **132 of 200**
  workloads (baseline: 1.39×, 112/200); worst-case speedup 0.31× (baseline
  0.10×).
- **Per-codec final median speedup:**

  | Codec | Final median speedup |
  |---|---:|
  | Base16 | 1.65× |
  | Base32 | 1.43× |
  | Base32hex | 2.29× |
  | Base64 | 0.67× |
  | Multiline | 1.30× |
  | Base85 | 9.28× |
  | Ascii85 | 19.77× |

- **Key measured gains from Stage 5 scalar optimization** (all with full
  golden/pytest/native revalidation):
  - Base64 decode: **6.18×** at 1 MiB (15.64 ms → 2.53 ms; 0.10×→0.63× CPython).
  - Base16 decode: **3.29×** at 1 MiB (26.90 ms → 8.17 ms; now 1.65× faster
    than CPython).
  - `decodebytes`: **3.63×** at 1 MiB (15.89 ms → 4.38 ms).
  - `encodebytes`: **1.60×** at 1 MiB (3.78 ms → 2.36 ms) and **1.64×** at
    8 MiB (30.37 ms → 18.55 ms).
  - Standard Base64 encode: **1.27×** at 1 MiB (2.81 ms → 2.22 ms).
- **Where CPython remains faster:** CPython's C `binascii` paths beat the
  scalar Mojo paths on large Base64 encode/decode, Base16 encode, and
  `decodebytes` (roughly 0.31×–0.66× on those workloads). Base85/Ascii85 and
  Base32 encode are substantially faster in Mojo because the CPython reference
  is pure Python for those codecs.
- **Memory:** process-level peak RSS for one full timing-driver run was
  **167,028 KiB (~163.1 MiB)** in Mojo vs **524,788 KiB (~512.5 MiB)** in
  CPython 3.12.3 (includes the 121 MB dataset and largest workload
  allocations; not a per-workload figure).

Performance is workload- and environment-dependent; these are recorded
single-host results on an AMD Ryzen 7 6800H (Linux x86-64), not universal
speedup claims.

## Toolchain requirements

- **Mojo:** 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` with
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; system Mojo 1.0.0 on
  `PATH` must not be used.
- **CPython oracle / vectors / benchmark reference:** exact 3.12.3 at
  `/usr/bin/python3.12`.
- **Python test/orchestration driver:** `.venv/bin/python` (3.13.14) for
  pytest/orchestration only; never used as the compatibility oracle.
- **Ruff:** `.venv/bin/ruff` 0.17.4.
- **Platform recorded for benchmarks:** Ubuntu 24.04.5 LTS, kernel
  `7.0.0-28-generic`, x86-64.
- **Pixi:** CLI unavailable in the development environment; `pixi.toml`
  exists, no `pixi.lock` is committed, and no Pixi solve/install/task
  validation is claimed. Full repository `scripts/run_all_tests.py` remains
  unavailable for the same reason (Fractions requires Pixi).

## Installation and usage

There is no standalone package artifact (wheel/Conda/`.mojopkg`) for v0.1.0;
this is a source release inside the PyroMojo monorepo. From the
repository root with the pinned Mojo 1.2.0 compiler:

```mojo
from std.collections import List

from mojo_base64 import b16encode, b32encode, b64decode, b64encode, encodebytes


def main() raises:
    var data = List[UInt8](capacity=3)
    data.append(102)
    data.append(111)
    data.append(111)
    var encoded = b64encode(Span(data))
    print(String(from_utf8=Span(encoded)))   # Zm9v
    print(len(b64decode(Span(encoded))))      # 3
    print(String(from_utf8=Span(b32encode(Span(data)))))  # MZXW6===
    print(String(from_utf8=Span(b16encode(Span(data)))))  # 666F6F
    print(String(from_utf8=Span(encodebytes(Span(data)))))  # Zm9v + newline
```

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/base64/mojo app.mojo
```

See [`../README.md`](../README.md) for the full quick start and options
examples, and [`API_SCOPE.md`](API_SCOPE.md) for option structs/defaults.

Run the release-gate tests:

```bash
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py base64
# -> golden vectors: 4125 cases, drift check clean
# -> 46 passed (pytest)
# -> 24 native tests passed (7 executables)
# -> base64: all tests passed
```

## Known limitations

- No SIMD/SWAR optimization in v0.1.0; scalar fast paths with original scalar
  fallbacks. Remaining scalar candidates: Base32/Base32hex decode absolute
  throughput, Base64 encode beyond the fast path, Base16 encode, and Ascii85
  allocation/buffer hypotheses.
- CPython's C `binascii` remains faster on large Base64 encode/decode, Base16
  encode, and `decodebytes` (0.31×–0.66× on recorded workloads).
- Per-workload allocation counts are not instrumented; peak RSS is
  process-level for the full dataset only.
- Benchmark host is an unpinned laptop; baseline/optimized run variability and
  8 MiB CPython variance are documented in `PERFORMANCE_REPORT.md`.
- Deferred/excluded APIs: legacy file-object `encode`/`decode`, `python -m
  base64` CLI, public `*_into`, streaming classes, SIMD, and Python
  buffer/`str` input types.
- No Pixi lockfile/Pixi validation; no full-repository runner validation in
  this environment.
- No standalone packaged distribution artifact (wheel/Conda/`.mojopkg`) exists;
  v0.1.0 is a source release (`base64-v0.1.0` tag plus GitHub Release) inside
  the PyroMojo monorepo.

## License and attribution

- **PyroMojo implementation code:** Apache-2.0 (root `LICENSE`).
- **Behavioral reference:** CPython 3.12.3 standard-library `base64` and
  `binascii`, PSF-2.0; used only for tests/behavioral comparison, not as a
  runtime dependency. No CPython source code is vendored or copied.
- **Independent implementation:** derived from RFC 4648, RFC 1924, and the
  Adobe Ascii85 format, with no third-party Mojo implementation (including
  `std.base64` or community packages) copied, imported, or used as a
  dependency.
- **Golden vectors:** derived data recorded from observed CPython 3.12.3
  behavior, stored in `tests/vectors/`.
- Full notices: root [`THIRD_PARTY_NOTICES.md`](../../../THIRD_PARTY_NOTICES.md)
  and [`IMPLEMENTATION_NOTES.md`](../IMPLEMENTATION_NOTES.md).

*Published 2026-12-18 as source tag `base64-v0.1.0` plus GitHub Release
<https://github.com/adarshsoloman/pyromojo/releases/tag/base64-v0.1.0>.*
