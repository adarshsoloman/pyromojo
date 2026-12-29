# Phase 3 compatibility findings — PyroMojo `binascii` v0.1.0

This report records detailed CPython 3.12.3 compatibility findings from the
Phase 3 differential validation campaign. The summary report is
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md); the compatibility contract is
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md).

## 1. Oracle and scope

- Behavioral oracle: `/usr/bin/python3.12`, CPython **3.12.3** (enforced by
  `oracle_cli.py`: `sys.implementation.name == "cpython"` and
  `sys.version_info[:3] == (3, 12, 3)`; any other interpreter exits with code 2).
- Native implementation: `libraries/binascii/mojo/mojo_binascii/`, compiled with
  `.pixi/envs/default/bin/mojo` = `Mojo 1.2.0 (2016d0cd)` and
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`.
- Driver (orchestration only, never the oracle): `.venv/bin/python` = 3.13.14.
- All 12 approved public functions/aliases were compared; historical HQX
  functions remain absent from CPython 3.12.3 and from `mojo_binascii`.
- Comparisons use exact bytes, exact unsigned integers, success/failure, mapped
  error category, and the tracked Base64 data count `(N)`. No lossy Unicode
  serialization is used: golden files and the private framed protocol carry raw
  bytes as hex or raw frames.

## 2. API-by-API findings

### Hex (`a2b_hex`, `unhexlify`, `b2a_hex`, `hexlify`)

- **Verified exact:** lowercase output; empty input; all 256 byte values through
  both encode aliases; uppercase and mixed-case decode; embedded NUL and high
  bytes; odd-length check occurs **before** invalid-digit validation;
  `alphabet: non-hexadecimal digit found` ordering.
- **Separator behavior verified:** separator bytes including `0x00`, `0x3A`
  (`:`), `0x2D` (`-`), `0x5F`, and `0xFF`; positive `bytes_per_sep` groups from
  the right; negative groups from the left; `0` emits no separator; magnitude
  greater than or equal to input length emits no separator.
- **Boundaries verified:** `bytes_per_sep` accepted across
  `[-2147483648, 2147483647]`, including `INT_MIN` and `INT_MAX`; `+2147483648`
  and `-2147483649` map CPython `OverflowError` to `overflow:`. Validation also
  occurs when no separator is supplied, matching CPython.
- **Exhaustive coverage:** all 1-byte inputs and all 65,536 ordered 2-byte inputs
  matched for `b2a_hex`, `hexlify`, `a2b_hex`, and `unhexlify`.

### Base64 (`a2b_base64`, `b2a_base64`)

- **Encoding verified exact:** standard alphabet/padding, lengths 0–10 plus
  boundary/large lengths, all 256 byte values, both `newline=False` and
  `newline=True`, empty input (`b""` vs `b"\n"`).
- **Decode permissive verified exact:** all non-alphabet bytes ignored; the 64
  alphabet bytes alter data; injection maps (`YQ<byte>==`) matched for every byte
  0–255; excess padding/trailing data accepted; no zero-pad-bit validation
  (`YR==` → `b"a"`); `Incomplete` never raised.
- **Decode strict verified exact:** leading-padding rejection; non-alphabet
  rejection; discontinuous padding after a `=`; excess data after a completed
  padded quad; length-1-mod-4 diagnostic retaining the tracked data count `(N)`.
- **Exhaustive coverage:** all 65,536 ordered 2-byte inputs matched in both
  strict and permissive modes, and all 65,536 2-byte encodes matched in both
  newline modes.
- **Important quirk confirmed:** pad bits are unchecked, excess padding is
  accepted in permissive mode, and CPython's low-level decoder differs from
  `base64.b64decode`; the implementation matches the low-level behavior.

### UU (`a2b_uu`, `b2a_uu`)

- **Encode verified exact:** all lengths 0–47 with `backtick=False/True`;
  length-character `0x20 + n`; backtick empty-line first byte and zero-character
  mapping; single trailing `\n`; >45 bytes → `length: at most 45 bytes at once`.
- **Decode verified exact:** first-byte length form
  `(byte - 0x20) & 0x3F` (all 256 first-byte values); accepted/illegal data-byte
  map (all 256 values); trailing-byte map (all 256 values); LF/CR mapping to
  zero; zero-fill for truncated data; accepted trailing set `{LF, CR, space,
  backtick}`; `alphabet: illegal char` and `length: trailing garbage`.
- **Quirk confirmed:** `a2b_uu(b"")` returns 32 NUL bytes; this is matched
  explicitly and pinned by golden and exhaustive cases.
- **Exhaustive coverage:** all 65,536 ordered 2-byte inputs matched for both
  encode flag modes and decode.

### Quoted-printable (`a2b_qp`, `b2a_qp`)

- **Decode verified exact:** lenient no-error behavior; escapes (upper/lower hex
  accepted); invalid escape fallback; `==` pairing and `=4=41`-style sequences;
  soft breaks `=\n`, `=\r\n`, and `=\r` skip through next LF or EOF; trailing `=`
  dropped; header `_` → space and `=5F`/`=5f` → `_`; raw NUL/high bytes pass
  through; all 256 single bytes in both header modes; all 65,536 ordered 2-byte
  inputs in both header modes.
- **Encode verified exact:** all 8 `(quotetabs, istext, header)` combinations ×
  all 256 single bytes; all 8 combinations × all 65,536 two-byte inputs; named
  wrapping/whitespace/newline/special-dot/header cases; lone-dot next-byte rule
  for all 256 following bytes in text and binary modes; 75/76/77/78/150-column
  wrapping; global CRLF/LF soft-break style determined by first `\n`; trailing
  space/tab protection; header space/underscore transformations.
- **No data-dependent error path** was observed, matching CPython; only the
  logical `size:` guard applies to huge inputs.
- **Text-mode round-trip caveat:** mixed newline styles can normalize (e.g.
  `b"a\nb\r\nc"` under `istext=True` encodes to `b"a\nb\nc"`); Phase 3
  metamorphic tests assert unconditional losslessness for binary mode and
  CPython-equivalent behavior for text mode.

### Checksums (`crc32`, `crc_hqx`)

- **Reference vectors verified:** `crc32(b"123456789") = 3421780262`,
  `crc32(b"abc") = 891568578` (default initial `0`; initial `1` yields
  `887499765`), `crc_hqx(b"123456789", 0) = 12739`,
  `crc_hqx(b"123456789", 0xFFFF) = 10673`.
- **Coverage verified:** empty input identity (`crc32(b"", x) == x`,
  `crc_hqx(b"", x) == x`), all single bytes, all 65,536 ordered 2-byte inputs,
  boundary initial values (`0`, `1`, high-bit, max), large payloads, and
  incremental chunking over five split points per dataset.
- **Range verified:** `crc32` returns full unsigned 32-bit values; `crc_hqx`
  values remain within `[0, 0xFFFF]`.
- **Typed deviation:** CPython masks arbitrary Python integers and accepts bool
  initial values; Mojo accepts `UInt32`/`UInt16` only. This is an intentional API
  boundary, not an automatic compatibility claim.

### Aliases, errors, and absent APIs

- `hexlify` and `unhexlify` matched `b2a_hex`/`a2b_hex` behavior in golden,
  live differential, exhaustive and randomized suites.
- Python exception classes (`binascii.Error`, `binascii.Incomplete`) are not
  reproduced. CPython exception conditions map to categories `alphabet:`,
  `padding:`, `length:`, `overflow:`; the tracked Base64 data count is checked.
  `Incomplete` had no raise path in any CPython 3.12.3 input tested (including
  all Phase 3 exhaustive short inputs), and no artificial raise path or class is
  exported. This remains an explicit typed deviation.
- Historical HQX functions are absent in CPython 3.12.3 and in `mojo_binascii`.

## 3. Error ordering findings verified

| Case | CPython 3.12.3 | Mojo v0.1.0 |
|---|---|---|
| Odd-length hex containing invalid digit (e.g. `b"g"`, `b"0g0"`) | `Odd-length string` | `length: odd-length string` |
| Even-length hex with invalid digit (`b"0g"`) | `Non-hexadecimal digit found` | `alphabet: non-hexadecimal digit found` |
| Base64 strict leading `=` (`b"=YQ=="`) | `Leading padding not allowed` | `padding: leading padding not allowed` |
| Base64 strict non-alphabet byte (`b"Y!Q=="`) | `Only base64 data is allowed` | `alphabet: only base64 data is allowed` |
| Base64 strict data after padding (`b"Y=Q="`) | `Discontinuous padding not allowed` | `padding: discontinuous padding not allowed` |
| Base64 strict excess after padded quad (`b"YQ==YQ=="`) | `Excess data after padding` | `padding: excess data after padding` |
| Base64 length 1 mod 4 (`b"AAAAA"`) | `Invalid base64-encoded string: number of data characters (5) cannot be 1 more than a multiple of 4` | `length: ... (5) ...` (count matched) |
| UU illegal data byte (`b"#\t"`) | `Illegal char` | `alphabet: illegal char` |
| UU trailing non-whitespace (`b"#86)C\t"`) | `Trailing garbage` | `length: trailing garbage` |
| UU encode >45 bytes | `At most 45 bytes at once` | `length: at most 45 bytes at once` |
| `bytes_per_sep` outside C int range | `OverflowError: Python int too large to convert to C int` | `overflow: bytes_per_sep out of C int range` |

No ordering or acceptance/rejection mismatches were observed in any Phase 3
suite.

## 4. What was tested exhaustively, and what was partitioned

### Executed exhaustive spaces

- **Single byte:** all 256 values for all 23 operation/option configurations
  (`b2a_hex`, `hexlify`, `a2b_hex`, `unhexlify`, `b2a_base64` × newline,
  `a2b_base64` × strict, `b2a_uu` × backtick, `a2b_uu`, `b2a_qp` × 8 options,
  `a2b_qp` × header, `crc32`, `crc_hqx`) → 5,888 comparisons, all matched.
- **Two bytes:** all 65,536 ordered pairs for the same 23 configurations →
  1,507,328 comparisons, all matched. This includes every 2-byte QP encode for
  all 8 option combinations and every 2-byte Base64 decode in both modes.
- **Three bytes:** deterministic 2,704-input partition (single-axis slices
  `(x,0,0)/(0,x,0)/(0,0,x)`, diagonal `(x,x,x)` for `x=0..255`, and all `12^3`
  triples over `{0x00,0x09,0x0a,0x0d,0x20,0x2e,0x3d,0x41,0x5f,0x7f,0x80,0xff}`)
  for all 23 configurations → 62,192 comparisons, all matched.

### Not executed

- The complete 16,777,216-input three-byte space per configuration was not
  executed. Measured runtime for a representative 65,536-case batch is roughly
  0.35–0.44 s (Mojo + oracle together), implying about 100 s per configuration
  and roughly 39 minutes for all 23 configurations, with substantial framing
  memory. The 2,704-input partition is explicitly reported as a partition.
- Inputs above 100,000 bytes and the 1 GiB `MAX_OUTPUT_BYTES` guard were not
  driven end-to-end through the private CLI; the CLI frame limit is 64 MiB and
  allocating 1 GiB merely to prove the guard was avoided. Checked arithmetic and
  allocation bounds are covered by `tests/mojo/test_safety.mojo`.

## 5. Randomized and metamorphic findings

- Randomized differential testing used four fixed seeds (`20261229`, `20261230`,
  `20261231`, `20270101`), 1,200 cases per seed (4,800 total). Every operation
  configuration appeared in every seed; payload distributions included uniform
  random bytes, repeated bytes, zero-heavy, high-byte-heavy, alternating,
  structured ASCII, codec alphabet-heavy, and UU-range bytes; lengths ranged
  from 0 to 4,096. All 4,800 matched; the deterministic per-case manifest is
  [`reports/randomized_manifest.json`](../tests/python/reports/randomized_manifest.json).
- Metamorphic assertions (960 total) checked:
  - hex encode/decode round trips with and without separators, plus output
    length `2n`;
  - Base64 round trips (`newline=False` strict/permissive, `newline=True`
    permissive) and output length `4*ceil(n/3)` (+1 newline);
  - UU round trips for every length 0–45 with both `backtick` modes and output
    length `4*ceil(n/3)+2`;
  - QP binary-mode round trips for all 8 option combinations, and text-mode
    round trips under the CPython lossless condition (mixed newline styles can
    normalize; those cases were checked to match CPython's round-trip output);
  - CRC-32 and CRC-HQX incremental concatenation equality, empty-input
    identity, `crc_hqx` 16-bit range, and repeated-call determinism.
- No metamorphic failures.

## 6. Resource-limit and adversarial results

- Adversarial corpus: 1,242 oracle-compared cases (long runs of `=`, `\r`,
  `\n`, `.`, space, NUL and 0xFF at lengths up to 10,000; 100,000-byte patterns
  through all 23 configurations; padding/soft-break/separator/limit targeted
  cases; `bytes_per_sep` `INT_MIN`/`INT_MAX`/overflow; UU 45/46; CRC max initial
  values) — all matched.
- Private-CLI framing checks (10): truncated header, truncated body, frame
  length above the 64 MiB guard, `0xFFFFFFFF` frame length, empty body, unknown
  opcode recovery, trailing request bytes recovery, separator out of range
  recovery, `crc32`/`crc_hqx` initial value out of range recovery. All produced
  deterministic error frames, no crash/panic, and byte-identical reruns.
- Determinism: a 100-case adversarial sample rerun produced identical CLI
  responses.
- Resource guards remain unconditional: `MAX_OUTPUT_BYTES` = 1,073,741,824
  logical bytes; `MAX_UU_BYTES` = 45; `bytes_per_sep` range checked before
  grouping. No fixed process RSS ceiling is claimed.

## 7. Compatibility differences and unverified areas

Intentional/typed differences (unchanged from Phase 1/2):

- `Span[UInt8, _]` input and `List[UInt8]` output instead of Python buffer
  protocol objects/immutable `bytes`.
- No Python `str` decode input, no non-contiguous memoryviews, no Latin-1 `str`
  separator quirk, no Python arbitrary-int CRC masking/bool/float coercion.
- Deterministic Mojo `Error` categories/messages instead of Python exception
  classes/messages; `Error`/`Incomplete` classes are not exported.
- 1 GiB logical output guard is Mojo-specific.
- Historical HQX APIs are absent.

Unverified/out-of-scope areas:

- Full three-byte exhaustive space, as noted above.
- End-to-end 1 GiB guard triggering (only helper-level/native tests).
- Python-only type/coercion error paths, which the typed API does not expose.
- Unicode: `mojo_binascii` is byte-oriented and has no Unicode tables; byte
  behavior for 0x00–0xFF is verified, but no Unicode classification matrix
  applies.

## 8. Reproduction

```bash
.venv/bin/python libraries/binascii/tests/python/generate_golden.py --check
.venv/bin/python libraries/binascii/tests/python/run_phase3.py
.venv/bin/python libraries/binascii/tests/run_tests.py
```

The Phase 3 runner rebuilds the private Mojo CLI, enforces CPython 3.12.3 and
Mojo 1.2.0 (`2016d0cd`), executes every suite, writes
[`reports/phase3_results.json`](../tests/python/reports/phase3_results.json) and
[`reports/randomized_manifest.json`](../tests/python/reports/randomized_manifest.json),
and exits non-zero on any mismatch.
