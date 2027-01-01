<div align="center">

# 🔥 PyroMojo

**Native Mojo ports of widely used Python libraries.**<br>
Verified against the originals. Benchmarked honestly.

<br>

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg?style=flat-square)](LICENSE)
[![Mojo](https://img.shields.io/badge/Mojo-1.2.0-ff5a1f.svg?style=flat-square)](https://www.modular.com/mojo)
[![Python](https://img.shields.io/badge/Python-%E2%89%A53.11-3776ab.svg?style=flat-square)](https://www.python.org)
[![Tests](https://github.com/adarshsoloman/pyromojo/actions/workflows/tests.yml/badge.svg)](https://github.com/adarshsoloman/pyromojo/actions/workflows/tests.yml)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%99%A5-ea4aaa.svg?style=flat-square)](https://github.com/sponsors/adarshsoloman)

<sub>15 published source tags &nbsp;·&nbsp; 16 implemented &nbsp;·&nbsp; 15,708 golden cases &nbsp;·&nbsp; 723 native test functions + 922 pytest cases &nbsp;·&nbsp; every number below is measured, not claimed</sub>

</div>

<br>

## Sponsors

PyroMojo is built and benchmarked by one maintainer. Sponsors fund compute for benchmarking and CI, AI tooling credits, and time for the profiling and optimization work. **Five slots are open.** See [FUNDING.md](FUNDING.md) for the current funding scope and readiness.

<div align="center">
<table>
  <tr>
    <td align="center" width="20%"><br><a href="https://github.com/sponsors/adarshsoloman"><b>Your logo</b></a><br><sub>Slot 1</sub><br><br></td>
    <td align="center" width="20%"><br><a href="https://github.com/sponsors/adarshsoloman"><b>Your logo</b></a><br><sub>Slot 2</sub><br><br></td>
    <td align="center" width="20%"><br><a href="https://github.com/sponsors/adarshsoloman"><b>Your logo</b></a><br><sub>Slot 3</sub><br><br></td>
    <td align="center" width="20%"><br><a href="https://github.com/sponsors/adarshsoloman"><b>Your logo</b></a><br><sub>Slot 4</sub><br><br></td>
    <td align="center" width="20%"><br><a href="https://github.com/sponsors/adarshsoloman"><b>Your logo</b></a><br><sub>Slot 5</sub><br><br></td>
  </tr>
</table>

<sub>Funding · AI credits · cloud compute &nbsp;→&nbsp; <a href="https://github.com/sponsors/adarshsoloman">github.com/sponsors/adarshsoloman</a></sub>
</div>

<br>

## Why PyroMojo

For every library, PyroMojo answers three questions:

1. Can its public behaviour be reproduced natively in Mojo?
2. Can that be verified rigorously against the Python reference?
3. What is the measured performance, stated honestly?

A Mojo port is **not assumed to be faster** than an optimized native implementation. Results are published with reproducible evidence, including the cases where the reference wins.

<br>

## Libraries

| | Library | Version | Status | What it is | Verification |
|:-:|---|:-:|---|---|---|
| 01 | [MessagePack](libraries/msgpack/) | `v0.1.0` | Source tag | Binary serialization codec | 162 vectors · 79 native + 129 pytest cases |
| 02 | [Levenshtein](libraries/levenshtein/) | `v0.1.0` | Source tag | String distance and similarity | 434 vectors · 40 native + 25 pytest cases |
| 03 | [Bitarray](libraries/bitarray/) | `v0.1.0` | Source tag + GitHub Release | Packed-bit arrays | 266 vectors · 74 native + 391 pytest cases |
| 04 | [Audioop](libraries/audioop/) | `v0.1.0` | Source tag + GitHub Release | CPython 3.12 `audioop`, 26/26 operations | 1,277 vectors · 105 native + 136 pytest cases |
| 05 | [Resampy](libraries/resampy/) | `v0.1.0` target | Technically complete — licensing blocked | Native 1-D Float64 audio resampling | 29 vectors · 144 native + 90 pytest cases · 275/275 benchmark gates |
| 06 | [Heapq](libraries/heapq/) | `v0.1.0` | Source tag | Native Int64 min-heap operations | 18 native + 4 pytest cases |
| 07 | [Bisect](libraries/bisect/) | `v0.1.0` | Source tag + GitHub Release | Generic binary search and sorted-list insertion | 12 native + 4 pytest cases |
| 08 | [Statistics](libraries/statistics/) | `v0.1.0` | Source tag + GitHub Release | Native univariate descriptive statistics | 12 native + 4 pytest cases |
| 09 | [Fractions](libraries/fractions/) | `v0.1.0` | Source tag + GitHub Release | Exact arbitrary-precision rational arithmetic | 9 native tests · 815 differential comparisons · 161 benchmark workloads |
| 10 | [Difflib](libraries/difflib/) | `v0.1.0` | Source tag + GitHub Release | Native `SequenceMatcher`, close matching, and unified/context diffs | 19 native tests · 9 pytest tests · 43 golden vectors · 620 seeded differential cases · 81 benchmark workloads |
| 11 | [Struct](libraries/struct/) | `v0.1.0` | Source tag + GitHub Release | Native binary packing/unpacking (`struct` standard-mode subset + typed API) | 213 golden vectors · 4,000 seeded differential cases · 28 native + 36 pytest cases · 137 benchmark workloads |
| 12 | [Base64](libraries/base64/) | `v0.1.0` | Source tag + GitHub Release | Native Base16, Base32/Base32hex, Base64, multiline, Base85, and Ascii85 byte codecs | 4,125 golden vectors · 24 native + 46 pytest cases · 200 benchmark workloads |
| 13 | [CSV](libraries/csv/) | `v0.1.0` | Source tag + GitHub Release | Native CSV parsing/writing (`Dialect`, `ReaderOptions`, `parse_csv`, `write_csv`, built-in dialects) | 874 golden cases · 4,654 differential requests · 24 native + 23 pytest cases · 50 benchmark workloads |
| 14 | [Regex](libraries/re/) | `v0.1.0` | Source tag + GitHub Release | Native regular-expression engine (`compile`, `search`, `match_prefix`, `fullmatch`, `findall`, `finditer`, `split`, `sub`, `subn`, `escape`, `Pattern`, `Match`) | 1,306 golden cases · 392 differential + 19,232 Unicode matrix · 44 native + 16 pytest cases · 185 benchmark workloads |
| 15 | [binascii](libraries/binascii/) | `v0.1.0` | Source tag + GitHub Release | Native CPython 3.12.3 `binascii` byte codecs and checksums (UU, Base64, quoted-printable, hex, CRC-32, CRC-HQX) | 6,920 golden cases · 35 native + 5 pytest cases · 152 benchmark workloads |
| 16 | [hashlib](libraries/hashlib/) | `v0.1.0` | Source tag + GitHub Release | Native CPython 3.12.3 `hashlib` digests and XOFs (MD5, SHA-1, SHA-2, SHA-3, SHAKE, BLAKE2; 16 algorithms) | 59 official vectors · 5,190 differential cases · 44 native + 4 pytest cases · 584 benchmark workloads |

<sub>01–04, Heapq (06), Bisect (07), Statistics (08), Fractions (09), Difflib (10), Struct (11), Base64 (12), CSV (13), Regex (14), binascii (15), and hashlib (16) have published `v0.1.0` source tags; Bitarray, Audioop, Bisect, Statistics, Fractions, Difflib, Struct, Base64, CSV, Regex, binascii, and hashlib also have GitHub Releases. Heapq has no separate GitHub Release page or package artifacts. Resampy (05) is technically complete and benchmarked, but its public release is blocked pending written clearance to redistribute the production coefficient table; see [release readiness](libraries/resampy/RELEASE_READINESS.md).</sub>

### Resampy (05) — technically complete, not released

**Resampy has not been publicly released. Its production coefficient resource is not included in the repository.**

- Native Mojo implementation of whole-buffer, one-dimensional Float64 resampling with integer sampling-rate inputs and a validated, externally supplied `kaiser_fast` filter path.
- CLI opcode `0x2A`, upstream numerical parity verification, and completed benchmarks (275/275 exact gates).
- Production coefficient redistribution licensing remains unresolved. Do not distribute the upstream `kaiser_fast` table.

Documents: [library README](libraries/resampy/README.md) · [release readiness](libraries/resampy/RELEASE_READINESS.md) · [release handoff](libraries/resampy/RELEASE_HANDOFF.md).

<br>

## Honest benchmarks

Three-way comparisons on identical inputs: a **pure-Python** implementation (same semantics, no native extension), the **optimized native reference** (the upstream C / C++ extension), and **native Mojo**. A timing counts only after an exact-equality correctness gate — the port's output must match the reference exactly (bytes, and state where applicable) — so no speedup is ever claimed for a result that disagrees.

| Library | vs pure Python | vs optimized reference (C / C++ / Numba) |
|---|---|---|
| Audioop | ~40× faster | ~0.26× (C typically 2–20× faster; `getsample` ~2.7× faster in Mojo) |
| Bitarray | ~2–205× faster | matches or beats at 64-bit sizes; trails ~2–75× at 1 Mibit |
| Levenshtein | up to ~45× faster than the untrimmed baseline (ratio) | slower, ~2–9× on distance |
| MessagePack | n/a | up to ~4× faster on small-map encode; binary encode 7.4× slower |
| Difflib | 4–48× faster on low-distinct matcher/ratio/close workloads; 0.02–0.47× on high-distinct inputs (linear index) | n/a (reference is pure Python) |
| Resampy (not released) | n/a (upstream is Numba-only) | ~0.13–0.25× vs upstream warm Numba; CLI 15–33× (1:1 ~4,300×) process/framing overhead |

Heapq (06) is benchmarked separately against CPython 3.12's standard-library `heapq` (which may use its C accelerator), not as a three-way pure-Python/native-reference comparison. In its recorded single-host run, Mojo was faster in 356 of 360 native/Python workload cells. See the [Heapq report](libraries/heapq/benchmarks/results/report.md) and [raw data](libraries/heapq/benchmarks/results/raw_results.json); these results are not universal performance claims.

Struct (11) is benchmarked against CPython 3.12.3's standard-library `struct` (built-in implementation) over 137 validated workloads, not as a three-way comparison. Mojo was faster on 90 workloads and CPython on 47: scalar/typed binary APIs were substantially faster, while module-level `pack`/`unpack`, several numeric `unpack` paths, bulk byte copies, and 4096-byte string fields were slower. See the [Struct report](libraries/struct/benchmarks/PERFORMANCE_REPORT.md); results are workload-scoped and not universal speedup claims.

Base64 (12) is benchmarked against CPython 3.12.3's standard-library `base64` (C `binascii` for Base64/Base16; pure-Python for Base32/Base85/Ascii85) over 200 validated workloads. Mojo was faster on 132 of 200 workloads with a 1.43× median speedup: Base85/Ascii85 were substantially faster, Base16 decode and multiline encode were faster, while CPython's C paths remained faster on large Base64 encode/decode and Base16 encode (0.31×–0.66×). See the [Base64 performance report](libraries/base64/docs/PERFORMANCE_REPORT.md); these results are workload-scoped and not universal speedup claims.

CSV (13) is benchmarked against CPython 3.12.3's standard-library `csv` (C `_csv` accelerator) over 50 validated workloads (23 parse, 27 write) with a 129,076,169-byte exact-match validation stream. After an evidence-based writer optimization, parsing median speedup was 0.80× (Mojo faster on 6/23; 0.41× on long-field profiles up to 2.10× at 1M mixed rows) and writing median speedup was 1.03× (Mojo faster on 15/27). At 1M rows, measured peak RSS was ~2.8× lower for Mojo parsing and ~1.7× lower for writing. See the [CSV benchmark results](libraries/csv/docs/BENCHMARK_RESULTS.md); these results are workload-scoped and not universal speedup claims.

Regex (14) is benchmarked against CPython 3.12.3's standard-library `re` over 185 validated workloads (12 categories, 100–1,000,000 code-point inputs) with a 14,079,561-byte exact-match validation stream. Compilation favored Mojo in 31 of 34 workloads (6.21×–20.11×), while overall execution favored Mojo in 37, CPython in 148, and 0 were similar; `escape` was 8.2×–10.5× faster in Mojo and long `(a+)\1` backreference scaling reached 108.7× at 100k input, while decode/VM/dispatch workloads mostly favored CPython's C engine. A VM scratch-buffer optimization reduced the 3-run Mojo campaign wall time from 20.13–20.62 s to 12.28–12.79 s (74 workloads >1.05× faster, 44 <0.95× slower, worst 0.80×). See the [Regex performance report](libraries/re/docs/PERFORMANCE.md); these results are single-host, workload-scoped, and not universal speedup claims.

binascii (15) is benchmarked against CPython 3.12.3's standard-library `binascii` (C implementation) over 152 validated workloads spanning all 12 approved functions/aliases, five operand sizes (16 B–1 MiB; UU payloads capped at 45 B per call), and five deterministic data patterns. Family medians (CPython/Mojo): hex 0.33×, base64 0.31×, UU 3.20×, quoted-printable 0.78×, checksum 1.00×. CPython's C paths remained faster in bulk for hex, Base64, CRC-32 at ≥256 B, and most QP workloads, while Mojo was faster for UU encoding (3.2–4.3×), most 16-byte small-input workloads, CRC-HQX at ≥4 KiB (~1.00× parity), and large QP encoding near parity (0.95–0.99×). A Phase 5 optimization replaced per-call CRC-32 table construction with an immutable `comptime StaticTuple` table, improving 16 B batch latency from 160.81 ns to 12.92 ns (12.44× Mojo; vs CPython 0.56× → 6.91×). See the [binascii performance report](libraries/binascii/docs/PERFORMANCE.md); these results are single-host, workload-scoped, and not universal speedup claims.

hashlib (16) is benchmarked against CPython 3.12.3's standard-library `hashlib` (OpenSSL-backed `_hashlib` for MD5/SHA-1/SHA-2/SHA-3/SHAKE and built-in `_blake2` for BLAKE2) over 584 validated workloads covering all 16 algorithms, input sizes 0 B–16 MiB, incremental chunk sizes 1 B–64 KiB, SHAKE output lengths 0 B–1 MiB, five BLAKE2 configurations, construction, copy, and repeated hashing (three runs per implementation). CPython's OpenSSL-backed implementation was faster for all 16 algorithms at 1 MiB one-shot hashing (median CPython/Mojo latency ratio 0.04×, range 0.02×–0.17×), while Mojo was faster for empty hash construction (2.52×–6.70×), `copy()` (30 ns vs 156–185 ns), small-input MD5/SHA-1/SHA-224/SHA-256 cases at 0 B and 16 B, and 1-byte incremental updates for 14/16 algorithms. No production optimization was applied. See the [hashlib performance report](libraries/hashlib/docs/PHASE_5_REPORT.md); these results are single-host, workload-scoped, and not universal speedup claims.

Neither side is universally faster, and Mojo is **not assumed to be faster** than an optimized native implementation. Where it trails, the gaps have identified causes (per-call allocation, byte-serial loops, scalar arithmetic) and are the subject of the next phase: **profile first, then optimize.**

Timings measure steady-state execution after warmup, over repeated samples reported as medians. Cold compilation and per-request process/CLI overhead are measured and reported separately, never folded into kernel numbers. Workloads are deterministic, each report records its environment and toolchain versions, and raw data is retained so results can be reproduced.

<sub>Full tables and methodology: [Audioop](libraries/audioop/benchmarks/reports/BENCHMARK_REPORT.md) · [Bitarray](libraries/bitarray/benchmarks/README.md) · [Levenshtein](docs/benchmarks/releases/levenshtein-v0.1.md) · [MessagePack](docs/benchmarks/releases/msgpack-v0.1.md) · [Resampy](libraries/resampy/benchmarks/reports/BENCHMARK_REPORT.md) · [Heapq](libraries/heapq/benchmarks/README.md) · [Difflib](libraries/difflib/benchmarks/PERFORMANCE_REPORT.md) · [Struct](libraries/struct/benchmarks/PERFORMANCE_REPORT.md) · [Base64](libraries/base64/docs/PERFORMANCE_REPORT.md) · [CSV](libraries/csv/docs/BENCHMARK_RESULTS.md) · [Regex](libraries/re/benchmarks/results/optimized_tables.md) · [binascii](libraries/binascii/benchmarks/results/optimized_tables.md) · [hashlib](libraries/hashlib/docs/PHASE_5_REPORT.md)</sub>

<br>

## Method

Every port follows the same pipeline, so a result in one library means the same thing in the next. Correctness comes before performance: a port must match its reference before any timing is trusted.

```
reference audit → toolchain probes → native port → golden vectors
      → native + Python compatibility tests → benchmarks → tagged release
```

- **Pinned references.** `msgpack==1.2.4` · `rapidfuzz==3.14.6` · `bitarray==3.12.3` · CPython 3.12.3 · `resampy==0.4.3`. All compatibility is verified against these pinned implementations; upstream source is never vendored.
- **Golden vectors.** Deterministic, schema-validated, drift-checked on every run; both implementations must satisfy the same expected outputs.
- **Cross-language tests.** Output and error behaviour are compared against the reference: bad input must fail predictably, never silently.
- **Documented deviations.** Every intentional difference from the reference is listed with its rationale, not left implicit.
- **Reproducible benchmarks.** Steady-state timing after warmup, repeated samples, environment and toolchain metadata captured, cold compile reported separately; raw data retained.

<details>
<summary><b>Reference licenses and attribution</b></summary>

<br>

| Port | Pinned reference | Reference license |
|---|---|---|
| MessagePack | `msgpack` | Apache-2.0 |
| Levenshtein | [`rapidfuzz`](https://github.com/rapidfuzz/RapidFuzz) | MIT |
| Bitarray | [`bitarray`](https://github.com/ilanschnell/bitarray) | PSF-2.0 |
| Audioop | CPython 3.12 `audioop` | PSF-2.0 |
| Heapq | CPython 3.12.3 standard-library `heapq` | PSF-2.0; behavioral reference only |
| Bisect | CPython 3.12.3 standard-library `bisect` | PSF-2.0; behavioral reference only |
| Statistics | CPython 3.12.3 standard-library `statistics` | PSF-2.0; behavioral reference only |
| Difflib | CPython 3.12.3 standard-library `difflib` | PSF-2.0; behavioral reference only |
| Struct | CPython 3.12.3 standard-library `struct` | PSF-2.0; behavioral reference only |
| Base64 | CPython 3.12.3 standard-library `base64` | PSF-2.0; behavioral reference only |
| CSV | CPython 3.12.3 standard-library `csv` | PSF-2.0; behavioral reference only |
| Regex | CPython 3.12.3 standard-library `re` | PSF-2.0; behavioral reference only; generated Unicode 15.0.0 tables under Unicode License |
| binascii | CPython 3.12.3 standard-library `binascii` | PSF-2.0; behavioral reference only |
| hashlib | CPython 3.12.3 standard-library `hashlib` | PSF-2.0; behavioral reference only |
| Resampy | `resampy==0.4.3` | ISC; production coefficient-table redistribution unresolved |

The GPL-licensed `Levenshtein` wrapper package is used only for black-box observation and never enters the code, tests, or dependencies. Resampy ships only a synthetic coefficient resource; the production table is not redistributed. Third-party notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

</details>

<br>

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11+. Run from the repository root.

```bash
uv sync --extra dev
.venv/bin/pytest -q

# full pipeline: lint, vector drift check, pytest, native Mojo suites,
# and the isolated library workspaces (Pixi is required)
.venv/bin/python scripts/run_all_tests.py
```

## Pixi workspaces

Install Pixi using the [official installer](https://pixi.sh/latest/):

```bash
curl -fsSL https://pixi.sh/install.sh | sh
export PATH="$HOME/.pixi/bin:$PATH"
```

From the repository root, install the shared development environment and check the pinned compiler:

```bash
pixi install
pixi run mojo-version
pixi run --manifest-path pixi.toml test-heapq
```

Each library is an independent Pixi workspace with its own `pixi.toml`; the other ten libraries have committed `pixi.lock` files. Struct's, Base64's, CSV's, Regex's, binascii's, and hashlib's lockfiles are not committed because the Pixi CLI was unavailable in their development environments; see their READMEs ([Struct](libraries/struct/README.md), [Base64](libraries/base64/README.md), [CSV](libraries/csv/README.md), [Regex](libraries/re/README.md), [binascii](libraries/binascii/README.md), [hashlib](libraries/hashlib/README.md)) for the documented limitation. Install and test Heapq, for example:

```bash
pixi install --manifest-path libraries/heapq/pixi.toml
pixi run --manifest-path libraries/heapq/pixi.toml test
pixi run --manifest-path libraries/heapq/pixi.toml build-cli
```

The same manifest-path form addresses the other library projects. The root task `test-heapq` delegates to Heapq’s project task. Pixi’s stable manifest does not provide root membership for separately locked nested workspaces; the root task graph explicitly addresses all sixteen library projects, including Fractions' isolated Decimo workspace and Difflib's, Struct's, Base64's, CSV's, Regex's, binascii's, and hashlib's exact-CPython-3.12.3 differential workspaces. Pixi’s documented multi-package build flow requires the `pixi-build` preview feature; PyroMojo does not enable it or create Conda/`.mojopkg` release artifacts. Mojo is pinned to `1.2.0` from the official Modular channel; the lockfile records the selected packages for Linux x86-64, Linux ARM64, and macOS ARM64. Only Linux x86-64 has been installed and executed in this checkout.

Audioop’s test task retains its existing isolated CPython 3.12 reference-environment requirement; see [its setup instructions](libraries/audioop/README.md) before running that project’s tests.

The existing `uv` setup and `pyproject.toml` remain available and unchanged.

<br>

## Roadmap

| Phase | Goal | Status |
|---|---|---|
| 1 | Repository foundation | ✅ Complete |
| 2 | MessagePack, the first complete port | ✅ Complete |
| 3 | First five verified ports | ✅ Complete |
| 4 | Expand toward 20 libraries | ⬜ Planned |
| 5 | Performance analysis and upstream contributions | ⬜ Planned |

<sub>Four of the first five ports have `v0.1.0` source tags (MessagePack, Levenshtein, Bitarray, Audioop); Bitarray and Audioop also have GitHub Releases. Resampy is implemented, numerically verified, and benchmarked, but its release is blocked on production coefficient licensing. The 20-library milestone (Phase 4) remains a future objective.</sub>

Details and exit criteria: [docs/roadmap.md](docs/roadmap.md).

<br>

<details>
<summary><b>Repository structure</b></summary>

<br>

```text
pyromojo/
├── libraries/
│   ├── msgpack/  levenshtein/  bitarray/  audioop/    # source-tagged, v0.1.0
│   ├── heapq/                                          # v0.1.0 source tag; no GitHub Release page
│   ├── bisect/  statistics/  fractions/  difflib/      # v0.1.0 source releases
│   ├── struct/                                         # v0.1.0 source release
│   ├── base64/                                         # v0.1.0 source release
│   ├── csv/                                            # v0.1.0 source release
│   ├── re/                                             # v0.1.0 source release
│   ├── binascii/                                       # v0.1.0 source release
│   ├── hashlib/                                        # v0.1.0 source release
│   └── resampy/                                        # v0.1.0 target; licensing blocked
│       └── (port-specific) mojo/ · python_reference/ · tests/ · benchmarks/ · docs/
├── shared/
│   ├── benchmark_utils/      # timing harness, statistics, environment capture
│   ├── test_vectors/         # versioned schema + deterministic generators
│   └── validation/           # output and vector-integrity validators
├── scripts/                  # run_all_tests · check_compatibility · run_all_benchmarks
├── docs/                     # architecture · roadmap · benchmark releases
└── CONTRIBUTING.md · LICENSE · THIRD_PARTY_NOTICES.md
```

A library may depend on `shared/`, never on another library. See [docs/architecture.md](docs/architecture.md).

</details>

<details>
<summary><b>Contributing</b></summary>

<br>

- Open or claim an issue first. For a new port, state the target library, the pinned reference version, and the intended compatibility surface.
- Work inside a single library directory. `shared/` changes need a second real consumer.
- Keep `main` green, match the installed Mojo toolchain's syntax, and pass `ruff` (100-character lines).
- A change is complete only when Mojo unit tests, Python compatibility tests, and golden vectors cover it.

Full guide: [CONTRIBUTING.md](CONTRIBUTING.md).

</details>

<br>

<div align="center">

**Apache-2.0** &nbsp;·&nbsp; Built by [Adarsh](https://github.com/adarshsoloman) &nbsp;·&nbsp; [Sponsor this work](https://github.com/sponsors/adarshsoloman)

</div>
