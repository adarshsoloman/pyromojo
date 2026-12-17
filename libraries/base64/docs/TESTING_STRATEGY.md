# Testing strategy — `base64` v0.1.0 (Stages 3–5 implemented)

This document records the testing design and the Stage 2/3 implementation.
Stage 3 completed the full CPython 3.12.3 differential campaign; Stage 4 code
review and Stage 5 benchmarking are complete (Stage 5 added benchmark
validation and re-ran the full suite after each scalar optimization). The
approach follows `struct`/`difflib` conventions: exact CPython 3.12.3 oracle,
deterministic vectors, native Mojo tests, seeded randomized differential tests,
and validation before timing.

The repository test driver `.venv/bin/python` is Python 3.13.14; it only
orchestrates. The behavioral oracle must be `/usr/bin/python3.12` exactly
3.12.3; any other interpreter/version is rejected.

## 1. Testing layers (implemented)

1. **Native Mojo tests** (`tests/mojo/`) — compile/run directly against
   `mojo_base64`; 7 executables / 24 tests passing.
2. **Golden vectors** (`tests/vectors/`) — 4,125 deterministic cases generated
   by exact `/usr/bin/python3.12`; `--check` drift-clean.
3. **CPython differential harness** (`tests/python_compat/`) — pytest drives a
   private framed Mojo CLI and independent Python oracle; no cross-import.
4. **Seeded randomized differential testing** — deterministic generators with
   recorded seeds; 10,000 valid + 10,000 malformed per family (120,000 total).
5. **Boundary/large/adversarial/property tests** — boundary length matrix,
   256 KiB payloads, round-trip/metamorphic properties, extreme options,
   malformed CLI frames, repeated malformed inputs, regressions.
6. **Benchmark correctness gate** — implemented in Stage 5: every benchmark
   workload is validated byte-for-byte against CPython 3.12.3 before timing
   (`benchmarks/README.md`, `docs/PERFORMANCE_REPORT.md`).

## 2. Native Mojo test matrix (implemented)

Test support: `tests/mojo/test_support.mojo` provides `ascii_bytes`,
`bytes_from_hex`, `sequence_bytes`, `hex_of` (raises), `assert_hex`,
`assert_hex_string`, and `assert_ascii`.

Implemented executables/tests (24 total):
- `test_base16.mojo` (3), `test_base32.mojo` (5), `test_base64.mojo` (4),
  `test_base85.mojo` (4), `test_multiline.mojo` (2), `test_options.mojo` (4),
  `test_safety.mojo` (2).

Coverage areas: Base16 all bytes/errors/casefold; Base32/Base32hex vectors,
lengths/padding/casefold/map01 ordering and `map01=b"="` regression; Base64
vectors/strict/permissive/quirks/altchars/URL-safe; Base85/Ascii85 options,
shorthand/overflow/sentinel errors; multiline lengths/boundaries; options
default/copy/builders; size arithmetic, `MAX_OUTPUT_BYTES` guard, range checks
without giant allocation.

Stage 3 extended `test_safety.mojo` with `MAX_OUTPUT_BYTES` boundary, INT64_MAX
arithmetic paths, negative inputs, invalid `ceil_div` denominators, and
negative allocation guard; extended `test_base32.mojo` with the map01
translate-before-padding regression.

## 3. Golden vector corpus (implemented)

- Generator: `tests/vectors/generate_vectors.py` → `golden_cases.json`.
- Generated and drift-checked under exact `/usr/bin/python3.12` through
  `support.oracle.run_reference`; schema version 1; reference metadata and seed
  `20261240` recorded.
- **4,125 cases** (3,502 expected successes, 623 expected rejections) covering
  every public function and meaningful option combination:

| Category | Count |
|---|---:|
| `base16` | 602 |
| `base32` | 328 |
| `base32hex` | 158 |
| `base64` | 404 |
| `base64_altchars` | 184 |
| `base64_validate` | 181 |
| `urlsafe` | 83 |
| `multiline` | 285 |
| `base85` | 1,011 |
| `ascii85` | 667 |
| `observed_quirks` | 34 |
| `boundaries` | 50 |
| `errors` | 138 |

Coverage includes all 256 single-byte values for Base16 encode/decode and
Base85 encode/decode, all-byte payloads, short/boundary lengths, Base64
strict/permissive short-string matrix and observed quirks, Base32 padding/map01
ordering, Base85 overflow/final-group cases, Ascii85 full option matrix
(foldspaces/pad/adobe/wrapcol negative nonzero), z/y shorthand placement,
Adobe framing, ignorechars variants, and payloads up to 4,096 bytes.

Drift check command:
`/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py --check`
→ `golden vectors: 4125 cases, drift check clean`.

## 4. Differential harness (implemented, hardened in Stage 3)

Implemented under `tests/python_compat/`:
- `cli/base64_cli.mojo`: private framed batch CLI over all public functions and
  options (opcodes 1–18; flags validate/casefold/pad/foldspaces/adobe/
  ignorechars/altchars/map01; int64 wrapcol; MAX_FRAME_BYTES = 64 MiB).
- `support/serialization.py`: `Case`, framing encode/parse, category and
  normalized error-detail classification, `compare_case`.
- `support/reference_runner.py`: executed by exact `/usr/bin/python3.12`; calls
  actual CPython `base64` (never imports Mojo).
- `support/oracle.py`: validates exact interpreter path/version 3.12.3; rejects
  wrapper `validate=True` cases that CPython wrappers cannot express.
- `support/mojo_runner.py`: resolves pinned Mojo 1.2.0 and builds/runs CLI.
- `support/generators.py`: deterministic golden corpus builders.
- `support/random_cases.py`: seeded valid/malformed generators for six families,
  boundary cases, fixed seeds, reproducible labels/seed/index.
- `support/campaign.py`: chunked differential runner (2,000-case chunks) with
  bounded failure list and `assert_campaign_ok`.
- `support/reproduce.py`: single-case reproduction utility (`--family/--mode/
  --seed/--index` or `--case-json`), smoke-tested.

Comparison rules:
- exact output bytes for all successes;
- exact success/failure agreement;
- error category equality **and** normalized condition detail equality
  (e.g. `padding:leading`, `padding:discontinuous`, `padding:excess`,
  `alphabet:b85_bad_char:<position>`, `overflow:b85_hunk:<offset>`), so
  validation ordering is not hidden by broad category-only normalization;
- raw Python exception class/message is not required to equal Mojo message
  text.

Pytest files (46 tests total):
- Existing/hardened: `test_environment.py` (3), `test_golden_vectors.py` (3),
  `test_harness.py` (3), `test_error_contract.py` (2),
  `test_differential.py` (2).
- Randomized per family (2 each = 12): `test_randomized_base16.py`,
  `test_randomized_base32.py`, `test_randomized_base64.py`,
  `test_randomized_multiline.py`, `test_randomized_base85.py`,
  `test_randomized_ascii85.py`.
- Boundaries/large: `test_boundaries.py` (2).
- Properties: `test_roundtrip.py` (6), `test_metamorphic.py` (6).
- Adversarial/regression: `test_adversarial.py` (5),
  `test_regressions.py` (2).
- `test_differential.py` runs the full golden corpus as representative cases
  plus a seeded round-trip smoke batch.

## 5. Randomized testing (implemented)

Fixed seeds in `support/random_cases.py`:

| Family | Valid seed | Malformed seed |
|---|---:|---:|
| Base16 | 20261241 | 20261251 |
| Base32/Base32hex | 20261242 | 20261252 |
| Base64/wrappers | 20261243 | 20261253 |
| Multiline | 20261246 | 20261254 |
| Base85 | 20261244 | 20261255 |
| Ascii85 | 20261245 | 20261256 |

Execution results:
- 10,000 valid cases per family × 6 = **60,000 valid cases** (all accepted by
  CPython oracle and matched natively).
- 10,000 malformed/mutated cases per family × 6 = **60,000 malformed cases**
  (14,799 accepted under permissive rules, 45,201 rejected; all matched).
- Total **120,000 randomized cases**, 0 mismatches after the Base32 fix.
- Boundary campaign: 608 cases over 38 boundary lengths × 16 operations, all
  successful.
- Large payloads: 256 KiB cases (16 valid + 6 malformed) matched.
- Repeated malformed: 150 unique × 10 = 1,500 cases deterministic and matched.

Failure reproduction records seed/category/index/full case description; see
`support/reproduce.py`.

## 6. Edge-case, metamorphic, and adversarial matrix

- Empty input and single-byte inputs across all 18 operations (162 cases).
- Extreme options: `wrapcol` from `-2^63` to `2^63-1`, altchars invalid
  lengths/overlap, map01 invalid lengths/single bytes, ignorechars empty/all
  256 bytes (518 cases).
- Invalid alphabet/padding at first/middle/last positions, malformed final
  groups, shorthand placement, Adobe framing errors, overflow (181 cases).
- Base85/Ascii85 special cases: zero/space shorthand equivalence, `z`/`y`
  placement, final-group sentinel, overflow boundaries, ignorechars.
- Round-trip properties: 300 deterministic payloads per family test, all option
  sets, padding zero-extension, uppercase/alphabet/line-width invariants.
- Metamorphic properties: 150 payloads per test; Base64 alphabet conversion,
  Base32 casefold/map01 equivalence, Base85 block/padding math, multiline chunk
  equivalence, canonical re-encoding stability.
- Malformed CLI frames: 10 raw protocol scenarios verified to exit 0, write no
  stderr, and emit structured error frames without crashing.
- Native size-guard arithmetic tested without allocating 1 GiB.

## 7. Security and robustness tests

- **Out-of-bounds:** loop bounds derived from validated lengths; range helper
  tested; empty/short/adversarial inputs produce controlled errors, never
  process aborts.
- **Integer overflow:** Base85/Ascii85 `UInt64` accumulation plus explicit
  `> 0xFFFFFFFF` check; checked output-size arithmetic verified at boundary and
  INT64_MAX paths.
- **Allocation/DoS:** 1 GiB guard tested via arithmetic/paths; no giant
  allocation attempted; CLI rejects frames > 64 MiB before body allocation.
- **Malformed input:** extensive mutation campaign; no silent acceptance beyond
  CPython permissive semantics; error category/detail matches oracle.
- **No partial mutation:** public APIs return no partial output on error;
  private helper behavior documented and not exposed.
- **Ownership:** `A85DecodeOptions` mask value semantics; no span fields;
  outputs independent.

## 8. Integration and commands (executed)

Base64 is registered in `scripts/run_all_tests.py` (`MOJO_SUITES` and
exact-oracle vector drift check) and `scripts/run_library_tests.py`
(`VECTOR_COMMANDS`, exact-oracle helper, usage listing); `libraries/base64/
pixi.toml` and root `test-base64` task exist, with no fabricated lockfile.

Executed Stage 3 validation commands:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo --version            # Mojo 1.2.0 (2016d0cd)

/usr/bin/python3.12 -c "import sys; print('.'.join(map(str, sys.version_info[:3])))"
# 3.12.3

/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py
/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py --check
# wrote 4125 cases; drift check clean

env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python -m pytest -q libraries/base64/tests/python_compat
# 46 passed

env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py base64
# golden clean; pytest passed; 24/24 native tests passed; base64: all tests passed

.venv/bin/ruff check libraries shared scripts
.venv/bin/ruff format --check libraries shared scripts
git --no-pager diff --check
```

Pixi could not be executed (`pixi: not found`); manifest solve/tasks remain
unvalidated. Full differential evidence is in `DIFFERENTIAL_TEST_REPORT.md`;
sign-off status is in `COMPATIBILITY_SIGNOFF.md`.

## 9. Stage 4 review test updates

Review fixed an incorrect native expectation for Adobe `<~~>` (CPython returns
empty) and added direct assertions for the documented wrapper `validate`
extension in `test_base64.mojo` and `test_error_contract.py`, plus uppercase
hex-helper and Adobe `<~>` edge coverage. Test counts remain **46 pytest** and
**24 native**; golden vectors (4,125) are unchanged. Details:
`CODE_REVIEW_REPORT.md` and `CODE_REVIEW_CHECKLIST.md`.

## 10. Stage 5 benchmark validation and regression re-runs

Stage 5 added `benchmarks/` tests/tooling distinct from the compatibility
suite:

- `scripts/generate_dataset.py` (exact CPython 3.12.3) builds a deterministic
  200-workload binary dataset (`datasets/workloads.bin`, gitignored; format in
  `datasets/README.md`).
- `run_benchmarks.py` builds the Mojo driver with pinned Mojo 1.2.0, runs both
  drivers in `--validate` mode, and compares their binary validation streams
  **byte-for-byte** against CPython 3.12.3 output before timing. Both baseline
  and final runs validated **200/200** workloads exactly; each filtered
  experiment subset was also validated exactly before timing.
- Timing drivers are self-contained (`perf_counter_ns`), share identical
  datasets/options/reps, and require guard checksums and output lengths to
  agree; results are structurally checked by `validate_results.py`.
- After every production optimization (Base64 decode fast path, Base64 encode
  unroll/arithmetic mapping, `encodebytes` direct append, Base16 arithmetic
  decode, permissive Base64 streaming fast path), the full suite
  `scripts/run_library_tests.py base64` was re-run: golden drift
  `4125 cases, drift check clean`, **46 pytest**, **24 native** tests, all
  passing. Final benchmark validation remains exact on all 200 workloads.
- Results: `benchmarks/results/baseline.json` (scalar baseline, 200 workloads),
  `optimized.json` (final implementation, 200 workloads), `memory.json`
  (fresh-process peak RSS: Mojo 167,028 KiB; CPython 524,788 KiB), and
  per-experiment files. Analysis: `docs/PERFORMANCE_REPORT.md`;
  checklist: `docs/PERFORMANCE_CHECKLIST.md`.
