# hashlib v0.1.0 — Release Checklist

Date: 2026-12-31
Repository: `https://github.com/adarshsoloman/pyromojo`
Branch: `main` · Release tag: `hashlib-v0.1.0`
Library: `libraries/hashlib/` · Package: `mojo_hashlib`
License: Apache-2.0 · Reference: CPython 3.12.3

**Status:** Published 2026-12-31 (2026-12-31T09:17:00Z UTC) as source tag
`hashlib-v0.1.0` plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0>).
Release commit `7d4cd405096d124591ee8e30b9cca0acb3de6f99`; annotated tag object
`010c08d3c0c9a9028107be5c393d38a6cabe4f25`. See
[`PHASE_6_REPORT.md`](PHASE_6_REPORT.md) for the full publication record.

## 1. Environment

| Component | Verified value |
| --- | --- |
| Mojo | `.pixi/envs/default/bin/mojo` → `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → `Python 3.12.3` |
| Python driver | `.venv/bin/python` → `Python 3.13.14` |
| Ruff | `.venv/bin/ruff` → `ruff 0.17.4` |
| Host | AMD Ryzen 7 6800H, x86_64, 16 logical CPUs, ~14.8 GiB RAM |
| OS / kernel | Ubuntu, Linux `7.0.0-28-generic` |
| Git branch / HEAD | `main`, entry HEAD `424b868` (`docs(binascii): timestamp v0.1.0 release`) |
| Remote | `origin` → `https://github.com/adarshsoloman/pyromojo.git` |
| GitHub CLI | `gh` authenticated as `adarshsoloman` (scopes include `repo`) |
| Pixi CLI | unavailable (`pixi: not found`); no Pixi validation claimed |

The system Mojo executable was not used. CPython 3.12.3 is never replaced by
the Python 3.13 driver as the compatibility oracle.

## 2. Repository state at phase entry

- Branch `main`, entry HEAD `424b8689840831b35e415d36a08327f74fb7742a`.
- Existing tags: `audioop-v0.1.0`, `base64-v0.1.0`, `binascii-v0.1.0`,
  `bisect-v0.1.0`, `bitarray-v0.1.0`, `csv-v0.1.0`, `difflib-v0.1.0`,
  `fractions-v0.1.0`, `heapq-v0.1.0`, `levenshtein-v0.1.0`, `re-v0.1.0`,
  `statistics-v0.1.0`, `struct-v0.1.0`, and `v0.1.0`.
- `hashlib-v0.1.0` did not exist locally or remotely before release.
- Only untracked files under `libraries/hashlib/` were present; no unrelated
  tracked changes.
- Source audit found and removed one generated native benchmark executable
  (`benchmarks/results/bin/benchmark_hashlib`); no bytecode, caches, secrets,
  or other temporary artifacts remain in the release tree.

## 3. Release gate

- [x] Source audit completed.
- [x] No accidental secrets or credentials.
- [x] No unnecessary build artifacts (binary removed; benchmark results kept).
- [x] Public API verified.
- [x] Version metadata consistent.
- [x] License verified (Apache-2.0; root `LICENSE`).
- [x] Third-party notices reviewed (library-local `THIRD_PARTY_NOTICES.md`).
- [x] README verified (source-only workflow; examples compiled and run).
- [x] Changelog completed (`CHANGELOG.md`).
- [x] Release notes completed (`RELEASE_NOTES.md`).
- [x] All correctness tests pass.
- [x] Static validation passes.
- [x] Documentation links pass.
- [x] Benchmark results preserved (`raw_results.json`, `summary.json`,
  raw logs, `workloads.bin`).
- [x] Only intended `libraries/hashlib/` files staged.
- [x] Tag name checked for local/remote conflicts (absent).
- [x] Remote repository verified.
- [x] Authentication available.

## 4. Final validation commands and results

| Check | Result |
| --- | --- |
| `.venv/bin/python libraries/hashlib/tests/run_tests.py` | 44 native + 4 smoke passed, 0 failed |
| `.venv/bin/python libraries/hashlib/scripts/run_differential.py` | 5,190 cases: 5,181 passed, 9 expected deviations, 0 failed; SHAKE guards 4/4 |
| `.venv/bin/python libraries/hashlib/scripts/run_official_vectors.py` | 59/59 passed, 0 failed |
| `/usr/bin/python3.12 libraries/hashlib/python_reference/cpython_behavior_probes.py --check` | passed |
| `.venv/bin/python libraries/hashlib/probes/run_probes.py --check` | passed |
| `.venv/bin/ruff check libraries/hashlib` | all checks passed |
| `.venv/bin/ruff format --check libraries/hashlib` | clean |
| `.venv/bin/python -m compileall -q libraries/hashlib` | passed |
| `.venv/bin/python libraries/hashlib/scripts/validate_artifacts.py` | JSON/TOML/Markdown links OK |
| `git --no-pager diff --check` / `git --no-pager diff --cached --check` | clean |

Full machine-readable command results are stored in
[`benchmarks/results/regression_checks.json`](../benchmarks/results/regression_checks.json).
Pixi CLI validation remains explicitly unavailable.

## 5. Repository and distribution

- Source release only: `libraries/hashlib/` in the PyroMojo monorepository.
- No standalone wheel, Conda package, `.mojopkg`, or binary artifact is
  published.
- The Phase 6 release commit modified only `libraries/hashlib/`; a
  post-publication repository-integration follow-up updated root `README.md`,
  root `THIRD_PARTY_NOTICES.md`, root `pixi.toml` task graph, and test wiring,
  and added `libraries/hashlib/pixi.toml`. No other libraries or lockfiles were
  modified.

## 6. Publication verification

- **Release commit:** `7d4cd405096d124591ee8e30b9cca0acb3de6f99`
  (`feat(hashlib): add native Mojo hashing library v0.1.0`), 79 files under
  `libraries/hashlib/`, pushed to `origin/main` (non-force).
- **Annotated tag:** `hashlib-v0.1.0` — tag object
  `010c08d3c0c9a9028107be5c393d38a6cabe4f25`, target commit
  `7d4cd405096d124591ee8e30b9cca0acb3de6f99`
  (`PyroMojo hashlib v0.1.0 — initial native Mojo implementation`), pushed to
  `origin` as a new tag and verified via `git ls-remote` (tag object and
  peeled commit match).
- **Remote branch:** `origin/main` advanced `424b868..7d4cd40`; a documentation
  follow-up commit (`docs(hashlib): mark v0.1.0 release as published`) on
  `main` records these verified release identifiers; the tag remains on the
  release commit.
- **GitHub Release:** `PyroMojo hashlib v0.1.0` at
  <https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0>,
  tag `hashlib-v0.1.0`, published `2026-12-31T09:17:00Z`, `draft=false`,
  `prerelease=false`, 0 assets, source release only. Verified with
  `gh release view`.
- **Pixi CLI:** unavailable (`pixi: not found`); no Pixi validation claimed.
