# Ecosystem and duplication audit

This audit determines whether a native Mojo `struct` port would duplicate an
existing implementation, and records the licensing and dependency implications.
It is a Phase 1 reconnaissance artifact; no third-party code was copied or
added as a dependency.

## 1. Search scope and method

Searches were performed on 2026-12-17 from this checkout:

1. **Local repository inspection**
   - `grep` over `libraries/*/mojo` for byte/endian helpers (`byte_swap`,
     `to_endian`, `from_endian`, `as_bytes`, `from_bytes`, `Endian`, ...).
   - Directory listings of every library in `libraries/`.
   - Review of `THIRD_PARTY_NOTICES.md` and root release conventions.
2. **Mojo toolchain surface**
   - Compiler signature diagnostics from pinned Mojo 1.2.0 probes (see
     [`mojo-capability-audit.md`](mojo-capability-audit.md)).
   - Standard-library modules observed: `std.sys` / `std.sys.info`, `std.bit`,
     `std.memory`, `std.simd`, `std.collections`.
3. **GitHub repository search API** (unauthenticated, `api.github.com/search/repositories`)
   with queries including:
   - `mojo binary serialization language:mojo` — 2 repositories
   - `mojo struct pack language:mojo` — 0 repositories
   - `mojo endianness language:mojo` — 1 repository
   - `mojo binary reader writer language:mojo` — 0 repositories
   - `mojo struct language:mojo` — 9 repositories
   - `mojo binary language:mojo` — 10 repositories
   - `mojo bytes language:mojo` — 12 repositories
   - `mojo serialization` — 29 repositories
   - `org:modular struct` — 0 repositories
   - `org:modular binary` — rate-limited before completion (HTTP 403); no
     conclusion drawn from this failed query.

Limitations: unauthenticated GitHub code search was not performed (requires
authentication), and the `org:modular binary` query hit the rate limit. The
results therefore establish what was visible to public repository search on
that date, not universal absence.

## 2. Findings

| Project/module | Existing functionality | Overlap with this port | Recommendation |
|---|---|---|---|
| `amarbaro/mojo-struct` (later moved to `amarbaro/mojo-libs/libs/struct`), Apache-2.0, last push 2026-11-22, 0 stars | "Python struct for Mojo, CPython 3.14 semantics"; package `pystruct`; `Struct`, `Value`; same format codes, byte orders (`@ = < > !`), native alignment/padding, error texts; API mirrors `struct.Struct`/module functions; values go through `Value` list. README notes a moved repository. | **Very high** — it is a direct CPython `struct` port in Mojo. Differences: target semantics are CPython 3.14 (our pinned reference is 3.12.3), package name `pystruct` (ours planned `mojo_struct`), and our proposed design adds a statically typed writer/reader layer alongside the format API. | Do **not** copy or vendor without a deliberate license/attribution decision. Proceed with an independent implementation under Apache-2.0. Phase 2/3 differential tests remain pinned to exactly CPython 3.12.3, not 3.14. Record this external alternative in project documentation if useful; no runtime dependency. |
| `magmalake/thrift.mojo` (Apache-2.0) | Pure-Mojo Apache Thrift compact/binary protocol runtime. | Low direct overlap: protocol-specific codecs rather than a `struct` format engine; may contain endian buffer patterns. | No dependency; independent implementation. Consult only as public ecosystem context. |
| `magmalake/avro.mojo` (Apache-2.0) | Pure-Mojo Apache Avro schema/binary encoding and container files. | Low: schema-driven serialization, not CPython format strings. | No dependency. |
| `leo-gan/gld-kiln` (MIT) | Frozen positional little-endian tensor wire format in Mojo. | Low: fixed little-endian tensor format, not arbitrary format strings/alignment. | No dependency. |
| `bgreni/EmberSerde` (Apache-2.0) | Serialization framework for Mojo. | Low: framework-level serialization, different scope. | No dependency. |
| `ehsanmok/morph` (MIT) | Reflection-driven serialization/deserialization for Mojo. | Low: reflection-driven objects, not `struct` byte layouts. | No dependency. |
| `atsentia/mojo-msgpack` (Apache-2.0) | Pure Mojo MessagePack serialization. | Low: MessagePack wire format; similar manual byte handling only. | No dependency. |
| `magmalake/memory-region.mojo` (Apache-2.0) | Movable byte region / bump allocator returning offsets. | Low: memory-region abstraction; possible future buffer idea, not a format codec. | No dependency. |
| Mojo standard library (`std.sys.info`, `std.bit`, `std.memory`, `std.simd`) | Scalar types, `Endian`, `to_endian`/`from_endian`, `byte_swap`, `to_bits`/`from_bits`, `bitcast`, fixed-size-array `as_bytes`/`from_bytes`, `List[UInt8]`, `Span`. | Primitives only; no format parser, packer, or bounds-checked binary reader/writer. | Reuse primitives directly; do not reimplement endian conversion or bitcasting unnecessarily. |

## 3. Existing PyroMojo implementation overlap

| Library | Relevant existing code | Overlap / reuse assessment |
|---|---|---|
| `libraries/msgpack` | `mojo/mojo_msgpack/integer.mojo`: manual big-endian helpers `_append_be`/`_read_be`; `mojo/mojo_msgpack/scalar.mojo` and `value.mojo`: flat tagged `Value` model with explicit `__copyinit__`/`__moveinit__`/`__deinit__`; `IntegerDecoder` owns a `List[UInt8]` and bounds-checks with `raise Error(...)`. | Conceptual precedent for flat value containers, owned `List[UInt8]` buffers, explicit bounds-checked extraction, and manual byte shifts. No code import or cross-library dependency should be introduced. `struct` needs explicit endianness control and arbitrary bit/fixed-width fields that MessagePack does not provide. |
| `libraries/audioop` | `mojo/mojo_audioop/samples.mojo` and related code decode fixed-width audio samples from byte buffers with manual shifts; `protocol.mojo` encodes length-prefixed frames. | Low-level byte decoding patterns only. Audioop is sample-oriented, not format-string/alignment-oriented. No dependency. |
| `libraries/resampy` | `float_codec.mojo`, `json_codec.mojo`, `protocol.mojo` hand-roll text/JSON/hex and framing helpers. | No binary scalar codec overlap beyond basic byte loops. No dependency. |
| `libraries/bitarray` | `storage.mojo` has an `Endianness` concept for within-byte bit order (bitarray library semantics, not C byte order). | Different concept (bit packing order inside bytes); not a reusable byte-order codec. No dependency. |
| `libraries/difflib`, `bisect`, `statistics`, `fractions`, `heapq`, `levenshtein` | No binary record packer. | No overlap. |

`shared/` contains only vector schemas/validation for MessagePack and no
general binary codec utility. There is no shared `struct` infrastructure to
reuse.

## 4. Standard-library overlap

Verified capabilities from the Mojo stdlib are limited to low-level
primitives:

- `std.sys` / `std.sys.info`: `size_of`, `align_of`, `Endian`, `is_64bit`,
  target information.
- `std.bit`: `byte_swap` (runtime scalar value).
- `std.memory`: `bitcast` (and documented memory routines; only `bitcast` was
  probed).
- `std.simd`: integral `as_bytes`/`from_bytes` with explicit endian parameter,
  requiring fixed-size `Array[UInt8, N]`; not available for floating-point
  types.
- `std.collections`: `List`; `Span` is used throughout existing libraries as a
  borrowed view.

No standard-library type or function was found that parses a CPython-style
format string, computes alignment/padding layouts, or packs/unpacks
heterogeneous records. Those must be composed from the primitives above.

## 5. Duplication and dependency decision

1. **No cross-library imports.** The `struct` port will be self-contained and
   import only the Mojo standard library. It will not import `mojo_msgpack`,
   `mojo_audioop`, or shared PyroMojo helpers.
2. **No vendoring or copying from third-party Mojo projects.** In particular,
   `amarbaro/mojo-struct` is a close overlapping project under Apache-2.0; no
   source was read into or copied into this checkout. If a future decision
   reuses any code from it, that decision must add an Apache-2.0 NOTICE entry
   and attribution; this blueprint assumes independent implementation.
3. **Reference status.** CPython 3.12.3 `struct` is a behavioral reference
   under PSF-2.0; it is used for tests/vectors only, is not vendored, and is
   not a runtime dependency. This follows the existing
   `THIRD_PARTY_NOTICES.md` policy and should be recorded in that file when the
   library implementation begins (Phase 2/release documentation).
4. **Package naming.** `struct` is a Mojo keyword, so the Mojo package will be
   named `mojo_struct` under `libraries/struct/mojo/mojo_struct/`, following
   the `mojo_<library>` convention used by existing PyroMojo libraries. The
   community package `pystruct` is not used.
