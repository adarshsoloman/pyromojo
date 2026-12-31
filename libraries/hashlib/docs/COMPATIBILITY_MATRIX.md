# Compatibility matrix — `hashlib` v0.1.0 (Phase 4 reviewed)

Oracle: **CPython 3.12.3** (`/usr/bin/python3.12`, OpenSSL 3.0.13, FIPS mode 0)
on Linux x86-64. Implementation target: **Mojo 1.2.0 (`2016d0cd`)**.

Status labels:

- **Verified CPython** — recorded in
  [`../python_reference/results/hashlib_behavior_results.json`](../python_reference/results/hashlib_behavior_results.json).
- **Implemented** — native Mojo code exists and is covered by native, smoke,
  and Phase 3 differential tests.
- **Typed deviation** — intentional difference from Python's dynamic API.
- **Deferred/excluded** — outside v0.1.0.

The implementation was validated by the Phase 3 CPython 3.12.3 differential
suite (5,190 cases: 5,181 passed, 9 documented expected deviations, 0 failed)
and by 59 independent known-answer vectors. See
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md) for the evidence and documented scope
differences.

## 1. Algorithm availability and metadata

Host CPython `algorithms_available` (19): `blake2b`, `blake2s`, `md5`,
`md5-sha1`, `ripemd160`, `sha1`, `sha224`, `sha256`, `sha384`, `sha3_224`,
`sha3_256`, `sha3_384`, `sha3_512`, `sha512`, `sha512_224`, `sha512_256`,
`shake_128`, `shake_256`, `sm3`.

Host CPython `algorithms_guaranteed` (14): `blake2b`, `blake2s`, `md5`,
`sha1`, `sha224`, `sha256`, `sha384`, `sha3_224`, `sha3_256`, `sha3_384`,
`sha3_512`, `sha512`, `shake_128`, `shake_256`.

Mojo sets:

- `algorithms_guaranteed()` returns the same 14 canonical names as a fresh
  sorted `List[String]`.
- `algorithms_available()` returns 16 names: the 14 above plus `sha512_224` and
  `sha512_256`. The three CPython host-only names `md5-sha1`, `ripemd160`, and
  `sm3` are not stubbed.

| Algorithm | `digest_size` | `block_size` | CPython status | Mojo v0.1.0 |
|---|---:|---:|---|---|
| `md5` | 16 | 64 | guaranteed | **Implemented** (legacy) |
| `sha1` | 20 | 64 | guaranteed | **Implemented** (legacy) |
| `sha224` | 28 | 64 | guaranteed | **Implemented** |
| `sha256` | 32 | 64 | guaranteed | **Implemented** |
| `sha384` | 48 | 128 | guaranteed | **Implemented** |
| `sha512` | 64 | 128 | guaranteed | **Implemented** |
| `sha512_224` | 28 | 128 | host-only available | **Implemented** via `new`/available |
| `sha512_256` | 32 | 128 | host-only available | **Implemented** via `new`/available |
| `sha3_224` | 28 | 144 | guaranteed | **Implemented** |
| `sha3_256` | 32 | 136 | guaranteed | **Implemented** |
| `sha3_384` | 48 | 104 | guaranteed | **Implemented** |
| `sha3_512` | 64 | 72 | guaranteed | **Implemented** |
| `shake_128` | 0 | 168 | guaranteed XOF | **Implemented** |
| `shake_256` | 0 | 136 | guaranteed XOF | **Implemented** |
| `blake2b` | 64 default | 128 | guaranteed | **Implemented** with parameters |
| `blake2s` | 32 default | 64 | guaranteed | **Implemented** with parameters |
| `md5-sha1` | 36 | 64 | host-only | **Deferred** |
| `ripemd160` | 20 | 64 | host-only | **Deferred** |
| `sm3` | 32 | 64 | host-only | **Deferred** |

CPython exposes `name`, `digest_size`, `block_size`, `update`, `digest`,
`hexdigest`, and `copy`; BLAKE2 also exposes `MAX_DIGEST_SIZE`,
`MAX_KEY_SIZE`, `SALT_SIZE`, and `PERSON_SIZE`. Mojo `Hash` implements the
method/field subset above and exports BLAKE2 limits as public constants. Mojo
fields are mutable by language convention, unlike CPython read-only attributes;
callers must treat metadata as read-only.

Empty-input vectors are covered in the native tests, including:
`md5` `d41d8cd98f00b204e9800998ecf8427e`,
`sha256` `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`,
and `blake2s` `69217a3079908094e11121d042354a7c1f55b6482ca1a51e1b250dfd1ed0eef9`.

## 2. Constructors and input types

CPython signatures:

- `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha512`, `sha3_224`,
  `sha3_256`, `sha3_384`, `sha3_512`, `shake_128`, `shake_256`:
  `(string=b'', *, usedforsecurity=True)`.
- `blake2b(data=b'', /, *, digest_size=64, key=b'', salt=b'', person=b'',
  fanout=1, depth=1, leaf_size=0, node_offset=0, node_depth=0, inner_size=0,
  last_node=False, usedforsecurity=True)`.
- `blake2s` has the same options with BLAKE2s defaults/limits.
- `new(name, data=b'', **kwargs)`.

Mojo implementation:

- Each fixed/SHAKE constructor has an empty and a data overload accepting
  `Span[UInt8, _]` and keyword-only `usedforsecurity: Bool = True`.
- BLAKE2 has empty/data overloads and options/data-options overloads using
  `Blake2bOptions`/`Blake2sOptions`. Binary key/salt/person fields are copied
  by `set_key`/`set_salt`/`set_person`.
- `node_offset` is `UInt64`; negative offsets are not representable.
- `last_node` is `Bool`; Python truthiness coercion is not reproduced.

CPython buffer observations (implemented as typed `Span[UInt8, _]`):

| Input | CPython | Mojo |
|---|---|---|
| `bytes`, `bytearray`, contiguous `memoryview`, `array('B')` | accepted | represented by `Span[UInt8, _]` |
| non-contiguous memoryview | `BufferError` | not representable by contiguous `Span` |
| `str` | `TypeError` | not accepted; caller supplies bytes explicitly |
| `int`, `None`, `list` | `TypeError` | compile-time type rejection |

CPython consumes buffer contents at constructor/`update` time; mutating a
caller buffer afterward does not affect already-consumed input. Mojo copies
input into fixed state during the call and retains no span, verified by native
mutation tests.

## 3. Incremental hashing, digest, and copy

Verified CPython behavior:

- One-shot and incremental updates match across empty updates, one-byte splits,
  block boundaries, block±1 splits, two-block splits, and byte-by-byte updates.
- `digest()` and `hexdigest()` are repeatable, do not mutate state, and
  `hexdigest()` is lowercase hex of `digest()`.
- Empty updates are accepted; updating after digest finalization matches hashing
  the concatenated message.
- `copy()` returns independent state; updating original and copy separately
  matches fresh hashes of each branch.

Mojo implementation is covered by native tests for these behaviors across the
implemented algorithm families, including keyed BLAKE2 copies, SHAKE state
invariance, input mutation after update, and output-list ownership.

## 4. SHAKE/XOF

CPython behavior (`shake_128` block 168, `shake_256` block 136):

- `digest_size == 0`; `digest(length)` and `hexdigest(length)` require an
  explicit non-negative integer length.
- Tested lengths `0, 1, 2, 4, 32, 64, 136, 168, 200` produce deterministic
  output and do not change state.
- Missing length raises `TypeError`; negative length produces CPython
  `SystemError`/`MemoryError` quirks; non-integer length raises `TypeError`.
- CPython can attempt very large allocations; Mojo deliberately applies
  `MAX_OUTPUT_BYTES`.

Mojo implementation:

- `digest(length=-1)` / `hexdigest(length=-1)` use `-1` as “not supplied”.
- Missing length (`-1`) raises `length: digest length required for XOF`.
- Other negative lengths raise `length: negative digest length`.
- Output above `MAX_OUTPUT_BYTES` raises `size:` before allocation; hexdigest
  guards `2 * length`.
- Lengths `0`, small lengths, rate boundaries, multi-rate lengths, and `b"abc"`
  reference vectors are covered natively. State remains unchanged after digest.

## 5. BLAKE2 parameters

CPython valid ranges and observed errors:

| Parameter | BLAKE2b | BLAKE2s | CPython invalid behavior |
|---|---|---|---|
| `digest_size` | 1..64, default 64 | 1..32, default 32 | range `ValueError`; huge int `OverflowError` |
| `key` | 0..64 bytes | 0..32 bytes | too long `ValueError` |
| `salt` | 0..16 bytes | 0..8 bytes | too long `ValueError` |
| `person` | 0..16 bytes | 0..8 bytes | too long `ValueError` |
| `fanout` | 0..255, default 1 | same | out of range `ValueError` |
| `depth` | 1..255, default 1 | same | out of range `ValueError` |
| `leaf_size` | 0..2^32−1, default 0 | same | huge `OverflowError`; negative `ValueError` |
| `node_offset` | 0..2^64−1, default 0 | 0..2^48−1, default 0 | beyond max `OverflowError` |
| `node_depth` | 0..255, default 0 | same | out of range `ValueError` |
| `inner_size` | 0..64, default 0 | 0..32, default 0 | out of range `ValueError` |
| `last_node` | bool, default False | same | CPython truthiness |

Mojo implementation supports every listed parameter through `Blake2bOptions`
and `Blake2sOptions`. Range validation happens before state initialization and
raises `value:` or `overflow:` categories. Recorded CPython vectors for default,
digest size, key, salt, person, combined options, tree options, keyed empty,
keyed `abc`, keyed block boundaries, and incremental keyed copies are covered by
native tests. BLAKE2 key material is copied into owned option and state storage;
temporary state blocks are cleared best-effort after compression/finalization.

## 6. `new()` aliases

Accepted aliases are implemented as an explicit tested table (see
[`API_SCOPE.md`](API_SCOPE.md) §4.5). Examples matching CPython:

- `md5`, `MD5`, `Md5`.
- `sha1`, `SHA1`, `Sha1`, `sha-1`, `SHA-1`, `Sha-1`.
- `sha224`/`sha256`/`sha384`/`sha512` case and hyphen variants.
- `sha512_224`, `SHA512_224`, `sha512-224`, `SHA512-224`, `Sha512-224` (and
  `256`).
- `sha3_224`, `sha3-224`, `SHA3-224`, `Sha3-224` (and other digest sizes).
- `shake_128`, `shake-128`, `SHAKE-128`, `SHAKE128`, `shake128`, `Shake128`,
  `Shake-128` (and `256`).
- Only lowercase `blake2b` and `blake2s`.

Rejected examples matching observed CPython behavior: empty name, `unknown`,
`sha_256`, `sha 256`, `sha512/224`, `SHA3_224`, `SHA3_512`, `SHAKE_128`,
`BLAKE2B`, `BLAKE2s`, `blake2S`, and unsupported host names `md5-sha1`,
`ripemd160`, `sm3`. Errors use `algorithm: unsupported hash type ...`.

`new()` supports BLAKE2 with default parameters only; parameterized BLAKE2 uses
the dedicated typed options constructors because Mojo has no dynamic `**kwargs`
forwarding. `new()` accepts optional initial data as a second positional
argument, not Python keyword `data=...`.

## 7. `usedforsecurity`

CPython accepts keyword-only `usedforsecurity`; on the recorded non-FIPS host
all tested values produce identical digests. Mojo provides typed keyword-only
`usedforsecurity: Bool = True` on constructors and `new()` as a documented
no-op. No FIPS/provider mode exists.

## 8. Deferred and excluded KDF/file APIs

`pbkdf2_hmac`, `scrypt`, and `file_digest` remain deferred/excluded from v0.1.0.
Their observed CPython behavior remains recorded in the Phase 1 JSON and
documentation; no public stubs are provided.

## 9. Error mapping

| Condition | CPython | Implemented Mojo |
|---|---|---|
| Unknown/empty algorithm name | `ValueError` | `algorithm: unsupported hash type ...` |
| BLAKE2 range error | `ValueError` | `value: ...` |
| BLAKE2 integer overflow | `OverflowError` | `overflow: ...` |
| BLAKE2 oversized digest size | `OverflowError` for 2^32 | `overflow:` above `2147483647`; otherwise `value:` |
| SHAKE missing length | `TypeError` | `length: digest length required for XOF` |
| SHAKE negative length | `SystemError`/`MemoryError` quirk | `length: negative digest length` |
| Fixed digest given explicit length | Python arity `TypeError` | `value: digest length is only valid for XOF algorithms` |
| SHAKE/hex output > guard | CPython may allocate | `size: requested digest output exceeds 1073741824 bytes` |
| Non-buffer/`str` input | `TypeError` | compile-time typed rejection / not accepted |
| Non-contiguous memoryview | `BufferError` | not representable by `Span` |
| `usedforsecurity` non-bool | Python truthiness / error | typed `Bool` only |
| PBKDF2/scrypt/file_digest errors | various | deferred/excluded (no implementation) |
