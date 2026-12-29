# Phase 5 completion report — PyroMojo `binascii` v0.1.0

## 1. Executive summary

Phase 5 — Performance Benchmarking & Analysis — is complete. A reproducible,
correctness-gated benchmark harness under `libraries/binascii/benchmarks/`
compared native Mojo `mojo_binascii` (Mojo 1.2.0, build `2016d0cd`) against
CPython 3.12.3 `binascii` across **152 workloads** spanning all 12 approved
functions/aliases, five operand sizes, five deterministic data patterns, and
option variants. Both implementations received byte-identical inputs from one
CPython-generated dataset; every workload's exact output matched CPython 3.12.3
before timing.

Key findings (optimized implementation, 5 independent driver runs):

- **CPython is faster in bulk** for hex encode/decode, Base64 encode/decode,
  CRC-32 at ≥256 B, and most QP workloads. Family medians (CPython/Mojo):
  hex 0.33×, base64 0.31×, quoted-printable 0.78×, checksum 1.00×, UU 3.20×.
- **Mojo is faster for UU encoding** (3.2–4.3×) and for most operations at
  **16-byte inputs** where fixed call/allocation overhead dominates (all core
  16 B workloads >1.05×; e.g. CRC-32 6.91× after optimization, CRC-HQX 4.77×,
  UU encode 4.31×, Base64 encode 2.63×).
- **Near parity:** QP encoding at ≥4 KiB (0.95–0.99× at 64 KiB/1 MiB) and
  CRC-HQX at ≥4 KiB (1.00–1.01×).
- **One justified production optimization implemented:** CRC-32 now uses an
  immutable `comptime StaticTuple[UInt32, 256]` lookup table instead of
  rebuilding a `List[UInt32]` table per call. 16 B CRC-32 improved from
  160.81 ns to 12.92 ns per call (12.44× Mojo; vs CPython 0.56× → 6.91×);
  256 B 1.36×; 4 KiB 1.03×; 64 KiB/1 MiB ~1.01–1.02×. No API, error, ownership,
  or resource-guard behavior changed.
- All regressions pass after the production change: **35/35 native tests**,
  **5/5 Python smoke tests**, and the complete Phase 3 suite with all expected
  counts and **0 mismatches** (including golden drift 0). Benchmark validation
  is 152/152 exact in both baseline and optimized campaigns.
- No Phase 6 work (root integration, release notes, commits, tags, publication)
  was performed.

No claim of universal superiority is made: CPython wins most large-input
workloads; Mojo's measured wins are concentrated in UU encode, small-input
fixed-overhead cases, CRC-HQX parity, and QP encode parity/small variants.

## 2. Environment

| Item | Value |
|---|---|
| OS / kernel | Ubuntu 24.04.5 LTS; Linux `7.0.0-28-generic`; `x86_64` |
| CPU | AMD Ryzen 7 6800H with Radeon Graphics; 16 logical CPUs |
| Memory | ~14 GiB total; available memory recorded at run start in JSON |
| Mojo | `.pixi/envs/default/bin/mojo` → `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → CPython 3.12.3 |
| Driver Python | `.venv/bin/python` → Python 3.13.14 (orchestration only) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi | unavailable (`pixi: not found`); no Pixi validation claimed |
| Repository | branch `main`, HEAD `40635a6385ee0037c621735548005916b601400b`; uncommitted `libraries/binascii/` |

## 3. Methodology

- **Dataset and inputs:** `benchmarks/scripts/generate_dataset.py` runs under
  exact CPython 3.12.3 and writes a deterministic binary dataset (152 workloads,
  5,679,002 bytes, SHA-256
  `070c8992e22d891eba347bef265a0077f0aa181341f340fc392df5f9e5a627f0`).
  Payloads are deterministic (Lehmer generator for random, fixed byte patterns
  for other datasets); decoder operands are produced by the CPython 3.12.3
  oracle during generation. Both drivers read the same dataset.
- **Correctness gate:** both drivers run `--validate` before timing and produce
  deterministic binary streams of exact outputs; the orchestrator compares them
  byte-for-byte against each other (independent Mojo vs CPython implementations)
  and aborts on any difference. Timing-mode guard checksums (sum of output lengths
  for byte codecs, sum of returned values for CRCs) and output lengths must also
  agree between drivers. Exact content is covered by the validation stream; no
  timing result is accepted without validation.
- **Timing:** each driver runs natively (compiled Mojo executable / CPython
  3.12.3 process) and times calls with `perf_counter_ns`. Compilation, process
  startup, dataset I/O/parsing, and validation are outside timed regions.
  Warm-up batches precede timed samples.
- **Batch throughput:** operations are called `reps` times in a tight loop per
  sample; result lengths/CRC values are consumed to keep work live (no heavy
  per-call guard). Per-workload profiles: ≤16 B 4096 reps / 5 warm-ups / 7
  samples per run; ≤256 B 512/5/7; ≤4 KiB 64/5/7; ≤64 KiB 4/5/7; 1 MiB 1/2/5.
  5 independent runs are pooled (35 batch samples per workload, 25 for 1 MiB).
  `per_op_ns = median(batch sample ns) / reps`; `throughput_mib_s` uses operand
  input bytes and `output_mib_s` uses result bytes.
- **Single-call latency:** separate pass times one call per sample (31 samples
  per run × 5 runs = 155 pooled) with `perf_counter_ns` around the call; result
  consumed after the timer. Includes timer/language call overhead; tiny-input
  values are quantized and interpreted with that limitation.
- **Fairness:** CPython calls the real standard-library `binascii` under
  `/usr/bin/python3.12`; Mojo calls the native package with the same inputs,
  options, reps, and sampling profile. CPython callables are pre-bound with
  `functools.partial` outside timed loops; CPython timings still include
  Python-level call/loop and timer overhead. Speedup convention:
  `speedup = CPython median / Mojo median` (>1 = Mojo faster; <1 = CPython
  faster; 0.95–1.05 = similar).
- **Limitations:** laptop frequency/scheduling noise produced >1.5× per-run
  median spread in 11 of 304 implementation/workload pairs (pooled medians
  reported); no allocation counts, RSS, or perf profiling; `MAX_OUTPUT_BYTES` is
  a logical guard, not an RSS ceiling.

## 4. Benchmark coverage

- **Hex:** `b2a_hex`, `hexlify`, `b2a_hex` separator variant (`sep=':'`,
  `bytes_per_sep=2`), `a2b_hex`, `unhexlify`.
- **Base64:** `b2a_base64` (`newline=True`; option `newline=False`),
  `a2b_base64` permissive and strict.
- **UU:** `b2a_uu` (default and `backtick=True`), `a2b_uu`; payload sizes 16 B
  and 45 B (the `MAX_UU_BYTES` limit) with encoded line lengths 26 B and 62 B.
- **Quoted-printable:** `b2a_qp` text default, header text, binary+quotetabs,
  plus header+binary+quotetabs option; `a2b_qp` default and header.
- **Checksums:** `crc32`, `crc_hqx`; `init=0xFFFFFFFF` / `0xFFFF` option
  workloads at 4 KiB.
- **Sizes:** 16 B, 256 B, 4 KiB, 64 KiB, 1 MiB operand sizes for non-UU
  operations (UU bounded to 45-byte payloads; decode lines 26 B/62 B).
- **Patterns:** random binary, ASCII text, valid UTF-8 byte sequences,
  non-printable/high-byte data, escaping-heavy data; all five at 4 KiB (UU max)
  for each core operation, random across all sizes.
- **Counts:** 152 workloads: 15 standard core operations × 5 random sizes = 75;
  UU core 2 operations × 2 payload sizes = 4; pattern sweep 15 × 4 + UU 2 × 4 =
  68; option variants 5.

## 5. Execution results (optimized implementation)

Family summary (152 workloads; speedup = CPython median ÷ Mojo median):

| Family | Workloads | Median speedup | Min | Max | Mojo faster (>1.05×) | CPython faster (<0.95×) | Similar |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hex` | 45 | 0.33× | 0.20× | 1.41× | 5 | 40 | 0 |
| `base64` | 28 | 0.31× | 0.29× | 2.63× | 3 | 25 | 0 |
| `uu` | 13 | 3.20× | 0.73× | 4.31× | 8 | 5 | 0 |
| `quoted_printable` | 46 | 0.78× | 0.43× | 2.98× | 7 | 30 | 9 |
| `checksum` | 20 | 1.00× | 0.11× | 6.91× | 3 | 9 | 8 |

Selected scaling speedups by operand size (random payloads; full table in
[`PERFORMANCE.md`](PERFORMANCE.md) §5 and
[`../benchmarks/results/optimized_tables.md`](../benchmarks/results/optimized_tables.md)):

| Operation | 16 B | 256 B | 4 KiB | 64 KiB | 1 MiB | 1 MiB CPython | 1 MiB Mojo |
|---|---:|---:|---:|---:|---:|---:|---:|
| `b2a_hex` | 1.38× | 0.48× | 0.33× | 0.32× | 0.32× | 1401.6 MiB/s | 444.2 MiB/s |
| `a2b_hex` | 1.30× | 0.35× | 0.21× | 0.20× | 0.20× | 2820.9 MiB/s | 564.3 MiB/s |
| `b2a_base64` | 2.63× | 0.73× | 0.33× | 0.31× | 0.31× | 1451.0 MiB/s | 444.1 MiB/s |
| `a2b_base64_perm` | 1.96× | 0.45× | 0.32× | 0.30× | 0.31× | 836.4 MiB/s | 256.6 MiB/s |
| `a2b_base64_strict` | 1.87× | 0.42× | 0.29× | 0.29× | 0.29× | 838.2 MiB/s | 241.5 MiB/s |
| `b2a_qp_text` | 1.93× | 0.77× | 0.99× | 0.95× | 0.97× | 92.3 MiB/s | 89.8 MiB/s |
| `a2b_qp` | 2.96× | 0.78× | 0.44× | 0.69× | 0.74× | 583.5 MiB/s | 430.6 MiB/s |
| `crc32` | 6.91× | 0.42× | 0.13× | 0.11× | 0.11× | 4896.8 MiB/s | 535.6 MiB/s |
| `crc_hqx` | 4.77× | 1.14× | 1.00× | 1.01× | 1.00× | 474.2 MiB/s | 476.1 MiB/s |
| `b2a_uu` | 4.31× (16 B) | 4.20× (45 B) | — | — | — | 149.2 MiB/s (45 B) | 626.8 MiB/s (45 B) |
| `a2b_uu` | 1.05× (26 B) | 0.73× (62 B) | — | — | — | 427.3 MiB/s (62 B) | 311.6 MiB/s (62 B) |

Batch vs single-call: for larger inputs, batch per-op and single-call latency
medians agree closely (`b2a_hex` 1 MiB: CPython 713.5 µs vs 714.1 µs latency;
Mojo 2.251 ms vs 2.253 ms). At 16 B, timer/call overhead is visible (e.g.,
`crc32` batch 12.9 ns vs latency 40 ns Mojo; 89.2 vs 110 ns CPython), so tiny
latency speedups understate batch speedups where work is very short; both batch
and latency speedups are recorded per workload in JSON/tables.

Pattern and option effects (measured; details in `PERFORMANCE.md` §7):

- Non-random pattern median speedups across all operations were 0.43–0.50×;
  QP encoding is the most pattern-sensitive (`b2a_qp_text-utf8-4096` 0.43×;
  escaping 0.66×; ascii 0.83×), while large random/escape-heavy QP inputs
  converge to ~0.95–0.99× because both implementations are branch-bound.
- Option variants: `b2a_base64` `newline=False` 0.32×; `b2a_uu` `backtick=True`
  3.98×; `b2a_qp` header+binary+quotetabs 1.17× at 4 KiB; `crc32` init max
  0.13×; `crc_hqx` init max 1.01×. CRC initial values have negligible effect.

## 6. CRC-32 optimization investigation outcome

Phase 4 finding CR-04 (per-call CRC-32 lookup-table construction) was confirmed
as a meaningful bottleneck for small calls and fixed on production code:

- Baseline 16 B CRC-32: Mojo 160.81 ns vs CPython 89.25 ns (0.56×). Isolated
  head-to-head probe: current 159.55 ns vs static-table 13.01 ns at 16 B (12.3×);
  256 B 586.5 → 438.4 ns (1.34×); ≥4 KiB ~1.0×.
- Implemented `comptime CRC32_TABLE: StaticTuple[UInt32, 256]` generated from
  reflected polynomial `0xEDB88320`; immutable, no mutable global state; API and
  CRC semantics unchanged; `crc_hqx` untouched.
- Optimized 16 B CRC-32: **12.92 ns** per call (12.44× Mojo; vs CPython **6.91×**);
  256 B 436.96 ns (1.36× Mojo; vs CPython 0.42×); 4 KiB 7,288.55 ns (1.032×);
  64 KiB 116,732 ns (1.009×); 1 MiB 1,867,120 ns (1.010×). Single-call 16 B
  latency 180 → 40 ns.
- Large-input CRC-32 remains ~535 MiB/s Mojo vs ~4.9 GiB/s CPython; the bulk
  scalar loop gap (~9.1× slope) is a deferred architectural candidate
  (slice-by-N/hardware CRC), not addressed in Phase 5.
- Non-CRC-32 workloads were effectively unchanged (after/before Mojo ratio median
  0.9945, min 0.902, max 1.121, 2/142 >10%, consistent with noise).
- Full detail and rejected/deferred candidates:
  [`OPTIMIZATION_REPORT.md`](OPTIMIZATION_REPORT.md); machine-readable evidence:
  [`../benchmarks/results/optimization_comparison.json`](../benchmarks/results/optimization_comparison.json).

## 7. Compatibility verification

After the `crc.mojo` change (production files changed exactly one file):

| Check | Result |
|---|---|
| `tests/run_tests.py` | exit 0 — **35/35 native**, **5/5 pytest smoke** |
| `tests/python/run_phase3.py` | exit 0 — golden 6,920; drift 5/5; differential 6,920; single-byte 5,888; two-byte 1,507,328; three-byte partition 62,192; randomized 4,800; metamorphic 960; adversarial 1,242; CLI framing 10; **0 mismatches** |
| `tests/python/generate_golden.py --check` | exit 0 — no golden drift (5/5) |
| Benchmark correctness gate (baseline and optimized) | 152/152 workloads exact byte match vs CPython 3.12.3; timing guard checksums and output lengths matched |
| `validate_results.py` (baseline/optimized) | exit 0 — structurally valid, 152 workloads, 5 runs |
| Phase 3 three-byte qualification | Preserved: full 16.7M space **not** exhausted; deterministic 2,704-input partition only |

No API, error-category, ownership, bounds, or resource-guard behavior changed.

## 8. Validation results (after all changes)

| Check | Result |
|---|---|
| `.venv/bin/python libraries/binascii/tests/run_tests.py` | exit 0 — 35 native, 5 smoke |
| `.venv/bin/python libraries/binascii/tests/python/run_phase3.py` | exit 0 — all expected suites, 0 mismatches |
| `.venv/bin/python libraries/binascii/tests/python/generate_golden.py --check` | exit 0 — no drift |
| `.venv/bin/ruff check libraries/binascii` | exit 0 — all checks passed |
| `.venv/bin/ruff format --check libraries/binascii` | exit 0 — `46 files already formatted` |
| Python byte-compilation of `libraries/binascii/**/*.py` | exit 0 |
| JSON parsing of all `libraries/binascii/**/*.json` | exit 0 — 11 files |
| TOML parsing of root `pixi.toml` and `libraries/binascii/pixi.toml` | exit 0 — 2 files |
| Markdown local link scan of `libraries/binascii/**/*.md` | 30 files, 170 local links checked, 0 missing |
| Dataset determinism regeneration to `/tmp` | exit 0 — byte-identical SHA-256 `070c8992...`, 5,679,002 bytes |
| `validate_results.py` baseline and optimized | exit 0 — 152 workloads, 5 families, 5 runs each |
| Benchmark table/comparison regeneration | exit 0 — baseline/optimized tables and `optimization_comparison.json` rewritten
| `git --no-pager diff --check` | exit 0 |
| Final Git status | only `?? libraries/binascii/` (dataset ignored by `.gitignore`) |

## 9. Files created or modified

Created (benchmark infrastructure):

- `benchmarks/README.md`
- `benchmarks/datasets/.gitignore`, `benchmarks/datasets/README.md`
- `benchmarks/mojo/benchmark_binascii.mojo`
- `benchmarks/python/benchmark_binascii.py`
- `benchmarks/scripts/workloads.py`
- `benchmarks/scripts/generate_dataset.py`
- `benchmarks/scripts/run_benchmarks.py`
- `benchmarks/scripts/compare_results.py`
- `benchmarks/scripts/compare_baseline_optimized.py`
- `benchmarks/scripts/validate_results.py`
- `benchmarks/results/README.md`
- `benchmarks/results/baseline.json`, `baseline_tables.md`
- `benchmarks/results/optimized.json`, `optimized_tables.md`
- `benchmarks/results/optimization_comparison.json`
- Generated (gitignored, not committed): `benchmarks/datasets/workloads.bin`

Created (documentation):

- `docs/PERFORMANCE.md`
- `docs/OPTIMIZATION_REPORT.md`
- `docs/PHASE_5_REPORT.md`

Modified:

- `mojo/mojo_binascii/crc.mojo` — immutable comptime CRC-32 table; API and
  semantics unchanged (only production source change)
- `docs/IMPLEMENTATION.md` — updated CRC-32 implementation description,
  validation summary, and Phase 5 note on static table
- `README.md` — Phase 5 status, benchmark documentation/results links, summary
  pointer
- `tests/python/reports/phase3_results.json` and
  `randomized_manifest.json` — rewritten deterministically by the required
  post-change Phase 3 rerun; same schema/counts, zero mismatches

Unchanged: all other production modules; native/Phase 3/smoke test code;
historical Phase 1–4 reports; root files and other libraries.

## 10. Git status

- Branch: `main`
- HEAD: `40635a6385ee0037c621735548005916b601400b` (unchanged)
- Working tree: only `?? libraries/binascii/` (entire library tree uncommitted;
  no commits, tags, pushes, root integration, or releases in Phase 5)
- `benchmarks/datasets/workloads.bin` is gitignored and reproducible from
  `generate_dataset.py`
- `git diff --check`: clean (no tracked modifications)
- Pixi remains unavailable; no Pixi validation claimed.

## 11. Limitations and unresolved items

- Benchmark results are specific to the recorded host/toolchain and workload
  matrix; they are not universal performance guarantees. Host noise affected 11
  of 304 implementation/workload pairs (>1.5× per-run median spread); pooled
  medians are reported and `optimized_tables.md` lists unstable workloads.
- CPython timings include Python call/loop and timer overhead; Mojo timings
  include native call/loop and timer overhead. Tiny-input (16 B) speedups are
  call-inclusive; batch throughput at ≥4 KiB is the most reliable algorithm
  comparison. Single-call latency samples include timer overhead at tiny sizes.
- No memory/RSS or allocation-count benchmarking was performed; no fixed RSS
  ceiling is claimed. `MAX_OUTPUT_BYTES` remains a logical guard.
- UU is limited to 45-byte payloads by API contract; scaling conclusions for UU
  cover 16 B/45 B payloads (26 B/62 B decode lines), not 1 MiB.
- Full three-byte differential space remains unexhausted (Phase 3 qualification).
- Deferred optimization candidates (hex/Base64 scalar loops, CRC-32 bulk loop,
  etc.) are documented in [`OPTIMIZATION_REPORT.md`](OPTIMIZATION_REPORT.md);
  no speculative optimization was implemented beyond the measured CRC-32 table
  change.
- Pixi CLI unavailable; no Pixi solve/install/lock validation claimed.
- Phase 6 has not been started.

**PHASE 5 COMPLETE — READY FOR PHASE 6**
