# Reconnaissance — CPython 3.12.3 `binascii` → native Mojo

Phase 1 reconnaissance for the PyroMojo `binascii` port. All findings below
were verified live on 2026-12-29 against `/usr/bin/python3.12` (CPython 3.12.3)
and the pinned Mojo 1.2.0 toolchain. Machine-readable evidence is in
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json);
probe source is
[`../probes/cpython_behavior_probes.py`](../probes/cpython_behavior_probes.py).

Evidence labels used in Phase 1 documents:

- **Verified live** — executed in this checkout during Phase 1.
- **Oracle-recorded** — observed in the deterministic CPython probe result JSON.
- **Static source** — read from a pinned source or public repository reference;
  not an execution result.
- **Proposed** — design decision for Phase 2; not implemented or verified yet.
- **Unresolved** — requires Phase 2 proof or maintainer decision.

## 1. Live environment

Verified on 2026-12-29:

| Item | Value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main` at `40635a6385ee0037c621735548005916b601400b` (aligned with `origin/main`) |
| Working tree at start | Clean (`git status --short` empty) |
| Host | Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic`, x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H, 8 cores / 16 logical CPUs; ~14 GiB RAM |
| Pinned Mojo | `.pixi/envs/default/bin/mojo`: **`Mojo 1.2.0 (2016d0cd)`** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12`: **CPython 3.12.3** (`main, Dec 15 2026, 18:28:39`, GCC 13.3.0) |
| `binascii` build | built-in module (`__file__ = None`, `BuiltinImporter`, origin `built-in`) |
| Test driver Python | `.venv/bin/python`: Python 3.13.14 (orchestration only; never the oracle) |
| Ruff | `.venv/bin/ruff`: ruff 0.17.4 |
| Pixi CLI | Unavailable (`pixi: not found`); no solve/install/lock validation claimed |
| System `mojo` | Not used; pinned executable only |

## 2. Repository conventions inspected

Previously implemented libraries inspected for layout and conventions:

- `libraries/base64/` — closest analog (byte-oriented codecs, option structs,
  Span/List ownership, category-prefixed errors, golden/differential testing).
- `libraries/struct/` — binary byte handling and ecosystem audit style.
- `libraries/re/` — Phase 1 probe/report layout, deterministic CPython probes,
  error-category and documentation conventions.
- Root `README.md`, `pixi.toml`, `scripts/run_all_tests.py`,
  `scripts/run_library_tests.py`, `THIRD_PARTY_NOTICES.md`, and `LICENSE` were
  inspected but **not modified** in Phase 1.

Observed conventions relevant to the planned port:

- Library code lives under `libraries/<name>/mojo/mojo_<name>/`; tests under
  `tests/mojo/`, `tests/python_compat/` (or equivalent), and `tests/vectors/`;
  docs under `docs/`.
- Byte-oriented libraries accept borrowed `Span[UInt8, _]` and return owned
  `List[UInt8]`; they avoid Python runtime/FFI and do not depend on stdlib
  codecs with different semantics.
- Errors use Mojo `Error` with deterministic category prefixes (e.g.
  `alphabet:`, `padding:`, `length:`, `overflow:`, `value:`, `size:`), not
  Python exception classes/messages.
- Checked size arithmetic and a 1 GiB logical output guard are the established
  pattern for allocating byte codecs.
- Correctness baselines use exact CPython 3.12.3, deterministic golden vectors,
  seeded randomized tests, native Mojo tests, and validation before timing.
- `libraries/binascii/pixi.toml` is **not** created in Phase 1; manifest
  creation and root integration belong to later phases.

## 3. CPython 3.12.3 API inventory (verified live)

`dir(binascii)` public names (14):

```text
Error, Incomplete,
a2b_base64, a2b_hex, a2b_qp, a2b_uu,
b2a_base64, b2a_hex, b2a_qp, b2a_uu,
crc32, crc_hqx, hexlify, unhexlify
```

- No `__all__` and no `__version__`.
- Historical functions `a2b_hqx`, `b2a_hqx`, `rledecode_hqx`, `rlecode_hqx`
  are **absent** in this CPython 3.12.3 build (`hasattr` false). They are not
  part of the v0.1.0 scope.
- `hexlify` and `b2a_hex` are distinct function objects, as are `unhexlify`
  and `a2b_hex`; behavior is equivalent in probed cases.
- `Error` MRO: `binascii.Error → ValueError → Exception → BaseException →
  object` (it is a `ValueError` subclass).
- `Incomplete` MRO: `binascii.Incomplete → Exception → BaseException → object`
  (it is **not** a `ValueError` or `Error` subclass).

### 3.1 Signatures (verified live via `inspect.signature` and `__text_signature__`)

| Function | Signature / call shape | Notes |
|---|---|---|
| `a2b_uu` | `(data, /)` | positional-only; no keywords |
| `b2a_uu` | `(data, /, *, backtick=False)` | backtick keyword-only |
| `a2b_base64` | `(data, /, *, strict_mode=False)` | `strict_mode` keyword-only |
| `b2a_base64` | `(data, /, *, newline=True)` | `newline` keyword-only |
| `a2b_qp` | `(data, header=False)` | `header` positional or keyword; `data` keyword accepted |
| `b2a_qp` | `(data, quotetabs=False, istext=True, header=False)` | all options positional or keyword |
| `a2b_hex` / `unhexlify` | `(hexstr, /)` | positional-only; no keywords |
| `b2a_hex` / `hexlify` | `(data, sep=<unrepresentable>, bytes_per_sep=1)` | `data`, `sep`, `bytes_per_sep` keywords accepted; `sep` omitted means no separator |
| `crc32` | `(data, crc=0, /)` | positional-only; no keywords |
| `crc_hqx` | `(data, crc, /)` | `crc` required; positional-only; no keywords |

Calling-convention details are captured under `calling_conventions` in
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json).
Examples: `a2b_base64(data=...)` raises `TypeError`; `b2a_base64(b"a", False)`
raises `TypeError`; `crc32(b"abc", crc=1)` raises `TypeError`; `a2b_qp` and
`b2a_qp` accept both keyword and positional options.

## 4. Input, output, and exception model (verified live)

| Function family | Accepted input objects (CPython) | Output type |
|---|---|---|
| `b2a_uu`, `b2a_base64`, `b2a_qp`, `b2a_hex`, `hexlify`, `crc32`, `crc_hqx` | bytes-like buffers only (`bytes`, `bytearray`, contiguous `memoryview`, `array('B')`, etc.) | `bytes` (or `int` for CRCs) |
| `a2b_uu`, `a2b_base64`, `a2b_qp`, `a2b_hex`, `unhexlify` | bytes-like buffers **or ASCII-only `str`** | `bytes` |

Verified input-type details (see `input_types` in the result JSON):

- `str` is rejected for encode/checksum functions with `TypeError: a bytes-like
  object is required, not 'str'`.
- Decode functions accept ASCII `str`; non-ASCII `str` raises
  `ValueError: string argument should contain only ASCII characters`.
- All functions accept contiguous bytes-like buffers, including read-only and
  writable memoryviews and `array('B')`.
- Non-contiguous memoryviews are rejected: encode/CRC functions raise
  `BufferError: memoryview: underlying buffer is not C-contiguous`; decode
  functions raise `TypeError: argument should be bytes, buffer or ASCII string,
  not 'memoryview'` (an argument-parser inconsistency in CPython).
- Invalid objects (`int`, `None`, custom `__len__` only) raise `TypeError`.
- Outputs are immutable `bytes` for codecs; none of the probed functions returns
  `bytearray` or `memoryview`.

`Incomplete` was never raised in any probed path: exhaustive short Base64
inputs (2,801 strings) produced only `Error` or success; UU/hex/QP probes
also produced only `Error`/`ValueError`/success. The class remains exported for
compatibility but has no observed raise path in the tested 3.12.3 surface.

## 5. Observed behavior and quirks (oracle-recorded)

The complete case-level outputs are in
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json).
Key findings that must drive Phase 2/3:

### 5.1 Hexadecimal (`a2b_hex`, `b2a_hex`, `hexlify`, `unhexlify`)

- `b2a_hex` emits lowercase hex (`00`–`ff`).
- `b2a_hex(data, sep, bytes_per_sep)`:
  - No separator when `sep` omitted, `bytes_per_sep == 0`, or
    `|bytes_per_sep| >= len(data)` (in the relevant grouping side).
  - Positive `bytes_per_sep` counts from the right; negative counts from the
    left. Examples for `b"abcdef"`: `sep=b":"`, `2 → b"6162:6364:6566"`,
    `-2 → b"6162:6364:6566"`, `4 → b"6162:63646566"`,
    `-4 → b"61626364:6566"`.
  - `sep` must be `bytes` or `str` of length 1; `bytearray`/`memoryview`/
    `None`/`int` raise `TypeError`; wrong length raises
    `ValueError: sep must be length 1.`
  - `bytes_per_sep` is converted to C `int`: values in
    `[-2^31, 2^31 - 1]` are accepted; outside raises
    `OverflowError: Python int too large to convert to C int`.
  - Quirk: a single-character `str` separator in Latin-1 range (e.g. `"é"`
    U+00E9, `"ÿ"` U+00FF) is accepted and its low byte is inserted
    (`b"61\xe962"`), while code points above U+00FF raise
    `ValueError: sep must be ASCII.` (message wording is narrower than the
    accepted range).
- `a2b_hex` accepts upper- and lowercase hex digits; empty input → `b""`.
  - Odd length raises `Error: Odd-length string` **before** digit validation
    when the length is odd, even if an invalid digit is present
    (`b"0g0" → Odd-length string`; `b"g" → Odd-length string`).
  - Even-length invalid digits raise `Error: Non-hexadecimal digit found`.
  - Whitespace, NUL, and non-ASCII bytes are invalid digits (no whitespace
    stripping).

### 5.2 Base64 (`a2b_base64`, `b2a_base64`)

- `b2a_base64` emits standard Base64 with `=` padding; default appends `\n`
  (`newline=True`); `newline=False` omits it; empty input → `b"\n"` or
  `b""`.
- `a2b_base64(data, strict_mode=False)` (permissive default):
  - Ignores non-alphabet bytes: all 256 injected byte values were accepted;
    the 64 Base64 data-alphabet values change the decoded output, while the
    other 192 values (including whitespace, NUL, invalid symbols and `=`)
    leave the baseline decoding unchanged in the probed context.
  - Accepts trailing/excess padding and extra data after padding permissively
    (`YQ==YQ== → b"a"`, `YQ==extra → b"a"`, `YQ==\x00 → b"a"`).
  - Does not validate zero padding bits: `YR==`, `Yf==`, `YWK=` decode to
    `b"a"`/`b"ab"` in both modes.
  - Trailing/short data errors: `YQ` or `AA` → `Error: Incorrect padding`;
    `Y` or `A` → `Error: Invalid base64-encoded string: number of data
    characters (1) cannot be 1 more than a multiple of 4`.
- `strict_mode=True`:
  - Only standard alphabet bytes `A-Z`, `a-z`, `0-9`, `+`, `/` and `=` are
    permitted; whitespace/newlines/NUL/invalid characters raise
    `Error: Only base64 data is allowed`. Leading `=` raises
    `Error: Leading padding not allowed`.
  - Discontinuous padding (`YW=J`, `YQ=YQ==`) raises
    `Error: Discontinuous padding not allowed`; excess data/padding after a
    completed padded group raises `Error: Excess data after padding`.
  - Strict parsing has non-obvious edges: trailing `=` after a complete
    unpadded quad is accepted (`YWJj=`, `YWJj=====`), while extra padding after
    a group that already received its required padding is rejected
    (`YQ===`). Exact cases are recorded in `base64.padding_matrix`,
    `base64.decode_cases`, and the 2,801-case exhaustive short sample.
- All 2,801 short inputs (length 0–4 over `AB= \n!\x00`) produced 809 successes
  and 1,992 `Error` exceptions; no `Incomplete` was raised.

### 5.3 UU (`a2b_uu`, `b2a_uu`)

- `b2a_uu` accepts at most 45 bytes; longer input raises
  `Error: At most 45 bytes at once`. It returns one line ending in `\n`;
  empty input → `b" \n"`, zero bytes encode using spaces, and
  `backtick=True` uses `` ` `` for zero bits and as the zero-length character
  (`b"`\n"` for empty input).
- `a2b_uu` length character: for a single-byte line with byte `b`, decoded
  length is `(b - 0x20) & 0x3F` for every byte value 0–255 (lengths 0–63),
  and all decoded bytes are zero. The length is not restricted to 45 by the
  decoder: a `_` length character (63) decodes 63 bytes when data is present.
- Quirk: empty input `a2b_uu(b"")` returns **32 NUL bytes** (and `b"\xff"`
  returns 31 NUL bytes), consistent with the formula using a zero-valued
  first byte; this deterministic 3.12.3 behavior is recorded and must be
  matched or explicitly documented if Phase 2 differs.
- Data character value mapping: valid bytes are `0x20`–`0x60` (space through
  backtick) plus `\n` and `\r`; values `0x20`–`0x5F` map to `byte - 0x20`
  (`0`–`63`), while space, backtick, LF, and CR map to `0`. Other bytes raise
  `Error: Illegal char`. 67 byte values are accepted; 189 rejected.
- Short lines are accepted and zero-filled (`#86` → `b"a`\x00"`, `#` →
  `b"\x00\x00\x00"`). After the expected line data, trailing bytes are accepted
  only for LF (`10`), CR (`13`), space (`32`), and backtick (`96`); everything
  else raises `Error: Trailing garbage` (including tabs, NUL, and extra
  encoded data). Example: `#86)C\n` and `#86)C ` → `b"abc"`;
  `#86)C\t`, `#86)C\x00`, and `#86)Cextra` → `Trailing garbage`.
- Round trips succeeded for all lengths 0–45 with both `backtick` settings.

### 5.4 Quoted-printable (`a2b_qp`, `b2a_qp`)

- `a2b_qp` is lenient and never raised `binascii.Error` in any probed case:
  - `=XX` (hex, either case) decodes to a byte; invalid/truncated escapes are
    preserved with CPython-specific pairing behavior. Observed:
    `a=ZZb → b"a=ZZb"`, `a=2 → b"a=2"`, `a= → b"a"`,
    `== → b"="`, `=== → b"="`, `==== → b"=="`, `==41 → b"=41"`,
    `=41=41 → b"AA"`, `=4=41 → b"=4A"`, `=G=41 → b"=GA"`.
  - Soft line breaks: `=\n` is removed; `=\r\n` is removed; `=\r` alone
    consumes everything through the next `\n` (inclusive) or EOF — e.g.
    `abc=\rX\nY → b"abcY"`, `abc=\rXYZ\nQ → b"abcQ"`, `abc=\rX → b"abc"`.
  - `header=True` maps raw `_` to space (`b"a_b" → b"a b"`); `=5F`/`=5f`
    decode to `_` in both modes; invalid `=` fallback applies the header
    transform to the following byte (`=_` header → `b"= "`).
  - Bytes ≥ 128 and NUL pass through unchanged.
- `b2a_qp` option matrix (all 8 combinations of `quotetabs`, `istext`,
  `header`) was recorded for every single byte (2,048 outputs in
  `qp.encode_option_maps`). Key rules:
  - Safe identity bytes are 33–126 except `=`, with context-dependent handling
    of space/tab/`.`/`_`.
  - `=` always encodes as `=3D`; controls and bytes ≥127 encode as `=XX`
    uppercase.
  - Trailing space/tab at EOF always encodes (`=20`/`=09`). Internal space/tab
    is literal unless `quotetabs=True`; if `istext=True`, a trailing space
    before a real line break (`\n` or `\r\n`) is encoded (or, with
    `header=True`, becomes `_`); a space before a lone `\r` is not treated as
    trailing (because lone CR is not a text line break in this encoder).
  - `header=True` maps space to `_` (except trailing at EOF, which is `=20`)
    and encodes literal `_` as `=5F`.
  - `istext=True` preserves `\n` and `\r\n`; `istext=False` encodes `\r` and
    `\n` as `=0D`/`=0A`. Lone `\r` is preserved literally in text mode.
  - Line wrapping targets 76 columns using a soft break `=\n` (or `=\r\n`).
    The newline style for soft breaks is controlled by the **first** newline
    in the input: if the first `\n` is preceded by `\r`, soft breaks use
    `\r\n`; otherwise `\n` (default `\n` when no newline exists). This holds
    even when earlier output lines wrap before that first newline.
  - Lone-dot rule: a `.` is encoded as `=2E` when it begins a line and the
    next byte is NUL, LF, CR, or EOF (trigger bytes observed: `0`, `10`,
    `13`); e.g. `. → =2E`, `.\n → =2E\n`, `.\x00 → =2E=00`, while
    `.a`, `..`, `. `, `.\t` keep the dot literal.
  - Wrapping reserves room for the soft break; boundary observations:
    75/76 literal chars fit without wrapping, 77 chars wrap as 75 chars +
    `=\n` + remainder; encoded tokens (3 columns) can force a wrap earlier.
    Exact 74–78 and CRLF boundary cases are in `qp.encode_cases` and
    `qp.encode_wrap_matrix`.

### 5.5 Checksums (`crc32`, `crc_hqx`)

- `crc32(data, crc=0)`:
  - Standard CRC-32 (IEEE 802.3 / zlib polynomial 0xEDB88320, reflected,
    final XOR 0xFFFFFFFF); matches Python `zlib.crc32` on probed vectors.
  - Always returns unsigned 0–2^32-1. The initial `crc` is masked to 32 bits:
    `crc32(b"", -1) == 4294967295`, `crc32(b"", 2**32) == 0`,
    `crc32(b"", 2**40 + 5) == 5`.
  - Incremental equivalence held for all tested splits:
    `crc32(b"suffix", crc32(b"prefix")) == crc32(b"prefixsuffix")`.
  - Reference vectors: `crc32(b"") = 0`, `crc32(b"abc") = 891568578`
    (`0x352441C2`), `crc32(b"123456789") = 3421780262` (`0xCBF43926`),
    `crc32(b"123456789", 1) = 3700370789`, `crc32(bytes(range(256))) =
    688229491` (`0x29058C73`).
  - `crc` accepts Python bools (coerced to 0/1); float raises `TypeError`;
    keywords are rejected; missing data raises `TypeError`.
- `crc_hqx(data, crc)`:
  - Required initial `crc`, masked to 16 bits
    (`crc_hqx(b"", -1) == 65535`, `crc_hqx(b"", 0x10000) == 0`,
    `crc_hqx(b"", 2**40 + 5) == 5`); returns unsigned 0–65535.
  - Equivalent to the CRC-16/XMODEM polynomial 0x1021 bitwise update with
    supplied initial value and no final XOR: `crc_hqx(b"123456789", 0) =
    12739` (`0x31C3`); `crc_hqx(b"123456789", 0xFFFF) = 10673` (`0x29B1`);
    `crc_hqx(b"abc", 0) = 40406` (`0x9DD6`); `crc_hqx(bytes(range(256)), 0)
    = 32341` (`0x7E55`).
  - Incremental equivalence held for all tested splits.
  - `crc` is required positionally; keywords are rejected; float raises
    `TypeError`; bool is coerced.

## 6. Behavioural summary for the Mojo port

The port must model **bytes**, not Unicode text. CPython's decode functions
accept ASCII `str` as a convenience; the planned Mojo API is typed
`Span[UInt8, _]` only and callers convert ASCII/UTF-8 text explicitly with
`as_bytes()`. CPython's `binascii` behavior includes several deterministic
quirks (UU empty-input length quirk, QP escape/pair/soft-break rules, Base64
strict/permissive padding edge cases, `b2a_hex` Latin-1 `str` separator
behavior). The probe result JSON records these as oracle facts; Phase 2 must
either reproduce them or document a deliberate, scoped deviation (see
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md)).

## 7. Phase 1 artifacts and links

- [API_SCOPE.md](API_SCOPE.md)
- [COMPATIBILITY_MATRIX.md](COMPATIBILITY_MATRIX.md)
- [MOJO_FEASIBILITY.md](MOJO_FEASIBILITY.md)
- [ALGORITHM_RESEARCH.md](ALGORITHM_RESEARCH.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [SECURITY_ANALYSIS.md](SECURITY_ANALYSIS.md)
- [TESTING_STRATEGY.md](TESTING_STRATEGY.md)
- [BENCHMARKING_STRATEGY.md](BENCHMARKING_STRATEGY.md)
- [ECOSYSTEM_AUDIT.md](ECOSYSTEM_AUDIT.md)
- [LICENSING_PROVENANCE.md](LICENSING_PROVENANCE.md)
- [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md)
- [PHASE_1_REPORT.md](PHASE_1_REPORT.md)
- [../README.md](../README.md)
- [../probes/cpython_behavior_probes.py](../probes/cpython_behavior_probes.py)
- [../probes/cpython_behavior_results.json](../probes/cpython_behavior_results.json)
- [../probes/mojo/](../probes/mojo/)
