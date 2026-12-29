# Phase 3 completion report — PyroMojo `binascii` v0.1.0

## 1. Executive summary

Phase 3 — CPython Differential Testing & Compatibility Validation — is complete.
A reusable differential harness was built under `libraries/binascii/tests/python/`
using the existing private Mojo CLI and an independent CPython 3.12.3 oracle
(`oracle_cli.py`) enforcing the exact oracle interpreter version. The suite
compares exact bytes, exact unsigned integers, success/failure, mapped error
categories, and the tracked Base64 data count.

Executed results against CPython 3.12.3 with pinned `Mojo 1.2.0 (2016d0cd)`:

| Suite | Result |
|---|---|
| Golden corpus (stored expectations) | 6,920 / 6,920 |
| Golden drift check | 5 / 5 files match |
| Curated live differential | 6,920 / 6,920 |
| Exhaustive single-byte (256 × 23 configs) | 5,888 / 5,888 |
| Exhaustive ordered two-byte (65,536 × 23 configs) | 1,507,328 / 1,507,328 |
| Three-byte deterministic partition (2,704 × 23 configs) | 62,192 / 62,192 |
| Randomized differential (4 seeds × 1,200) | 4,800 / 4,800 |
| Metamorphic properties | 960 / 960 assertions |
| Adversarial cases + private-CLI framing checks | 1,242 / 1,242 cases; 10 / 10 framing checks |
| **In-scope mismatches** | **0** |

No in-scope compatibility defects were found and **no production Mojo files
were modified**. The v0.1.0 scope is unchanged. Coverage limitations (notably
the full three-byte space was not exhausted) and typed API deviations are
documented explicitly below and in
[`PHASE_3_COMPATIBILITY_REPORT.md`](PHASE_3_COMPATIBILITY_REPORT.md).

## 2. Environment verification

| Component | Verified value |
|---|---|
| OS / shell | Linux; `/bin/sh` (Project environment) |
| Mojo executable | `.pixi/envs/default/bin/mojo` |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` — CPython **3.12.3** |
| Python driver | `.venv/bin/python` — 3.13.14 (orchestration only) |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Pixi CLI | unavailable (`pixi: not found`); no Pixi validation claimed |

Git before Phase 3: branch `main`, HEAD
`40635a6385ee0037c621735548005916b601400b`, working tree only
`?? libraries/binascii/`. All Phase 1 and Phase 2 artifacts were preserved.

## 3. Golden corpus design

Location: `libraries/binascii/tests/python/golden/`. Five deterministic JSON
files, generated exclusively from the CPython 3.12.3 oracle by
`generate_golden.py`:

| File | Cases | Highlights |
|---|---:|---|
| `hex.json` | 684 | all 256 byte encodes, all 256 single-char odd cases, valid/mixed/upper decode, separator matrix for lengths 0–7 and 13 `bytes_per_sep` values, C-int overflow, aliases, invalid digits |
| `base64.json` | 1,140 | lengths 0–10/30–33/255/256/1000 both newline flags, named/padding matrix 9×5×2 modes, 256-byte permissive and strict injection maps, multi-position injections, all 64 pad-bit chars |
| `quoted_printable.json` | 3,566 | all 8 option combinations × all 256 single bytes, 47 named data cases × all 8 options, all 256 dot-next bytes in text/binary, 52 named decode cases × 2 header modes, `=` runs 0–10 |
| `uu.json` | 910 | encode lengths 0–47 both backtick flags, all-byte chunks, >45 errors, all 256 first-byte decode maps, 256 data-byte maps, 256 trailing-byte maps, unusual length indicators |
| `checksum.json` | 620 | CRC-32 and CRC-HQX reference patterns × 6 initial values each, plus all 256 single bytes each |

Each file records `schema_version`, `category`, oracle identity/version,
`case_count`, and case records with stable IDs, operation, flags, i64 options,
input hex, and expected result (output hex/value or mapped error category plus
CPython error text). Case order is sorted by ID. Canonical serialization is
`json.dumps(..., sort_keys=True, ensure_ascii=True, indent=2)` with a trailing
newline. `generate_golden.py --check` regenerates each file and compares
byte-for-byte; it also detects missing/extra golden files. Drift check result:
5/5 files match.

## 4. Differential architecture

- `tests/python/oracle_cli.py` — standalone stdlib-only CPython 3.12.3 oracle.
  Enforces `sys.implementation.name == "cpython"` and
  `sys.version_info[:3] == (3, 12, 3)`; exits 2 otherwise. Implements the same
  length-prefixed binary framing as the existing private Mojo CLI
  (`tests/python/cli/binascii_cli.mojo`): 22-byte request header
  (`op, flags, i64 option1, i64 option2, data_len`) + raw data; response frames
  carry status `0` (ok) or `1` (error) + payload. Binary data is never routed
  through text or lossy Unicode.
- `tests/python/phase3_support.py` — shared helpers: request encoding, oracle
  and Mojo batch execution, canonical JSON, SHA-256, exact response comparison
  (`compare_pair`), CPython error-to-category mapping, Base64 data-count detail
  check, stored-golden checking, and comparison batching.
- `tests/python/generate_golden.py` — deterministic golden generator with
  `--write` and `--check` drift modes.
- `tests/python/run_phase3.py` — builds the private Mojo CLI once (via existing
  `smoke_support.build_cli`), runs all suites, validates every workload before
  accepting results, writes machine-readable reports, and exits non-zero on any
  mismatch or property/framing failure.
- Error comparison is category-level per the approved matrix: success/failure
  must agree, success outputs must be byte-identical or integer-identical,
  mapped categories must agree (`alphabet`, `padding`, `length`, `overflow`),
  the tracked Base64 `(N)` count must agree, and unmapped CPython exceptions are
  treated as failures rather than silently passing.
- Failure records include suite/config, case ID, operation, flags, options,
  input hex, and oracle/Mojo outputs or errors. Randomized failures would also
  record seed/index/hash and a minimized case via the greedy byte-removal
  minimizer. No failures occurred, so the minimizer was not triggered.

## 5. Exhaustive testing coverage

All operation/option configurations shared by exhaustive suites (23):

`b2a_hex`, `hexlify`, `a2b_hex`, `unhexlify`, `b2a_base64` × newline (2),
`a2b_base64` × strict (2), `b2a_uu` × backtick (2), `a2b_uu`, `b2a_qp` × 8
option combinations, `a2b_qp` × header (2), `crc32`, `crc_hqx`.

- **Single-byte exhaustive:** every byte 0x00–0xFF × 23 configurations =
  5,888 comparisons; all passed.
- **Two-byte exhaustive:** every ordered pair `(b0, b1)` (65,536) × 23
  configurations = 1,507,328 comparisons; all passed. This covers all 256
  two-character hex inputs, all two-byte Base64 inputs in both modes, all
  two-byte UU inputs, all two-byte QP decode inputs in both header modes, all
  8 two-byte QP encode option maps, all two-byte CRC inputs, and both encode
  newline/backtick flags.
- **Three-byte partition (NOT full exhaustive):** 2,704 unique triples
  consisting of single-axis slices `(x,0,0)/(0,x,0)/(0,0,x)`, diagonal `(x,x,x)`
  for `x=0..255`, and all 1,728 triples over
  `{0x00,0x09,0x0a,0x0d,0x20,0x2e,0x3d,0x41,0x5f,0x7f,0x80,0xff}`. Across 23
  configurations: 62,192 comparisons; all passed.
- **Cost of full three-byte exhaustive:** measured representative 65,536-case
  batches took roughly 0.35–0.44 s per configuration (Mojo + oracle). The full
  space is 16,777,216 inputs per configuration (256 batches, roughly 100 s per
  configuration and ~39 minutes for 23 configurations) with large framing
  memory. It was therefore not executed and is explicitly reported as sampled
  partition coverage, not exhaustive coverage.

## 6. Randomized testing

Fixed seeds: `20261229`, `20261230`, `20261231`, `20270101`. Each seed generated
1,200 cases (4,800 total), with every operation/option configuration represented
in every seed and the remainder randomized. Payload distributions: uniform
random bytes, repeated bytes, zero-heavy, high-byte-heavy, alternating,
structured ASCII, codec alphabet-heavy, and UU-range bytes. Lengths ranged from
0 to 4,096 with emphasis on boundary lengths (including 0–10, 31–33, 44–47,
63–65, 73–80, 127–128, 255–257).

Random options included `newline`, `strict_mode`, `backtick`, `header`, all 8 QP
combinations, C-int boundary/overflow `bytes_per_sep` values with random
separator bytes, and random 32-bit/16-bit CRC initial values. Each case is
recorded in the deterministic manifest
[`reports/randomized_manifest.json`](../tests/python/reports/randomized_manifest.json)
with seed, index, ID, operation, input length, input SHA-256, flags, and options.
Result: 4,800 / 4,800 passed; zero mismatches; no minimization required.

## 7. Metamorphic testing

960 assertions passed across families:

- **Hex:** encode/decode round trips (including separator-stripped round trips)
  and output length `2n` over 12 datasets including empty, single bytes, all
  256 bytes, repeated and 1,024-byte deterministic data.
- **Base64:** permissive/strict decode of `newline=False` output, permissive
  decode of `newline=True` output, output length `4*ceil(n/3)` (+1 newline).
- **UU:** encode/decode round trips for every input length 0–45 in both
  `backtick` modes, plus output length `4*ceil(n/3)+2`.
- **Quoted-printable:** binary mode (`istext=False`) round trips for all 8
  option combinations are asserted unconditionally lossless; text mode round
  trips are asserted lossless where CPython 3.12.3's own round trip is lossless,
  and otherwise asserted to match CPython's normalized round-trip output (mixed
  newline styles can normalize).
- **CRC-32 / CRC-HQX:** incremental concatenation equality over split points
  {0, len/4, len/2, len-1, len} and 5 initial values per dataset; empty-input
  identity; CRC-HQX 16-bit range; repeated-call determinism.

## 8. Adversarial testing

1,242 adversarial cases compared live against the oracle, all passed:

- **Long runs (1,127 cases):** repetitions of `=`, `\r`, `\n`, `.`, space, NUL,
  and 0xFF at lengths 0, 1, 2, 10, 100, 1,000, and 10,000 through all 23
  configurations.
- **Large inputs (92 cases):** 100,000-byte patterns (zeros, 0xFF, deterministic
  pattern, mixed ASCII/newline) through all 23 configurations.
- **Targeted (23 cases):** base64 padding runs, QP `=` runs and dot runs, UU
  CR-heavy lines, long odd/invalid hex, `bytes_per_sep` `INT_MIN`/`INT_MAX`/
  overflow, NUL/high separator bytes, UU 45/46, CRC max initial values, QP
  wrapping with spaces/high bytes.
- **Private-CLI framing (10 checks, all passed):** truncated header, truncated
  body, frame length > 64 MiB limit, `0xFFFFFFFF` length, empty body; recovery
  after unknown opcode, trailing request bytes, separator out of range, and
  `crc32`/`crc_hqx` initial out of range (each followed by a valid request in
  the same process). All produced deterministic error frames with exit code 0,
  no crash/panic, and byte-identical reruns.
- **Determinism:** a 100-case adversarial sample rerun produced byte-identical
  responses.

## 9. Per-API test results

| API family | Golden | Single-byte | Two-byte | Three-byte partition | Other live suites |
|---|---:|---:|---:|---:|---|
| Hex (`a2b_hex`, `b2a_hex`, `hexlify`, `unhexlify`) | 684 | 1,024 | 262,144 | 10,816 | differential 684, randomized, metamorphic, adversarial |
| Base64 (`a2b_base64`, `b2a_base64`) | 1,140 | 1,024 | 262,144 | 10,816 | differential 1,140, randomized, metamorphic, adversarial |
| UU (`a2b_uu`, `b2a_uu`) | 910 | 768 | 196,608 | 8,112 | differential 910, randomized, metamorphic, adversarial |
| Quoted-printable (`a2b_qp`, `b2a_qp`) | 3,566 | 2,560 | 655,360 | 27,040 | differential 3,566, randomized, metamorphic, adversarial |
| Checksums (`crc32`, `crc_hqx`) | 620 | 512 | 131,072 | 5,408 | differential 620, randomized, metamorphic, adversarial |
| **Totals** | **6,920** | **5,888** | **1,507,328** | **62,192** | live differential 6,920 |

All families passed with zero mismatches. Reference vectors and incremental
semantics are covered in golden and metamorphic suites; error categories and
ordering are covered in golden, differential, exhaustive, randomized, and
adversarial suites.

## 10. Mismatch inventory

**Zero mismatches** across all suites:

| Suite | Mismatches |
|---|---:|
| Golden corpus | 0 |
| Golden drift | 0 |
| Curated live differential | 0 |
| Single-byte exhaustive | 0 |
| Two-byte exhaustive | 0 |
| Three-byte partition | 0 |
| Randomized | 0 |
| Metamorphic assertions | 0 |
| Adversarial cases | 0 |
| Adversarial framing checks | 0 |

During implementation-time development checks, no production mismatch was
found either.

## 11. Root causes

No in-scope mismatch was found, so no root-cause investigation of a production
defect was required. Phase 2's deliberate reproduction of CPython 3.12.3 quirks
(including Base64 permissive/strict ordering, UU length/trailing/empty quirks,
QP lenient decode and wrapping style, hex separator grouping, and checksum
initial-state conventions) held under exhaustive and randomized comparison.

## 12. Fixes and regression tests

No production fix was justified or made. Phase 3 added durable regression
coverage instead: the deterministic golden corpus, live differential harness,
exhaustive byte suites, randomized manifest suite, metamorphic properties, and
adversarial/framing checks. The existing native regression tests and Python
smoke tests were preserved and re-run unchanged.

## 13. Compatibility differences

Intentional typed deviations remain as documented in
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md):

- Inputs are `Span[UInt8, _]`; outputs are owned `List[UInt8]`; checksums are
  `UInt32`/`UInt16`. No Python `str`/buffer protocol/non-contiguous views.
- `b2a_hex` separator is `Optional[UInt8]`; no Latin-1 `str` separator quirk.
- No Python arbitrary-int masking/bool/float coercion for CRC initial states.
- Deterministic Mojo `Error` categories instead of Python `Error`/`Incomplete`
  classes; `Error`/`Incomplete` are not exported as classes. `Incomplete` had no
  raise path in CPython 3.12.3 across all tested inputs, and no artificial raise
  path is invented.
- `MAX_OUTPUT_BYTES` (1 GiB logical guard) is Mojo-specific.
- Historical HQX APIs are absent (also absent in CPython 3.12.3).

Within the typed scope, no accepted/rejected behavior or output difference was
found. Detailed per-API evidence is in
[`PHASE_3_COMPATIBILITY_REPORT.md`](PHASE_3_COMPATIBILITY_REPORT.md).

## 14. Resource-limit results

- `MAX_UU_BYTES = 45`: boundary cases at 45 (success), 46 and 100 (mapped
  `length:` error) matched CPython and remained deterministic.
- `bytes_per_sep` C-int boundaries: `-2147483648` and `2147483647` accepted and
  matched; `+2147483648` and `-2147483649` mapped to `overflow:` matching
  CPython `OverflowError`, including when no separator is supplied.
- Private-CLI frame guard rejected lengths above 64 MiB before allocation, with
  deterministic error frames and no crash.
- `MAX_OUTPUT_BYTES = 1,073,741,824` logical guard was **not** triggered
  end-to-end through the CLI (would require >64 MiB frames / near-1 GiB output);
  checked size arithmetic and allocation-guard helpers remain covered by native
  `tests/mojo/test_safety.mojo`, which passes. No fixed process-RSS ceiling is
  claimed.
- Adversarial 100,000-byte inputs and 10,000-length runs completed deterministically
  within the system environment without memory or time traps.

## 15. Unicode/binary correctness findings

- `mojo_binascii` is byte-oriented and has no Unicode tables; no Unicode matrix
  or table generator applies (consistent with `TESTING_STRATEGY.md` §9).
- All bytes 0x00–0xFF, embedded NULs, invalid UTF-8 sequences, and high bytes
  were processed without Unicode conversion across golden, exhaustive,
  randomized, metamorphic, and adversarial suites.
- Binary output bytes are compared exactly (hex/frames); no lossy text
  conversion is used in tests or production code.
- `String` remains restricted to error messages and ASCII test fixtures.

## 16. Test infrastructure

Created under `libraries/binascii/tests/python/`:

- `oracle_cli.py` — version-enforced CPython 3.12.3 framed oracle.
- `phase3_support.py` — framing, toolchain validation, comparison, canonical
  JSON, error mapping.
- `generate_golden.py` — deterministic golden writer/drift checker.
- `run_phase3.py` — complete Phase 3 suite runner and report writer.
- `golden/{uu,base64,quoted_printable,hex,checksum}.json` — 6,920 golden cases.
- `reports/phase3_results.json` — full machine-readable results.
- `reports/randomized_manifest.json` — per-case randomized metadata.

Reused existing infrastructure without modification: the private framed Mojo CLI
`cli/binascii_cli.mojo`, `smoke_support.py` (CLI build/run, pinned toolchain
checks), native `tests/mojo/` suite, and `tests/run_tests.py` driver.

## 17. Validation results

Executed from repository root with the pinned toolchain:

| Command | Result |
|---|---|
| `.venv/bin/python libraries/binascii/tests/run_tests.py` | exit 0 — 34 native tests, 5 pytest smoke tests |
| `.venv/bin/python libraries/binascii/tests/python/run_phase3.py` | exit 0 — all suites passed, 0 mismatches |
| `.venv/bin/python libraries/binascii/tests/python/generate_golden.py --check` | exit 0 — no golden drift |
| `.venv/bin/ruff check libraries/binascii` | exit 0 — all checks passed |
| `.venv/bin/ruff format --check libraries/binascii` | exit 0 — `28 files already formatted` |
| Python byte-compilation of all `libraries/binascii/**/*.py` | exit 0 |
| JSON parse of golden, reports, and Phase 1 probe JSON (8 files) | exit 0 |
| TOML parse of root `pixi.toml` and `libraries/binascii/pixi.toml` (2 files) | exit 0 |
| Markdown local link scan of `libraries/binascii/**/*.md` | 19 files, 112 local links checked, 0 missing |
| Phase 1 CPython probe rerun to `/tmp` | exit 0 — byte-identical (433,556 bytes, SHA-256 `6b3d686ae5fb1e84d11f7b6c64af0a1424d3229fc94de0c94b15d8faf2bc3a2f`) |
| `git --no-pager diff --check` | exit 0 |
| Final Git status | only `?? libraries/binascii/` |

No production Mojo files changed, so the full Phase 3 suite was run once after
the final test-infrastructure formatting changes and all suites passed.
No Pixi solve/install/lock validation was claimed (`pixi` unavailable).

## 18. Files created or modified

Created:

- `libraries/binascii/tests/python/oracle_cli.py`
- `libraries/binascii/tests/python/phase3_support.py`
- `libraries/binascii/tests/python/generate_golden.py`
- `libraries/binascii/tests/python/run_phase3.py`
- `libraries/binascii/tests/python/golden/uu.json`
- `libraries/binascii/tests/python/golden/base64.json`
- `libraries/binascii/tests/python/golden/quoted_printable.json`
- `libraries/binascii/tests/python/golden/hex.json`
- `libraries/binascii/tests/python/golden/checksum.json`
- `libraries/binascii/tests/python/reports/phase3_results.json`
- `libraries/binascii/tests/python/reports/randomized_manifest.json`
- `libraries/binascii/docs/PHASE_3_REPORT.md`
- `libraries/binascii/docs/PHASE_3_COMPATIBILITY_REPORT.md`

Modified:

- `libraries/binascii/docs/COMPATIBILITY_MATRIX.md` (Phase 3 verified statuses,
  evidence counts, coverage qualifications)
- `libraries/binascii/README.md` (Phase 3 status, testing summary, docs links)

Preserved without modification:

- All production Mojo modules under `libraries/binascii/mojo/mojo_binascii/`
- Existing native tests, Python smoke tests, private CLI, `tests/run_tests.py`,
  `pixi.toml`, `probes/`, and all Phase 1/2 documents except the living
  compatibility matrix noted above.

No root files, other libraries, or release artifacts were touched.

## 19. Git status

- Branch: `main`
- HEAD: `40635a6385ee0037c621735548005916b601400b` (unchanged)
- Working tree: only `?? libraries/binascii/` (entire library tree remains
  uncommitted as in Phase 1/2; no commits, tags, or pushes created in Phase 3)
- `git diff --check`: clean (no tracked modifications)

## 20. Phase 4 readiness

Phase 3 exit criteria are satisfied: all approved APIs have differential
coverage; binary comparisons are exact; the oracle version is enforced; golden
corpus is deterministic and drift-free; exhaustive coverage is accurately
reported (with the three-byte limitation explicit); randomized tests are
reproducible with a recorded manifest; metamorphic and adversarial suites pass;
CRC vectors/incremental semantics are verified; there are zero in-scope
mismatches; intentional deviations and unverified areas are documented; the
compatibility matrix is updated; full validation passes; and no root
integration or publication activity occurred.

Phase 4 (Code Review & Documentation) can begin after review and explicit
acceptance of this report.

**PHASE 3 COMPLETE — READY FOR PHASE 4**
