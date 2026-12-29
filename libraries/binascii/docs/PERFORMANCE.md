# Performance — `mojo_binascii` v0.1.0 (Phase 5)

Measured comparison of the native Mojo `mojo_binascii` package (Mojo 1.2.0)
against CPython 3.12.3's standard-library `binascii` on deterministic,
correctness-validated workloads. This document reports what was measured; it
does **not** claim universal superiority for either implementation.

Machine-readable results: [`../benchmarks/results/optimized.json`](../benchmarks/results/optimized.json)
(baseline: [`baseline.json`](../benchmarks/results/baseline.json));
generated tables: [`optimized_tables.md`](../benchmarks/results/optimized_tables.md);
optimization evidence: [`OPTIMIZATION_REPORT.md`](OPTIMIZATION_REPORT.md) and
[`../benchmarks/results/optimization_comparison.json`](../benchmarks/results/optimization_comparison.json).

## 1. Environment

| Item | Value |
|---|---|
| OS / kernel | Ubuntu 24.04.5 LTS; Linux `7.0.0-28-generic`; `x86_64` |
| CPU | AMD Ryzen 7 6800H with Radeon Graphics (16 logical CPUs) |
| Memory | ~14 GiB total; available memory captured at run start in result JSON |
| Mojo | `.pixi/envs/default/bin/mojo` → `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → CPython 3.12.3 |
| Driver Python | `.venv/bin/python` → Python 3.13.14 (orchestration only) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi | unavailable (`pixi: not found`); no Pixi validation claimed |
| Repository | `main` @ `40635a6385ee0037c621735548005916b601400b`; uncommitted `libraries/binascii/` tree |

## 2. Methodology

- **Shared deterministic inputs.** `scripts/generate_dataset.py` runs under
  exact CPython 3.12.3 and writes one binary dataset (152 workloads, SHA-256
  `070c8992e22d891eba347bef265a0077f0aa181341f340fc392df5f9e5a627f0`).
  Both drivers read the same file; decoder operands are produced once by the
  CPython 3.12.3 oracle, not regenerated in timed regions.
- **Exact correctness gate.** Before timing, both drivers execute every workload
  in `--validate` mode and their binary output streams are compared
  byte-for-byte against each other (which are produced from independent Mojo and
  CPython implementations). 152/152 workloads matched exactly. During timing,
  guard checksums (sum of output lengths for byte codecs, sum of returned values
  for CRCs) and reported output lengths must also agree between drivers.
- **Self-timed, warm-up separated.** Each driver runs inside its own native
  executable/process (compiled Mojo binary / CPython 3.12.3 interpreter) and
  times calls with `perf_counter_ns`. Compilation, process startup, dataset I/O,
  parsing, and validation are outside timed regions. Warm-up batches are run
  before timed samples and excluded.
- **Batch throughput.** Timed batches call the target operation `reps` times in
  a tight native loop; the only per-call work outside the operation is obtaining
  and summing the result length (or CRC value) to keep the result live. Batch
  samples are 7 per run for ≤64 KiB and 5 per run for 1 MiB, with 5 independent
  driver runs pooled (35 or 25 batch samples per workload). Reported
  `per_op_ns = median(batch sample ns) / reps`; throughput is
  `(input_bytes / MiB) / (per_op_ns / s)` and output throughput uses
  `output_bytes`.
- **Single-call latency.** A separate pass times individual operation calls
  (`perf_counter_ns` around one call, result consumed after the timer):
  31 samples per run × 5 runs = 155 pooled samples per workload. Reported as
  median `latency_ns`. This includes timer/language call overhead and is
  therefore most informative at medium/large sizes; tiny-input latency values
  are quantized by timer resolution.
- **Python-side overhead minimized but present.** CPython callables are bound
  with `functools.partial` outside the timed loop to avoid per-call dispatch
  branches. CPython timings still include Python interpreter call/loop and timer
  overhead; Mojo timings include native call/loop and timer overhead. At 16 B
  these fixed costs are a large fraction of total time.
- **Speedup convention.** `speedup = CPython median / Mojo median` for the same
  workload. Above 1.0× means Mojo is faster; below 1.0× means CPython is faster;
  0.95–1.05× is reported as "similar". `latency_speedup` uses single-call
  latency medians; batch speedup uses `per_op_ns`.
- **Not measured here:** allocation counts, process RSS/peak RSS, compiler/build
  time, SIMD or multi-threading. `MAX_OUTPUT_BYTES` is a logical output guard,
  not an RSS ceiling.

## 3. Workload coverage

Operations benchmarked independently (all 12 approved public functions/aliases):

- **Hex:** `b2a_hex`, `hexlify`, `b2a_hex` with separator (`sep=':'`, grouping 2),
  `a2b_hex`, `unhexlify`.
- **Base64:** `b2a_base64` (`newline=True`; option variant `newline=False`),
  `a2b_base64` permissive and strict.
- **UU:** `b2a_uu` (default and `backtick=True` option variant), `a2b_uu`.
- **Quoted-printable:** `b2a_qp` text default, header text, binary+quotetabs,
  plus header+binary+quotetabs option variant; `a2b_qp` default and header.
- **Checksums:** `crc32`, `crc_hqx` (plus max-initial-value option variants).

Sizes: **16 B, 256 B, 4 KiB, 64 KiB, 1 MiB** operand sizes for hex, Base64, QP,
and checksums. UU is bounded by `MAX_UU_BYTES = 45`:

| Operation | Sizes benchmarked | Notes |
|---|---|---|
| `b2a_uu` | 16 B, 45 B payload | 45 B is the per-call API maximum |
| `a2b_uu` | 26 B line (16 B payload), 62 B line (45 B payload) | realistic one-line operands at the same payload sizes |

Datasets (deterministic, fixed seeds/formulas):

- `random` — Lehmer pseudo-random bytes 0–255 (seed rule in dataset README).
- `ascii` — printable ASCII text with newlines.
- `utf8` — repeating valid multi-byte UTF-8 sequences plus ASCII padding.
- `nonprintable` — control/high bytes requiring escaping.
- `escaping` — `=`, space, underscore, dot, TAB, CR/LF, NUL, high bytes.

All five patterns are run for every core operation at 4 KiB (or at the 45-byte
UU maximum); random payloads additionally span all five sizes. Decode workloads
receive valid encoded operands derived from these payloads (hex/Base64/QP/UU
encoding generated by CPython 3.12.3 during dataset generation).

## 4. Overall family results (optimized implementation)

| Family | Workloads | Median speedup | Min | Max | Mojo faster (>1.05×) | CPython faster (<0.95×) | Similar (0.95–1.05×) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hex` | 45 | 0.33× | 0.20× | 1.41× | 5 | 40 | 0 |
| `base64` | 28 | 0.31× | 0.29× | 2.63× | 3 | 25 | 0 |
| `uu` | 13 | 3.20× | 0.73× | 4.31× | 8 | 5 | 0 |
| `quoted_printable` | 46 | 0.78× | 0.43× | 2.98× | 7 | 30 | 9 |
| `checksum` | 20 | 1.00× | 0.11× | 6.91× | 3 | 9 | 8 |

Speedup is CPython median ÷ Mojo median; >1 means Mojo faster.

Summary of direction:

- **CPython is faster in bulk** for hex encode/decode, Base64 encode/decode,
  CRC-32 at ≥256 B, and most QP workloads; it sustains roughly 0.8–4.9 GiB/s on
  these large random payloads while Mojo sustains roughly 0.25–0.57 GiB/s for
  hex/Base64/CRC-32 and ~0.43 GiB/s for QP decode.
- **Mojo is faster for UU encoding** (3.2–4.3×), and for most operations at
  **16-byte operands** where fixed call/allocation overhead dominates (hex
  encode 1.38×, Base64 encode 2.63×, CRC-32 6.91× after static-table
  optimization, CRC-HQX 4.77×, QP decode 2.96×, UU encode 4.31×).
- **Near parity:** QP encode at ≥4 KiB (0.95–0.99× at 64 KiB/1 MiB for text and
  header; binary+quotetabs 0.98–0.99×; 4 KiB variant 1.20× for binary+qt),
  CRC-HQX at ≥4 KiB (1.00–1.01×), QP header at 4 KiB (1.03×).
- No single ratio describes the library; results depend on operation, size, and
  pattern.

## 5. Input-size scaling and operation results

Speedups by operand size (random payloads) and 1 MiB throughput:

| Operation | 16 B | 256 B | 4 KiB | 64 KiB | 1 MiB | 1 MiB CPython | 1 MiB Mojo |
|---|---:|---:|---:|---:|---:|---:|---:|
| `a2b_base64_perm` | 1.96× | 0.45× | 0.32× | 0.30× | 0.31× | 836.4 MiB/s | 256.6 MiB/s |
| `a2b_base64_strict` | 1.87× | 0.42× | 0.29× | 0.29× | 0.29× | 838.2 MiB/s | 241.5 MiB/s |
| `a2b_hex` | 1.30× | 0.35× | 0.21× | 0.20× | 0.20× | 2820.9 MiB/s | 564.3 MiB/s |
| `a2b_qp` | 2.96× | 0.78× | 0.44× | 0.69× | 0.74× | 583.5 MiB/s | 430.6 MiB/s |
| `a2b_qp_header` | 2.98× | 0.94× | 0.54× | 0.68× | 0.74× | 585.6 MiB/s | 431.3 MiB/s |
| `b2a_base64` | 2.63× | 0.73× | 0.33× | 0.31× | 0.31× | 1451.0 MiB/s | 444.1 MiB/s |
| `b2a_hex` | 1.38× | 0.48× | 0.33× | 0.32× | 0.32× | 1401.6 MiB/s | 444.2 MiB/s |
| `b2a_hex_sep` | 1.41× | 0.62× | 0.50× | 0.49× | 0.47× | 834.6 MiB/s | 391.1 MiB/s |
| `b2a_qp_binary_qt` | 1.90× | 0.86× | 1.20× | 0.98× | 0.99× | 90.7 MiB/s | 90.1 MiB/s |
| `b2a_qp_header` | 1.92× | 0.87× | 1.03× | 0.95× | 0.98× | 90.9 MiB/s | 89.5 MiB/s |
| `b2a_qp_text` | 1.93× | 0.77× | 0.99× | 0.95× | 0.97× | 92.3 MiB/s | 89.8 MiB/s |
| `crc32` | 6.91× | 0.42× | 0.13× | 0.11× | 0.11× | 4896.8 MiB/s | 535.6 MiB/s |
| `crc_hqx` | 4.77× | 1.14× | 1.00× | 1.01× | 1.00× | 474.2 MiB/s | 476.1 MiB/s |
| `hexlify` | 1.39× | 0.47× | 0.33× | 0.32× | 0.32× | 1399.5 MiB/s | 443.8 MiB/s |
| `unhexlify` | 1.27× | 0.35× | 0.21× | 0.20× | 0.20× | 2817.1 MiB/s | 566.9 MiB/s |

UU (API limited to 45-byte payloads):

| Operation | Operand | Output | CPython batch/op | Mojo batch/op | Speedup | CPython MiB/s | Mojo MiB/s |
|---|---:|---:|---:|---:|---:|---:|---:|
| `b2a_uu` (16 B payload) | 16 B | 26 B | 179.5 ns | 41.6 ns | 4.31× | 85.0 | 366.5 |
| `b2a_uu` (45 B payload) | 45 B | 62 B | 287.7 ns | 68.5 ns | 4.20× | 149.2 | 626.8 |
| `a2b_uu` (16 B payload) | 26 B | 16 B | 91.1 ns | 86.4 ns | 1.05× | 272.0 | 286.9 |
| `a2b_uu` (45 B payload) | 62 B | 45 B | 138.4 ns | 189.7 ns | 0.73× | 427.3 | 311.6 |
| `b2a_uu` `backtick=True` (45 B) | 45 B | 62 B | 287.7 ns | 72.2 ns | 3.98× | 149.2 | 594.0 |

### Measured scaling slopes (per-byte cost, 256 B→1 MiB endpoints)

| Operation | CPython ns/byte | Mojo ns/byte | Mojo/CPython |
|---|---:|---:|---:|
| `a2b_base64_perm` | 1.140 | 3.717 | 3.26× |
| `a2b_base64_strict` | 1.138 | 3.949 | 3.47× |
| `a2b_hex` / `unhexlify` | 0.338 | 1.682–1.690 | ~5.0× |
| `a2b_qp` / `a2b_qp_header` | 1.629–1.634 | 2.211–2.215 | ~1.35× |
| `b2a_base64` | 0.657 | 2.147 | 3.27× |
| `b2a_hex` / `hexlify` | 0.680–0.681 | 2.147–2.149 | ~3.16× |
| `b2a_hex_sep` | 1.143 | 2.438 | 2.13× |
| `b2a_qp` (all options) | 10.338–10.511 | 10.588–10.652 | ~1.01× |
| `crc32` | 0.195 | 1.781 | 9.13× |
| `crc_hqx` | 2.011 | 2.003 | 1.00× |

These slopes are measured large-input incremental costs; fixed per-call overhead
dominates the 16 B results (see §6). Mojo hex/Base64 encode/decode and CRC-32
place significant per-byte overhead relative to CPython's C loops (scalar list
appends/validation/branching in Mojo vs optimized C in CPython); QP encode and
CRC-HQX are algorithmically branch/bit-heavy in both, yielding near parity.

## 6. Single-call latency vs batch throughput

Batch throughput calls the operation repeatedly inside a native loop; single-call
latency times one call per timer sample. At 16 B, timer and language call
overhead are visible; selected values (batch per-op / single-call median):

| Operation (16 B random) | CPython batch/op | CPython latency | Mojo batch/op | Mojo latency | Batch speedup | Latency speedup |
|---|---:|---:|---:|---:|---:|---:|
| `b2a_hex` | 82.0 ns | 100 ns | 59.5 ns | 70 ns | 1.38× | 1.43× |
| `a2b_base64_perm` | 168.9 ns | 180 ns | 86.2 ns | 91 ns | 1.96× | 1.98× |
| `b2a_qp_text` | 228.4 ns | 240 ns | 118.4 ns | 130 ns | 1.93× | 1.85× |
| `a2b_qp` | 167.8 ns | 180 ns | 56.6 ns | 60 ns | 2.96× | 3.00× |
| `crc32` | 89.2 ns | 110 ns | 12.9 ns | 40 ns | 6.91× | 2.75× |
| `crc_hqx` | 79.0 ns | 100 ns | 16.6 ns | 40 ns | 4.77× | 2.50× |
| `b2a_uu` | 179.5 ns | 190 ns | 41.6 ns | 50 ns | 4.31× | 3.80× |

For larger inputs, batch per-op and single-call latency medians agree closely
(e.g., `b2a_hex` 1 MiB: CPython 713.5 µs vs 714.1 µs latency; Mojo 2.251 ms vs
2.253 ms; `a2b_base64_perm` 1 MiB: CPython 1.196 ms vs 1.205 ms; Mojo 3.897 ms
vs 3.897 ms). Tiny latency numbers show ~10–30 ns timer/floor effects (for
example CRC-32 12.9 ns batch vs 40 ns latency; CRC-HQX 16.6 vs 40 ns), so tiny
latency speedups understate the batch speedup where work is very short. Full
single-call latency distributions are in the JSON/table results.

## 7. Pattern and option effects

Pattern medians across non-random 4 KiB (UU max) workloads were similar overall
(`ascii` 0.50×, `escaping` 0.49×, `nonprintable` 0.49×, `utf8` 0.43×), but
individual operations depend on pattern:

- QP encoding is branch-heavy; CPython's C implementation handles high-byte and
  UTF-8-heavy data much faster than Mojo at 4 KiB (`b2a_qp_text-utf8-4096`:
  CPython 9.77 µs vs Mojo 22.56 µs, 0.43×; ASCII text: 20.81 µs vs 25.09 µs,
  0.83×; escaping: 15.14 µs vs 22.81 µs, 0.66×). At 64 KiB/1 MiB random data
  both implementations converge near 0.95–0.99× because CPython is also slow on
  escape-heavy high bytes.
- QP decoding is ~0.44–0.94× across patterns at 4 KiB (escaping 0.52×), and
  0.74× at 1 MiB; header mode adds a small overhead for both.
- Hex/Base64 results are largely pattern-independent because all byte values
  follow the same path (the all-byte UTF-8/nonprintable patterns are just data).

Option/variant workloads (random 4 KiB or UU 45 B):

| Workload | Options | CPython batch/op | Mojo batch/op | Speedup |
|---|---|---:|---:|---:|
| `b2a_base64_nonl-random-4096` | `newline=False` | 2900.6 ns | 8929.4 ns | 0.32× |
| `b2a_uu_backtick-random-45` | `backtick=True` | 287.7 ns | 72.2 ns | 3.98× |
| `b2a_qp_header_binary_qt-random-4096` | header, binary, quotetabs | 25962.4 ns | 22230.2 ns | 1.17× |
| `crc32_initmax-random-4096` | init `0xFFFFFFFF` | 916.4 ns | 7288.2 ns | 0.13× |
| `crc_hqx_initmax-random-4096` | init `0xFFFF` | 8253.6 ns | 8169.7 ns | 1.01× |

CRC initial values have negligible effect (<1%); Base64 `newline=False` removes
only one byte; QP header+binary+quotetabs is slightly faster in Mojo at 4 KiB
(1.17×) than the other QP encoders.

## 8. Bottleneck findings (measured vs hypotheses)

**Measured:**

- CRC-32's per-call table construction dominated small inputs in the baseline
  (160.8 ns at 16 B vs 12.9 ns after switching to an immutable precomputed
  `StaticTuple`; see [`OPTIMIZATION_REPORT.md`](OPTIMIZATION_REPORT.md)).
- Fixed per-call cost dominates 16 B timings for all codecs (e.g., Mojo
  `b2a_hex` 59.5 ns for 16 B vs ~444 MiB/s bulk = ~2.15 ns/B, implying ~25–35 ns
  fixed overhead; CPython ~82 ns fixed/call-inclusive).
- Mojo per-byte costs are 1.3–9× CPython's for hex, Base64, CRC-32, and ~1.0–1.35×
  for CRC-HQX/QP decode, matching the measured slopes in §5.
- QP encode is the slowest operation in both implementations (~90 MiB/s at
  1 MiB, ~10.5 ns/B), consistent with its branch-heavy escape/wrap state machine.

**Hypotheses (not changed in Phase 5):**

- Mojo's bulk hex/Base64 gaps are plausibly due to per-byte `List.append`
  capacity checks and branch/index overhead in scalar Mojo loops versus CPython's
  optimized C tables/pointers; a future optimization would need loop/tables/
  unrolling measured separately.
- CRC-32 bulk gap (~9×) is in the scalar table loop itself (1.78 ns/B vs
  CPython's 0.195 ns/B); slice-by-N/hardware variants are architectural options
  outside Phase 5's single justified optimization.
- Python-side call/loop overhead explains part of the 16 B Mojo wins; these are
  call-inclusive API latency comparisons, not pure C-routine timing.

## 9. Limitations and interpretation

- **Host noise:** laptop frequency/scheduling variation; 11 of 304
  implementation/workload pairs had >1.5× spread between per-run medians
  (pooled medians reported; unstable workloads listed in
  `optimized_tables.md`).
- **Python overhead:** CPython timings include Python interpreter call/loop and
  timer overhead, especially visible at 16 B; Mojo timings include native
  call/loop and timer overhead. Batch throughput at ≥4 KiB is the most stable
  operation-cost comparison.
- **Speedup direction:** values below 1.0× are reported openly; CPython is
  faster in bulk hex/base64/CRC-32 and many QP cases. Mojo's wins are
  concentrated in UU encode, small fixed-overhead-dominated calls, QP encode
  parity/small variants, CRC-HQX parity, and CRC-32 at 16 B after optimization.
- **UU size range:** UU encode is restricted to ≤45 bytes by API contract; UU
  decode results cover realistic 26 B/62 B lines, not 1 MiB.
- **No memory/RSS measurement** was performed in Phase 5; `MAX_OUTPUT_BYTES` is
  a logical guard, not a process memory ceiling. Allocation counts are not
  instrumented.
- **No profiling instrumentation** (e.g., perf) was used; bottlenecks above are
  inferred from measured scaling slopes, fixed-vs-per-byte decomposition, and
  controlled before/after optimization evidence.
- **Pixi** is unavailable; no Pixi-based validation claimed.
- **Correctness gate:** 152/152 workloads byte-exact before timing; this is a
  benchmark gate, not a replacement for the Phase 3 suite (which was re-run
  after the production change).

## 10. Reproduction

```bash
export MODULAR_HOME="$PWD/.pixi/envs/default/share/max"

# correctness-gated benchmark campaign (5 runs; ~32 s)
.venv/bin/python libraries/binascii/benchmarks/scripts/run_benchmarks.py \
  --runs 5 --output libraries/binascii/benchmarks/results/optimized.json

# regenerate tables and validate structure
.venv/bin/python libraries/binascii/benchmarks/scripts/compare_results.py \
  libraries/binascii/benchmarks/results/optimized.json \
  --output libraries/binascii/benchmarks/results/optimized_tables.md
/usr/bin/python3.12 libraries/binascii/benchmarks/scripts/validate_results.py \
  libraries/binascii/benchmarks/results/optimized.json
```

See [`../benchmarks/README.md`](../benchmarks/README.md) for dataset
regeneration, validation-only smoke, and the baseline/optimization workflow.
