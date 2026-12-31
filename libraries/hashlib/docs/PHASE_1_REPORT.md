# Phase 1 report — PyroMojo `hashlib` v0.1.0

**Task:** Phase 1 — Lightweight Reconnaissance & Design for the CPython
`hashlib` port. **Date:** 2026-12-30. **Status:** Reconnaissance and design
complete; no production `mojo_hashlib` code exists.

## 1. Executive summary

Phase 1 investigated CPython 3.12.3's `hashlib` as the behavioral oracle
(`/usr/bin/python3.12`, OpenSSL 3.0.13), inventoried the full public API,
recorded algorithm availability and object metadata, and built a deterministic
CPython probe suite covering vectors, all 256 byte values, a 1 MiB input,
incremental splits, copy isolation, input types, SHAKE, BLAKE2 parameters,
`new()`, `usedforsecurity`, PBKDF2, scrypt, `file_digest`, and errors.

The pinned Mojo 1.2.0 (`2016d0cd`) toolchain was probed for cryptographic
support. There is no `std.crypto` and no cryptographic digest in `std.hash`
(only the generic non-cryptographic `hash` callable and `Hasher` trait). Seven
isolated Mojo probes verified fixed `StaticTuple` hash-state storage and copy
isolation, 32/64-bit wrapping/masking/endian operations, a typed `Hash` API
shape, keyword/overload calling conventions, and `std.ffi` access to system
OpenSSL libraries (static `-Xlinker -lcrypto` and dynamic `OwnedDLHandle` both
resolved `OpenSSL_version_num`, `EVP_sha256`, and `EVP_MD_CTX_new`).

Recommendation: implement the v0.1.0 digest/XOF core **natively in Mojo** with
no runtime external dependency. The scope is all 14 CPython-guaranteed
algorithms plus native `sha512_224`/`sha512_256` through `new()`, full BLAKE2b/s
parameter support, typed incremental/copy semantics, and deterministic error
categories. `pbkdf2_hmac`, `scrypt`, `file_digest`, and the OpenSSL-only
`md5-sha1`/`ripemd160`/`sm3` names are deferred; the OpenSSL FFI path is
documented as feasible but rejected for v0.1.0.

No production Mojo module, test suite, manifest, root integration, commit, or
publication was created.

## 2. Environment verification

Verified live on 2026-12-30:

| Component | Verified value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main` at `424b8689840831b35e415d36a08327f74fb7742a` |
| Alignment | `origin/main` at same commit; clean working tree at entry |
| OS / kernel | Ubuntu 24.04.5 LTS; Linux `7.0.0-28-generic`; x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H; 16 logical CPUs; ~14 GiB RAM |
| Mojo executable | `.pixi/envs/default/bin/mojo` |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → CPython **3.12.3** (`main, Dec 15 2026, 18:28:39`, GCC 13.3.0) |
| `hashlib` implementation | `/usr/lib/python3.12/hashlib.py`; OpenSSL backend `_hashlib` |
| OpenSSL | `OpenSSL 3.0.13 30 Jan 2024`; `_hashlib.get_fips_mode()` = `0` |
| Driver Python | `.venv/bin/python` → Python 3.13.14 (orchestration only) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi CLI | unavailable (`pixi: not found`); no Pixi validation claimed |
| System `mojo` | `/usr/local/bin/mojo` → 1.0.0; **not used** |

## 3. Repository state at entry

- `git status --short --untracked-files=all` was empty; branch `main`, HEAD
  `424b868` (`docs(binascii): timestamp v0.1.0 release`).
- `libraries/hashlib/` did not exist.
- No existing root files or other libraries were modified in Phase 1. All new
  files are under `libraries/hashlib/`.

## 4. Complete public API inventory (CPython 3.12.3)

`dir(hashlib)` public names (20):

```text
algorithms_available, algorithms_guaranteed,
blake2b, blake2s, file_digest, md5, new, pbkdf2_hmac, scrypt,
sha1, sha224, sha256, sha384, sha3_224, sha3_256, sha3_384, sha3_512,
sha512, shake_128, shake_256
```

`hashlib.__all__` in this build (19; `scrypt` is public but absent from
`__all__`):

```text
md5, sha1, sha224, sha256, sha384, sha512, blake2b, blake2s,
sha3_224, sha3_256, sha3_384, sha3_512, shake_128, shake_256,
new, algorithms_guaranteed, algorithms_available, file_digest, pbkdf2_hmac
```

Observed signatures (from `inspect.signature`):

- `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha512`, `sha3_224`,
  `sha3_256`, `sha3_384`, `sha3_512`, `shake_128`, `shake_256`:
  `(string=b'', *, usedforsecurity=True)`.
- `blake2b(data=b'', /, *, digest_size=64, key=b'', salt=b'', person=b'',
  fanout=1, depth=1, leaf_size=0, node_offset=0, node_depth=0, inner_size=0,
  last_node=False, usedforsecurity=True)`.
- `blake2s(data=b'', /, *, digest_size=32, ... same options ...,
  usedforsecurity=True)`.
- `new(name, data=b'', **kwargs)`.
- `pbkdf2_hmac(hash_name, password, salt, iterations, dklen=None)`.
- `scrypt(password, *, salt=None, n=None, r=None, p=None, maxmem=0, dklen=64)`.
- `file_digest(fileobj, digest, /, *, _bufsize=262144)`.

Hash object attributes/methods observed across algorithms:
`name`, `digest_size`, `block_size`, `update`, `digest`, `hexdigest`, `copy`;
BLAKE2 objects additionally expose `MAX_DIGEST_SIZE`, `MAX_KEY_SIZE`,
`SALT_SIZE`, `PERSON_SIZE`. Attributes are read-only (assignment raises
`AttributeError`). Object classes are `HASH`, `HASHXOF` (SHAKE), and
`blake2b`/`blake2s`.

Full recorded inventory/signatures are in
[`../python_reference/results/hashlib_behavior_results.json`](../python_reference/results/hashlib_behavior_results.json)
under `module_inventory` and `constructor_metadata`.

## 5. Algorithm availability findings

On this exact host:

- `algorithms_guaranteed` (14): `blake2b`, `blake2s`, `md5`, `sha1`, `sha224`,
  `sha256`, `sha384`, `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`, `sha512`,
  `shake_128`, `shake_256`.
- `algorithms_available` (19): the 14 above plus `md5-sha1`, `ripemd160`,
  `sha512_224`, `sha512_256`, `sm3`.
- `available - guaranteed` (5): `md5-sha1`, `ripemd160`, `sha512_224`,
  `sha512_256`, `sm3`.

Metadata: `shake_128`/`shake_256` are `HASHXOF` with `digest_size=0` and
`block_size=168/136`; BLAKE2b/s default `digest_size=64/32`, `block_size=128/64`;
all fixed digests match standard sizes (MD5 16, SHA-1 20, SHA-224 28, SHA-256 32,
SHA-384 48, SHA-512 64, SHA-512/224 28, SHA-512/256 32, SHA3-224 28, SHA3-256
32, SHA3-384 48, SHA3-512 64; host-only md5-sha1 36, ripemd160 20, sm3 32).
Block sizes: MD5/SHA-1/SHA-224/256/md5-sha1/ripemd160/sm3 64; SHA-384/512 and
SHA-512/224/256 128; SHA3-224 144, SHA3-256 136, SHA3-384 104, SHA3-512 72.

Availability is OpenSSL-build dependent and explicitly marked host-dependent in
the probe JSON. Proposed Mojo sets: guaranteed = the same 14; available = 16
(those 14 + `sha512_224` + `sha512_256`); the three host-only OpenSSL names are
documented as not implemented.

## 6. CPython behavioral findings

- **Vectors:** Deterministic digests were recorded for every available
  algorithm over `b""`, `b"abc"`, `b"message digest"`, alphabet, alphanumeric,
  all 256 byte values (`bytes(range(256))`), 64 zeros, 64 `0xff` bytes, plus a
  1 MiB deterministic pattern (`(i*31+7)&0xFF`). Every algorithm also has a
  256-single-byte aggregate digest; representative algorithms (`md5`, `sha256`,
  `sha3_256`, `blake2b`, `shake_128`) have the full per-byte hexdigest map.
  Examples for `b"abc"`: MD5 `900150983cd24fb0d6963f7d28e17f72`; SHA-256
  `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`;
  SHA3-256 `3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532`;
  BLAKE2b `ba80a53f981c4d0d6a2797b69f12f6e94c212f14685ac4b74b12bb6fdbffa2d17d87c5392aab792dc252d5de4533cc9518d38aa8dbf1925ab92386edd4009923`;
  BLAKE2s `508c5e8c327c14e2e1a72ba34eeb452f37458b209ed63a294d999b4c86675982`.
- **Input types:** `bytes`, `bytearray`, read-only/writable contiguous
  `memoryview` (including contiguous slices and multi-dimensional contiguous
  cast), and `array('B')` are accepted by constructors and `update`. `str`
  raises `TypeError: Strings must be encoded before hashing`; `int`/`None`/
  `list` raise `TypeError: object supporting the buffer API required`;
  non-contiguous `memoryview` raises `BufferError: memoryview: underlying
  buffer is not C-contiguous`. Mutating a bytearray/memoryview after
  construction/update does not change the consumed input.
- **Incremental/copy:** one-shot equals all tested update splits (empty, 1-byte
  split, block boundary, block±1, two-block, byte-by-byte chunks over 1024
  bytes) for every algorithm; `digest()`/`hexdigest()` are repeatable and do
  not mutate state; updates after digest work; `copy()` metadata matches and
  branches are independent; `update` returns `None`; empty updates are valid.
- **SHAKE:** `digest_size=0`; explicit non-negative lengths required; zero
  length returns empty; state unchanged by digest; copy independent; recorded
  lengths 0/1/2/4/32/64/136/168/200. Missing length → `TypeError`; `digest(-1)`
  → `SystemError`; `hexdigest(-1)` → `MemoryError` (empty message); float/str →
  `TypeError`. A 2 GiB length call succeeded in ad hoc probing but is not
  repeated in the deterministic suite.
- **BLAKE2b/s:** full parameter validation recorded (table in
  [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) §6): digest_size 1..64/32
  (default 64/32), key 0..64/32, salt 0..16/8, person 0..16/8, fanout 0..255,
  depth 1..255, leaf_size uint32, node_offset 0..2^64−1/2^48−1, node_depth
  0..255, inner_size 0..max digest, last_node bool. Out-of-range raises
  `ValueError`; uint overflow raises `OverflowError`; wrong types raise
  `TypeError`. CPython accepts bools as ints and uses truthiness for
  `last_node`. Config vectors (default, digest_size=32, key, salt, person,
  combined, tree) recorded for empty/`abc`; keyed incremental/copy verified.
- **`new()`:** normalization varies by algorithm family. Observed accepted:
  `SHA256`/`Sha256`/`sha-256` → `sha256`; `SHA1`/`sha-1` → `sha1`;
  `sha3-256`/`SHA3-256`/`sha3_256` → `sha3_256`; `sha512-224`/`SHA512-224`/
  `sha512_224` → `sha512_224`; `SHAKE128`/`shake128`/`shake-128`/`shake_128` →
  `shake_128`; `MD5-SHA1`/`MD5-sha1`; `RIPEMD160`/`RIPEMD-160`; `SM3`;
  `blake2b`/`blake2s` lowercase only. Rejected: `sha_256`, `sha 256`,
  `sha512/224`, `SHAKE_128`, `SHA3_512`, `BLAKE2B`, `BLAKE2s`, `blake2S`,
  `ripemd_160`, empty, `unknown` (ValueError unsupported hash type). Non-str
  name → TypeError. BLAKE2 kwargs pass through (`digest_size`, `key`, `salt`,
  `person`, `fanout` verified); invalid keyword → TypeError; `data=` keyword
  accepted.
- **`usedforsecurity`:** keyword-only; positional second argument → TypeError;
  `True`/`False`/`0`/`1`/`"no"`/`None` all yield identical digests on this
  non-FIPS host (`fips_mode=0`).
- **`file_digest`:** accepts binary file-like objects; name/constructor/
  callable digest forms work; unknown name ValueError; bytes digest TypeError.
- **Errors:** full catalog recorded; see [`ERRORS.md`](ERRORS.md).

## 7. PBKDF2 and scrypt investigation summary

- **`pbkdf2_hmac`:** signature above; supports all OpenSSL digest names
  observed (`md5`, `sha1`, `sha2*`, `sha3*`, `blake2b`, `blake2s`,
  `sha512_224/256`, `ripemd160`, `sm3`, `md5-sha1`), plus case/hyphen aliases;
  `shake_128`/`shake_256` fail `ValueError: no reason supplied`; unknown/empty
  raise `UnsupportedDigestmodError` (a `ValueError` subclass) with `[digital
  envelope routines] unsupported`. Password/salt bytes-like; empty allowed;
  iterations > 0; dklen default digest size, > 0, < C-int; `dklen=2**31`
  OverflowError. Vectors recorded.
- **`scrypt`:** signature above; password/salt bytes-like; n power of two
  required; r/p required unsigned; maxmem limit; dklen 1..2147483646; small
  vectors and error cases recorded (`n=16/1024`, empty password/salt, `maxmem=1`
  etc.).
- **Decision:** both **deferred** from v0.1.0. They are a distinct KDF family
  requiring HMAC/PBKDF2 and Salsa20/8+ROMix plus a resource/DoS policy; keeping
  v0.1.0 focused on digest/XOF construction avoids under-specified KDF
  behavior.

## 8. Mojo cryptographic ecosystem findings

- **No native cryptographic digest support in the pinned stdlib:**
  - `import std.crypto` fails (`unable to locate module 'crypto'`).
  - `std.hash` contains a generic non-cryptographic `hash` callable and a
    `Hasher` trait (cannot instantiate); imports of `Hash`, `sha256`, `sha512`,
    `SHA256` from `std.hash` fail package membership.
  - `probe_std_hash_surface.mojo` confirms `std.hash.hash` is callable but is
    not a cryptographic digest API.
- **Useful primitives verified:**
  - `StaticTuple` fixed state/buffer fields work, are mutable in structs, copy
    by value, and copies mutate independently (`probe_fixed_state_copy`).
  - `InlineArray` is not available in Mojo 1.2.0.
  - `UInt32`/`UInt64` shifts, masks, casts, wrapping multiply, and manual
    big-endian packing work (`probe_bit_ops_endian`); `byte_swap()` is absent.
  - Typed struct API: `__init__(out self)`, public fields, `mut self` methods,
    `copy`, default `Int` arguments, raises, keyword-only arguments, arity
    overloads, `String.lower()`, `String.byte_length()`, `String.as_bytes()`,
    and `String(from_utf8=Span(List[UInt8]))` all compile/run
    (`probe_hash_api_shape`, `probe_api_calling_conventions`).
  - Empty `Span[UInt8]()` default arg is invalid; `Optional[Span[UInt8, _]]`
    is not concrete; `StaticTuple[String, N]` is invalid. Planned API avoids
    these (arity overloads, options structs with `List[UInt8]`/fixed fields,
    `List[String]` metadata functions).
- **FFI availability:** `std.ffi` provides `external_call` and
  `OwnedDLHandle`; static linking with `-Xlinker -lcrypto` and dynamic loading
  of `/lib/x86_64-linux-gnu/libcrypto.so.3` both resolved OpenSSL symbols.
  `DLHandle` is not exposed. Details and exact diagnostics are in
  [`../probes/README.md`](../probes/README.md).

## 9. External dependency assessment

| Factor | Observation |
|---|---|
| System OpenSSL | Version 3.0.13 (`openssl version`), headers in `/usr/include/openssl` and `.pixi/envs/default/include/openssl`, library `libcrypto.so.3` in `/lib/x86_64-linux-gnu` and `.pixi/envs/default/lib`; `pkg-config --libs libcrypto` → `-lcrypto` |
| Mojo FFI static link | `probe_ffi_static_openSSL.mojo` built with `-Xlinker -lcrypto`; `OpenSSL_version_num`, `EVP_sha256`, `EVP_MD_CTX_new` resolved and returned nonzero |
| Mojo FFI dynamic load | `probe_ffi_dynamic_openSSL.mojo` using `OwnedDLHandle` resolved the same symbols at runtime |
| Availability caveats | Hardcoded host path/version; linked or loaded library is a runtime dependency; CPython's `algorithms_available` and some errors vary by OpenSSL build/version; cross-platform path/linker policy required |
| License | OpenSSL 3.x is Apache-2.0 licensed; compatible with this Apache-2.0 repository, but not needed for the native plan; no OpenSSL source is vendored |
| Decision | **Native Mojo for v0.1.0.** FFI is feasible and documented as fallback/deferred; no external dependency is linked or called. |

## 10. Security findings

See [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md). Highlights:

- MD5 and SHA-1 are collision-broken legacy algorithms (MD5-SHA1 likewise);
  included only for compatibility with explicit deprecation documentation.
- SHA-2/SHA-3/SHAKE/BLAKE2 are modern standard primitives; keyed BLAKE2 is a
  MAC, not a password KDF.
- No constant-time guarantee is claimed; no FIPS mode (`fips_mode=0`);
  `usedforsecurity` typed no-op.
- Inputs are borrowed and never retained; state copies are independent;
  key material in BLAKE2 options/init blocks is copied and should be treated as
  sensitive; best-effort zeroization is planned but no secure-erasure guarantee
  is claimed.
- `MAX_OUTPUT_BYTES` is a logical output guard, not a process-RSS ceiling;
  CPython's 2 GiB SHAKE request may be impossible to reproduce safely and is
  rejected in Mojo above the guard.
- PBKDF2/scrypt CPU/memory DoS risks are why they are deferred pending a
  resource policy.

## 11. Proposed v0.1.0 API

Full signatures and rationale: [`API_SCOPE.md`](API_SCOPE.md). Summary:

- Metadata: `algorithms_guaranteed() -> List[String]` (14),
  `algorithms_available() -> List[String]` (16).
- `Hash`: fields `name: String`, `digest_size: Int`, `block_size: Int`;
  `update(mut self, Span[UInt8, _])`, `copy() -> Self`,
  `digest(length: Int = -1) raises -> List[UInt8]`,
  `hexdigest(length: Int = -1) raises -> String`.
- Constructors: 14 CPython module-level constructors with zero-arg and
  `data: Span[UInt8, _]` overloads, keyword-only `usedforsecurity: Bool = True`;
  `sha512_224`/`sha512_256` via `new()` only in v0.1.0.
- `new(name)` / `new(name, data)` with an explicit tested alias table;
  BLAKE2 default parameters only through `new`.
- BLAKE2: `Blake2bOptions`/`Blake2sOptions` with full parameter set and binary
  `set_key`/`set_salt`/`set_person` helpers; `blake2b`/`blake2s` overloads with
  options.
- Constants: `MAX_OUTPUT_BYTES = 1073741824`; BLAKE2 max digest/key/salt/person
  constants.
- Excluded/deferred: `pbkdf2_hmac`, `scrypt`, `file_digest`, host-only
  `md5-sha1`/`ripemd160`/`sm3`, Python exceptions/buffer protocol.

## 12. Recommended architecture

Full design: [`ARCHITECTURE.md`](ARCHITECTURE.md). Summary:

- Native Mojo modules under `libraries/hashlib/mojo/mojo_hashlib/`:
  `__init__`, `common`, `md5`, `sha1`, `sha2`, `sha3`, `blake2`, `hash`.
- `Hash` embeds fixed `StaticTuple` state (`state32[16]`, `state64[25]`),
  fixed 168-byte block buffer, counters, algorithm tag, and metadata; no
  per-update allocation or retained input spans.
- Streaming `update` compresses full blocks; `digest`/`hexdigest` finalize a
  copy (leaving state unchanged); `copy` deep-copies fixed state; SHAKE squeezes
  from cloned state; BLAKE2 uses the parameter block and keyed-initial block.
- Explicit endianness, checked output-size arithmetic, and deterministic error
  categories; no FFI, Python runtime, external libraries, or copied third-party
  code.

## 13. Probe results and provenance

### CPython oracle probes

- Script: [`../python_reference/cpython_behavior_probes.py`](../python_reference/cpython_behavior_probes.py)
  (requires CPython 3.12.3; rejects any other interpreter).
- Result: [`../python_reference/results/hashlib_behavior_results.json`](../python_reference/results/hashlib_behavior_results.json)
  — 409 KiB JSON; SHA-256
  `35002717b64d1da273c43d67d26ffdbaa7fcb10cbab7f6aed2b7576107f0b32b`.
- Source script SHA-256:
  `1536c98c4d7608a353733f17d86d40c271a6f11b7f7b5518942e4c842f0a9e34`.
- Determinism: generated output and `--check` comparison passed (byte-identical
  rerun). A non-deterministic Python object address in a `StringIO`
  `file_digest` error message was removed from the probe before recording.
- Host dependence: `environment.algorithms_available`,
  `available_minus_guaranteed`, OpenSSL-backed aliases/errors are explicitly
  marked host-dependent; the JSON contains no timestamps.

### Mojo feasibility probes

- Runner: [`../probes/run_probes.py`](../probes/run_probes.py) (pinned Mojo
  path/version verification; deterministic JSON; `--check`).
- Result: [`../probes/results/mojo_probe_results.json`](../probes/results/mojo_probe_results.json)
  — SHA-256
  `be85f3069d977640a211eddd2379f7e8b4622925a86bd4ac14c3c6161ff9a495`.
- Seven probes built and ran with exit 0; outputs recorded in the JSON.
- Compiler diagnostics and failed candidate imports are recorded in
  [`../probes/README.md`](../probes/README.md).
- The dynamic OpenSSL probe path `/lib/x86_64-linux-gnu/libcrypto.so.3` is
  host-specific; the static probe requires host OpenSSL 3 headers/libraries.

### Coverage summary

- 19 algorithms metadata/availability; 16 proposed native algorithms.
- 8 vector messages per algorithm + 256-single-byte coverage (full maps for 5
  representative algorithms, aggregate for all) + 1 MiB pattern.
- 6 incremental split plans per algorithm; copy/state checks; 12 input-type
  cases; SHAKE length/error matrix; full BLAKE2b/s parameter boundary matrix;
  35+ `new()` names; `usedforsecurity` matrix; PBKDF2/scrypt name and error
  matrices; `file_digest` cases.

## 14. Validation results

Executed on 2026-12-30 with the pinned environment:

| Check | Result |
|---|---|
| CPython oracle version | `/usr/bin/python3.12` → `3.12.3` (exit 0) |
| CPython probe generate | exit 0; wrote result JSON |
| CPython probe determinism `--check` | exit 0 — matches stored result |
| Wrong-interpreter rejection (`.venv/bin/python`, 3.13.14) | exit 1 — `requires CPython 3.12.3; got cpython (3, 13, 14)` |
| Mojo version | `.pixi/envs/default/bin/mojo` → `Mojo 1.2.0 (2016d0cd)` (exit 0) |
| Mojo probe build/run | 7/7 build exit 0, 7/7 run exit 0 |
| Mojo probe determinism `--check` | exit 0 — matches stored result |
| JSON parsing (2 result files) | exit 0 |
| Python byte-compilation (2 probe scripts) | exit 0 |
| TOML parsing (root `pixi.toml`) | exit 0; no new TOML file in Phase 1 |
| Ruff check `libraries/hashlib` | exit 0 — `All checks passed!` |
| Ruff format check `libraries/hashlib` | exit 0 — `10 files already formatted` |
| Ruff check / format check `libraries shared scripts` | exit 0 — `All checks passed!`; `506 files already formatted` |
| Markdown local links (`libraries/hashlib/**/*.md`) | exit 0 — 8 files, 40 local links checked, 0 missing |
| `git diff --check` | exit 0 — clean (all new files untracked) |
| Pixi CLI | unavailable (`pixi: not found`); no Pixi validation claimed |

No production library tests were run because no production code exists.

## 15. Files created

All under `libraries/hashlib/` (no root or other-library files changed):

- `README.md`
- `docs/API_SCOPE.md`
- `docs/ARCHITECTURE.md`
- `docs/COMPATIBILITY_MATRIX.md`
- `docs/ERRORS.md`
- `docs/SECURITY_ANALYSIS.md`
- `docs/PHASE_1_REPORT.md`
- `python_reference/cpython_behavior_probes.py`
- `python_reference/results/hashlib_behavior_results.json`
- `probes/README.md`
- `probes/run_probes.py`
- `probes/probe_fixed_state_copy.mojo`
- `probes/probe_bit_ops_endian.mojo`
- `probes/probe_hash_api_shape.mojo`
- `probes/probe_api_calling_conventions.mojo`
- `probes/probe_std_hash_surface.mojo`
- `probes/probe_ffi_dynamic_openSSL.mojo`
- `probes/probe_ffi_static_openSSL.mojo`
- `probes/results/mojo_probe_results.json`

## 16. Git status

At Phase 1 completion:

```text
## main...origin/main
?? libraries/hashlib/
```

Branch `main`, HEAD `424b868` unchanged, no staged changes, no tracked file
modifications, no commits, no tags, no pushes, and no root integration. All
new files are untracked under `libraries/hashlib/`. `git diff --check` is
clean. The generated probe results are JSON files (no binary datasets or
temporary artifacts remain). Pixi remains unavailable (`pixi: not found`).

## 17. Unresolved questions and limitations

- **Host dependence of CPython availability:** `algorithms_available` (19) and
  some OpenSSL-backed aliases/errors are specific to CPython 3.12.3 + OpenSSL
  3.0.13. Mojo's static 16-name available list is intentional; other OpenSSL
  builds may differ.
- **Alias completeness:** Phase 1 recorded representative `new()` name
  aliases/variants; the full OpenSSL alias universe was not exhaustively
  enumerated. Phase 2 should use the explicit tested alias table and document
  unsupported variants rather than claiming full OpenSSL alias equivalence.
- **BLAKE2 option API adaptation:** CPython keyword arguments are represented by
  `Blake2bOptions`/`Blake2sOptions`; Phase 2 must validate the exact public
  helper surface and error categories before implementation.
- **SHAKE output guard:** CPython allowed a 2 GiB `digest` request in ad hoc
  probing; Mojo will reject >1 GiB (`MAX_OUTPUT_BYTES`). This is an intentional
  safety deviation to be documented and tested.
- **Deferred features:** `pbkdf2_hmac`, `scrypt`, `file_digest`, and
  host-only `md5-sha1`/`ripemd160`/`sm3` are not in v0.1.0; no stubs will be
  exported.
- **Security claims:** no constant-time guarantee, FIPS mode, secure key
  erasure, or DoS immunity is claimed. BLAKE2 key zeroization policy and
  potential future memory-safe secret handling remain design choices for
  Phase 2.
- **Official vectors:** Phase 2/3 should supplement CPython differential
  validation with official published vectors (RFC 1321/7693, FIPS 180-4/202)
  and independent reference checks; Phase 1 only records CPython outputs.
- **Mojo API edge behavior:** `String` metadata fields are public/mutable by
  Mojo convention; callers must treat them as read-only. `StaticTuple` state
  and fixed buffer size (168 bytes) are chosen from the maximum block/rate;
  Phase 2 should verify no hidden copies/compat issues on the full state layout.
- **Pixi unavailable:** no Pixi manifest, lockfile, solve/install, or task
  execution validation is claimed; no new TOML configuration was created in
  Phase 1.

**PHASE 1 COMPLETE — READY FOR PHASE 2**
