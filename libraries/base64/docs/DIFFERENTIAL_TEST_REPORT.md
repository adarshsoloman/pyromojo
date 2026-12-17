# Differential test report — `base64` v0.1.0 (Stage 3)

This report records the executed Stage 3 CPython differential campaign for the
PyroMojo native `base64` implementation. All counts below are from actual runs
on this checkout on 2026-12-18; no counts are inferred or fabricated.

## 1. Environment and oracle verification

| Item | Verified value |
|---|---|
| Mojo binary | `.pixi/envs/default/bin/mojo` (system Mojo 1.0.0 not used) |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` = `3.12.3` |
| Test driver | `.venv/bin/python` = Python `3.13.14`; pytest 9.2.0 |
| Ruff | `.venv/bin/ruff` = `0.17.4` |
| Pixi CLI | unavailable (`pixi: not found`); no lockfile/solve validation claimed |
| Host | Linux x86-64, Ubuntu 24.04 environment |

Oracle verification is enforced by `support/oracle.py`: the reference runner is
launched only with `/usr/bin/python3.12`, rejects any other version/path, and
the reference runner reports its own `sys.version_info`/`sys.executable` which
are validated before results are accepted. It never imports Mojo or the native
library; Mojo never invokes Python.

## 2. Differential harness trustworthiness

The harness uses the existing framed binary protocol between pytest and the
private native CLI (`tests/python_compat/cli/base64_cli.mojo`):

- Length-prefixed big-endian request frames: opcode, flags, int64 `wrapcol`,
  length-prefixed `altchars`, `map01`, `ignorechars`, and data bytes. Empty
  inputs and empty option byte strings are represented distinctly from absent
  options via flag bits.
- Response frames: status byte (`0` success / `1` error) plus length-prefixed
  payload; success payload is exact output bytes, error payload is the Mojo
  error message.
- Input cases are paired positionally with reference and native results in
  chunks of 2,000 (`support/campaign.py`); mismatches record the case label,
  seed, index, full case description (hex data/options), and both results.
- Comparisons require: exact output bytes for successes; exact success/failure
  agreement; error category equality; and normalized error-condition detail
  equality (`padding:leading`, `padding:excess`,
  `alphabet:b85_bad_char:<position>`, `overflow:b85_hunk:<offset>`, etc.).
  Raw Python exception messages/classes are not required to match Mojo strings,
  but condition ordering is checked instead of hidden behind broad exception
  normalization.
- `support/oracle.py` and `support/campaign.py` reject differential cases that
  set `validate` on `standard_b64decode`/`urlsafe_b64decode`, because CPython
  wrapper functions do not accept that keyword (Mojo adds it as a documented
  API extension).
- Malformed CLI frames are tested at the protocol boundary (see §7).
- Failure reproduction:
  `python libraries/base64/tests/python_compat/support/reproduce.py --family
  <family> --mode valid|malformed --seed <seed> --index <i>` (or
  `--case-json <file|->`) rebuilds/runs the single case and prints the case
  description, oracle result, and native comparison. Smoke-tested successfully
  against the built CLI.

Oracle dependency note: test-data generation for valid inputs uses Python's
standard `base64` only to construct valid encoded *inputs*; every expected
result in golden vectors and every differential comparison is computed by the
exact `/usr/bin/python3.12` oracle. No CPython implementation code is copied
into the Mojo library.

## 3. Deterministic golden vectors

Expanded from the Stage 2 195-case corpus to **4,125 deterministic golden
vectors** in `libraries/base64/tests/vectors/golden_cases.json` (seed metadata
and reference metadata included; schema version 1). Generated and drift-checked
with:

```bash
/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py
/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py --check
```

Last result: `golden vectors: 4125 cases, drift check clean`; 3,502 expected
successes and 623 expected rejections across the corpus.

Category breakdown:

| Category | Cases |
|---|---:|
| `base16` | 602 |
| `base32` | 328 |
| `base32hex` | 158 |
| `base64` | 404 |
| `base64_altchars` | 184 |
| `base64_validate` | 181 |
| `urlsafe` | 83 |
| `multiline` | 285 |
| `base85` | 1,011 |
| `ascii85` | 667 |
| `observed_quirks` | 34 |
| `boundaries` | 50 |
| `errors` | 138 |

Coverage includes: every single-byte value for Base16 encode/decode and Base85
encode/decode; all 256-byte payloads; Base16/Base32/Base64/Base85/Ascii85 short
and boundary lengths; Base32 padding/`map01`/casefold ordering; Base64
permissive/strict padding matrix over short strings plus curated quirks
(`YWJj====` strict accepted, `YQ===` strict rejected, etc.); alternative
alphabet overlaps and invalid lengths; multiline lengths 0–120 plus boundaries
and malformed streams; Base85 overflow/final-group cases; Ascii85 option matrix
(`foldspaces`/`pad`/`adobe`/`wrapcol` including negative nonzero), `z`/`y`
shorthand and placement errors, Adobe framing, ignorechars variants; large
payloads up to 4,096 bytes where applicable.

Golden parity checks in pytest compare both the exact CPython oracle
(`test_golden_vectors_match_exact_oracle`) and the native CLI
(`test_golden_vectors_match_native_cli`).

## 4. Seeded randomized differential campaign

Seeds are fixed and recorded in `support/random_cases.py`; every case carries a
deterministic label, seed, and index. Case generation is reproducible from
`valid_cases(family, seed, count)` / `malformed_cases(family, seed, count)`.

| Family | Valid seed | Valid cases | Malformed seed | Malformed cases | Malformed accepted by oracle |
|---|---:|---:|---:|---:|---:|
| Base16 | 20261241 | 10,000 | 20261251 | 10,000 | 1,314 |
| Base32/Base32hex | 20261242 | 10,000 | 20261252 | 10,000 | 530 |
| Base64/wrappers | 20261243 | 10,000 | 20261253 | 10,000 | 3,128 |
| Multiline | 20261246 | 10,000 | 20261254 | 10,000 | 3,716 |
| Base85 | 20261244 | 10,000 | 20261255 | 10,000 | 4,453 |
| Ascii85 | 20261245 | 10,000 | 20261256 | 10,000 | 1,658 |

Totals: **60,000 valid cases** (all 60,000 accepted by the exact oracle) and
**60,000 malformed-input cases** (14,799 still accepted under permissive rules,
45,201 rejected), for **120,000 seeded randomized cases** compared
byte-for-byte/accept-reject/error-detail. All 120,000 passed after the Base32
fix described in §8.

Valid generation varies payload lengths (including 0/1/block boundaries and
random payloads up to 2,048 bytes), byte distributions (zeros, 0xFF, repeated
patterns, sequences, random bytes), all functions in each family, and option
combinations (`altchars`, `validate`, `casefold`, `map01`, `pad`, `foldspaces`,
`adobe`, `wrapcol`, `ignorechars`). Malformed generation starts from valid
encodings/random bytes and applies deterministic mutations (bit flips, character
replacement/insertion/deletion, truncation, duplication, padding changes,
whitespace/newline insertion, invalid alphabet bytes, invalid option lengths,
special Base85/Ascii85 overflow and shorthand sequences).

Additional boundary-focused campaign (`test_boundaries.py`,
`random_cases.boundary_cases()`): **608 cases** over 38 boundary lengths
(0,1,2,3,4,5,6,7,8,9,15,16,31,32,55,56,57,58,63,64,74,75,76,77,78,113,114,
115,116,127,128,255,256,511,512,513,1024,4096) across 16 encode/decode
operations; all 608 succeeded on both sides.

Large-payload campaign (`test_boundaries.py`): 16 valid encode/decode cases at
256 KiB plus 6 large malformed-input cases across families; all matched
(17 success / 5 rejection on both sides).

Reproduction checks: failure output includes seed/index/full case description;
`support/reproduce.py` was smoke-tested successfully for a malformed Base64
case.

## 5. Round-trip and metamorphic results

All property tests passed (`tests/python_compat/test_roundtrip.py` and
`test_metamorphic.py`):

- **Round-trip** (`test_roundtrip.py`): 300 deterministic payloads per test
  (lengths 0–1,024 with boundary values and varied byte patterns) through
  native encode→decode:
  - Base16 exact round-trip + uppercase output + lowercase-digit casefold;
  - Base32/Base32hex round-trip, block length/padding multiples, alphabet
    membership, lowercase rejection without casefold and acceptance with
    casefold;
  - Base64 standard/standard wrapper/URL-safe/altchars round-trip and strict
    decode of canonical encodings (URL-safe strict uses `altchars=b"-_"`);
  - multiline exact decode and line-layout invariants (trailing newline, 57-byte
    chunk count, ≤76 columns, line lengths multiple of 4);
  - Base85 round-trip, exact output length formula, pad output multiple of 5
    and zero-extension prefix property;
  - Ascii85 round-trip across 8 option sets (`foldspaces`, `adobe`, `wrapcol=7`,
    `wrapcol=-1`, `pad`, combinations), Adobe framing and wrap line widths.
- **Metamorphic** (`test_metamorphic.py`): 150 deterministic payloads:
  - Base64 URL-safe conversion equals `+/`→`-_` translation; altchars
    conversion equals `+/`→`!?`; URL-safe decoder accepts mixed standard and
    URL-safe symbols;
  - Base16 uppercase/hex alphabet property; Base32/Base32hex alphabet and
    padding-length properties; casefold equivalence; map01 `O`/`I`→`0`/`1`
    substitution equivalence;
  - Ascii85 shorthand equivalences (`z` for 4 zero bytes, `y` for 4 spaces with
    `foldspaces`, partial-zero `!` counts), Adobe framing, wrapping;
  - Base85 block lengths, zero/max block canonical encodings, padding;
  - multiline chunk equivalence against independently encoded 57-byte chunks;
  - canonical re-encoding stability (`encode(decode(encode(data))) == encode(data)`)
    for Base16/Base32/Base32hex/Base64/URL-safe/Base85/Ascii85.

Round-trip success was not used as a substitute for differential testing; both
suites ran.

## 6. Adversarial and safety results

`tests/python_compat/test_adversarial.py` (all passed, no CLI crashes/aborts):

- Empty and single-byte inputs (`b""`, `0x00`, `0x01`, space, `=`, `A`, `0x7f`,
  `0x80`, `0xff`) across all 18 public operations: 162 differential cases.
- Extreme option values: 16 `wrapcol` values from `-2^63` to `2^63-1` with
  `adobe`/`pad`/`foldspaces`; 7 ignorechar sets including empty and all 256
  bytes; 12 altchars variants including invalid lengths and overlap; 9 map01
  variants including invalid lengths/bytes; 518 differential cases.
- Invalid alphabet/padding at first/middle/last positions, malformed final
  groups, z/y placement, overflow sequences, Adobe missing suffix: 181 cases.
- Malformed CLI frames: 10 raw protocol scenarios (empty stream, truncated
  header/body, oversized frame length > 64 MiB limit, empty request body,
  unknown opcode, trailing request bytes, truncated field, valid frame followed
  by truncated frame, request error followed by valid frame). The CLI exits `0`,
  writes no stderr, returns structured error response frames, and preserves
  association of valid responses.
- Repeated malformed inputs: 150 unique malformed cases × 10 repetitions =
  1,500 cases; deterministic and matched oracle.
- 256 KiB large payload differential including malformed variants (see §4).
- Native Mojo safety tests (`test_safety.mojo`) extended to verify checked
  output-size arithmetic at `MAX_OUTPUT_BYTES`, `INT64_MAX` overflow paths,
  negative inputs, `ceil_div` invalid denominators, and allocation guard
  without allocating 1 GiB. All native tests passed.

No out-of-bounds abort, integer overflow, silent narrowing, or memory
exhaustion was observed. Public allocating APIs return no partial value on
failure (error frames carry only error text); there are no public `*_into`
helpers in v0.1.0, and private helpers are not exposed.

## 7. Mismatch classification and resolution

| Classification | Count / detail |
|---|---|
| Genuine implementation defect | **1** — Base32 `map01` translation vs padding-strip ordering (see §8) |
| Harness defect | **0** (harness hardened with normalized detail comparison and wrapper `validate` guard) |
| Reference assumption error | **0** (one test-authoring error fixed in Stage 3 round-trip test: URL-safe output strict-decoded with standard alphabet; corrected to use `altchars=b"-_"`; no implementation change) |
| Intentional deviation | Existing documented deviations only (types, error model/classes, 1 GiB guard, deferred APIs); no new unintended differences |
| Environment issue | None during campaigns; Pixi CLI unavailable as documented (not used for validation) |

Additional exploratory differential sweeps (temporary `/tmp` scripts, not
committed) were also run during investigation: 78,432 exhaustive short Base64
strings over a tricky alphabet, 30,000 random ASCII Base64 strings, 30,000
random byte Base85 decode inputs, 40,000 random byte Ascii85 decode inputs,
260 curated `map01` cases (which exposed the defect), and 7,680 all-single-byte
`map01` cases; all had zero mismatches after the fix.

## 8. Fix applied

**Defect:** `b32decode` applied `map01` translation and case folding during
decoding but counted/stripped trailing `=` padding before translation. CPython
translates `0`→`O` and `1`→`map01`, then case-folds, then strips trailing `=`.
When `map01=b"="`, an input `1` becomes `=` before stripping, producing
different valid/error behavior (e.g. `b32decode(b"ME=====1", map01=b"=")`
returns `b"a"` in CPython).

**Root cause:** Mojo `_b32decode` counted raw trailing `=`, then mapped digits
per byte inside the decode loop; CPython's `_b32decode` performs
`s.translate(...)`, `s.upper()`, `s.rstrip(b'=')`, then decodes transformed
bytes.

**Fix:** Added `_b32_translate(byte, options, allow_map01)` in
`mojo/mojo_base64/base32.mojo`, used it both for trailing padding detection
and per-byte decoding, and updated comments. Behavior now matches CPython for
all single-byte `map01` values.

**Regression coverage:**
- Native test additions in `tests/mojo/test_base32.mojo` (`test_b32_casefold_and_map01`)
  for `map01=b"="` trailing `1` (with and without casefold) and all-`1` error.
- Python regression tests in `tests/python_compat/test_regressions.py`:
  explicit cases plus all 256 single-byte `map01` values × 4 payloads × 2
  casefold states = 2,048 differential cases (total regression cases 2,051).

After the fix, all 120,000 randomized cases, 4,125 golden vectors, 608 boundary
cases, large payloads, metamorphic/round-trip, adversarial, and regression
suites pass.

## 9. Remaining differences and limitations

Intentional/documented:
- Input/output types: `Span[UInt8, _]` → `List[UInt8]`, not Python bytes-like
  objects or ASCII `str`.
- Errors: Mojo `Error` with category prefixes and normalized conditions; raw
  Python exception classes/messages are not reproduced.
- 1 GiB `MAX_OUTPUT_BYTES` allocation guard (`size:`), including overflow paths.
- `standard_b64decode`/`urlsafe_b64decode` in Mojo accept an optional
  `validate` parameter; CPython wrappers do not. Differential cases use
  `validate=False` for wrappers, matching CPython's surface.
- File-object `encode`/`decode`, `main()` CLI, public `*_into`, streaming, and
  SIMD are outside v0.1.0.
- Pixi manifest was added in Stage 2 but Pixi CLI is unavailable; no Pixi
  solve/lock validation is claimed.

Limitations:
- Sampling-based differential campaigns cannot prove properties for every
  possible input, but cover the specified classes, boundaries, random payloads,
  malformed mutations, and all 256 `map01` bytes.
- Allocation behavior near 1 GiB is tested through checked arithmetic and guard
  paths, not by performing a giant allocation.
- Benchmarking and performance claims were intentionally deferred to Stage 5;
  Stage 5 subsequently added the benchmark harness, exact validation gate,
  baseline/optimized results, and analysis (`PERFORMANCE_REPORT.md`).

## 10. Base85 and Ascii85 release gate

**Gate status: PASSED** for the v0.1.0 scope.

- Base85: 10,000 valid + 10,000 malformed randomized cases, 1,011 golden cases
  (all single-byte values, lengths 0–20 and long boundaries, pad modes,
  overflow and invalid final groups), round-trip/padding properties, and
  adversarial extreme/edge cases all match CPython 3.12.3 exactly (including
  bad-character positions and overflow hunk offsets in normalized detail).
- Ascii85: 10,000 valid + 10,000 malformed randomized cases, 667 golden cases
  (option matrix, `foldspaces`, `wrapcol` including negative nonzero, `pad`,
  `adobe`, `ignorechars` variants, `z`/`y` placement, final-group sentinel),
  round-trip/metamorphic properties including shorthand and framing, and
  adversarial edge cases all match CPython 3.12.3.

No Base85/Ascii85 incompatibilities remain; no scope narrowing is required.
