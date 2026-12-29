# Phase 1 completion report — PyroMojo `binascii` v0.1.0

**Task:** Phase 1 — Lightweight Reconnaissance & Design for the Python
`binascii` module port. **Date:** 2026-12-29. **Status:** Research and design
complete; no production `mojo_binascii` modules implemented in Phase 1.

## 1. Executive summary

Phase 1 investigated CPython 3.12.3's built-in `binascii` module as the
behavioral oracle, inventoried its complete public API, built and ran a
deterministic CPython behavior-probe suite covering all functions, inputs,
options, boundaries, errors, and observed quirks, audited Mojo stdlib and
public ecosystem overlap, verified Mojo 1.2.0 binary-buffer/table/arithmetic/
size-guard capabilities with six isolated probes, and produced an
implementation-ready v0.1.0 API scope, compatibility matrix, algorithm notes,
architecture, security analysis, testing/benchmarking strategy, licensing
provenance, and Phase 2 plan.

The complete CPython 3.12.3 `binascii` surface is feasible in native Mojo
1.2.0 with `Span[UInt8, _]` inputs, owned `List[UInt8]` outputs, typed
`UInt32`/`UInt16` CRC values, scalar linear state machines, checked size
arithmetic, and deterministic `Error` categories. Historical HQX functions are
absent from CPython 3.12.3 and are not in scope. No feasibility blockers remain.
No production code, test suite, manifest, or root integration was created in
Phase 1.

## 2. Environment verification

Verified live on 2026-12-29:

| Component | Verified value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main` at `40635a6385ee0037c621735548005916b601400b` |
| Alignment | `origin/main` at same commit; working tree clean at Phase 1 start |
| OS / kernel | Ubuntu 24.04.5 LTS; Linux `7.0.0-28-generic`; x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H, 8 cores / 16 logical CPUs; ~14 GiB RAM |
| Mojo executable | `.pixi/envs/default/bin/mojo` |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → CPython **3.12.3** (`main, Dec 15 2026, 18:28:39`, GCC 13.3.0) |
| `binascii` | built-in module (`__file__ = None`, `BuiltinImporter`, origin `built-in`) |
| Driver Python | `.venv/bin/python` → Python 3.13.14 (orchestration only) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi CLI | Unavailable (`pixi: not found`); no Pixi validation claimed |
| System `mojo` | Not used; pinned executable only |

## 3. CPython API inventory

Verified live public names (14):

```text
Error, Incomplete,
a2b_base64, a2b_hex, a2b_qp, a2b_uu,
b2a_base64, b2a_hex, b2a_qp, b2a_uu,
crc32, crc_hqx, hexlify, unhexlify
```

- No `__all__`, no `__version__`.
- Historical `a2b_hqx`, `b2a_hqx`, `rledecode_hqx`, `rlecode_hqx` are absent
  in the verified CPython 3.12.3 build.
- `Error` subclasses `ValueError`; `Incomplete` subclasses `Exception` but not
  `Error`/`ValueError`; `Incomplete` had no observed raise path in probes.
- Signatures (verified): `a2b_uu(data, /)`, `b2a_uu(data, /, *,
  backtick=False)`, `a2b_base64(data, /, *, strict_mode=False)`,
  `b2a_base64(data, /, *, newline=True)`, `a2b_qp(data, header=False)`,
  `b2a_qp(data, quotetabs=False, istext=True, header=False)`,
  `a2b_hex/unhexlify(hexstr, /)`, `b2a_hex/hexlify(data, sep=...,
  bytes_per_sep=1)`, `crc32(data, crc=0, /)`, `crc_hqx(data, crc, /)`.
- Encode/checksum functions accept bytes-like buffers only and reject `str`;
  decode functions accept bytes-like **or ASCII-only `str`** (non-ASCII `str`
  raises `ValueError`); non-contiguous views are rejected (`BufferError` for
  encode/CRC, `TypeError` for decode); outputs are `bytes` (or `int` for CRC).
  See [`RECONNAISSANCE.md`](RECONNAISSANCE.md) and
  [`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json).

## 4. Behavioral findings

Captured by the deterministic CPython probe (see
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)):

- **Hex:** lowercase encode; separator grouping positive-right/negative-left;
  no separator for zero/out-of-range bps; odd-length check precedes digit
  validation; 22 accepted hex digit bytes; separator `str` Latin-1 quirk and
  C-int `bytes_per_sep` range recorded.
- **Base64:** standard alphabet/padding + optional newline; permissive ignores
  192 non-alphabet values and accepts excess data/padding; strict rejects
  non-alphabet/leading/discontinuous/excess with observed edge cases; padding
  bits are not validated; 2,801 exhaustive short cases produced 809 successes
  and 1,992 `Error`s with no `Incomplete`.
- **UU:** length byte formula `((b - 0x20) & 0x3F)` for all 256 bytes; empty
  input deterministically returns 32 NUL bytes; 67 valid data bytes with
  space/backtick/LF/CR mapping to zero; truncated data zero-filled; trailing
  allowed bytes `{10, 13, 32, 96}`; max encode input 45; 0–45 round trips pass.
- **QP:** lenient decoder (no error path) with specific invalid-escape pairing,
  `=\r` skip-to-LF behavior, trailing `=` drop, header `_` handling; encoder
  has all 8 option combinations × 256 byte outputs recorded, trailing/space/tab
  rules, header space/underscore mapping, lone-dot trigger bytes `{0,10,13}`,
  76-column wrapping and first-newline LF/CRLF soft-break style.
- **CRC:** `crc32` matches zlib/IEEE CRC-32 and masks initial state to 32 bits;
  `crc_hqx` matches poly-0x1021 update with 16-bit initial mask; incremental
  split equality holds; exact vectors (`crc32(b"123456789") = 3421780262`,
  `crc_hqx(b"123456789", 0) = 12739`, etc.) recorded.
- Full details/links are in [`RECONNAISSANCE.md`](RECONNAISSANCE.md) and
  [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md).

## 5. API scope recommendation

Recommended Tier 1 v0.1.0 scope: all 12 CPython 3.12.3 functions/aliases
(`a2b_uu`, `b2a_uu`, `a2b_base64`, `b2a_base64`, `a2b_qp`, `b2a_qp`,
`a2b_hex`, `b2a_hex`, `hexlify`, `unhexlify`, `crc32`, `crc_hqx`), plus
`MAX_OUTPUT_BYTES = 1073741824` and `MAX_UU_BYTES = 45`.

Proposed typed API: borrowed `Span[UInt8, _]` inputs; owned `List[UInt8]`
outputs; `UInt32`/`UInt16` CRC outputs; direct typed default parameters
(`backtick`, `newline`, `strict_mode`, `header`, `quotetabs`, `istext`,
`sep: Optional[UInt8] = None`, `bytes_per_sep: Int = 1`); deterministic
`Error` categories (`alphabet:`, `padding:`, `length:`, `overflow:`, `value:`,
`size:`). Historical HQX functions are absent in 3.12.3 and excluded; Python
exception types, buffer/str coercion, non-ASCII `str` separators, and
arbitrary-int CRC masking are documented typed API deviations. Exact signatures
and decisions are in [`API_SCOPE.md`](API_SCOPE.md) and
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md).

## 6. Mojo feasibility results

Six committed probes under [`../probes/mojo/`](../probes/mojo/) compiled and
ran (exit 0) with the pinned compiler; details in
[`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md):

- `probe_binary_buffers.mojo`: all 256 byte values in `List[UInt8]`,
  `Span` input/slice/copy/mutable view, nibble arithmetic.
- `probe_options.mojo`: default/positional/keyword args, `Optional[UInt8]`,
  value-semantics options structs.
- `probe_tables_arithmetic.mojo`: `StaticTuple` lookup, runtime CRC table,
  CRC-32 and CRC-HQX exact reference vectors.
- `probe_checked_sizes.mojo`: 64-bit `Int`, checked size/range guards, error
  categories.
- `probe_string_bytes.mojo`: `String` rejects invalid UTF-8; arbitrary bytes
  remain in byte buffers.
- `probe_stdlib_base64.mojo`: `std.base64`/`std.bit`/`std.sys.info` live
  behavior; stdlib overlap documented.

Temporary compile probes confirmed `std.hash` has no `crc32`/`crc_hqx` names
and `std.hex` is absent; an OOB list index probe observed the runtime's abort
behavior, reinforcing validated-bound loops. No language blocker found.

## 7. Binary representation decision

- **Inputs:** borrowed `Span[UInt8, _]` (contiguous read-only bytes).
- **Outputs:** owned `List[UInt8]` (arbitrary bytes 0–255, including NUL and
  invalid UTF-8).
- **CRC:** `UInt32` / `UInt16`.
- **Not `String`:** `String(from_utf8=...)` rejects invalid UTF-8 (`0xff`), so
  text strings cannot carry arbitrary binary data; `String.as_bytes()` is only
  a caller-supplied text conversion.
- **Not buffer protocol/FFI:** typed spans satisfy the byte API; Python
  `bytes`/`str`/memoryview behavior is an out-of-scope input-layer difference.

## 8. Algorithm research summary

Documented in [`ALGORITHM_RESEARCH.md`](ALGORITHM_RESEARCH.md):

- Hex: nibble mapping, separator group formulas, odd-before-digit ordering;
  O(n).
- Base64: 3→4 encode, explicit strict/permissive state machine replicating
  padding/excess/ignore quirks; O(n), output bound `3*ceil(n/4)`.
- UU: length-char/6-bit mapping, zero-fill, trailing validation, empty quirk;
  encode max 45, decode output ≤63; O(n).
- QP: lenient decode state machine and context-sensitive encode rules
  (trailing/header/dot/wrap/first-newline style); O(n), conservative output
  bound; exact state machine to be validated against recorded maps.
- CRC-32: IEEE/reflected poly `0xEDB88320`, table update, vectors; CRC-HQX:
  poly `0x1021`, supplied initial state, vectors; O(n), O(1) state.
- Historical HQX absent from oracle; excluded.

## 9. Architecture proposal

Proposed package `mojo/mojo_binascii/` with `__init__`, `common`, `hex`,
`base64`, `uu`, `qp`, `crc`. Borrowed spans → validation → checked output-size
bound/guard → owned pre-sized list → single-pass state machine → return or
discard on error. No cross-library imports, no global/cached mutable state, no
unsafe pointers; private helpers stay module-local (see
[`ARCHITECTURE.md`](ARCHITECTURE.md)).

## 10. Ecosystem duplication audit

Documented in [`ECOSYSTEM_AUDIT.md`](ECOSYSTEM_AUDIT.md). Public searches found
Base64 packages (`mojo-fast-base64`, BSD-2-Clause; `atsentia/mojo-base64`,
Apache-2.0) and CRC-32 implementations (`magmalake/hashes.mojo`, Apache-2.0;
incidental CRC files in MIT/Apache-2.0 projects). None provides the full
`binascii` surface (no `crc_hqx`, strict/permissive low-level Base64, UU, or
QP). Mojo stdlib has `std.base64` with different String-oriented semantics;
`std.hash` lacks `crc32`/`crc_hqx`; `std.hex` absent. PyroMojo `base64` has
uppercase Base16 helpers only. Decision: independent implementation, no
dependency, no code copied; overlap documented.

## 11. Security analysis

Documented in [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md). All codecs are
linear O(n) with bounded outputs; proposed fixed limits:
`MAX_OUTPUT_BYTES = 1 GiB` logical output guard with checked arithmetic before
allocation, `MAX_UU_BYTES = 45`, `bytes_per_sep` C-int range validation; no
input-span copy and no separate input limit; CRC allocates no output. The 1 GiB
guard is logical output accounting, not a process RSS ceiling; no ReDoS or
fixed-RSS claim; CRC is not cryptographic.

## 12. Licensing and provenance findings

Documented in [`LICENSING_PROVENANCE.md`](LICENSING_PROVENANCE.md). CPython
3.12.3 is a PSF-2.0 behavioral oracle only; no CPython source or lookup tables
were copied/vendored. Algorithms reference public specifications/mathematical
polynomials; probe results are derived observation data; no Unicode tables are
needed; external Mojo projects are not copied/imported. Planned implementation
is Apache-2.0; release-phase notice update is required later (root notices
were not modified in Phase 1). No unresolved licensing blocker.

## 13. Testing strategy

Documented in [`TESTING_STRATEGY.md`](TESTING_STRATEGY.md): Phase 2 native Mojo
tests; Phase 3 deterministic golden corpus generated from exact CPython 3.12.3
with drift check; framed Mojo CLI + oracle differential runner/comparator;
fixed-seed randomized/malformed campaigns; round-trip/metamorphic properties
(hex/Base64/UU/QP valid cases and CRC incremental); error/category tests;
adversarial/limit tests; no Unicode table matrix (byte-only library);
unsupported/absent functions counted separately, never as passing compatibility.

## 14. Benchmarking strategy

Documented in [`BENCHMARKING_STRATEGY.md`](BENCHMARKING_STRATEGY.md): Phase 5
compilation-vs-call separation (no compilation step for codecs; separate
startup/table init), warm-up, multiple independent repetitions, median/min/max,
correctness gate before timing, consistent speedup ratio
`CPython_median / Mojo_median`, sizes/patterns across all families,
fresh-process memory methodology separating RSS/incremental/logical output,
reproducibility and honest reporting of wins/losses. No benchmarks executed in
Phase 1.

## 15. Known uncertainties

- Exact QP encoder/decoder state machine boundaries (wrap reservation,
  first-newline style, trailing-space/header interaction, invalid `=` pairing)
  are recorded in extensive probe maps/cases but must be proven in Phase 2
  native tests and Phase 3 differential/golden campaigns.
- Base64 strict edge matrix (trailing `=` after quads vs excess after required
  padding) must be reproduced exactly; probe matrix is the contract.
- UU empty-input 32-NUL quirk is planned to match CPython 3.12.3 explicitly;
  confirm maintainer expectation during Phase 2 acceptance.
- Mojo fixed-width shift/narrowing behavior needs explicit masking verification
  in Phase 2 (CRC-HQX high-bit and CRC-32 table boundaries).
- No blocker remains for Phase 2.

## 16. Implementation plan for Phase 2

Summarized in [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md):
Step 2.1 common/package skeleton + safety tests; 2.2 hex; 2.3 Base64; 2.4 UU;
2.5 QP; 2.6 CRC; 2.7 API/exports/manifest/docs/smoke. Each step includes
native tests and a validation gate with pinned Mojo 1.2.0, size/bounds checks,
and no runtime/FFI/cross-library imports. Phase 2 does not begin automatically.

## 17. Files created

All Phase 1 files are under `libraries/binascii/` (22 files):

- `README.md`
- `docs/RECONNAISSANCE.md`
- `docs/API_SCOPE.md`
- `docs/COMPATIBILITY_MATRIX.md`
- `docs/MOJO_FEASIBILITY.md`
- `docs/ALGORITHM_RESEARCH.md`
- `docs/ARCHITECTURE.md`
- `docs/SECURITY_ANALYSIS.md`
- `docs/TESTING_STRATEGY.md`
- `docs/BENCHMARKING_STRATEGY.md`
- `docs/ECOSYSTEM_AUDIT.md`
- `docs/LICENSING_PROVENANCE.md`
- `docs/IMPLEMENTATION_PLAN.md`
- `docs/PHASE_1_REPORT.md`
- `probes/cpython_behavior_probes.py`
- `probes/cpython_behavior_results.json`
- `probes/mojo/probe_binary_buffers.mojo`
- `probes/mojo/probe_options.mojo`
- `probes/mojo/probe_tables_arithmetic.mojo`
- `probes/mojo/probe_string_bytes.mojo`
- `probes/mojo/probe_checked_sizes.mojo`
- `probes/mojo/probe_stdlib_base64.mojo`

No root files, manifests, production modules, tests, benchmarks, or other
libraries were modified or created.

## 18. Validation results

All commands were run with the repository root as working directory and the
pinned tools; results recorded live:

1. **CPython behavior probes** — exact oracle version enforced:
   `/usr/bin/python3.12 libraries/binascii/probes/cpython_behavior_probes.py libraries/binascii/probes/cpython_behavior_results.json`
   → exit 0, wrote `433,556` bytes; deterministic rerun (`cmp`) byte-identical;
   SHA-256 `6b3d686ae5fb1e84d11f7b6c64af0a1424d3229fc94de0c94b15d8faf2bc3a2f`.
2. **Mojo feasibility probes** — all six `mojo run` commands with
   `MODULAR_HOME="$PWD/.pixi/envs/default/share/max"` and
   `.pixi/envs/default/bin/mojo` → exit 0 each; outputs recorded in
   [`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md) (CRC vectors matched CPython:
   `3421780262`, `12739`, `10673`).
3. **Python syntax compilation** —
   `PYTHONPYCACHEPREFIX=/tmp/binascii_pycache .venv/bin/python -m py_compile libraries/binascii/probes/cpython_behavior_probes.py`
   → exit 0.
4. **Ruff check** — `.venv/bin/ruff check libraries/binascii` → exit 0,
   `All checks passed!`.
5. **Ruff format check** — `.venv/bin/ruff format --check libraries/binascii`
   → exit 0, `15 files already formatted`.
6. **JSON parsing** —
   `/usr/bin/python3.12 -m json.tool libraries/binascii/probes/cpython_behavior_results.json >/dev/null`
   → exit 0.
7. **TOML validation** — no TOML files were created in Phase 1. Existing
   `pixi.toml` and `libraries/re/pixi.toml` were parsed with Python 3.12
   `tomllib` to confirm baseline integrity → exit 0 for both; root files were
   not modified.
8. **Markdown link validation** — local relative links across all
   `libraries/binascii/*.md` files resolved: 14 Markdown files, 73 local links,
   0 missing.
9. **Whitespace / Git checks** — `git diff --check` → exit 0 (no tracked
   modifications); custom trailing-whitespace scan of new files found none.
10. **Git working-tree inspection** — `git --no-optional-locks status --short`
    shows only `?? libraries/binascii/`; no unrelated changes staged or
    modified.

## 19. Git status

At Phase 1 completion (no commit was made, per Phase 1 boundary):

```text
## main...origin/main
?? libraries/binascii/
```

Tracked files are untouched; HEAD remains
`40635a6385ee0037c621735548005916b601400b`. Unrelated working-tree changes were
none at start and none were introduced. Pixi CLI is unavailable (`pixi: not
found`); no Pixi validation or lockfile is claimed.

## 20. Phase 1 acceptance decision

1. Complete CPython 3.12.3 API investigated: **yes**.
2. Behavior probes cover all relevant candidate APIs: **yes**.
3. Input/output semantics documented: **yes**.
4. Error behavior investigated: **yes**.
5. CRC behavior and reference vectors established: **yes**.
6. Binary-data representation in Mojo experimentally evaluated: **yes**.
7. Proposed algorithms technically justified: **yes**.
8. Ecosystem duplication audit complete: **yes**.
9. Security limits proposed and justified: **yes**.
10. Licensing provenance documented: **yes**.
11. v0.1.0 scope explicit: **yes**.
12. Architecture proposed: **yes**.
13. Testing and benchmarking strategies documented: **yes**.
14. Mojo feasibility probes compile and run: **yes**.
15. All Phase 1 artifacts validated: **yes**.
16. No production implementation started: **yes**.

No critical feasibility question remains unanswered. Phase 2 work was not
started and awaits explicit review/acceptance.

**PHASE 1 COMPLETE — READY FOR PHASE 2**
