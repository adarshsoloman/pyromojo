# PyroMojo Base64 v0.1.0 — Performance Report (Stage 5)

- **Scope:** native Mojo `libraries/base64` vs CPython 3.12.3 stdlib `base64`
- **Toolchains:** Mojo 1.2.0 (`2016d0cd`), CPython 3.12.3 (`/usr/bin/python3.12`)
- **Baseline:** scalar implementation, 200 workloads, 3 runs, pooled samples
- **Final implementation:** optimized scalar implementation, same 200 workloads,
  3 runs, exact CPython 3.12.3 validation before timing
- **Machine-readable results:** [`../benchmarks/results/`](../benchmarks/results/README.md)
  (`baseline.json`, `optimized.json`, `memory.json`, and `experiment_*.json`)
- **Generated tables:** [`baseline_tables.md`](../benchmarks/results/baseline_tables.md),
  [`optimized_tables.md`](../benchmarks/results/optimized_tables.md)
- **Pixi:** unavailable in the benchmark shell; no Pixi solve/install/lockfile
  validation is claimed.

---

## 1. Executive summary

Stage 5 established a reproducible scalar baseline, validated every benchmark
workload byte-for-byte against CPython 3.12.3 before timing, measured all
supported codec families and options at sizes from 16 B to 8 MiB, and ran
controlled optimization experiments on the measured bottlenecks. **No SIMD
path was added**; all improvements are scalar, independently written, and
preserve every Stage 3/4 compatibility behavior.

Headline results (speedup = CPython median ÷ Mojo median; >1 means Mojo faster):

| Codec family | Workloads | Baseline median speedup | Final median speedup |
|---|---:|---:|---:|
| `base16` | 21 | 0.64× | **1.65×** |
| `base32` | 23 | 1.45× | 1.43× |
| `base32hex` | 21 | 2.31× | 2.29× |
| `base64` | 64 | 0.29× | **0.67×** |
| `multiline` | 20 | 0.82× | **1.30×** |
| `base85` | 21 | 8.01× | 9.28× |
| `ascii85` | 30 | 20.30× | 19.77× |

- Across all 200 workloads, median speedup moved from **1.39× to 1.43×**;
  Mojo was faster on **112 → 132** workloads, and the worst-case speedup
  improved from **0.10× to 0.31×**.
- The largest measured gains came from measured bottlenecks:
  - **Base64 decode** (`b64decode`, `standard_b64decode`, URL-safe, altchars,
    strict): **6.18×** faster on the 1 MiB workload (15.64 ms → 2.53 ms),
    improving relative performance from 0.10× to 0.63× CPython.
  - **Base16 decode**: **3.29×** faster at 1 MiB (26.90 ms → 8.17 ms), now
    1.65× faster than CPython.
  - **`decodebytes`**: **3.63×** faster at 1 MiB (15.89 ms → 4.38 ms) via a
    permissive streaming fast path that handles newlines without falling back
    to the slow state machine.
  - **`encodebytes`**: **1.60×** faster at 1 MiB (3.78 ms → 2.36 ms) and
    **1.64×** at 8 MiB (30.37 ms → 18.55 ms) by removing per-chunk temporary
    allocations and using the arithmetic Base64 encoder.
  - **Standard Base64 encode**: **1.27×** faster at 1 MiB (2.81 ms → 2.22 ms)
    via unrolled 3-byte groups and arithmetic alphabet mapping.
- Base32/Base32hex, Base85 and Ascii85 code was not changed; their measured
  values differ from the baseline only within host measurement variation
  (for example Base85 median 8.01×→9.28× and Ascii85 20.30×→19.77× with
  identical code). Their large speedups remain: Base32/Base32hex encode
  ~6.2×, Base85 encode ~13.7× / decode ~5.5×, Ascii85 encode ~19.8× /
  decode ~41.8× on the 1 MiB random workloads.
- Process-level peak RSS for one full timing-driver run (121,180,966-byte
  dataset plus workload allocations) was **167,028 KiB (~163.1 MiB)** for Mojo
  and **524,788 KiB (~512.5 MiB)** for CPython 3.12.3.
- **Correctness:** every timed workload in the baseline, every experiment
  subset, and the final optimized run passed exact byte-for-byte validation
  against CPython 3.12.3 before timing. After all production changes, the
  golden drift check (4,125 cases), 46 pytest tests, and 24 native Mojo tests
  all passed.

The final implementation is **not uniformly faster than CPython**: CPython's
C `binascii` path remains faster for large Base64 decode/encode, Base16 encode,
and `decodebytes` (0.31×–0.66×). Remaining gaps are documented in §11 and §14;
they are scalar-engine limits, not compatibility changes. Stage 5 is complete
and recommends proceeding to Stage 6 with these measured results.

---

## 2. Hardware and environment

Recorded from `optimized.json` / `baseline.json` (`environment` metadata) and
the live shell:

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 6800H with Radeon Graphics |
| Logical cores | 16 |
| Memory | 14 GiB total (≈14.8 GiB reported by `/proc/meminfo`) |
| OS | Ubuntu 24.04.5 LTS (`Linux-7.0.0-28-generic-x86_64-with-glibc2.39`) |
| Kernel | 7.0.0-28-generic |
| Mojo | Mojo 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` |
| Mojo build | `mojo build` default (`-O3`), no extra flags |
| CPython oracle | Python 3.12.3 at `/usr/bin/python3.12` |
| Test/orchestration Python | `.venv/bin/python` 3.13.14 (pytest 9.2.0, Ruff 0.17.4) |
| Pixi | `pixi: not found` — not used; no lockfile fabricated |
| Dataset | 200 workloads, 121,180,966 bytes (`datasets/workloads.bin`, gitignored) |
| Runs / samples | 3 independent driver runs; per-workload sample counts (see §3) |
| Baseline driver wall time | 223.5 s |
| Optimized driver wall time | 187.1 s |
| Git revision | `1af99d29a2d7ddc7c95c1e3fd3b321b658efe6f8` (branch `main`; dirty Stage 5 working tree, no commits) |

`MODULAR_HOME` was set to `$PWD/.pixi/envs/default/share/max`; the system
`mojo` on `PATH` (Mojo 1.0.0) was never used. The environment verification
steps were:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .pixi/envs/default/bin/mojo --version        # Mojo 1.2.0 (2016d0cd)
/usr/bin/python3.12 --version                  # Python 3.12.3
.venv/bin/python --version                     # Python 3.13.14
.venv/bin/ruff --version                       # ruff 0.17.4
pixi --version                                 # not found
git --no-pager status --short                  # preserved pre-existing changes
```

---

## 3. Benchmark methodology

- **Shared dataset:** `benchmarks/scripts/generate_dataset.py` runs under the
  exact `/usr/bin/python3.12` (3.12.3) oracle and writes
  `benchmarks/datasets/workloads.bin`. It defines deterministic payloads and
  produces all valid decoder inputs using CPython 3.12.3's `base64`. Identical
  inputs are deduplicated in a payload table. Both drivers read the same file;
  the Mojo driver reads it on stdin, the CPython driver takes the path.
- **Self-timing:** both drivers use `perf_counter_ns` around only the codec
  operation loop. Dataset transfer, parsing, process startup, JSON transport,
  and validation I/O are outside timed regions. The timed region accumulates a
  lightweight guard (`length + first + 17*middle + 97*last` byte) to prevent
  dead-code elimination; full output bytes are compared separately in
  `--validate` mode.
- **Workload matrix (200):**
  - 18 core public operations × 6 random-payload sizes
    (`16 B`, `256 B`, `4 KiB`, `64 KiB`, `1 MiB`, `8 MiB`) = 108 workloads.
  - 18 core operations × 4 extra patterns (`zeros`, `repeated`, `sequential`,
    `text`) at 4 KiB = 72 workloads.
  - 20 option/variant workloads at 4 KiB: Base16 casefold; Base32 casefold,
    `map01`, `map01`+casefold; Base32hex casefold; Base64 strict, whitespace,
    altchars encode/decode; Base85 `pad`; Ascii85 `pad`, `wrapcol=76`, Adobe,
    Adobe+wrapcol, foldspaces; Ascii85 decode Adobe, foldspaces, Adobe+foldspaces,
    custom ignorechars, whitespace.
  - Core operations cover `b16encode/decode`, `b32encode/decode`,
    `b32hexencode/decode`, `b64encode/decode`, `standard_b64encode/decode`,
    `urlsafe_b64encode/decode`, `encodebytes/decodebytes`,
    `b85encode/decode`, `a85encode/decode`.
- **Sampling profile** (`scripts/workloads.py`, stored per workload):

  | Raw payload size | Reps per sample | Warm-ups per run | Samples per run | Pooled samples (3 runs) |
  |---|---:|---:|---:|---:|
  | ≤ 16 B | 4096 | 5 | 7 | 21 |
  | ≤ 256 B | 512 | 5 | 7 | 21 |
  | ≤ 4 KiB | 64 | 5 | 7 | 21 |
  | ≤ 64 KiB | 4 | 5 | 7 | 21 |
  | ≤ 1 MiB | 1 | 2 | 5 | 15 |
  | ≤ 8 MiB | 1 | 1 | 3 | 9 |

- **Statistics:** identical formulas in `scripts/run_benchmarks.py`; primary
  statistic is the pooled median. Each JSON entry also records min, max, mean,
  std, CV, quartiles/IQR, and IQR/median. Per-operation latency is
  `median_ns / reps`; speedup is `CPython per-op ÷ Mojo per-op`.
- **Throughput:** `throughput_mib_s` uses raw payload bytes (`raw_bytes`, i.e.
  original data size before encoding), `input_mib_s` uses operand bytes, and
  `output_mib_s` uses result bytes. Expansion ratio is `output_bytes /
  input_bytes`; input/output sizes are recorded per entry.
- **Fairness:** Python executes the actual stdlib `base64` functions with the
  same option arguments under `/usr/bin/python3.12`; Mojo executes the public
  `mojo_base64` functions and constructs options through the public API each
  call, matching normal usage. No `std.base64` native baseline was measured in
  Stage 5 (it is not a compatibility baseline and covers only Base16/Base64).
- **Difference from `struct`/`difflib` conventions:** per-workload `reps`,
  `warmups`, and `samples` are stored in the dataset because codec costs span
  ~2 ns to >100 ms per operation; the orchestrator still pools 3 independent
  driver runs. All raw samples are in the JSON files.

---

## 4. Correctness validation methodology

Before timing, `run_benchmarks.py` builds the Mojo driver with the pinned
compiler, runs both drivers in `--validate` mode on the same dataset, and
compares their binary validation streams **byte-for-byte** (after verifying
magic and workload count). The Python validation stream is produced by the
exact CPython 3.12.3 interpreter using its stdlib `base64`, so it is the
expected output oracle. Any difference, nonzero exit, or malformed stream aborts
the run before timing.

Timing mode additionally requires the Mojo and CPython guard checksums and
output lengths to match for every workload; the baseline and final runs both
reported:

- `baseline.json`: **200/200** workloads, exact byte match.
- `optimized.json`: **200/200** workloads, exact byte match.
- Each `experiment_*.json`: its filtered subset validated byte-exact before
  timing (e.g. 103, 64, 31, 11, 10, or 1 workloads as applicable).

All benchmark workloads are valid inputs; malformed-input *performance* was
not timed and is not mixed into throughput results. Error behavior is covered
by the full differential test suite, which was re-run after every production
change: golden drift check `4125 cases, drift check clean`; **46 pytest** tests
passed; **24 native** Mojo tests passed (`scripts/run_library_tests.py base64` →
`base64: all tests passed`).

---

## 5. Workload descriptions

- **Payloads:** deterministic Lehmer generator (modulus `2^31 - 1`, multiplier
  `48271`) with random seed `(0x9E3779B9 ^ raw_size) & 0x7FFFFFFF`; other
  patterns are fixed byte sequences: zeros (`0x00`), repeated six-byte pattern,
  sequential `0..255` cycles, text-like `"The quick brown fox ...\n"` cycles,
  and spaces (`0x20` cycles, used for Ascii85 foldspaces).
- **Sizes:** 16 B, 256 B, 4 KiB, 64 KiB, 1 MiB, 8 MiB. Tiny/small sizes reveal
  call/options overhead; large sizes measure steady-state throughput; 8 MiB
  is the stress workload (dataset includes 8 MiB operands; memory permits on
  this host).
- **Edge patterns:** 4 KiB pattern workloads exercise zeros (Base85/Ascii85
  zero shorthand `z` in Ascii85, all-zero blocks), repeated/sequential/text
  bytes (alphabet distribution and common compression-shorthand patterns).
- **Options exercised:** Base16 `casefold`; Base32 `casefold`, `map01=b"L"`,
  `map01=b"l"`+casefold; Base32hex `casefold`; Base64 `validate=True`
  (strict), permissive whitespace insertion, `altchars=b"*$"` encode/decode;
  Base85 `pad=True`; Ascii85 `pad`, `wrapcol=76`, `adobe`, `adobe+wrapcol`,
  `foldspaces` (encode and decode on space payloads), Adobe+foldspaces decode,
  custom `ignorechars=b"~"` with inserted `~`, default ignorechars with
  inserted whitespace.

Inputs and options for every workload are in `benchmarks/datasets/README.md`
and the JSON `workloads` entries (`id`, `codec`, `operation`, `pattern`,
`payload_seed`, `options`, `flags`, `raw_bytes`, `input_bytes`,
`output_bytes`, `expansion_ratio`, `reps`, `samples_per_run`).

---

## 6. Raw measurement summaries

Full tables (all 200 workloads, per-run stability, scaling series) are in
[`optimized_tables.md`](../benchmarks/results/optimized_tables.md)
and [`baseline_tables.md`](../benchmarks/results/baseline_tables.md).
Key summaries from the **final optimized** run (pooled medians, raw payload
throughput):

### 6.1 1 MiB random payloads (default options)

| Operation | CPython median | Mojo median | Speedup | Mojo MiB/s | CPython MiB/s | Baseline speedup |
|---|---:|---:|---:|---:|---:|---:|
| `b16encode` | 1.313 ms | 2.004 ms | 0.66× | 498.9 | 771.9 | 0.65× |
| `b16decode` | 13.517 ms | 8.169 ms | **1.65×** | 122.4 | 77.5 | 0.48× |
| `b32encode` | 65.618 ms | 10.304 ms | **6.37×** | 97.0 | 15.4 | 6.30× |
| `b32decode` | 105.250 ms | 77.339 ms | 1.36× | 12.9 | 9.2 | 1.41× |
| `b32hexencode` | 64.698 ms | 10.529 ms | **6.14×** | 95.0 | 15.5 | 6.32× |
| `b32hexdecode` | 103.797 ms | 77.346 ms | 1.34× | 12.9 | 9.4 | 1.38× |
| `b64encode` | 0.706 ms | 2.216 ms | 0.32× | 451.3 | 1446.3 | 0.25× |
| `b64decode` | 1.584 ms | 2.529 ms | 0.63× | 395.4 | 629.6 | 0.10× |
| `standard_b64encode` | 0.698 ms | 2.218 ms | 0.31× | 450.8 | 1446.3 | 0.25× |
| `standard_b64decode` | 1.652 ms | 2.529 ms | 0.65× | 395.4 | 632.7 | 0.10× |
| `urlsafe_b64encode` | 1.334 ms | 2.898 ms | 0.46× | 345.1 | 755.2 | 0.46× |
| `urlsafe_b64decode` | 2.338 ms | 3.216 ms | 0.73× | 311.0 | 440.7 | 0.14× |
| `encodebytes` | 3.335 ms | 2.355 ms | **1.42×** | 424.6 | 305.3 | 0.87× |
| `decodebytes` | 1.741 ms | 4.383 ms | 0.40× | 228.1 | 592.0 | 0.11× |
| `b85encode` | 63.904 ms | 4.676 ms | **13.67×** | 213.9 | 15.3 | 13.04× |
| `b85decode` | 88.023 ms | 16.125 ms | **5.46×** | 62.0 | 11.6 | 5.34× |
| `a85encode` | 64.431 ms | 3.260 ms | **19.77×** | 306.8 | 15.3 | 20.30× |
| `a85decode` | 135.707 ms | 3.244 ms | **41.83×** | 308.2 | 7.3 | 37.98× |

Baseline speedups in the last column were measured on the same workload in
`baseline.json`; unchanged codec values vary with host state (see §15).

### 6.2 8 MiB stress payloads (random, default options)

| Operation | CPython median | Mojo median | Speedup | Baseline speedup |
|---|---:|---:|---:|---:|
| `b16encode` | 17.130 ms | 16.111 ms | 1.06× | 1.08× |
| `b16decode` | 107.751 ms | 65.486 ms | **1.65×** | 0.49× |
| `b32encode` | 517.913 ms | 82.960 ms | **6.24×** | 6.52× |
| `b32decode` | 825.717 ms | 618.327 ms | 1.34× | 1.36× |
| `b32hexencode` | 516.453 ms | 83.201 ms | **6.21×** | 6.45× |
| `b32hexdecode` | 834.038 ms | 616.869 ms | 1.35× | 1.35× |
| `b64encode` | 10.100 ms | 17.745 ms | 0.57× | 0.45× |
| `b64decode` | 14.726 ms | 20.263 ms | 0.73× | 0.11× |
| `standard_b64encode` | 7.932 ms | 17.731 ms | 0.45× | 0.35× |
| `standard_b64decode` | 13.384 ms | 20.232 ms | 0.66× | 0.11× |
| `urlsafe_b64encode` | 11.379 ms | 23.135 ms | 0.49× | 0.46× |
| `urlsafe_b64decode` | 18.547 ms | 25.793 ms | 0.72× | 0.15× |
| `encodebytes` | 37.262 ms | 18.549 ms | **2.01×** | 1.15× |
| `decodebytes` | 16.510 ms | 35.134 ms | 0.47× | 0.13× |
| `b85encode` | 587.035 ms | 37.485 ms | **15.66×** | 14.22× |
| `b85decode` | 777.108 ms | 128.529 ms | **6.05×** | 5.82× |
| `a85encode` | 599.106 ms | 26.124 ms | **22.93×** | 22.58× |
| `a85decode` | 1169.766 ms | 29.229 ms | **40.02×** | 37.71× |

The 8 MiB CPython Base64 encode/decode medians vary noticeably relative to
their 1 MiB scaling (host/frequency effects); Mojo medians are stable, and the
same workloads were used for both drivers. Pooled medians are reported without
cherry-picking; see §15.

### 6.3 Option workload summary (4 KiB)

Selected option results from `optimized.json`:

| Workload | CPython | Mojo | Speedup | Notes |
|---|---:|---:|---:|---|
| `b16-decode-casefold` | 50 µs | 13.0 µs | 3.58× | arithmetic fast path |
| `b32-decode-casefold` | 440 µs | 303 µs | 1.43× | unchanged |
| `b32-decode-map01` | 442 µs | 307 µs | 1.40× | unchanged |
| `b32-decode-map01-casefold` | 437 µs | 307 µs | 1.42× | unchanged |
| `b32hex-decode-casefold` | 440 µs | 301 µs | 1.43× | unchanged |
| `b64-decode-strict` | 6.85 µs | 9.87 µs | 0.70× | fast path applies to valid strict input |
| `b64-decode-altchars` | 9.66 µs | 12.57 µs | 0.77× | altchars fast path |
| `b64-decode-whitespace` | 7.2 µs | 17.8 µs | 0.41× | permissive streaming fast path |
| `b64-encode-altchars` | 5.98 µs | 11.26 µs | 0.53× | altchars path uses table mapping |
| `a85-encode-pad` | 197 µs | 12.8 µs | 15.5× | unchanged |
| `a85-encode-wrap76` | 206 µs | 16.5 µs | 12.4× | unchanged |
| `a85-encode-adobe` | 197 µs | 14.2 µs | 13.9× | unchanged |
| `a85-encode-adobe-wrap76` | 203 µs | 16.8 µs | 12.1× | unchanged |
| `a85-encode-foldspaces` | 43.9 µs | 4.85 µs | 9.2× | space payload, `y` shorthand |
| `a85-decode-adobe` | 504 µs | 12.7 µs | 39.7× | unchanged |
| `a85-decode-foldspaces` | 57.3 µs | 3.95 µs | 14.6× | unchanged |
| `a85-decode-ignorechars` | 517 µs | 13.4 µs | 38.5× | custom ignore mask |
| `b85-encode-pad` | 191 µs | 18.0 µs | 10.7× | unchanged |

(The exact `a85-decode-whitespace`/`b64-decode-whitespace` option results are in
`optimized_tables.md`; the whitespace experiments are recorded in
`experiment_permissive_decode_fast.json` and
`experiment_permissive_decode_whitespace.json`.)

### 6.4 Scaling and payload-pattern observations

- Throughput at 16–256 B includes fixed per-call overheads (list allocation,
  options construction, timer/guard) and is lower than the asymptotic rate;
  by 64 KiB–1 MiB throughput plateaus for most codecs. The complete scaling
  series (six sizes per operation) is rendered in
  `optimized_tables.md` (`Scaling analysis`).
- Pattern workloads at 4 KiB show no unexpected slowdowns versus random for
  changed codecs; the Ascii85 `spaces` payload triggers `y` shorthand and is
  substantially faster than the 5-digit path (foldspaces encode ~4.85 µs vs
  ~12.8 µs typical), matching the format's compression.
- All-zero payloads exercise `z` shorthand in Ascii85 (and zero blocks in
  Base85); no incompatibility or crash was observed in benchmark validation.

---

## 7. Throughput comparisons

- **Mojo throughput (1 MiB random, raw payload):** highest is `b16encode`
  (~499 MiB/s), followed by `b64encode` (~451 MiB/s), `encodebytes`
  (~425 MiB/s), `b64decode` (~395 MiB/s), `urlsafe` encode/decode
  (~345/311 MiB/s), `a85encode`/`a85decode` (~307/308 MiB/s), `b85encode`
  (~214 MiB/s), `decodebytes` (~228 MiB/s), `b16decode` (~122 MiB/s),
  `base32`/`base32hex` encode (~95–97 MiB/s), `b85decode` (~62 MiB/s), and
  `base32`/`base32hex` decode (~12.9 MiB/s).
- **CPython throughput** is fastest on C `binascii` paths: Base64 encode
  ~1,446 MiB/s, Base64 decode ~630 MiB/s, Base16 encode ~772 MiB/s, Base16
  decode ~78 MiB/s; Base32/Base85/Ascii85 are pure-Python in CPython
  (7–16 MiB/s), which is why Mojo is 5–42× faster there.
- **Large-buffer behavior:** 8 MiB results follow the same ordering as 1 MiB
  for all families; no super-linear degradation was observed in Mojo (the
  ratio of 8 MiB to 1 MiB median is ~8× for changed codecs within measurement
  noise). JSON contains `input_mib_s`, `output_mib_s`, and expansion ratios for
  each workload (e.g. Base64 encode expansion `4/3`, Base32 `8/5`, Base16 `2`,
  Base85 `5/4`, Ascii85 ~`5/4`).

---

## 8. Mojo vs CPython comparisons

Using `speedup = CPython median ÷ Mojo median` (>1 = Mojo faster), over all
200 final workloads:

- Mojo faster: **132/200**; CPython faster: **68/200**.
- Median speedup: **1.43×** (baseline 1.39×); minimum **0.31×** (baseline
  0.10×); maximum **41.83×** (baseline 37.98×).
- By family, the final median speedup table is in §1. The distribution is
  bimodal: pure-Python CPython codecs (Base32*, Base85, Ascii85, multiline
  before/after optimization) are much slower than native Mojo, while C
  `binascii`-backed Base64/Base16 operations favor CPython for large buffers
  unless the Mojo path is optimized (Base16 decode and multiline now beat
  CPython; Base64 decode/encode remain 0.31–0.73× at 1/8 MiB).

No cherry-picking was applied: all 200 workload results are in the JSON and
tables; the slowest and fastest rows are visible in `optimized_tables.md`.

---

## 9. Per-codec analysis

### Base16

- Encode: 0.66× at 1 MiB (2.00 ms vs 1.31 ms; ~499 MiB/s), 1.06× at 8 MiB
  (16.1 ms vs 17.1 ms). The simple per-byte nibble loop was not optimized;
  CPython's C `binascii.hexlify` is very fast, and Mojo's table lookup/append
  path is near 2 ns/byte. No regression; future candidate for unrolling or
  arithmetic nibble mapping.
- Decode: baseline 26.90 ms at 1 MiB (two passes over 2 MiB input plus
  `Int8` table lookups); arithmetic single-pass fast path improved to 8.17 ms
  (**3.29×**, 1.65× faster than CPython), and casefold option improved 8.52×
  at 4 KiB (110 µs → 13 µs). Error ordering (`alphabet:` before `length:`) is
  preserved for odd input; even input validates in the same pass.

### Base32 / Base32hex

- Encode: 6.14–6.37× faster at 1 MiB (~95–97 MiB/s), 6.21–6.24× at 8 MiB.
- Decode: 1.34–1.36× faster at 1 MiB (77.3 ms, ~12.9 MiB/s payload) and
  8 MiB (617–618 ms); absolute throughput is the lowest among families because
  CPython is also pure Python and both perform 5-bit per-character work.
  `casefold`/`map01` options are near the default rate (no extra pass).
- Not changed in Stage 5; preservation of translate→casefold→padding ordering
  is covered by all 256 `map01` regression tests and final exact validation.
- Future candidate: bit-level unrolling/table-free arithmetic for decode (and
  possibly encode) could improve the absolute slowest path; requires careful
  error/padding ordering validation.

### Base64 (`b64*`, `standard_*`, `urlsafe_*`)

- Decode (standard, strict, URL-safe, altchars): clean-quad arithmetic fast path
  gives **6.18×** at 1 MiB (15.64 ms → 2.53 ms; 395 MiB/s) and **6.19×** at
  8 MiB (125.5 ms → 20.3 ms); strict 4096 option 6.26× (61.8 µs → 9.9 µs);
  altchars 4.85× (61.0 µs → 12.6 µs); URL-safe 4.88× at 1 MiB (15.68 ms →
  3.22 ms). Whitespace/multiline inputs use the permissive streaming fast path
  (3.54× on both `decodebytes` and the whitespace option). Any unusual
  padding/quirk falls back to the original scalar state machine, preserving
  exact CPython behavior (including `YWJj====` strict acceptance, `YQ===`
  strict rejection, and legacy quirks).
- Encode: unrolled 3-byte groups + arithmetic alphabet mapping improved 1.27×
  at 1 MiB (2.81 ms → 2.22 ms; 451 MiB/s) and at 8 MiB (22.5 ms → 17.7 ms).
  CPython's C `binascii.b2a_base64` remains ~3× faster at 1 MiB (0.32×
  relative). `urlsafe_b64encode` and altchars encode use the table/wire
  mapping path and are not accelerated by the standard arithmetic path
  (altchars 0.53×, URL-safe 0.46× at 1 MiB, similar to baseline).
- Standard/URL-safe decode wrappers share the optimized engine; `standard_*`
  encode/decode mirror `b64*` exactly (0.31–0.65× at 1 MiB; 0.45–0.66× at
  8 MiB).

### Multiline (`encodebytes`, `decodebytes`)

- `encodebytes`: direct chunk append into the final output list plus arithmetic
  Base64 encoder removes per-57-byte temporary `List` allocations; 1 MiB
  3.78 ms → 2.36 ms (**1.60×**, 1.42× vs CPython), 8 MiB 30.37 ms → 18.55 ms
  (**1.64×**, 2.01× vs CPython). Small 16 B also improved 1.44×.
- `decodebytes`: newline-containing input previously fell to the slow state
  machine; permissive streaming fast path skips non-alphabet bytes and handles
  trailing padding completion, improving 1 MiB 15.89 ms → 4.38 ms (**3.63×**,
  0.40× vs CPython), 8 MiB 127.2 ms → 35.1 ms (**3.62×**, 0.47× vs CPython).
  Still slower than CPython's C path; remains a candidate for further scalar
  or SIMD work.

### Base85 (RFC 1924)

- Encode 13.67× at 1 MiB (4.68 ms vs 63.9 ms; ~214 MiB/s), 15.66× at 8 MiB;
  decode 5.46× at 1 MiB (16.1 ms vs 88.0 ms; ~62 MiB/s), 6.05× at 8 MiB.
  `pad=True` option 10.7× at 4 KiB. No changes in Stage 5; measured differences
  from baseline are within host variance. UInt64 accumulation/overflow checks
  unchanged and all validation exact.

### Ascii85 (`a85*`)

- Encode 19.77× at 1 MiB (3.26 ms vs 64.4 ms; ~307 MiB/s), 22.93× at 8 MiB;
  decode 41.83× at 1 MiB (3.24 ms vs 135.7 ms; ~308 MiB/s), 40.02× at 8 MiB.
  Options: Adobe encode ~13.9×, wrap76 ~12.4×, Adobe+wrap ~12.1×, foldspaces
  ~9.2×; Adobe decode ~39.7×, custom ignorechars ~38.5×, foldspaces decode
  ~14.6×; whitespace/ignorechars inputs validated exact. No changes in Stage 5;
  all option semantics preserved.

---

## 10. Memory and allocation observations

**Measured (process-level):** `scripts/measure_memory.py` ran each final timing
driver once in a fresh child process on the full dataset and reported peak RSS
(`getrusage(RUSAGE_CHILDREN)`), stored in `results/memory.json`:

| Implementation | Peak RSS | Approx. |
|---|---:|---:|
| Mojo 1.2.0 | 167,028 KiB | 163.1 MiB |
| CPython 3.12.3 | 524,788 KiB | 512.5 MiB |

These figures include the entire 121,180,966-byte dataset in memory (both
drivers load it), the largest workload operands/results (8 MiB raw and up to
16 MiB Base16-encoded), and driver parsing. They are high-water marks for the
full timing run, not per-workload values, and were not taken for the baseline
binary separately.

**Code-inspection allocation bounds (not measured per allocation):**

- `a85decode` allocates `4 * input_length + 4` capacity as the worst-case
  bound for `z`/`y` expansion; typical output is ~0.8× input, and the returned
  list retains the capacity (Stage 4 hypothesis #1). No change was made because
  streaming/growth strategies risk altering the 1 GiB guard or adding copies;
  Ascii85 decode is already ~40× faster than CPython.
- `a85encode` with wrapping allocates a raw encoded buffer and a second output
  buffer (`2 * encoded_max + 8`), holding both transiently (Stage 4
  hypothesis #2). No change; Ascii85 encode is ~20× faster than CPython.
- `encodebytes` now appends encoded chunks directly into the final output list
  instead of allocating a temporary `b64encode` list per 57-byte chunk (Stage 4
  hypothesis #3), reducing transient allocations and improving time 1.6×;
  exact allocation counts were not instrumented.
- Base64 decode fast paths allocate the same `3 * ceil_div(n, 4)` capacity as
  the scalar path; Base16 decode now allocates only the final output list and
  uses no reverse lookup table (removed unused `B16_DECODE` table from
  `tables.mojo`).
- All allocating APIs still compute sizes with checked arithmetic and enforce
  `MAX_OUTPUT_BYTES` (1 GiB) before allocation; no unsafe pointer operations
  were introduced.

---

## 11. Identified bottlenecks (measured, baseline)

1. **Base64 decode (`b64decode`, wrappers, `decodebytes`):** baseline
   15.64 ms at 1 MiB (63.9 MiB/s, 0.10× CPython) and 125.5 ms at 8 MiB.
   Root cause: per-byte state machine plus bounds-checked `StaticTuple` reverse
   lookup (`B64_DECODE`); a probe showed table-based decode loop ~10.8 ms vs
   arithmetic ~1.8–2.2 ms on the same input. Full output validation confirmed
   fast-path correctness; unusual inputs fall back to the original scalar
   state machine.
2. **Base16 decode:** baseline 26.90 ms at 1 MiB (37.2 MiB/s, 0.48× CPython) —
   two passes over the encoded input and slow `Int8` table lookups. Fixed with
   a single-pass arithmetic nibble decoder for even-length input and
   validation-before-odd-length for odd input.
3. **`decodebytes` / permissive Base64 whitespace:** baseline 15.89 ms at 1 MiB
   (0.11× CPython) because newline-bearing inputs fail the clean-quad path and
   fall back to the scalar state machine. Fixed with a permissive streaming
   scanner that skips non-alphabet bytes and stops at completed padding, with
   fallback for unusual padding cases.
4. **`encodebytes`:** baseline 3.78 ms at 1 MiB (0.87× CPython) with one
   temporary `List` allocation per 57-byte chunk plus a copy loop. Fixed by
   direct append into the final list using the shared Base64 append helper.
5. **Base64 encode:** baseline 2.81 ms at 1 MiB (0.25× CPython) — per-character
   loop, shift/accumulator loop, and 64-entry table lookup per character.
   Improved with unrolled 3-byte groups and arithmetic character mapping
   (1.27×); still ~3× slower than C `binascii` at 1 MiB.
6. **Base32/Base32hex decode absolute throughput:** 77.3 ms at 1 MiB
   (~12.9 MiB/s) is the slowest absolute family despite being 1.34–1.36× faster
   than CPython (CPython is pure Python for Base32). Not optimized in Stage 5;
   candidate for bit-level optimization/SIMD in a future phase.
7. **Base16 encode:** 2.00 ms at 1 MiB (0.66× CPython) — simple nibble loop is
   near its scalar cost; not optimized. Candidate for unrolling/SWAR.
8. **Unchanged Base85/Ascii85 arithmetic:** division/modulo by powers of 85 and
   intermediate buffers were Stage 4 hypotheses but are not bottlenecks
   relative to CPython (already 5–42× faster); no experiments were warranted.

---

## 12. Optimization experiments (controlled, one at a time)

Each experiment changed production Mojo code only; the original scalar
sources were saved outside the repository (`/tmp/b64probe/scalar_src/`) and the
baseline result document was never overwritten. After each change, the full
base64 suite was run (golden drift check, 46 pytest, 24 native tests) and the
affected benchmark subset was re-validated exactly before timing.

| # | Experiment | Affected target | Targeted before → after (Mojo) | Gain | Final full-run effect | Decision |
|---:|---|---|---|---:|---|---|
| 1a | Table-based clean-quad Base64 decode fast path | `b64decode` 1 MiB | 15.641 ms → 12.546 ms | 1.25× | — | Superseded; probe showed table lookup cost |
| 1b | Branchless arithmetic Base64 decode fast path | `b64decode` 1 MiB / 8 MiB | 2.552 ms targeted (15.641 →) / 20.411 ms at 8 MiB | **6.18×** / 6.19× | `b64decode` 2.53 ms; `urlsafe` 3.22 ms; altchars 4.85×; strict 6.26× | **Kept**; exact validation + fallback to scalar for unusual inputs |
| 2 | Unrolled 3-byte Base64 encode groups | `b64encode` 1 MiB | 2.810 ms → 2.676 ms | 1.05× | Combined with #5: 2.22 ms | Kept as shared append helper (needed by #3); modest alone |
| 3 | Direct `encodebytes` chunk append (no temp list per 57 B) | `encodebytes` 1 MiB / 8 MiB | 3.779 ms → 2.930 ms (after #2) / 30.369 → 23.458 ms | **1.29×** vs baseline / 1.35–1.40× vs #2 | 1 MiB 2.355 ms (1.60× vs baseline); 8 MiB 18.549 ms (1.64×) | **Kept**; 46/46 pytest + native exact validation |
| 4 | Single-pass arithmetic Base16 decode | `b16decode` 1 MiB; casefold 4 KiB | 26.903 ms → 8.301 ms; 110.28 µs → 12.95 µs | **3.24×**; 8.52× | 1 MiB 8.169 ms (3.29× vs baseline); 1.65× CPython | **Kept**; preserves alphabet-before-length ordering |
| 5 | Arithmetic Base64 alphabet mapping | `b64encode` 1 MiB / 8 MiB | 2.676 ms → 2.223 ms (vs #2) / 21.36 → 17.85 ms | **1.20×** vs #2 (1.27× vs baseline) | 1 MiB 2.216 ms; 8 MiB 17.745 ms | **Kept**; all 64 digit values covered by golden/native vectors |
| 6 | Permissive streaming Base64 fast path | `decodebytes` 1 MiB / 8 MiB; whitespace 4 KiB | 15.891 → 4.488 ms; 63.0 → 17.8 µs | **3.54×** / 3.54× | `decodebytes` 4.383 ms (3.63× vs baseline); whitespace 0.41× CPython | **Kept**; falls back to scalar on any unusual padding/value state |

Additional experimental evidence:

- A throwaway probe measured `StaticTuple[Int8, 256]` table lookup overhead in
  a decode loop (~12.8 ms per 1.4 MiB operand) versus arithmetic (~1.3–1.8 ms),
  explaining the gain from experiments 1b and 4. The probe used a temporary
  file outside the repository; no external code was copied.
- Experiment 2 alone was only 5% and increased code size; it was retained only
  because the same unrolled helper provides the direct-append structure used
  by experiment 3 (where the combined result is clearly worthwhile). The
  baseline and all intermediate results remain in `results/`.
- No experiment changed documented semantics, error categories, or allocation
  guard behavior; all exact validation gates passed and golden vectors were
  never edited.

---

## 13. Before/after comparisons

Key before/after numbers (pooled medians; baseline → final; source
`baseline.json` vs `optimized.json`):

| Workload (size) | Metric | Baseline Mojo | Final Mojo | Change | Baseline speedup | Final speedup |
|---|---:|---:|---:|---:|---:|---:|
| `b64decode` (1 MiB) | latency | 15.641 ms | 2.529 ms | **6.18×** | 0.10× | 0.63× |
| `b64decode` (8 MiB) | latency | 125.491 ms | 20.263 ms | **6.19×** | 0.11× | 0.73× |
| `urlsafe_b64decode` (1 MiB) | latency | 15.682 ms | 3.216 ms | **4.88×** | 0.14× | 0.73× |
| `b16decode` (1 MiB) | latency | 26.903 ms | 8.169 ms | **3.29×** | 0.48× | 1.65× |
| `b16decode` (8 MiB) | latency | 213.598 ms | 65.486 ms | **3.26×** | 0.49× | 1.65× |
| `decodebytes` (1 MiB) | latency | 15.891 ms | 4.383 ms | **3.63×** | 0.11× | 0.40× |
| `decodebytes` (8 MiB) | latency | 127.155 ms | 35.134 ms | **3.62×** | 0.13× | 0.47× |
| `encodebytes` (1 MiB) | latency | 3.779 ms | 2.355 ms | **1.60×** | 0.87× | 1.42× |
| `encodebytes` (8 MiB) | latency | 30.369 ms | 18.549 ms | **1.64×** | 1.15× | 2.01× |
| `b64encode` (1 MiB) | latency | 2.810 ms | 2.216 ms | **1.27×** | 0.25× | 0.32× |
| `b64encode` (8 MiB) | latency | 22.526 ms | 17.745 ms | **1.27×** | 0.45× | 0.57× |
| Overall (200 workloads) | median speedup | 1.39× | 1.43× | — | min 0.10× | min 0.31× |
| Overall (200 workloads) | Mojo faster | 112/200 | 132/200 | +20 | — | — |

Every changed path also has targeted experiment JSON files with raw samples
and exact validation status; those files are the primary evidence for the
per-experiment gains rather than the noisier full-run medians.

---

## 14. SIMD assessment

**No SIMD path was implemented or benchmarked in Stage 5.** Stage 1/2 live
probes established that Mojo 1.2.0 supports `SIMD[DType.uint8, N]`, elementwise
arithmetic/comparison/select, `iota`, and compile-time-mask `SIMD.shuffle`;
`simd_byte_width()` is 32 on this host (see `TOOLCHAIN_FEASIBILITY.md` §3).
However:

- The scalar fast paths already delivered 3–6× improvements on the measured
  compatibility bottlenecks, with full CPython behavior preserved.
- `SIMD.shuffle` requires compile-time masks and its API changed between Mojo
  1.2 and 1.3 (`IndexList` → `Array`); a version-targeted, independently
  written SIMD codec needs a fresh compatibility/prototype effort.
- CPython's remaining advantages are in C `binascii` paths (Base64 encode/decode
  and Base16 encode at large sizes); a SIMD/SWAR experiment could target these,
  but would require a scalar fallback and a full differential re-validation.
- No SIMD change is justified yet by a measured prototype. It is explicitly a
  future optimization candidate; the scalar implementation remains the
  reference baseline and fallback.

---

## 15. Statistical limitations

- **Host and frequency variation:** the benchmark host is a laptop without
  CPU pinning/turbo control. In the baseline run, 63/200 workloads had per-run
  medians varying by more than 1.5× (concentrated in Base32/Base85/Ascii85
  encode/decode); in the optimized run only 3/200 did. Example baseline
  per-run medians for `b32-encode-random-1MiB` were 65.1/113.7/62.8 ms
  (CPython), while Mojo was 10.29/10.42/10.23 ms. Pooled medians are reported;
  `optimized_tables.md` includes a stability table listing the few remaining
  unstable workloads. Unchanged-code Base85/Ascii85 medians also shifted
  between baseline and final runs (8.01×→9.28× and 20.30×→19.77×), confirming
  that full-run comparisons should not be used to claim gains for untouched
  code; targeted experiment files are used for those claims.
- **8 MiB CPython Base64 variation:** CPython's 8 MiB Base64 encode/decode
  medians varied relative to 1 MiB scaling (e.g. 8 MiB encode 10.1 ms vs 1 MiB
  0.7 ms in one run); both drivers still received identical inputs and sample
  counts. Interpret 8 MiB CPython-vs-Mojo Base64 speedups with this caveat.
- **Statistics choices:** median is the primary statistic; IQR/CV and
  min/max are recorded in JSON, but no formal confidence intervals or
  significance tests were performed. Samples are pooled across three
  independent driver processes; small-size samples use batched repetitions
  (4096/512/64) to reduce timer noise. The guard computation (length plus
  3 bytes) is inside the timed loop for both implementations; it is negligible
  for large payloads and constant across implementations for small ones.
- **Memory:** exact allocation counts and per-workload peak RSS were not
  instrumented; only process-level full-dataset peak RSS is measured.
- **Scope:** malformed-input performance, streaming/file APIs, and `std.base64`
  were not benchmarked. Only valid inputs are timed; correctness covers
  malformed inputs separately.
- **Environment:** measurements are for one machine/toolchain combination
  (Mojo 1.2.0 build `2016d0cd`, CPython 3.12.3, Linux x86-64). Results are not
  claimed to generalize to other CPUs or Mojo versions.

---

## 16. Reproducibility instructions

All commands run from the repository root with the pinned toolchain:

```bash
# 1. Verify toolchain (never use system mojo 1.0.0)
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" .pixi/envs/default/bin/mojo --version
# Mojo 1.2.0 (2016d0cd)
/usr/bin/python3.12 --version            # Python 3.12.3
.venv/bin/python --version               # Python 3.13.14 (orchestration only)
.venv/bin/ruff --version                 # ruff 0.17.4
pixi --version                           # expected: not found

# 2. Reproduce the dataset (CPython 3.12.3 oracle)
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/generate_dataset.py \
  libraries/base64/benchmarks/datasets/workloads.bin

# 3. Full final campaign (validation + 3 timing runs + JSON)
env MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python libraries/base64/benchmarks/scripts/run_benchmarks.py \
  --runs 3 --output libraries/base64/benchmarks/results/optimized.json

# 4. Render tables and validate result structure
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/compare_results.py \
  libraries/base64/benchmarks/results/optimized.json \
  --output libraries/base64/benchmarks/results/optimized_tables.md
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/validate_results.py \
  libraries/base64/benchmarks/results/optimized.json

# 5. Process-level memory (run each in a fresh shell process)
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .pixi/envs/default/bin/mojo build \
  libraries/base64/benchmarks/mojo/benchmark_base64.mojo \
  -I libraries/base64/mojo -o /tmp/benchmark_base64
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/measure_memory.py mojo \
  --binary /tmp/benchmark_base64 \
  --dataset libraries/base64/benchmarks/datasets/workloads.bin
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/measure_memory.py python \
  --oracle /usr/bin/python3.12 \
  --dataset libraries/base64/benchmarks/datasets/workloads.bin

# 6. Final compatibility suite after any code change
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py base64
```

Dataset generation is deterministic; random payload seed rule is recorded in
each result document's `meta.payload_seed_rule` and per-entry `payload_seed`.
`benchmarks/datasets/workloads.bin` is gitignored and regenerated; baseline
and optimized JSON files are committed artifacts and never overwritten by the
orchestrator unless `--output` points at them. Pixi solve/install validation
was not performed because the CLI is unavailable; no lockfile is fabricated.

---

## 17. Final performance assessment

- Stage 5 met its objectives: a reproducible baseline exists; all timed cases
  passed exact CPython 3.12.3 correctness gates; all supported families and
  options have meaningful coverage across sizes and patterns; Mojo and CPython
  use equivalent inputs, sampling, and statistics; bottlenecks are backed by
  measurements; optimization experiments were one-at-a-time, reversible, and
  compatibility-verified; before/after data are preserved separately from the
  baseline; memory is measured at process level; and final tests pass.
- Final scalar implementation is **substantially faster than CPython for
  Base32/Base85/Ascii85 and multiline encode**, **now competitive/faster for
  Base16 decode**, and **improved 3–6× on Base64 decode/multiline decode**
  while remaining behind C `binascii` on large Base64 encode/decode and Base16
  encode. All intentional compatibility behavior and the 1 GiB guard remain
  intact.
- **Recommendation:** `base64` v0.1.0 is ready to proceed to **Stage 6**
  release preparation with these measured results. No Stage 5 optimization
  blocker remains; future performance work (Base32 decode bit-level path,
  Base64 encode larger gains, Base16 encode, possible SIMD/SWAR) is optional
  and should be separately scoped and re-validated against the CPython 3.12.3
  oracle.
- **Unmeasured hypotheses explicitly left open:** per-workload allocation
  counts and the effect of tightening Ascii85 decode capacity / Ascii85 wrapped
  encode buffers; SIMD/SWAR speedups; malformed-input throughput; `std.base64`
  comparison.
