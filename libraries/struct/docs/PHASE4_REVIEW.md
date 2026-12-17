# Struct Phase 4 review report

## A. Review summary

Phase 4 reviewed the complete native `mojo_struct` implementation, public API,
native tests, differential harness, golden corpus, randomized generators, and
documentation for the v0.1.0 supported subset.

Files reviewed:

- `libraries/struct/mojo/mojo_struct/{__init__,codec,writer,reader,value,format}.mojo`
- `libraries/struct/tests/mojo/{test_codec,test_io,test_value,test_format,test_support}.mojo`
- `libraries/struct/tests/python_compat/` harness, CLI, tests, and generators
- `libraries/struct/tests/vectors/` generator, golden corpus, and README
- `libraries/struct/README.md`, `IMPLEMENTATION_NOTES.md`, and design/compatibility docs

Overall assessment: the implementation is coherent, predominantly native Mojo,
and well bounded. Module boundaries are clean: `codec` owns scalar endian/IEEE
and bounds primitives, `writer`/`reader` compose it for typed I/O, `value` owns
the flat tagged model, and `format` composes all three for CPython-compatible
layouts. `__init__.mojo` re-exports the documented public surface without
exposing internal helpers such as `write_zeros_at`.

No new native implementation defects were found during Phase 4. Review work
focused on hardening the differential harness, expanding the documented
zero-length Pascal deviation from targeted probes, strengthening golden/test
reliability, and correcting stale or contradictory documentation. All existing
Phase 3 behavior and the Phase 3 Pascal-string fix were preserved.

## B. Findings

| ID | Severity | File / function | Description | Resolution |
|---|---|---|---|---|
| F-01 | Medium | `tests/python_compat/support/serialization.py` (`int_value`, `uint_value`, `_encode_value`) | Protocol encoding masked out-of-range signed/unsigned integers with `& UINT64_MASK`. A negative `uint` could silently wrap to `UINT64_MAX` for native while CPython received the negative Python integer, breaking input equivalence between the two implementations. | **Fixed.** Constructors and encoder now range-check `Int64`/`UInt64`; `uint_value(-1)` error test uses `int_value(-1)` (native `SV_UINT` cannot be negative); added `test_harness.py` regression checks. |
| F-02 | Medium | `docs/compatibility-matrix.md`, `support/serialization.py`, `support/generators.py`, `test_error_contract.py`, `tests/mojo/test_format.mojo` | Phase 3 documented `unpack(">0p")` but not all zero-length Pascal behavior. Targeted probes confirmed CPython `unpack_from(">0p")` also raises `SystemError`, and CPython `pack_into(">0p")`/`StructFormat.pack_into` writes a stray `0xff` length byte at the offset despite total size 0. Native returns empty bytes and writes nothing, consistent with declared size 0 and `pack_into` atomicity. | **Documented and tested deviation (native behavior retained).** Compatibility matrix extended; golden cases added for `unpack_from`, module `pack_into`, and `StructFormat.pack_into`; comparison helper, error-contract test, and native regression test added. |
| F-03 | Low | `tests/vectors/generate_vectors.py`, `golden_cases.json` | Golden metadata stored the absolute `struct_file` path (`/usr/lib/python3.12/struct.py`). Drift checks could falsely fail on another host with exact CPython 3.12.3 installed at a different stdlib path. | **Fixed.** Corpus records only the module filename `struct.py`; corpus regenerated and tests/docs updated. |
| F-04 | Low | `tests/python_compat/test_golden_vectors.py` | `test_golden_vectors_match_native` re-ran the oracle instead of comparing native results against stored golden expectations; golden `Case` objects also lacked `index` in failure diagnostics. | **Fixed.** Native test now compares against stored `expected`; separate test re-verifies stored expectations against exact CPython 3.12.3; `index` preserved for failure messages. |
| F-05 | Low | `IMPLEMENTATION_NOTES.md`, `docs/api-scope.md`, `docs/architecture.md`, `docs/toolchain-feasibility.md`, `README.md`, `docs/PHASE3_REPORT.md` | Stale or contradictory Phase 1/2 statements: `offset:` documented as covering out-of-range offsets (actual out-of-range extents report `buffer:`), `s`/`p` described as rejecting truncated/oversized values (they truncate/pad), repeat-count-followed-by-whitespace parser error misstated, Phase 3 "not started" status phrases left in design/feasibility docs, and Phase 3 report lacked the expanded zero-length Pascal deviation. | **Fixed.** All listed documents updated to match actual behavior and Phase 3/4 status. |
| F-06 | Low | `mojo_struct/format.mojo` (`StructFormat` fields), `reader.mojo` (`BinaryReader.position`) | Implementation fields on `StructFormat` (`original_format`, `byte_order`, `parsed_fields`, `total_size`) are accessible in Mojo 1.2 (verified by probe). Unsolicited direct mutation can violate parser invariants; `BinaryReader.position` is similarly public and `remaining()` assumes its invariant. Documented APIs (`format()`, `size()`, `fields()`, `seek()`) do not require direct mutation. | **Documented; not changed.** Hiding/renaming fields would be an API-breaking change; README/IMPLEMENTATION_NOTES now instruct callers to treat exposed state as read-only. Recommend future encapsulation. |

No Critical or High findings were identified.

## C. Ownership and safety

### Copy, move, and deinitialization

- `StructValue.__copyinit__` deep-copies `bytes_value` with `List(copy=...)`;
  `__moveinit__` transfers the list with `^`; `from_bytes` copies from a borrowed
  span; `as_bytes` returns an independent copy. Native tests verify copy
  independence, move transfer, and field accessors.
- `StructFormat.__copyinit__` deep-copies `parsed_fields`; `__moveinit__` moves
  the format string and field list; `fields()` returns another independent copy.
- `BinaryWriter` owns its `List[UInt8]`; `BinaryReader` takes ownership of a
  moved-in list. Callers retaining storage pass `.copy()` (tested).
- Explicit `__deinit__` bodies are empty, matching the repository convention
  that Mojo destroys fields after the body; no leak or double-free evidence was
  found in tests or review.
- No borrowed `Span` is stored inside a struct; spans are function parameters,
  avoiding lifetime-parameterization problems.

### Bounds and overflow safety

- `check_buffer_range` rejects negative offsets/widths and uses subtraction-safe
  `offset > buffer_len or width > buffer_len - offset`, avoiding `offset + width`
  overflow in the check itself.
- Every scalar `*_at` read/write checks its range before indexing.
- `BinaryReader` read methods update `position` only after a successful read;
  failed reads leave the cursor unchanged (tested for buffer, negative count,
  and float reads). `remaining()` relies on position invariants.
- Parser repeat counts use checked decimal accumulation capped at `INT_MAX`;
  fixed-width fields check `count * width` before multiplication and cumulative
  `total_size` before addition.
- Field offsets are bounded by `total_size`; `pack_into`/`unpack_from` validate
  `offset` first and compare against `len(buffer) - offset`, so
  `start_offset + field.offset` cannot overflow in internal loops.
- `iter_unpack` requires nonzero `total_size` and divisible buffer length;
  `index * total_size` stays at or below buffer length.
- `pack_into` validates offset/extent and all values before writing; all writes
  are bounds-checked again per field. Rejected calls leave destinations unchanged
  (tested for module and `StructFormat` paths).
- `MAX_PACK_BYTES = 1 GiB` guard runs before the output `List` allocation in
  `StructFormat.pack` (after value-count/kind validation); `calcsize` and
  `pack_into` are deliberately unaffected.

Direct mutation of exposed `StructFormat` internals is the only identified way
to violate internal invariants; normal documented API paths validate all inputs.

## D. Compatibility review

### Integer encoding and endianness

- Signed ranges (`b/h/i/l/q`) and unsigned ranges (`B/H/I/L/Q`) are validated
  before masking; signed packing uses two's-complement `int_bits & mask`, and
  unpacking sign-extends widths 1/2/4 while width 8 uses `Int64(from_bits=...)`.
- Typed `writer`/`reader` and format code both flow through the same codec
  endian helpers; no divergent conversion logic found.
- Endianness for `=`, `<`, `>`, `!` is consistent; `=` uses `Endian.native()`
  (conditional native test on this little-endian host).
- Negative-to-unsigned inputs cannot exist in `SV_UINT`; the native value model
  rejects mismatched signed tags with `value:`. Golden and error-contract cases
  now cover negative signed inputs against unsigned formats.

### Floating point

- `float64_to_f16_bits`/`float64_to_f32_bits` preserve special values via
  exponent-all-ones bypass, reject finite values at CPython's overflow
  thresholds (`>= 65520.0`, `>= 3.4028235677973366e38`), and reject all-ones
  exponent results. `Float16`/`Float32` decode widens through typed bit
  construction; `Float64` uses bitcast.
- Signed zero, subnormals, infinities, and NaNs are covered by native tests,
  golden cases, and 1,000 seeded random float cases. No conversion defect was
  found; NaN payload policy remains documented as classification/sign comparison
  with exact canonical pack bytes.

### Strings, Pascal strings, and padding

- `s` copies up to count bytes and zero-pads; unpack reads the full field.
- `p` length byte is capped at 255 while content copies up to `count - 1`; the
  Phase 3 `>300p` content-clamp fix is present and still covered by native
  assertions and golden case `p pack count 300 content clamp`.
- Zero-length `0p` now has explicit native, golden, and contract coverage for
  `unpack`, `unpack_from`, `pack_into`, and `StructFormat.pack_into`; native
  writes nothing/returns empty bytes.
- `c` enforces exactly one byte; `x` zeroes pad regions on pack/pack_into and
  emits no values; repeated fields produce the expected value counts.

### Format parser and errors

- Prefixes, whitespace skipping, leading zeros, repeat-count overflow, deferred
  `n`/`N`/`P`, unprefixed/`@` rejection, non-ASCII rejection, and malformed item
  errors match the compatibility matrix and Phase 3 oracle results.
- Documentation now correctly distinguishes `offset:` (negative format offsets
  and reader `seek`) from `buffer:` (out-of-range extents), and clarifies that
  `s`/`p` truncate/pad rather than erroring on length.
- Module functions and `StructFormat` methods share the same implementation
  path and error categories; argument counts/kinds are validated before writes.

## E. Test quality

### Golden vectors

- Corpus reviewed: 213 cases after Phase 4 (208 baseline + 5 targeted), covering
  all 12 categories and all module/`StructFormat` operations. No duplicate or
  redundant case blocks were found.
- Phase 4 additions are high-value: negative signed inputs for unsigned formats
  (`>B`, `>Q`) and zero-length Pascal `unpack_from`/`pack_into` deviations.
- Generation uses the independent reference runner under exact `/usr/bin/python3.12`;
  drift check is deterministic and now host-path-independent. The `300p`
  regression and all intentional deviations are represented.

### Randomized tests

- 9 categories, 4,000 cases, distinct documented seeds; generation is
  deterministic and reproducibility-tested. Float generation includes explicit
  boundary/special pools beyond uniform random bits; format generation mixes
  valid, whitespace, zero-count, and invalid grammar.
- Randomized tests complement golden cases; no exhaustive-coverage claim is
  made.

### Native tests

- 28 tests after Phase 4 (5 codec, 5 I/O, 3 value, 15 format). They cover
  ownership/copy independence, cursor preservation, bounds/range errors, float
  boundaries, parser errors, Pascal/string/padding, allocation guard, and eager
  iteration.
- New `test_zero_pascal_pack_into_and_unpack_from` locks the documented `0p`
  behavior for module and `StructFormat` paths.

### Harness reproducibility and reliability

- Oracle is pinned to `/usr/bin/python3.12` with version `3.12.3` assertions in
  both runner and harness; Mojo is pinned to `1.2.0 (2016d0cd)`.
- Inputs use a deterministic binary frame protocol; both implementations receive
  equivalent serialized values; process failures raise test errors rather than
  being treated as expected results.
- `support/serialization.py` now rejects unrepresentable integer values instead
  of masking them (F-01), and `test_harness.py` directly tests range checks, NaN
  comparison policy, and error-category normalization.
- A targeted 290-case ad hoc probe (Pascal counts 1–300, whitespace/leading-zero
  formats, zero-count/mixed fields, boundary offsets) found only the documented
  `>0p` deviations and no other mismatch.
- Golden native comparison now consumes stored expectations (F-04), preventing
  accidental oracle-only verification.

## F. Documentation changes

- `libraries/struct/README.md` — status advanced to Phase 4 complete/Phase 5
  pending; counts updated (213 golden, 36 pytest, 28 native); zero-length Pascal
  behavior, `FieldSpec.kind`, read-only `StructFormat` state, and docs index
  updated.
- `libraries/struct/IMPLEMENTATION_NOTES.md` — status, `StructFormat` exposed
  fields caution, accurate `offset:` category wording, zero-length Pascal
  semantics, NaN/test counts, Phase 4 review summary, and Phase 3/4 test
  commands/results updated.
- `libraries/struct/docs/compatibility-matrix.md` — zero-length Pascal row
  expanded (`unpack_from`/`pack_into`), negative unsigned clarification, Phase 4
  status/deviations section added.
- `libraries/struct/docs/architecture.md` — implementation status updated;
  validate-before-mutate wording made factual; parser error behavior corrected;
  test/integration status updated to reflect differential harness/CLI/vectors.
- `libraries/struct/docs/api-scope.md` — status updated through Phase 4; error
  contract corrected (`offset:` vs `buffer:`, `s`/`p` length behavior, allocation
  guard, zero-length Pascal); implementation status updated.
- `libraries/struct/docs/toolchain-feasibility.md` — Phase 3/4 status for float
  validation, Pixi unavailability recheck, and final validation note updated.
- `libraries/struct/docs/PHASE3_REPORT.md` — zero-length Pascal deviation
  corrected and Phase 4 addendum added with corpus/test count changes and
  harness hardening.
- `libraries/struct/tests/python_compat/README.md` — harness inventory,
  harness-integrity tests, deviation coverage, and golden count updated.
- `libraries/struct/tests/vectors/README.md` — 213-case count and normalized
  reference metadata documented.
- `libraries/struct/docs/PHASE4_REVIEW.md` — this report.

No native implementation source file changed in Phase 4; the Phase 3
`format.mojo` Pascal fix remains the last implementation change.

## G. Final validation

All commands were run from the repository root after the final edits:

```bash
# Pinned versions (rechecked)
/usr/bin/python3.12 --version
# -> Python 3.12.3

MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo --version
# -> Mojo 1.2.0 (2016d0cd)

which pixi
# -> no output (Pixi CLI unavailable)

# Golden generation and drift check
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py
# -> wrote 213 golden cases to libraries/struct/tests/vectors/golden_cases.json
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py --check
# -> golden vectors: 213 cases match CPython 3.12.3

# Full library validation (vector drift + pytest + native Mojo tests)
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python scripts/run_library_tests.py struct
# -> golden vectors: 213 cases match CPython 3.12.3
# -> 36 passed in 4.70s
# -> test_codec: 5 passed; test_io: 5 passed; test_value: 3 passed;
#    test_format: 15 passed (28 native tests total)
# -> struct: all tests passed

# Differential/contract suite directly
env PATH="$PWD/.pixi/envs/default/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
  MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .venv/bin/python -m pytest -q libraries/struct/tests/python_compat
# -> 36 passed in 3.26s

# Static and repository checks
.venv/bin/ruff check .
# -> All checks passed!
.venv/bin/ruff format --check .
# -> 271 files already formatted
git diff --check
# -> no output (pass)
```

Comparison to Phase 3 baseline:

| Check | Phase 3 | Phase 4 final | Explanation |
|---|---:|---:|---|
| Golden vectors | 208 passed | 213 passed | 5 targeted review/deviation cases added; all pass against exact oracle |
| Randomized cases | 4,000 passed | 4,000 passed | Seeds/counts unchanged; harness range hardening did not alter valid generated inputs |
| Pytest tests | 33 passed | 36 passed | 3 harness-integrity tests added; error-contract zero-Pascal test expanded |
| Native tests | 27 passed | 28 passed | 1 focused zero-length Pascal regression test added |
| Native source defects | 1 fixed (Pascal content clamp) | 0 new | Phase 3 fix preserved and revalidated |
| Ruff / formatting / diff check | pass | pass | 271 Python files formatted in final tree |

Pixi was unavailable (`which pixi` empty), so no Pixi solve/install, root
orchestration, or lockfile validation was claimed.

## H. Remaining risks

### Known limitations (intentional/deferred)

- Native `@` alignment/default, `n`/`N`/`P`, raw-byte format strings, CPython's
  negative-offset rule, Python buffer protocol/memoryview, dynamic Python object
  coercion, lazy generators, `Struct` identity/cache semantics, and Python
  exception-class/message parity remain deferred by design.
- Zero-length Pascal differs intentionally: native returns empty bytes for
  `unpack`/`unpack_from` and writes nothing for `pack_into`; CPython raises
  `SystemError` or writes a stray `0xff` byte.
- Native `pack` enforces a documented 1 GiB allocation guard; CPython does not.
- `StructValue` uses 64-bit signed/unsigned storage; Python integers outside
  `Int64`/`UInt64` cannot be supplied, and unsigned fields cannot accept negative
  values.
- NaN payload preservation is not guaranteed for binary16 widening; comparison
  policy and docs remain aligned.
- `StructFormat` internal fields and `BinaryReader.position` are publicly
  accessible; callers must treat them as read-only (F-06).
- `iter_unpack` is eager, which has different memory behavior from CPython's
  lazy generator.

### Unresolved defects

- None identified in the native implementation during Phase 4.
- Open API-hardening recommendation (F-06): consider field encapsulation for
  `StructFormat`/`BinaryReader` in a future release, but it would be an API
  change and was not made here.

### Environmental/validation scope

- Validation ran on this little-endian x86-64 Linux host; big-endian/native-ABI
  behavior and cross-platform native `@` remain outside the supported scope.
- Seeded and targeted tests are broad but not an exhaustive formal proof.
- Pixi orchestration and lockfile validation remain unverified because Pixi is
  unavailable.

## I. Git status

- Branch: `main`
- HEAD: `4e6524f` (`feat(struct): add CPython 3.12.3 differential validation (Phase 3)`)
- Working tree (uncommitted Phase 4 changes):
  - Modified: `libraries/struct/IMPLEMENTATION_NOTES.md`, `libraries/struct/README.md`, `libraries/struct/docs/PHASE3_REPORT.md`, `libraries/struct/docs/api-scope.md`, `libraries/struct/docs/architecture.md`, `libraries/struct/docs/compatibility-matrix.md`, `libraries/struct/docs/toolchain-feasibility.md`, `libraries/struct/tests/mojo/test_format.mojo`, `libraries/struct/tests/python_compat/README.md`, `libraries/struct/tests/python_compat/support/generators.py`, `libraries/struct/tests/python_compat/support/serialization.py`, `libraries/struct/tests/python_compat/test_error_contract.py`, `libraries/struct/tests/python_compat/test_golden_vectors.py`, `libraries/struct/tests/vectors/README.md`, `libraries/struct/tests/vectors/generate_vectors.py`, `libraries/struct/tests/vectors/golden_cases.json`
  - New: `libraries/struct/tests/python_compat/test_harness.py`, `libraries/struct/docs/PHASE4_REVIEW.md`
- No commit, push, tag, or release was performed in Phase 4.
