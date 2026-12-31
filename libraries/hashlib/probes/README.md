# Mojo 1.2.0 feasibility probes — `hashlib` Phase 1

These probes are **exploratory reconnaissance only**. They do not implement
`hashlib` or any production cryptographic primitive, and they are not imported
by any package.

## Reproduction

From the repository root:

```bash
.venv/bin/python libraries/hashlib/probes/run_probes.py
.venv/bin/python libraries/hashlib/probes/run_probes.py --check
```

The runner verifies the pinned compiler:

- executable: `.pixi/envs/default/bin/mojo`
- version: `Mojo 1.2.0 (2016d0cd)`
- `MODULAR_HOME`: `$PWD/.pixi/envs/default/share/max`

It builds every probe in a temporary directory, runs it, and writes
`results/mojo_probe_results.json` (deterministic; no timestamps). `--check`
regenerates and compares byte-for-byte. The static-link OpenSSL probe is built
with `-Xlinker -lcrypto`; all other probes need no linker flags.

## Probe inventory

| Probe | Purpose | Result |
|---|---|---|
| `probe_fixed_state_copy.mojo` | `StaticTuple` state/buffer fields, value copy, mutation isolation | build/run pass |
| `probe_bit_ops_endian.mojo` | 32/64-bit shifts, masks, casts, wrapping multiply, big-endian load/store | build/run pass |
| `probe_hash_api_shape.mojo` | Typed `Hash`-shaped struct, fields, `mut self` update, default `Int` arg, copy, raises | build/run pass |
| `probe_api_calling_conventions.mojo` | Arity overloads, keyword-only defaults, `String.lower`/`byte_length`/`as_bytes` | build/run pass |
| `probe_std_hash_surface.mojo` | Pinned `std.hash` exposes generic `hash` only | build/run pass |
| `probe_ffi_dynamic_openSSL.mojo` | `OwnedDLHandle` loads host `libcrypto.so.3`, resolves OpenSSL symbols | build/run pass |
| `probe_ffi_static_openSSL.mojo` | `external_call` linked with `-Xlinker -lcrypto` resolves OpenSSL symbols | build/run pass |

Recorded results are in
[`results/mojo_probe_results.json`](results/mojo_probe_results.json). The
dynamic probe hardcodes the host Linux x86-64 runtime path
`/lib/x86_64-linux-gnu/libcrypto.so.3` and is therefore host-specific; the
static probe depends on the host OpenSSL 3 development library. These are
feasibility observations, not a portability claim.

## Observed compiler surface and failed import attempts

The following diagnostics were observed with the pinned Mojo 1.2.0 compiler
while probing candidate modules. They are recorded here as provenance; the
failing probe files were scratch files and are not retained.

| Attempt | Observed result |
|---|---|
| `from std.crypto import *` | `error: unable to locate module 'crypto'` |
| `from std.sys.ffi import *` | `error: unable to locate module 'ffi'` |
| `from std.hash import Hash` | `error: package 'hash' does not contain 'Hash'` |
| `from std.hash import sha256` | `error: package 'hash' does not contain 'sha256'` |
| `from std.hash import sha512` / `SHA256` | same package-membership error |
| `from std.hash import hash` | compiles and runs: generic non-cryptographic hash callable |
| `from std.hash import Hasher` | import compiles; `Hasher()` fails with `invalid call to '__init__': no candidates found` (trait, not a digest API) |
| `from std.ffi import external_call` | compiles; works for `abs` and `OpenSSL_version_num` |
| `from std.ffi import OwnedDLHandle` | compiles; `get_function[UInt64](name)` resolves `OpenSSL_version_num`, `EVP_sha256`, `EVP_MD_CTX_new` |
| `from std.ffi import DLHandle` | `error: package 'ffi' does not contain 'DLHandle'` (owned handle is the available type) |
| `InlineArray[UInt32, 4](...)` | `error: use of unknown declaration 'InlineArray'` |
| `var y: UInt32; y.byte_swap()` | `error: 'UInt32' value has no attribute 'byte_swap'` |
| `Span[UInt8]()` as a default argument | `error: no matching function in initialization` / unresolved `mut` parameter |
| `Optional[Span[UInt8, _]]` | `error: 'Span[UInt8, _]' is not concrete` |
| `StaticTuple[String, 3]` at `comptime` | `StaticTuple` element type must be `RegisterPassable & ImplicitlyCopyable & Deinitable`; `String` is not eligible |
| `output.append(...)` on a borrowed `List` parameter | `invalid use of mutating method on rvalue`; helper needs `mut output: List[...]` |
| `external_call["OPENSSL_version_num", UInt64]()` | undefined reference (wrong symbol name); `OpenSSL_version_num` works with `-Xlinker -lcrypto` |

## Verified language/API capabilities used in the design

- `StaticTuple[T, N]` fields are mutable in a struct and copy by value;
  mutating a copy does not change the original (`probe_fixed_state_copy`).
- Unsigned 32/64-bit shifts, masks, casts, wrapping multiply, and manual
  big-endian byte packing work (`probe_bit_ops_endian`).
- Mojo structs support `__init__(out self, ...)`, public fields, `mut self`
  methods, `copy(self) -> Self`, `raises`, default `Int` arguments, keyword-only
  parameters (`*`), and arity-based function overloads
  (`probe_hash_api_shape`, `probe_api_calling_conventions`).
- `String.lower()`, `String.byte_length()`, `String.as_bytes()`, and
  `String(from_utf8=Span(List[UInt8]))` construction work.
- Linker flags reach the linker through `-Xlinker`; OpenSSL symbols can be
  resolved either statically (`-Xlinker -lcrypto`) or dynamically
  (`OwnedDLHandle`). The FFI probes only verify symbol resolution; they do not
  implement or validate a cryptographic backend.
