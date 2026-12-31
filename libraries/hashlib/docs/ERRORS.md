# Errors and error categories — `mojo_hashlib` v0.1.0 (Phase 4 reviewed)

CPython observations are recorded in
[`../python_reference/results/hashlib_behavior_results.json`](../python_reference/results/hashlib_behavior_results.json).
The implemented Mojo error model is deterministic and uses Mojo's built-in
`Error` with `<category>: <detail>` messages. Python exception class identity
and exact CPython error text are not reproduced. Error-category mappings were
exercised by the Phase 3 differential suite; see
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md).

## 1. Implemented error categories

| Prefix | Meaning | Implemented examples |
|---|---|---|
| `algorithm:` | Unknown/unsupported algorithm name | `unsupported hash type <name>`; empty name → `unsupported hash type` |
| `value:` | Invalid typed option/parameter or length misuse | BLAKE2 range errors; `digest length is only valid for XOF algorithms` |
| `overflow:` | Integer-field overflow in BLAKE2 validation | `digest_size is too large`; `leaf_size is too large`; `node_offset is too large` |
| `length:` | Invalid SHAKE/XOF digest length | `digest length required for XOF`; `negative digest length` |
| `size:` | Logical output allocation guard exceeded | `requested digest output exceeds 1073741824 bytes` |
| `buffer:` | Defensive internal state/algorithm guard | `invalid internal hash algorithm` |

## 2. `new()` errors

The explicit alias table accepts only the implemented, tested names. Rejections
raise:

- Empty name: `algorithm: unsupported hash type`.
- Unknown or unsupported name: `algorithm: unsupported hash type <name>`.

This includes CPython host-only names that are intentionally deferred:
`md5-sha1`, `ripemd160`, and `sm3`. Python dynamic `name` type errors
(`TypeError: name must be a string`) are compile-time type mismatches in Mojo;
`new()` takes `String`.

## 3. BLAKE2 validation errors

Validation runs when a `Blake2bOptions` or `Blake2sOptions` value is consumed by
its constructor, before hash state initialization.

| Condition | Implemented error |
|---|---|
| `digest_size > 2147483647` | `overflow: digest_size is too large` |
| `digest_size < 1` or `> 64` (b) / `> 32` (s) | `value: digest_size must be between 1 and 64 bytes` / `... and 32 bytes` |
| `key` length > 64 (b) / > 32 (s) | `value: maximum key length is 64 bytes` / `32 bytes` |
| `salt` length > 16 (b) / > 8 (s) | `value: maximum salt length is 16 bytes` / `8 bytes` |
| `person` length > 16 (b) / > 8 (s) | `value: maximum person length is 16 bytes` / `8 bytes` |
| `fanout < 0` or `> 255` | `value: fanout must be between 0 and 255` |
| `depth < 1` or `> 255` | `value: depth must be between 1 and 255` |
| `leaf_size < 0` | `value: leaf_size must be non-negative` |
| `leaf_size > 4294967295` | `overflow: leaf_size is too large` |
| BLAKE2s `node_offset > 281474976710655` | `overflow: node_offset is too large` |
| `node_depth < 0` or `> 255` | `value: node_depth must be between 0 and 255` |
| `inner_size < 0` or `> 64` (b) / `> 32` (s) | `value: inner_size must be between 0 and 64` / `... and 32` |

Typed differences from CPython:

- `node_offset` is `UInt64`; negative values are not representable and the
  BLAKE2b field cannot exceed its `UInt64` storage.
- `last_node` is `Bool`; Python truthiness values (`0`, `1`, `2`, `"x"`) are
  not accepted as separate types.
- Numeric fields are `Int`; Python bool-as-int and float/string coercion errors
  are compile-time type mismatches.
- `key`, `salt`, and `person` are `List[UInt8]` populated by span-copy helpers;
  Python `str` input is not accepted.

## 4. Digest length errors

### Fixed-output algorithms

`Hash.digest(length=-1)` and `Hash.hexdigest(length=-1)`:

- Default `-1` selects the fixed digest size.
- Any explicit `length` other than `-1` (including `0`, positive values, and
  other negative values) raises:
  `value: digest length is only valid for XOF algorithms`.

### SHAKE/XOF algorithms

- `length == -1` (omitted): `length: digest length required for XOF`.
- Any other negative `length`: `length: negative digest length`.
- `length > MAX_OUTPUT_BYTES`: `size: requested digest output exceeds
  1073741824 bytes`.
- `hexdigest` additionally rejects lengths whose `2 * length` hex expansion
  exceeds `MAX_OUTPUT_BYTES` with the same `size:` error.
- `length == 0` returns an empty digest/hex string.

CPython's `digest(-1)` `SystemError` and `hexdigest(-1)` `MemoryError` quirks
are not reproduced; both map to the deterministic `length:` model above.
Python non-integer length errors (`TypeError`) are compile-time type mismatches
because Mojo `length` is an `Int`.

## 5. Deferred APIs

`pbkdf2_hmac`, `scrypt`, and `file_digest` are not implemented. No placeholder
functions or error shims exist for them.

## 6. Error determinism and resource behavior

- Error messages depend only on typed inputs and metadata, never on addresses,
  environment variables, or host OpenSSL state.
- BLAKE2 limits and SHAKE output length are validated before allocation or
  secret-dependent work.
- `MAX_OUTPUT_BYTES = 1073741824` is a logical output-size guard, not a process
  RSS ceiling and not a complete denial-of-service guarantee.
- No Python exception class hierarchy is exported; all public failures use
  Mojo `Error` categories.
