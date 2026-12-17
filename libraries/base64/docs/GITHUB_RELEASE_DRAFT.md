# PyroMojo Base64 v0.1.0

**Draft status:** Prepared GitHub Release description — **not published**.
Proposed tag: `base64-v0.1.0`. No tag has been created, no GitHub Release URL
exists yet, and no assets are uploaded. Publication awaits explicit approval.

## Overview

PyroMojo Base64 is a native Mojo implementation of the byte-oriented surface of
CPython 3.12.3's `base64` module. It is independently written from the
published encoding standards (RFC 4648, RFC 1924, Adobe Ascii85) and verified
differentially against exact CPython 3.12.3. It does not import Python, wrap
`std.base64`, copy CPython/third-party code, or depend on another PyroMojo
library.

This is a source release candidate inside the PyroMojo monorepo; there is no
standalone package artifact (wheel/Conda/`.mojopkg`) published for v0.1.0.

## Supported codecs

- **Base16:** `b16encode`, `b16decode` (`casefold`)
- **Base32:** `b32encode`, `b32decode` (`casefold`, `map01`)
- **Base32hex:** `b32hexencode`, `b32hexdecode` (`casefold`)
- **Base64:** `b64encode`, `b64decode` (`altchars`, `validate`),
  `standard_b64encode`, `standard_b64decode`, `urlsafe_b64encode`,
  `urlsafe_b64decode`
- **Multiline:** `encodebytes`, `decodebytes`, `MAXLINESIZE = 76`,
  `MAXBINSIZE = 57`
- **Base85 (RFC 1924):** `b85encode` (`pad`), `b85decode`
- **Ascii85:** `a85encode`, `a85decode` (`foldspaces`, `wrapcol`, `pad`,
  `adobe`, `ignorechars`)

All functions are exported from `mojo_base64` (`libraries/base64/mojo/mojo_base64/`).
Options structs (`B64EncodeOptions`, `B64DecodeOptions`, `B32DecodeOptions`,
`A85EncodeOptions`, `A85DecodeOptions`) and the 1 GiB output guard constant
`MAX_OUTPUT_BYTES` are public.

## Key features

- **Native, self-contained Mojo codec implementation** with `Span[UInt8, _]`
  inputs and owned `List[UInt8]` outputs; no Python runtime or FFI.
- **CPython 3.12.3 compatibility focus**, including strict/permissive Base64
  padding behavior, Base32 `map01` ordering, Base85 overflow/bad-character
  positions, and Ascii85 shorthand/Adobe/ignore semantics.
- **Deterministic error contract:** Mojo `Error` with `alphabet:`, `padding:`,
  `length:`, `overflow:`, `value:`, and `size:` categories plus normalized
  condition details.
- **Safety:** checked output-size arithmetic, explicit bounds validation before
  indexing, Base85/Ascii85 `UInt64` overflow checks before narrowing, and a
  1 GiB allocation guard; no unsafe pointer operations.
- **Scalar fast paths with exact fallbacks** for Base64/Base16 decode,
  permissive Base64 decoding, Base64 standard encoding, and `encodebytes`
  chunk append; unusual inputs fall back to the original scalar state
  machines. No SIMD path is included.

## Compatibility

- **Reference oracle:** exact CPython 3.12.3 at `/usr/bin/python3.12` (PSF-2.0;
  behavioral reference only, never a runtime dependency).
- **Verified scope:** every supported public function is documented as exact
  behavior verified, with two documented wrapper API extensions:
  `standard_b64decode` and `urlsafe_b64decode` accept an optional
  `validate: Bool = False` (default matches CPython's permissive behavior).
- **Stage 3 evidence:** 4,125 deterministic golden vectors (3,502 expected
  successes / 623 rejections, drift-check clean), 120,000 seeded randomized
  differential cases (60,000 valid + 60,000 malformed across six families), 608
  boundary cases, 256 KiB large-payload cases, round-trip/metamorphic
  properties, adversarial/CLI-frame tests, and all-256-`map01` regression
  coverage. One Base32 `map01` translation-vs-padding ordering defect was found
  and fixed; Base85/Ascii85 release gate passed.
- **Current release-gate results:** 46 pytest tests passed, 24 native Mojo
  tests passed (7 executables), golden drift clean (`4125 cases, drift check
  clean`).
- **Intentional deviations:** typed `Span`/`List` API instead of Python
  bytes-like/`str` inputs; native error categories instead of Python exception
  classes/messages; controlled `value:` errors for invalid option lengths;
  1 GiB output guard; no memoryview/buffer-protocol checks; no Python `str`
  coercion. Deferred/excluded: legacy file-object APIs, `python -m base64`
  CLI, public `*_into`, streaming classes, SIMD, and Python dynamic inputs.
  See `libraries/base64/docs/COMPATIBILITY_MATRIX.md` and
  `libraries/base64/docs/COMPATIBILITY_SIGNOFF.md`.

## Performance highlights

Measured against CPython 3.12.3 over **200 deterministic workloads** (18 core
operations at 16 B, 256 B, 4 KiB, 64 KiB, 1 MiB, and 8 MiB; multiple payload
patterns; option variants), with exact byte-for-byte correctness validation
before timing:

- **200/200 baseline correctness matches** against CPython 3.12.3.
- **200/200 optimized correctness matches** against CPython 3.12.3.
- **Overall median speedup: 1.43×** (CPython median ÷ Mojo median).
- **Mojo faster on 132 of 200 workloads** (baseline: 112 of 200).
- **Per-codec final median speedups as recorded in the performance report:**

  | Codec family | Final median speedup |
  |---|---:|
  | Base16 | 1.65× |
  | Base32 | 1.43× |
  | Base32hex | 2.29× |
  | Base64 | 0.67× |
  | Multiline | 1.30× |
  | Base85 | 9.28× |
  | Ascii85 | 19.77× |

- **Selected measured improvements from Stage 5 scalar optimization:**
  Base64 decode 6.18× at 1 MiB (15.64 ms → 2.53 ms), Base16 decode 3.29× at
  1 MiB (26.90 ms → 8.17 ms; now 1.65× faster than CPython), `decodebytes`
  3.63× at 1 MiB (15.89 ms → 4.38 ms), `encodebytes` 1.60× at 1 MiB / 1.64×
  at 8 MiB, and standard Base64 encode 1.27× at 1 MiB.
- **Where CPython is faster:** CPython's C `binascii` paths beat scalar Mojo on
  large Base64 encode/decode, Base16 encode, and `decodebytes` (0.31×–0.66× on
  recorded workloads). Conversely, Base32 encode, Base85, and Ascii85 are much
  faster in Mojo because the CPython reference implementations are pure Python.
- **Process-level peak RSS (full timing run):** Mojo 167,028 KiB (~163.1 MiB)
  vs CPython 524,788 KiB (~512.5 MiB).

Performance is workload- and environment-dependent; these are single-host
results (AMD Ryzen 7 6800H, Linux x86-64, Mojo 1.2.0, CPython 3.12.3), not
universal speedup claims. Full methodology, results, limitations, and raw
artifacts: [`libraries/base64/docs/PERFORMANCE_REPORT.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/docs/PERFORMANCE_REPORT.md)
and [`libraries/base64/benchmarks/results/`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/benchmarks/results/README.md).

## Installation and usage

No package artifact is published for v0.1.0. Use the source in the monorepo
with the pinned **Mojo 1.2.0** compiler (`2016d0cd`):

```bash
# From repository root
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/base64/mojo app.mojo
```

```mojo
from std.collections import List
from mojo_base64 import b64decode, b64encode

def main() raises:
    var data = List[UInt8](capacity=3)
    data.append(102); data.append(111); data.append(111)
    var encoded = b64encode(Span(data))
    print(String(from_utf8=Span(encoded)))   # Zm9v
    print(len(b64decode(Span(encoded))))      # 3
```

See [`libraries/base64/README.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/README.md) for the full
quick start, options examples, API index, and testing instructions:
[`libraries/base64/docs/API_SCOPE.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/docs/API_SCOPE.md).

Run the library release gates from the repository root:

```bash
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py base64
```

**Toolchain:** Mojo 1.2.0 (`2016d0cd`) with
`MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; CPython 3.12.3 at
`/usr/bin/python3.12` as the exact oracle/vector/benchmark reference; Python
3.13.14 at `.venv/bin/python` for pytest/orchestration only. Pixi CLI is
unavailable in the development environment; `libraries/base64/pixi.toml`
exists, no `pixi.lock` is committed, and no Pixi/full-repository validation is
claimed.

## Known limitations

- No SIMD/SWAR path; scalar fast paths with exact scalar fallbacks only.
- CPython C `binascii` remains faster on large Base64 encode/decode, Base16
  encode, and `decodebytes` (0.31×–0.66× on recorded workloads).
- Per-workload memory allocation counts are not instrumented; peak RSS is
  process-level for the full dataset only.
- Benchmark host is an unpinned laptop; baseline/optimized variability and
  8 MiB CPython variance are documented in the performance report.
- Legacy file-object `encode`/`decode`, `python -m base64` CLI, public
  `*_into`, streaming classes, SIMD, and Python buffer/`str` input types are
  deferred/excluded from v0.1.0.
- No Pixi lockfile or full-repository validation in this environment.
- Existing benchmark result JSON records the host's absolute `mojo_path`
  metadata (left untouched to preserve artifacts); it is machine-local only.

## License and attribution

- **Implementation:** Apache-2.0 (root `LICENSE`).
- **Reference:** CPython 3.12.3 `base64` and `binascii` (PSF-2.0), used only
  for tests/behavioral comparison; no CPython source is vendored or copied.
- **Independent derivation:** RFC 4648, RFC 1924, Adobe Ascii85; no third-party
  Mojo implementation (including `std.base64`/community packages) is copied,
  imported, or used as a dependency.
- **Golden vectors:** derived data recorded from observed CPython 3.12.3
  behavior.
- **Notices:** [`THIRD_PARTY_NOTICES.md`](https://github.com/adarshsoloman/pyromojo/blob/main/THIRD_PARTY_NOTICES.md) and
  [`libraries/base64/IMPLEMENTATION_NOTES.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/IMPLEMENTATION_NOTES.md).

## Reference links

- Library overview: [`libraries/base64/README.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/README.md)
- Changelog: [`libraries/base64/CHANGELOG.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/CHANGELOG.md)
- Release notes: [`libraries/base64/docs/RELEASE_NOTES_v0.1.0.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/docs/RELEASE_NOTES_v0.1.0.md)
- Release checklist: [`libraries/base64/docs/RELEASE_CHECKLIST.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/docs/RELEASE_CHECKLIST.md)
- API scope: [`libraries/base64/docs/API_SCOPE.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/docs/API_SCOPE.md)
- Compatibility matrix: [`libraries/base64/docs/COMPATIBILITY_MATRIX.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/docs/COMPATIBILITY_MATRIX.md)
- Differential test report: [`libraries/base64/docs/DIFFERENTIAL_TEST_REPORT.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/docs/DIFFERENTIAL_TEST_REPORT.md)
- Performance report: [`libraries/base64/docs/PERFORMANCE_REPORT.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/docs/PERFORMANCE_REPORT.md)
- Benchmark results: [`libraries/base64/benchmarks/results/`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/base64/benchmarks/results/README.md)

*Draft prepared 2026-12-18. Not published; tag `base64-v0.1.0` and GitHub
Release creation await explicit approval.*
