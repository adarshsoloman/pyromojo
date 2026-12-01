# FOSS United Grant Application

**Status: DRAFT — NOT SUBMITTED. Readiness: HOLD.**

Do not submit until the maintainer confirms India eligibility, selects an
amount within the current program rules, and approves the milestones. No
amount is stated here because official FOSS United sources conflict and no
scope/quote has been approved.

Last verified: 2026-11-20

## Program summary

FOSS United funds FOSS projects, maintainers, and events in India. For
project grants it asks whether the project is Indian-origin, who is behind
it, the use case, users and impact, crowding/alternatives, the niche, the
type of support needed, other funding options, and five-year sustainability.
It explicitly says it does not fund ideas or project proposals.

Applications now use a web form and a published `funding.json`. Project
milestones are expected in the manifest’s funding-plan descriptions. Larger
grants may be disbursed in tranches, and grantees are expected to do at least
one community engagement per quarter.

Official pages disagree on the maximum:

- Knowledge base: maximum **₹6 lakh** per grant.
- Grants thesis: up to **₹15 lakh**, with a median of **₹3–7 lakh**.
- Recent 2026 project grants include **₹8 lakh**.

Do not quote a maximum in the application. Ask FOSS United to confirm the
current cap for the cycle.

Sources:

- <https://www.fossunited.org/grants>
- <https://docs.fossunited.org/grants/>
- <https://fossunited.org/grants/thesis>
- <https://fossunited.org/grants/apply/new>

## Eligibility assessment

| Criterion | Status | Notes |
|---|---|---|
| Individual or organization working on a FOSS project in India | **UNCONFIRMED** | The maintainer must confirm India-based work; do not infer it from a name |
| Clear project plan and use of funds | **PARTIAL** | Technical plan exists; amount and paid scope are not selected |
| Demonstrated need for funding | **WEAK** | Compute and CI needs are real, but no quotes or usage evidence yet |
| Project is implemented, not an idea | **MET** | Five ports implemented; four tagged source releases |
| Public FOSS license | **MET** | Apache-2.0 |
| Users and impact | **WEAK** | 0 stars, 0 forks, 0 watchers, 0 external contributors as of 2026-11-20 |
| Other funding | **PARTIAL** | GitHub Sponsors active; 0 sponsors; FLOSS/fund not ready |

## Draft narrative

### What is PyroMojo?

PyroMojo is a set of native Mojo ports of Python libraries. Each port is
checked against the original implementation with differential tests, golden
cases, and explicit compatibility boundaries. The repository is Apache-2.0
and has no runtime dependencies.

The current ports are MessagePack, Levenshtein, Bitarray, Audioop, and
Resampy. MessagePack, Levenshtein, Bitarray, and Audioop have `v0.1.0` source
tags. Only Audioop and Bitarray also have GitHub Releases. Resampy is
implemented and benchmarked but not released because its production
coefficient table is not cleared for redistribution.

### Why this project?

Python compatibility packages are widely used but are tied to CPython
extensions or Python-level implementations. Mojo offers a path to native code
without giving up Python-facing behavior. The useful contribution is not a
rewrite for its own sake; it is a verified port with exact behavior,
reproducible tests, and benchmarks that say where the port loses.

This is a niche project. Its value depends on the Mojo ecosystem growing and
on users needing compatibility with the specific Python APIs. The project
does not claim to replace every upstream feature or to be faster on every
workload.

### Evidence

- 442 native test functions across 39 suites.
- 771 pytest-collected cases from 404 test functions.
- 2,168 committed golden cases with drift checks.
- Four tagged source releases; benchmark evidence for all five ports.
- No package artifact is published yet.
- Current adoption: 0 stars, 0 forks, 0 watchers, 0 sponsors, one
  contributor.

See [`FUNDING.md`](../../FUNDING.md) for the full evidence table.

### What support is needed

The first ask is release infrastructure, not salaries:

1. CI that installs Mojo and runs the native and Python suites on every
   change, without `continue-on-error` for correctness.
2. A reproducible install/package path.
3. A quiet benchmark host and time to publish stable numbers.
4. Documentation corrections and onboarding material.
5. Optional maintainer time for the above.

The current `.github/workflows/tests.yml` is a placeholder: it runs Python
checks only and does not install Mojo. That is the clearest funding gap.

### Milestones

These are proposed, not dated. The maintainer must approve them and put them
in `funding.json` before applying.

| Sequence | Milestone | Completion evidence |
|---|---|---|
| 1 | Mojo CI | Green workflow: 39 native suites, 771 pytest cases, drift checks |
| 2 | Release consistency | Tags, GitHub Releases, release summaries/changelogs, and docs agree |
| 3 | Install path | Reproducible install instructions and artifact/checksum |
| 4 | Profiling baseline | Published profiles for the four tagged ports |
| 5 | Optimization cycle | Named workload improvements with regression gates |
| 6 | Community update | Public technical write-up or talk; no invented adoption |

### Sustainability

The project is Apache-2.0 and dependency-free at runtime. That keeps
maintenance simple but does not create revenue. GitHub Sponsors is active
with no sponsors. FLOSS/fund is not currently viable because the project is
new and has minimal usage.

A credible sustainability story is:

- keep the ports small and independently maintainable;
- make CI and packaging cheap enough for one maintainer;
- publish compatibility boundaries so users can judge fit;
- seek grants for infrastructure and maintenance, not permanent salary;
- stop or archive a port if upstream licensing or maintenance makes it
  untenable.

### Community engagement

If funded, publish at least one update per quarter: a technical post, a
benchmark update, or a forum post. Do not promise event talks or travel unless
the maintainer agrees.

## Amount and duration

- Amount: **[maintainer to confirm]**
- Currency: INR
- Duration: **[maintainer to confirm]**
- Disbursement: follow FOSS United’s current tranche rules.
- Excluded: Resampy licensing, paid promotion, proprietary dependencies.

Do not submit a number until the scope is costed. The official cap is
ambiguous, and a large ask without quotes will be weak.

## Risks

- **Eligibility:** India-based work is unconfirmed.
- **Adoption:** the project is new and has no external users.
- **Maintainer:** one contributor; no backup maintainer.
- **CI:** the current workflow does not prove the main technical claims.
- **Scope:** optimization work is proposed, not measured.
- **Resampy:** licensing is unresolved; do not include it as a deliverable.
- **Amount:** official sources conflict; confirm before applying.

## Pre-submission checklist

- [ ] Maintainer confirms India-based eligibility.
- [ ] Maintainer selects amount, duration, and paid scope.
- [ ] FOSS United confirms the current maximum.
- [ ] `funding.json` is updated with the current project scope and milestones.
- [ ] CI is either fixed or described honestly as a funded deliverable.
- [ ] Release-state documents agree.
- [ ] No adoption, user, or endorsement claims are added.
- [ ] Maintainer approves the final text.
- [ ] Submission is explicit and manual.

## Decision

**HOLD.** The project is technically real and the milestone plan is useful,
but the application is not competitive until eligibility, amount, CI, and at
least some external validation are resolved. Do not submit yet.
