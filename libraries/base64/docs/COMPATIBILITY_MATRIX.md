# Compatibility matrix — `base64` v0.1.0 (Stage 3 verified; Stage 5 revalidated)

Reference oracle: CPython 3.12.3 at `/usr/bin/python3.12` (verified live).
Compatibility levels: **Exact behavior verified** = output bytes,
accept/reject behavior, error category and normalized condition detail verified
against CPython 3.12.3 across deterministic golden, seeded randomized,
boundary, large-payload, property, and adversarial campaigns; **Behavior
verified with documented deviation** = CPython-compatible on the supported
surface with an explicit API/behavior difference; **Intentional difference** =
approved native/API difference; **Deferred/Excluded** = not in v0.1.0.

Stage 3 evidence: 4,125 deterministic golden cases, 60,000 valid + 60,000
malformed seeded randomized cases, 608 boundary cases, 256 KiB large payloads,
round-trip/metamorphic properties, adversarial/CLI-frame tests, and Base32
`map01` regression coverage (all 256 single-byte map01 values). One genuine
Base32 defect was found and fixed. Full details: `DIFFERENTIAL_TEST_REPORT.md`
and `COMPATIBILITY_SIGNOFF.md`.

Stage 5 performance work changed only private scalar fast paths and benchmark
tooling (Base16/Base64 decode arithmetic fast paths, Base64 encode unrolling/
arithmetic mapping, permissive Base64 scanner, `encodebytes` direct append).
After those changes, no compatibility behavior was changed: the golden drift
check remained `4125 cases, drift check clean`, 46 pytest tests and 24 native
tests passed, and the benchmark correctness gate compared **200/200** workload
outputs byte-for-byte against CPython 3.12.3. All statuses below remain as
verified in Stage 3; performance evidence is in `PERFORMANCE_REPORT.md`.

## 1. Supported v0.1.0 surface

- Base16: `b16encode`, `b16decode`.
- Base32/base32hex: `b32encode`, `b32decode`, `b32hexencode`, `b32hexdecode`.
- Base64: `b64encode`, `b64decode`, `standard_b64encode`, `standard_b64decode`,
  `urlsafe_b64encode`, `urlsafe_b64decode`.
- Multiline: `encodebytes`, `decodebytes`, `MAXLINESIZE`, `MAXBINSIZE`.
- Base85: `b85encode`, `b85decode`.
- Ascii85: `a85encode`, `a85decode`.
- Input/output types: `Span[UInt8, _]` → `List[UInt8]`; options structs as
  defined in `API_SCOPE.md`.

Not in v0.1.0: file-object `encode`/`decode`, `python -m base64` CLI, public
`*_into`, streaming classes, SIMD paths, Python dynamic/buffer inputs.

## 2. Function-by-function behavior matrix

| Feature | CPython 3.12.3 behavior (verified/static) | Implemented Mojo behavior | Compatibility status | Stage 3 evidence |
|---|---|---|---|---|
| `b16encode` | Uppercase hex output; accepts bytes-like | `Span[UInt8]` → uppercase ASCII bytes in `List[UInt8]` | **Exact behavior verified** | 10k valid randomized; 602 golden incl. all 256 single-byte values, all-byte payload, up to 4,096; round-trip uppercase property |
| `b16decode` | `casefold=False`: only `0-9A-F`; non-hex checked before odd length (`01G` -> non-base16; `0` -> odd-length); `casefold=True` uppercases first | Same accept/reject rules; errors `alphabet:` / `length:` | **Exact behavior verified** | 10k valid + 10k malformed randomized; golden casefold/odd/invalid ordering; adversarial edges; error detail checked |
| `b32encode` | 5-byte groups -> 8 chars; `=` padding to multiple of 8 | Same table/bit packing; capacity `8*ceil_div(n,5)` | **Exact behavior verified** | 10k valid family campaign; golden lengths/boundaries/RFC vectors; round-trip/alphabet/length properties |
| `b32decode` | `len % 8 == 0` required first; `map01` (`0`->`O`, `1`->map01) translation before casefold and before trailing `=` stripping; valid pad counts `{0,1,3,4,6}`; lowercase rejected unless `casefold=True` | Same ordering/rules, including translate-then-rstrip; `B32DecodeOptions.with_map01` records length, `b32decode` raises `value:` after length check; errors `alphabet:`/`padding:`/`value:` | **Exact behavior verified** after Stage 3 fix | 10k valid + 10k malformed; golden padding/casefold/map01 ordering; regression all 256 single-byte map01 values (2,048 cases); native regression for `map01=b"="` |
| `b32hexencode` | Extended hex alphabet (`0-9A-V`) | Same engine, different alphabet | **Exact behavior verified** | 10k valid campaign split; golden vectors; round-trip/alphabet properties |
| `b32hexdecode` | `casefold` accepted; no `map01` | Same; lowercase rejected by default; no map01 path | **Exact behavior verified** | 10k valid + 10k malformed; golden case/error cases; adversarial edges |
| `b64encode` | Standard alphabet; optional `altchars` remaps `+`/`/`; `=` padding; wrong altchars length asserts, wrong type TypeError | `B64EncodeOptions.with_altchars` validates len 2 -> `value:` error; same bytes including overlapping/weird altchars | **Exact behavior verified** | 10k valid randomized; golden altchars matrix; round-trip/URL-safe translation properties; adversarial extreme altchars |
| `b64decode` | `altchars` translated (maketrans last-write-wins); permissive discards non-alphabet bytes and tolerates padding anomalies; strict rejects non-alphabet/leading/discontinuous/excess padding | State machine reproduces observed byte results/rejections, incl. `YWJj====` strict accepted and `YQ===` strict rejected; errors `alphabet:`/`padding:`/`length:` with normalized detail (`leading`/`discontinuous`/`excess`/`incorrect`) | **Exact behavior verified** | 10k valid + 10k malformed; 1,000+ golden strict/permissive short matrix and curated quirks; adversarial; error detail checked; exploratory 78,432 short exhaustive strings + 30k random ASCII |
| `standard_b64encode` | Standard alphabet wrapper | Same | **Exact behavior verified** | Golden lengths, randomized campaign, round-trip |
| `standard_b64decode` | Standard alphabet permissive wrapper (no `validate` parameter) | Same permissive behavior; Mojo adds optional `validate: Bool = False` extension | **Behavior verified with documented deviation** (API extension) | Golden lengths, randomized campaign with `validate=False`, round-trip; harness rejects wrapper `validate=True` differential cases |
| `urlsafe_b64encode` | `-`/`_` replacements; padding retained | Same | **Exact behavior verified** | Golden lengths, randomized campaign, round-trip/translation properties |
| `urlsafe_b64decode` | Translates `-_` to `+/`; accepts standard `+`/`/`; permissive; no `validate` parameter | Same; Mojo adds optional `validate: Bool = False` extension | **Behavior verified with documented deviation** (API extension) | Golden mixed-symbol cases, randomized campaign with `validate=False`, round-trip, standard chars accepted property |
| `encodebytes` | Chunk 57 bytes -> 76-col lines each terminated `\n`; empty -> empty; stricter input type checks (str/memoryview format) | Same line layout for byte spans; input type differences documented | **Exact behavior verified** for byte spans; intentional type difference | 10k valid randomized; golden lengths 0–120 + boundaries to 4,096; round-trip line layout/chunk equivalence |
| `decodebytes` | Permissive Base64 decode of multiline bytes; legacy input type check | Same permissive decode on byte span (`YQ==\nYWI=\n` -> `a`) | **Exact behavior verified** for byte spans; intentional type difference | 10k valid + 10k malformed randomized; golden whitespace/malformed; round-trip |
| `b85encode` | RFC 1924 alphabet; 5 chars/4 bytes; `pad` adds zero padding; no `z` shorthand | Same, capacities checked; `UInt64` power table | **Exact behavior verified** | 10k valid randomized; 1,011 golden incl. all 256 single-byte values, lengths 0–20 + long boundaries, pad modes; round-trip/block properties |
| `b85decode` | Appends `~` padding; valid printable alphabet; bad char position and overflow hunk errors | Same; sentinel `~` validation before `UInt64` accumulation; `alphabet:` with position / `overflow:` with hunk offset | **Exact behavior verified** | 10k valid + 10k malformed; golden overflow/final-group/invalid cases; adversarial; normalized detail includes position/hunk; exploratory 30k random bytes |
| `a85encode` | `foldspaces`, `wrapcol` (nonzero, clamped min 1/2), `pad`, `adobe`; `z` zero word; final zero-word expansion before truncation; negative nonzero wrapcol accepted | Same options behavior; `A85EncodeOptions` scalar fields/static builders; exact/conservative capacity bounds | **Exact behavior verified** | 10k valid randomized; 667 golden incl. option matrix (8 base combos, wrapcol incl. negative, long payloads); round-trip/metamorphic; extreme wrapcol to ±2^63 |
| `a85decode` | `foldspaces`, `adobe`, `ignorechars` default `b" \t\n\r\v"` (no `\f`); `z`/`y` only outside 5-tuple; `u` sentinel flush; overflow/digit errors | Same; `A85DecodeOptions` stores 256-bit ignore mask, trivially copyable; `u` sentinel loop; errors `alphabet:`/`overflow:`/`padding:` | **Exact behavior verified** | 10k valid + 10k malformed; golden special sequences/ignore/adobe/overflow/final-group; adversarial extremes; exploratory 40k random bytes |
| `encode`, `decode` | File-object streaming, 57-byte/line protocol, CLI `main` | Not implemented | **Deferred** | Documented exclusion |
| `main()` / CLI | `-e/-d/-u/-h`, file/stdin/stdout | Not implemented | **Excluded** | Documented exclusion |
| `MAXLINESIZE`, `MAXBINSIZE` | `76`, `57` | Exported constants | **Exact behavior verified** | Native assertion + golden multiline layout |

## 3. Observed CPython 3.12.3 quirks (live verified; covered by Stage 3 cases)

Implementation does not assume simplified rules; these are covered by golden,
randomized, and regression tests.

- **Base64 permissive:** discards non-alphabet bytes before padding checks:
  `b64decode(b"YW]3=") == b"am"`, `b64decode(b"!YQ==") == b"a"`,
  `b64decode(b"=YQ==") == b"a"`, `b64decode(b"Y W J j") == b"abc"`,
  `b64decode(b"YQ==\nYQ==") == b"a"`.
- **Base64 strict:** `validate=True` rejects `YWJj\n` / `Y W J j` /
  `!YQ==` (`Only base64 data is allowed`), `=YQ==`/`==` (`Leading padding not
  allowed`), `Y=Q=`/`YQ=Q` (`Discontinuous padding not allowed`),
  `YQ===`/`YQ==\n`/`YQ==YQ==` (`Excess data after padding`).
- **Base64 strict padding nuance:** `b64decode(b"YWJj====", validate=True)`
  returns `b"abc"` (accepted), while `b"YWJjZg==="` strict raises
  `Excess data after padding`, and `b"YQ==="` strict raises
  `Excess data after padding`. The state machine reproduces these; condition
  detail comparison now distinguishes `leading`/`discontinuous`/`excess`/
  `incorrect` padding.
- **Base64 length error:** `b"YWJjZ"` (5 data chars) raises
  `Invalid base64-encoded string: number of data characters (5) cannot be 1
  more than a multiple of 4`; `b"YQ"` and `b"YQ="` raise `Incorrect padding`.
- **Base32 ordering:** input length is checked before `map01` length:
  `b32decode(b"abc", False, b"LL")` -> `Incorrect padding`; with valid length,
  `map01=b"LL"`/`b""` -> `AssertionError`. `map01` translation precedes
  `casefold`, and both precede trailing `=` stripping: `map01=b"="` turns a
  trailing `1` into padding (`b32decode(b"ME=====1", map01=b"=") == b"a"`).
  Fixed in Stage 3 and covered by native/regression tests for all 256 map01
  bytes.
- **Base32 padding:** allowed tail lengths/pad counts only `{0,1,3,4,6}`;
  `ME======` valid; `ME=======`, `ME`, `MFRGG`, `========` -> `Incorrect padding`.
- **Base16 error order:** non-hex checked before odd-length for uppercase/lowercase
  input (`b"01G"` -> `Non-base16 digit found`), but `casefold=True` uppercases
  lowercase before check (`b"abc"`, casefold -> `Odd-length string`).
- **Ascii85 ignorechars:** default `b" \t\n\r\v"` excludes form feed `\x0c`.
- **Ascii85 padding/folding:** `a85encode(b"\x00") == b"!!"`,
  `a85encode(b"\x00", pad=True) == b"z"`; `foldspaces=True` folds only a full
  4-space word (`b"y"`), 5 spaces -> `b"y+9"`, etc.
- **Ascii85 wrapcol:** nonzero negative values are accepted and clamped to
  minimum 1 (or 2 with `adobe`): `a85encode(b"www.python.org", wrapcol=-1)` is
  equivalent to `wrapcol=1` wrapping; extreme int64 values verified.
- **Base85 alphabet breadth:** many punctuation characters are valid digits;
  `b85decode(b"bad!") == b"tt\xe8"`. Invalid characters report position;
  overflow reports hunk start byte.
- **`b85decode(b"|")`** reports overflow (`base85 overflow in hunk starting at
  byte 0`), because `|` is in the alphabet and internal `~` padding forms an
  overflowing hunk. `b85decode(b"{{")` -> `b"\xff"`;
  `b85encode(b"x", pad=True) == b"cmMzZ"`.
- **Multiline layout:** `encodebytes` lengths 0,1,56,57,58,114,115 produce
  output lengths 0,5,77,77,82,154,159; empty input -> empty output.
  `decodebytes(b"YQ==\nYWI=\n") == b"a"` (permissive stops at first padding).

## 4. Intentional deviations (verified v0.1.0)

| # | Area | CPython 3.12.3 | Implemented Mojo v0.1.0 | Reason |
|---|---|---|---|---|
| 1 | Input/output types | Python `bytes`/`bytearray`/`memoryview`/`array`, ASCII `str`; returns `bytes` | `Span[UInt8, _]` input; returns owned `List[UInt8]` | No Python runtime/buffer protocol; native Mojo model |
| 2 | Error model | `binascii.Error`/`ValueError`/`TypeError`/`AssertionError` with Python messages | Mojo `Error` with prefixes `alphabet:`, `padding:`, `length:`, `overflow:`, `value:`, `size:` (plus internal `buffer:` helper); category + normalized condition detail verified | Native error contract; no exception-class/raw-message parity |
| 3 | Non-ASCII `str` | Modern decode raises `ValueError: string argument should contain only ASCII characters`; `decodebytes` raises `TypeError` for str | Byte API only; text callers pass `String.as_bytes()`; non-ASCII bytes follow bytes semantics (e.g. discarded in permissive Base64) | Type-level API difference; no str type in function signature |
| 4 | Legacy input-type checks | `encodebytes`/`decodebytes` reject str, non-1-D/non-byte-format memoryviews | `Span[UInt8, _]` inherently 1-D byte data | Buffer protocol not present |
| 5 | `altchars`/`map01` invalid length | `AssertionError` via `assert` | Controlled `Error("value: ...")`; `altchars` raised by options builder, `map01` raised by `b32decode` after input-length check | No Python assert semantics; deterministic errors and preserved ordering |
| 6 | Allocation limit | No fixed output limit; may attempt huge allocations | Allocating APIs reject output > `MAX_OUTPUT_BYTES` (1 GiB) or arithmetic overflow with `size:` before allocation | Native DoS guard, consistent with `struct` precedent |
| 7 | File-object APIs | `encode(input, output)`, `decode(input, output)`, `main()` | Deferred/excluded | File/stream abstraction out of v0.1.0 scope |
| 8 | Public `*_into` | No direct equivalent | Deferred; private internal helpers only | Minimize public surface; revisit after benchmark |
| 9 | SIMD | CPython uses C `binascii` for Base64/Base16 (not SIMD API) | Scalar baseline only; SIMD deferred | Correctness first; `std.simd` API churn |
| 10 | Wrapper `validate` extension | `standard_b64decode(s)` / `urlsafe_b64decode(s)` accept only `s` | Mojo functions accept optional `validate: Bool = False`; default matches CPython permissive behavior | Adds strict decoding convenience without breaking CPython-compatible default; differential wrapper cases use `validate=False` |

Historical note: Stage 1 listed a `map01` validation-timing difference (#10 in
that document). Stage 2 removed it; Stage 3 fixed the remaining `map01`
translate-before-padding ordering defect.

## 5. Error category mapping (CPython → Mojo, verified)

| CPython condition/exception | Mojo category | Normalized detail examples | Verified notes |
|---|---|---|---|
| Base64/Base32 `Incorrect padding` | `padding:` | `padding:incorrect` | Structural condition preserved |
| Base64 `Leading padding not allowed` | `padding:` | `padding:leading` | Detail distinguishes ordering |
| Base64 `Discontinuous padding not allowed` | `padding:` | `padding:discontinuous` | Detail distinguishes ordering |
| Base64 `Excess data after padding` | `padding:` | `padding:excess` | Detail distinguishes ordering |
| Base64 invalid data-character count message; Base16 `Odd-length string` | `length:` | `length:base64_data_count`, `length:base16_odd` | Count detail in Base64 message |
| `Non-base32 digit found`, `Non-base16 digit found`, Base64 strict `Only base64 data is allowed`, Base85 bad character, Ascii85 non-digit | `alphabet:` | `alphabet:base16`, `alphabet:base32`, `alphabet:base64_strict`, `alphabet:b85_bad_char:<position>`, `alphabet:ascii85_non_digit` | Position/hunk checked where available |
| Ascii85 `z`/`y` inside 5-tuple | `alphabet:` | `alphabet:ascii85_z_inside`, `alphabet:ascii85_y_inside` | Exact condition |
| Ascii85 Adobe missing `~>` | `padding:` | `padding:ascii85_adobe_suffix` | Exact condition |
| Base85/Ascii85 overflow | `overflow:` | `overflow:b85_hunk:<offset>`, `overflow:ascii85` | `UInt64` accumulation + explicit `> 0xFFFFFFFF` check; offset checked |
| `altchars`/`map01` length `AssertionError` | `value:` | `value:altchars`, `value:map01` | `map01` after input-length check |
| Output size arithmetic overflow / 1 GiB guard | `size:` | size messages | Not present in CPython; documented deviation |
| Internal byte-range validation | `buffer:` | range messages | Internal `require_range` helper only; public paths derive safe loops |
| Python `TypeError` for unsupported input types | Not applicable | — | Typed `Span[UInt8]` API cannot accept Python objects |

Differential comparisons verify exact success bytes, success/failure agreement,
category mapping, and normalized condition detail; raw Python message equality
is not required.

## 6. Verification status (Stage 3 complete)

- **Live-verified reference behavior:** all quirks in §3 verified with exact
  `/usr/bin/python3.12` on 2026-12-18.
- **Golden vectors:** 4,125 deterministic cases; `generate_vectors.py --check`
  clean; oracle drift test and native parity test pass.
- **Randomized campaign:** 10,000 valid + 10,000 malformed cases per family × 6
  families = 120,000 cases; all matched CPython 3.12.3.
- **Boundary/large:** 608 boundary cases + 256 KiB large-payload cases all
  matched.
- **Properties:** round-trip and metamorphic tests pass across all families
  (300/150 deterministic payloads per test set, option combinations).
- **Adversarial/CLI:** extreme options, edge errors, 10 malformed-frame
  scenarios, 1,500 repeated malformed cases, native size-guard arithmetic tests
  all pass; no crashes/aborts.
- **Regression:** all 256 single-byte `map01` values and explicit Base32 defect
  cases covered; native test added.
- **Pytest:** 46 tests pass under `.venv/bin/python` (Python 3.13.14) using
  exact `/usr/bin/python3.12` oracle.
- **Native tests:** 7 executables / 24 tests pass with pinned Mojo 1.2.0.
- **Pixi:** CLI unavailable; manifest exists but no solve/lock validation is
  claimed.
- **Stage 4 code review:** completed; 0 Critical/High findings, 2 Medium and 5
  Low fixed, 1 Low documentation item deferred to release integration. Direct
  wrapper `validate` extension coverage added; native Adobe `<~~>` test
  expectation corrected. Compatibility status unchanged. See
  `CODE_REVIEW_REPORT.md` and `COMPATIBILITY_SIGNOFF.md`.
- **Not started:** Stage 5 benchmarking/SIMD and Stage 6 release preparation.
