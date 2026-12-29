# Compatibility matrix — `binascii` v0.1.0 (Phase 3 verified)

This matrix records the v0.1.0 compatibility contract against CPython 3.12.3
(`/usr/bin/python3.12`, version 3.12.3). **Phase 3 differential verification has
now run** with the pinned Mojo 1.2.0 (`2016d0cd`) compiler; the statuses below
record the verified v0.1.0 scope. Phase 5 changed only the internal CRC-32
lookup-table representation (immutable `comptime StaticTuple`, preserving CRC
semantics); Phase 6 release preparation made no behavioral or compatibility
changes and preserved the tested contract below. v0.1.0 was published
2026-12-29 as source tag `binascii-v0.1.0` plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/binascii-v0.1.0>).
Evidence:

- Phase 1 oracle probes:
  [`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)
- Phase 3 results:
  [`../tests/python/reports/phase3_results.json`](../tests/python/reports/phase3_results.json)
- Phase 3 report: [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md) and
  [`PHASE_3_COMPATIBILITY_REPORT.md`](PHASE_3_COMPATIBILITY_REPORT.md)

Status key:

- **Verified match** — byte-exact behavior within the typed API, checked against
  the CPython 3.12.3 oracle with zero mismatches in the Phase 3 suites.
- **Verified match (quirk)** — deterministic CPython 3.12.3 quirk intentionally
  reproduced and pinned by golden/differential tests.
- **Typed deviation** — input/output type or error-representation difference
  documented as an API boundary (behavior inside the typed API is verified).
- **Absent** — not in CPython 3.12.3 and not implemented or stubbed.
- **Deferred** — out of v0.1.0.

## 1. Function compatibility matrix

| CPython 3.12.3 API | Mojo v0.1.0 API | Status | Notes / Phase 3 evidence |
|---|---|---|---|
| `a2b_hex(hexstr, /)`, `unhexlify` | `a2b_hex(data: Span[UInt8,_])`, `unhexlify(...)` | Verified match | Lowercase/uppercase hex; empty → empty; odd-length error takes precedence over invalid digit; non-hex → `alphabet:`; exhaustive 1-byte and 2-byte decode spaces matched, including all 256 single bytes. |
| `b2a_hex(data, sep=..., bytes_per_sep=1)`, `hexlify` | `b2a_hex(data, sep: Optional[UInt8]=None, bytes_per_sep: Int=1)`, `hexlify(...)` | Verified match + typed deviation | Lowercase output; positive-right/negative-left/zero/out-of-range grouping and separator byte 0x00–0xFF verified; C-int overflow mapped to `overflow:`; CPython `str` sep and Python buffer/type coercion remain typed deviations (see §2). |
| `a2b_base64(data, /, *, strict_mode=False)` | `a2b_base64(data, strict_mode=False)` | Verified match (quirk) | Both modes matched exactly across golden padding/injection/named cases, exhaustive 2-byte inputs (both modes), randomized inputs, and metamorphic checks; `Incomplete` never raised; pad bits unchecked; trailing/excess behavior verified. |
| `b2a_base64(data, /, *, newline=True)` | `b2a_base64(data, newline=True)` | Verified match | Standard alphabet/padding; newline appended by default; empty → `\n` or `""` with `newline=False`; exhaustive 2-byte encode (both newline modes) matched. |
| `a2b_uu(data, /)` | `a2b_uu(data)` | Verified match (quirk) | Length-byte formula, accepted/illegal data bytes, zero-fill, trailing allowed `{LF, CR, space, backtick}`, and empty-input 32-NUL quirk verified exhaustively over first-byte maps, data/trailing byte maps, all 2-byte inputs, and randomized inputs. |
| `b2a_uu(data, /, *, backtick=False)` | `b2a_uu(data, backtick=False)` | Verified match | Max 45 bytes (`length:` error for >45); one line with `\n`; backtick zero char and empty-line backtick first byte verified. |
| `a2b_qp(data, header=False)` | `a2b_qp(data, header=False)` | Verified match (quirk) | Lenient no-error behavior; `=\n`/`=\r\n` soft breaks; `=\r` skip-to-LF; `=` pairing; header `_` → space; raw high bytes/NUL; exhaustive 2-byte inputs for both header modes matched. |
| `b2a_qp(data, quotetabs=False, istext=True, header=False)` | `b2a_qp(data, quotetabs=False, istext=True, header=False)` | Verified match (quirk) | All 8 option combinations × 256 single bytes in golden corpus; all 8 combinations × all 65,536 two-byte inputs matched; wrapping, dot, newline style, header/trailing rules verified in golden/randomized/adversarial suites. |
| `crc32(data, crc=0, /)` | `crc32(data: Span[UInt8,_], crc: UInt32=0) -> UInt32` | Verified match + typed deviation | IEEE CRC-32, incremental; reference vectors, all single bytes, all 2-byte inputs, boundary initial values, and incremental splits verified. CPython arbitrary-int masking/bool/float coercion is outside the typed API. |
| `crc_hqx(data, crc, /)` | `crc_hqx(data: Span[UInt8,_], crc: UInt16) -> UInt16` | Verified match + typed deviation | Poly 0x1021, required initial state, no final XOR; vectors, all single bytes, all 2-byte inputs, boundary initial values, and incremental splits verified. Typed initial value replaces Python int coercion. |
| `hexlify`, `unhexlify` | `hexlify`, `unhexlify` wrappers | Verified match | Distinct CPython objects with equivalent behavior; alias cases matched in golden, live differential, exhaustive and fuzz suites. |
| `Error`, `Incomplete` classes | none (raises built-in Mojo `Error` with categories; no `Incomplete` symbol exported) | Typed deviation | `Error` is a `ValueError` subclass; `Incomplete` is not `ValueError`/`Error` and was never raised in any tested CPython 3.12.3 path. No Python exception classes or compatibility symbols are exported; the deviation remains explicit. |
| `a2b_hqx`, `b2a_hqx`, `rledecode_hqx`, `rlecode_hqx` | none | Absent | Verified `hasattr` false in CPython 3.12.3; not implemented or stubbed. |

## 2. Input/output compatibility and explicit deviations

| Area | CPython 3.12.3 | Mojo v0.1.0 | Classification / rationale |
|---|---|---|---|
| Encode/checksum input | bytes-like (`bytes`, `bytearray`, contiguous `memoryview`, `array('B')`) | `Span[UInt8, _]` | Typed byte span; contiguous by construction; verified byte-for-byte for in-scope inputs. |
| Decode input | bytes-like **or** ASCII `str` (non-ASCII `str` → `ValueError`) | `Span[UInt8, _]` only | Typed byte span; `String.as_bytes()` for ASCII/UTF-8 text; no Python coercion/error. |
| Non-contiguous buffer | `BufferError` (encode/CRC) or `TypeError` (decode) | Not representable in a `Span` | No buffer-protocol emulation; intentional typed boundary. |
| Output | immutable `bytes` / Python `int` | owned `List[UInt8]` / `UInt32` / `UInt16` | Owned, mutable result list (caller owns); CRC widths match output ranges. |
| Error representation | `binascii.Error` (ValueError subclass), `TypeError`, `ValueError`, `OverflowError` | Mojo `Error("category: detail")` | Exact Python messages/classes not required; rejection conditions, ordering, and category mapping verified by Phase 3. |
| `b2a_hex` separator | `bytes` length 1 or `str` length 1; Latin-1 `str` inserted low byte; >U+00FF `ValueError: sep must be ASCII.` | `Optional[UInt8]` (`None` = no sep) | Typed single-byte separator; non-ASCII `str` quirk out of scope; byte value 0–255 supported including NUL/0xFF (verified). |
| `b2a_hex` `bytes_per_sep` | C `int` (32-bit on this build); outside → `OverflowError` | `Int` validated to `[-2147483648, 2147483647]`; outside → `overflow:` | Acceptance/rejection boundary verified including INT_MIN/INT_MAX and overflow on both sides; Mojo message/category differs. |
| CRC initial values | arbitrary Python int masked to 32/16 bits; bool accepted; float rejected | `UInt32`/`UInt16` | Callers mask before call; no runtime type-coercion errors. Typed domain fully verified. |
| Historical HQX | absent in 3.12.3 | absent | Not part of scope; no silent stub. |
| Resource limits | no fixed output cap | 1 GiB logical output guard | Intentional DoS guard on allocating APIs; CPython has no such fixed limit. Helper arithmetic and `MAX_UU_BYTES` verified; no fixed process-RSS claim. |
| Python `str`/buffer dynamic coercion | present | excluded | No runtime/FFI; typed API boundary; not counted as compatibility successes. |

## 3. Error mapping (verified at category level)

CPython conditions observed in probes and Phase 3 map to deterministic Mojo
categories. Phase 3 compares success/failure, exact output bytes/ints, the
mapped category, and the tracked Base64 data count `(N)`; exact CPython message
text is not claimed byte-for-byte.

| CPython condition / message | CPython type | Mojo category | Mojo detail |
|---|---|---|---|
| UU illegal data byte (`Illegal char`) | `binascii.Error` | `alphabet:` | `illegal char` |
| UU trailing non-whitespace byte (`Trailing garbage`) | `binascii.Error` | `length:` | `trailing garbage` |
| UU input >45 bytes (`At most 45 bytes at once`) | `binascii.Error` | `length:` | `at most 45 bytes at once` |
| Hex odd length (`Odd-length string`) | `binascii.Error` | `length:` | `odd-length string` |
| Hex bad digit (`Non-hexadecimal digit found`) | `binascii.Error` | `alphabet:` | `non-hexadecimal digit found` |
| Base64 `Incorrect padding` | `binascii.Error` | `padding:` | `incorrect padding` |
| Base64 `Leading padding not allowed` | `binascii.Error` | `padding:` | `leading padding not allowed` |
| Base64 `Discontinuous padding not allowed` | `binascii.Error` | `padding:` | `discontinuous padding not allowed` |
| Base64 `Excess data after padding` | `binascii.Error` | `padding:` | `excess data after padding` |
| Base64 strict non-alphabet byte (`Only base64 data is allowed`) | `binascii.Error` | `alphabet:` | `only base64 data is allowed` |
| Base64 length 1 mod 4 message | `binascii.Error` | `length:` | retained diagnostic form: `invalid base64-encoded string: number of data characters (N) cannot be 1 more than a multiple of 4`; Phase 3 additionally checks `(N)` matches CPython |
| `bytes_per_sep` outside C int range | `OverflowError` | `overflow:` | `bytes_per_sep out of C int range` |
| Output-size overflow / guard | none (CPython) | `size:` | `encoded output exceeds 1073741824 bytes`, `negative output size`, `invalid size division` |
| Non-ASCII decode `str` | `ValueError` | not reachable | Mojo has no `str` input path (typed deviation) |
| Python type errors / keyword errors | `TypeError` | not reachable | Typed API/compile-time arity; optional parameters are typed |
| Malformed QP escapes/soft breaks | none (lenient output) | success | No data error path observed; output matched oracle exactly in all suites |
| CRC type/coercion errors | `TypeError` | not reachable | Typed unsigned integer inputs |

Category names are deterministic API surface; exact CPython exception message
text is not claimed byte-for-byte.

## 4. Observed CPython quirks and verified handling

| Quirk (oracle evidence) | Implemented handling | Phase 3 evidence |
|---|---|---|
| `a2b_uu(b"")` → `b"\x00"*32`; single-byte length formula `(b-0x20)&0x3f` | Matched explicitly; documented | Golden UU cases; exhaustive 2-byte UU; randomized UU |
| `a2b_uu` accepts 67 data byte values; missing data zero-filled; trailing allowed `{10,13,32,96}` | Matched | Golden UU byte maps; exhaustive 2-byte UU; randomized |
| `b2a_uu` max 45 bytes; `backtick` zero/empty first char | Matched | Golden lengths 0–47 both flags; exhaustive 2-byte encode both flags; adversarial 45/46 |
| Base64 permissive ignores all non-alphabet bytes; alphabet bytes alter data; excess padding/data accepted; pad bits unchecked | Matched exact permissive state machine | Golden padding/injection/named cases; exhaustive 2-byte both modes; randomized; 256-byte injection maps |
| Base64 strict ordering (leading, alphabet, discontinuous, excess, length count) | Matched exact strict state machine and order | Golden strict cases; exhaustive 2-byte strict; randomized; adversarial elimination of category ambiguity |
| `Incomplete` never raised in CPython 3.12.3 probes or Phase 3 corpus | No Mojo error path; no exception class export | Exhaustive short inputs, golden, randomized, metamorphic, adversarial: zero `Incomplete` equivalents; documented deviation |
| `a2b_qp` invalid `=` pairs/fallbacks; `=\r` skip-to-LF; trailing `=` dropped; header fallback transform | Matched exact state machine | Golden named/equals-run cases; exhaustive 2-byte both header modes; randomized; adversarial |
| `b2a_qp` all 8 option combos, trailing/header/space/tab/istext rules, lone-dot trigger `{0,10,13}`, wrap at 76, first-newline soft-break style | Matched exact state machine | Golden 8×256 map and named cases; exhaustive 2-byte all 8 combos; randomized wrap fuzzing; metamorphic round trips |
| `b2a_hex` Latin-1 `str` sep accepted; >U+00FF rejected; C-int range for `bytes_per_sep` | Typed `UInt8` sep; validate `bytes_per_sep` range | Golden separator matrix/boundaries; exhaustive hex 1/2-byte; randomized separator fuzz; adversarial INT_MIN/INT_MAX/overflow |
| CRC initial state masked to 32/16 bits in CPython | Typed `UInt32`/`UInt16`; no mask error path | Golden vectors/initials; exhaustive 2-byte checksums; metamorphic incremental/identity/range |
| `a2b_hex` odd-length checked before invalid digit | Matched ordering | Golden odd/invalid ordering; exhaustive 1-byte (all odd); randomized |

## 5. Verification status (Phase 3 executed)

Environment: CPython oracle `/usr/bin/python3.12` = 3.12.3; Mojo
`.pixi/envs/default/bin/mojo` = `Mojo 1.2.0 (2016d0cd)`; driver
`.venv/bin/python` = 3.13.14; `pixi` CLI unavailable (no Pixi validation
claimed).

Executed Phase 3 suites (from
[`run_phase3.py`](../tests/python/run_phase3.py); full machine-readable report at
[`phase3_results.json`](../tests/python/reports/phase3_results.json)):

| Suite | Result |
|---|---|
| Golden corpus (stored CPython 3.12.3 expectations) | 6,920 / 6,920 passed |
| Golden drift check (regenerate byte-for-byte) | 5 / 5 files match |
| Curated live differential (oracle vs Mojo) | 6,920 / 6,920 passed |
| Exhaustive single-byte (256 values × 23 configurations) | 5,888 / 5,888 passed |
| Exhaustive ordered two-byte (65,536 pairs × 23 configurations) | 1,507,328 / 1,507,328 passed |
| Three-byte deterministic partition (2,704 triples × 23 configurations) | 62,192 / 62,192 passed |
| Randomized differential (4 fixed seeds, 1,200 cases/seed) | 4,800 / 4,800 passed |
| Metamorphic properties (round trips, incremental checksums) | 960 / 960 assertions passed |
| Adversarial cases + private-CLI framing checks | 1,242 / 1,242 cases; 10 / 10 framing checks |
| **Mismatches** | **0** |

Coverage qualification (what is *not* claimed):

- The full 16,777,216-input three-byte space was **not** exhaustively executed
  (measured batch cost ~0.4 s per 65,536 cases implies ~100 s per configuration,
  ~39 minutes for all 23 configurations, plus very large framing memory). A
  2,704-input deterministic partition was executed instead; the report labels it
  as a partition, not exhaustive coverage.
- Inputs larger than 100,000 bytes and the 1 GiB `MAX_OUTPUT_BYTES` guard were
  **not** exercised end-to-end through the CLI (the private frame limit is
  64 MiB). Checked size arithmetic and the guard are covered by native
  `test_safety.mojo` helper tests; no fixed RSS ceiling is claimed.
- Python `str`, arbitrary buffer protocol, non-contiguous memoryviews, Latin-1
  `str` separators, Python exception classes, and arbitrary-int CRC masking are
  intentional typed API exclusions and are not counted as compatibility
  successes.
- `mojo_binascii` has no Unicode tables; byte-level testing covers all 0x00–0xFF
  values and confirms no Unicode conversion path. There is no Unicode matrix.
- The library is not claimed to be a drop-in replacement for CPython `binascii`
  outside the documented typed API scope; historical HQX APIs are absent.

All in-scope mismatches were resolved: **zero production defects were found by
the Phase 3 suites, so no production Mojo files were modified in Phase 3.**

Phase 4 (see [`CODE_REVIEW.md`](CODE_REVIEW.md) and
[`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md)) re-inspected every production module
and ran 232,279 additional independent edge-case probes against CPython 3.12.3
(zero mismatches). No behaviour changed; production Mojo files remained
unchanged by any behavioural fix (the only code edit was one added native
test).
