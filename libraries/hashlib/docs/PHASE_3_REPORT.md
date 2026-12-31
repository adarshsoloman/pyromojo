# Phase 3 report — CPython Differential Testing & Compatibility Validation

## 1. Environment verification

| Component | Verified value |
|---|---|
| Repository branch | `main` |
| Mojo executable | `.pixi/envs/default/bin/mojo` |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` — `3.12.3` (OpenSSL 3.0.13) |
| Python driver | `.venv/bin/python` — `Python 3.13.14` |
| Ruff | `.venv/bin/ruff` — `0.17.4` |
| Pixi CLI | unavailable (`pixi` not found); no Pixi validation claimed |

The oracle driver enforces `sys.implementation.name == "cpython"` and
`sys.version_info[:3] == (3, 12, 3)` before processing any request.

## 2. Testing architecture

All Phase 3 work is under `libraries/hashlib/`:

- `tests/python/cli/hashlib_cli.mojo` — private binary-framed Mojo test CLI.
  It supports legacy new/data operations, metadata, generic fixed/xof and
  BLAKE2 option hashing, incremental chunks, and copy-branch operations.
- `tests/python/differential/protocol.py` — shared length-prefixed binary
  request/response protocol. Digest responses carry raw bytes and lowercase
  hexadecimal output; no binary data is passed through lossy Unicode.
- `tests/python/differential/oracle_driver.py` — CPython 3.12.3-only oracle
  driver using the standard-library `hashlib` module.
- `tests/python/differential/cases.py` — deterministic case corpus and
  randomized case generation.
- `tests/python/differential/run_differential.py` — batched runner, comparator,
  failure preservation, and `results.json` writer.
- `scripts/run_differential.py` — user-facing runner wrapper.
- `scripts/run_official_vectors.py` — independent known-answer vector runner
  that does not depend on CPython at runtime.
- `tests/python/vectors/official_vectors.json` — published vector inputs and
  expected digests with source labels.
- `tests/python/differential/results.json` — machine-readable differential
  results.
- `tests/python/vectors/results.json` — machine-readable known-answer results.

The runner sends identical request frames to both drivers in batches, compares
successful payload bytes exactly, validates internal raw-byte/hex-digest
consistency, checks error category mappings where meaningful, and explicitly
classifies only documented scope/typed deviations. Failure records preserve the
request frame, metadata, and both driver outputs.

## 3. Algorithms tested

All 16 approved algorithms:

MD5, SHA-1, SHA-224, SHA-256, SHA-384, SHA-512, SHA-512/224, SHA-512/256,
SHA3-224, SHA3-256, SHA3-384, SHA3-512, SHAKE-128, SHAKE-256, BLAKE2b, and
BLAKE2s.

Excluded algorithms (`md5-sha1`, `ripemd160`, `sm3`) and excluded APIs
(`pbkdf2_hmac`, `scrypt`, `file_digest`) were not implemented or stubbed.
Host-only algorithm names were tested only as documented rejections/deviations.

## 4. Basic digest test results

All passed:

| Group | Cases | Result |
|---|---:|---|
| Common messages | 208 | 208 passed |
| Single-byte values `0x00`–`0xff` | 4,096 | 4,096 passed |
| Deterministic random binary inputs | 160 | 160 passed |
| 1 MiB deterministic pattern | 16 | 16 passed |
| Metadata (`name`, `digest_size`, `block_size`) | 16 | 16 passed |

Successful generic digest payloads compare both raw digest bytes and
`hexdigest` output against CPython. Common messages include empty, `abc`, `a`,
`message digest`, alphabet/alphanumeric, all 256 byte values, 64 null bytes,
64 `0xff` bytes, repeated bytes, and block-boundary sizes.

## 5. Incremental hashing results

All passed:

- 144 structured incremental plans across 16 algorithms: one update, one-byte
  updates, two-byte updates, irregular chunks, empty updates, block boundary,
  block-minus-one/plus-one, two-block split, and small-update sequences.
- 80 deterministic random incremental-boundary cases across 16 algorithms.

Incremental results were compared as raw bytes and hexadecimal output against
CPython one-shot/incremental results.

## 6. Copy and digest semantics results

- 48 generic copy-branch cases passed across all 16 algorithms.
- Copy before updates, copy after partial updates, independent left/right
  branch updates, and reverse digest order (copy before original) all matched
  CPython.
- 4 additional keyed BLAKE2 copy-branch cases passed.
- The generic response path evaluates both `hexdigest` and `digest` on the
  same object without mutation. Phase 2 native safety tests additionally verify
  repeated-call behavior, post-digest updates, source-input mutation after
  update, and returned-output ownership.

## 7. SHAKE results

- 44 valid SHAKE cases passed for SHAKE-128 and SHAKE-256: lengths `0`, `1`,
  `2`, `4`, `32`, `64`, rate−1, rate, rate+1, two-rate−1, two-rate,
  two-rate+1, `1024`, `65536`, and `1 MiB` across empty/`abc`/random inputs.
- 6 error cases passed: missing length and negative lengths (`-1`, `-2`) for
  both algorithms.
- 4 Mojo-only guard checks passed:
  `MAX_OUTPUT_BYTES + 1` digest requests and
  `MAX_OUTPUT_BYTES // 2 + 1` hexadecimal requests were rejected before
  allocation for both SHAKE variants.

CPython may attempt very large allocations for oversized SHAKE requests; the
Mojo-only guard checks were therefore not sent to CPython. The exact allowed
`1 GiB` boundary was not allocated in tests because of its resource cost; the
guard rejection behavior above the logical boundary is verified.

## 8. BLAKE2 parameter-matrix results

All 257 BLAKE2 differential cases passed:

| Group | Cases | Coverage |
|---|---:|---|
| Parameter matrix | 144 | Default, digest sizes, empty/one/max key, salt, person, fanout, depth, leaf size, node offset max for b/s, node depth, inner size, last_node, combined, tree, max-all |
| Keyed block/boundary and copy | 18 | Empty/abc, block±1, multi-block, incremental keyed, keyed copy branches |
| Deterministic random valid combinations | 60 | 30 per algorithm with random valid parameters and messages |
| Invalid parameter validation | 35 | Range and overflow errors for both algorithms |

Typed deviations retained: `node_offset` is `UInt64` and `last_node` is `Bool`;
negative `node_offset` and BLAKE2b values above `2^64-1` are not representable
and are recorded as documented deviations rather than runtime coercions.

## 9. Constructor and alias compatibility

- 92 constructor/alias cases passed, including all accepted alias forms for
  the 16 supported algorithms, `new(name, data)`, canonical metadata, and
  `algorithms_guaranteed` parity.
- 16 rejected-name cases produced the expected error category mapping.
- 8 host-only names (`md5-sha1` variants, `ripemd160` variants, `sm3` variants)
  were recorded as explicit expected deviations: CPython on this host accepts
  them through OpenSSL, while PyroMojo v0.1.0 rejects them with `algorithm:`.
- `algorithms_available` was recorded as an expected scope deviation: CPython's
  set equals the 16 Mojo names plus `md5-sha1`, `ripemd160`, and `sm3`.

## 10. Error behaviour comparison

Error category comparisons passed for:

- 14 fixed-output digest-with-length cases (`TypeError` vs `value:`).
- 6 SHAKE missing/negative length cases (`TypeError`/`SystemError`/`MemoryError`
  quirks vs `length:`).
- 35 BLAKE2 validation cases (`ValueError`/`OverflowError` vs `value:`/`overflow:`).
- 16 rejected algorithm-name cases (`ValueError`/`TypeError` vs `algorithm:`).

Mojo reports deterministic `Error` categories rather than Python exception
classes; these are documented typed deviations.

## 11. Deterministic randomized testing results

Fixed documented seeds:

| Family | Seed | Cases | Result |
|---|---:|---:|---|
| Basic random inputs | `0x5EED2026` | 160 | All passed |
| Random incremental boundaries | `0x1AC2026` | 80 | All passed |
| Random valid BLAKE2 parameters | `0xB2A2026` | 60 | All passed |

Inputs are binary `random.Random(seed).randbytes(...)` data; BLAKE2 parameter
values are generated deterministically from the same recorded seed. The results
file records seed, algorithm, input length, parameter metadata, and input
fingerprint for each case.

## 12. Official vector verification

`tests/python/vectors/official_vectors.json` contains **59** known-answer
vectors with published-input source labels:

- RFC 1321 MD5 vectors: 7.
- FIPS 180-4 SHA-1/SHA-2 (including SHA-512/t variants): 26.
- FIPS 202 SHA-3: 16.
- FIPS 202 SHAKE: 4.
- RFC 7693 BLAKE2b/BLAKE2s (including keyed construction cases cross-checked
  with CPython): 6.

The independent known-answer runner passed **59/59** vectors with both raw
bytes and lowercase hex output checked.

## 13. Mismatches discovered

- No production Mojo algorithm mismatches were found.
- One differential harness defect was discovered in the first run:
  `oracle_driver.py` called `hashlib.algorithms_guaranteed()` and
  `hashlib.algorithms_available()` as functions, but CPython 3.12.3 exposes
  them as sets. Both algorithm-list cases failed with a harness `TypeError`
  (`'set' object is not callable`).
- The oracle driver was corrected to read the sets directly; the complete
  5,190-case differential suite was rerun and produced zero failures.

## 14. Fixes applied

- Fixed `tests/python/differential/oracle_driver.py` algorithm-list handling.
- No production `mojo_hashlib` files were modified during Phase 3.
- No regression production changes were required.

## 15. Outstanding deviations and limitations

Documented intentional compatibility deviations:

- Host-only `md5-sha1`, `ripemd160`, `sm3` omitted from the approved scope.
- `algorithms_available` returns 16 native names rather than CPython's 19.
- `MAX_OUTPUT_BYTES` logical SHAKE/hex guard; exact 1 GiB allocation boundary
  was not exercised to avoid resource-heavy allocation.
- Mojo deterministic error categories replace Python exception identities.
- Only `Span[UInt8, _]` inputs; Python `str`, non-contiguous memoryview, and
  arbitrary buffer-protocol objects are not representable.
- BLAKE2 `node_offset` is `UInt64`; negative offsets and BLAKE2b values above
  `2^64-1` are not representable.
- BLAKE2 `last_node` is `Bool` instead of Python truthiness.
- `new()` does not accept dynamic BLAKE2 keyword arguments; parameterized BLAKE2
  uses typed option structs.
- `usedforsecurity` is a typed no-op; no FIPS provider mode.
- `pbkdf2_hmac`, `scrypt`, and `file_digest` remain excluded/deferred.

## 16. Complete test totals

| Suite | Result |
|---|---:|
| Native Mojo tests | 44 passed, 0 failed |
| Python smoke tests | 4 passed, 0 failed |
| Differential corpus | 5,190 total: 5,181 passed, 9 expected deviations, 0 failed |
| Mojo-only SHAKE guard checks | 4 passed, 0 failed |
| Official known-answer vectors | 59 passed, 0 failed |

Differential group totals are preserved in
`tests/python/differential/results.json`; known-answer details are preserved in
`tests/python/vectors/results.json`.

## 17. Exact commands used

```bash
MODULAR_HOME=.pixi/envs/default/share/max .pixi/envs/default/bin/mojo --version
/usr/bin/python3.12 --version
.venv/bin/python --version
.venv/bin/ruff --version
.venv/bin/python libraries/hashlib/tests/run_tests.py
.venv/bin/python libraries/hashlib/scripts/run_differential.py
.venv/bin/python libraries/hashlib/scripts/run_official_vectors.py
.venv/bin/python -m pytest -q libraries/hashlib/tests/python
.venv/bin/ruff check libraries/hashlib
.venv/bin/ruff format --check libraries/hashlib
.venv/bin/python -m compileall -q libraries/hashlib
.venv/bin/python libraries/hashlib/scripts/validate_artifacts.py
/usr/bin/python3.12 libraries/hashlib/python_reference/cpython_behavior_probes.py --check
.venv/bin/python libraries/hashlib/probes/run_probes.py --check
git --no-pager diff --check
git --no-pager status --short --untracked-files=all
```

## 18. Final Git status

Only untracked `libraries/hashlib/` files are present; no root files, other
libraries, commits, tags, or remotes were modified. No commit, push, tag, or
release was created.
