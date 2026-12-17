# Base64 v0.1.0 — Release Candidate Checklist

**Status:** Published as source tag `base64-v0.1.0` plus GitHub Release. The
release-candidate audit, approval gate, and pre-publication snapshot below are
retained as the historical review record.

**Prepared:** 2026-12-18 (UTC) · **Library:** `base64` · **Version:** `0.1.0` ·
**Tag:** `base64-v0.1.0` · **Release title:** `PyroMojo Base64 v0.1.0` ·
**Repository:** PyroMojo monorepo (branch `main`, pre-release base HEAD
`1af99d2`)

This document is the release-readiness artifact for the native Mojo `base64`
port. Status key: **Passed** = executed with evidence; **Failed** = executed
and failed; **Blocked** = cannot execute in this environment; **Pending** =
awaiting approval/action.

## 1. Release readiness verdict

**Release-ready with documented limitations — approved and published as `base64-v0.1.0`.**

- The approved v0.1.0 API, error contract, compatibility matrix, scalar fast
  paths, and all tested behavior are implemented and re-validated against
  exact CPython 3.12.3 with pinned Mojo 1.2.0.
- Documentation is internally consistent and reflects the implemented surface,
  intentional deviations, measured performance (including cases where
  CPython is faster), and known limitations.
- Stage 6 prepared release metadata only: root catalog/license integration,
  changelog, release notes, this checklist, and a GitHub Release draft. No
  codec behavior, public API, dependency, or benchmark result file was
  changed.
- The only environment limitation is that the Pixi CLI is unavailable, so
  full-repository `scripts/run_all_tests.py` validation remains unavailable and
  no `pixi.lock` exists; library-level gates were executed directly with the
  pinned toolchain.
- All publication actions (commit, push, tag, GitHub Release) were explicitly
  approved and completed on 2026-12-18; see §12.

## 2. Environment verification — Passed

| Item | Verified result |
|---|---|
| Branch / HEAD | `main` / `1af99d2 docs(struct): mark v0.1.0 release as published` |
| Mojo | `.pixi/envs/default/bin/mojo --version` → `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| System Mojo | Not used; `.pixi/envs/default/bin/mojo` explicitly pinned |
| CPython oracle | `/usr/bin/python3.12 --version` → `Python 3.12.3` |
| Driver Python | `.venv/bin/python --version` → `Python 3.13.14` (orchestration/pytest only) |
| Ruff | `.venv/bin/ruff --version` → `ruff 0.17.4` |
| Pixi | `pixi --version` → `/bin/sh: 2: pixi: not found` (**Blocked** for Pixi/full-repo validation) |
| `.venv/bin/mojo` | Present, reports `Mojo 1.2.0 (2016d0cd)`; does not satisfy `run_all_tests.py`'s Pixi requirement for Fractions |
| Working tree (pre-release snapshot) | Pre-existing modifications preserved: `THIRD_PARTY_NOTICES.md`, `TIMESTAMP.md`, `pixi.toml`, `scripts/run_all_tests.py`, `scripts/run_library_tests.py`; untracked `libraries/base64/`; Stage 6 added root `README.md` modification |

## 3. API and implementation audit — Passed

Verified from `libraries/base64/mojo/mojo_base64/__init__.mojo`, family modules,
`docs/API_SCOPE.md`, `docs/COMPATIBILITY_MATRIX.md`, and library `README.md`:

- **Exports (26):** `b16encode`, `b16decode`, `b32encode`, `b32decode`,
  `b32hexencode`, `b32hexdecode`, `b64encode`, `b64decode`,
  `standard_b64encode`, `standard_b64decode`, `urlsafe_b64encode`,
  `urlsafe_b64decode`, `encodebytes`, `decodebytes`, `b85encode`,
  `b85decode`, `a85encode`, `a85decode`; option structs `B64EncodeOptions`,
  `B64DecodeOptions`, `B32DecodeOptions`, `A85EncodeOptions`,
  `A85DecodeOptions`; constants `MAXLINESIZE`, `MAXBINSIZE`,
  `MAX_OUTPUT_BYTES`. All 26 names appear in `README.md` and `API_SCOPE.md`;
  no private helper is exported.
- **Constants:** `MAXLINESIZE = 76`, `MAXBINSIZE = 57`,
  `MAX_OUTPUT_BYTES = 1073741824` (1 GiB) match `common.mojo` /
  `multiline.mojo` and documentation.
- **Options/defaults:** all five options structs and their default
  constructors/builders match `API_SCOPE.md` and source:
  - `B64EncodeOptions`: `has_altchars=False`; `with_altchars` validates
    length 2 (`value: altchars must have length 2`).
  - `B64DecodeOptions`: `validate=False`, `has_altchars=False`;
    `with_altchars`, `with_validate`.
  - `B32DecodeOptions`: `casefold=False`, `has_map01=False`; `with_map01`
    records length/first byte; `b32decode` rejects invalid length after
    input `% 8` check (`value: map01 must have length 1`).
  - `A85EncodeOptions`: `foldspaces=False`, `wrapcol=0`, `pad=False`,
    `adobe=False`; `with_pad`, `with_adobe`, `with_foldspaces`.
  - `A85DecodeOptions`: `foldspaces=False`, `adobe=False`, 256-bit
    `ignore_mask` defaulting to space/tab/newline/CR/VT (not form feed);
    `with_adobe`, `with_foldspaces`, `from_ignorechars`, `ignores`.
- **Error prefixes/behavior:** `alphabet:`, `padding:`, `length:`, `overflow:`,
  `value:`, `size:` documented consistently in `README.md`,
  `docs/API_SCOPE.md`, `docs/COMPATIBILITY_MATRIX.md`, and
  `docs/COMPATIBILITY_SIGNOFF.md`; internal `buffer:` documented as not
  reachable from valid public loop bounds.
- **Deferred/excluded clearly identified:** legacy file-object `encode`/
  `decode`, `python -m base64` CLI, public `*_into`, streaming classes, SIMD
  paths, and Python `str`/buffer-protocol inputs are consistently marked
  deferred/excluded; no unsupported feature is advertised.
- **Stage 5 optimized paths and fallbacks:** `IMPLEMENTATION_NOTES.md` §3/§12
  and `ARCHITECTURE.md` §4/§9 document the arithmetic Base64/Base16 decode
  fast paths, permissive Base64 streaming fast path, arithmetic/unrolled
  Base64 encoding, direct `encodebytes` append, and the retained original
  scalar state machines as exact fallbacks; `README.md` and
  `PERFORMANCE_REPORT.md` accurately summarize them. `B16_DECODE` was removed
  from `tables.mojo`; docs reflect this.
- **Stage 6 code changes:** **None** to production Mojo code, public API,
  golden vectors, or benchmark result files. Only documentation, root README,
  and a non-functional `pixi.toml` description update
  (`v0.1.0 release candidate` at preparation, now `v0.1.0 source release`)
  were made.
- **Findings/fixes:** no release-blocking API or implementation
  inconsistency found. `docs/RELEASE_CHECKLIST.md` and release docs added;
  `CHANGELOG.md` added.

## 4. Compatibility gate — Passed

- **Oracle:** exact `/usr/bin/python3.12` = CPython 3.12.3; `/usr/bin/python3.12
  libraries/base64/tests/vectors/generate_vectors.py --check` →
  `golden vectors: 4125 cases, drift check clean`.
- **Stage 3 campaign evidence (unchanged):** 4,125 golden vectors (3,502
  success / 623 rejection expected), 120,000 seeded randomized differential
  cases (60,000 valid + 60,000 malformed across six families), 608 boundary
  cases, 256 KiB large-payload cases, round-trip/metamorphic properties,
  adversarial/CLI-frame/error-contract tests, all-256-`map01` regression
  cases, and Base85/Ascii85 release gate PASSED. One Base32 `map01`
  translate-before-padding-strip defect was found and fixed in Stage 3.
- **Stage 4/5 revalidation:** compatibility matrix/sign-off remain accurate;
  Stage 5 scalar fast paths were revalidated by the full suite and exact
  benchmark gate; docs were not weakened.
- **Current compatibility claims:** all supported functions are "Exact
  behavior verified" except the documented wrapper `validate` API extension on
  `standard_b64decode`/`urlsafe_b64decode` ("Behavior verified with documented
  deviation", default matches CPython). Intentional native differences are
  documented in `COMPATIBILITY_MATRIX.md` and `COMPATIBILITY_SIGNOFF.md`.
- **Golden vectors:** not regenerated or edited in Stage 6.

## 5. Native and Python tests — Passed

Executed command:

```bash
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py base64
```

Result (exit 0):

- `/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py
  --check` → `golden vectors: 4125 cases, drift check clean`
- pytest (`libraries/base64/tests/python_compat`) → **46 passed**
- Native Mojo test executables (pinned Mojo 1.2.0), all passed:
  - `test_base16`: 3/3
  - `test_base32`: 5/5
  - `test_base64`: 4/4
  - `test_base85`: 4/4
  - `test_multiline`: 2/2
  - `test_options`: 4/4
  - `test_safety`: 2/2
  - Total **24/24 native tests**
- Final line: `base64: all tests passed`

No test was skipped, weakened, removed, or modified in Stage 6.

## 6. Static validation — Passed

| Check | Result |
|---|---|
| `.venv/bin/ruff check libraries shared scripts` | `All checks passed!` (exit 0) |
| `.venv/bin/ruff format --check libraries shared scripts` | `326 files already formatted` (exit 0) |
| `.venv/bin/python -m compileall -q libraries/base64/tests libraries/base64/benchmarks` | exit 0; generated caches removed afterward |
| Markdown local-link validation (library + root README, excluding fenced/inline code) | 86 local links checked across 25 Markdown files, 0 missing targets |
| Trailing whitespace scan on library files | 0 trailing-whitespace matches |
| `git --no-pager diff --check` | exit 0 |
| Pixi/full-repo validation | **Blocked** — `pixi: not found`; `scripts/run_all_tests.py` exits when Pixi is absent (Fractions isolated workspace requires Pixi). Full repository suite was not run/claimed. |

## 7. Benchmark integrity — Passed

Verified under `libraries/base64/benchmarks/results/` without rerunning or
overwriting anything:

| Artifact | Status |
|---|---|
| `baseline.json` | Exists, 496,545 bytes; 200 workloads, 7 codecs, 3 runs; SHA-256 `b19bbf9a82d6aa2e473cea5962efe796382d341474e10acfac9f3c337e36cb54` |
| `optimized.json` | Exists, 495,235 bytes; 200 workloads, 7 codecs, 3 runs; SHA-256 `04d8cb4a9ff3bcf00eccfe7c2429bf5b5d24d3d694728fee8ba700e8c4de04cc` |
| `memory.json` | Exists, 1,158 bytes; Mojo peak RSS 167,028 KiB; CPython peak RSS 524,788 KiB |
| Distinctness | Baseline and optimized files are distinct files (`True`), same 200 workload ids; baseline timestamp `2026-12-17T21:20:25.568862+00:00`, optimized `2026-12-17T21:41:28.068149+00:00` |
| Structural validation | `validate_results.py baseline.json` → `ok: 200 workloads, 7 codecs, 3 runs`; `validate_results.py optimized.json` → same; memory document `ok` |
| Correctness gates | Baseline 200/200 and optimized 200/200 exact byte matches against CPython 3.12.3 (recorded in Stage 5; artifacts unchanged) |
| No overwrite/regeneration | Stage 6 did not run the benchmark campaign or modify `baseline.json`, `optimized.json`, `memory.json`, or `experiment_*.json` |

**Known metadata limitation:** the existing baseline/optimized JSON
`environment.mojo_path` records the host's absolute workspace path; these
files were intentionally left untouched in Stage 6 to preserve the recorded
benchmark artifacts and avoid overwriting results. This is machine-local
metadata only, not a functional benchmark result.

## 8. Documentation audit — Passed

Created/updated for Stage 6:

- `libraries/base64/CHANGELOG.md` — Keep a Changelog-style v0.1.0 entry
  (Added, Compatibility, Performance, Testing, Known limitations).
- `libraries/base64/docs/RELEASE_NOTES_v0.1.0.md` — complete release notes
  published with the release.
- `libraries/base64/docs/RELEASE_CHECKLIST.md` — this document.
- `libraries/base64/docs/GITHUB_RELEASE_DRAFT.md` — GitHub release
  description published as the release body for `base64-v0.1.0`.
- `libraries/base64/README.md` — Stage 6 release-candidate status,
  installation/usage note, release document index, preserved Stage 1–5
  history.
- `libraries/base64/IMPLEMENTATION_NOTES.md` — added §13 Stage 6 release
  preparation and updated document index/status.
- `libraries/base64/pixi.toml` — description identified the v0.1.0 release
  candidate at preparation and now says v0.1.0 source release
  (name/version/tasks/dependencies unchanged).
- Root `README.md` — added Base64 row (`Source tag + GitHub Release`),
  reference-license row (CPython 3.12.3 base64, PSF-2.0
  behavioral reference only), honest-benchmark paragraph/link, summary counts
  updated for Base64's 4,125 vectors / 24 native / 46 pytest / 200 benchmark
  workloads, repository tree entry, and Pixi lockfile/workspace notes
  (twelve library projects; Base64 has no lockfile).

Consistency verified across:

- `README.md` — installation/usage, supported codecs, public API, option
  structs/defaults, errors, limitations, toolchain, testing, benchmark link,
  licensing/attribution, version/status.
- `IMPLEMENTATION_NOTES.md`, `docs/API_SCOPE.md`, `docs/ARCHITECTURE.md` —
  modules, public API, options/defaults, error contract, scalar fast paths and
  fallbacks, allocation policy, deviations.
- `docs/COMPATIBILITY_MATRIX.md`, `docs/COMPATIBILITY_SIGNOFF.md` — all
  supported function statuses, intentional deviations, deferred/excluded APIs.
- `docs/DIFFERENTIAL_TEST_REPORT.md`, `docs/TESTING_STRATEGY.md` — Stage 3
  campaigns, harness, and current test commands.
- `docs/CODE_REVIEW_REPORT.md`, `docs/CODE_REVIEW_CHECKLIST.md` — Stage 4
  findings/fixes; L-06 root README catalog/license item now resolved in
  Stage 6.
- `docs/PERFORMANCE_REPORT.md`, `docs/PERFORMANCE_CHECKLIST.md` — methodology,
  baseline/optimized results, bottlenecks, experiments, memory, limitations,
  SIMD assessment; no performance claims changed.
- `benchmarks/README.md`, `benchmarks/datasets/README.md`,
  `benchmarks/results/README.md` — harness, dataset format/sampling, result
  files, commands, limitations.

All `libraries/base64` Markdown local links validated (86 local links across 25
files including root `README.md`, 0 missing targets); no stale "Stage 6 pending"
status remains in library README; historical Stage 1–5 statuses remain labeled
as historical.

## 9. Licensing audit — Passed

- **PyroMojo implementation license:** Apache-2.0 (root `LICENSE`); library
  README, root README table, and release notes state Apache-2.0 for PyroMojo
  code.
- **Reference:** CPython 3.12.3 standard-library `base64` and `binascii`
  (PSF-2.0). Root `THIRD_PARTY_NOTICES.md` already has a Base64 section
  stating it is used only for tests/behavioral comparison, no CPython source
  is vendored/copied, codecs are independently implemented from RFC 4648,
  RFC 1924, and Adobe Ascii85, and no third-party Mojo implementation
  (including `std.base64` and community packages) is copied/imported/used.
  No notice change was needed in Stage 6.
- **Root README license table:** Base64 row added: CPython 3.12.3
  standard-library `base64` — PSF-2.0; behavioral reference only.
- **Golden vectors:** derived data recorded from observed CPython 3.12.3
  behavior; documented in `THIRD_PARTY_NOTICES.md` and library docs.
- **Dependencies:** no new runtime or test dependency added in Stage 6 (or
  Stage 2); no third-party code copied; no redistribution uncertainty
  identified for Base64 formats (published RFCs/Adobe format).
- **Library licensing documentation:** present in `README.md`,
  `docs/RELEASE_NOTES_v0.1.0.md`, `CHANGELOG.md`, and root notices.

## 10. Repository integration — Passed (static inspection; Pixi execution blocked)

Inspectable without Pixi:

- `libraries/base64/pixi.toml`: workspace name `pyromojo-base64`, version
  `0.1.0`, pinned Python `==3.12.3`, Mojo `==1.2.0`, pytest `>=8,<10`;
  tasks `test = "python ../../scripts/run_library_tests.py base64"` and
  `test-python = "python -m pytest -q tests/python_compat"`. No extra
  dependency or fake lockfile; `libraries/base64/pixi.lock` does not exist.
- Root `pixi.toml`: `test-base64` task delegates to
  `pixi run --manifest-path libraries/base64/pixi.toml test`; `test` task
  includes `test-base64` in its `depends-on` list.
- `scripts/run_all_tests.py`: `MOJO_SUITES` includes Base64's 7 native test
  executables and includes; vector drift check uses exact CPython 3.12.3
  oracle; base64 is not in `VECTOR_COMMANDS` there; pytest runs repo-wide.
- `scripts/run_library_tests.py`: usage lists `base64`, `VECTOR_COMMANDS`
  maps `base64` to `libraries/base64/tests/vectors/generate_vectors.py
  --check`, and exact-oracle helper requires `/usr/bin/python3.12` 3.12.3.
- Package structure: `mojo/mojo_base64/` (8 modules), `tests/mojo/`,
  `tests/python_compat/`, `tests/vectors/`, `benchmarks/`, `docs/`; package
  name `mojo_base64` consistent across README/API/docs/manifest.
- **Blocked:** Pixi CLI unavailable; `pixi install`, `pixi run ... test` and
  full `scripts/run_all_tests.py` were not executed. No installation
  instructions imply Pixi validation succeeded; README documents the missing
  lockfile/Pixi limitation.

## 11. Git hygiene — Passed

Pre-release snapshot (retained as historical audit):

- Pre-existing tracked modifications preserved unchanged: `THIRD_PARTY_NOTICES.md`,
  `TIMESTAMP.md`, `pixi.toml`, `scripts/run_all_tests.py`,
  `scripts/run_library_tests.py`.
- Stage 6 intentional tracked modification: root `README.md` (catalog/license
  integration).
- Stage 6 new/modified files within `libraries/base64/`:
  `CHANGELOG.md`, `README.md`, `IMPLEMENTATION_NOTES.md`, `pixi.toml`,
  `docs/RELEASE_NOTES_v0.1.0.md`, `docs/RELEASE_CHECKLIST.md`,
  `docs/GITHUB_RELEASE_DRAFT.md` (plus Stage 1–5 untracked library tree).
- No `__pycache__`, `.pytest_cache`, `*.pyc`, temporary binaries, compiler
  crash dumps, or accidental benchmark dataset staging under
  `libraries/base64/` after final cleanup; `benchmarks/datasets/workloads.bin`
  remains gitignored and generated.
- Nothing was staged and no commit, push, tag, or release had been created at
  the time of preparation; `git diff --check` was exit 0.
- The unrelated `TIMESTAMP.md` modification was left untouched; publication
  committed only explicit Base64 release paths.

## 12. Publication record — Published

Explicit maintainer approval was given and all actions were completed on
2026-12-18:

- [x] Staged and committed the release changes in
      `c4f0a48 feat(base64): release native Mojo implementation v0.1.0`
      (96 files: `libraries/base64/`, root `README.md`,
      `THIRD_PARTY_NOTICES.md`, `pixi.toml`, `scripts/run_all_tests.py`,
      `scripts/run_library_tests.py`; unrelated `TIMESTAMP.md` left
      uncommitted).
- [x] Pushed `main` and the tag to `origin`.
- [x] Created annotated source tag `base64-v0.1.0`.
- [x] Created GitHub Release `PyroMojo Base64 v0.1.0` from
      `docs/GITHUB_RELEASE_DRAFT.md` (no assets):
      <https://github.com/adarshsoloman/pyromojo/releases/tag/base64-v0.1.0>.
- [x] Published as the latest non-draft, non-prerelease GitHub Release; this
      follow-up documentation commit records the publication status.
