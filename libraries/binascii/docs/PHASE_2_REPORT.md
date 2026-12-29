# Phase 2 completion report — PyroMojo `binascii` v0.1.0

**Task:** Phase 2 — Native Mojo Implementation. **Date:** 2026-12-29.
**Status:** Implementation complete and locally validated; no root integration,
release work, or Git commit performed.

## 1. Executive summary

The approved CPython 3.12.3 `binascii` surface (12 functions/aliases plus two
constants) is implemented natively in Mojo 1.2.0 under
`libraries/binascii/mojo/mojo_binascii/`. The implementation uses borrowed
`Span[UInt8, _]` inputs, owned `List[UInt8]` outputs, `UInt32`/`UInt16`
checksum types, checked size arithmetic, linear scalar codecs, and
deterministic `Error` categories. It reproduces the Phase 1-observed CPython
quirks (UU empty-input 32-NUL behavior and length formula/trailing rules;
Base64 strict/permissive padding/excess/ignore behavior; QP lenient decode,
invalid-escape pairing, `=\r` skip, header/space/trailing/dot/wrap/first-newline
rules; hex separator grouping/C-int boundary; CRC vectors/incremental
semantics).

Validation passed: **34/34 native Mojo tests** across seven executables,
**5/5 Python smoke tests**, Ruff check/format, Python byte-compilation, JSON
parsing, TOML parsing, Markdown link validation, and `git diff --check`. All six
Phase 1 Mojo probes were re-run successfully and the Phase 1 CPython probe
result file remains deterministic and unchanged. No Phase 3 formal differential
campaign was started.

## 2. Environment

Verified live on 2026-12-29:

| Component | Value |
|---|---|
| Repository state | `main` @ `40635a6385ee0037c621735548005916b601400b`; Phase 1 left only `?? libraries/binascii/` |
| OS / kernel | Ubuntu 24.04.5 LTS; Linux `7.0.0-28-generic`; x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H, 8 cores / 16 logical CPUs; ~14 GiB RAM |
| Pinned Mojo | `.pixi/envs/default/bin/mojo` → `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → CPython 3.12.3 |
| Python driver | `.venv/bin/python` → Python 3.13.14 (orchestration/smoke only) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi CLI | Unavailable (`pixi: not found`); no Pixi validation claimed |

## 3. Modules implemented

Under `libraries/binascii/mojo/mojo_binascii/`:

| Module | Lines | Implemented responsibility |
|---|---:|---|
| `__init__.mojo` | 8 | Public re-exports only. |
| `common.mojo` | 60 | `MAX_OUTPUT_BYTES`, `MAX_UU_BYTES`, C-int separator bounds, checked multiply/add/ceiling division, guarded allocation, defensive range validation. |
| `hex.mojo` | 101 | `a2b_hex`, `b2a_hex`, `hexlify`, `unhexlify`, separator grouping, C-int range check. |
| `base64.mojo` | 156 | `b2a_base64`, `a2b_base64` with exact strict/permissive state machine. |
| `uu.mojo` | 103 | `b2a_uu`, `a2b_uu` including bit-level decode and CPython quirks. |
| `qp.mojo` | 204 | `b2a_qp`, `a2b_qp` with CPython wrap/dot/header/space/escape rules. |
| `crc.mojo` | 44 | `crc32`, `crc_hqx` with unsigned widths and incremental semantics. |

No `errors.mojo`, `quoted_printable.mojo`, or `checksum.mojo` split was added;
Phase 1's approved architecture named these seven modules, and the suggestion
in the assignment was explicitly a starting proposal. Error helpers live in
`common.mojo`/family modules; Python exception classes are handled as a
documented typed deviation.

## 4. Public API

Exported from `mojo_binascii`:

```mojo
comptime MAX_OUTPUT_BYTES: Int = 1073741824
comptime MAX_UU_BYTES: Int = 45

def a2b_uu(data: Span[UInt8, _]) raises -> List[UInt8]
def b2a_uu(data: Span[UInt8, _], backtick: Bool = False) raises -> List[UInt8]
def a2b_base64(data: Span[UInt8, _], strict_mode: Bool = False) raises -> List[UInt8]
def b2a_base64(data: Span[UInt8, _], newline: Bool = True) raises -> List[UInt8]
def a2b_qp(data: Span[UInt8, _], header: Bool = False) raises -> List[UInt8]
def b2a_qp(data: Span[UInt8, _], quotetabs: Bool = False,
           istext: Bool = True, header: Bool = False) raises -> List[UInt8]
def a2b_hex(data: Span[UInt8, _]) raises -> List[UInt8]
def b2a_hex(data: Span[UInt8, _], sep: Optional[UInt8] = None,
            bytes_per_sep: Int = 1) raises -> List[UInt8]
def hexlify(data: Span[UInt8, _], sep: Optional[UInt8] = None,
            bytes_per_sep: Int = 1) raises -> List[UInt8]
def unhexlify(data: Span[UInt8, _]) raises -> List[UInt8]
def crc32(data: Span[UInt8, _], crc: UInt32 = 0) -> UInt32
def crc_hqx(data: Span[UInt8, _], crc: UInt16) -> UInt16
```

- All 12 approved functions/aliases are implemented; no HQX stubs or
  unrelated APIs were added.
- `hexlify`/`unhexlify` are thin wrappers matching CPython behavior.
- `Error`/`Incomplete`: Python exception classes are not implemented as Mojo
  classes. Per the Phase 1 approved error model, failures raise built-in Mojo
  `Error` with category prefixes (`alphabet:`, `padding:`, `length:`,
  `overflow:`, `size:`, internal `buffer:`). `Incomplete` had no observed
  raise path in CPython 3.12.3 probes; no artificial `Incomplete` exception
  behavior was invented. This is documented in
  [`ERRORS.md`](ERRORS.md) and [`IMPLEMENTATION.md`](IMPLEMENTATION.md).
- Typed deviations from Python are retained per Phase 1: no `str`/buffer
  protocol; `UInt8` separator only (no non-ASCII Latin-1 `str` quirk); typed
  CRC initial states; no Python exception messages/classes.

## 5. Algorithm implementations

- **Hex:** lowercase alphabet table; exact output length
  `2*n + (n-1)//|bytes_per_sep|` when separators apply; positive grouping from
  right, negative from left; odd-length check before digit validation; invalid
  digit error; C-int `bytes_per_sep` range check (`overflow:`).
- **Base64 encode:** 3→4 group packing with `==`/`=` tails; optional trailing
  `\n`; checked `4*ceil(n/3)+newline` bound.
- **Base64 decode:** explicit state machine (`quad_pos`, `leftchar`, `pads`
  incremented only when `quad_pos >= 2`, `padding_started`, `data_count`);
  permissive skip/excess behavior; strict alphabet/leading/discontinuous/
  excess ordering; pad bits not validated; dynamic data-count length message;
  no `Incomplete`; capacity `3*ceil(n/4)`.
- **UU encode:** max 45 bytes; length character/backtick zero rules; 6-bit
  group packing; trailing `\n`; capacity `2 + 4*ceil(n/3)`.
- **UU decode:** bit accumulation until declared output length; exact first
  byte length formula; empty input 32-NUL quirk; 67 valid data byte values;
  zero-fill of missing data; trailing allowed set `{10,13,32,96}`; bounded
  output ≤63 bytes.
- **QP encode:** exact CPython predicate for encoded bytes, lone-dot NUL/LF/CR/
  EOF trigger, trailing space/tab, header space/underscore, CR/LF and
  `istext` handling, 76-column soft wrapping, first-newline LF/CRLF global
  style, trailing-whitespace `=XX` replacement; conservative checked capacity
  `4*n + 8`.
- **QP decode:** lenient state machine with hex escapes, LF/CRLF soft breaks,
  `=\r` skip-to-LF, `=` pairing/fallback rewriting, header underscore mapping,
  raw high-byte/NUL passthrough; output ≤ input length.
- **CRC-32:** IEEE reflected polynomial `0xEDB88320`; local 256-entry table;
  initial/final XOR convention; unsigned `UInt32`; incremental state.
- **CRC-HQX:** polynomial `0x1021`, MSB-first 8-step bit update per byte;
  unsigned `UInt16`; required initial value; no final XOR.

## 6. Compatibility quirks handled

Implemented and covered by native tests (and matched in temporary oracle
development checks):

- `a2b_uu` empty input returns 32 NUL bytes; all 256 single-byte inputs follow
  `((byte + 224) & 63)` output length; missing data zero-fills; LF/CR/backtick/
  space map to zero; trailing acceptance only for `{10,13,32,96}`; tab/NUL/
  extra data → `length: trailing garbage`.
- `b2a_uu` backtick empty length char `` ` `` and zero data chars; limit 45.
- `a2b_base64` permissive accepts all 256 injected byte values (64 alphabet
  bytes change data, 192 others ignored), accepts excess padding/data;
  strict rejects whitespace/non-alphabet, leading/discontinuous/excess padding
  in CPython order; trailing `=` after complete quads accepted; pad bits not
  checked; no `Incomplete`.
- `a2b_qp` lenient invalid-escape pairing (`==`, `=G=41`, `=4=41`), trailing
  `=` drop, `=\n`/`=\r\n` soft breaks, `=\r` skip-to-LF, header `_` and fallback
  transform.
- `b2a_qp` all 8 option combinations; single-dot trigger `{0,10,13}`/EOF;
  header/space/underscore/trailing rules; 76-column wrap including CRLF and
  mixed-newline first-newline style.
- `b2a_hex` lowercase output, separator position formulas, NUL/0xFF separators,
  C-int `bytes_per_sep` boundary; `a2b_hex` odd-before-invalid ordering.
- `crc32`/`crc_hqx` exact reference vectors, incremental concatenation, and
  unsigned ranges.

## 7. Error handling

All deterministic categories and exact messages are documented in
[`ERRORS.md`](ERRORS.md). Implemented behavior includes:

- `alphabet:` for UU illegal char, hex bad digit, Base64 strict non-alphabet;
- `padding:` for Base64 leading/discontinuous/excess/incorrect padding;
- `length:` for hex odd length, Base64 1-mod-4 data count message, UU trailing
  garbage, UU >45 bytes;
- `overflow:` for `bytes_per_sep` outside C-int range;
- `size:` for checked size overflow/1 GiB guard;
- internal `buffer:` defensive range helper;
- QP decode is lenient with no malformed-input error; CRC functions are total.
- No silent fallback/truncation; no Python exception classes; no `Incomplete`
  raise path.

## 8. Security and resource guards

- `MAX_OUTPUT_BYTES = 1,073,741,824` applied through checked multiply/add and
  guarded allocation before every codec allocation; CRC functions allocate no
  output.
- `MAX_UU_BYTES = 45` enforced before `b2a_uu` allocation.
- `bytes_per_sep` validated before grouping; range check prevents C-int
  boundary divergence.
- All loops use validated/derived bounds; no unsafe pointers or unchecked
  arithmetic; QP encode uses conservative `4*n + 8` checked bound; QP decode
  output ≤ input length; UU decode output ≤63; complex edge cases are covered
  by native safety tests.
- `MAX_OUTPUT_BYTES` is logical output accounting, not a process RSS ceiling;
  no ReDoS/cryptographic claims. No input scan is superlinear.

## 9. Native test results

Executed via `.venv/bin/python libraries/binascii/tests/run_tests.py` using the
pinned Mojo compiler: **34 tests, 34 passed, 0 failed, 0 skipped** across seven
executables:

| Executable | Tests | Result | Coverage highlights |
|---|---:|---|---|
| `test_hex` | 5 | PASS | vectors/aliases, all-256 roundtrip, separator matrix/NUL/high byte, odd/invalid ordering, C-int overflow, output independence |
| `test_base64` | 5 | PASS | encode vectors/all bytes, strict/permissive padding/excess/leading, length count messages, 256-injection maps, output independence |
| `test_uu` | 5 | PASS | encode vectors/0–45 roundtrip/backtick/limit, empty quirk/truncations, length formula, 67/189 data map, 4 trailing allowed, errors |
| `test_quoted_printable` | 6 | PASS | encode option/trailing/header/dot/wrap/CRLF rules, lenient decode cases, all-256 decode/encode roundtrips, output independence |
| `test_checksum` | 4 | PASS | CRC-32/CRC-HQX vectors, ranges, incremental splits, high-bit boundaries, determinism |
| `test_errors` | 5 | PASS | export/constants, all category messages, QP leniency, checksum totality |
| `test_safety` | 4 | PASS | checked arithmetic layers, allocation/range guards, UU limit, 4096-byte QP roundtrip/conservative bound, determinism |

Native test build/run output ended with `binascii: all tests passed` and exit
code 0.

## 10. Python smoke-test results

`.venv/bin/python -m pytest -q libraries/binascii/tests/python`:
**5 passed in ~1.2–2.9 s**. Tests use the private framed CLI built from the
native package (no production logic in Python) and check representative hex,
Base64, UU, QP, and CRC behavior plus error categories/checksum vectors against
hardcoded CPython 3.12.3 observations. These are smoke tests only; the full
Phase 3 differential/golden/randomized/metamorphic/adversarial harness is not
created in Phase 2.

During development, a temporary oracle-comparison script (not committed, not
the Phase 3 suite) compared 12,813 exhaustive/representative generated cases and
4,600 additional randomized cases across all functions/options, including
success/failure, exact bytes/ints, and error-category mapping; all matched
CPython 3.12.3.

## 11. Compiler and tool validation

Executed with pinned tools, cwd repository root:

| Check | Command | Result |
|---|---|---|
| Native + smoke | `.venv/bin/python libraries/binascii/tests/run_tests.py` | exit 0; 34/34 native, 5/5 pytest |
| Ruff lint | `.venv/bin/ruff check libraries/binascii` | exit 0 (`All checks passed!`) |
| Ruff format | `.venv/bin/ruff format --check libraries/binascii` | exit 0 (`22 files already formatted`) |
| Python syntax | `PYTHONPYCACHEPREFIX=/tmp/binascii_pycache .venv/bin/python -m py_compile <5 Python files>` | exit 0 |
| JSON | `/usr/bin/python3.12 -m json.tool libraries/binascii/probes/cpython_behavior_results.json` | exit 0 |
| TOML | `tomllib` parse `pixi.toml`, `libraries/binascii/pixi.toml` | exit 0 |
| Phase 1 oracle | rerun CPython probe to `/tmp` and `cmp` | byte-identical; SHA-256 `6b3d686ae5fb1e84d11f7b6c64af0a1424d3229fc94de0c94b15d8faf2bc3a2f` |
| Phase 1 Mojo probes | all six `mojo run` probes | exit 0 each; outputs unchanged |
| Phase 2 CLI build | `.pixi/envs/default/bin/mojo build .../binascii_cli.mojo -I libraries/binascii/mojo` | exit 0 (smoke fixture builds it) |
| Markdown links | local link scan of `libraries/binascii/**/*.md` | 17 files, all local links resolved (0 missing) |
| `git diff --check` | tracked diff check | exit 0 (no tracked modifications) |

Pixi CLI is unavailable; no Pixi solve/install/lock validation is claimed.

## 12. Known limitations

- Formal Phase 3 differential/golden/randomized/metamorphic/adversarial suites
  are not yet implemented; only native and smoke tests exist in Phase 2.
- Python exception classes `binascii.Error`/`Incomplete` are intentionally not
  reproduced; `Incomplete` had no observed raise path. Typed API deviations
  (no `str`/buffer protocol, typed CRC initial states, single-byte separator,
  no non-ASCII `str` separator quirk, no arbitrary Python-int masking) remain.
- Logical output guard and conservative QP capacity bound are intentional
  Mojo protections; no fixed RSS guarantee is made.
- CRC-32 builds its local 256-entry table per call; correctness is verified,
  optimization is deferred to Phase 5.
- No SIMD/public append/streaming API in v0.1.0.
- No root integration/release integration/commits performed in Phase 2.
- No `pixi.lock` fabricated; Pixi unavailable.

## 13. Files created or modified

Created:

- `libraries/binascii/mojo/mojo_binascii/__init__.mojo`
- `libraries/binascii/mojo/mojo_binascii/common.mojo`
- `libraries/binascii/mojo/mojo_binascii/hex.mojo`
- `libraries/binascii/mojo/mojo_binascii/base64.mojo`
- `libraries/binascii/mojo/mojo_binascii/uu.mojo`
- `libraries/binascii/mojo/mojo_binascii/qp.mojo`
- `libraries/binascii/mojo/mojo_binascii/crc.mojo`
- `libraries/binascii/tests/mojo/test_support.mojo`
- `libraries/binascii/tests/mojo/test_hex.mojo`
- `libraries/binascii/tests/mojo/test_base64.mojo`
- `libraries/binascii/tests/mojo/test_uu.mojo`
- `libraries/binascii/tests/mojo/test_quoted_printable.mojo`
- `libraries/binascii/tests/mojo/test_checksum.mojo`
- `libraries/binascii/tests/mojo/test_errors.mojo`
- `libraries/binascii/tests/mojo/test_safety.mojo`
- `libraries/binascii/tests/python/cli/binascii_cli.mojo`
- `libraries/binascii/tests/python/smoke_support.py`
- `libraries/binascii/tests/python/conftest.py`
- `libraries/binascii/tests/python/test_smoke.py`
- `libraries/binascii/tests/run_tests.py`
- `libraries/binascii/pixi.toml`
- `libraries/binascii/docs/IMPLEMENTATION.md`
- `libraries/binascii/docs/ERRORS.md`
- `libraries/binascii/docs/PHASE_2_REPORT.md`

Modified:

- `libraries/binascii/README.md` — updated status, implemented API/usage,
  testing and documentation links.
- `libraries/binascii/docs/API_SCOPE.md` — updated status header to record
  Phase 2 implementation while preserving approved scope.
- `libraries/binascii/docs/ARCHITECTURE.md` — updated status header to record
  Phase 2 implementation while preserving design.

All other Phase 1 artifacts (probes, reports, docs, Mojo probes) are preserved
unchanged. No root files or other libraries were modified.

## 14. Git status

At Phase 2 completion (no commit was made, per phase boundary):

```text
## main...origin/main
?? libraries/binascii/
```

HEAD remains `40635a6385ee0037c621735548005916b601400b`. No unrelated changes
were introduced; no tags/releases/push occurred.

## 15. Phase 3 readiness

All approved public functions are implemented; all byte values are preserved
without Unicode conversion; native tests and Python smoke tests pass; error
behavior and resource guards are implemented and documented; CPython quirks
from Phase 1 are handled and tested; all Phase 1 artifacts remain intact; no
root integration or release activity occurred. Work is ready for Phase 3
CPython differential testing and compatibility validation; no Phase 3 work was
started.

**PHASE 2 COMPLETE — READY FOR PHASE 3**
