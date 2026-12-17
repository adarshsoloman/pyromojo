# Struct v0.1.0 — Release Candidate Checklist

**Status:** Release candidate prepared; **uncommitted, untagged, and
unpublished**. Publication actions require explicit, per-action approval as
described in §10.

**Prepared:** 2026-12-17 (UTC) · **Library:** `struct` · **Version:** `0.1.0` ·
**Target tag:** `struct-v0.1.0` · **Repository:**
<https://github.com/adarshsoloman/pyromojo>

This document is the release-readiness artifact for the native Mojo `struct`
port. It records the audit, final validation evidence, proposed tag/release
metadata, and the actions that remain blocked on approval. It does not itself
commit, tag, or publish anything.

## 1. Release readiness verdict

**Ready for release with documented limitations — pending explicit approval.**

- The supported v0.1.0 API, error contract, compatibility matrix, and all
  tested behavior are implemented and independently validated against exact
  CPython 3.12.3 with the pinned Mojo 1.2.0 compiler.
- Documentation is internally consistent and reflects the actual implementation,
  supported subset, intentional deviations, and measured performance (including
  regressions and measurement limitations).
- The release is a **source release inside the PyroMojo monorepo**. No
  standalone package, wheel, binary, or registry publication mechanism exists
  or is claimed.
- The only environment limitation is the unavailability of the Pixi CLI, which
  is documented; no `pixi.lock` was fabricated, and no Pixi solve/install/task
  validation is claimed. All release checks were executed directly with the
  pinned `.pixi/envs/default/bin/mojo` and `/usr/bin/python3.12`.

## 2. Implementation audit (release scope)

Verified from `libraries/struct/mojo/mojo_struct/__init__.mojo` and module
sources:

| Area | Release verification |
|---|---|
| Public exports | `__init__.mojo` re-exports `BinaryWriter`, `BinaryReader`, all `read_*_at`/`write_*_at` functions (including byte helpers), `StructValue` + `SV_*` constants, `FieldSpec`, `StructFormat`, `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`, and eager `iter_unpack`. Internal `write_zeros_at` is not re-exported. |
| Typed layer | `BinaryWriter` owns `List[UInt8]` and supports all scalar widths, Bool, bytes, zero padding, capacity constructor, and `reset()`. `BinaryReader` owns a moved-in list, supports corresponding reads, `seek`, `remaining`, `is_at_end`, and `reset()`. Failed reads preserve the cursor. |
| Scalar codec | Explicit little/big-endian integer conversion; signed/unsigned range validation; binary16/32/64 bit conversion; finite-overflow checks; no unchecked buffer indexing. |
| Bounds/overflow safety | `check_buffer_range` uses subtraction-safe checks; repeat-count and total-size arithmetic are checked; `pack_into` validates offset, extent, and values before writing; failed calls leave destinations unchanged. |
| Value/layout model | `StructValue` flat tags `SV_INT`, `SV_UINT`, `SV_FLOAT`, `SV_BOOL`, `SV_BYTES` with deep-copy/move/deinit and checked accessors. `FieldSpec` records `symbol`, `kind`, `count`, `offset`, `size`, `alignment`. `StructFormat` owns parsed fields and exposes `format()`, `size()`, `fields()`, and all pack/unpack methods. Exposed `StructFormat`/`BinaryReader` state fields are documented as read-only/invariant-sensitive. |
| Error contract | Deterministic Mojo `Error` prefixes `format:`, `value:`, `buffer:`, `offset:`, `size:`; no Python runtime/FFI dependency. |
| Allocation guard | `MAX_PACK_BYTES = 1073741824` (1 GiB) applied in `StructFormat.pack` before allocation; `calcsize`/`pack_into` unaffected. |
| Source changes in Phase 6 | **None.** Only documentation, `pixi.toml` description, root catalog/docs, and benchmark metadata path sanitization changed (see §9). |

## 3. Compatibility audit

Confirmed against `docs/compatibility-matrix.md` and implementation:

- **Prefixes:** `=` (native byte order, standard sizes, no alignment), `<`, `>`,
  `!`. Native `@` and unprefixed non-empty formats are rejected deterministically.
- **Codes:** `x c b B ? h H i I l L q Q e f d s p`; standard sizes and no
  alignment; `l`/`L` are 4 bytes; `s`/`p` use count as byte length.
- **Deferred:** `@` layout/alignment, unprefixed native formats, native-sized
  `l`/`L`, `n`/`N`/`P`, raw-byte format strings, CPython negative-offset rule,
  Python buffer protocol/memoryview, dynamic Python coercion, lazy generators,
  Python exception classes/messages, `Struct` identity/cache semantics, global
  parse cache, compile-time format parsing.
- **Documented intentional deviations:** Mojo `Error` categories; eager
  `iter_unpack`; negative offsets rejected; `0p` empty-result/no-write behavior;
  1 GiB `pack` guard; `String`-only format input; mutable `Span` writable
  buffers; additive `FieldSpec` metadata; NaN payload caveat; fixed-width
  `StructValue` integer model.
- No limitations were hidden or removed to improve release optics.

## 4. Correctness validation (final run)

Executed from the repository root on the final working tree:

```bash
/usr/bin/python3.12 --version
# -> Python 3.12.3

MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo --version
# -> Mojo 1.2.0 (2016d0cd)

/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py --check
# -> golden vectors: 213 cases match CPython 3.12.3

env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py struct
# -> golden vectors: 213 cases match CPython 3.12.3
# -> struct pytest: 36 passed
# -> native: test_codec 5 passed, test_io 5 passed, test_value 3 passed,
#    test_format 15 passed (28 total)
# -> struct: all tests passed

env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python -m pytest -q libraries/struct/tests/python_compat
# -> 36 passed
```

Additional verified checks:

- Seeded randomized differential tests are part of the 36-test pytest suite:
  9 categories, 4,000 cases total, distinct recorded seeds `20261231`–`20261239`.
- Error-contract, deviation, `pack_into` atomicity, and harness-integrity tests
  are included in the passing Python compatibility suite.
- Golden corpus: 213 cases, seed `20261230`, exact CPython 3.12.3 drift check
  passes.
- Benchmark correctness gate (Phase 5, unchanged implementation): 137/137
  workloads matched CPython 3.12.3 before timing; `validate_results.py` reports
  `ok: 137 workloads, 16 categories, 21 samples each` and valid memory document.
- Both README examples were compiled and executed with the pinned Mojo 1.2.0
  binary and produced their expected output (typed example and format example).

## 5. Performance audit

Reviewed `benchmarks/PERFORMANCE_REPORT.md`, `benchmarks/README.md`, and
`benchmarks/results/baseline.json`:

- 137 deterministic workloads across 16 categories; all validated against
  CPython 3.12.3 before timing; 5 warm-ups, 7 samples/run, 3 runs (21 pooled
  samples/workload); recorded host: AMD Ryzen 7 6800H, Linux 7.0.0-28-generic
  x86-64, 14.8 GiB RAM.
- **Overall:** Mojo faster on 90/137 workloads; CPython faster on 47/137.
- **Strengths:** scalar writes median 18.98× (8.8–83.0×), scalar reads median
  22.95× (10.5–58.6×), `BinaryReader` median 16.98×, `BinaryWriter` scalar/
  record construction 3.2–93.1× faster; reusable `pack_into` 1.40–1.93× faster.
- **Regressions preserved and documented:** module-level `pack`/`unpack` median
  0.52×/0.37×; reusable numeric `unpack` 0.53–0.79× (median 0.69×); reusable
  `pack` median 0.98×; bulk `write_bytes` 0.08–0.30× (1.37–1.75 GB/s vs
  CPython 4.54–21.55 GB/s); `>4096s` pack/unpack ~0.03×.
- **Limitations preserve:** process-level peak RSS only (Mojo 69,200 KiB vs
  CPython 70,312 KiB), no CPU pinning/frequency control, 67 workloads with
  >1.5× per-run median spread, no 1M-record stress tier, no profiler.
- No native optimization was applied in Phase 5; Phase 6 did not alter the
  implementation or benchmark timing samples.
- **Phase 6 metadata sanitization:** the recorded `mojo_path` in
  `baseline.json` / `baseline_tables.md` was changed from an absolute
  workspace path to repo-relative `.pixi/envs/default/bin/mojo`, and
  `run_benchmarks.py` now emits a repo-relative path when the binary is under
  the repository root. Timing samples and statistics were not changed.

## 6. Documentation audit and examples

Finalized/updated documentation:

- `libraries/struct/README.md` — full landing page: purpose, native rationale,
  workspace/installation, import, typed API example, format API example,
  format grammar, error handling, compatibility limitations, testing,
  benchmarking, version/license, documentation index, and phase status.
- `libraries/struct/CHANGELOG.md` — Keep a Changelog/SemVer entry for
  `struct-v0.1.0` (release candidate; pending publication).
- `libraries/struct/docs/RELEASE_NOTES_v0.1.0.md` — copy-ready GitHub release
  description; explicitly marked candidate/unpublished.
- `libraries/struct/RELEASE_CHECKLIST.md` — this document.
- `libraries/struct/IMPLEMENTATION_NOTES.md` — status advanced to Phase 6
  release candidate; stale Phase 5 placeholder note removed; Phase 5/6 links
  added.
- `libraries/struct/docs/architecture.md` — status/layout/test-integration
  notes updated through Phase 6; release files listed.
- `libraries/struct/docs/api-scope.md`, `docs/testing-strategy.md`,
  `docs/toolchain-feasibility.md`, `docs/compatibility-matrix.md` — status
  context updated for Phase 5/6 without changing design evidence.
- `libraries/struct/pixi.toml` — version remains `0.1.0`; description now
  identifies the v0.1.0 release candidate.
- Root `README.md` — added Struct row (`Release candidate — pending
  publication`), updated hero counts, benchmark summary note, reference-license
  row, Pixi workspace note, and repository structure. No publication is claimed;
  published source-tag count remains 9.
- `THIRD_PARTY_NOTICES.md` — inspected; existing `struct` entry is accurate
  (CPython 3.12.3 PSF-2.0 behavioral reference only; no CPython or third-party
  Mojo source copied). No changes required.

Link validation: relative Markdown links in root `README.md` and
`libraries/struct/**/*.md` were resolved after final edits; see §8 for the
recorded result. No stale "not started"/placeholder claims remain in current
status documents (historical Phase 1–4 reports retain their historical
statements as evidence logs).

## 7. License and attribution audit

- PyroMojo implementation code: **Apache-2.0** (root `LICENSE`).
- Reference: CPython 3.12.3 standard-library `struct`, **PSF-2.0**, used only
  for behavioral comparison, test-vector generation, and benchmarking; not a
  runtime dependency.
- `THIRD_PARTY_NOTICES.md` §`struct` confirms no CPython source was vendored or
  copied and no third-party Mojo implementation (including
  `amarbaro/mojo-struct`/`pystruct`) was copied, imported, or used as a
  dependency.
- No new dependencies were added. No new third-party notices are required.
- Golden vectors are observed behavioral data, not copied source.

## 8. Static, integrity, and repository checks

```bash
.venv/bin/ruff check libraries/struct
# -> All checks passed!

.venv/bin/ruff format --check libraries/struct
# -> 45 files already formatted

git --no-pager diff --check
# -> exit 0 (clean)

.venv/bin/python libraries/struct/benchmarks/scripts/validate_results.py \
  libraries/struct/benchmarks/results/baseline.json
# -> ok: 137 workloads, 16 categories, 21 samples each
# -> ok: memory document libraries/struct/benchmarks/results/memory.json
```

Integrity audit:

- No secrets, credentials, tokens, or environment-variable dumps in the
  change set.
- Absolute workspace paths removed from the Struct benchmark metadata/report
  and generator (`mojo_path` is repo-relative; reproduction commands use
  repository-root instructions). Canonical `/usr/bin/python3.12` is the
  documented oracle path, not a workspace path.
- Generated `benchmarks/datasets/workloads.bin` and `__pycache__/` directories
  remain ignored and untracked; no crash databases or temporary probe files are
  in the repository.
- No stale TODO/placeholder implying completed functionality.
- No unsupported compatibility or universal speedup claims.
- Release files belong only to `struct` or required root catalog/integration
  changes; no unrelated libraries or shared scripts were modified.
- No `pixi.lock` was created; Pixi CLI remains unavailable (`command -v pixi`
  found nothing).
- Relative-link scan after final edits is recorded in the final report; all
  internal links resolve.

## 9. Change inventory for the release candidate

Modified (tracked, unstaged):

- `README.md` (root catalog/benchmark/reference/license/Pixi structure updates)
- `libraries/struct/README.md`
- `libraries/struct/IMPLEMENTATION_NOTES.md`
- `libraries/struct/pixi.toml`
- `libraries/struct/docs/api-scope.md`
- `libraries/struct/docs/architecture.md`
- `libraries/struct/docs/compatibility-matrix.md`
- `libraries/struct/docs/testing-strategy.md`
- `libraries/struct/docs/toolchain-feasibility.md`
- `libraries/struct/benchmarks/PERFORMANCE_REPORT.md` (removed absolute `cd`
  path; timing data unchanged)
- `libraries/struct/benchmarks/scripts/run_benchmarks.py` (repo-relative
  `mojo_path`)
- `libraries/struct/benchmarks/results/baseline.json` (repo-relative
  `mojo_path`; timing data unchanged)
- `libraries/struct/benchmarks/results/baseline_tables.md` (regenerated table
  metadata path; timing data unchanged)

New (untracked):

- `libraries/struct/CHANGELOG.md`
- `libraries/struct/docs/RELEASE_NOTES_v0.1.0.md`
- `libraries/struct/RELEASE_CHECKLIST.md` (this file)

Required root modification: `README.md` only. No root scripts, Pixi manifests/locks,
or unrelated library files were modified. Nothing is staged.

## 10. Proposed release metadata (not executed)

- **Library:** `struct`
- **Version:** `0.1.0`
- **Git tag:** `struct-v0.1.0` (annotated, matching existing per-library tag
  convention; tagger uses the repository's configured Git identity)
- **Proposed tag target:** the release commit that contains this checklist and
  the finalized documentation (current base HEAD is
  `12b175bdb5e019d2c824ab8dfb3636415d571569`; the release commit is not yet
  created)
- **Proposed annotated tag message:**

  ```text
  PyroMojo Struct v0.1.0

  Native Mojo struct release validated against CPython 3.12.3. See libraries/struct/docs/RELEASE_NOTES_v0.1.0.md for scope, validation, performance, and known limitations.
  ```

- **Proposed release commit message:** `feat(struct): release native Mojo implementation v0.1.0`
- **Proposed GitHub release title:** `PyroMojo struct v0.1.0`
- **Proposed GitHub release body:** contents of
  [`docs/RELEASE_NOTES_v0.1.0.md`](docs/RELEASE_NOTES_v0.1.0.md)
- **Proposed release contents:** source-only monorepo release; no standalone
  package/binary assets; `CHANGELOG.md`, `docs/RELEASE_NOTES_v0.1.0.md`,
  finalized README/checklist, implementation/tests/vectors/benchmarks, and root
  documentation integrated in the release commit.
- **Post-publication follow-up:** after the tag and GitHub release exist, a
  subsequent approved commit may update the root catalog status from
  "Release candidate — pending publication" to the actual tag/release status;
  do not claim publication before it happens.
- No release URL is invented here; do not create or claim a GitHub release
  until explicitly authorized.

## 11. Approval gate and current Git state

Current state verified before this checklist was written:

- Branch: `main`
- HEAD: `12b175bdb5e019d2c824ab8dfb3636415d571569`
  (`perf(struct): complete Phase 5 benchmark suite and performance report`)
- Remote tracking: `origin/main` at `12b175b`
- Staged files: **none**
- Commit/push/tag/GitHub release performed in Phase 6: **none**
- Working tree: modified/untracked files listed in §9 only

Required separate approvals (each action is independently blocked):

1. **"Approve commit"** — authorizes creating the release-candidate commit
   from the reviewed working-tree changes.
2. **"Approve push"** — authorizes pushing that specified commit to
   `origin/main` (does not authorize tag/release).
3. **"Approve tag"** — authorizes creating `struct-v0.1.0` at the specified
   commit/tag target (does not authorize a GitHub release).
4. **"Approve GitHub release"** — authorizes publishing the GitHub release
   with the specified title/body from `docs/RELEASE_NOTES_v0.1.0.md`.

No approval has been given in this phase. Await explicit authorization for the
next action.
