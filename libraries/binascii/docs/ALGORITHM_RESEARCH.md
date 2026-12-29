# Algorithm research — `binascii` v0.1.0 (Phase 1)

This document records the proposed algorithms for each planned function family,
their complexity and overflow concerns, and the reference vectors that will be
used for native tests and Phase 3 golden/differential validation. Behavior was
derived from the live CPython 3.12.3 probes in
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json);
no CPython C source was copied.

All codecs operate on arbitrary bytes `0..255`; no Unicode conversion or
classification is involved. All algorithms are linear in input size and use
bounded working memory.

## 1. Hexadecimal (`a2b_hex`, `b2a_hex`, `hexlify`, `unhexlify`)

### Encoding

- Alphabet: lowercase `0123456789abcdef`; each byte emits high nibble then low
  nibble.
- Base output length without separator: `2 * n`.
- Separator grouping (when `sep` present and `bytes_per_sep != 0`):
  - For `bytes_per_sep > 0`, separators are inserted when counting groups from
    the right: for byte index `i` from the left, a separator follows byte `i`
    if `i < n - 1` and `(n - 1 - i) % bytes_per_sep == 0`.
  - For `bytes_per_sep < 0`, separators are inserted when counting groups from
    the left: a separator follows byte `i` if `i < n - 1` and
    `(i + 1) % (-bytes_per_sep) == 0`.
  - `bytes_per_sep == 0` or `|bytes_per_sep| >= n` emits no separators.
  - `sep` is a single `UInt8` (can be NUL/0xFF; CPython byte separators all
    probed values behaved this way).
- Maximum output length with separator: `3 * n - 1` (for `n >= 2`,
  `bytes_per_sep` magnitude 1); without separator `2 * n`. Compute
  `checked_output_mul(n, 3)` and checked subtraction as appropriate before
  capacity allocation.
- CPython predecessor compatibility notes: `hexlify`/`b2a_hex` are distinct
  objects but behaviorally equivalent in probes; the Mojo API exposes both as
  thin wrappers. CPython's `str` separator Latin-1 quirk is out of scope
  (typed `UInt8`), and `bytes_per_sep` is validated to C-int range.

### Decoding

- Empty input → empty output. Odd input length → `length: odd-length string`,
  checked **before** validating digits (observed `b"0g0"` and `b"g"` both report
  odd length; `b" 000"` reports bad digit). Even input length validates each
  pair and emits one byte.
- Nibble map: `0-9 → 0-9`, `A-F → 10-15`, `a-f → 10-15`; all other bytes
  (whitespace, NUL, high bytes, `=` etc.) → `alphabet: non-hexadecimal digit
  found`.
- Output length `n / 2`; checked guard before allocation.
- Complexity: O(n) time, O(1) auxiliary memory beyond output.

### Reference vectors

- `b2a_hex(b"") = b""`; `b2a_hex(b"abc") = b"616263"`;
  `b2a_hex(bytes(range(256)))` is the 512-byte lowercase table recorded in the
  probe (`hex.encode_cases.all_bytes`).
- `a2b_hex(b"00ff") = a2b_hex(b"00FF") = b"\x00\xff"`;
  `a2b_hex(b"f")`, `a2b_hex(b"000")`, `a2b_hex(b" 00")` → odd-length;
  `a2b_hex(b"0g")`, `a2b_hex(b"\x00\x00")` → non-hexadecimal.
- `b2a_hex(b"abcdef", b":", 2) = b"6162:6364:6566"`;
  `b2a_hex(b"abcdef", b":", 4) = b"6162:63646566"`;
  `b2a_hex(b"abcdef", b":", -4) = b"61626364:6566"`.

## 2. Base64 (`a2b_base64`, `b2a_base64`)

### Encoding

- Standard MIME Base64 alphabet `A-Z a-z 0-9 + /`, `=` padding; groups of three
  input bytes → four six-bit symbols; tails of 1/2 bytes emit 2/3 symbols plus
  2/1 `=` padding.
- Output length: `4 * ceil(n / 3) + (1 if newline else 0)`. Empty input:
  `b"\n"` with default `newline=True`, `b""` with `newline=False`.
- Complexity O(n), O(1) auxiliary memory; checked size arithmetic before
  allocation.
- Reference: `b2a_base64(b"foo") = b"Zm9v\n"`, `newline=False → b"Zm9v"`;
  `b2a_base64(bytes(range(256)), newline=False)` recorded in probe.

### Decoding

CPython 3.12.3 has two modes (`strict_mode=False` default, `strict_mode=True`),
and probes show non-obvious edges that must be represented by an explicit
state machine, not by a simple "clean quads only" decoder.

Observed rules to encode:

- Alphabet: 64 data chars `A-Z a-z 0-9 + /`; `=` is padding; all other bytes
  are non-alphabet.
- Permissive mode:
  - All 256 injected bytes were accepted in the `YQ<byte>==` probe; only the
    64 data-alphabet bytes affect the decoded data; the remaining 192
    (including whitespace, NUL, invalid symbols, and `=`) do not change that
    baseline result.
  - Excess padding/data after padding is accepted and ignored after the
    decode completes (`YQ==YQ==`, `YQ==extra`, `YQ==\x00` → `b"a"`).
  - Leading/only padding (`=`, `==`, `====`) → empty output.
  - Short/incorrect groups: `YQ`, `YQ=`, `AA`, `AA=` → `Incorrect padding`;
    `Y`, `A`, `A=`, `AAAAA` etc. → the length-1-mod-4 error
    `Invalid base64-encoded string: number of data characters (N) cannot be 1
    more than a multiple of 4`.
  - Padding bits are **not** checked (`YR==`, `Yf==`, `YWK=` decode to `a`/
    `ab`).
- Strict mode:
  - Non-alphabet bytes (including whitespace/newline/NUL) → `Only base64 data
    is allowed`; leading padding → `Leading padding not allowed`;
    discontinuous padding → `Discontinuous padding not allowed`; data/padding
    after a completed padded group → `Excess data after padding`.
  - Observed edges: trailing `=` after a complete unpadded quad is accepted
    (`YWJj=`, `YWJj=====`), while extra padding after a group that already got
    its required padding is rejected (`YQ===`, `YQ====`). The full
    `prefix_len=0..8 × pads=0..4` matrix is recorded in the probe and must be
    reproduced exactly.
  - Strict still does not reject non-zero padding bits.
- `Incomplete` is never raised in the exhaustive 2,801-case short sample; use
  the observed `Error` categories only. No decode path silently accepts missing
  required padding (`YQ` errors in both modes).
- Output upper bound: `3 * ceil(n / 4)` (safe even when non-alphabet bytes are
  ignored; data chars ≤ `n`). Byte output is produced only from complete data
  groups; trailing partial state raises the observed error or is ignored per
  mode.
- Complexity O(n), O(1) auxiliary state (`quad_pos`, `leftchar`, `pads`,
  padding/start state, strict flag).

The state machine must validate with the same ordering as CPython (for example,
`Y!Q` in strict reports `Only base64 data is allowed`, while `YQ=!` reports
`Incorrect padding` permissively and `Only base64 data is allowed` strictly).
Phase 3 golden/differential cases pin these orderings.

## 3. UU (`a2b_uu`, `b2a_uu`)

### Encoding

- Input limit: 45 bytes (`MAX_UU_BYTES`); `>45` → `length: at most 45 bytes at
  once`.
- Length character: `0x20 + n` for `n` bytes (space for 0, `!` for 1, …, `M`
  for 45). With `backtick=True`, a zero length character is `` ` `` (`0x60`)
  instead of space; zero data digits use `` ` `` instead of space.
- Data: groups of 3 bytes → four 6-bit values → chars `0x20 + value`
  (`0`→space, `63`→`_`), padding incomplete groups with zero 6-bit values.
  For `n=0` the line has no data chars. The result is
  `length_char + 4*ceil(n/3) data chars + '\n'` (e.g. `b" \n"` for empty,
  `b"#86)C\n"` for `b"abc"`).
- Output is at most 62 bytes; no overflow. O(n) time; O(1) auxiliary memory.

### Decoding

- Length character formula verified for all 256 single-byte inputs:
  `length = (first_byte - 0x20) & 0x3f` (0–63). `a2b_uu(b"")` deterministically
  returns 32 NUL bytes in CPython 3.12.3 (consistent with a zero-valued first
  byte), while a single space/backtick byte returns `b""`; this quirk is
  recorded and planned to match explicitly.
- Data characters: 67 valid byte values:
  - `0x20..0x5F` → values `0..63` (`byte - 0x20`);
  - space (`0x20`), backtick (`0x60`), LF (`10`), CR (`13`) → value `0`;
  - all other bytes → `alphabet: illegal char`.
- Required data-character count is `4 * ceil(length / 3)` (for length 0, 0);
  missing trailing data characters are treated as value 0 and output is
  zero-filled to the declared length (observed `#86` → `b"a`\x00"`,
  `#` → `b"\x00\x00\x00"`). Length 63 is accepted and yields 63 bytes when
  data is present.
- After consuming the required data, trailing bytes are validated: only LF
  (`10`), CR (`13`), space (`32`), and backtick (`96`) are accepted; other
  bytes → `length: trailing garbage` (observed for tab, NUL, extra data,
  second line, text after newline).
- Output allocation is bounded to at most 63 bytes (or 32 for the empty quirk);
  no output-size overflow is possible. Scanning input is O(n); O(1) auxiliary
  state.

## 4. Quoted-printable (`a2b_qp`, `b2a_qp`)

This family has the richest context rules. Phase 2 should implement explicit
state machines and validate them against the exhaustive per-byte maps and
boundary cases already recorded in the probe.

### Encoding (`b2a_qp`)

Observed rules (all 8 combinations of `quotetabs`, `istext=True`, `header` are
recorded for every byte in `qp.encode_option_maps`):

- Safe literal bytes: printable ASCII `33..126`, except `=`, which always
  becomes `=3D`. Other bytes (`0..32`, `127..255`) encode as uppercase `=XX`;
  exceptions are newline/CR/space/tab handling below, and the lone-dot rule.
- `istext=True`: preserve `\n` and `\r\n` as line breaks; a lone `\r` is
  emitted literally as a safe byte (and is not considered a text line break
  for trailing-space detection). `istext=False`: encode `\r`/`\n` as `=0D`/
  `=0A`.
- Space/tab:
  - `quotetabs=True`: encode space/tab as `=20`/`=09` everywhere (unless the
    header/lone-dot rules apply; observed header+quotetabs still `=20/=09`).
  - `quotetabs=False`: internal space/tab are literal by default; a trailing
    space/tab at end of input is encoded (`=20`/`=09`); in text mode, a space
    before a real line break (`\n`/`\r\n`) is encoded (`=20`), or in header
    mode becomes `_` instead; a space before a lone `\r` stays literal in
    non-header text mode.
  - `header=True`: literal space maps to `_` except the final trailing space
    at EOF (which encodes as `=20`); literal `_` maps to `=5F`.
- Lone-dot rule: a `.` at the beginning of a line is encoded as `=2E` when the
  next byte is NUL (`0`), LF (`10`), CR (`13`), or end of data; otherwise `.`
  stays literal (`..`, `.a`, `. `, `.\t` preserve the dot). Probe
  `qp.dot_trigger_bytes == [0, 10, 13]`.
- Line wrapping:
  - Output lines are bounded to 76 columns using a soft break `=` + newline.
  - Soft-break newline bytes follow the **first** newline in the input: if the
    first `\n` is immediately preceded by `\r`, soft breaks use `\r\n`;
    otherwise they use `\n` (default `\n` when input has no `\n`). Verified
    with mixed newline inputs.
  - Boundary observations: 75/76 literal chars fit unwrapped; 77 wraps as
    75 chars + `=\n` + remainder; encoded three-column tokens reserve space
    for the soft break and can wrap earlier; CRLF inputs use `=\r\n`.
    Exact 74–78 and `\r\n` boundaries are recorded in `qp.encode_cases` and
    `qp.encode_wrap_matrix`.
- Output has no data-dependent error path; only the `size:` guard can fail.
  A conservative capacity bound is `4 * n + 8` (each input byte at most 3
  encoded chars plus soft-break overhead), checked before allocation; Phase 2
  can refine to a tighter checked bound if desired while preserving the guard.

### Decoding (`a2b_qp`)

- Raw bytes other than `_` (when `header=True`) or `=` are copied unchanged;
  bytes ≥128 and NUL pass through.
- `header=True`: raw `_` → space; `=5F`/`=5f` decode to literal `_` in both
  modes.
- On `=`:
  - `=\n`: removed.
  - `=\r\n`: removed.
  - `=\r` not immediately followed by `\n`: skips everything through the next
    `\n` (inclusive) or EOF (observed `abc=\rX\nY → abcY`,
    `abc=\rXYZ\nQ → abcQ`, `abc=\rX → abc`, `abc=\r\r\n → abc`).
  - `=hh` with two valid hex digits: decode to one byte (either case).
  - `=` followed by `=`: emit one literal `=` and consume both (observed
    `== → =`, `=== → =`, `==== → ==`, `==41 → =41`).
  - `=` followed by any other invalid/truncated byte: emit `=` plus that byte
    (applying the header `_` → space transform to it) and consume both; a
    trailing `=` at EOF is dropped. Examples: `a=ZZb → a=ZZb`,
    `a=2 → a=2`, `=G=41 → =GA`, `=4=41 → =4A`, `a= → a`.
  - `=` followed by a single hex digit at EOF (`a=4`) preserves `=4`; the
    fallback consumes the digit as ordinary output.
- No malformed-input exception is raised in observed CPython behavior (lenient
  decoder); malformed sequences produce deterministic bytes. Output length is
  at most input length. Complexity O(n); O(1) auxiliary state beyond output;
  the `=\r` skip advances forward so it remains linear.

## 5. CRC-32 (`crc32`)

- Standard IEEE 802.3/zlib CRC-32: reflected polynomial `0xEDB88320`,
  initial state `0xFFFFFFFF ^ crc_initial`, byte update, final XOR
  `0xFFFFFFFF`. The CPython initial value is the previous checksum (0 for a
  new stream).
- Table-driven implementation: build a 256-entry `UInt32` table from the
  polynomial (verified in
  [`../probes/mojo/probe_tables_arithmetic.mojo`](../probes/mojo/probe_tables_arithmetic.mojo));
  update per byte:
  `crc = (crc >> 8) ^ table[(crc ^ byte) & 0xFF]`.
- Complexity O(n) time; 256-entry table (1 KiB) or comptime table; O(1)
  additional state; result masked to unsigned 32 bits.
- Verified reference vectors (CPython 3.12.3 and `zlib.crc32` agree):
  - `crc32(b"") = 0`
  - `crc32(b"abc") = 891568578` (`0x352441C2`)
  - `crc32(b"123456789") = 3421780262` (`0xCBF43926`)
  - `crc32(b"123456789", 1) = 3700370789` (`0xDC8F2D65`)
  - `crc32(b"123456789", 0xFFFFFFFF) = 3523400311` (`0xD1F0F0F7`)
  - `crc32(bytes(range(256))) = 688229491` (`0x29058C73`)
  - Incremental split equality holds for all recorded splits.
- CPython masks arbitrary Python initial `crc` values to 32 bits; the Mojo
  typed API uses `UInt32` (callers mask before call).

## 6. CRC-HQX (`crc_hqx`)

- Polynomial `0x1021`, MSB-first, no input/output reflection, no final XOR;
  the required initial `crc` is masked to 16 bits in CPython. This matches the
  observed CRC-16/XMODEM-style update with supplied initial state.
- Bitwise or table-driven update; verified bitwise algorithm in
  [`../probes/mojo/probe_tables_arithmetic.mojo`](../probes/mojo/probe_tables_arithmetic.mojo).
  For each byte, XOR into high byte and process 8 shifts with polynomial
  `0x1021` when the high bit is set; keep values masked to 16 bits.
- Complexity O(n); O(1) state; result unsigned 16 bits.
- Verified reference vectors:
  - `crc_hqx(b"123456789", 0) = 12739` (`0x31C3`)
  - `crc_hqx(b"123456789", 0xFFFF) = 10673` (`0x29B1`)
  - `crc_hqx(b"abc", 0) = 40406` (`0x9DD6`)
  - `crc_hqx(bytes(range(256)), 0) = 32341` (`0x7E55`)
  - `crc_hqx(b"", any) = initial & 0xFFFF` (e.g. `-1 → 65535`,
    `0x10000 → 0`)
  - Incremental split equality holds for all recorded splits.
- Phase 2 must verify Mojo narrowing/overflow behavior in the bitwise update
  and mask explicitly; the probe produced the exact vectors on the pinned
  compiler.

## 7. Historical HQX (`a2b_hqx`, `b2a_hqx`, `rledecode_hqx`, `rlecode_hqx`)

These functions are **not present** in the verified CPython 3.12.3 `binascii`
module (`hasattr` false for all four). They are therefore not implemented,
not stubbed, and not benchmarked in v0.1.0. No third-party HQX code is copied.

## 8. Cross-cutting concerns

- **Encoding/decoding output sizing:** use checked arithmetic
  (`MAX_OUTPUT_BYTES = 1 GiB`) before allocating; reject with `size:` if the
  computed bound exceeds it. Do not allocate based on an unchecked
  multiplication.
- **Narrowing:** `UInt8`/`UInt16`/`UInt32` conversions must be explicit and
  masked where needed; Python arbitrary-int masking is replaced by typed
  arguments.
- **Character classification:** only ASCII tables/arithmetic (hex digits,
  Base64 alphabet, UU/ QP rules); no Unicode tables are generated or needed.
- **References:** RFC 2045 (Base64, quoted-printable), RFC 4648 (Base64
  alphabet/padding), POSIX/Unix UU conventions, IEEE 802.3/zlib CRC-32
  polynomial, and CRC-16/CCITT/XMODEM polynomial 0x1021. These are public
  specifications/algorithms; no implementation code or lookup tables are
  copied from CPython or third parties.
