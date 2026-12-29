# Architecture — `mojo_binascii` v0.1.0 (Phase 1 design; implemented Phase 2)

This was the Phase 1 architecture proposal and was implemented in Phase 2 (see
[`IMPLEMENTATION.md`](IMPLEMENTATION.md)). The design follows the byte-oriented
conventions of PyroMojo `base64` and `struct`: borrowed `Span[UInt8, _]`
inputs, owned `List[UInt8]` outputs, checked size arithmetic, and deterministic
`Error` categories.

## 1. Planned directory layout

```text
libraries/binascii/
├── README.md
├── pixi.toml                     # planned Phase 2 manifest (not created yet)
├── docs/                         # Phase 1 documentation (current)
├── probes/                       # Phase 1 reconnaissance artifacts (current)
├── mojo/
│   └── mojo_binascii/
│       ├── __init__.mojo         # public re-exports only
│       ├── common.mojo           # limits, checked arithmetic, shared ASCII helpers
│       ├── hex.mojo              # a2b_hex, b2a_hex, hexlify, unhexlify
│       ├── base64.mojo           # a2b_base64, b2a_base64
│       ├── uu.mojo               # a2b_uu, b2a_uu
│       ├── qp.mojo               # a2b_qp, b2a_qp
│       └── crc.mojo              # crc32, crc_hqx
├── tests/
│   ├── mojo/                     # planned native Mojo tests
│   ├── python_compat/            # planned CLI + differential harness
│   └── vectors/                  # planned deterministic golden corpus
└── benchmarks/                   # planned Phase 5 harness
```

No cross-library imports (`mojo_base64`, `std.base64`, etc.) are planned. The
package name `mojo_binascii` follows the `mojo_<library>` convention and avoids
colliding with the Python module and Mojo stdlib names.

**Implementation location note (Phase 2/3):** the seven
`mojo/mojo_binascii/` modules above match this proposal. The implemented test
harness uses `tests/mojo/` (native tests) and `tests/python/` (private CLI,
smoke tests, Phase 3 oracle/golden/differential suite and reports) rather than
the proposed `tests/python_compat/` and `tests/vectors/` directory names. The
`benchmarks/` directory is reserved for Phase 5.

## 2. Module responsibilities

| Module | Proposed responsibility | Does not do |
|---|---|---|
| `__init__.mojo` | Re-export the public functions and `MAX_OUTPUT_BYTES`/`MAX_UU_BYTES` only. | Expose private helpers/tables. |
| `common.mojo` | `MAX_OUTPUT_BYTES`, `MAX_UU_BYTES`, checked output arithmetic, `allocate_output`/size error helpers, defensive byte-range validation, simple shared ASCII/hex helpers if duplication is otherwise needed. | Run codec loops or own family-specific state machines. |
| `hex.mojo` | Hex encode/decode, separator grouping and `bytes_per_sep` validation, alias wrappers. | Know Base64/UU/QP rules. |
| `base64.mojo` | Base64 encode and strict/permissive decode state machine, padding/error ordering. | Depend on `std.base64` or call Python. |
| `uu.mojo` | UU encode/decode line handling, length/data mapping, trailing validation, empty-input quirk. | Reuse Base64 bit packing with incompatible padding rules. |
| `qp.mojo` | Quoted-printable encode/decode state machines, token classification, line wrapping/soft-break style, header transformations, lenient fallback rules. | Raise unsupported errors for malformed QP (CPython is lenient). |
| `crc.mojo` | CRC-32 and CRC-HQX updates/tables, incremental initial-state semantics. | Allocate output lists or mutate input. |

Internal helpers stay private to their module (or `common.mojo` if genuinely
shared). No public `*_into`/append API is planned for v0.1.0.

## 3. Data flow

```text
borrowed Span[UInt8,_]
        │
        ▼
validate input preconditions (length/option range; no copy)
        │
        ▼
compute output upper bound using checked arithmetic
        │
        ▼
enforce MAX_OUTPUT_BYTES guard (size: error before allocation)
        │
        ▼
allocate owned List[UInt8](capacity=bound)
        │
        ▼
single-pass encode/decode state machine (bounds-derived loops)
        │
        ├── error → discard local list, raise Error("category: detail")
        ▼
return owned List[UInt8] by transfer (or UInt32/UInt16 for CRC)
```

- **Ownership:** inputs are borrowed read-only; outputs are freshly allocated
  and owned. No struct stores a borrowed `Span` field.
- **No hidden mutable state:** no globals, caches, or mutable statics. CRC
  tables are comptime constants or built in local state; codec state is local.
- **Error propagation:** all fallible public functions are `raises`; internal
  helpers either raise or propagate. Compiler/flow cannot expose a partially
  built list because only the caller's local list is used until successful
  return. CRC functions are total/non-raising for typed inputs.
- **Bounds safety:** Mojo list indexing aborts on OOB; all loops must derive
  indices from validated lengths and explicit range checks before indexing
  (verified OOB behavior is recorded in
  [`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md)).
- **Reusability:** codecs are pure functions over spans; CRC incremental state
  is passed explicitly as `UInt32`/`UInt16`, matching CPython's model.

## 4. Options and validation strategy

- Simple CPython options map to typed Mojo default arguments (`backtick`,
  `newline`, `strict_mode`, `header`, `quotetabs`, `istext`), verified with
  keyword calls in
  [`../probes/mojo/probe_options.mojo`](../probes/mojo/probe_options.mojo).
- `b2a_hex`/`hexlify` use `sep: Optional[UInt8] = None` (works in Mojo 1.2.0)
  and `bytes_per_sep: Int = 1`; `bytes_per_sep` is validated against the
  C-int range `[-2147483648, 2147483647]` before use.
- Option validation order should match oracle-observable behavior where it
  affects errors (for example, hex odd-length check precedes digit validation;
  Base64 strict padding/invalid ordering).
- If a future Phase 2 compiler limitation makes direct defaults awkward, a
  small value options struct is the fallback, consistent with `base64`.

## 5. Resource-limit strategy

- `MAX_OUTPUT_BYTES = 1,073,741,824` logical output guard on every allocating
  codec; checked arithmetic computes bounds before allocation. CRC functions
  allocate no output list and need no guard.
- `MAX_UU_BYTES = 45` mirrors CPython's `b2a_uu` input limit.
- No configurable limits in v0.1.0; fixed, documented constants. No claim of a
  fixed total process RSS ceiling.
- Defensive `buffer:` range helper in `common.mojo` for non-public loops/tests;
  public inputs come from typed spans and validated bounds.

## 6. Extensibility and non-goals

- Adding a codec family means adding one module and exporting its entry points
  without touching unrelated codecs; `common.mojo` holds only genuinely shared
  arithmetic/classification helpers.
- Out of scope for v0.1.0: streaming/writer abstractions, public append APIs,
  SIMD kernels, Python buffer protocol emulation, Python exception types,
  historical HQX functions, and configurable resource limits.

## 7. Relationship to prior libraries

`libraries/base64/` remains independent and unchanged. Its `b16*` functions
overlap conceptually with hex conversion but use uppercase Base16 semantics and
`casefold`, while `mojo_binascii` follows CPython `binascii` lowercase hex and
separator/error behavior. No shared code or dependency is planned; the
duplication is intentional API compatibility.
