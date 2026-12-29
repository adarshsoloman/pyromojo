# binascii (Mojo port)

**Status:** Phase 6 — Release Preparation & Publication — **v0.1.0 published
2026-12-29** as source tag `binascii-v0.1.0` plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/binascii-v0.1.0>;
published 2026-12-29T18:16:09Z UTC). The native `mojo_binascii` package
implements the approved CPython 3.12.3 `binascii` surface under
`libraries/binascii/mojo/mojo_binascii/`, passed the formal Phase 3
differential, golden, exhaustive, randomized, metamorphic, and adversarial
suites with zero mismatches, passed the Phase 4 independent engineering review,
completed Phase 5 correctness-gated benchmarking against CPython 3.12.3 (152
workloads, 5 runs), and completed Phase 6 release preparation, root
integration, and publication. Publication verification is recorded in
[`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md) and
[`docs/PHASE_6_REPORT.md`](docs/PHASE_6_REPORT.md). See also
[`docs/PERFORMANCE.md`](docs/PERFORMANCE.md),
[`docs/OPTIMIZATION_REPORT.md`](docs/OPTIMIZATION_REPORT.md), and
[`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md).

- **Target library:** CPython 3.12.3 `binascii` (`/usr/bin/python3.12`)
- **Package:** `mojo_binascii` under
  `libraries/binascii/mojo/mojo_binascii/`
- **Target compiler:** Mojo 1.2.0 (`2016d0cd`) at
  `.pixi/envs/default/bin/mojo`
- **Target release:** `binascii-v0.1.0`
- **License:** Apache-2.0 for PyroMojo code; CPython is a PSF-2.0 behavioral
  oracle only (no CPython source copied or vendored)

## Release and workspace usage

- **Release form:** v0.1.0 is a source release inside the PyroMojo monorepo
  (`libraries/binascii/`), published as source tag `binascii-v0.1.0` plus a
  source-only GitHub Release. No standalone wheel/Conda/`.mojopkg` artifact is
  produced. See [`RELEASE_NOTES.md`](RELEASE_NOTES.md),
  [`CHANGELOG.md`](CHANGELOG.md), and
  [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md).
- **Using the package:** add `-I libraries/binascii/mojo` to the pinned Mojo
  1.2.0 compiler invocation (see [Quick start](#quick-start-verified-with-pinned-mojo-120)).
- **Workspace manifest:** `libraries/binascii/pixi.toml` (workspace
  `pyromojo-binascii`, version `0.1.0`); its `test` task delegates to
  `scripts/run_library_tests.py binascii`, and the root `pixi.toml` exposes
  `test-binascii` plus includes it in the root `test` task graph. The Pixi CLI
  is unavailable in this environment, so no Pixi solve/install/lock or task
  execution validation is claimed.

## Implemented v0.1.0 surface

All 12 approved functions/aliases are implemented with native byte operations:

- **Hexadecimal:** `a2b_hex`, `b2a_hex`, `hexlify`, `unhexlify` (including
  single-byte separator and `bytes_per_sep` grouping with C-int range check)
- **Base64:** `a2b_base64` (`strict_mode`), `b2a_base64` (`newline`)
- **UU:** `a2b_uu`, `b2a_uu` (`backtick`)
- **Quoted-printable:** `a2b_qp` (`header`), `b2a_qp` (`quotetabs`, `istext`,
  `header`)
- **Checksums:** `crc32`, `crc_hqx`
- **Constants:** `MAX_OUTPUT_BYTES` (`1073741824`), `MAX_UU_BYTES` (`45`)

Inputs are borrowed `Span[UInt8, _]` byte spans; codec outputs are owned
`List[UInt8]` lists; checksums return `UInt32`/`UInt16`. All byte values
`0x00`–`0xFF` and embedded NULs are preserved; arbitrary binary data never
passes through Unicode conversion. No Python runtime, FFI, or `std.base64`
dependency is used.

Historical HQX functions (`a2b_hqx`, `b2a_hqx`, `rlecode_hqx`,
`rledecode_hqx`) are absent from CPython 3.12.3 and are not implemented.

The Phase 1 approved error model uses deterministic Mojo `Error` categories
(`alphabet:`, `padding:`, `length:`, `overflow:`, `size:`, plus internal
`buffer:`) rather than Python exception types. `binascii.Error`/`Incomplete`
are not reproduced as classes; `Incomplete` had no raise path in CPython 3.12.3
probes. See [`docs/ERRORS.md`](docs/ERRORS.md) and
[`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md).

## Quick start (verified with pinned Mojo 1.2.0)

Create `app.mojo`:

```mojo
from std.collections import List
from mojo_binascii import a2b_hex, b2a_base64, b2a_hex, crc32

def main() raises:
    var data = List[UInt8](capacity=3)
    data.append(102)
    data.append(111)
    data.append(111)
    print("hex:", String(from_utf8=Span(b2a_hex(Span(data)))))
    print("base64:", String(from_utf8=Span(b2a_base64(Span(data), newline=False))))
    var hex_text = String("666f6f")
    print("decoded_len:", len(a2b_hex(hex_text.as_bytes())))
    print("crc32:", crc32(Span(data)))
```

Run with the pinned compiler:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/binascii/mojo app.mojo
```

Verified output:

```text
hex: 666f6f
base64: Zm9v
decoded_len: 3
crc32: 2356372769
```

`String(from_utf8=...)` is used only where the output is known ASCII hex/Base64;
binary results remain `List[UInt8]`.

## Testing

- Native Mojo: 7 executables / 35 tests, all passing (`tests/mojo/`; one
  decode-output-independence/input-immutability regression test added in
  Phase 4).
- Python smoke: 5 pytest tests, all passing via a private framed CLI
  (`tests/python/`).
- Phase 3 CPython 3.12.3 compatibility suite (`tests/python/run_phase3.py`):
  - Golden corpus: 6,920 / 6,920 passed; drift check 5 / 5 files match.
  - Curated live differential: 6,920 / 6,920 passed.
  - Exhaustive single-byte: 5,888 / 5,888 passed (256 values × 23 configs).
  - Exhaustive ordered two-byte: 1,507,328 / 1,507,328 passed (65,536 pairs ×
    23 configs).
  - Three-byte deterministic partition: 62,192 / 62,192 passed (2,704 triples ×
    23 configs; the full 16.7M space was not exhausted).
  - Randomized differential: 4,800 / 4,800 passed (4 fixed seeds).
  - Metamorphic properties: 960 / 960 assertions passed.
  - Adversarial: 1,242 / 1,242 cases and 10 / 10 private-CLI framing checks
    passed.
  - Total in-scope mismatches: 0. Machine-readable results:
    [`tests/python/reports/phase3_results.json`](tests/python/reports/phase3_results.json).
- Phase 4 independent review probes: 232,279 additional targeted/edge-case
  and boundary-matrix comparisons matched CPython 3.12.3 (0 mismatches; not
  part of the Phase 3 suite counts); details in
  [`docs/CODE_REVIEW.md`](docs/CODE_REVIEW.md).
- Run native + smoke tests with
  `.venv/bin/python libraries/binascii/tests/run_tests.py`.
- Run the Phase 3 suite with
  `.venv/bin/python libraries/binascii/tests/python/run_phase3.py`; check golden
  drift with `.venv/bin/python libraries/binascii/tests/python/generate_golden.py --check`.
- `pixi` CLI is unavailable in this environment (`pixi: not found`); the
  library manifest `pixi.toml` follows repository convention, but no Pixi
  solve/install/lock validation is claimed.

## Benchmarking (Phase 5)

Reproducible correctness-gated benchmarks compare `mojo_binascii` with CPython
3.12.3 across 152 workloads (5 operand sizes, 5 data patterns, options).
Measured summary (speedup = CPython median ÷ Mojo median; >1 means Mojo faster):

- Family medians: hex 0.33×, base64 0.31×, UU 3.20×, quoted-printable 0.78×,
  checksum 1.00×.
- CPython is faster in bulk for hex/Base64/CRC-32 and most QP cases; Mojo is
  faster for UU encoding and most 16-byte operands; CRC-HQX and large QP encode
  are near parity. These are workload-specific measurements, not a universal
  performance claim.
- CRC-32 now uses an immutable precomputed `StaticTuple` table; 16 B batch
  latency improved from 160.81 ns to 12.92 ns (Mojo 12.4× faster on that
  workload; vs CPython 0.56× → 6.91×).
- Correctness gate: 152/152 workloads byte-exact vs CPython 3.12.3 before timing.

Run the suite (from repository root):

```bash
export MODULAR_HOME="$PWD/.pixi/envs/default/share/max"
.venv/bin/python libraries/binascii/benchmarks/scripts/run_benchmarks.py \
  --runs 5 --output libraries/binascii/benchmarks/results/optimized.json
```

See [`benchmarks/README.md`](benchmarks/README.md) for dataset generation,
baseline/optimized workflow, tables, and limitations. Raw results are under
[`benchmarks/results/`](benchmarks/results/README.md).

## Documentation

Release v0.1.0:

- [CHANGELOG.md](CHANGELOG.md) — Keep a Changelog entry for `binascii-v0.1.0`.
- [RELEASE_NOTES.md](RELEASE_NOTES.md) — v0.1.0 release notes (API,
  compatibility scope, limitations, performance, toolchain, validation).
- [docs/RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md) — release-readiness
  audit, validation results, and publication checkpoints.
- [docs/GITHUB_RELEASE_DRAFT.md](docs/GITHUB_RELEASE_DRAFT.md) — source-only
  GitHub Release body.
- [docs/PHASE_6_REPORT.md](docs/PHASE_6_REPORT.md) — Phase 6 completion report.

Phase 5 performance:

- [docs/PERFORMANCE.md](docs/PERFORMANCE.md) — environment, methodology,
  operation-by-operation results, scaling, batch vs single-call latency,
  pattern/option effects, bottlenecks, and limitations.
- [docs/OPTIMIZATION_REPORT.md](docs/OPTIMIZATION_REPORT.md) — CRC-32
  investigation, implemented static-table change, before/after evidence,
  rejected/deferred candidates, and trade-offs.
- [docs/PHASE_5_REPORT.md](docs/PHASE_5_REPORT.md) — Phase 5 completion report.
- [benchmarks/README.md](benchmarks/README.md) — benchmark harness layout,
  reproduction commands, sampling profile, and interpretation notes.
- [benchmarks/results/README.md](benchmarks/results/README.md) — baseline/optimized
  JSON schemas and result files.

Phase 4 review and documentation:

- [docs/CODE_REVIEW.md](docs/CODE_REVIEW.md) — independent code review
  methodology, security/arithmetic/memory/API/error/test/maintainability
  review, and independent edge-case probe results.
- [docs/REVIEW_FINDINGS.md](docs/REVIEW_FINDINGS.md) — all review findings with
  severity, root cause, reproduction, resolution, regression reference, and
  status.
- [docs/PHASE_4_REPORT.md](docs/PHASE_4_REPORT.md) — Phase 4 completion report
  with validation results, file changes, and Phase 5 readiness.

Phase 3 validation:

- [docs/PHASE_3_REPORT.md](docs/PHASE_3_REPORT.md) — Phase 3 completion report
  (golden/differential/exhaustive/randomized/metamorphic/adversarial results,
  coverage limits, validation, Git status).
- [docs/PHASE_3_COMPATIBILITY_REPORT.md](docs/PHASE_3_COMPATIBILITY_REPORT.md) —
  detailed per-API compatibility findings and error-ordering evidence.
- [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md) —
  function-by-function CPython 3.12.3/Mojo compatibility matrix (Phase 3
  verified statuses).
- [tests/python/run_phase3.py](tests/python/run_phase3.py) — Phase 3 suite
  runner; [tests/python/oracle_cli.py](tests/python/oracle_cli.py) — pinned
  CPython 3.12.3 oracle; [tests/python/golden/](tests/python/golden/) —
  deterministic golden corpus;
  [tests/python/reports/phase3_results.json](tests/python/reports/phase3_results.json)
  — machine-readable results.

Phase 2 implementation and validation:

- [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) — modules, algorithms,
  ownership, error model, resource limits, compiler constraints, deviations.
- [docs/ERRORS.md](docs/ERRORS.md) — categories, exact messages, invalid-input
  behavior, bounds/overflow, compatibility differences.
- [docs/PHASE_2_REPORT.md](docs/PHASE_2_REPORT.md) — Phase 2 completion report
  with test counts, validation, and Git status.

Phase 1 design artifacts (preserved):

- [docs/RECONNAISSANCE.md](docs/RECONNAISSANCE.md) — environment, live CPython
  3.12.3 API inventory, observed behavior and quirks, repository conventions.
- [docs/API_SCOPE.md](docs/API_SCOPE.md) — approved v0.1.0 scope, Mojo
  signatures, option representation, error model, deferred/excluded items.
- [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md) —
  function-by-function CPython/Mojo compatibility contract and quirk mapping.
- [docs/MOJO_FEASIBILITY.md](docs/MOJO_FEASIBILITY.md) — verified Mojo 1.2.0
  buffer, option, table, arithmetic, and bounds findings.
- [docs/ALGORITHM_RESEARCH.md](docs/ALGORITHM_RESEARCH.md) — algorithm,
  complexity, overflow, and reference-vector notes.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — proposed module layout,
  ownership model, data flow, validation, and error propagation.
- [docs/SECURITY_ANALYSIS.md](docs/SECURITY_ANALYSIS.md) — input/output
  amplification, checked arithmetic, resource-limit rationale, security scope.
- [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md) — Phase 2 native,
  Phase 3 golden/differential/randomized/metamorphic/adversarial test design.
- [docs/BENCHMARKING_STRATEGY.md](docs/BENCHMARKING_STRATEGY.md) — Phase 5
  workload, measurement, correctness-gate, memory, and reproducibility plan.
- [docs/ECOSYSTEM_AUDIT.md](docs/ECOSYSTEM_AUDIT.md) — Mojo stdlib/community
  and PyroMojo duplication search results.
- [docs/LICENSING_PROVENANCE.md](docs/LICENSING_PROVENANCE.md) — CPython
  reference status, algorithm/spec references, generated-data provenance.
- [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) — Phase 2 module
  sequence, deliverables, and acceptance gates.
- [docs/PHASE_1_REPORT.md](docs/PHASE_1_REPORT.md) — Phase 1 completion report.
- [probes/cpython_behavior_probes.py](probes/cpython_behavior_probes.py) and
  [probes/cpython_behavior_results.json](probes/cpython_behavior_results.json)
  — deterministic CPython 3.12.3 oracle probes.
- [probes/mojo/](probes/mojo/) — isolated Mojo 1.2.0 feasibility probes.

## Repository state

Phase 6 completed release preparation and root integration: added the library
row, benchmark paragraph, license attribution, and repository-structure entry
to root `README.md`; added the `binascii` notice to
`THIRD_PARTY_NOTICES.md`; added `test-binascii` to root `pixi.toml` and the
`binascii` entry to root `scripts/run_all_tests.py` and
`scripts/run_library_tests.py`; updated the library `pixi.toml` test task; and
created the v0.1.0 release documentation under this directory. Production Mojo
modules, tests, golden corpus, probes, and benchmark results were not modified.
No historical Phase 1–5 artifacts were removed or rewritten. The generated
`benchmarks/datasets/workloads.bin` remains gitignored and is not published.
Pixi is unavailable (`pixi: not found`), and no Pixi validation is claimed.

Publication verified: release commit
`8064ceab67169ca8fe014d22d20ec1cd752d8280`
(`release(binascii): prepare v0.1.0`); annotated source tag `binascii-v0.1.0`
(tag object `b2f0dde8b3eaece30dfa739368b02388b424d573`) pointing to that
commit; source-only GitHub Release `PyroMojo binascii v0.1.0`
(<https://github.com/adarshsoloman/pyromojo/releases/tag/binascii-v0.1.0>,
published `2026-12-29T18:16:09Z` UTC, `draft=false`, `prerelease=false`,
0 assets). Post-publication status documentation is committed on `main`.
