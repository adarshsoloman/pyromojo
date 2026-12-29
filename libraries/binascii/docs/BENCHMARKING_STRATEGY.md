# Benchmarking strategy — `binascii` v0.1.0 (Phase 1 design)

This document defines the future Phase 5 performance methodology. **No
benchmarks were run in Phase 1**; the objective here is a reproducible,
correctness-gated plan. A Phase 1 benchmark would be premature and is outside
the phase boundary.

> **Post-Phase-5 status:** the benchmark harness is implemented under
> [`../benchmarks/`](../benchmarks/README.md), with deterministic datasets and
> correctness-gated results. Executed measurements, analysis, and limitations
> are in [`PERFORMANCE.md`](PERFORMANCE.md), [`OPTIMIZATION_REPORT.md`](OPTIMIZATION_REPORT.md),
> and [`PHASE_5_REPORT.md`](PHASE_5_REPORT.md).

## 1. Benchmark environment record

Every benchmark run must record:

- OS/version, kernel, architecture, CPU model, physical/logical cores, total
  and available RAM at run start.
- Pinned Mojo executable path and version/build
  (`.pixi/envs/default/bin/mojo`, `Mojo 1.2.0 (2016d0cd)`,
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`).
- CPython oracle path/version (`/usr/bin/python3.12`, 3.12.3); never Python
  3.13 as the benchmark reference.
- Driver Python/version, Ruff, benchmark harness version; Git branch, HEAD,
  and working-tree status; Pixi availability (currently unavailable; no claim).
- Do not invent hardware information; capture it from the host at run time.

## 2. Fairness and correctness principles

- Both implementations receive equivalent patterns/inputs/options/operation
  types and workload sizes. Binascii has no pattern compilation; separate
  module import/startup/table initialization from measured codec calls where
  applicable.
- Every workload must be correctness-validated against exact CPython 3.12.3
  (exact bytes/ints, option semantics, errors) **before** timing contributes
  to results. A workload with incorrect output is invalid and must be fixed
  first.
- Do not compare semantically different operations; document API adaptations
  (e.g., Mojo `Span`/`List` vs Python `bytes`, typed CRC ints) and ensure the
  workload performs equivalent conversions/operations for both.
- Report losses and wins; no universal speedup claims. Use a single ratio
  convention everywhere: `speedup = CPython_median / Mojo_median` (above 1.0
  means Mojo faster; below 1.0 means CPython faster; ~1.0 means similar).
- Do not use wall-clock timing as a security assertion; Phase 3 security tests
  use deterministic budgets/errors, not timing.

## 3. Workload inventory (proposed)

### Codec families

- **Hex:** encode/decode; with/without separator; `bytes_per_sep` positive,
  negative, 1/2/4, out-of-range; lowercase/uppercase decode; valid and invalid
  inputs.
- **Base64:** encode (`newline=True/False`); decode strict/permissive;
  canonical, whitespace-heavy, invalid/ignored-byte, padding-edge inputs;
  missing/excess padding.
- **UU:** encode lengths 0–45 with default/backtick; decode valid lines,
  zero-filled/truncated lines, trailing whitespace, invalid lines.
- **QP:** encode/decode across all 8 `(quotetabs, istext, header)`
  combinations; text/newline-heavy, long lines (wrap boundaries), spaces/tabs,
  dots, `=` runs, high bytes.
- **Checksums:** `crc32`, `crc_hqx` full-buffer and incremental chunking
  (e.g., 4 KiB/64 KiB chunks); empty, small, large, all-byte patterns.

### Input sizes and payload patterns

- Sizes: 0, 1, 2, 3, 15, 16, 44, 45, 46, 62/63, 75/76/77, 255, 256, 1 KiB,
  4 KiB, 16 KiB, 64 KiB, 256 KiB, 1 MiB, 4 MiB (plus larger where practical
  within limits). Record byte length and, for text-like QP cases, line/char
  characteristics.
- Patterns: zeros, 0xFF, sequential 0–255, repeating short patterns,
  pseudo-random bytes from fixed recorded seeds, ASCII text, newline/CRLF-heavy
  text, QP-special (`=`, `_`, `.`, spaces/tabs), Base64-valid and malformed
  payloads, hex-valid/invalid payloads, UU valid line sets.
- Include boundary/error workloads (rejected inputs, exact error paths) but do
  not mix them with successful timing aggregates; report separately.

## 4. Measurement methodology

- **Compilation/initialization vs execution:** Mojo is compiled; measure
  runtime operation in a compiled benchmark binary/CLI where module/table
  initialization is separated from the timed loop. Do not include Mojo compiler
  time in runtime comparisons. For CPython, record import-time behavior
  separately if measured; `binascii` is built-in. If CLI process startup is
  measured, report it separately from in-process call latency.
- **Warm-up:** run warm-up iterations (e.g., enough to stabilize caches/table
  construction) before timed repetitions; exclude warm-up from reported
  timings.
- **Repetitions:** multiple independent runs (e.g., 5 or more; sufficient to
  distinguish stable medians from noise); record every run or summary
  median/min/max/dispersion. Never select only the fastest run.
- **Metrics:** median latency per operation, operations/second, bytes or
  characters processed/second where meaningful, speedup ratio with direction,
  variability. Record absolute times, iterations, input sizes, and command.
- **Correctness gate:** run the oracle comparison for every workload before
  timing; record validation stream hashes/counts and abort timing for any
  mismatch. Keep result JSON machine-readable with benchmark ID, operation,
  options, input characteristics, implementation, compiler/runtime,
  repetition, runtime, correctness status, and memory where applicable.

## 5. Memory methodology

- Use fresh processes for equivalent process-level measurements; do not compare
  one process's peak RSS with another's current RSS.
- Measure and report separately:
  1. process RSS/peak RSS (or equivalent) in fresh Mojo and CPython processes;
  2. incremental memory for an operation;
  3. input byte size and output size;
  4. logical output accounting versus actual allocations.
- Binascii's `MAX_OUTPUT_BYTES` is a logical output guard, not an RSS limit;
  memory results must not imply a fixed RSS ceiling. Document allocator/
  runtime limitations and measurement tooling (`/usr/bin/time -v`, `ru_maxrss`,
  etc.) honestly.
- Representative memory cases: empty/small/large encode/decode (hex, base64,
  uu, qp), QP worst-case expansion, CRC on large input (no output allocation),
  repeated calls, and incremental CRC chunking.

## 6. Scaling and analysis

- Scale input length geometrically (e.g., 1×, 2×, 4×, 8×) for each family and
  verify linear expected behavior/actual timings; note any outliers
  (branching, wrapping, copy/decoding overhead).
- Analyze by category (hex, Base64, UU, QP, CRC32, CRC-HQX) rather than a
  single aggregate; identify wins, losses, similar results, and inconclusive
  cases.
- Known API adaptation costs to account for: Mojo `Span`/`List` conversions,
  pre-sized output allocations, and typed CRC values; CPython's C `binascii`
  is expected to be fast on some paths—report actual measurements, not
  assumptions.
- Bottleneck investigation must distinguish measured findings from hypotheses;
  use profiling tools if available and record methodology/overhead.
- Do not introduce SIMD or replace algorithms based on unmeasured assumptions;
  scalar implementations are the v0.1.0 baseline. Any future optimization needs
  before/after evidence, full correctness revalidation, and documented
  production changes.

## 7. Reproducibility

- Fixed seeds recorded per workload; deterministic dataset generation (or
  deterministic in-memory patterns); stable benchmark IDs/order; canonical JSON
  results; environment metadata; exact commands.
- Store generated result artifacts in a documented location
  (`benchmarks/results/` later) with a README explaining schema and limitations.
  Do not combine results from different environments without labels.
- Before Phase 5 begins, re-run the full relevant compatibility suite; after
  any production change, re-run full compatibility suites and affected
  benchmarks. Report actual counts/exit codes and never claim unexecuted
  validation.
