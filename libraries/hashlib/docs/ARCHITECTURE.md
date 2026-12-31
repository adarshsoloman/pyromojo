# Architecture — `mojo_hashlib` v0.1.0 (Phase 4 reviewed)

This document describes the reviewed native Mojo implementation.

## 1. Backend decision: native Mojo core

`mojo_hashlib` is implemented entirely in Mojo with no runtime cryptographic
dependency:

- No OpenSSL or other C library is linked or loaded.
- No FFI calls are used.
- No Python runtime or Python hash implementation is called.
- No third-party cryptographic implementation source is copied.

Mojo 1.2.0 has no `std.crypto` digest API; `std.hash` exposes only generic
non-cryptographic hashing. Phase 1 probes confirmed OpenSSL FFI is technically
available on the host, but it was rejected for v0.1.0 because it would add a
platform-dependent runtime dependency and mixed C/Mojo ownership. The chosen
algorithms are standard fixed-state or fixed-rate functions implemented from
their specifications with explicit byte packing and wrapping integer arithmetic.

## 2. Implemented module layout

```text
libraries/hashlib/mojo/mojo_hashlib/
├── __init__.mojo    # public exports only
├── common.mojo      # limits, algorithm tags, endian helpers, rotations, counters
├── state.mojo       # internal HashState fixed-size storage
├── md5.mojo         # RFC 1321 MD5
├── sha1.mojo        # FIPS 180-4 SHA-1
├── sha2.mojo        # SHA-224/256/384/512/512-224/512-256
├── sha3.mojo        # Keccak-f[1600], SHA3-*, SHAKE-*
├── blake2.mojo      # BLAKE2b/BLAKE2s options, initialization, compression
└── hash.mojo        # public Hash, dispatch, constructors, new(), metadata
```

`state.mojo` is a narrow structural addition to the Phase 1 proposal. It holds
`HashState`, which is shared by algorithm modules and wrapped by the public
`Hash` struct. This avoids cross-module method redefinition constraints in Mojo
1.2.0 while keeping algorithm code isolated.

## 3. State representation

`HashState` is a value-semantics struct with fixed-size storage and no pointers
into caller buffers:

```mojo
struct HashState:
    var algorithm: Int                    # ALG_* tag in common.mojo
    var is_xof: Bool
    var digest_size: Int
    var block_size: Int
    var state32: StaticTuple[UInt32, 16]  # MD5/SHA-1/SHA-2-32/BLAKE2s
    var state64: StaticTuple[UInt64, 25]  # SHA-2-64/SHA-3/SHAKE/BLAKE2b
    var buffer: StaticTuple[UInt8, 168]   # SHAKE-128 absorb rate maximum
    var buffer_len: Int
    var total_len_lo: UInt64
    var total_len_hi: UInt64
    var blake2_last_node: Bool
```

`HashState.copy()` copies every value field explicitly. `Hash` wraps this state
with public metadata and keeps the storage field underscore-prefixed as an
internal implementation detail:

```mojo
struct Hash:
    var name: String
    var digest_size: Int
    var block_size: Int
    var _state: HashState   # internal storage; not public API
```

State mapping:

| Algorithm family | Words | Block/rate | Byte order | Length/padding |
|---|---|---:|---|---|
| MD5 | 4 × `UInt32` | 64 | little-endian | 64-bit bit length, `0x80` + zeros |
| SHA-1 | 5 × `UInt32` | 64 | big-endian | 64-bit bit length |
| SHA-224/256 | 8 × `UInt32` | 64 | big-endian | 64-bit bit length, variant IV/output size |
| SHA-384/512/512-224/512-256 | 8 × `UInt64` | 128 | big-endian | 128-bit bit length, variant IV/output size |
| SHA3-224/256/384/512 | 25 × `UInt64` | 144/136/104/72 | little-endian lanes | SHA3 domain `0x06`, `0x80` pad |
| SHAKE-128/256 | 25 × `UInt64` | 168/136 | little-endian lanes | SHAKE domain `0x1F`, `0x80` pad |
| BLAKE2b | 8 × `UInt64` | 128 | little-endian | parameter block, 128-bit counter, final flag |
| BLAKE2s | 8 × `UInt32` | 64 | little-endian | parameter block, 64-bit counter, final flag |

All byte loads/stores use explicit shift-and-mask helpers in `common.mojo`; no
host-endianness assumption is made. Wrap-around arithmetic is intentional for
the defined 32/64-bit hash round operations.

## 4. Incremental update and finalization

- `Hash.update()` dispatches once on the stored algorithm tag and delegates to
  the algorithm-specific update function.
- Updates copy bytes into the fixed buffer, compress/absorb full blocks, and
  preserve the remainder for the next call. No input-proportional allocation is
  performed and no input span is retained.
- Length counters use `UInt64` low/high words with carry on byte-count addition.
  SHA-2 uses the defined 64-bit or 128-bit length packing.
- `Hash.digest()` copies the state, validates length semantics, finalizes the
  copy, and returns an owned `List[UInt8]`. `Hash.hexdigest()` calls `digest()`
  and converts the result to lowercase ASCII `String`.
- `Hash.copy()` copies metadata and `HashState`, producing independent branches.
- SHAKE finalization absorbs padding once, then squeezes from the cloned
  state, applying Keccak-f[1600] between output-rate blocks. The requested
  output length is validated before allocation.
- BLAKE2 keyed initialization copies the key into the first block and sets the
  buffer length to a full block. Updates compress that pending key block before
  message blocks. After the key block is compressed, the remaining temporary
  block bytes are cleared; finalization also clears the cloned block buffer
  after compression. This is best-effort hygiene, not guaranteed secure
  erasure.

## 5. Public dispatch and constructors

- `hash.mojo` contains all public constructors and dispatch logic.
- `_make_hash()` builds a `Hash`, sets metadata and algorithm tag, and calls the
  family initialization function. `_make_default_hash()` is the single internal
  mapping from algorithm tag to default metadata/initialization, used by all
  default constructors and `new()`.
- `new()` resolves names through an explicit alias table (`_canonical_tag`) and
  then constructs the corresponding `Hash`. It does not use a generic Unicode
  case-fold rule; aliases are explicitly enumerated from the recorded CPython
  probes.
- `algorithms_guaranteed()` and `algorithms_available()` return fresh sorted
  `List[String]` values.
- BLAKE2 default constructors use non-raising initialization helpers; parameter
  constructors validate `Blake2bOptions`/`Blake2sOptions` and raise deterministic
  errors before state initialization.
- `__init__.mojo` re-exports the public API and constants; internal helpers are
  not exported.

## 6. Error model and resource boundaries

Implemented categories:

- `algorithm:` — unsupported `new()` name.
- `value:` — invalid BLAKE2 scalar field or digest-length misuse.
- `overflow:` — oversized digest size, leaf size, or BLAKE2s node offset.
- `length:` — missing or negative SHAKE/XOF length.
- `size:` — requested SHAKE/hex output above `MAX_OUTPUT_BYTES`.
- `buffer:` — defensive internal invalid-algorithm guard.

`MAX_OUTPUT_BYTES = 1073741824` is checked before SHAKE output allocation and
before hexadecimal expansion. It is a logical output guard, not a total RSS
limit. Fixed digest state/buffer storage is compile-time sized; no unbounded
allocation occurs during `update()`.

## 7. Ownership and security boundaries

- Inputs are borrowed only for the duration of `update()` or a constructor.
- Outputs are owned values returned to the caller.
- `HashState` contains no heap pointers or references. Fixed tuple copies are
  independent.
- BLAKE2 `set_key`, `set_salt`, and `set_person` copy caller spans into owned
  option `List[UInt8]` fields.
- No global mutable state is used; algorithm constants and tables are immutable
  `comptime` values.
- No constant-time behavior, FIPS validation, or secure-erasure guarantee is
  claimed.

## 8. Non-goals and deferred work

- No `pbkdf2_hmac`, `scrypt`, or `file_digest`.
- No host-dependent `md5-sha1`, `ripemd160`, or `sm3`.
- No Python buffer protocol, Python exception classes, or string coercion.
- No SIMD, hardware acceleration, or performance optimization campaign in
  v0.1.0; Phase 3 differential validation is complete and performance
  benchmarking belongs to Phase 5.
