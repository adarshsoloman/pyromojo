# Phase 6 report — `csv` v0.1.0 release preparation

Date: 2026-12-20
Branch: `main` · Preparation baseline HEAD: `9721f1d`
(`perf(csv): benchmark v0.1.0 and optimize writer emission path (phase 5)`)

**Publication record (2026-12-20):** Following explicit authorization, the
prepared changes were committed as `c62ba6f`
(`feat(csv): release native Mojo implementation v0.1.0`), pushed to
`origin/main`, tagged with annotated tag `csv-v0.1.0` (remote tag object
`6def4f85395364fe80ea8cee081781768f631c8d`), and published as the source-only
GitHub Release
<https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0>
(verified: `draft=false`, `prerelease=false`, 0 assets). A follow-up
`docs(csv): mark v0.1.0 release as published` commit updates status
documentation. The preparation sections below are preserved as the
pre-publication audit record.

## 1. Release-readiness assessment

CSV v0.1.0 is prepared as a source release candidate inside the PyroMojo
monorepo. All requested preparation gates passed with the pinned toolchain:
the implementation and public API are unchanged from the accepted Phase 2–5
state; 24 native Mojo tests and 23 Python tests pass; the 874-case golden
corpus drift check is clean; benchmark result artifacts validate and were
preserved unchanged; repository integration, licensing notices, version
metadata, README catalog, changelog, release notes, and GitHub Release draft
are complete; and static checks pass.

Preparation itself performed no publication actions; publication was executed
after explicit authorization as recorded above and in §17. The Pixi CLI is
unavailable in this environment, so no Pixi solve/install/task validation,
no `pixi.lock`, and no full `scripts/run_all_tests.py` run is claimed; root
integration was validated directly with the pinned toolchain.

## 2. Root integration changes

- **Root `pixi.toml`:** added `test-csv = "pixi run --manifest-path
  libraries/csv/pixi.toml test"` and added `"test-csv"` to the root `test`
  task's `depends-on` list.
- **`libraries/csv/pixi.toml`:** updated description to `"PyroMojo native
  Mojo csv port (v0.1.0 source release)."`; changed `test` to `python
  ../../scripts/run_library_tests.py csv` matching existing library
  conventions; retained `test-python = "python -m pytest -q tests/python"`.
- **`scripts/run_all_tests.py`:** registered the CSV native suite
  (`libraries/csv/tests/mojo`, includes `libraries/csv/mojo` and
  `libraries/csv/tests/mojo`, prefix `csv_`, tests `test_dialect`,
  `test_parser`, `test_writer`, `test_utf8`, `test_safety`); added
  `_csv_reference_python()` requiring exact CPython 3.12.3 at
  `/usr/bin/python3.12`; added the CSV golden-vector drift check.
- **`scripts/run_library_tests.py`:** added CSV vector drift command and
  exact-CPython-3.12.3 reference helper, updated usage text, and selected
  `libraries/csv/tests/python` for CSV pytest execution.
- **Root `README.md`:** added CSV (13) library catalog row, updated measured
  totals (13 implemented, 7,423 golden cases, 600 native + 897 pytest cases),
  added CSV benchmark summary, added CSV license/attribution row, documented
  CSV/Struct/Base64 lockfile limitation and 13-project task graph, and updated
  repository structure tree. At preparation time CSV was marked release
  candidate — awaiting publication; the publication follow-up updates it to
  Source tag + GitHub Release.
- **`THIRD_PARTY_NOTICES.md`:** added CSV reference/notice section (CPython
  3.12.3 PSF-2.0 behavioral reference only; no source copied; no third-party
  implementation dependency; derived data documentation).

No changes were made to root test-runner scripts outside the minimal CSV
integration, and no unrelated library was modified.

## 3. Licensing and notice assessment

- PyroMojo implementation code is Apache-2.0 under root `LICENSE`.
- The behavioral reference is CPython 3.12.3 standard-library `csv` and
  `_csv`, PSF-2.0, used only for tests and behavioral/differential comparison.
- No CPython source code is vendored or copied; the implementation was
  independently written. No third-party Mojo/CSV implementation is copied,
  imported, or used as a dependency.
- Golden vectors and benchmark data are derived from observed CPython 3.12.3
  behavior; the generated benchmark dataset `workloads.bin` is gitignored.
- `THIRD_PARTY_NOTICES.md` now documents these points. No licensing ambiguity
  was identified for publication.

## 4. Version and metadata audit

- Intended release version: **CSV v0.1.0**; proposed tag `csv-v0.1.0`.
- Consistent version references are present in `libraries/csv/README.md`,
  `libraries/csv/pixi.toml`, `libraries/csv/CHANGELOG.md`,
  `docs/RELEASE_NOTES_v0.1.0.md`, `docs/GITHUB_RELEASE_DRAFT.md`, and root
  `README.md`.
- Public package exports and implementation files were not changed.
- Existing dependency pins (`mojo ==1.2.0`, `python ==3.12.3`, pytest range)
  were not changed or fabricated; no `pixi.lock` was created.
- At preparation time CSV status was consistently "release candidate /
  awaiting publication"; the publication follow-up marks it published after
  verified commit, tag, and GitHub Release completion.

## 5. Changelog and release-note summary

- Created `libraries/csv/CHANGELOG.md` (Keep a Changelog style) covering:
  native package exports, dialect configuration, reader and writer behavior,
  safety/error contract, tests and differential harness, benchmarks,
  documentation, compatibility scope, measured performance, testing results,
  and known limitations. Marked prepared/publication pending at preparation;
  updated to published in the follow-up commit.
- Created `libraries/csv/docs/RELEASE_NOTES_v0.1.0.md`: release status,
  overview, features, public API, verified usage example, supported reader and
  writer behavior, errors, CPython 3.12.3 compatibility scope and deferred
  features, performance summary with measured caveats, test commands, toolchain
  requirements, license/attribution, and repository/document links.
- Created `libraries/csv/docs/GITHUB_RELEASE_DRAFT.md`: prepared description
  for stable source-only release `PyroMojo CSV v0.1.0` with tag `csv-v0.1.0`;
  explicitly marked not published and awaiting Checkpoint C authorization at
  preparation; updated to published in the follow-up commit.
- Created `libraries/csv/docs/RELEASE_CHECKLIST.md` with per-gate status and
  pending publication checkpoints at preparation; updated with the verified
  publication record in the follow-up commit.

## 6. Documentation validation

- Updated `libraries/csv/README.md` status at preparation to Phase 6 release
  preparation complete — awaiting publication authorization; the follow-up
  commit marks it published. Updated root-integration description and added
  links to changelog, release notes, checklist, GitHub release draft, and this
  report.
- Verified documentation commands and the public usage example against the
  actual package/CLI. The README/release-notes example compiled and ran with
  the pinned compiler, printing:
  `2 first, and foremost`, default `\r\n` output
  `name,note\r\nAda,"first, and foremost"\r\n`, tab output, and `"x,y",z`.
- Local Markdown link validation (excluding fenced/inline code) passed over
  all CSV docs plus root `README.md` and `THIRD_PARTY_NOTICES.md` — exact
  counts are recorded in §15 below.
- Whitespace validation and `git diff --check` passed.
- Historical Phase 1–5 reports were not rewritten; Phase 6 adds current
  release-preparation documents and updates the library status/links only.

## 7. Functional test results

Pinned environment: Mojo 1.2.0 (`2016d0cd`) at
`.pixi/envs/default/bin/mojo`, `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`,
CPython oracle exact 3.12.3 at `/usr/bin/python3.12`, test driver
`.venv/bin/python` (3.13.14, orchestration only), Ruff 0.17.4.

| Validation | Command | Actual result |
|---|---|---|
| CSV local suite | `.venv/bin/python libraries/csv/tests/run_tests.py` | 24 native tests passed; 874 cases drift clean; 23 Python tests passed; `csv: all tests passed` |
| Golden drift check | `/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check` | `874 cases, drift check clean` |
| Root library runner (direct) | `PATH="$PWD/.pixi/envs/default/bin:$PATH" MODULAR_HOME="$PWD/.pixi/envs/default/share/max" .venv/bin/python scripts/run_library_tests.py csv` | Mojo version verified; drift clean; 23 passed; five native executables passed (4+5+5+4+6 = 24); `csv: all tests passed` |
| Public API example | pinned `mojo run -I libraries/csv/mojo /tmp/csv_release_example.mojo` | exit 0; output matched expected parse/write values |
| Benchmark results validation | `.venv/bin/python libraries/csv/benchmarks/scripts/validate_results.py <file>` | valid for baseline/optimized (50 workloads, 3 runs) and both 27-workload experiments |
| Ruff lint | `.venv/bin/ruff check libraries shared scripts` | `All checks passed!` |
| Ruff format check | `.venv/bin/ruff format --check libraries shared scripts` | `375 files already formatted` |
| Python compileall | `.venv/bin/python -m compileall -q libraries/csv/tests libraries/csv/benchmarks scripts` | exit 0 |
| TOML parse validation | Python `tomllib` on `pixi.toml` and `libraries/csv/pixi.toml` | both parsed; `test-csv` present; CSV tasks present |
| Link/whitespace/diff checks | local Markdown scanner; whitespace scan; `git --no-pager diff --check` | clean (see §15) |
| Full repository runner / Pixi tasks | `pixi`/`scripts/run_all_tests.py` | **not executed**: Pixi CLI unavailable; no validation claimed |

Phase 3 differential evidence (already accepted and re-checked for integrity):
874 golden cases and 4,654 differential requests with zero mismatches; 23
Python tests include differential, randomized, metamorphic, and adversarial
coverage within the approved v0.1.0 scope. Golden corpus was not modified.

## 8. Benchmark artifact validation

All benchmark artifacts under `libraries/csv/benchmarks/results/` were left
unchanged (no rerun, no overwrite, no deletion):

- `baseline.json`: 50 workloads, 3 runs, validation stream 129,076,169 bytes.
- `optimized.json`: 50 workloads, 3 runs, validation stream 129,076,169 bytes.
- `experiment_writer_glyphs.json`: 27 workloads, 3 runs, 51,582,084-byte
  validation stream.
- `experiment_writer_lt_fastpath.json`: 27 workloads, 3 runs, 51,582,084-byte
  validation stream.
- `memory.json`: 16 measurements; empty-dataset baselines Mojo 18,956 KiB and
  CPython 19,184 KiB; preserved unchanged.

Reported measured highlights reused accurately in release documents:
parse median 0.80× (Mojo faster 6/23; up to 2.10× at 1M mixed rows; 0.41× on
long-field profiles), write median 1.03× (Mojo faster 15/27), overall median
0.90× (21/50), writer optimization 1.21× median Mojo per-op gain over baseline,
1M-row peak RSS 183,756 vs 511,716 KiB (parse) and 216,224 vs 358,260 KiB
(write). All performance statements remain workload- and environment-scoped.

## 9. Repository integration validation

- `scripts/run_library_tests.py csv` executed successfully with the pinned
  `mojo` first on `PATH`, exercising the newly integrated CSV suite entry,
  exact-CPython-3.12.3 golden-vector check, CSV pytest directory selection,
  and native build/run loop.
- `scripts/run_all_tests.py` registers CSV suite and drift check; Python
  syntax/import loading of the runner succeeded through the shared runner
  module, but full execution was not performed because the script requires
  Pixi and exits when it is unavailable. This limitation is documented in the
  README, checklist, release notes, and this report.
- Root `pixi.toml` and library `pixi.toml` parsed via `tomllib`; `test-csv`
  and delegated CSV tasks are present. No Pixi execution or lockfile is
  claimed.
- No root task/runner changes were made beyond the minimal CSV integration.

## 10. Git working-tree status

At preparation time HEAD remained `9721f1d`; no commit had been created. The
preparation working-tree snapshot was:

```text
 M README.md
 M THIRD_PARTY_NOTICES.md
 M libraries/csv/README.md
 M libraries/csv/pixi.toml
 M pixi.toml
 M scripts/run_all_tests.py
 M scripts/run_library_tests.py
?? libraries/csv/CHANGELOG.md
?? libraries/csv/docs/GITHUB_RELEASE_DRAFT.md
?? libraries/csv/docs/PHASE_6_REPORT.md
?? libraries/csv/docs/RELEASE_CHECKLIST.md
?? libraries/csv/docs/RELEASE_NOTES_v0.1.0.md
```

No unrelated tracked modifications existed. After authorization, those files
were committed as `c62ba6f`, pushed, tagged as `csv-v0.1.0`, and published as
the GitHub Release; the follow-up docs commit marks the release published.
Generated Python caches (if any) and
`libraries/csv/benchmarks/datasets/workloads.bin` are gitignored.
`TIMESTAMP.md` remains untouched and gitignored.

## 11. Intended commit contents

Committed at Checkpoint A as `c62ba6f`
(`feat(csv): release native Mojo implementation v0.1.0`), classified as:

1. **CSV release documentation (new):**
   `libraries/csv/CHANGELOG.md`,
   `libraries/csv/docs/RELEASE_NOTES_v0.1.0.md`,
   `libraries/csv/docs/RELEASE_CHECKLIST.md`,
   `libraries/csv/docs/GITHUB_RELEASE_DRAFT.md`,
   `libraries/csv/docs/PHASE_6_REPORT.md`.
2. **CSV library metadata/README (modified):**
   `libraries/csv/pixi.toml`, `libraries/csv/README.md`.
3. **Root repository integration (modified):**
   `pixi.toml`, `scripts/run_all_tests.py`, `scripts/run_library_tests.py`,
   `README.md`.
4. **Licensing/notices (modified):** `THIRD_PARTY_NOTICES.md`.

No CSV implementation source, test file, golden vector, or benchmark result
file was modified by Phase 6. No unrelated files were staged.

## 12. Commit message

```text
feat(csv): release native Mojo implementation v0.1.0
```

## 13. Annotated tag

Tag name: `csv-v0.1.0` — annotated tag created and pushed after authorization;
points to `c62ba6f` (remote tag object
`6def4f85395364fe80ea8cee081781768f631c8d`).

Annotation message:

```text
PyroMojo CSV v0.1.0

Native Mojo implementation of the approved v0.1.0 CSV subset, verified
differentially against CPython 3.12.3 and benchmarked over 50 workloads.
```

## 14. GitHub release description status

Published from `libraries/csv/docs/GITHUB_RELEASE_DRAFT.md`: title
`PyroMojo CSV v0.1.0`, tag `csv-v0.1.0`, stable, source-only release with no
uploaded assets. Verified at
<https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0> as
non-draft, non-prerelease, and 0 assets. The description accurately states the
implemented v0.1.0 API, compatibility scope, deferred features, measured
performance caveats, and license/attribution.

## 15. Final static validation results

- Markdown local-link validation over root `README.md`,
  `THIRD_PARTY_NOTICES.md`, and all `libraries/csv/**/*.md`: **122 local
  links checked in 31 files, 0 broken** (fenced and inline code excluded).
- Whitespace validation: 0 trailing-whitespace lines across the same Markdown
  document set; `git --no-pager diff --check` clean.
- Ruff check/format and Python compileall passed as recorded in §7; final
  rerun reported `375 files already formatted`.
- Final direct integration rerun
  (`scripts/run_library_tests.py csv` with pinned Mojo on `PATH`): golden drift
  check clean, 23 Python tests passed, 24 native tests passed across five
  executables, `csv: all tests passed`, exit 0.
- No secrets or placeholder URLs are included in the changes. User-facing
  release documents use the verified repository URL
  `https://github.com/adarshsoloman/pyromojo` and relative in-repo paths.

## 16. Remaining blockers and limitations

- **No publication blockers remain:** after explicit authorization,
  commit/push (Checkpoint A), annotated tag (Checkpoint B), and GitHub
  Release publication (Checkpoint C) were completed and verified.
- **Pixi unavailable:** `pixi: not found`; no `pixi.lock` was created, no Pixi
  solve/install/task execution was validated, and the full
  `scripts/run_all_tests.py` run (which requires Pixi) was not executed.
  Root integration was validated through direct `run_library_tests.py csv`
  execution with the pinned toolchain.
- **Known product limitations (by design, documented):** deferred features
  are not implemented; no standalone package artifact; parser/writer
  performance is workload-dependent (medium-profile parsing and some
  quote/escape/custom-terminator writing remain slower than CPython 3.12.3);
  measurement/environment caveats are recorded in Phase 5/benchmark docs.

## 17. Approval checkpoint status

| Checkpoint | Required action | Status |
|---|---|---|
| A | Commit prepared files and push current branch `main` | **Completed and verified** — `c62ba6f` on `origin/main` |
| B | Create and push annotated tag `csv-v0.1.0` | **Completed and verified** — tag points to `c62ba6f` |
| C | Publish GitHub Release `PyroMojo CSV v0.1.0` | **Completed and verified** — <https://github.com/adarshsoloman/pyromojo/releases/tag/csv-v0.1.0> |

The library is published as source tag `csv-v0.1.0` plus source-only GitHub
Release on 2026-12-20. A follow-up `docs(csv): mark v0.1.0 release as
published` commit updates status documentation on `main`.

**PHASE 6 COMPLETE — CSV v0.1.0 PUBLISHED**
