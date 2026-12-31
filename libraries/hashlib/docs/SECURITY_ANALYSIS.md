# Security analysis — `hashlib` v0.1.0 (Phase 4 reviewed)

`mojo_hashlib` contains native Mojo implementations of the v0.1.0 digest
algorithms. This document records algorithm security status, implementation
boundaries, and the limits of claims that can be made.

## 1. Algorithm security status

| Algorithm | Status / guidance | v0.1.0 treatment |
|---|---|---|
| MD5 | Collision-broken; unsuitable for new security-sensitive designs (RFC 6151) | Implemented for compatibility; documented legacy |
| SHA-1 | Collision-broken; legacy | Implemented for compatibility; documented legacy |
| MD5-SHA1 | Combined legacy fingerprint; collision-broken via MD5 | Deferred (host/OpenSSL-only) |
| SHA-224 / SHA-256 | SHA-2 family; approved for general use | Implemented |
| SHA-384 / SHA-512 | SHA-2 family; approved for general use | Implemented |
| SHA-512/224, SHA-512/256 | Standard FIPS 180-4 truncated SHA-512 variants | Implemented via `new()` |
| SHA3-224/256/384/512 | Keccak sponge standard; approved for general use | Implemented |
| SHAKE-128/256 | Standard XOFs; approved for general use | Implemented with explicit length |
| BLAKE2b / BLAKE2s | Modern hash/MAC family; keyed mode is a MAC, not a password KDF | Implemented with parameter support |
| RIPEMD-160 | Legacy 160-bit hash; host/OpenSSL-dependent | Deferred |
| SM3 | Chinese national standard; host/OpenSSL-dependent | Deferred |

Matching reference vectors establishes **compatibility and correctness for the
tested inputs**, not security suitability. MD5 and SHA-1 are legacy
compatibility algorithms and must not be advertised for new security-sensitive
designs.

## 2. Correctness validation

- Native tests cover recorded CPython 3.12.3 vectors for all 16 supported
  algorithms: empty, `abc`, `message digest`, alphabet/alphanumeric messages,
  all bytes `0x00`–`0xFF`, 64 zero bytes, 64 `0xff` bytes, and 1 MiB
  deterministic patterns for representative algorithms/all families.
- Exhaustive single-byte coverage over all 256 byte values is checked for all
  16 algorithms using the recorded CPython aggregate digest.
- Incremental updates are tested against one-shot hashing, including empty
  updates, block boundaries, and multi-block data sizes.
- Copy independence, digest stability, update-after-digest, input mutation
  after `update`, and output-list ownership are tested.
- SHAKE output is tested at zero length, small lengths, rate boundaries,
  multi-rate lengths, and the `MAX_OUTPUT_BYTES` guard.
- BLAKE2 tests cover default, digest size, key, salt, person, combined
  parameters, tree parameters, keyed empty/abc, keyed block boundaries, key
  buffer copying, keyed incremental hashing, and copy branching.
- Phase 3 completed live differential validation against CPython 3.12.3:
  5,190 cases with 5,181 passed, 9 documented expected deviations, and 0
  failures, plus 59 independent known-answer vectors and 4 Mojo-only SHAKE
  guard checks. See [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md).

## 3. Key handling and memory ownership

- Inputs are borrowed `Span[UInt8, _]`; no span escapes `update()` or a
  constructor. Outputs are owned `List[UInt8]`, and `hexdigest()` returns an
  owned `String`.
- `Hash` contains fixed-size `HashState` storage and no pointers into caller
  buffers. `copy()` explicitly copies all state and buffer bytes, so branches do
  not alias mutable state.
- BLAKE2 `key`, `salt`, and `person` are copied into owned option
  `List[UInt8]` fields by `set_key`/`set_salt`/`set_person`, then copied into
  the initialization block. Caller spans are not retained; native tests mutate
  the caller key buffer after `set_key` and confirm the digest is unchanged.
- **Best-effort clearing:** when a pending keyed BLAKE2 block is compressed
  during `update()`, the remaining temporary block bytes are cleared before new
  message data is buffered. BLAKE2 finalization clears the cloned block buffer
  after compression. These are best-effort hygiene measures.
- **Not guaranteed:** no secure-erasure guarantee, memory locking, or protection
  against compiler/OS copies is claimed. `Blake2*Options.key` remains owned by
  the caller's options value; the original `Hash` object retains key-derived
  state and a pending key block until it is dropped or updated. Do not treat
  `Hash` or option objects as a secrets manager.

## 4. Constant-time and side-channel considerations

No constant-time guarantee is claimed.

- Compression/permutation code uses public rotations, additions, XORs, and
  bitwise operations on message/state words. The Mojo compiler, LLVM optimizer,
  CPU, and list/allocator implementation may introduce data-dependent timing.
- Input length is observable through call timing and BLAKE2 counters.
- BLAKE2 keyed mode processes key material in block initialization and
  compression; length is observable and timing is not audited.
- Hex conversion and algorithm-name lookup operate on public metadata/digest
  bytes, not secret indices, but no formal constant-time verification was done.
- `usedforsecurity` is a typed compatibility no-op. The recorded CPython host
  has FIPS mode 0; Mojo implements no FIPS provider or policy mode. This
  parameter is not a security control.

## 5. External backend and dependency assessment

The implemented package is self-contained:

- No OpenSSL or libcrypto linking/loading.
- No `std.ffi`/`external_call`/`OwnedDLHandle` usage in production modules.
- No Python runtime calls.
- No third-party cryptographic implementation source copied.

Phase 1 probes confirmed OpenSSL 3.0.13 is available on the host and that Mojo
FFI can access it, but v0.1.0 deliberately avoids an external runtime
cryptographic dependency and host/version variability. Any future OpenSSL
backend would require an explicit opt-in design, version/ABI policy, ownership
rules, and separate compatibility/security review.

## 6. Deferred KDF and file APIs

`pbkdf2_hmac`, `scrypt`, and `file_digest` are not implemented. Their Phase 1
CPython observations remain recorded for future design:

- `pbkdf2_hmac` iteration and output-length parameters can create CPU/allocation
  denial-of-service exposure; a future implementation needs explicit resource
  policies.
- `scrypt` is memory-hard and needs a deterministic `maxmem`/allocation policy.
- No placeholder functions or silent fallback algorithms are exposed.

## 7. Resource limits and denial-of-service scope

- `MAX_OUTPUT_BYTES = 1073741824` bounds logical SHAKE digest output and the
  corresponding hexadecimal expansion. It is not a process RSS ceiling and does
  not bound caller input size or allocator overhead.
- `HashState` uses compile-time-sized fixed buffers; `update()` performs no
  input-size-dependent allocation and retains no input span.
- BLAKE2 parameter limits are validated before initialization.
- SHAKE output is allocated only after length and hex-size checks pass.
- Very large input streaming can still consume caller time/bandwidth; no
  cancellation API exists. Complete denial-of-service immunity is not claimed.

## 8. Claims not made

The implementation does **not** claim:

- Constant-time operation or freedom from side-channel leakage.
- That MD5 or SHA-1 are safe for new security-sensitive use.
- That keyed BLAKE2 is a password hashing/KDF construction.
- Secure key erasure, locked memory, or protection from compiler/OS copies.
- FIPS validation or `usedforsecurity` policy enforcement.
- Full CPython compatibility beyond the tested Phase 3 corpus and documented
  deviations.
- That `MAX_OUTPUT_BYTES` bounds total process memory or prevents all DoS.
