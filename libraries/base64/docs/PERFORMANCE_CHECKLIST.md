# Performance benchmarking checklist — `base64` v0.1.0 (Stage 5)

Status key: **Done** = executed and passed; **Done with limitation** = executed
with a documented limitation; **Not applicable** = not relevant to v0.1.0.

## 1. Environment verification

- [x] **Done** — Verified Mojo 1.2.0 (`2016d0cd`) at
  `.pixi/envs/default/bin/mojo`; `MODULAR_HOME` set to
  `$PWD/.pixi/envs/default/share/max`.
- [x] **Done** — Verified system `mojo`/PATH was never used for builds or
  benchmarks (pinned path explicitly resolved and version-checked by the
  orchestrator).
- [x] **Done** — Verified CPython oracle `/usr/bin/python3.12` = 3.12.3; the
  dataset generator, validation oracle, and CPython timing driver refuse other
  versions.
- [x] **Done** — Verified `.venv/bin/python` = 3.13.14 used only for
  orchestration/pytest, never as compatibility oracle.
- [x] **Done** — Verified Ruff 0.17.4.
- [x] **Done with limitation** — Checked `pixi`: `pixi: not found`. No Pixi
  solve/install/lockfile validation claimed; no fake lockfile created.
- [x] **Done** — Recorded CPU (AMD Ryzen 7 6800H, 16 logical CPUs), RAM
  (~14 GiB total / 14.8 GiB MemTotal), OS (Ubuntu 24.04.5, kernel
  7.0.0-28-generic, x86-64), Mojo/CPython versions, build flags, and git
  revision in result metadata.
- [x] **Done** — Verified pre-existing working-tree changes (`TIMESTAMP.md`,
  root `pixi.toml`, `scripts/run_all_tests.py`, `scripts/run_library_tests.py`,
  `THIRD_PARTY_NOTICES.md`) were preserved; no unrelated libraries modified.
- [x] **Done** — Ran `git --no-pager status --short` before and after; no
  commits, pushes, tags, or releases.

## 2. Correctness gates

- [x] **Done** — Every benchmark workload output generated/expected by exact
  CPython 3.12.3; Mojo output compared **byte-for-byte** before timing
  (binary validation stream comparison; magic and workload count verified).
- [x] **Done** — Baseline: 200/200 workloads exact byte match.
- [x] **Done** — Final optimized run: 200/200 workloads exact byte match.
- [x] **Done** — Every experiment subset re-validated exact before timing:
  103, 64, 31, 11, 10, and 1 workloads across experiment files.
- [x] **Done** — Timing-mode guard checksums and output lengths verified equal
  between Mojo and CPython drivers for every workload; guard uses length plus
  three output bytes to avoid hashing overhead in the timed region.
- [x] **Done** — Options semantics exercised and validated exactly (casefold,
  map01, validate, altchars, whitespace, pad, wrapcol, Adobe, foldspaces,
  custom ignorechars).
- [x] **Done** — No benchmark results from failed correctness cases used;
  mismatches abort the campaign.
- [x] **Done with limitation** — Error behavior is covered by the full
  differential suite (4,125 golden cases incl. 623 rejections, 120,000 seeded
  randomized valid/malformed cases, adversarial/error tests) rather than by
  timed malformed performance workloads; malformed-input performance was not
  measured.
- [x] **Done** — After every production change, golden vectors remained
  synchronized with CPython 3.12.3 (`--check` clean; golden files not edited).

## 3. Workload generation

- [x] **Done** — Deterministic payload generator (Lehmer mod `2^31-1`, mul
  `48271`) with recorded seed rule; other patterns fixed byte sequences.
- [x] **Done** — Valid decoder inputs generated only by CPython 3.12.3
  (`scripts/generate_dataset.py`); no generation inside timed regions.
- [x] **Done** — Sizes cover 16 B, 256 B, 4 KiB, 64 KiB, 1 MiB, and 8 MiB
  stress (memory permitted).
- [x] **Done** — Payload patterns cover random, zeros, repeated, sequential,
  text-like, and spaces (Ascii85 foldspaces).
- [x] **Done** — Scope covers all supported public APIs/options: Base16,
  Base32, Base32hex, Base64 standard/URL-safe/altchars/strict/permissive,
  multiline, Base85 (pad), Ascii85 (foldspaces, wrapcol, pad, Adobe,
  ignorechars).
- [x] **Done** — Unimplemented/excluded APIs (legacy file-object
  `encode`/`decode`, CLI, streaming, `*_into`, SIMD) not benchmarked.
- [x] **Done** — Dataset shared by both drivers; identical payload deduplicated
  and byte-identical inputs; dataset format documented in
  `benchmarks/datasets/README.md`.

## 4. Measurement quality

- [x] **Done** — Warm-ups before timed samples (5/5/5/5/2/1 by size profile).
- [x] **Done** — Multiple independent samples per workload (7/7/7/7/5/3 per
  run × 3 independent driver runs = 21/21/21/21/15/9 pooled samples).
- [x] **Done** — Median reported as primary statistic; min, max, mean, std, CV,
  quartiles/IQR, and IQR/median recorded in JSON.
- [x] **Done** — Per-operation latency (`median_ns / reps`) and throughput
  (raw payload MiB/s plus input/output MiB/s) recorded; expansion ratio and
  input/output byte counts recorded.
- [x] **Done** — Small-size batches use recorded reps (4096/512/64/4) to
  reduce timer noise; large sizes use reps 1.
- [x] **Done** — Both drivers self-time with `perf_counter_ns`; compilation,
  process startup, dataset I/O/parsing, and validation I/O excluded from
  timed regions.
- [x] **Done** — Both implementations use same input bytes, options, reps,
  warm-ups, samples, and statistics formulas.
- [x] **Done** — Baseline and optimized results stored in distinct files;
  baseline never overwritten.
- [x] **Done** — Raw sample lists retained in each JSON entry for independent
  recomputation.
- [x] **Done with limitation** — Host is an unpinned laptop; baseline 63/200
  workloads had >1.5× per-run median spread (optimized 3/200). Pooled medians
  used; stability tables generated; no formal confidence intervals or
  significance tests. 8 MiB CPython Base64 timings show high relative variance;
  documented as a limitation.
- [x] **Done** — No cherry-picking: all 200 workloads reported; min/max and
  slowest rows visible; unchanged-code differences documented as host
  variation.

## 5. Benchmark reproducibility

- [x] **Done** — Orchestrator (`scripts/run_benchmarks.py`) generates dataset
  with exact oracle, validates, builds Mojo driver, runs both drivers, merges
  runs, writes JSON, and prints summary.
- [x] **Done** — Dataset generator (`scripts/generate_dataset.py`) refuses
  non-3.12.3 interpreters; dataset format and seeds documented.
- [x] **Done** — Tables reproducible from JSON via `compare_results.py`.
- [x] **Done** — Structural validation via `validate_results.py` passed for
  baseline, optimized, and memory documents.
- [x] **Done** — Process-level peak RSS measured with `measure_memory.py` in
  fresh child processes; results stored in `results/memory.json`.
- [x] **Done with limitation** — Memory figures are full-dataset process
  high-water marks, not per-workload measurements; exact allocation counts not
  instrumented.
- [x] **Done** — Commands, toolchain versions, CPU/OS, payload seeds, sizes,
  options, sample counts, medians, dispersion, throughput, correctness status,
  and git revision recorded in result documents.
- [x] **Done** — `benchmarks/README.md` and `benchmarks/datasets/README.md`
  updated; placeholder Stage 2 wording replaced.

## 6. Comparison fairness

- [x] **Done** — CPython timing driver runs under exact `/usr/bin/python3.12`
  (3.12.3) using stdlib `base64`; version check exits 2 on any other version.
- [x] **Done** — Mojo timing driver built with pinned Mojo 1.2.0 and imports
  only `mojo_base64`; no Python FFI/runtime.
- [x] **Done** — Same logical operation and options mapped for both sides
  (opcodes 1–18/flags; e.g. CPython `b32decode(..., casefold=, map01=)` vs Mojo
  `B32DecodeOptions`; CPython `a85encode/decode` kwargs vs Mojo options
  structs; Base64 altchars/validate/wrappers).
- [x] **Done** — CPython wrapper limitation respected:
  `standard_b64decode`/`urlsafe_b64decode` benchmarked with
  `validate=False` (their CPython signatures have no `validate` parameter);
  no `validate=True` wrapper comparison claimed.
- [x] **Done** — Both sides construct options per call; no precomputation
  hidden on one side.
- [x] **Done** — No harness/I/O/JSON overhead included in codec timing; guard
  computation is identical and minimal.
- [x] **Done** — `std.base64` comparison not included; documented as omitted
  optional native baseline, not a compatibility oracle.

## 7. Optimization validation

- [x] **Done** — Baseline completed and stored before any production
  optimization.
- [x] **Done** — Original scalar sources preserved for reference outside the
  repository (`/tmp/b64probe/scalar_src`); baseline JSON untouched.
- [x] **Done** — Experiments performed one at a time with reversible changes
  and distinct result files.
- [x] **Done** — Each kept optimization:
  - preserved documented semantics and error behavior;
  - passed exact validation before timing;
  - passed full golden drift check, 46 pytest tests, and 24 native Mojo tests;
  - showed a measured improvement; combined encode/encodebytes changes
    documented in `PERFORMANCE_REPORT.md` §12;
  - did not use unsafe pointers or introduce dependencies.
- [x] **Done** — Table-based decode iteration (1.25×) was superseded by
  arithmetic mapping (6.18×); intermediate data kept in
  `experiment_b64_decode_fastpath.json`.
- [x] **Done** — Modest unroll experiment (1.05×) retained only as shared
  append helper enabling the 1.60× `encodebytes` improvement; rationale
  documented.
- [x] **Done with limitation** — No SIMD implementation; documented assessment
  in `PERFORMANCE_REPORT.md` §14 (scalar fast paths sufficient for this
  stage; SIMD API churn and validation cost; future candidate).
- [x] **Done** — No optimization attempted on already-fast Base85/Ascii85 or
  unmeasured hypotheses (Ascii85 capacity/buffer changes); documented as
  future candidates.

## 8. Final test results (executed)

| Check | Command | Result |
|---|---|---|
| Golden drift | `/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py --check` | `golden vectors: 4125 cases, drift check clean` |
| Full library suite | `env PATH=... MODULAR_HOME=... .venv/bin/python scripts/run_library_tests.py base64` | golden clean; 46 pytest passed; 24 native tests passed; `base64: all tests passed` |
| Final benchmark validation | `run_benchmarks.py --regenerate-dataset --runs 3 --output results/optimized.json` | 200/200 workloads exact byte match; 3 runs; JSON written |
| Baseline validation | `validate_results.py results/baseline.json` | `ok: 200 workloads, 7 codecs, 3 runs` |
| Optimized validation | `validate_results.py results/optimized.json` | `ok: 200 workloads, 7 codecs, 3 runs`; memory document ok |
| Ruff check | `.venv/bin/ruff check libraries shared scripts` | `All checks passed!` (exit 0) |
| Ruff format | `.venv/bin/ruff format --check libraries shared scripts` | `322 files already formatted` (exit 0 after formatting the 4 new benchmark Python files) |
| Python compile | `.venv/bin/python -m compileall -q libraries/base64/tests libraries/base64/benchmarks` | exit 0; generated `__pycache__` removed afterward |
| Markdown links | local-link validation script over `libraries/base64/**/*.md` (fenced/inline code excluded) | 29 local links checked across 20 Markdown files, 0 missing targets |
| Whitespace | trailing-whitespace scan on `libraries/base64/**/*.{md,py,mojo,json,toml}` | 0 trailing-whitespace matches |
| Git whitespace | `git --no-pager diff --check` | exit 0 (tracked changes are pre-existing; new files also whitespace-clean) |
| Pixi | `pixi --version` / Pixi tasks | unavailable (`pixi: not found`); not claimed |

*Note:* The full repository `scripts/run_all_tests.py` cannot run without Pixi
and is not claimed. All executed checks are also summarized in the final
Stage 5 report; no check is claimed unless it executed successfully.

## 9. Deliverables checklist

- [x] `benchmarks/scripts/workloads.py`, `generate_dataset.py`,
  `run_benchmarks.py`, `compare_results.py`, `validate_results.py`,
  `measure_memory.py`
- [x] `benchmarks/mojo/benchmark_base64.mojo`, `benchmarks/python/benchmark_base64.py`
- [x] `benchmarks/datasets/README.md`, `datasets/.gitignore`
- [x] `benchmarks/results/baseline.json`, `baseline_tables.md`, `optimized.json`,
  `optimized_tables.md`, `memory.json`, `README.md`, and `experiment_*.json`
- [x] `benchmarks/README.md` replaced with real documentation
- [x] `docs/PERFORMANCE_REPORT.md`
- [x] `docs/PERFORMANCE_CHECKLIST.md`
- [x] Existing docs updated for Stage 5 (README, IMPLEMENTATION_NOTES,
  ARCHITECTURE, API_SCOPE, COMPATIBILITY_MATRIX, TESTING_STRATEGY,
  TOOLCHAIN_FEASIBILITY, IMPLEMENTATION_PLAN)
- [x] No production files changed outside `libraries/base64/`; no commits,
  pushes, tags, or releases; `TIMESTAMP.md` and unrelated working-tree changes
  preserved.
