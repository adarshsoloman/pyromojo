# Base64 (Mojo port)

**Status:** Published source release — tag `base64-v0.1.0` plus
[GitHub Release](https://github.com/adarshsoloman/pyromojo/releases/tag/base64-v0.1.0)
(published 2026-12-18). This directory contains a native, scalar Mojo
implementation of the byte-oriented surface of CPython 3.12.3's `base64` module, with verified
differential compatibility, native tests, golden vectors, a reproducible
CPython 3.12.3 oracle harness, and a reproducible benchmark suite.

- **Target compiler:** Mojo 1.2.0 (`2016d0cd`) — verified live on this checkout.
- **Behavioral reference:** CPython 3.12.3 `base64` at `/usr/bin/python3.12`
  (PSF-2.0; oracle/comparison only, not a runtime dependency).
- **Mojo package:** `mojo_base64` under
  `libraries/base64/mojo/mojo_base64/`.
- **License:** Apache-2.0 for PyroMojo implementation code (see root `LICENSE`).

## What this port is

A native, self-contained Mojo implementation of the byte-oriented surface of
Python's `base64` module, independently written against the published encoding
standards (RFC 4648, RFC 1924, Adobe Ascii85) and verified differentially
against exactly CPython 3.12.3. It does not import Python, wrap `std.base64`,
or copy CPython or third-party implementation code.

Implemented v0.1.0 surface:

- Base16: `b16encode`, `b16decode` (`casefold`)
- Base32: `b32encode`, `b32decode` (`casefold`, `map01`)
- Base32hex: `b32hexencode`, `b32hexdecode` (`casefold`)
- Base64: `b64encode`, `b64decode` (`altchars`, `validate`),
  `standard_b64encode`, `standard_b64decode`,
  `urlsafe_b64encode`, `urlsafe_b64decode`
- Multi-line helpers: `encodebytes`, `decodebytes`, `MAXLINESIZE` (`76`),
  `MAXBINSIZE` (`57`)
- Base85: `b85encode`, `b85decode` (RFC 1924; `pad`)
- Ascii85: `a85encode`, `a85decode` (`foldspaces`, `wrapcol`, `pad`,
  `adobe`, `ignorechars`)
- Option structs: `B64EncodeOptions`, `B64DecodeOptions`, `B32DecodeOptions`,
  `A85EncodeOptions`, `A85DecodeOptions`
- Allocation guard constant: `MAX_OUTPUT_BYTES` (1 GiB)

Inputs are borrowed `Span[UInt8, _]` and outputs are owned `List[UInt8]`.
Failures raise Mojo `Error` with deterministic category prefixes (`alphabet:`,
`padding:`, `length:`, `overflow:`, `value:`, `size:`) and normalized condition
details; Python exception classes/messages are intentionally not reproduced.

Legacy file-object `encode(input, output)` / `decode(input, output)` and the
`python -m base64` CLI are deferred/excluded from v0.1.0. Public `*_into`
append variants, streaming encoders/decoders, and SIMD optimizations are
deferred beyond v0.1.0; Stage 5 measured the scalar implementation and did not
add SIMD paths (see [`docs/PERFORMANCE_REPORT.md`](docs/PERFORMANCE_REPORT.md)).

## Installation and usage

There is no published package artifact for Base64 v0.1.0 yet. Use the package
directly from this repository with the pinned **Mojo 1.2.0** toolchain by
putting `libraries/base64/mojo` on the compiler include path (see the quick
start below). `libraries/base64/pixi.toml` is provided following repository
convention, but the Pixi CLI was unavailable in this development environment:
no `pixi.lock` is committed and no Pixi solve/install validation is claimed.
The implementation is a native Mojo package (`mojo_base64`); it does not import
Python or depend on `std.base64`.

## Quick start (verified with pinned Mojo 1.2.0)

Create `app.mojo`:

```mojo
from std.collections import List

from mojo_base64 import (
    A85EncodeOptions,
    a85encode,
    b16encode,
    b32encode,
    b64decode,
    b64encode,
    encodebytes,
)


def main() raises:
    var data = List[UInt8](capacity=3)
    data.append(102)
    data.append(111)
    data.append(111)

    var encoded = b64encode(Span(data))
    print("base64:", String(from_utf8=Span(encoded)))  # Zm9v
    print("decoded:", len(b64decode(Span(encoded))))    # 3
    print("base32:", String(from_utf8=Span(b32encode(Span(data)))))
    print("base16:", String(from_utf8=Span(b16encode(Span(data)))))
    print("multiline:", String(from_utf8=Span(encodebytes(Span(data)))))

    var adobe = A85EncodeOptions.with_adobe(True)
    print("ascii85:", String(from_utf8=Span(a85encode(Span(data), adobe))))
```

Run it with the pinned compiler:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/base64/mojo app.mojo
```

Verified output:

```text
base64: Zm9v
decoded: 3
base32: MZXW6===
base16: 666F6F
multiline: Zm9v

ascii85: <~AoDS~>
```

Options are plain structs with default constructors and static builders, for
example:

```mojo
var begin = A85EncodeOptions.with_pad(True)
var decode_opts = A85DecodeOptions.from_ignorechars(" \n".as_bytes())
var b64_decode_opts = B64DecodeOptions.with_validate(True)
var b32_opts = B32DecodeOptions.with_map01("I".as_bytes())
```

## Development status

Stages 1–3 are complete and locally validated with the pinned toolchain:

- Production modules: `__init__`, `common`, `tables`, `base16`, `base32`,
  `base64`, `base85`, `multiline` (8 modules).
- Native Mojo tests: 7 executables, 24 tests, all passing.
- Golden vectors: **4,125** deterministic cases generated by exact CPython
  3.12.3; 3,502 expected successes / 623 expected rejections;
  `generate_vectors.py --check` clean.
- Python compatibility suite: **46 pytest tests** passing under
  `.venv/bin/python` (3.13.14) using exact `/usr/bin/python3.12` (3.12.3).
- Randomized differential campaign: **10,000 valid + 10,000 malformed cases
  per family** (Base16, Base32/Base32hex, Base64, Multiline, Base85, Ascii85)
  = **120,000 cases**, 0 mismatches after the Stage 3 Base32 fix.
- Additional campaigns: 608 boundary-length cases, 256 KiB large-payload
  differential cases, round-trip/metamorphic properties, extreme options,
  malformed CLI frames, repeated malformed inputs, all 256 single-byte Base32
  `map01` values regression, native size-guard arithmetic tests.
- **Stage 3 fix:** Base32 `b32decode` now applies `map01` translation and case
  folding before trailing `=` stripping, matching CPython for arbitrary
  `map01` bytes (e.g. `map01=b"="`); regression coverage added in native,
  Python differential, and all-256-map01 tests.
- Base85/Ascii85 release gate: **passed**; no remaining incompatibilities.
- `pixi` CLI is unavailable in this environment; `libraries/base64/pixi.toml`
  exists following convention, but no Pixi solve/install or lockfile validation
  is claimed, and no `pixi.lock` is fabricated.
- Modular's stdlib already provides `std.base64` (Base16 + Base64 only, with
  different whitespace/padding/API behavior). This port is independent and does
  not depend on or copy it. See `docs/RECONNAISSANCE.md` for the ecosystem and
  licensing audit.
- Stage 4 formal code review completed: no Critical or High findings; 2 Medium
  and 5 Low findings fixed, 1 Low documentation item deferred to release
  catalog integration (`docs/CODE_REVIEW_REPORT.md`). Wrapper `validate`
  extension coverage and the Adobe marker edge test were strengthened; test
  counts remain 46 pytest / 24 native.
- Stage 5 performance benchmarking completed (`docs/PERFORMANCE_REPORT.md`,
  `docs/PERFORMANCE_CHECKLIST.md`, `benchmarks/README.md`): 200 deterministic
  workloads (16 B–8 MiB; all families/options/payload patterns) validated
  byte-for-byte against CPython 3.12.3 before timing, baseline and optimized
  result documents under `benchmarks/results/`, process-level memory probe,
  and six controlled scalar optimization experiments. Key measured gains vs
  baseline: Base64 decode 6.18×, Base16 decode 3.29×, `decodebytes` 3.63×,
  `encodebytes` 1.60×, Base64 encode 1.27× (all with full golden/pytest/native
  revalidation; 4,125 golden cases drift-clean, 46 pytest, 24 native tests).
  Base32*/Base85/Ascii85 remain 1.3–42× faster than CPython; CPython's C
  `binascii` remains faster on large Base64/Base16 encode paths and large
  Base64 decode. No SIMD was added; scalar fast paths are the baseline and
  fallback.
- Stage 6 release preparation completed (`CHANGELOG.md`,
  `docs/RELEASE_NOTES_v0.1.0.md`, `docs/RELEASE_CHECKLIST.md`,
  `docs/GITHUB_RELEASE_DRAFT.md`, root `README.md` catalog/license
  integration). Release gates re-run: golden drift clean (4,125 cases), 46
  pytest tests, 24 native tests, exact CPython 3.12.3 vectors, benchmark
  baseline/optimized/memory artifacts intact (200 workloads each), Ruff,
  compileall, Markdown-link, whitespace, and `git diff --check` checks clean.
  Published by the maintainer as the `base64-v0.1.0` source tag plus GitHub
  Release on 2026-12-18 (release commit
  `c4f0a48 feat(base64): release native Mojo implementation v0.1.0` plus a
  follow-up documentation commit recording publication status).

Pre-existing unrelated working-tree changes (`TIMESTAMP.md`) remain untouched.
The release commit integrated `THIRD_PARTY_NOTICES.md`, `pixi.toml`, the root
`README.md` catalog/license entry, and the root test-runner files; no unrelated
libraries were modified.

## Design, validation, and implementation documents

- [IMPLEMENTATION_NOTES.md](IMPLEMENTATION_NOTES.md) — modules, public API,
  algorithms, tables, ownership, bounds safety, errors, allocation policy,
  known limitations, Stage 3 fix, Stage 5 performance work, and deviations
  from Stage 1 design.
- [CHANGELOG.md](CHANGELOG.md) — v0.1.0 release history (Added, Compatibility,
  Performance, Testing, Known limitations).
- [docs/RELEASE_NOTES_v0.1.0.md](docs/RELEASE_NOTES_v0.1.0.md) — release
  notes for the published v0.1.0 source release.
- [docs/RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md) — release-gate
  checklist with evidence and publication record.
- [docs/GITHUB_RELEASE_DRAFT.md](docs/GITHUB_RELEASE_DRAFT.md) — GitHub
  release description published as `base64-v0.1.0`.
- [docs/DIFFERENTIAL_TEST_REPORT.md](docs/DIFFERENTIAL_TEST_REPORT.md) —
  Stage 3 methodology, deterministic/randomized/malformed/adversarial counts,
  mismatch classification, applied fix, remaining differences, Base85/Ascii85
  gate status.
- [docs/CODE_REVIEW_REPORT.md](docs/CODE_REVIEW_REPORT.md) — Stage 4 findings,
  severity classification, memory/arithmetic/API/harness/documentation review,
  fixes, Stage 5 performance candidates, final assessment.
- [docs/CODE_REVIEW_CHECKLIST.md](docs/CODE_REVIEW_CHECKLIST.md) — checklist
  of all Stage 4 review areas and statuses.
- [docs/PERFORMANCE_REPORT.md](docs/PERFORMANCE_REPORT.md) — Stage 5
  methodology, workloads, correctness gate, baseline and optimized results,
  bottlenecks, optimization experiments, memory, statistical limitations,
  SIMD assessment, reproducibility, final assessment.
- [docs/PERFORMANCE_CHECKLIST.md](docs/PERFORMANCE_CHECKLIST.md) — Stage 5
  environment, correctness gate, workload, measurement, reproducibility,
  optimization, and final validation checklist.
- [docs/COMPATIBILITY_SIGNOFF.md](docs/COMPATIBILITY_SIGNOFF.md) —
  function-by-function compatibility status, intentional deviations,
  unsupported behavior, remaining risks, release blockers, Stage 4
  recommendation.
- [docs/RECONNAISSANCE.md](docs/RECONNAISSANCE.md) — environment, CPython API
  analysis, Mojo capabilities, ecosystem audit, licensing, feasibility.
- [docs/API_SCOPE.md](docs/API_SCOPE.md) — v0.1.0 API, scope matrix, options
  representation, error contract, deferred/excluded functionality.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — source layout, internal
  architecture, data flow, tables, memory safety, SIMD strategy.
- [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md) — CPython
  behavior, implemented Mojo behavior, deviations, error mapping, verification
  status.
- [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md) — native tests, golden
  vectors, differential harness, randomized and robustness tests, executed
  commands.
- [docs/TOOLCHAIN_FEASIBILITY.md](docs/TOOLCHAIN_FEASIBILITY.md) — live Mojo
  1.2.0 probes, verified APIs, compiler limitations, SIMD feasibility, risks.
- [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) — Stages 2–5
  implementation sequence and status, module breakdown, Stage 3/4 status,
  Stage 5 benchmark results and dependencies.
- [benchmarks/README.md](benchmarks/README.md) — benchmark harness layout,
  commands, methodology, dataset/result links, and limitations.
