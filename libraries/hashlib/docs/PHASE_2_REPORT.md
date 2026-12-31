# Phase 2 report — Native Mojo Implementation (`mojo_hashlib` v0.1.0)

## 1. Environment verification

| Component | Verified value |
|---|---|
| Repository branch | `main` |
| Mojo executable | `.pixi/envs/default/bin/mojo` |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` |
| CPython version | `3.12.3` (OpenSSL 3.0.13) |
| Python driver | `.venv/bin/python` (`Python 3.13.14`) |
| Ruff | `.venv/bin/ruff` (`0.17.4`) |
| Pixi CLI | unavailable (`pixi` not found); no Pixi validation claimed |

The pinned Mojo compiler and CPython 3.12.3 oracle were used for all builds and
checks. The older system Mojo executable was not used.

## 2. Implemented algorithms

All 16 approved algorithms are implemented natively in Mojo with no OpenSSL,
FFI, Python runtime, or copied third-party cryptographic implementation source:

- MD5.
- SHA-1.
- SHA-224, SHA-256, SHA-384, SHA-512.
- SHA-512/224 and SHA-512/256 (available through `new()` and
  `algorithms_available()`).
- SHA3-224, SHA3-256, SHA3-384, SHA3-512.
- SHAKE-128, SHAKE-256.
- BLAKE2b, BLAKE2s with full approved parameter support.

All implemented algorithms produce matching digests for the recorded CPython
3.12.3 vectors and standard published vectors used in the native tests.

## 3. Module structure

Created:

```text
libraries/hashlib/mojo/mojo_hashlib/
├── __init__.mojo
├── common.mojo
├── state.mojo
├── md5.mojo
├── sha1.mojo
├── sha2.mojo
├── sha3.mojo
├── blake2.mojo
└── hash.mojo
```

`state.mojo` is the documented structural addition to the Phase 1 proposal. It
defines the internal fixed-size `HashState` value type shared by algorithm
modules and wrapped by the public `Hash` struct. This avoids Mojo 1.2.0
redefinition limitations while keeping algorithm implementations isolated.

## 4. Public API implementation

Implemented and exported through `mojo_hashlib/__init__.mojo`:

- `Hash` with `update`, `digest`, `hexdigest`, `copy`, `name`,
  `digest_size`, and `block_size`.
- Constructors: `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha512`,
  `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`, `shake_128`, `shake_256`,
  `blake2b`, `blake2s`.
- `new(name)` and `new(name, data)` with an explicit CPython-compatible alias
  table.
- `algorithms_guaranteed()` (14 names) and `algorithms_available()` (16 names).
- `Blake2bOptions` and `Blake2sOptions` with `set_key`, `set_salt`, and
  `set_person` span-copy helpers.
- Constants `MAX_OUTPUT_BYTES` and the BLAKE2 limit constants.

`sha512_224` and `sha512_256` are intentionally not module-level constructors,
matching the accepted scope; they are reachable through `new()`.

## 5. Hash state architecture

`HashState` provides fixed-size storage with value semantics:

- `state32: StaticTuple[UInt32, 16]`.
- `state64: StaticTuple[UInt64, 25]`.
- `buffer: StaticTuple[UInt8, 168]`.
- Algorithm tag, XOF flag, digest/block sizes, buffer length, low/high byte
  counters, and BLAKE2 `last_node` flag.

`HashState.copy()` copies all fields explicitly. `Hash.copy()` copies metadata
and calls `HashState.copy()`. No state field holds a pointer or reference into
caller input.

## 6. Incremental processing

- `Hash.update()` accepts arbitrary `Span[UInt8, _]` input, including empty
  spans, and dispatches to the algorithm-specific update path.
- Input bytes are copied into the fixed block buffer; full blocks are
  compressed/absorbed immediately. No input-sized allocation is performed and
  no input span is retained.
- MD5, SHA-1, and SHA-2 use byte counters with carry into the high word; SHA-2
  length packing follows 64-bit or 128-bit width as required.
- SHA-3/SHAKE absorb by rate; BLAKE2 uses the block size and BLAKE2 counter
  rules, including pending key blocks.
- Native tests verify one-shot versus incremental equality for all families,
  including empty updates and block-boundary splits.

## 7. Digest and copy semantics

- `digest()` and `hexdigest()` operate on a copied `HashState`; they do not
  mutate the original object.
- Repeated digest calls are deterministic.
- `hexdigest()` returns lowercase ASCII hexadecimal.
- Updates after digest generation continue from the unchanged state.
- `copy()` returns an independent hash object; updating original and copy
  separately matches fresh one-shot hashes of each branch.
- Outputs are owned `List[UInt8]` / `String`; mutating a returned digest list
  does not change subsequent digests.

## 8. SHAKE implementation

- Keccak-f[1600] permutation implemented with explicit lane ordering, rotation
  constants, round constants, and SHAKE domain suffix `0x1F`.
- `digest(length)` and `hexdigest(length)` require an explicit non-negative
  length. `-1` (omitted) raises `length: digest length required for XOF`; other
  negative lengths raise `length: negative digest length`.
- `MAX_OUTPUT_BYTES = 1073741824` is checked before allocation; `hexdigest()`
  also guards the `2 * length` expansion.
- Native tests cover lengths `0`, `1`, `2`, `4`, `32`, `64`, `136`, `168`, and
  `200` (including multi-rate squeeze), state invariance, incremental use, and
  copy independence.

## 9. BLAKE2 implementation

- Full BLAKE2b and BLAKE2s compression, parameter-block construction, IVs,
  round schedule, counters, finalization flag, digest truncation, and keyed
  first-block handling.
- Options support `digest_size`, `key`, `salt`, `person`, `fanout`, `depth`,
  `leaf_size`, `node_offset`, `node_depth`, `inner_size`, and `last_node`.
- Validation follows the documented CPython-compatible ranges and deterministic
  `value:` / `overflow:` categories.
- Documented typed deviations: `node_offset` is `UInt64` (negative values are
  not representable), `last_node` is `Bool`, and numeric fields are typed `Int`.
- Key/salt/person helpers copy caller spans into owned option lists. Pending
  keyed blocks and finalization clear temporary state block bytes as
  best-effort hygiene; no secure-erasure guarantee is claimed.
- Native tests cover default vectors, every recorded parameter configuration,
  keyed empty/abc, keyed block boundaries, key input mutation after `set_key`,
  keyed incremental hashing, and copy branching.

## 10. Error model

Implemented deterministic `Error` categories:

- `algorithm:` — unsupported `new()` name.
- `value:` — invalid BLAKE2 scalar values and fixed/XOF digest-length misuse.
- `overflow:` — oversized digest size, leaf size, or BLAKE2s node offset.
- `length:` — missing/negative SHAKE length.
- `size:` — SHAKE or hex output above `MAX_OUTPUT_BYTES`.
- `buffer:` — defensive invalid internal algorithm guard.

No Python exception classes are exported. See [`ERRORS.md`](ERRORS.md).

## 11. Native test results

Executed with:

```bash
.venv/bin/python libraries/hashlib/tests/run_tests.py
```

Result: **44 native tests passed, 0 failed, 0 skipped** across 7 native test
modules:

| Native test module | Tests |
|---|---:|
| `test_md5` | 3 |
| `test_sha1` | 3 |
| `test_sha2` | 10 |
| `test_sha3` | 9 |
| `test_blake2` | 8 |
| `test_api` | 7 |
| `test_safety` | 4 |
| **Total** | **44** |

Coverage includes all 16 algorithms, 256 single-byte aggregates for every
algorithm, standard/CPython vectors, 1 MiB inputs, incremental/copy semantics,
SHAKE lengths and guards, BLAKE2 parameters/keyed mode, API aliases/metadata,
input immutability, and output ownership.

## 12. Python smoke-test results

Executed through the private framed CLI built from native Mojo with the pinned
compiler.

Result: **4 Python smoke tests passed, 0 failed** (`pytest -q`).

Smoke tests cover all 14 module-level fixed algorithms plus the two SHA-512
variants through `new()`, incremental hashing, SHAKE lengths, error categories,
and algorithm listings. They do not replace Phase 3 differential validation.

## 13. Standard vector results

- RFC 1321 / standard MD5 vectors: matched.
- FIPS 180-4 SHA-1 and SHA-2 family vectors: matched, including SHA-512/224 and
  SHA-512/256.
- FIPS 202 SHA-3 and SHAKE vectors: matched across fixed and multi-rate output.
- RFC 7693 BLAKE2b/BLAKE2s vectors and recorded parameterized/tree/keyed
  configurations: matched.
- Recorded CPython 3.12.3 vectors for empty, `abc`, `message digest`,
  alphabet/alphanumeric, all bytes `0x00`–`0xFF`, 64 zeros, 64 `0xff`, and
  1 MiB deterministic patterns: matched for all tested algorithms.
- All 256 single-byte aggregate checks per algorithm matched the recorded
  CPython aggregates.

## 14. Documentation changes

Updated living documentation to match the implementation:

- `README.md`.
- `docs/API_SCOPE.md`.
- `docs/ARCHITECTURE.md`.
- `docs/COMPATIBILITY_MATRIX.md`.
- `docs/ERRORS.md`.
- `docs/SECURITY_ANALYSIS.md`.

Created this `docs/PHASE_2_REPORT.md`. The accepted
`docs/PHASE_1_REPORT.md` and Phase 1 probe artifacts were preserved.

## 15. Files created or modified

Production:

- `libraries/hashlib/mojo/mojo_hashlib/common.mojo`
- `libraries/hashlib/mojo/mojo_hashlib/state.mojo`
- `libraries/hashlib/mojo/mojo_hashlib/md5.mojo`
- `libraries/hashlib/mojo/mojo_hashlib/sha1.mojo`
- `libraries/hashlib/mojo/mojo_hashlib/sha2.mojo`
- `libraries/hashlib/mojo/mojo_hashlib/sha3.mojo`
- `libraries/hashlib/mojo/mojo_hashlib/blake2.mojo`
- `libraries/hashlib/mojo/mojo_hashlib/hash.mojo`
- `libraries/hashlib/mojo/mojo_hashlib/__init__.mojo`

Tests:

- `libraries/hashlib/tests/run_tests.py`
- `libraries/hashlib/tests/mojo/test_support.mojo`
- `libraries/hashlib/tests/mojo/test_md5.mojo`
- `libraries/hashlib/tests/mojo/test_sha1.mojo`
- `libraries/hashlib/tests/mojo/test_sha2.mojo`
- `libraries/hashlib/tests/mojo/test_sha3.mojo`
- `libraries/hashlib/tests/mojo/test_blake2.mojo`
- `libraries/hashlib/tests/mojo/test_api.mojo`
- `libraries/hashlib/tests/mojo/test_safety.mojo`
- `libraries/hashlib/tests/python/cli/hashlib_cli.mojo`
- `libraries/hashlib/tests/python/smoke_support.py`
- `libraries/hashlib/tests/python/conftest.py`
- `libraries/hashlib/tests/python/test_smoke.py`

Documentation:

- `libraries/hashlib/README.md` (updated)
- `libraries/hashlib/docs/API_SCOPE.md` (updated)
- `libraries/hashlib/docs/ARCHITECTURE.md` (updated)
- `libraries/hashlib/docs/COMPATIBILITY_MATRIX.md` (updated)
- `libraries/hashlib/docs/ERRORS.md` (updated)
- `libraries/hashlib/docs/SECURITY_ANALYSIS.md` (updated)
- `libraries/hashlib/docs/PHASE_2_REPORT.md` (created)

Phase 1 probe and reference files were preserved.

## 16. Tooling and artifact validation

Results after the final production/test/doc edits:

- `.venv/bin/ruff check libraries/hashlib` — passed.
- `.venv/bin/ruff format --check libraries/hashlib` — 15 files already formatted.
- `.venv/bin/python -m compileall -q libraries/hashlib` — passed.
- JSON parsing — both `mojo_probe_results.json` and
  `hashlib_behavior_results.json` parsed successfully.
- TOML parsing — root `pixi.toml` and `libraries/binascii/pixi.toml` parsed
  successfully; no hashlib TOML was added.
- Markdown local-link validation — passed for `libraries/hashlib` docs.
- `git diff --check` — clean.
- Phase 1 oracle/probe checks — `cpython_behavior_probes.py --check` and
  `probes/run_probes.py --check` both reported that stored results match.

## 17. Known limitations

- `pbkdf2_hmac`, `scrypt`, and `file_digest` are not implemented.
- `md5-sha1`, `ripemd160`, and `sm3` are not implemented.
- Python `str`, non-contiguous buffers, and Python exception identity are not
  reproduced; typed `Span[UInt8, _]` and Mojo `Error` categories are used.
- BLAKE2 `node_offset` is `UInt64` and `last_node` is `Bool` (typed deviations).
- No constant-time claim, FIPS validation, or secure-erasure guarantee.
- Full live differential testing is Phase 3 work; Phase 2 validation is
  vector/record-based native testing plus a lightweight Python smoke suite.
- Pixi CLI is unavailable on this host, so no Pixi validation was performed.

## 18. Git status

Only `libraries/hashlib/` appears as untracked in the working tree. Root files
and other libraries were not modified. No commit, tag, or push was performed.
