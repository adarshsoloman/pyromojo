# FLOSS/fund Application

**Status: NOT READY — do not submit.**

FLOSS/fund is an initiative from Zerodha that supports existing, widely used,
impactful open-source projects. PyroMojo is too new and has too little
observable usage to be competitive as of 2026-11-20.

No submission has been made.

## Program facts

- Individuals, projects, groups, communities, or organizations may apply.
- The applicant or legal entity must have a bank account and the necessary
  tax documents.
- The current focus is existing, widely used, impactful projects. “Very new
  projects or projects with minimal usage are not considered for the time
  being.”
- Apply by publishing a `funding.json` manifest and submitting its URL to
  <https://dir.floss.fund/submit>.
- Applications are public on the directory.
- An internal investment committee evaluates applications at the end of each
  quarter.
- Up to **$100,000** per project in one year; the FAQ says requests are in
  denominations of a minimum of **$10,000** and multiples of **$25,000**
  thereafter.
- Accepted applicants complete tax and payment paperwork, which can take
  weeks.

Sources:

- <https://floss.fund/faq/>
- <https://floss.fund/>
- <https://dir.floss.fund>
- <https://fundingjson.org>

## Readiness assessment

| Criterion | Status | Evidence |
|---|---|---|
| Existing project | **WEAK** | Repository created 2026-11-10; first tag 2026-11-11 |
| Widely used | **NO** | 0 stars, 0 forks, 0 watchers, no external users identified |
| Impactful | **UNPROVEN** | Technical parity exists; no user impact evidence |
| Sustainable | **UNCLEAR** | One maintainer, no revenue, no package distribution |
| Funding need costed | **NO** | Resource plan exists; no quotes or amount selected |
| `funding.json` current | **PARTIAL** | Updated locally to v1.1.0; not yet committed or published |
| Public repository | **MET** | Public, Apache-2.0 |

## Why it is not ready

- The project has existed for days, not years.
- Four source tags and two GitHub Releases are not the same as adoption.
- No package is published, so there is no install/download signal.
- No external contributor, issue reporter, or reviewer has been identified.
- CI is a placeholder and does not run Mojo.
- A $10,000 minimum ask would be disproportionate to the current evidence.

Submitting now would spend reviewer attention on a project that the fund’s own
FAQ says it is not considering. Do not submit.

## Preconditions before applying

1. Meaningful external usage: at least one independent user or project,
   with permission to describe it accurately.
2. A published install path and release artifacts.
3. CI that runs the native and Python suites.
4. Current `funding.json` with a costed plan.
5. A maintainer-approved request that fits the fund’s denomination rules.
6. A clear sustainability statement that does not promise permanent salary.
7. Resampy either cleared or explicitly excluded.

“Meaningful” is not a number invented here. It means evidence a reviewer can
inspect: an external issue, a dependent project, a reproducible integration,
or an independent benchmark. Stars alone are weak evidence.

## Draft application outline

Use this only after the preconditions are met.

### Project

PyroMojo provides native Mojo ports of Python libraries with differential
tests against the reference implementations. Four ports have `v0.1.0` source
tags; two also have GitHub Releases. No package is published yet. The project
is Apache-2.0 and dependency-free at runtime.

### Impact

State verified usage only. Do not claim “widely used.” If there is no usage,
do not apply.

### Funding use

- CI and release engineering.
- Benchmark compute.
- Documentation and packaging.
- Optional maintainer time.

### Milestones

| Sequence | Milestone | Evidence |
|---|---|---|
| 1 | Mojo CI | Native suites, pytest, and drift checks pass on every push |
| 2 | Install path | Reproducible package/artifact with checksum |
| 3 | Profiling | Published profiles for source-tagged ports |
| 4 | Optimization | Named workload improvements with regression gates |
| 5 | External validation | Independent usage or review, cited with consent |

### Amount

**TBD.** Use the FLOSS/fund denomination rules and real costs. Do not request
the minimum just to fit the program.

## Submission steps — do not run yet

1. Update and validate `funding.json`.
2. Publish it at a stable public URL in the repository.
3. Submit the URL at <https://dir.floss.fund/submit>.
4. Confirm the public listing.
5. Wait for the quarterly review.

No submission is authorized by this document.

## Decision

**DEFER.** Revisit after the project has real adoption, an installable
release, and working CI. The fund is for sustaining existing usage, not for
creating initial usage.
