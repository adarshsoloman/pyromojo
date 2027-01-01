# Phase 6 report — Release Preparation & Publication (`mojo_hashlib` v0.1.0)

**Library:** `hashlib` (`mojo_hashlib`) · **Release:** `v0.1.0`
(`hashlib-v0.1.0`) · **Date:** 2026-12-31 · **Repository:**
<https://github.com/adarshsoloman/pyromojo> · **License:** Apache-2.0
**Reference:** CPython 3.12.3 · **Compiler:** Mojo 1.2.0 (`2016d0cd`)

**Status:** Published 2026-12-31 (2026-12-31T09:17:00Z UTC) as source tag
`hashlib-v0.1.0` plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0>).
Release commit: `7d4cd405096d124591ee8e30b9cca0acb3de6f99`. Annotated tag
object: `010c08d3c0c9a9028107be5c393d38a6cabe4f25` (target commit
`7d4cd405096d124591ee8e30b9cca0acb3de6f99`).

## 1. Environment

| Component | Verified value |
| --- | --- |
| Mojo | `.pixi/envs/default/bin/mojo` → `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → `Python 3.12.3` with OpenSSL 3.0.13 |
| Python driver | `.venv/bin/python` → `Python 3.13.14` (test/benchmark orchestration only) |
| Ruff | `.venv/bin/ruff` → `ruff 0.17.4` |
| Host | AMD Ryzen 7 6800H with Radeon Graphics, x86_64, 16 logical CPUs |
| Memory | ~14.8 GiB visible to the environment |
| OS / kernel | Ubuntu, Linux `7.0.0-28-generic` |
| Git branch / entry HEAD | `main`, `424b8689840831b35e415d36a08327f74fb7742a` |
| Remote | `origin` → `https://github.com/adarshsoloman/pyromojo.git` |
| GitHub CLI | `gh` authenticated as `adarshsoloman` (`repo`, `workflow`, `gist`, `read:org` scopes) |
| Pixi CLI | unavailable (`pixi: not found`); no Pixi validation was performed or claimed |

The system Mojo executable was not used. Python 3.13 was used only for harness
orchestration and was never treated as the compatibility oracle.

## 2. Final source audit

All 74 files under `libraries/hashlib/` (before adding release documents) were
inspected for source completeness, temporary artifacts, accidental secrets,
and distribution scope.

- Production Mojo package: `mojo/mojo_hashlib/` (9 modules: `__init__`,
  `common`, `state`, `md5`, `sha1`, `sha2`, `sha3`, `blake2`, `hash`).
- Tests: seven native Mojo test executables and support module under
  `tests/mojo/`; Python smoke, differential, vector, CLI, and support files
  under `tests/python/`; `tests/run_tests.py`.
- Probes and reference data: `probes/` and `python_reference/` including
  recorded JSON results.
- Benchmarks: drivers, harness scripts, deterministic workload dataset,
  raw/summary JSON, raw driver logs, and regression check results under
  `benchmarks/`.
- Documentation: `README.md`, living design/security documents, Phase 1–5
  reports, and (added in Phase 6) `CHANGELOG.md`, `RELEASE_NOTES.md`,
  `THIRD_PARTY_NOTICES.md`, `docs/RELEASE_CHECKLIST.md`, and this report.

**Cleanup performed:** removed the generated native benchmark executable
`libraries/hashlib/benchmarks/results/bin/benchmark_hashlib` (ELF x86-64
binary) because it is a rebuildable compiler output. Added
`benchmarks/results/.gitignore` to ignore the generated `bin/` directory on
future benchmark runs. No Python bytecode, cache directories (`.pytest_cache`,
`__pycache__`, `.ruff_cache`), backup files, or secrets were present in the
release tree.

Preserved benchmark artifacts: `benchmarks/results/raw_results.json`
(3.2 MiB; includes per-run samples, statistics, environment and validation
provenance), `summary.json`, `raw/*.txt` driver logs, `workloads.bin`
(deterministic dataset), and `regression_checks.json`. The official vector
fixtures, probe results, and phase reports were also preserved.

Secret scan: a case-insensitive scan for credential-like patterns found only
documentation/security and test-oracle references (`password`/`salt` inputs in
CPython behavior probes and security non-claims), with no API keys, tokens, or
private keys in `libraries/hashlib/`.

## 3. API and package verification

Package path: `libraries/hashlib/mojo/mojo_hashlib/`. Verified public exports
from `__init__.mojo`:

- `Hash`
- `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha512`
- `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`
- `shake_128`, `shake_256`
- `blake2b`, `blake2s`
- `new`, `algorithms_guaranteed`, `algorithms_available`
- `Blake2bOptions`, `Blake2sOptions`
- Constants `MAX_OUTPUT_BYTES`, `BLAKE2B_*`, `BLAKE2S_*`

SHA-512/224 and SHA-512/256 access paths were confirmed through `new()` and
`algorithms_available()` (16 names); `algorithms_guaranteed()` returns 14
names.

An isolated temporary Mojo program was compiled and executed with the pinned
toolchain (`mojo run -I libraries/hashlib/mojo`) exercising every public
constructor, `new("SHA-256")`, `new("sha512_224", data)`, SHAKE
`digest(32)`/`hexdigest(32)`, BLAKE2 keyed options, metadata constants, and the
README examples. Results matched published vectors (`sha256("abc") =
ba7816bf…`, `shake_128` 32 bytes `7f9c2ba4…`, `sha512_224("abc") =
4634270f…`, etc.).

The README documents the actual verified source workflow: repository-root
usage with `MODULAR_HOME=.pixi/envs/default/share/max`, pinned
`.pixi/envs/default/bin/mojo`, and include path
`-I libraries/hashlib/mojo`. No `pip install`, wheel, Conda, or `.mojopkg`
installation is advertised. No new algorithms or API expansions were added in
Phase 6.

## 4. License and notices

- The repository-root `LICENSE` is Apache License 2.0 and applies to the
  PyroMojo `mojo_hashlib` implementation.
- The README and release notes explicitly state Apache-2.0 for PyroMojo code
  and PSF-2.0 for CPython 3.12.3 only as a behavioral reference.
- The repository-root `THIRD_PARTY_NOTICES.md` was reviewed; it contains
  per-library notices for other PyroMojo libraries but no hashlib section.
  Because Phase 6 staging is strictly limited to `libraries/hashlib/`, a
  library-local `libraries/hashlib/THIRD_PARTY_NOTICES.md` was added recording
  the hashlib-specific attribution: CPython 3.12.3 PSF-2.0 behavioral
  reference only, no CPython source copied or vendored, no third-party Mojo
  crypto implementation used, no OpenSSL FFI/runtime dependency, and public
  specification sources RFC 1321 (MD5), FIPS 180-4 (SHA-1/SHA-2 including
  SHA-512/t), FIPS 202 (SHA-3/SHAKE), and RFC 7693 (BLAKE2).
- Official test vectors in `tests/python/vectors/official_vectors.json` carry
  source labels (RFC 1321, FIPS 180-4, FIPS 202, RFC 7693); recorded probe,
  differential, vector, and benchmark data are derived from observed CPython
  3.12.3 behavior or pinned-toolchain runs.
- No unresolved licensing issue was found. No legal certification is claimed.

## 5. Version metadata

- Version set to `0.1.0`; release tag `hashlib-v0.1.0`.
- Added `libraries/hashlib/CHANGELOG.md` following Keep a Changelog and
  Semantic Versioning conventions, with the v0.1.0 entry covering all 16
  algorithms, API features, validation totals, benchmark baseline, scope and
  security limitations, and source-only distribution.
- Added `libraries/hashlib/RELEASE_NOTES.md` with the professional v0.1.0
  release notes used for the GitHub Release description.
- README updated from Phase 5 status to v0.1.0 release status, added
  requirements/source-usage guidance, release-only distribution statement,
  and links to the changelog, release notes, notices, Phase 6 report, and
  release checklist.
- No standalone package manifest exists for hashlib; none was invented.

## 6. Final validation

Commands were run from the repository root with the pinned environment. Actual
results:

| Check | Command | Result |
| --- | --- | --- |
| Native Mojo + Python smoke tests | `.venv/bin/python libraries/hashlib/tests/run_tests.py` | **44 native passed, 4 smoke passed**, 0 failed |
| Differential suite | `.venv/bin/python libraries/hashlib/scripts/run_differential.py` | **5,190 cases: 5,181 passed, 9 expected deviations, 0 failed**; SHAKE guards 4/4 |
| Official vectors | `.venv/bin/python libraries/hashlib/scripts/run_official_vectors.py` | **59/59 passed**, 0 failed |
| CPython oracle probes | `/usr/bin/python3.12 libraries/hashlib/python_reference/cpython_behavior_probes.py --check` | passed (matches stored result) |
| Mojo probes | `.venv/bin/python libraries/hashlib/probes/run_probes.py --check` | passed (matches stored result) |
| Ruff lint | `.venv/bin/ruff check libraries/hashlib` | all checks passed |
| Ruff format | `.venv/bin/ruff format --check libraries/hashlib` | 37 files already formatted |
| Python byte-compilation | `.venv/bin/python -m compileall -q libraries/hashlib` | passed |
| Artifact validation | `.venv/bin/python libraries/hashlib/scripts/validate_artifacts.py` | JSON/TOML/Markdown links OK (83 links) |
| Whitespace check | `git --no-pager diff --check`; `git --no-pager diff --cached --check` | clean |

Deterministic randomized differential cases: **300** (included in the 5,190
total; seeds `basic=1592598566`, `blake2=187310118`,
`incremental=28057638`). Expected deviations: 9 documented scope/typed
deviations (deferred host-only `md5-sha1`/`ripemd160`/`sm3` aliases and the
16-vs-19 `algorithms_available` metadata difference); not failures.

The machine-readable results of the regression command set are stored in
[`benchmarks/results/regression_checks.json`](../benchmarks/results/regression_checks.json)
and the Phase 5 report retains benchmark results. Pixi CLI validation is
unavailable and not claimed.

## 7. Release gate

- [x] Source audit completed.
- [x] No accidental secrets or credentials.
- [x] No unnecessary build artifacts.
- [x] Public API verified.
- [x] Version metadata consistent.
- [x] License verified.
- [x] Third-party notices reviewed and library-local notice added.
- [x] README verified; examples compiled and run.
- [x] Changelog completed.
- [x] All correctness tests pass.
- [x] Static validation passes.
- [x] Documentation links pass.
- [x] Benchmark results preserved.
- [x] Only intended `libraries/hashlib/` files staged.
- [x] Release notes completed.
- [x] Tag name `hashlib-v0.1.0` checked for local/remote conflicts (absent).
- [x] Remote repository verified (`https://github.com/adarshsoloman/pyromojo.git`).
- [x] Authentication available (`gh` authenticated as `adarshsoloman`).

## 8. Git commit

- **Commit message:** `feat(hashlib): add native Mojo hashing library v0.1.0`
- **Release commit:** `7d4cd405096d124591ee8e30b9cca0acb3de6f99`
- **Staged files:** exactly 79 files, all under `libraries/hashlib/`; no root
  files, other libraries, or unrelated work were staged.
- `git --no-pager diff --cached --check` passed before commit.
- A documentation follow-up commit
  (`docs(hashlib): mark v0.1.0 release as published`) on `main` records the
  verified commit/tag/release identifiers in README, CHANGELOG,
  RELEASE_NOTES, RELEASE_CHECKLIST, and this report; the release tag remains
  on the release commit `7d4cd405096d124591ee8e30b9cca0acb3de6f99`.

## 9. Annotated tag

- **Tag name:** `hashlib-v0.1.0`
- **Tag object ID:** `010c08d3c0c9a9028107be5c393d38a6cabe4f25`
- **Target commit:** `7d4cd405096d124591ee8e30b9cca0acb3de6f99`
- **Annotation:** `PyroMojo hashlib v0.1.0 — initial native Mojo implementation`
- Created locally only after confirming no local or remote `hashlib-v0.1.0`
  tag existed; not overwritten or force-moved.

## 10. Remote publication

- **Remote:** `origin` = `https://github.com/adarshsoloman/pyromojo.git`
  (verified before push; no credentials or tokens recorded).
- **Branch push:** `git push origin main` advanced `origin/main` from
  `424b868` to release commit `7d4cd40` (non-force).
- **Tag push:** `git push origin hashlib-v0.1.0` created the new remote tag
  (non-force).
- **Remote verification (`git ls-remote`):**
  - `refs/heads/main` → `7d4cd405096d124591ee8e30b9cca0acb3de6f99` at push
    verification time (a documentation follow-up commit follows on `main`;
    the release tag remains at the release commit).
  - `refs/tags/hashlib-v0.1.0` →
    `010c08d3c0c9a9028107be5c393d38a6cabe4f25`
  - `refs/tags/hashlib-v0.1.0^{}` →
    `7d4cd405096d124591ee8e30b9cca0acb3de6f99`

## 11. GitHub release

- **Release URL:**
  <https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0>
- **Title:** `PyroMojo hashlib v0.1.0`
- **Tag:** `hashlib-v0.1.0`
- **Published:** `2026-12-31T09:17:00Z`
- **Configuration:** `draft=false`, `prerelease=false`, source release with
  0 assets (no fabricated binaries/packages).
- **Description:** prepared `RELEASE_NOTES.md` content.
- **Verification:** `gh release view hashlib-v0.1.0 --repo
  adarshsoloman/pyromojo` confirmed tag name, title, URL, publication
  timestamp, `draft=false`, `prerelease=false`, and asset count 0.

## 12. Final repository status

- Release files were committed only from `libraries/hashlib/`; the release
  commit is `7d4cd405096d124591ee8e30b9cca0acb3de6f99`.
- Working tree is clean after the post-publication documentation follow-up
  commit on `main`; `origin/main` is synchronized with the local branch and
  the `hashlib-v0.1.0` tag points to the release commit.
- Other PyroMojo libraries/root files were not modified by the release commit
  (the follow-up documentation commits also touch only `libraries/hashlib/`).
  A post-publication repository-integration follow-up updated the root
  registry files (`README.md`, `THIRD_PARTY_NOTICES.md`, root `pixi.toml` task
  graph, and test wiring scripts) and added `libraries/hashlib/pixi.toml`; no
  other libraries were modified and no lockfiles were changed.
- No unintended files (binary executable, bytecode, caches, secrets) were
  included.

## 13. Distribution limitations

- This is a **source release** inside the PyroMojo monorepository only.
- No standalone Python wheel, sdist, Conda package, or `.mojopkg` artifact was
  built, tested, attached, or published.
- No `pip install` workflow is claimed; consumers use the repository source
  tree with Mojo 1.2.0 and include path `-I libraries/hashlib/mojo`.
- No binary benchmark executable is distributed; it is rebuilt by the
  benchmark runner.
- The Pixi CLI was unavailable; no Pixi environment/lockfile distribution is
  claimed for hashlib. `libraries/hashlib/pixi.toml` provides the standard
  library test tasks, but its lockfile is not committed and Pixi task execution
  has not been validated in this environment.
- The Phase 6 release commit did not modify root-level repository registry
  files because staging was strictly limited to `libraries/hashlib/`; a later
  post-publication integration follow-up updated root README, root
  `THIRD_PARTY_NOTICES.md`, root Pixi task graph, and test wiring for hashlib,
  while retaining the library-local notice.

## 14. Final assessment

The `mojo_hashlib` v0.1.0 source release was **fully published and verified**:
release commit `7d4cd405096d124591ee8e30b9cca0acb3de6f99` is on `origin/main`,
annotated tag `hashlib-v0.1.0` (object
`010c08d3c0c9a9028107be5c393d38a6cabe4f25`) targets it, and source-only GitHub
Release `PyroMojo hashlib v0.1.0` is public at
<https://github.com/adarshsoloman/pyromojo/releases/tag/hashlib-v0.1.0> with
`draft=false`, `prerelease=false`, and 0 assets. All release gates passed. This
library is a correctness-validated, documented, benchmarked source release; it
is not claimed to be full CPython `hashlib` compatibility and makes no
universal performance or constant-time security claim.
