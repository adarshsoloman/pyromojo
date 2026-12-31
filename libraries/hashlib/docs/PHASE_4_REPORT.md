# Phase 4 report — Code Review & Documentation (`mojo_hashlib` v0.1.0)

## 1. Environment

| Component | Verified value |
|---|---|
| Repository branch | `main` |
| Mojo executable | `.pixi/envs/default/bin/mojo` |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` — `3.12.3` (OpenSSL 3.0.13) |
| Python driver | `.venv/bin/python` — `Python 3.13.14` |
| Ruff | `.venv/bin/ruff` — `0.17.4` |
| Pixi CLI | unavailable (`pixi` not found); no Pixi validation claimed |

## 2. Review scope

Inspected all production modules:

- `mojo/mojo_hashlib/__init__.mojo`
- `common.mojo`
- `state.mojo`
- `md5.mojo`
- `sha1.mojo`
- `sha2.mojo`
- `sha3.mojo`
- `blake2.mojo`
- `hash.mojo`

Inspected all native Mojo tests, Python smoke tests, differential infrastructure,
official vector fixtures, scripts, and living documentation under
`libraries/hashlib/`. Read the historical Phase 1, Phase 2, and Phase 3
reports. Git status was checked before and after review.

## 3. Architecture findings

- Module responsibilities are clear: shared constants/helpers in `common.mojo`,
  fixed-size internal state in `state.mojo`, family implementations in
  `md5.mojo`, `sha1.mojo`, `sha2.mojo`, `sha3.mojo`, and `blake2.mojo`, and
  public API/dispatch in `hash.mojo`.
- Dependencies are directed and understandable: family modules depend on
  `common.mojo` and `state.mojo`; `hash.mojo` dispatches to them; `__init__.mojo`
  re-exports only public API. No circular dependency was found.
- Internal `HashState` does not leak as a public export from `__init__.mojo`.
  The public `Hash` field was previously named `state`; it is now
  underscore-prefixed as `_state` and documented as internal.
- Default constructor metadata was duplicated between every constructor and
  `new()` dispatch. This was centralized in `_make_default_hash()` so names,
  digest sizes, and block sizes have one internal mapping.
- No large architectural rewrite was justified. The existing fixed-state design
  is appropriate for Mojo 1.2.0 and remains unchanged.

## 4. Mojo code quality

- `HashState` uses fixed-size `StaticTuple` storage, explicit value copying, and
  no borrowed caller spans. `Hash.copy()` copies metadata and state
  independently.
- Input spans are consumed synchronously by `update()` and constructors; no
  span is retained. Returned digest lists and hex strings are owned values.
- Integer widths and endian helpers are explicit. Hash round arithmetic uses
  defined wrapping 32/64-bit operations; byte counters carry into high words.
- No unnecessary dynamic dispatch, generic complexity, or new dependencies were
  introduced. Dispatch is a small tag-based switch over family functions.
- `_state` remains accessible as a Mojo struct field because Mojo 1.2 does not
  provide Python-style read-only/private field enforcement; the underscore name
  and documentation mark it as internal. Metadata fields remain documented as
  read-only by convention.
- `common.mojo` docstring was corrected to describe its actual rotation,
  endian, and byte-count helpers.

## 5. Algorithm review

Reviewed all 16 algorithm implementations without rewriting cryptographic
primitives:

- **MD5 and SHA-1:** constants, round functions, padding, 64-bit bit-length
  encoding, endian packing, and output ordering reviewed; vectors and
  differential cases pass.
- **SHA-224/256/384/512 and SHA-512/224/256:** distinct IVs, message schedules,
  round constants, 64-bit/128-bit length packing, and truncation reviewed;
  vectors and differential cases pass.
- **SHA3-224/256/384/512 and SHAKE-128/256:** Keccak-f[1600] lane ordering,
  rotation/round constants, rate handling, domain suffixes `0x06`/`0x1f`,
  padding, and multi-rate squeezing reviewed; vectors and differential cases
  pass.
- **BLAKE2b/BLAKE2s:** parameter blocks, 32/64-bit compression, counters, final
  flags, keyed first block handling, tree parameters, validation, and digest
  truncation reviewed; full parameter matrix and differential cases pass.
- No algorithm source was rewritten or optimized in Phase 4.

## 6. API review

- Public exports remain the approved v0.1.0 surface: `Hash`, 14 module-level
  constructors, `new()`, `algorithms_guaranteed()`, `algorithms_available()`,
  typed BLAKE2 options, and public constants.
- No excluded API was added (`pbkdf2_hmac`, `scrypt`, `file_digest`, host-only
  algorithms, Python exception classes, or Python buffer protocol).
- `sha512_224` and `sha512_256` remain reachable only through `new()` and
  `algorithms_available()`, as documented.
- BLAKE2 typed deviations remain explicit: `node_offset` is `UInt64`,
  `last_node` is `Bool`, and parameterized BLAKE2 uses options structs.
- `usedforsecurity` remains a typed no-op.
- Fixed-output length validation was tightened: any explicit length other than
  the documented default sentinel `-1` now raises the `value:` category instead
  of silently treating other negatives as omitted.

## 7. Error handling

- Error categories remain deterministic: `algorithm:`, `value:`, `overflow:`,
  `length:`, `size:`, and `buffer:`.
- Phase 3 differential error mappings remain valid after review changes.
- Boundary coverage includes invalid BLAKE2 ranges/overflow, unsupported names,
  missing/negative SHAKE lengths, fixed-output length misuse, and Mojo-only
  SHAKE output guards.
- The fixed-output negative-length gap was corrected and covered by a native
  regression assertion.

## 8. Security review

Verified against `docs/SECURITY_ANALYSIS.md`:

- MD5 and SHA-1 remain documented as legacy/collision-broken compatibility
  algorithms, not safe defaults for new security-sensitive designs.
- BLAKE2 keyed mode is documented as a MAC, not a password KDF.
- BLAKE2 key/salt/person spans are copied into owned options/state. The
  implementation clears temporary pending keyed state blocks after compression
  and cloned finalization buffers; it does **not** claim secure erasure,
  memory locking, or protection from compiler/OS copies. Options key storage
  remains caller-owned.
- `MAX_OUTPUT_BYTES` is a logical output guard, not a process RSS ceiling or
  complete DoS guarantee.
- No constant-time guarantee is claimed; no FIPS provider or security policy is
  implemented; `usedforsecurity` is a no-op.
- Input ownership, state copying, and error paths do not retain caller spans or
  expose pointers.

## 9. Documentation review

Updated living documentation:

- `README.md`: Phase 4 status, reviewed implementation notes, documentation link.
- `docs/API_SCOPE.md`: Phase 4 status, internal `_state` note, stricter fixed
  length semantics.
- `docs/ARCHITECTURE.md`: Phase 4 status, `_state` field, centralized default
  metadata mapping, Phase 5 boundary.
- `docs/COMPATIBILITY_MATRIX.md`: Phase 3 differential validation evidence and
  reviewed status.
- `docs/ERRORS.md`: fixed length rule and Phase 3 error-validation evidence.
- `docs/SECURITY_ANALYSIS.md`: Phase 3 validation summary and corrected
  compatibility limitation wording.

Historical `docs/PHASE_1_REPORT.md`, `docs/PHASE_2_REPORT.md`, and
`docs/PHASE_3_REPORT.md` were preserved without rewriting.

README examples were compiled with the pinned Mojo compiler in a temporary
program; the example API calls, BLAKE2 options, and SHAKE calls compile.

## 10. Changes made

### Production code

| File | Issue | Root cause | Correction | Regression coverage |
|---|---|---|---|---|
| `mojo/mojo_hashlib/hash.mojo` | Internal state was exposed as public field `state` | Internal `HashState` field used a public-style name | Renamed field to `_state`, updated all internal references, documented it as internal | Full native, smoke, differential, and vector suites passed; metadata/copy/state tests unchanged |
| `mojo/mojo_hashlib/hash.mojo` | Fixed-output `digest(-2)`/`hexdigest(-2)` silently behaved like default | Validation only rejected `length >= 0` | Reject any explicit length other than `-1` with the existing `value:` error | Added negative-length assertions to `tests/mojo/test_api.mojo::test_fixed_digest_rejects_length` |
| `mojo/mojo_hashlib/hash.mojo` | Default constructor metadata repeated across constructors and `new()` | Each constructor repeated name, digest size, and block size literals | Added internal `_make_default_hash()` as the single metadata/init mapping; constructors and `new()` delegate to it | Full native/differential suite passed with identical digests and metadata |
| `mojo/mojo_hashlib/common.mojo` | Module docstring overstated checked helpers | Docstring described helpers not present | Corrected docstring to match rotation/endian/byte-count utilities | Documentation-only; compile and tests passed |

No cryptographic primitive, state layout, public algorithm set, or BLAKE2
parameter type was changed.

### Tests and documentation

- `tests/mojo/test_api.mojo`: added negative fixed-length regression assertions.
- `docs/PHASE_4_REPORT.md`: created this report.
- Updated living docs listed in section 9.

## 11. Regression results

Commands executed with the pinned environment:

```bash
.venv/bin/python libraries/hashlib/tests/run_tests.py
.venv/bin/python libraries/hashlib/scripts/run_differential.py
.venv/bin/python libraries/hashlib/scripts/run_official_vectors.py
.venv/bin/ruff check libraries/hashlib
.venv/bin/ruff format --check libraries/hashlib
.venv/bin/python -m compileall -q libraries/hashlib
.venv/bin/python libraries/hashlib/scripts/validate_artifacts.py
/usr/bin/python3.12 libraries/hashlib/python_reference/cpython_behavior_probes.py --check
.venv/bin/python libraries/hashlib/probes/run_probes.py --check
git --no-pager diff --check
```

Results:

| Suite | Result |
|---|---:|
| Native Mojo tests | 44 passed, 0 failed |
| Python smoke tests | 4 passed, 0 failed |
| Differential corpus | 5,190 total: 5,181 passed, 9 expected deviations, 0 failed |
| Mojo SHAKE guard checks | 4 passed, 0 failed |
| Official known-answer vectors | 59 passed, 0 failed |
| Randomized differential cases | 300 (160 basic + 80 incremental + 60 BLAKE2) |
| README example compilation | Passed with pinned Mojo |
| Ruff check and format check | Passed |
| Python byte-compilation | Passed |
| JSON/TOML/Markdown validation | Passed |
| Phase 1 oracle and Mojo probe checks | Passed |
| `git diff --check` | Clean |

## 12. Outstanding issues

- No critical or high-severity review defects remain.
- `Hash._state` is still a public Mojo field by language convention; it is
  underscore-prefixed and documented internal rather than access-controlled.
- Exact 1 GiB SHAKE boundary allocation is intentionally not executed; the
  above-boundary guard checks pass, and the logical nature of
  `MAX_OUTPUT_BYTES` remains documented.
- BLAKE2 key erasure remains best-effort, not a secure-erasure guarantee.
- `pbkdf2_hmac`, `scrypt`, `file_digest`, and host-only algorithms remain
  deferred/excluded by approved scope.
- Performance benchmarking and optimization are intentionally deferred to
  Phase 5.
- Algorithm-name lists (`algorithms_guaranteed` and `algorithms_available`)
  remain explicit sorted specification lists; centralizing them was not
  necessary for this fixed v0.1.0 surface.

## 13. Final assessment

The implementation is maintainable, modular, documented, and consistent with
the approved v0.1.0 scope. All regression, differential, known-answer, static,
and artifact checks pass. The library is ready for Phase 5 performance
benchmarking.

## 14. Git status

Only untracked `libraries/hashlib/` files are present. No root files, other
libraries, commits, tags, or remotes were modified. No commit, push, tag, or
release was created.
