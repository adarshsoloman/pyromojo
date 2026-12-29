# Testing strategy — `binascii` v0.1.0 (Phase 1 design)

This document defines the testing strategy for the future native Mojo port and
is preserved as the Phase 1 design record.

> **Post-Phase-3 status:** the production test suite now exists. Native tests
> are in `tests/mojo/` (7 executables, 35 tests after the Phase 4 addition) and
> the Python framed-CLI/smoke and Phase 3 differential infrastructure are in
> `tests/python/` (`oracle_cli.py`, `generate_golden.py`, `run_phase3.py`,
> `golden/`, `reports/`). Executed Phase 3 results and coverage qualifications
> are in [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md) and
> [`../tests/python/reports/phase3_results.json`](../tests/python/reports/phase3_results.json).
> The executed corpus uses 23 operation configurations, exhaustive 1-byte and
> 2-byte spaces, and a 2,704-input three-byte partition; the full 16,777,216
> three-byte space was not exhausted.

The behavioral oracle is **exactly** `/usr/bin/python3.12` (CPython 3.12.3).
The repository driver `.venv/bin/python` (3.13.14) may orchestrate but must
never be used as the behavioral reference. Any wrapper must reject an
interpreter whose implementation/version is not CPython 3.12.3.

## 1. Testing layers

1. **Native Mojo unit tests** (`tests/mojo/`) — compile and run directly against
   `mojo_binascii`; cover successful outputs, boundary lengths, error
   categories, option matrices, size-guard arithmetic, and invariants.
2. **Golden compatibility corpus** (`tests/vectors/` or `tests/python/golden/`)
   — deterministic JSON/JSONL cases with expected results generated from
   `/usr/bin/python3.12`, plus a `--check` drift mode. Expected results must not
   be hand-invented.
3. **Differential API harness** — private framed Mojo CLI + CPython oracle
   runner. Compare success/failure, exact output bytes/ints, error category,
   and boundary behavior. Normalize only representation (hex-encoded bytes,
   sorted JSON), never semantics (do not discard bytes, ignore high bytes, or
   reorder outputs).
4. **Randomized differential testing** — fixed seeds, deterministic binary
   payload generation and malformed encoded inputs; record seed, counts,
   failures, and minimize/reproduce cases.
5. **Round-trip/metamorphic tests** — independently check expected properties
   for encoders/decoders and checksums without assuming invalid Python
   semantics.
6. **Error behavior tests** — compare rejection conditions/categories and
   ordering against the oracle; ensure malformed data is not silently treated
   as success where CPython rejects it.
7. **Adversarial/security tests** — malformed data, huge/negative bound
   arithmetic, output guard, long runs of `=`/`\r`, all-byte inputs, option
   extremes; assert deterministic errors/budgets and no crashes/panics.
8. **Benchmark correctness gate (Phase 5)** — every timed workload must first
   match CPython output/error; invalid workloads contribute no performance
   numbers.

## 2. Native Mojo test matrix (planned)

A support module (`test_support.mojo`) is planned to provide hex/byte helpers
and assertion helpers (byte output comparison, error-category assertion).
Proposed test executables/categories (counts will be determined by actual
implementation; not invented here):

- `test_hex.mojo` — encode/decode all 256 bytes, lowercase/uppercase, empty,
  odd/invalid ordering, separator/`bytes_per_sep` positions, C-int range
  error, aliases.
- `test_base64.mojo` — encode lengths/padding/newline; strict/permissive
  decode; exhaustive short-input edge cases; padding matrix; invalid chars;
  non-zero pad bits; error ordering.
- `test_uu.mojo` — encode lengths 0–45, backtick, >45 error; decode length
  formula, zero-fill, truncation, trailing allowed/denied bytes, empty-input
  quirk, all valid/invalid data bytes.
- `test_qp.mojo` — decode escapes/soft breaks/`=\r`/`=` pairing/header/raw
  high bytes; encode all 8 option combos × 256 bytes, trailing/space/tab/
  underscore/istext, lone-dot next-byte map, wrap boundaries, first-newline
  soft-break style, lenient malformed decode.
- `test_crc.mojo` — CRC-32/CRC-HQX reference vectors, empty input, all-256
  bytes, incremental splits, initial values, output ranges, high-bit shift
  boundary.
- `test_safety.mojo` — `MAX_OUTPUT_BYTES` boundary/negative/checked arithmetic,
  `MAX_UU_BYTES`, `bytes_per_sep` overflow boundary, defensive range checks,
  no giant allocations.
- `test_api.mojo` — public exports/compile-time names, default/keyword
  arguments, `hexlify`/`unhexlify` wrappers, constants.

## 3. Golden corpus design (Phase 3)

Generator runs under exact `/usr/bin/python3.12`; schema records oracle version,
executable, generated case count, and deterministic ordering. Categories:

| Category | Required coverage |
|---|---|
| `hex` | all 256 bytes encode; decode valid/mixed case/empty; odd vs invalid ordering; every separator value/position/boundary; C-int boundary; alias equivalence. |
| `base64` | encode sizes 0–10 + 30/33/255/256/1000 + all bytes; newline true/false; decode named cases; 0–8 data × 0–4 padding matrix; all 256-byte strict alphabet map; 256 injected-byte permissive map; 2,801 exhaustive short samples; strict error ordering. |
| `uu` | encode lengths 0–47 default/backtick; single-byte encode map; roundtrip 0–45; decode first-byte length map (all 256); data-char accepted/rejected map; trailing-byte map; truncate/zero-fill; empty quirk; str/non-ASCII errors. |
| `qp` | decode cases for escapes, invalid pairs, truncations, soft breaks (LF/CRLF/CR/x), header underscores, high/NUL, all `=` runs, invalid fallback, trailing; encode all 8 option combinations × 256 bytes; wrap boundary inputs; dot next-byte map; first-newline style cases; trailing/space/tab/header cases. |
| `crc` | CRC-32/CRC-HQX vectors (`empty`, `abc`, `123456789`, all 256 bytes, payload); incremental splits; initial-value cases within typed domain; CPython mask observations recorded separately. |
| `errors` | malformed hex/Base64/UU cases and category mapping; no-malformed-error QP cases documented; size-guard arithmetic cases. |
| `boundaries` | lengths at codec boundaries, padding thresholds, 45/46 UU, 63 UU length, 75/76/77 QP columns, option boundaries. |

Drift check must compare canonical JSON byte-for-byte (`json.dumps(...,
sort_keys=True, ensure_ascii=True)`) and refuse to regenerate on drift unless
explicitly requested.

## 4. Differential harness design (Phase 3)

- **Mojo CLI:** private executable under `tests/python_compat/cli/` accepting
  framed requests (JSON Lines or length-prefixed frames; encode binary inputs
  as hex). Request fields: operation, `data_hex`, option flags, initial CRC for
  checksums. Response: success + output hex/int, or error category + message.
  Bound frame size; malformed frame handling tested.
- **CPython oracle runner:** a helper executed via `/usr/bin/python3.12`,
  enforcing exact version/implementation and calling `binascii` functions with
  equivalent arguments. It must never import Mojo.
- **Runner:** `.venv/bin/python` orchestrates the pinned Mojo binary
  (`.pixi/envs/default/bin/mojo`, `MODULAR_HOME` set) and the oracle; records
  environment metadata and deterministic result ordering.
- **Comparator:** exact success/failure agreement; exact output bytes/ints;
  category mapping agreement (e.g. CPython `binascii.Error` condition →
  expected `alphabet:`/`padding:`/`length:`/`overflow:` category; exact Python
  message text not required). Do not normalize away high bytes, empty outputs,
  padding, or ordering. For QP lenient malformed cases, compare exact output.
- **Reproduction:** each mismatch record includes operation, hex data, options,
  oracle result, Mojo result, category/ordering details; support rerunning one
  case and minimizing input where practical.
- **Unaised/unsupported accounting:** skipped/unsupported/absent functions must
  be counted separately, never as passing compatibility tests. No Python
  exception-class tests for unreachable typed paths should be counted as
  compatibility successes.

## 5. Randomized testing (Phase 3)

Use fixed seeds (values chosen and recorded in Phase 3; do not reuse base64
seeds without recording). Proposed families:

- Binary payloads: lengths 0..4096 (plus boundary/large seeds), deterministic
  patterns (all-zero, all-0xFF, sequential, repeated, pseudo-random fixed seed,
  text/newline-heavy, QP/hex/base64-special chars).
- Malformed encoded inputs: mutations of valid encodings (invalid chars,
  padding/`=` insertions/deletions, whitespace/NUL/high bytes, truncations,
  long `=`/`\r`/`\n` runs).
- Operation coverage: every public function and option combination;
  hex separator/bytes_per_sep matrix; Base64 strict/permissive; QP all 8
  options; CRC incremental splits and initial states.
- Record seed, number of generated payloads, number of operations, accepted vs
  rejected counts, mismatch count; save failing case exactly; do not discard
  failures.

## 6. Round-trip and metamorphic properties

Properties must be valid for CPython semantics and the typed Mojo API:

- `a2b_hex(b2a_hex(data)) == data` for all byte spans; with separator, stripping
  the known single-byte separator restores canonical hex (or use no-sep).
- `a2b_base64(b2a_base64(data, newline=False)) == data` for all byte spans;
  permissive decode of `newline=True` output also equals data (newline ignored).
  Use strict mode only with canonical padded output.
- `a2b_uu(b2a_uu(data, backtick=False)) == data` for lengths 0–45; backtick
  round-trip also equals data.
- QP: choose options where encode/decode is lossless (e.g. `istext=False`,
  header false, no trailing ambiguity; and text-mode newline-preserving cases)
  and verify `a2b_qp(b2a_qp(data, ...)) == data` for all bytes under a recorded
  option matrix; line soft breaks must be removed by decode. Do not claim
  round-trip for option combinations/inputs where CPython semantics differ
  (verify oracle first).
- CRC incremental property:
  `crc32(concat(a,b), crc0) == crc32(b, crc32(a, crc0))` and similarly for
  `crc_hqx`; empty input returns initial state; repeated calls are
  deterministic and do not mutate input.
- Recompilation/reuse: calling a function twice on the same span returns
  identical independent lists; mutating a returned list does not affect a
  later call or the input; no hidden global state.
- Encoding/decoding output length properties (e.g. hex `2n`, Base64 groups) and
  deterministic error-category mapping for known malformed inputs.

## 7. Error and unsupported-syntax testing (Phase 3)

- Verify all malformed cases observed in the Phase 1 probe map to planned
  categories and preserve CPython rejection order (hex odd-before-digit;
  Base64 strict ordering; UU illegal vs trailing; etc.).
- Verify absent historical HQX functions are not exported/stubbed (compile-time
  API check); no silent success for unsupported APIs.
- Verify typed API boundary behaviors documented in
  [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) (no Python exception
  classes, `str`/buffer coercion, or arbitrary-int CRC masking are not claimed
  compatible).

## 8. Adversarial/security testing (Phase 3)

- Checked size arithmetic with `Int`/`MAX_OUTPUT_BYTES` boundaries without
  allocating a 1 GiB buffer; negative sizes; `MAX_UU_BYTES` boundary 45/46;
  `bytes_per_sep` C-int boundaries and overflow error.
- All 256 byte values through every codec/option map (accepted/rejected/errors)
  and long repetitive inputs (`=` runs, `\r`/`\n` mixes, dots, high bytes).
- Malformed CLI frames, truncated requests, repeated malformed requests, and
  deterministic reruns.
- Confirm budget/output errors are distinguishable from normal no-output
  (empty) results; no crashes/panics; errors are deterministic.
- Document difference between logical output-size accounting and real process
  memory; do not claim fixed RSS/ReDoS immunity.

## 9. Unicode policy and table integrity

- `mojo_binascii` is byte-oriented and has **no Unicode tables**; no
  `gen_unicode_tables.py` equivalent is needed. Unicode testing is limited to:
  ensuring bytes 0–255 are processed without UTF-8 interpretation, and
  ensuring the typed Mojo API does not accept Python `str` accidentally.
- CPython ASCII-`str` decode input behavior is recorded in the probe as an
  oracle fact but is an intentional typed API deviation; tests must not count
  Python `str` coercion as required Mojo compatibility.
- No Unicode table generation/drift check applies in Phase 2/3; document that
  explicitly in the Phase 3 result report rather than claiming a Unicode
  matrix.

## 10. Phase 1 validation evidence (already executed)

- CPython probe:
  `/usr/bin/python3.12 libraries/binascii/probes/cpython_behavior_probes.py libraries/binascii/probes/cpython_behavior_results.json`
  → 433,556-byte deterministic JSON (SHA-256
  `6b3d686ae5fb1e84d11f7b6c64af0a1424d3229fc94de0c94b15d8faf2bc3a2f` at the
  time of writing); rerun byte-identical. Includes 2,801 exhaustive short
  Base64 cases (809 ok / 1,992 `Error`, 0 `Incomplete`), 256-value input-type
  matrices, UU length/data/trailing maps, 256-injection Base64 maps, QP 8×256
  single-byte option maps, wrap/dot/soft-break cases, hex separator matrix and
  C-int boundary, CRC vectors/incremental/masking cases.
- Six Mojo feasibility probes under
  [`../probes/mojo/`](../probes/mojo/) compiled and ran (exit 0) with pinned
  Mojo 1.2.0.
- Phase 2 native tests and Phase 3 differential/golden/randomized/metamorphic/
  adversarial counts are **not yet available** and will be recorded only after
  actual execution.
