# Optimization report — `mojo_binascii` v0.1.0 (Phase 5)

This report records the bottlenecks investigated in Phase 5, the single
production optimization implemented, before/after evidence, and rejected or
deferred candidates. Performance tables and interpretation are in
[`PERFORMANCE.md`](PERFORMANCE.md); raw results are under
[`../benchmarks/results/`](../benchmarks/results/README.md).

## 1. Summary

| Item | Outcome |
|---|---|
| Production change | **One:** `mojo/mojo_binascii/crc.mojo` CRC-32 lookup table converted from per-call local `List` construction to an immutable `comptime StaticTuple[UInt32, 256]` |
| Public API / semantics | Unchanged (same signatures, return types, CRC polynomial/initial-final convention, incremental behavior, error model) |
| Measured CRC-32 improvement | 16 B: **160.81 → 12.92 ns** per call (**12.4×** Mojo speedup; vs CPython 0.56× → **6.91×**); 256 B: 595.69 → 436.96 ns (1.36×); 4 KiB: 1.032×; 64 KiB/1 MiB: ~1.01× |
| Compatibility regression | Native 35/35, Python smoke 5/5, Phase 3 complete suite (all expected counts), golden drift 0, benchmark validation 152/152 exact — all pass |
| Other production modules | Unchanged |

## 2. Bottleneck investigated: CRC-32 per-call table construction (Phase 4 CR-04)

### 2.1 Evidence from baseline measurements

Baseline campaign (`results/baseline.json`, CRC-32 pre-change) showed:

- `crc32` Mojo batch per-op: 160.81 ns at 16 B, 595.69 ns at 256 B,
  7,520 ns at 4 KiB, 117,791 ns at 64 KiB, 1,886,236 ns at 1 MiB.
- CPython: 89.25 ns, 183.62 ns, 916 ns, 12,629 ns, 204,214 ns.
- Speedup: 0.56× at 16 B, 0.31× at 256 B, 0.123× at 4 KiB, 0.108× at 64 KiB,
  0.107× at 1 MiB.

Linear scaling from 256 B to 4 KiB implied ~1.80 ns/byte of byte-processing cost
with a ~130–160 ns fixed per-call intercept; `crc32(b"")` and a head-to-head
isolated probe (same binary, current vs static-table function) confirmed that
per-call table construction dominated 16–256 B calls:

| Size | Isolated probe current | Isolated probe static table | Speedup |
|---:|---:|---:|---:|
| 16 B | 159.55 ns/op | 13.01 ns/op | 12.27× |
| 256 B | 586.52 ns/op | 438.41 ns/op | 1.34× |
| 4 KiB | 7,447.44 ns/op | 7,275.08 ns/op | 1.02× |
| 64 KiB | 116,772 ns/op | 116,486 ns/op | 1.00× |
| 1 MiB | 1,887,583 ns/op | 1,882,488 ns/op | 1.00× |

Both implementations produced identical CRC values (`verify` checks in the
probe, and later full benchmark validation).

### 2.2 Candidate and safety analysis

- **Candidate:** a Mojo-idiomatic immutable table:
  `comptime CRC32_TABLE: StaticTuple[UInt32, 256] = StaticTuple[UInt32, 256](...)`
  generated algebraically from the reflected polynomial `0xEDB88320` (entry `i`
  is the 8-step reflected reduction of `i`). `crc32` indexes this read-only
  table directly instead of calling `_crc32_table()` to allocate and populate a
  `List[UInt32]` per call.
- **No third-party code copied:** the 256 values are generated from the
  standard mathematical recurrence and verified against CPython 3.12.3 vectors
  and the full Phase 3 suite.
- **Ownership/concurrency:** `comptime` static data is immutable and read-only;
  no mutable global state, cache, synchronization, or lifetime concern is
  introduced. `Span[UInt8, _]` input and `UInt32` return are unchanged.
- **Semantics preserved:** same polynomial, initial XOR with `0xFFFFFFFF`, byte
  update `value = table[(value ^ byte) & 0xFF] ^ (value >> 8)`, final XOR,
  incremental initial-state behavior, and total non-raising signature.
- **Maintainability trade-off:** the table adds ~3.3 KiB of source (64 rows of 4
  constants) with a comment documenting its derivation; it removes the
  per-call allocation/build helper. Compile time is not included in runtime
  measurements; build succeeded cleanly with pinned Mojo 1.2.0.
- **Alternatives considered:**
  - *Local static/global mutable cache*: rejected (global mutable state,
    initialization/concurrency concerns; no need when immutable comptime data
    works).
  - *No-table bitwise CRC-32*: not attempted; expected slower for bulk (8 shift
    steps per byte), and not supported by measurements.
  - *Slice-by-N / hardware CRC instructions*: deferred architectural work;
    would be a larger rewrite beyond Phase 5's measured single optimization and
    requires separate evidence. It is the likely path to close the remaining
    bulk gap vs CPython (~1.78 ns/B Mojo vs ~0.195 ns/B CPython).

### 2.3 Implemented change

`libraries/binascii/mojo/mojo_binascii/crc.mojo`:

- Removed dynamic per-call `_crc32_table()` construction and `crc.mojo`'s
  `List` import.
- Added `from std.utils import StaticTuple` and the immutable
  `CRC32_TABLE` comptime tuple (256 entries, polynomial `0xEDB88320`).
- `crc32` now indexes `CRC32_TABLE[index]`; `crc_hqx` is unchanged.
- `CRC32_MASK` and `CRC_HQX_POLY` remain; no public API changes.

### 2.4 Before/after benchmark evidence (same dataset SHA-256, 5 runs each)

Dataset: 152 workloads, SHA-256
`070c8992e22d891eba347bef265a0077f0aa181341f340fc392df5f9e5a627f0`;
baseline and optimized documents validated structurally and correctness-gated
(152/152 exact in both campaigns). Comparison JSON:
[`../benchmarks/results/optimization_comparison.json`](../benchmarks/results/optimization_comparison.json).

| Workload | CPython batch/op | Mojo before | Mojo after | Mojo improvement | Speedup before | Speedup after | Mojo latency before → after |
|---|---:|---:|---:|---:|---:|---:|---:|
| `crc32-random-16` | 89.25 ns | 160.81 ns | 12.92 ns | **12.44×** | 0.56× | **6.91×** | 180 → 40 ns (4.5×) |
| `crc32-random-256` | 183.62 ns | 595.69 ns | 436.96 ns | 1.36× | 0.31× | 0.42× | 612 → 471 ns |
| `crc32-random-4096` | 916.25 ns | 7,520.39 ns | 7,288.55 ns | 1.032× | 0.123× | 0.126× | 7,534 → 7,274 ns |
| `crc32-random-65536` | 12,628.75 ns | 117,791.5 ns | 116,732.0 ns | 1.009× | 0.108× | 0.108× | 117,571 → 116,109 ns |
| `crc32-random-1048576` | 204,214 ns | 1,886,236 ns | 1,867,120 ns | 1.010× | 0.107× | 0.109× | 1,891,335 → 1,866,488 ns |

Other 4 KiB pattern CRC-32 workloads showed the same ~1.03× improvement; the
`crc32_initmax-random-4096` option workload showed 7,518 → 7,288 ns (1.032×).
Large-input throughput remains ~535 MiB/s for Mojo versus ~4.9 GiB/s for
CPython, so the optimization fixes fixed per-call overhead but does not close
the bulk loop gap.

### 2.5 No unintended effect on other operations

Comparing baseline vs optimized for the 142 non-`crc32` workloads:
after/before Mojo batch per-op ratio median **0.9945**, min 0.902 (one noisy
small Base64 run), max 1.121 (one noisy small QP run), only 2/142 workloads
differed by >10%; these are consistent with laptop run-to-run variation, not a
code-path change. `crc_hqx` is untouched and remained ~1.00–1.05× parity/better.

## 3. Other bottlenecks investigated (no production change)

These are measured observations; changes were deferred because they are
architectural/multi-file work, require broader redesign, or the evidence does
not justify Phase 5 scope changes. All are documented as future candidates.

| Area | Measured behavior | Assessment / decision |
|---|---|---|
| Hex encode (`b2a_hex`/`hexlify`) | Mojo ~2.15 ns/B (~444 MiB/s) vs CPython ~0.68 ns/B (~1.4 GiB/s) at 1 MiB; 0.32× | Per-byte scalar loop with `List.append`/branching; CPython C is 3× faster. No low-risk single change; deferred. |
| Hex decode (`a2b_hex`/`unhexlify`) | Mojo ~1.69 ns/B (~565 MiB/s) vs CPython ~0.34 ns/B (~2.8 GiB/s); 0.20× | Same scalar per-byte/list-append overhead; deferred. |
| Hex with separator | Mojo ~2.44 ns/B vs CPython ~1.14 ns/B; 0.47× at 1 MiB | Grouping arithmetic adds ~14% Mojo vs plain hex; CPython faster; deferred. |
| Base64 encode/decode | Mojo ~2.15 ns/B encode, ~3.72–3.95 ns/B decode vs CPython ~0.66/1.14 ns/B; 0.31/0.29–0.31× at 1 MiB | Scalar 6-bit packing/state machine and list appends; CPython C faster. No speculative rewrite. |
| QP encode | Both ~10.3–10.6 ns/B (~90 MiB/s) at 1 MiB; 0.97–0.99×; 4 KiB UTF-8/text patterns 0.43–0.83× | Both branch-heavy; parity at large random/escape-heavy inputs; no clear algorithmic defect in Mojo; deferred. |
| QP decode | Mojo ~2.21 ns/B vs CPython ~1.63 ns/B; 0.44–0.74× | Lenient decoder branches; scalar overhead modest (~1.35× slope); deferred. |
| CRC-32 bulk loop | After static table: Mojo ~1.78 ns/B (~535 MiB/s) vs CPython ~0.195 ns/B (~4.9 GiB/s); 0.11× at 1 MiB | Static table removes fixed cost; remaining gap is the scalar table loop. Slice-by-4/8 or hardware CRC is a real future option but outside Phase 5 single-optimization scope. |
| CRC-HQX | Mojo ~2.003 ns/B vs CPython ~2.011 ns/B; 1.00× at 1 MiB | Already parity; bitwise algorithm is naturally branch/bit heavy. A table variant is not justified by measurements. |
| Small-input call/allocation overhead | Mojo faster at 16 B for all core ops after optimization (e.g., UU encode 4.31×, Base64 encode 2.63×, CRC-32 6.91×) | Mostly fixed per-call cost differences vs Python call overhead; not an algorithmic optimization target. CPython's C operations remain faster in bulk. |
| UU decode | 26 B line 1.05×; 62 B line 0.73× (Mojo 189.7 ns vs CPython 138.4 ns) | Bit-accumulation loop and trailing validation; limited 45-byte payload scope; no change. |

## 4. Compatibility and regression verification after the production change

All executed after the `crc.mojo` change:

| Check | Result |
|---|---|
| `.venv/bin/python libraries/binascii/tests/run_tests.py` | exit 0 — **35/35 native**, **5/5 smoke** |
| `.venv/bin/python libraries/binascii/tests/python/run_phase3.py` | exit 0 — golden 6,920; drift 5/5; curated differential 6,920; single-byte 5,888; two-byte 1,507,328; three-byte partition 62,192; randomized 4,800; metamorphic 960; adversarial 1,242 + 10 framing; **0 mismatches** |
| `.venv/bin/python libraries/binascii/tests/python/generate_golden.py --check` | exit 0 — no golden drift (5/5 files) |
| Benchmark validation (`run_benchmarks.py` correctness gate, both campaigns) | 152/152 workloads exact byte match vs CPython 3.12.3; timing guard checksums and output lengths equal |
| `validate_results.py` on baseline/optimized | exit 0 structurally valid |

The full 16.7M three-byte input space remains **not** exhausted (2,704-input
deterministic partition only); this qualification is preserved from Phase 3.
No API, error, ownership, or resource-guard behavior changed.

## 5. Complexity and maintenance trade-offs

- **Cost:** ~3.3 KiB of static table constants in `crc.mojo`; deterministic and
  self-documenting derivation comment. Compile-time cost was not measured but
  the benchmark build remained quick and succeeded with pinned Mojo 1.2.0.
- **Benefit:** eliminates a 256-entry heap allocation + loop on every `crc32`
  call; 12.4× faster on 16 B calls and 1.0×–1.36× from 256 B up; no global
  mutable state; no concurrency/lifetime concerns.
- **Risk:** table values must match polynomial; mitigated by generated values
  from the documented recurrence plus native vectors, Phase 3 CRC tests,
  metamorphic incremental tests, and exact benchmark validation.
- **Not retained:** no speculative loop unrolling, SIMD, cache, API, or
  cross-module changes were introduced.
