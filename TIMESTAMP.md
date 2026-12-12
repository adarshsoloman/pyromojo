# Work Log — 2026-12-01

## PyroMojo Heapq — Phase 3.2 verification and Phase 4 implementation

### Toolchain

- Confirmed the project virtual environment compiler is Mojo **1.2.0 (`2016d0cd`)** using `.venv/bin/python .venv/bin/mojo --version`.
- The system `mojo` on `PATH` is 1.0.0. The virtualenv launchers have stale shebang paths in this checkout, so project scripts now run Mojo through the venv Python and pytest as `.venv/bin/python -m pytest`.
- Verified `List[Int64]` construction, append, indexing, indexed assignment, carry-and-shift mutation, last-element `pop()`, and the `heappop` mutation sequence under the target compiler.
- Confirmed empty `List.pop()` crashes with an out-of-bounds assertion; public `heappop` and `heapreplace` check for emptiness and raise `Error("heap is empty")` before mutation.

### Algorithm verification

- Independently validated the approved early-stop sift-down in Python: **81,462 exhaustive cases**, **10,000 seeded randomized cases**, and targeted child-selection/termination cases passed.
- Compared a Python simulation of the five approved operations with `heapq`: **125,000 randomized operation steps** passed, checking return values, invariants, errors, and logical contents.

### Phase 4 implementation

Implemented the approved native `List[Int64]` min-heap subset:

- `heapify`
- `heappush`
- `heappop`
- `heappushpop`
- `heapreplace`

Added shared sift-up and early-stop sift-down helpers, a private framed CLI for compatibility tests, native tests, Python differential tests, and Heapq documentation. Added Heapq to the repository's explicit native-suite and compatibility registries. Updated the root README library index and test counts.

### Verification run

- Mojo native Heapq suite: **14 passed, 0 failed**.
- `.venv/bin/python scripts/check_compatibility.py --library heapq`: compiler check/build succeeded; **2 pytest tests passed**.
- Invoked the same compatibility test functions under system **Python 3.12.3**: edge cases and **2,000 seeded operations** passed against that interpreter's standard-library `heapq`.
- Ruff lint and format checks for Heapq and the modified test scripts passed.
- `git diff --check` passed; Heapq Mojo diagnostics reported no errors or warnings.

### Files changed

- Added `libraries/heapq/` implementation, CLI, README, native tests, and Python compatibility tests.
- Updated root `README.md`, `scripts/run_all_tests.py`, and `scripts/check_compatibility.py`.
- Added this `TIMESTAMP.md` work log.

### Not done today

- The full repository-wide test pipeline was not run; only the Heapq native and compatibility workflows were run.
- Heapq benchmarks were completed in Phase 6; results and raw data are under `libraries/heapq/benchmarks/results/`.
- At the Phase 4 implementation checkpoint, standalone packaging and release had not been performed, and no release commit, push, or tag had been created.

# Work Log — 2026-12-04

## PyroMojo — Pixi workspace migration and regression validation

### Workspace

- Added a root Pixi workspace manifest and lockfile, plus independent Pixi manifests and lockfiles for `msgpack`, `levenshtein`, `bitarray`, `audioop`, `heapq`, and `resampy`.
- Added `scripts/run_library_tests.py` to orchestrate each library's available vector/golden checks, Python compatibility tests, and native Mojo tests.
- Updated the root README with Pixi setup and per-library workflow guidance while preserving the existing `pyproject.toml` and `uv.lock` setup.
- Kept library source implementations and CI configuration unchanged.

### Validation

- Verified Mojo **1.2.0 (`2016d0cd`)**.
- All seven Pixi lockfiles (root and six library projects) passed `pixi lock --check` and were already up to date.
- All six individual Pixi `test` tasks passed: **775 Python tests** and **460 native Mojo tests**, with **0 failures and 0 skips**.
  - MessagePack: 129 Python, 79 Mojo; 162 vector cases.
  - Levenshtein: 25 Python, 40 Mojo; 434 vector cases.
  - Bitarray: 391 Python, 74 Mojo; generated vector files matched.
  - Audioop: 136 Python, 105 Mojo; 1,277 reference cases matched using the CPython 3.12.3 reference environment.
  - Heapq: 4 Python, 18 Mojo; no separate vector check.
  - Resampy: 90 Python, 144 Mojo; golden vectors matched the generator.
- All six `build-cli` tasks completed successfully. Resampy test task also built its CLI and native test binaries.
- `uv lock --check` and `git diff --check` passed. The Pixi test run emitted some non-fatal compiler/runtime warnings.
- Tests and builds were run on Linux x86-64 only. Cross-platform runtime checks were not performed. Benchmarks and the root aggregate test task were not run; individual library tasks covered the requested regression suites.

### Commit and push

- Committed and pushed the Pixi workspace changes to `main`: **`e547db1`** (`feat(pixi): add multi-project workspace and validate all libraries`).
- Confirmed the branch was up to date with `origin/main` and the working tree was clean after the push.

# Work Log — 2026-12-09

## PyroMojo Statistics v0.1.0 — Release

### Release

- Published the native Mojo Statistics v0.1.0 source release with the 15 implemented functions and documented numerical and compatibility limitations.
- Release commit: **`29baaf339b1949b078a850f9ecf3ffc1fc695b5c`** (`feat(statistics): release native Mojo statistics library`).
- Created and pushed annotated tag **`statistics-v0.1.0`**, pointing to the release commit.
- Published the GitHub release: [Statistics v0.1.0 — Native Mojo Statistical Computing Library](https://github.com/adarshsoloman/pyromojo/releases/tag/statistics-v0.1.0).

### Verification

- Confirmed Mojo **1.2.0 (`2016d0cd`)** and CPython **3.12.3**.
- Statistics tests passed: **12 native Mojo tests** and **4 Python compatibility tests**. The differential campaign included **57 hand-written cases** and **1,805 deterministic generated cases**; six documented subnormal standard-deviation differences were checked against a Decimal oracle.
- Root `test-statistics` and full root test aggregation passed. Root and Statistics Pixi lock checks, Ruff lint, Ruff formatting, and `git diff --check` passed.
- Published the two-run benchmark report at `libraries/statistics/benchmarks/performance-report.md`. It records 260 correctness-gated workloads per run and explicitly limits conclusions to the measured batch workloads and host.
- Verified that remote `main` and the pushed tag resolve to the release commit, the GitHub release is visible, and the working tree is clean.

# Work Log — 2026-12-12

## PyroMojo Difflib v0.1.0 — Release

### Release

- Published the native Mojo Difflib v0.1.0 source release covering `Match`,
  `Opcode`, `SequenceMatcher` (`find_longest_match`, matching blocks, opcodes,
  grouped opcodes, and ratios), `get_close_matches`, and eager
  `unified_diff`/`context_diff`.
- Release commit: **`a414dfc29796a6b41d4a8b661f471d37e1ded232`**
  (`feat(difflib): release native Mojo implementation v0.1.0`).
- Created and pushed annotated tag **`difflib-v0.1.0`** (object
  `eca6296acfaa45fd1db40bf897dee6c9df3f633a`), pointing to the release commit.
- Published the GitHub release:
  [Difflib v0.1.0](https://github.com/adarshsoloman/pyromojo/releases/tag/difflib-v0.1.0)
  (published, not draft/prerelease; 0 binary assets).

### Verification

- Confirmed Mojo **1.2.0 (`2016d0cd`)** and CPython **3.12.3**.
- Native Mojo suite: **19 tests passed** (10 SequenceMatcher, 5 text diff,
  4 close matches).
- CPython 3.12.3 differential suite: **9 pytest tests passed**, covering
  **43 golden vectors**, **620 seeded randomized requests**, and
  **5 native error-contract cases**; golden drift check up to date.
- Benchmark correctness: **81/81 primary and 7/7 reuse workloads exact** before
  timing; the Phase 5 `results/baseline.json` was preserved unchanged.
- README/release example compiled and ran; Ruff check and format check passed
  repository-wide; `git diff --check` was clean.
- Verified remote `main` and the pushed tag resolve to the release commit, the
  GitHub release is visible, and the working tree is clean. Pixi was
  unavailable, so no solve/install or lockfile validation is claimed.

### Files changed

- Added `libraries/difflib/RELEASE_NOTES.md`.
- Updated `libraries/difflib/README.md` (release status and performance
  section) and `libraries/difflib/pixi.toml` (source-release description).
- Updated root `README.md` (library catalog, counts, benchmark summary,
  reference-license table, repository structure tree).
- Implementation, tests, vectors, benchmark suite, and performance report were
  included in the preceding **`94f7861`** commit.

### Notes

- The release documents the high-entropy linear keyed-index limitation and does
  not claim universal performance superiority over CPython.
- Deferred APIs (`Differ`, `ndiff`, `restore`, `HtmlDiff`, `diff_bytes`) remain
  unimplemented and are not advertised.
