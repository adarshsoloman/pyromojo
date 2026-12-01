# Modular Forum Showcase

**Status: DRAFT — not posted. Maintainer review required.**

This is a technical showcase, not a funding application. Modular does not
offer funding through the forum. The Community Showcase category is described
as “Community projects that use MAX and Mojo.”

Last verified: 2026-11-20

## Posting rules that matter

- Post in **Community Showcase**: <https://forum.modular.com/c/community-showcase/8>
- Include versions, operating system, and reproducible commands.
- Format all code and logs as text; do not post screenshots of code.
- Do not tag or DM Modular staff.
- Disclose AI-generated technical content. This draft was prepared with AI
  assistance and must be reviewed by the maintainer before posting.
- Stay to answer follow-ups in the same thread.

Sources:

- <https://forum.modular.com/t/about-the-community-showcase-category/20>
- <https://forum.modular.com/t/how-to-post-in-the-modular-forum/30>

## Suggested title

> PyroMojo: reference-faithful Mojo ports with differential tests

## Draft post

I am building **PyroMojo**, a set of native Mojo ports of Python libraries.
Each port is checked against the original implementation with differential
tests, committed golden cases, and benchmarks that record where the port
wins and where it loses.

Repository: <https://github.com/adarshsoloman/pyromojo>

### What exists

| Port | State | Golden cases | Native tests |
|---|---|---:|---:|
| MessagePack | `v0.1.0` source tag | 162 | 79 |
| Levenshtein | `v0.1.0` source tag | 434 | 40 |
| Bitarray | `v0.1.0` tag and GitHub Release | 266 | 74 |
| Audioop | `v0.1.0` tag and GitHub Release | 1,277 | 105 |
| Resampy | Implemented; release blocked by licensing | 29 | 144 |

The repository has 2,168 committed golden cases, including 29 for Resampy;
the four tagged ports account for 2,139. It has 442 native test functions
across 39 suites and 771 pytest-collected cases. No package artifact is
published yet; these are source tags, not package-registry releases.

### Why ports instead of wrappers

The point is not “rewrite Python in Mojo” for its own sake. The useful part is
preserving observable behavior while moving the hot path to native code:

- exact error behavior and edge cases where the reference defines them;
- golden cases that fail on drift;
- a Python oracle for differential testing;
- explicit compatibility boundaries;
- benchmarks that separate in-process compute from CLI/process overhead.

The ports are Apache-2.0 and have no runtime dependencies.

### Benchmark honesty

The benchmarks are from one host (AMD Ryzen 7 6800H) and are not universal
claims. MessagePack is faster than the C implementation on 9 of 12 encode
workloads, but loses on strings and binary by large margins; decode is mixed.
Resampy is slower than the warm Numba upstream in the measured path. The
reports keep the losses in the tables.

### Resampy is not released

Resampy is implemented and benchmarked, but its production coefficient table
is not included because redistribution is not cleared. The repository ships
only a synthetic coefficient resource. It should not be described as
released or production-ready until that changes.

### Reproduce

Environment used for the last full local run:

- Mojo 1.2.0 (`2016d0cd`)
- Python 3.13.14 for the test runner; CPython 3.12.3 isolated reference for
  Audioop
- Linux x86_64

```bash
git clone https://github.com/adarshsoloman/pyromojo
cd pyromojo
uv sync --extra dev
.venv/bin/python scripts/run_all_tests.py
```

The runner checks formatting, lint, vector drift, native tests, and Python
compatibility tests.

### Feedback wanted

- Are the compatibility boundaries clear enough to trust?
- Is the CI/packaging path obvious for a new user?
- Which Python API would be a useful next target, and why?
- Are the benchmark comparisons fair and reproducible?

I am not claiming production readiness or a universal speedup. I am looking
for technical review of the verification approach and the release gaps.

---

**Disclosure:** This post was prepared with AI assistance. The maintainer
reviews every claim against the repository before posting.

## Posting checklist

- [ ] Maintainer reviews every claim against `FUNDING.md`.
- [ ] Confirm the current Mojo/Python versions if they changed.
- [ ] Confirm no package artifact exists; do not imply one.
- [ ] Do not add user, download, star, or sponsor counts.
- [ ] Post in Community Showcase, not a support category.
- [ ] Use code blocks, not screenshots.
- [ ] Disclose AI assistance.
- [ ] Respond in the same thread; do not DM staff.
- [ ] Do not add a funding ask to the post.
