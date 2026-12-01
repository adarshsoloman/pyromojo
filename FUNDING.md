# Funding PyroMojo

**Status: DRAFT — not submitted. No funding has been secured.**

PyroMojo is a set of reference-faithful native Mojo ports of Python
libraries, validated against the original implementations with differential
tests, golden cases, and measured benchmarks. The project is Apache-2.0 and
has no runtime dependencies.

Maintainer: [@adarshsoloman](https://github.com/adarshsoloman)  
Repository: [github.com/adarshsoloman/pyromojo](https://github.com/adarshsoloman/pyromojo)  
Last verified: 2026-11-20

## Funding readiness

Overall: **CONDITIONAL — do not submit a grant application yet.** The
technical evidence is strong, but adoption, CI, and release evidence are not
yet strong enough for most funders.

| Area | Status | Evidence or gate |
|---|---|---|
| Technical verification | **VERIFIED** | 442 native test functions across 39 suites; 771 pytest-collected cases; 2,168 golden cases; drift checks pass |
| GitHub Sponsors | **ACTIVE** | Profile and `.github/FUNDING.yml` exist; 0 sponsors as of 2026-11-20 |
| Modular Forum showcase | **DRAFT READY** | Technical showcase is drafted and needs maintainer review; no funding is offered by Modular |
| FOSS United grant | **HOLD** | India eligibility, funding amount, and adoption case need maintainer confirmation |
| FLOSS/fund | **NOT READY** | Project was created 2026-11-10 and has 0 stars, 0 forks, and no external users |
| Resampy release | **BLOCKED** | Production coefficient table is not cleared for redistribution; only synthetic coefficients are committed |
| CI | **PLACEHOLDER** | `tests.yml` runs Python checks only, with pytest `continue-on-error: true`; Mojo is not installed or run |
| Packaging | **NOT DONE** | No wheel, sdist, conda, or Mojopkg artifact found |

## Completed work

- Five native ports implemented: MessagePack, Levenshtein, Bitarray, Audioop,
  and Resampy.
- Four source releases tagged at `v0.1.0`:
  - `v0.1.0` — MessagePack, 2026-11-11
  - `levenshtein-v0.1.0` — 2026-11-13
  - `bitarray-v0.1.0` — 2026-11-13
  - `audioop-v0.1.0` — 2026-11-16
- Release summaries/changelogs and benchmark evidence exist for the four tagged ports.
- Resampy is technically complete and benchmarked, but is not publicly
  released because its production coefficient table is not cleared for
  redistribution.
- Repository history: 51 commits, one contributor.

### Release terminology

These documents distinguish three things:

- **Source release** — a Git tag with a release summary or changelog. Four ports have this.
- **GitHub Release** — a published Release object. Only Audioop and Bitarray
  have this. MessagePack and Levenshtein have tags but no GitHub Release.
- **Package release** — an artifact on a package registry. None exists.

“Four libraries released” means four tagged source releases, not four package
publications or four GitHub Releases.

## Current status

| Library | Version | Release state | Verification |
|---|---|---|---|
| [MessagePack](libraries/msgpack/) | `v0.1.0` | Tagged; no GitHub Release | 162 golden cases; 79 native tests; 129 pytest cases |
| [Levenshtein](libraries/levenshtein/) | `v0.1.0` | Tagged; no GitHub Release | 434 golden cases; 40 native tests; 25 pytest cases |
| [Bitarray](libraries/bitarray/) | `v0.1.0` | Tagged and GitHub Release | 266 golden cases; 74 native tests; 391 pytest cases |
| [Audioop](libraries/audioop/) | `v0.1.0` | Tagged and GitHub Release | 1,277 golden cases; 105 native tests; 136 pytest cases |
| [Resampy](libraries/resampy/) | `v0.1.0` target | **BLOCKED — licensing** | 29 golden cases; 144 native tests; 90 pytest cases |

Counts above are test functions or collected cases as labelled. The 771
pytest total is collected cases from 404 test functions, not 771 separate
test definitions.

Toolchain used for the last full local verification: Mojo `1.2.0`
(`2016d0cd`), ruff, pytest, Linux x86_64. `scripts/run_all_tests.py`
completed with formatting clean and vector-drift checks passing.

## Evidence

- Golden cases:
  - `libraries/msgpack/tests/vectors/msgpack_vectors.json` — 162
  - `libraries/levenshtein/tests/vectors/levenshtein_vectors.json` — 434
  - `libraries/bitarray/tests/vectors/bitarray_vectors.json` — 266
  - `libraries/audioop/tests/vectors/audioop_vectors.json` — 1,277
  - `libraries/resampy/tests/vectors/representation_vectors.json` — 12
  - `libraries/resampy/tests/vectors/resampling_vectors.json` — 17
- Native tests: 79 + 40 + 74 + 105 + 144 = **442**, across 39 suites.
- Python tests: 129 + 25 + 391 + 136 + 90 = **771 collected cases**.
- Benchmarks:
  - [`docs/benchmarks/releases/msgpack-v0.1.md`](docs/benchmarks/releases/msgpack-v0.1.md)
  - [`docs/benchmarks/releases/levenshtein-v0.1.md`](docs/benchmarks/releases/levenshtein-v0.1.md)
  - [`libraries/bitarray/benchmarks/results/bitarray_v0.1.0_summary.md`](libraries/bitarray/benchmarks/results/bitarray_v0.1.0_summary.md)
  - [`libraries/audioop/benchmarks/reports/BENCHMARK_REPORT.md`](libraries/audioop/benchmarks/reports/BENCHMARK_REPORT.md)
  - [`libraries/resampy/benchmarks/reports/BENCHMARK_REPORT.md`](libraries/resampy/benchmarks/reports/BENCHMARK_REPORT.md)
- Resampy blocker:
  [`libraries/resampy/RELEASE_READINESS.md`](libraries/resampy/RELEASE_READINESS.md),
  [`libraries/resampy/docs/licensing-audit.md`](libraries/resampy/docs/licensing-audit.md).

Benchmarks are from a single host (AMD Ryzen 7 6800H) unless stated
otherwise. They are evidence, not universal performance claims. MessagePack
is faster than C on 9 of 12 encode workloads but loses badly on strings and
binary; decode is mixed. Resampy is slower than the Numba-based upstream in
the measured warm path. Do not summarize this as “faster than Python” or
“production ready” without the workload qualification.

## What funding pays for

1. **Release engineering and maintenance** — CI that actually runs Mojo,
   packaging, reproducible releases, issue triage, and dependency/toolchain
   updates.
2. **Benchmark and CI compute** — a quiet Linux x86_64 host with fixed CPU
   affinity for publishable measurements, plus CI minutes for native and
   Python suites.
3. **Documentation and onboarding** — installation, API compatibility
   boundaries, reproduction steps, and contribution guidance.
4. **AI tooling credits** — code review, test generation, documentation
   review, and benchmark analysis. Usage is not currently metered; any
   request must say that.
5. **Maintainer time** — optional and maintainer-selected. No salary or
   funding target has been set.

No amount is stated in this document. Amounts belong in
[`funding/RESOURCE_REQUIREMENTS.md`](funding/RESOURCE_REQUIREMENTS.md) only
after the maintainer chooses a scope and obtains real quotes.

## v0.2.0 roadmap — PROPOSED, not started

This is a funding and engineering plan, not a commitment or a release date.

| Sequence | Work | Exit evidence |
|---|---|---|
| 1 | CI and release automation | Mojo + Python suites run on every push; four tagged ports have reproducible checks; no `continue-on-error` on correctness tests |
| 2 | Packaging and distribution | At least one documented install path; package artifacts and checksums; versioned compatibility statement |
| 3 | Profile and optimize | Published profiles for the four source-tagged ports; measurable improvements on named workloads with regression gates |
| 4 | Documentation and adoption | Reproduction guide, compatibility matrix, and external usage evidence; no invented user counts |
| 5 | Resampy decision | Either written redistribution clearance plus a licensed production resource, or remain blocked/replaced; no release before clearance |

The current CI and packaging gaps are prerequisites to credible grant
milestones. Do not promise optimization results before profiling.

## Blockers and risks

- **Adoption:** 0 stars, 0 forks, 0 watchers, 0 sponsors, no external
  contributors as of 2026-11-20. Funders that require demonstrated use will
  reject the project at this stage.
- **Bus factor:** one maintainer and one contributor.
- **Release evidence:** only two GitHub Releases exist; MessagePack and
  Levenshtein tags lack Release objects.
- **CI:** the tests badge points at a placeholder workflow. Do not claim
  continuous verification.
- **Licensing:** Resampy's production coefficient table is not cleared for
  redistribution. Do not claim Resampy is released or production-ready.
- **Packaging:** no installable artifact is published.
- **Benchmarks:** single host, noisy measurements, and no independent
  reproduction yet.
- **Documentation drift:** library-level release text had lagged behind tags
  and was corrected on 2026-11-20. Keep tags, GitHub Releases, and docs
  synchronized.

## Next milestones

1. Verify release-status text remains accurate before submission.
2. Replace placeholder CI with a workflow that installs Mojo and runs the
   native and Python suites without `continue-on-error` for correctness.
3. Decide whether to create GitHub Releases for MessagePack and Levenshtein,
   or describe them only as source tags.
4. Commit/publish `funding.json` v1.1.0 when authorized, and keep all funding
   documents consistent.
5. Collect at least one form of external usage or review before applying to
   FLOSS/fund or claiming adoption.
6. Obtain written Resampy clearance or keep the release blocked.

## Sponsor

GitHub Sponsors: <https://github.com/sponsors/adarshsoloman>

There are no sponsor-only features, private builds, or gated source. The
Apache-2.0 license does not change. Sponsors are listed only with consent.
See [`SPONSORS.md`](SPONSORS.md) and
[`funding/GITHUB_SPONSORS_PROFILE.md`](funding/GITHUB_SPONSORS_PROFILE.md).

## Funding documents

- [`funding/RESOURCE_REQUIREMENTS.md`](funding/RESOURCE_REQUIREMENTS.md)
- [`funding/GITHUB_SPONSORS_PROFILE.md`](funding/GITHUB_SPONSORS_PROFILE.md)
- [`funding/applications/FOSS_UNITED_GRANT.md`](funding/applications/FOSS_UNITED_GRANT.md)
- [`funding/applications/FLOSS_FUND.md`](funding/applications/FLOSS_FUND.md)
- [`funding/showcases/MODULAR_FORUM_SHOWCASE.md`](funding/showcases/MODULAR_FORUM_SHOWCASE.md)

## Claims policy

Use `VERIFIED`, `COMPLETED`, `IN PROGRESS`, `PROPOSED`, `HOLD`, `NOT READY`,
and `BLOCKED` as defined in these documents. Do not invent:

- funding amounts, deadlines, or approval odds;
- users, downloads, stars, sponsors, or endorsements;
- compatibility beyond the tested scope;
- performance claims that ignore workload and hardware;
- Resampy release or licensing status.

## Non-goals

- No proprietary or sponsor-only edition.
- No paid support promise until a support scope exists.
- No Resampy release before licensing clearance.
- No claim that PyroMojo is a drop-in replacement for every upstream API.
- No v0.2.0 implementation work before the roadmap is reviewed.
