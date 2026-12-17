# Testing strategy

This file records the Phase 1 testing design. The implemented suites are
documented in [`../tests/python_compat/README.md`](../tests/python_compat/README.md)
and [`../tests/vectors/README.md`](../tests/vectors/README.md); final validation
evidence is in [`PHASE3_REPORT.md`](PHASE3_REPORT.md),
[`PHASE4_REVIEW.md`](PHASE4_REVIEW.md), and
[`../RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md).

## 1. Testing layers

1. **Native Mojo tests** (`tests/mojo/`) — compile and run directly against
   `mojo_struct`; verify scalar codecs, bounds checks, format parser errors,
   ownership/round-trip invariants, and documented deviations.
2. **CPython differential tests** (`tests/python_compat/`) — run native CLI
   against the exact pinned interpreter `/usr/bin/python3.12` (CPython
   3.12.3). The Python oracle never imports or calls Mojo.
3. **Golden vectors** (`tests/vectors/`) — deterministic JSON vectors generated
   by the pinned CPython interpreter, with a drift-check mode
   (`generate_vectors.py --check`) like existing libraries.
4. **Randomized differential testing** — reproducible seeded request streams
   generated in Python and executed by both sides.
5. **Benchmark correctness gate** — every benchmark workload is validated
   against CPython before timing (see `benchmark-design.md`).

## 2. Native Mojo test matrix

Planned test files and coverage:

| Test area | Cases |
|---|---|
| Scalar codecs | Every integer width signed/unsigned: 0, ±1, min, max, powers of two; both endians; `u8/i8/bool` endian-neutral; round-trip encode/decode. |
| Floats | `Float16`/`Float32`/`Float64`: 0.0, -0.0, 1.0, -1.0, subnormal patterns, smallest/largest finite, inf, -inf, NaN; bit-exact round trips via `to_bits`/`from_bits`/`bitcast`; half overflow boundary (`65519.0` vs `65520.0`); float-to-half/single rounding cases from differential probe set. |
| Bounds checks | Every read/write width at offsets 0, len-width, len-width+1, negative; empty buffer; zero width; ensure `Error` is raised before indexing (process survives). |
| Reader cursor | Sequential reads, `remaining`, `seek` 0/len/invalid, failed read leaves position unchanged, `read_bytes` copy behavior, `reset`. |
| Writer | Append order, endian switching, `write_bytes`, `write_zeros` including zero/negative, initial capacity growth, output length. |
| Format parsing | Valid standard prefixes (`= < > !`), whitespace between items, leading zeros in counts, zero counts, empty/whitespace-only formats, `l/L`=4 standard, default counts for `s/p/c`, repeated items; all supported chars. Invalid: unprefixed, `@`, `n`, `N`, `P`, bad char, non-ASCII, count without item, whitespace inside count, prefix after whitespace, huge count/overflow. |
| Layout | `calcsize` matches CPython for supported formats; `FieldSpec` offsets/sizes/counts/order; no padding in standard modes; `x` entries produce no values. |
| Format pack/unpack | Round trips for all supported chars; exact expected bytes for known vectors; signed/unsigned range boundaries; wrong value count/kind; `c` length !=1; `s` shorter/longer than field; `p` normal/truncation/padding/clamp/`p` default count 1/`0p` documented behavior; `?` truthiness/nonzero decode; `Float16`/`Float32` overflow rejection; `pack_into` offset/bounds/read-only-span compile behavior; `unpack` exact length; `unpack_from` extra bytes allowed; non-negative offsets; negative offset rejected. |
| Repeated records | `iter_unpack` empty buffer, exact multiple, non-multiple error, zero-size struct error, multiple records, value ordering; eager list semantics documented. |
| Ownership | `StructValue` deep copy independence for bytes; move transfer; `StructFormat` copy independence; `BinaryReader` owning moved list; writer buffer independence; no borrowed span escape. |
| Invariants | Unpack of pack equals input for canonical values; encoded byte length always equals `calcsize`; `pack_into` does not partially mutate buffer on validation failure. |

Native tests must avoid relying on undocumented Mojo runtime behavior; each
safety test should verify a normal `Error` path rather than a crash.

## 3. CPython differential harness

### Oracle and independence

- Exact interpreter: `/usr/bin/python3.12`, verified by a test to report
  version exactly `3.12.3`. Other versions are rejected (see lesson from
  `amarbaro/mojo-struct` rules: never silently fall back to another Python).
- The oracle runs Python `struct` module directly; it must not share parser,
  codec, or format logic with the Mojo implementation.
- The Mojo implementation must not call Python or link to the oracle.
- Requests are generated deterministically in Python and stored/serialized in a
  framed protocol; responses are compared in Python or in a dedicated
  comparison script using exact bytes and exact values.

### Framed batch CLI

Follow the repository's existing compatibility CLI pattern (length-prefixed
binary frames over stdin/stdout with explicit status and error fields):

- Operations: `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`,
  `iter_unpack`, plus typed API mappings if exposed through the CLI.
- Request fields: operation, format string (UTF-8/ASCII), values with explicit
  type tags and byte payloads, buffer bytes, offset.
- Response fields: status (ok/error), result bytes/values (with type tags),
  size, error category/message.
- Framing, serialization, subprocess startup, and file I/O are outside timed
  regions in benchmarks.
- Failure diagnostics include operation, format, input encoding, expected vs
  actual hex/values, and offsets. Tests should not silently skip malformed
  responses.

### Differential assertions

- `pack`: byte-for-byte exact equality with CPython for all supported formats
  and values.
- `unpack`/`unpack_from`/`iter_unpack`: exact value equality; bool/integers
  exact; bytes exact; floats compared with exact values where deterministic
  and bit-exact equality of encoded bytes where appropriate.
- Floats: compare encoded bytes exactly for finite values, signed zero,
  infinities, and canonical NaN patterns actually observed. For NaN payload
  cases, compare NaN-ness and documented canonicalization; do not assert
  CPython guarantees payload preservation (it does not; see
  `reference-audit.md`).
- Errors: compare that both reject invalid input and that the native error
  category matches the planned category; do not require Python exception
  class/message parity.
- Deviations: tests explicitly assert the documented intentional differences
  (eager `iter_unpack`; rejected negative offsets; rejected `@`/unprefixed/
  `n`/`N`/`P`; `0p` clean behavior; no Python exception classes).

## 4. Golden vector schema

Store JSON under `tests/vectors/` with a versioned schema (following existing
vector conventions):

```json
{
  "schema_version": 1,
  "reference": {
    "implementation": "CPython",
    "version": "3.12.3",
    "module": "struct",
    "interpreter": "/usr/bin/python3.12"
  },
  "vectors": [
    {
      "id": "le_mixed_01",
      "format": "<hIq",
      "mode": "standard",
      "byte_order": "little",
      "values": [
        {"kind": "int", "value": -2},
        {"kind": "uint", "value": 305419896},
        {"kind": "int", "value": -9223372036854775808}
      ],
      "expected_size": 14,
      "expected_bytes_hex": "feff785634120000000000000080",
      "expected_unpacked": [
        {"kind": "int", "value": -2},
        {"kind": "uint", "value": 305419896},
        {"kind": "int", "value": -9223372036854775808}
      ],
      "tags": ["mixed", "signed", "boundary"]
    }
  ]
}
```

Required fields:

- Schema version and reference implementation/version/interpreter.
- Format string, normalized byte order/mode.
- Input values with explicit kind tags (int/uint/float/bool/bytes); floats
  represented in a round-trip-safe form (hex bits or Python repr) to avoid
  serialization drift.
- Expected encoded bytes (hex), expected size, expected decoded values.
- Optional tags and edge-case metadata (NaN, overflow case, offset, buffer
  length, error category).

The generator script computes expected bytes and decoded values by invoking
CPython 3.12.3; the `--check` mode regenerates and fails on drift. Vector
coverage should emphasize boundaries and deviations, not duplicate broad
random cases.

## 5. Randomized testing

- Seeds are fixed and recorded in the test files or a manifest; every failure
  reports the seed and request index for reproduction.
- Use Python's pinned deterministic generator (`random.Random(seed)`) or a
  small explicitly specified LCG; record the algorithm and seed. Separate
  categories with independent seeds:
  1. Integer boundary/random values across all widths and both endians.
  2. Float special values (subnormals, signed zero, inf, NaN, near-half/f32
     rounding thresholds) and random finite bit patterns; compare encoded bytes
     and decoded values (with NaN caveat).
  3. Random valid format strings built from supported chars/counts/whitespace;
     compare `calcsize`, `pack`, `unpack`, `unpack_from`, `iter_unpack`.
  4. Random invalid formats/values/buffers/offsets; compare rejection behavior.
     (Do not require identical error text.)
  5. String/Pascal fields with lengths around 0/1/count-2/count-1/count/count+1
     and length-byte 255 boundary.
- Keep request counts meaningful but not inflated; aim for broad category
  coverage rather than duplicating golden vectors.

## 6. Adversarial and safety testing

- **OOB:** every `_at` function and cursor method with short buffers, negative
  offsets, huge offsets, zero-size buffers; verify `Error`, not process abort.
- **Integer overflow:** repeat count accumulation overflow, `count * size`
  overflow, total size above `Int64` max, offset addition overflow.
- **Allocation/DoS:** extremely large counts in `calcsize` (should either
  return a valid large size within limit or raise size error; compare CPython
  limits); avoid actually allocating huge buffers except where tests prove
  error paths first; malformed/truncated inputs to CLI framing.
- **Format abuse:** non-ASCII strings, embedded NULs, very long counts,
  whitespace edge cases, repeated prefixes, unprefixed/native deferred errors.
- **Buffer mutability:** verify `pack_into` rejects insufficient writable span
  and does not partially write; test read-only paths cannot mutate.
- **Float edges:** half overflow at 65519/65520, values near round-to-nearest
  ties, subnormals, negative zero, inf/NaN, `f` overflow boundary, Float32/64
  precision; check exact bit output against CPython where verified.
- **Strings:** `s`/`p` zero length, truncation, padding, length-byte clamp,
  `p` default count 1, `0p` deviation, `c` wrong length.
- **Regression fixtures:** each discovered bug gets a focused vector/request
  with metadata; avoid broad test-count inflation.

## 7. Repository integration (planned, not yet implemented)

When Phase 2 begins, follow the existing isolated-workspace conventions:

- Add `libraries/struct/pixi.toml` (and lockfile only after real resolution;
  do not fabricate a lockfile).
- Register `struct` in root `pixi.toml`, `scripts/run_all_tests.py`,
  `scripts/run_library_tests.py`, and `THIRD_PARTY_NOTICES.md` only as
  implementation/release phases require.
- Use the exact CPython 3.12.3 oracle check in the differential test
  configuration; do not silently accept another Python version.
- Run native tests, differential tests, vector `--check`, and any repository
  checks available in the environment; report actual results only.
