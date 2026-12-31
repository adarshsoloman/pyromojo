# API scope — `mojo_hashlib` v0.1.0 (Phase 4 reviewed)

This document describes the reviewed public API. It derives from
the accepted Phase 1 scope and records the implementation deviations that are
visible to callers. The Phase 1 design record remains in
[`PHASE_1_REPORT.md`](PHASE_1_REPORT.md).

Reference evidence for CPython behavior:

- [`../python_reference/results/hashlib_behavior_results.json`](../python_reference/results/hashlib_behavior_results.json)
  (recorded with CPython 3.12.3).
- [`../probes/results/mojo_probe_results.json`](../probes/results/mojo_probe_results.json)
  (Mojo 1.2.0 feasibility probes).

## 1. Scope decisions

| Area | CPython 3.12.3 | Implemented v0.1.0 | Status |
|---|---|---|---|
| Fixed-output digests | guaranteed + host-only names | MD5, SHA-1, SHA-224/256/384/512, SHA-512/224, SHA-512/256, SHA-3-224/256/384/512, BLAKE2b, BLAKE2s | **Implemented natively** |
| SHAKE | `shake_128`, `shake_256` XOFs | typed explicit-length `digest(length)` / `hexdigest(length)` | **Implemented** |
| Incremental hash object | mutable object | typed `Hash` with `update`, `digest`, `hexdigest`, `copy` | **Implemented** |
| `new()` | name lookup + optional data + `**kwargs` | `new(name)` / `new(name, data)` with explicit alias table | **Implemented**; BLAKE2 options use dedicated constructors |
| BLAKE2 parameters | full b/s keyword surface | `Blake2bOptions` / `Blake2sOptions` | **Implemented** |
| `pbkdf2_hmac()` | OpenSSL-backed KDF | not implemented | **Deferred** |
| `scrypt()` | memory-hard KDF | not implemented | **Deferred** |
| `file_digest()` | Python file object helper | not implemented | **Excluded** |
| `md5-sha1`, `ripemd160`, `sm3` | host/OpenSSL-dependent | not implemented | **Deferred** |
| `usedforsecurity` | keyword bool policy hint | typed `Bool = True` no-op | **Accepted**; no FIPS behavior |
| Python exceptions / buffers / strings | `ValueError`, `TypeError`, buffer protocol | deterministic Mojo `Error`; `Span[UInt8, _]` input; owned outputs | **Typed deviation** |

## 2. Binary representation and ownership

- Input is borrowed `Span[UInt8, _]`; no input span is retained after
  `update()` or a constructor returns.
- Digest output is an owned `List[UInt8]`.
- Hexadecimal output is an owned lowercase ASCII `String`.
- `Hash` is a value-like struct whose state is fixed-size `HashState` storage
  with no pointers into caller buffers. Copies are independent.
- Arbitrary binary data is never converted through Unicode.

## 3. Public constants

```mojo
comptime MAX_OUTPUT_BYTES: Int = 1073741824

comptime BLAKE2B_MAX_DIGEST_SIZE: Int = 64
comptime BLAKE2B_MAX_KEY_SIZE: Int = 64
comptime BLAKE2B_SALT_SIZE: Int = 16
comptime BLAKE2B_PERSON_SIZE: Int = 16

comptime BLAKE2S_MAX_DIGEST_SIZE: Int = 32
comptime BLAKE2S_MAX_KEY_SIZE: Int = 32
comptime BLAKE2S_SALT_SIZE: Int = 8
comptime BLAKE2S_PERSON_SIZE: Int = 8
```

`MAX_OUTPUT_BYTES` is a logical output-size guard, not a process memory
isolation or DoS guarantee.

## 4. Public API

### 4.1 Algorithm metadata

```mojo
def algorithms_guaranteed() -> List[String]
def algorithms_available() -> List[String]
```

Both return fresh sorted lists:

- `algorithms_guaranteed()`: 14 names:
  `blake2b`, `blake2s`, `md5`, `sha1`, `sha224`, `sha256`, `sha384`,
  `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`, `sha512`, `shake_128`,
  `shake_256`.
- `algorithms_available()`: 16 names: the 14 above plus `sha512_224` and
  `sha512_256`.

### 4.2 `Hash`

```mojo
struct Hash:
    var name: String
    var digest_size: Int
    var block_size: Int

    def update(mut self, data: Span[UInt8, _])
    def copy(self) -> Self
    def digest(self, length: Int = -1) raises -> List[UInt8]
    def hexdigest(self, length: Int = -1) raises -> String
```

Metadata fields match the CPython values: `name` is the canonical lowercase
name, `digest_size` is the digest byte length (`0` for SHAKE), and `block_size`
is the specified compression/absorb block size. Mojo fields are mutable by
language convention; callers must treat metadata as read-only. Internal hash
storage is held in the underscore-prefixed `_state` field and is not part of
the public API.

`update()` is non-raising, accepts empty spans, and consumes the input
synchronously. `digest()` and `hexdigest()` operate on a copied state and do not
mutate `self`; repeated calls are deterministic and updates after a digest call
continue from the unchanged state.

For fixed-output algorithms, `length` must be omitted (the default `-1`).
Passing any explicit length other than `-1` (positive, zero, or another
negative value) raises
`value: digest length is only valid for XOF algorithms`.

For SHAKE, an explicit non-negative length is required:
`length=-1` raises `length: digest length required for XOF`, other negative
values raise `length: negative digest length`, and values above
`MAX_OUTPUT_BYTES` raise `size: requested digest output exceeds 1073741824
bytes`. `length=0` returns empty output. `hexdigest` also applies the guard to
the `2 * length` hex expansion.

### 4.3 Constructors

Implemented constructors:

- `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha512`
- `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`
- `shake_128`, `shake_256`
- `blake2b`, `blake2s`

Each has an empty and an initial-data overload:

```mojo
def sha256(*, usedforsecurity: Bool = True) -> Hash
def sha256(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash
```

`sha512_224` and `sha512_256` are available only through `new()` and
`algorithms_available()`, matching the accepted scope; they are not
module-level constructor symbols.

`usedforsecurity` is accepted as a typed `Bool` compatibility parameter. No FIPS
mode or security-policy behavior is implemented.

### 4.4 BLAKE2 options and constructors

```mojo
struct Blake2bOptions:
    var digest_size: Int       # default 64
    var key: List[UInt8]       # default empty; set_key copies input
    var salt: List[UInt8]      # default empty; set_salt copies input
    var person: List[UInt8]    # default empty; set_person copies input
    var fanout: Int            # default 1
    var depth: Int             # default 1
    var leaf_size: Int         # default 0
    var node_offset: UInt64    # default 0
    var node_depth: Int        # default 0
    var inner_size: Int        # default 0
    var last_node: Bool        # default False

    def __init__(out self)
    def set_key(mut self, value: Span[UInt8, _])
    def set_salt(mut self, value: Span[UInt8, _])
    def set_person(mut self, value: Span[UInt8, _])
```

`Blake2sOptions` has the same fields with BLAKE2s defaults and limits. The
implementation uses `UInt64` for `node_offset` (a documented typed deviation
from the Phase 1 sketch's `Int`): BLAKE2b uses the full 64-bit field and
BLAKE2s validates the 48-bit field, and negative values are not representable.

Constructor overloads:

```mojo
def blake2b(*, usedforsecurity: Bool = True) -> Hash
def blake2b(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash
def blake2b(options: Blake2bOptions, *, usedforsecurity: Bool = True) raises -> Hash
def blake2b(data: Span[UInt8, _], options: Blake2bOptions,
            *, usedforsecurity: Bool = True) raises -> Hash
```

Equivalent overloads exist for `blake2s` and `Blake2sOptions`.

BLAKE2 validation happens when options are consumed and raises deterministic
`value:` or `overflow:` errors; see [`ERRORS.md`](ERRORS.md).

### 4.5 `new()`

```mojo
def new(name: String, *, usedforsecurity: Bool = True) raises -> Hash
def new(name: String, data: Span[UInt8, _],
        *, usedforsecurity: Bool = True) raises -> Hash
```

`new()` accepts canonical names and the explicit alias forms verified against
CPython 3.12.3:

- MD5: `md5`, `MD5`, `Md5`.
- SHA-1: `sha1`, `SHA1`, `Sha1`, `sha-1`, `SHA-1`, `Sha-1`.
- SHA-224/256/384/512: lowercase, uppercase, capitalized, lowercase-hyphen and
  uppercase-hyphen forms (for example `sha-256`, `SHA-256`, `Sha-256`).
- SHA-512/224 and SHA-512/256: lowercase, uppercase and hyphen forms including
  `sha512_224`, `SHA512_224`, `sha512-224`, `SHA512-224`, `Sha512-224`, and
  the corresponding `256` forms.
- SHA-3: lowercase and hyphen forms including `sha3_224`, `sha3-224`,
  `SHA3-224`, `Sha3-224` (and `256`/`384`/`512`). Forms such as `SHA3_224`
  and `SHA3_512` are rejected, matching the recorded CPython behavior.
- SHAKE: `shake_128`, `shake-128`, `SHAKE-128`, `SHAKE128`, `shake128`,
  `Shake128`, `Shake-128`, and the corresponding `256` forms. Forms including
  `SHAKE_128` are rejected.
- BLAKE2: only exact lowercase `blake2b` and `blake2s`.

Unknown names, empty names, and accepted-but-unimplemented CPython host names
(`md5-sha1`, `ripemd160`, `sm3`) raise
`algorithm: unsupported hash type <name>` (or `algorithm: unsupported hash
type` for an empty name). `new()` supports BLAKE2 canonical names with default
parameters only; use the dedicated BLAKE2 constructors for parameterized
hashing.

## 5. Exclusions and deferrals

| Excluded/deferred item | Reason |
|---|---|
| `pbkdf2_hmac()` | Separate HMAC/PBKDF2 KDF family; resource-policy design deferred. |
| `scrypt()` | Memory-hard KDF requiring a dedicated resource-limit design. |
| `file_digest()` | Python file-object/IO semantics are outside the binary Span API. |
| `md5-sha1`, `ripemd160`, `sm3` | Host/OpenSSL-dependent names; not part of the native core. |
| Python exception classes, `str`, and buffer protocol | Deterministic Mojo `Error` and typed `Span[UInt8, _]` are the compatibility model. |
| Arbitrary SHAKE output above 1 GiB | `MAX_OUTPUT_BYTES` logical guard. |
| FIPS/provider behavior for `usedforsecurity` | Typed no-op on the non-FIPS host; no provider abstraction. |
