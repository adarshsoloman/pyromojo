# Compatibility sign-off — `base64` v0.1.0 (Stage 3)

Reference oracle: exact CPython 3.12.3 at `/usr/bin/python3.12`.
Implementation toolchain: pinned `Mojo 1.2.0 (2016d0cd)` at
`.pixi/envs/default/bin/mojo`.

Stage 3 executed the full differential campaign, expanded deterministic golden
vectors to 4,125 cases, ran 60,000 valid + 60,000 malformed seeded randomized
cases, boundary/large-payload campaigns, round-trip/metamorphic properties,
adversarial/CLI-framework safety tests, and regression coverage. One genuine
Base32 defect (`map01` translation vs padding-strip ordering) was found and
fixed; all campaigns pass after the fix. Evidence details are in
`DIFFERENTIAL_TEST_REPORT.md`.

## 1. Function-by-function compatibility status

Status vocabulary:
- **Exact behavior verified** — output bytes, accept/reject behavior, error
  category and normalized error condition detail verified against CPython
  3.12.3 across golden, randomized, boundary, and property campaigns (with the
  common intentional error-model/type deviations noted in §2).
- **Behavior verified with documented deviation** — CPython-compatible
  behavior verified on the supported surface, with an explicit API/behavior
  deviation documented in §2.
- **Not verified** — no executed compatibility evidence.
- **Known incompatibility** — a verified behavioral mismatch exists.

| Function / symbol | Status | Tested input/option coverage and evidence | Notes / deviations |
|---|---|---|---|
| `b16encode` | **Exact behavior verified** | 10,000 valid randomized cases; 602 golden cases incl. all 256 single-byte values, all-byte payload, random/boundary lengths up to 4,096; round-trip uppercase property | Byte output exact; no input-type/wrapper semantics copied |
| `b16decode` | **Exact behavior verified** | 10,000 valid + 10,000 malformed randomized; golden casefold/lowercase/mixed/invalid/odd-length ordering; round-trip; adversarial edges | Error class/message intentionally native (`alphabet:`/`length:`) |
| `b32encode` | **Exact behavior verified** | 10,000 valid Base32/hex randomized (encode/decode mixed), golden lengths 0–40 plus boundaries to 1,024, RFC vectors, round-trip/block properties | Exact bytes/padding |
| `b32decode` | **Exact behavior verified** | 10,000 valid + 10,000 malformed randomized; padding/casefold/map01 ordering; all 256 single-byte map01 values regression (2,048 cases); golden map01/padding matrix; adversarial edges | Fixed map01 translate-before-padding-strip defect; matches CPython ordering incl. `map01=b"="`; native error model |
| `b32hexencode` | **Exact behavior verified** | Golden vectors/lengths, 10,000 valid campaign split, alphabet/round-trip properties | No map01 (matches CPython) |
| `b32hexdecode` | **Exact behavior verified** | 10,000 valid + 10,000 malformed campaign; casefold/lowercase rejection/acceptance; padding/length; adversarial edges | Native error model |
| `b64encode` | **Exact behavior verified** | 10,000 valid randomized; 404+184 golden cases; altchars matrix incl. overlap/invalid length; round-trip/URL-safe translation properties | `with_altchars` invalid length is `value:` error (CPython `AssertionError`) |
| `b64decode` | **Exact behavior verified** | 10,000 valid + 10,000 malformed randomized; strict/permissive, altchars, padding/ordering; systematic short-string golden matrix; curated quirks (`YWJj====` strict accepted, `YQ===` strict rejected); round-trip/metamorphic; adversarial | Error category + normalized condition detail verified (`leading`/`discontinuous`/`excess`/`incorrect` padding, alphabet/length); raw text/class intentionally native |
| `standard_b64encode` | **Exact behavior verified** | Golden short/long lengths, 10,000 campaign subset, round-trip | Same standard alphabet |
| `standard_b64decode` | **Behavior verified with documented deviation** | Golden len 0–16 + long, round-trip; randomized valid/malformed campaign (wrapper cases use `validate=False`) | Mojo adds optional `validate: Bool = False` parameter; CPython wrapper accepts only `s`. With `validate=False` behavior matches CPython exactly |
| `urlsafe_b64encode` | **Exact behavior verified** | Golden lengths, 10,000 campaign subset, round-trip/translation properties | `-`/`_` alphabet, padding retained |
| `urlsafe_b64decode` | **Behavior verified with documented deviation** | Golden mixed-symbol cases, round-trip, randomized valid/malformed; accepts `+`/`/` as CPython does | Mojo adds optional `validate: Bool = False` parameter; CPython wrapper accepts only `s`. Default behavior matches CPython exactly |
| `encodebytes` | **Exact behavior verified** | Golden lengths 0–120 + boundaries to 4,096; 10,000 valid campaign; round-trip line layout/chunk equivalence | Exact for byte spans; Python `str`/memoryview type checks intentionally absent (typed span API) |
| `decodebytes` | **Exact behavior verified** | Golden encoded lengths/whitespace/malformed; 10,000 valid + 10,000 malformed campaign; round-trip | Permissive Base64 decode matches; typed span only |
| `MAXLINESIZE`, `MAXBINSIZE` | **Exact behavior verified** | Native assertions and golden multiline layout (76/57) | Exact constants |
| `b85encode` | **Exact behavior verified** | 10,000 valid campaign; 1,011 golden cases incl. all 256 single-byte values, lengths 0–20 + long boundaries, pad modes, round-trip/block properties | Exact bytes; no shorthand |
| `b85decode` | **Exact behavior verified** | 10,000 valid + 10,000 malformed randomized; golden overflow/final-group/invalid cases; adversarial edges; normalized detail checks preserve bad-char position and overflow hunk offset | Error model native; category/detail verified |
| `a85encode` | **Exact behavior verified** | 10,000 valid campaign; 667 golden cases incl. foldspaces/pad/adobe/wrapcol matrix (negative nonzero, long lengths), shorthand properties; adversarial extreme wrapcol/alt options; round-trip | Exact bytes/options; `A85EncodeOptions` struct API |
| `a85decode` | **Exact behavior verified** | 10,000 valid + 10,000 malformed randomized; golden `z`/`y` placement, Adobe framing, ignorechars variants, overflow/final-group sentinel; adversarial options; round-trip | `A85DecodeOptions` mask represents default/custom/empty ignore set; category/detail verified |
| `MAX_OUTPUT_BYTES` (Mojo-only) | **Intentional native guard** | Native safety tests for boundary/overflow/negative arithmetic | Documented deviation: CPython has no fixed 1 GiB limit |

Deferred/excluded by Stage 1 scope and not part of this sign-off:
`encode(input, output)`, `decode(input, output)`, `main()`/`python -m base64`,
public `*_into`, streaming classes, SIMD paths. See §3.

Base85 and Ascii85 release gate: **PASSED** (see
`DIFFERENTIAL_TEST_REPORT.md` §10). No remaining Base85/Ascii85
incompatibility was found.

## 2. Explicit intentional deviations

1. **Types:** Native API accepts `Span[UInt8, _]` and returns owned
   `List[UInt8]`; CPython accepts bytes-like objects/ASCII `str` and returns
   `bytes`. No Python runtime, buffer protocol, memoryview format/dimension
   checks, or implicit `str` coercion.
2. **Error model:** Mojo raises `Error` with deterministic prefixes
   (`alphabet:`, `padding:`, `length:`, `overflow:`, `value:`, `size:`, plus
   internal `buffer:` range helper). Python exception classes and exact messages
   are intentionally not reproduced. Differential tests verify accept/reject
   behavior, category, and normalized condition detail (including Base85
   positions/overflow hunk offsets), not raw Python text.
3. **Non-ASCII/str inputs:** Not applicable to typed span API; byte data outside
   ASCII follows bytes semantics (e.g. discarded in permissive Base64).
4. **Legacy input-type checks:** `encodebytes`/`decodebytes` do not emulate
   Python memoryview format/dimension errors because inputs are typed spans.
5. **Option validation errors:** `altchars`/`map01` invalid lengths raise
   controlled `value:` errors instead of `AssertionError`. `map01` validation
   occurs in `b32decode` after the input-length check to preserve CPython
   ordering.
6. **Allocation guard:** Allocating public APIs reject computed output > 1 GiB
   (`MAX_OUTPUT_BYTES`) or size-arithmetic overflow with `size:` before
   allocation. CPython has no such fixed limit. Giant allocation is not
   exercised; guard arithmetic is tested natively.
7. **Wrapper API extension:** Mojo `standard_b64decode`/`urlsafe_b64decode`
   accept optional `validate: Bool = False`; CPython wrappers accept only `s`.
   Default `validate=False` behavior matches CPython; differential cases for
   wrappers use no `validate`.
8. **Excluded features:** file-object `encode`/`decode`, CLI `main`, public
   `*_into`, streaming, and SIMD are not implemented in v0.1.0.
9. **Pixi environment:** `pixi` CLI is unavailable in this environment;
   `libraries/base64/pixi.toml` exists following repository convention, but no
   Pixi solve/lock validation is claimed and no `pixi.lock` exists.

## 3. Unsupported behavior

- Python `str`, `bytearray`, `memoryview`, `array` inputs and Python `bytes`
  return type (callers convert with `as_bytes()` and use `List[UInt8]`).
- Python `TypeError`/`ValueError`/`binascii.Error`/`AssertionError` classes and
  exact CPython error messages.
- `base64.encode(input, output)` / `base64.decode(input, output)` legacy file
  protocol; `python -m base64` CLI; `-e/-u/-d/-h` options.
- Public `*_into` append APIs, streaming encoders/decoders, and SIMD-optimized
  paths (deferred post-v0.1.0).
- Output allocations above 1 GiB are intentionally rejected before allocation.

## 4. Remaining risks

- Differential campaigns are sampling-based (deterministic golden plus seeded
  randomized/mutation coverage); they cannot prove all possible inputs, though
  they cover systematic short matrices, boundaries, all 256 map01 bytes, and
  extensive randomized valid/malformed inputs.
- Error-condition detail comparison is normalized to documented categories and
  selected diagnostic facts; exact Python message wording is not a
  compatibility target.
- Giant allocations near/above 1 GiB are tested via arithmetic/guard paths only,
  not by allocating ~1 GiB.
- Toolchain is pinned to Mojo 1.2.0 build `2016d0cd` on Linux x86-64; future
  Mojo versions or other platforms are unverified.
- Pixi manifest/task execution is unverified because the Pixi CLI is absent.
- Benchmark/performance behavior and SIMD are explicitly out of Stage 3 scope
  (Stage 5).

## 5. Release blockers

**None for the v0.1.0 scope entering Stage 4 code review.** The Base32 `map01`
defect was fixed and covered by native, golden, randomized, and regression
tests. Base85/Ascii85 release gate passed. Pixi unavailability is documented
and does not affect the executed toolchain validation.

## 6. Recommendation

**Proceed to Stage 4 (formal code review).** Do not begin Stage 5
benchmarking or SIMD work until Stage 4 review completes. Keep the documented
deviations (typed span API, native error model, 1 GiB guard, wrapper `validate`
extension) intact unless review identifies a scope revision; do not weaken
differential tests or regenerate golden vectors except from the exact CPython
3.12.3 oracle.

## 7. Stage 4 review outcome

Stage 4 code review completed (`CODE_REVIEW_REPORT.md`,
`CODE_REVIEW_CHECKLIST.md`): no Critical or High findings; compatibility
statuses in §1 remain valid. Review added direct coverage for the documented
wrapper `validate` extension, corrected an incorrect native Adobe `<~~>` test
expectation, hardened the Adobe `<~>` payload-length edge, fixed a test-helper
uppercase-hex bug, cleaned dead table constants, and added the missing base64
entry to root `THIRD_PARTY_NOTICES.md`. Golden vectors (4,125) are unchanged
and drift-clean; 46 pytest and 24 native tests pass. Proceed to Stage 5
benchmarking only after Stage 4 approval.
