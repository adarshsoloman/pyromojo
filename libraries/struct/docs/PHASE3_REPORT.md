# Struct Phase 3 report — CPython 3.12.3 differential validation

## 1. Summary

Phase 3 built and ran an independent, reproducible differential harness that
compares the native Mojo `mojo_struct` implementation against the exact CPython
3.12.3 `struct` module at `/usr/bin/python3.12`.

Verified results in this environment:

- **Golden vectors:** 208/208 passed, drift-checked against CPython 3.12.3.
- **Seeded randomized cases:** 4,000/4,000 passed across 9 categories.
- **Explicit differential cases:** passed for module functions, `StructFormat`
  methods, all prefixes, all format codes, offsets, buffers, iteration, and
  parser behavior.
- **Error-contract tests:** 9 test groups passed, including `pack_into`
  atomicity, controlled error categories, and documented deviations.
- **Pytest suite:** 33 passed, 0 failed.
- **Native Mojo tests:** 27 passed, 0 failed (5 codec, 5 I/O, 3 value, 14 format).
- **Defects found:** 1 native library defect (Pascal-string packing clamp for
  counts above 256) fixed with a native regression assertion and golden case.

This is compatibility evidence for the explicitly supported v0.1.0 subset, not
a claim of universal CPython compatibility.

## 2. Toolchain and environment

| Component | Verified value | Command |
|---|---|---|
| Reference interpreter | `Python 3.12.3` at `/usr/bin/python3.12` | `/usr/bin/python3.12 --version` |
| Mojo compiler | `Mojo 1.2.0 (2016d0cd)` at `.pixi/envs/default/bin/mojo` | `MODULAR_HOME=... ./.pixi/envs/default/bin/mojo --version` |
| Pytest driver | Repository `.venv` Python (3.13.14) | orchestration only; never the oracle |
| Ruff | Repository `.venv/bin/ruff` 0.17.4 | static checks |
| Pixi CLI | **Unavailable** | direct pinned toolchain used; no Pixi solve/install/lockfile validation claimed |

The reference runner independently asserts `sys.version_info[:3] == (3, 12, 3)`
and the harness asserts `sys.executable` resolves to `/usr/bin/python3.12`.
Any other interpreter stops the campaign.

## 3. Differential harness architecture

Files created under `libraries/struct/tests/python_compat/`:

- `cli/struct_cli.mojo` — private framed batch CLI over the public
  `mojo_struct` API; supports all module and `StructFormat` operations.
- `support/format_spec.py` — independent parser/layout oracle for the supported
  standard-mode subset; computes expected `StructValue` kinds without importing
  Mojo code.
- `support/serialization.py` — length-prefixed big-endian binary request/response
  protocol, canonical value encoding, error category normalization, and
  deviation-aware comparison.
- `support/reference_runner.py` — executes under `/usr/bin/python3.12`, reads
  JSON cases, invokes the standard-library `struct` module, and returns canonical
  results plus environment metadata.
- `support/oracle.py` — exact oracle resolution and batch invocation.
- `support/mojo_runner.py` — pinned Mojo resolution, CLI build, and batch run.
- `support/generators.py` — deterministic golden cases and nine seeded
  randomized generators (4,000 cases total).
- `support/checks.py` — batch comparison and native error category assertions.
- `conftest.py` — session-scoped CLI build and oracle fixtures.
- `test_environment.py`, `test_golden_vectors.py`, `test_differential.py`,
  `test_randomized.py`, `test_error_contract.py`.

Golden vectors live in `libraries/struct/tests/vectors/`:

- `generate_vectors.py` — generation or `--check` drift verification against
  the exact oracle.
- `golden_cases.json` — 208 cases, schema version 1, generator seed `20261230`.

Inputs and subprocess communication are never inside correctness comparisons;
both implementations receive equivalent serialized inputs and every result is
compared before passing.

## 4. Golden corpus distribution

Total: **208 cases** (48 expect CPython rejection).

| Category | Cases |
|---|---:|
| `integer` | 19 |
| `float` | 45 |
| `bool` | 5 |
| `string` | 23 |
| `padding` | 6 |
| `parsing` | 21 |
| `repeated` | 12 |
| `offsets` | 9 |
| `buffers` | 10 |
| `iteration` | 8 |
| `errors` | 40 |
| `deviations` | 10 |

Operation coverage:

| Operation | Cases |
|---|---:|
| `pack` | 101 |
| `unpack` | 38 |
| `calcsize` | 30 |
| `pack_into` | 8 |
| `unpack_from` | 8 |
| `iter_unpack` | 8 |
| `format_info` | 7 |
| `format_pack` | 2 |
| `format_unpack` | 2 |
| `format_iter_unpack` | 2 |
| `format_pack_into` | 1 |
| `format_unpack_from` | 1 |

The golden set includes all four prefixes, every supported format code, boundary
integers, Float16/32/64 special values and rounding edges, `s`/`p`/`c` cases,
padding, repeated fields, offsets, buffer errors, iteration, malformed formats,
and explicit deviation cases.

## 5. Seeded randomized coverage

All generators use `random.Random(seed)` and are deterministic; reproducibility
is asserted by `test_randomized.py::test_random_category_reproducibility`.

| Category | Seed | Cases | Result |
|---|---:|---:|---|
| `random_integer` | 20261231 | 500 | 500/500 passed |
| `random_float` | 20261232 | 1,000 | 1,000/1,000 passed |
| `random_bool` | 20261233 | 100 | 100/100 passed |
| `random_string` | 20261234 | 300 | 300/300 passed |
| `random_mixed` | 20261235 | 500 | 500/500 passed |
| `random_format` | 20261236 | 500 | 500/500 passed |
| `random_offset` | 20261237 | 500 | 500/500 passed |
| `random_records` | 20261238 | 300 | 300/300 passed |
| `random_error` | 20261239 | 300 | 300/300 passed |
| **Total** | 9 distinct seeds | **4,000** | **4,000/4,000 passed** |

Failure diagnostics include `Case.describe()` with category, op, format, values,
buffer hex, offset, seed, and index.

## 6. Results by API and format surface

### API coverage

| API | Module function | `StructFormat` method | Result |
|---|---|---|---|
| Size calculation | `calcsize` | `size()` / `format()` / `fields()` via `format_info` | Passed |
| Pack | `pack` | `pack` / `format_pack` | Passed |
| Unpack | `unpack` | `unpack` / `format_unpack` | Passed |
| Pack into buffer | `pack_into` | `pack_into` / `format_pack_into` | Passed |
| Unpack from offset | `unpack_from` | `unpack_from` / `format_unpack_from` | Passed |
| Repeated records | `iter_unpack` | `iter_unpack` / `format_iter_unpack` | Passed (eager contract documented) |
| Metadata | — | `format()`, `size()`, `fields()` | Passed |

### Format prefixes

`=`, `<`, `>`, and `!` all matched for a mixed format covering all integer
widths and `e`/`f`/`d`, including native-order `=` on this little-endian host.
Deferred/unprefixed native formats are rejected deterministically and tested
separately.

### Format codes

All supported codes were exercised in pack, unpack, boundary, and malformed
contexts: `x c b B ? h H i I l L q Q e f d s p`.

- Signed/unsigned boundaries: min, max, zero, negative-to-unsigned, values
  outside narrower widths, wrong value kinds, wrong argument counts.
- `c`: one-byte, empty, and multi-byte input rejection.
- `s`/`p`: empty, short, exact/truncated, zero-length, 255/256/300 counts,
  Pascal length-byte clamping, and content preservation.
- `?`: true/false pack and zero/nonzero unpack.
- `x`: zero padding, pack_into overwrite of destination bytes, unpack returning
  no values.
- `q`/`Q`: full 64-bit value model; Python integers outside 64 bits cannot be
  represented in `StructValue`/the binary protocol and are documented as a
  value-model limitation (narrower widths still test one-outside-range values).

## 7. Floating-point validation

- **Golden float cases:** 45 cases covering binary16/binary32/binary64 zero,
  signed zero, finite values, subnormals, max finite, overflow thresholds,
  infinities, NaN pack/unpack, and little/big endian.
- **Randomized float cases:** 1,000 cases with explicit boundary pools
  (Float16 max/overflow/subnormal, Float32 max/subnormal/overflow, specials,
  random finite bit patterns) mixed with random unpack buffers.
- **Explicit differential cases:** all float codes across prefixes plus
  boundary packs/unpacks.
- **Result:** no mismatches outside the documented NaN payload caveat.

NaN handling: `support/serialization.py` compares binary64 bits exactly, except
when both values are NaN, where it compares NaN classification and sign. This
reflects Phase 2 evidence that CPython canonicalizes some binary16 NaN payloads
while Mojo preserves payload bits; canonical NaN pack bytes are still compared
exactly.

Overflow behavior at binary16/binary32 finite thresholds matched CPython in
golden, randomized, and error-contract tests (`value:` category).

## 8. Error-contract results

All error-contract test groups passed:

- **Invalid formats:** syntax errors produce `format:`; count/size overflows
  produce `size:`. Both implementations reject all tested invalid formats.
- **Deferred native formats:** `i`, `@i`, `n`, `@n`, `>n`, `>N`, `>P`, `<P`,
  `>0n` are rejected with `format:` and a `deferred`/`native` message. CPython
  accepts unprefixed/`@`/native `n` and rejects standard-mode `n`/`N`/`P`, as
  documented.
- **Value errors:** integer range failures, unsigned negative inputs, float
  overflow thresholds, wrong value kinds, wrong argument counts, `c` length
  errors, and `s`/`p` kind errors all produce `value:` and match CPython
  rejection categories.
- **Buffer/iteration errors:** short/long `unpack`, out-of-range
  `unpack_from`/`pack_into` extents, non-multiple `iter_unpack`, and zero-size
  or empty iteration formats produce `buffer:` and match CPython categories.
- **Atomicity:** rejected `pack_into` calls (module and `StructFormat`) leave
  the destination buffer byte-for-byte unchanged.
- **No process aborts:** mixed batches with valid and invalid cases return one
  framed result per case and exit successfully; no unchecked crash was observed.
- **Native allocation guard:** `pack(">2000000000s", [b""])` is rejected with
  `size:` before allocation (native-only DoS guard).
- **Documented deviations:** `unpack(">0p", b"")` returns empty bytes instead
  of CPython's `SystemError`; negative offsets are rejected with `offset:` for
  both `unpack_from` and `pack_into` (module and `StructFormat`), with
  `pack_into` leaving the destination unchanged.

## 9. Intentional deviations

The full decision table is in
[`compatibility-matrix.md`](compatibility-matrix.md). The Phase 2 deviations
were preserved and verified:

1. Mojo `Error` categories instead of Python exception classes/messages.
2. Eager `iter_unpack` list instead of a lazy generator.
3. Negative offsets rejected instead of CPython's narrow negative-offset rule.
4. Zero-length Pascal strings: `unpack`/`unpack_from` return empty bytes
   instead of CPython's `SystemError`; `pack_into` writes nothing instead of
   CPython's stray `0xff` length byte (expanded in Phase 4).
5. Native 1 GiB `pack` allocation guard.
6. String-only format input; raw-byte format strings deferred.
7. Mutable `Span[mut=True, UInt8, _]` for writable buffers.
8. Native `FieldSpec`/`StructFormat.fields()` metadata extension.
9. No dynamic Python object coercion (`__index__`, truthiness).
10. No Python buffer protocol/memoryview integration.
11. No lazy generators.
12. No `Struct` identity/cache semantics or global format cache.
13. No native `@` layout, alignment, or implicit native default.
14. No native-size `n`/`N` or pointer-size `P`.

Newly documented during Phase 3:

15. Non-ASCII format strings: CPython raises `UnicodeEncodeError`; native
    reports `format:` bad char. Both reject.
16. `q`/`Q` out-of-64-bit Python integers cannot be represented by the
    `Int64`/`UInt64` `StructValue` model or binary protocol; narrower width
    overflow behavior is fully tested.
17. Numeric NaN payload preservation is not guaranteed during binary16
    widening; classification and sign are compared instead.

## 10. Defects discovered and fixed

### Native library defect (fixed)

**Pascal-string packing content clamp for `count > 256`.**

- Reproduction: `pack(">300p", [b"a" * 300])`.
- CPython 3.12.3: length byte `0xff` (clamped to 255), followed by 299 content
  bytes (`min(len, count - 1)`), total 300 bytes.
- Native before fix: length byte `0xff`, but content truncated to 255 bytes and
  the remainder zero-padded.
- Root cause: `format.mojo` clamped the shared `capacity` to 255 and used it for
  both the length byte and copied content.
- Fix: content length is now `min(source_len, count - 1)`; only the length byte
  is clamped to 255.
- Regression coverage: native assertion in
  `tests/mojo/test_format.mojo::test_char_string_and_pascal_fields`
  (`long_encoded[299] == 97`) and golden case
  `p pack count 300 content clamp`; randomized string seed `20261234` also
  exercises it.

### Harness issues fixed during construction (not library defects)

- `support/format_spec.py`: `?` was missing from width calculation; fixed to
  width 1.
- `support/serialization.py`: CLI error frames carry raw UTF-8 message bytes;
  the decoder now reads them directly instead of expecting a length-prefixed
  string.
- `support/serialization.py`: added deviation-aware comparison for deferred
  native formats, `>0p` unpack, negative offsets, and the allocation-guard note.
- `support/serialization.py`: mapped CPython non-ASCII format
  `UnicodeEncodeError` to the normalized `format` category.
- Golden generator: added `format_pack` coverage and the Pascal clamp case.

## 11. Remaining mismatches and risks

- **Remaining mismatches outside documented deviations:** none observed in the
  208 golden cases, 4,000 seeded randomized cases, explicit differential cases,
  or error-contract suite.
- **Deferred feature parity:** native `@`/alignment, `n`/`N`/`P`, raw-byte
  format strings, negative-offset rule, buffer protocol, lazy generators, and
  Python object coercion are intentionally unsupported and explicitly rejected
  or type-constrained.
- **NaN payloads:** not compared bit-for-bit by design; numerical NaN
  classification and sign are verified.
- **64-bit value model:** Python integers outside `Int64`/`UInt64` cannot be
  supplied to the native API or protocol.
- **Fuzzing scope:** seeded generators are broad but deterministic; they are not
  an exhaustive proof of parser or codec safety.
- **Native tests are a separate Mojo testing layer:** they passed 27/27, but
  they do not replace differential validation.

## 12. Exact commands and actual results

All commands were run from the repository root.

```bash
# Oracle and toolchain
/usr/bin/python3.12 --version
# -> Python 3.12.3

MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo --version
# -> Mojo 1.2.0 (2016d0cd)

# Golden generation and drift check
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py
# -> wrote 208 golden cases to libraries/struct/tests/vectors/golden_cases.json
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py --check
# -> golden vectors: 208 cases match CPython 3.12.3

# Full library validation (vector drift + pytest + native tests)
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py struct
# -> golden vectors: 208 cases match CPython 3.12.3
# -> 33 passed in 4.98s
# -> test_codec: 5 passed; test_io: 5 passed; test_value: 3 passed;
#    test_format: 14 passed (27 native tests total)
# -> struct: all tests passed

# Compatibility suite directly
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python -m pytest -q libraries/struct/tests/python_compat
# -> 33 passed in 3.09s
```

Static and repository checks (final working tree):

```bash
.venv/bin/ruff check .
# -> All checks passed!

.venv/bin/ruff format --check .
# -> 270 files already formatted

git diff --check
# -> no output (pass)
```

Pixi was not available, so no Pixi solve/install/lockfile validation was run or
claimed.

## 13. Phase 4 handoff

- The differential suite is reproducible and all discovered native defects are
  fixed.
- Code review should focus on the Pascal-string fix in `format.mojo`, the
  private differential CLI, test harness error normalization, and the
  compatibility matrix.
- Phase 3 intentionally did not implement Phase 5 benchmarks or Phase 6 release
  tasks, and did not commit, push, tag, or publish anything.

## 14. Phase 4 addendum

Phase 4 reviewed the implementation and harness and reran all validation on the
updated working tree:

- Golden corpus expanded from 208 to **213 cases** (negative signed values for
  unsigned formats, `0p` `unpack_from`, and `0p` module/`StructFormat`
  `pack_into` deviation cases); all 213 pass and drift-check against exact
  CPython 3.12.3.
- The zero-length Pascal deviation now explicitly covers `unpack_from` and
  `pack_into` as well as `unpack`; native behavior remains safe (no bytes
  written, empty bytes returned) while CPython 3.12.3 raises `SystemError` or
  writes a stray `0xff` length byte at the offset despite size 0.
- Pytest suite expanded from 33 to **36 tests** with harness input-range and
  comparison-policy checks; native tests expanded from 27 to **28** with a
  zero-length Pascal `pack_into`/`unpack_from` regression.
- Harness integer serialization was hardened to reject out-of-range signed and
  unsigned inputs instead of masking them into the binary protocol; golden
  reference metadata now stores only the `struct.py` module filename for
  cross-host drift-check stability.
- No new native implementation defects were found in Phase 4. See
  [`PHASE4_REVIEW.md`](PHASE4_REVIEW.md) for the full findings, validation
  commands, and remaining risks.
