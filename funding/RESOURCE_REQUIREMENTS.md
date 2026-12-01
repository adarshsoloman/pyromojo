# Resource Requirements

**Status: DRAFT — no amounts or vendors selected.**

This document lists what PyroMojo needs, why it needs it, and what must be
measured before a funding request is credible. It is deliberately not a
budget. No prices are invented.

Last verified: 2026-11-20

## Principles

- Ask only for work that is already planned and reviewable.
- Separate maintenance, CI, benchmarking, documentation, and optional
  maintainer time.
- Use real quotes or invoices before stating an amount.
- Prefer existing services and free tiers until they measurably fail.
- Funding does not buy influence over technical decisions or release timing.
- Resampy licensing is a legal blocker, not a compute problem.

## Needs

| Need | Why | Minimum | Preferred | Cost basis | Status |
|---|---|---|---|---|---|
| Maintainer time | Release engineering, CI repair, packaging, issue triage, docs, benchmark upkeep | Maintainer-selected hours | A stated weekly maintenance window | Hours × maintainer rate; not set | TBD |
| CI runners | Run Mojo and Python suites on every change; current workflow does not install Mojo | Linux x86_64 GitHub-hosted runner | Dedicated CI with cached Mojo toolchain | GitHub Actions minutes; measure first | TBD |
| Benchmark host | Publishable, repeatable measurements; current results are from one laptop | Quiet Linux x86_64 host, fixed CPU affinity, enough RAM for the largest workload (measure peak) | Dedicated bare-metal or cloud host with recorded CPU model and governor | Hourly rate × benchmark hours; not quoted | TBD |
| AI tooling credits | Code review, test generation, documentation review, and benchmark analysis | Credits sufficient for a defined review cycle | Sustained credits for maintenance | Provider pricing; usage is currently unmetered | TBD |
| Documentation | Close the gap between release state, tags, GitHub Releases, and install paths | Maintainer-written corrections | Technical writing/design review | Hours × rate; not quoted | TBD |
| Packaging/release | No wheel, sdist, conda, or Mojopkg artifact exists | One documented install path | Signed artifacts with checksums and provenance | Registry/tooling costs; not quoted | TBD |

## What is not needed

- **GPU:** current tests and benchmarks are CPU-only. Do not request GPU time
  unless a reviewed roadmap item requires it.
- **Resampy licensing work:** this needs written permission, not money. Do not
  fold it into a compute request.
- **Growth or promotion:** the project has no adoption evidence yet. Paid
  promotion would not fix that.
- **Paid contributors:** no external contributor pipeline exists. Funding a
  team before CI and packaging work is premature.

## CI requirements

The correct target is not “more CI.” It is CI that proves the claims:

1. Install the pinned Mojo toolchain.
2. Run all 39 native test suites.
3. Run all 771 collected pytest cases.
4. Run the five vector-drift checks.
5. Fail on correctness failures; no `continue-on-error` for tests.
6. Cache dependencies without hiding toolchain drift.
7. Record the exact Mojo, Python, OS, and CPU environment.

Current state: `.github/workflows/tests.yml` runs Python lint/tests only, with
pytest `continue-on-error: true`, and does not install Mojo. That is a
funding-readiness blocker, not a CI cost line yet.

## Benchmark requirements

For numbers that can survive review:

- Record CPU model, core count, RAM, OS, kernel, Mojo version, Python version,
  compiler flags, and governor.
- Fix CPU affinity and disable unrelated load.
- Keep warm-up and repetition counts in the result files.
- Publish invalid or noisy runs, not just the best run.
- Separate process/framing overhead from in-process compute.
- State where the port loses, not only where it wins.

Current host: AMD Ryzen 7 6800H, Linux x86_64, 15.5 GiB RAM. The MessagePack,
Audioop, and Resampy benchmark reports record their own environment details.
These are not interchangeable with a dedicated benchmark host.

## Funding request shape

When the maintainer is ready, state:

- scope and duration;
- work packages with exit evidence;
- amount and currency;
- what is excluded;
- how progress will be reported;
- what happens if funding ends.

Do not state a total before the scope and quotes exist. A small, specific
request is more defensible than a broad “support the project” number.

## Milestones and evidence

| Sequence | Milestone | Evidence of completion | Status |
|---|---|---|---|
| 1 | CI runs Mojo | Green workflow with native suites, pytest, and drift checks | PROPOSED |
| 2 | Release consistency | Tags, GitHub Releases, release notes, and docs agree | PROPOSED |
| 3 | Install path | Reproducible install instructions and artifact/checksum | PROPOSED |
| 4 | Profiling baseline | Published profiles for source-tagged ports | PROPOSED |
| 5 | Optimization cycle | Named workload improvements with regression gates | PROPOSED |
| 6 | External validation | At least one independent user/reviewer, with permission to cite | PROPOSED |

## Cost collection checklist

- [ ] Measure full CI runtime on the target runner.
- [ ] Record benchmark host hourly cost or ownership cost.
- [ ] Obtain AI tooling pricing for the intended usage.
- [ ] Decide whether documentation is maintainer-written or contracted.
- [ ] Choose packaging target(s) and confirm registry costs.
- [ ] Decide whether maintainer time is requested.
- [ ] Have the maintainer approve every amount before publication.

## Related documents

- [`FUNDING.md`](../FUNDING.md)
- [`funding/GITHUB_SPONSORS_PROFILE.md`](GITHUB_SPONSORS_PROFILE.md)
- [`funding/applications/FOSS_UNITED_GRANT.md`](applications/FOSS_UNITED_GRANT.md)
- [`funding/applications/FLOSS_FUND.md`](applications/FLOSS_FUND.md)
