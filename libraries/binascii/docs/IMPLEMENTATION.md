# Implementation — native Mojo `mojo_binascii` v0.1.0 (Phase 2)

This document describes the implemented native Mojo `binascii` package under
`libraries/binascii/mojo/mojo_binascii/`. The behavior oracle is CPython
3.12.3 at `/usr/bin/python3.12`; no CPython source was copied and no Python
runtime, FFI, or `std.base64` dependency is used. Phase 1 design artifacts
remain preserved under `docs/` and `probes/`.

## 1. Module architecture

```text
libraries/binascii/
├── mojo/mojo_binascii/
│   ├── __init__.mojo     # public re-exports only
│   ├── common.mojo       # limits, checked size arithmetic, allocation/range helpers
│   ├── hex.mojo          # a2b_hex, b2a_hex, hexlify, unhexlify
│   ├── base64.mojo       # a2b_base64, b2a_base64
│   ├── uu.mojo           # a2b_uu, b2a_uu
│   ├── qp.mojo           # a2b_qp, b2a_qp
│   └── crc.mojo          # crc32, crc_hqx
├── tests/
│   ├── mojo/             # 7 native test executables + support (35 tests)
│   ├── python/           # framed CLI, smoke tests, Phase 3 oracle/golden suite, reports
│   └── run_tests.py      # native + Python smoke runner (Phase 3 runner: tests/python/run_phase3.py)
├── benchmarks/           # Phase 5 deterministic workload/benchmark harness + results
└── pixi.toml             # library manifest (Pixi CLI unavailable here)
```

Phase 1's architecture used these seven modules (`common`, `hex`, `base64`,
`uu`, `qp`, `crc`, `__init__`) rather than a separate `errors`/`checksum`/
`quoted_printable` split. The implementation follows the Phase 1 architecture;
error construction and checked arithmetic live in `common.mojo` and family
modules. No cross-library imports, global caches, mutable statics, or unsafe
pointers are used.

## 2. Binary representation and ownership

- **Input:** borrowed read-only `Span[UInt8, _]`.
- **Output:** owned `List[UInt8]` returned by value. Public functions allocate a
  fresh list; they never mutate or retain the input span. Mutating a returned
  list does not affect later calls (tested).
- **Checksums:** `UInt32` (`crc32`) and `UInt16` (`crc_hqx`); total functions
  with no allocation.
- **No Unicode path:** all codecs operate on raw bytes 0–255, including `0x00`
  and invalid UTF-8 sequences. `String` is used only for error messages; no
  binary data is converted through `String`/UTF-8. `String.as_bytes()` may be
  supplied by callers for valid text inputs, as in the smoke/Native tests.
- **Output construction:** every allocating function computes an upper bound
  with checked arithmetic, enforces the 1 GiB `MAX_OUTPUT_BYTES` guard, then
  allocates `List[UInt8](capacity=bound)` and appends bytes in one pass. Lists
  are returned with `^` transfer. Errors discard the local output list; no
  partially built result is exposed.

## 3. Public API (implemented)

Exports from `mojo_binascii`:

```mojo
comptime MAX_OUTPUT_BYTES: Int = 1073741824
comptime MAX_UU_BYTES: Int = 45

def a2b_uu(data: Span[UInt8, _]) raises -> List[UInt8]
def b2a_uu(data: Span[UInt8, _], backtick: Bool = False) raises -> List[UInt8]

def a2b_base64(data: Span[UInt8, _], strict_mode: Bool = False) raises -> List[UInt8]
def b2a_base64(data: Span[UInt8, _], newline: Bool = True) raises -> List[UInt8]

def a2b_qp(data: Span[UInt8, _], header: Bool = False) raises -> List[UInt8]
def b2a_qp(data: Span[UInt8, _], quotetabs: Bool = False,
           istext: Bool = True, header: Bool = False) raises -> List[UInt8]

def a2b_hex(data: Span[UInt8, _]) raises -> List[UInt8]
def b2a_hex(data: Span[UInt8, _], sep: Optional[UInt8] = None,
            bytes_per_sep: Int = 1) raises -> List[UInt8]
def hexlify(data: Span[UInt8, _], sep: Optional[UInt8] = None,
            bytes_per_sep: Int = 1) raises -> List[UInt8]
def unhexlify(data: Span[UInt8, _]) raises -> List[UInt8]

def crc32(data: Span[UInt8, _], crc: UInt32 = 0) -> UInt32
def crc_hqx(data: Span[UInt8, _], crc: UInt16) -> UInt16
```

`sep=None` means no separator; `sep=Some(byte)` inserts a single byte.
`bytes_per_sep` must be in `[-2147483648, 2147483647]` (C-int boundary observed
on CPython 3.12.3); outside raises `overflow: bytes_per_sep out of C int range`.

### Python exception classes (`Error`, `Incomplete`)

Per the Phase 1 approved error model (`docs/API_SCOPE.md`), Python exception
types are not reproduced: all failures raise Mojo's built-in `Error` with the
deterministic category prefixes in [`ERRORS.md`](ERRORS.md). `binascii.Error`
is a `ValueError` subclass and `binascii.Incomplete` is an `Exception` subclass
in CPython; Mojo has no Python exception class hierarchy and `Incomplete` was
never raised by any probed CPython 3.12.3 path (including 2,801 exhaustive
Base64 short inputs and the Phase 3 corpus). No fake `Incomplete` class or
compatibility symbol is exported; see [`ERRORS.md`](ERRORS.md) §5 for the
deviation record.

### Typed API deviations (planned in Phase 1, retained)

- No Python `str`, `bytearray`, `memoryview`, or arbitrary buffer protocol;
  callers pass `Span[UInt8, _]` (use `text.as_bytes()` for text bytes).
- No non-ASCII Latin-1 `str` separator quirk in `b2a_hex`; callers pass a
  `UInt8` (including 0x00–0xFF) explicitly.
- CRC initial states are typed `UInt32`/`UInt16`; callers mask arbitrary Python
  ints before calling. Bool/float Python coercion does not exist in Mojo.
- No Python exception classes/messages; categories/prefixed messages are
  deterministic. No runtime/type-argument errors exist for typed inputs.
- `MAX_OUTPUT_BYTES` is an intentional 1 GiB logical output guard not present
  in CPython.

## 4. Hexadecimal implementation (`hex.mojo`)

- Lowercase alphabet `0123456789abcdef` in a `StaticTuple[UInt8, 16]`.
- Encode: exact output size `2*n + sep_count`, where `sep_count` is zero for no
  separator/zero `bytes_per_sep`/`|bytes_per_sep| >= n`, else
  `(n - 1) // |bytes_per_sep|`. Separators are inserted after byte `i` if
  `(n - 1 - i) % bps == 0` for positive `bps`, or `(i + 1) % -bps == 0` for
  negative `bps`. Output is allocated with checked arithmetic and validated
  against `MAX_OUTPUT_BYTES`.
- Decode: odd length checked first (`length: odd-length string`) before any
  digit validation, matching CPython; even-length pairs map `0-9`, `A-F`,
  `a-f` to nibbles, invalid bytes raise `alphabet: non-hexadecimal digit
  found`. Output capacity `n // 2`.
- `hexlify`/`unhexlify` are thin wrappers with identical behavior.
- All 256 byte values encode/decode; embedded NUL/high bytes preserved.

## 5. Base64 implementation (`base64.mojo`)

### Encoding

- Standard alphabet `A-Z a-z 0-9 + /`; groups of three bytes emit four six-bit
  symbols; 1-byte tail emits two symbols + `==`; 2-byte tail emits three
  symbols + `=`.
- Output bound `4 * ceil(n/3)` plus 1 when `newline=True`; newline is a single
  `0x0A`; empty input yields `b"\n"` (default) or `b""`.
- Arithmetic encodes values without a runtime table.

### Decoding state machine

The decoder reproduces the CPython 3.12.3 algorithm rather than relying on
higher-level `base64.b64decode` behavior:

- Tracks `quad_pos` (0–3), `leftchar`, `pads`, `padding_started`, and
  `data_count`.
- Strict leading check: if first byte is `=` → `padding: leading padding not
  allowed`.
- On a data byte: strict rejects bytes outside the standard alphabet with
  `alphabet: only base64 data is allowed`; permissive skips them. Strict
  rejects data after any `=` with `padding: discontinuous padding not allowed`.
  `pads` resets on data; `data_count` increments.
- On `=`: sets `padding_started`. Only when `quad_pos >= 2` does `pads`
  increment; when `quad_pos + pads >= 4`, the quad completes. Strict checks for
  any remaining byte (`i + 1 < n`) and raises `padding: excess data after
  padding`; permissive returns the decoded output immediately (ignoring all
  trailing bytes/padding/data).
- Padding bits are not validated in either mode; `YR==`/`YWF=` decode as in
  CPython. `Incomplete` is never raised.
- At end: `quad_pos == 1` raises `length: invalid base64-encoded string:
  number of data characters (N) cannot be 1 more than a multiple of 4` using
  the tracked data count; `quad_pos` 2/3 raises `padding: incorrect padding`;
  `quad_pos == 0` returns output.
- Capacity bound `3 * ceil(n/4)` checked before allocation.

## 6. UU implementation (`uu.mojo`)

- Encode: rejects `len > MAX_UU_BYTES (45)` with `length: at most 45 bytes at
  once`; length character is `0x20 + n`, or `` ` `` for empty input when
  `backtick=True`; groups of 3 bytes produce four 6-bit symbols (`0x20 + v`,
  or `` ` `` for zero when `backtick=True`); one trailing `\n`; capacity
  `2 + 4*ceil(n/3)`.
- Decode: emulates CPython's bit-accumulating loop:
  - First byte length `(byte - 0x20) & 0x3F` via `(Int(byte)+224)&63`; empty
    input uses the deterministic `32`-NUL-byte quirk (`bin_len=32`, reading
    missing characters as zero).
  - Data characters are processed only until `bin_len` output bytes are
    produced; missing characters are zero; LF/CR map to zero; valid bytes are
    `0x20..0x60` mapped `(byte-0x20)&0x3F` (space/backtick map zero); other
    bytes raise `alphabet: illegal char`.
  - Each character shifts 6 bits into `leftchar`; whenever 8 bits are
    available, one byte is emitted and remaining bits masked.
  - Remaining bytes after output completion are accepted only when they are
    space (32), backtick (96), LF (10), or CR (13); otherwise `length: trailing
    garbage`.
- Output capacity is at most 63 bytes (plus the 32-byte empty quirk), so no
  large allocation path exists.

## 7. Quoted-printable implementation (`qp.mojo`)

### Encoding (`b2a_qp`)

Implementation mirrors the observed CPython 3.12.3 encoder:

- Pre-scan determines `crlf`: the first `\n` in input, if at index > 0 and
  immediately preceded by `\r`, enables `\r\n` for all soft breaks/newline
  emission; otherwise `\n` is used (global style conversion behavior).
- Per-byte `_qp_should_encode` condition:
  - `byte > 126`, `byte == '='`, `header && byte == '_'`;
  - lone-dot rule: `byte == '.' && linelen == 0` and next byte is end-of-input,
    NUL, LF, or CR;
  - `!istext` and byte is CR/LF;
  - space/tab at end of input;
  - control `byte < 33` except CR/LF, when `quotetabs` or byte is not space/tab.
- Encoded branch: if `linelen + 3 >= 76`, emits soft break (`=` + optional
  CR + LF), resets `linelen`; then emits `=XX` uppercase and adds 3 columns.
- Text newline branch (`istext` and byte is LF, or CR followed by LF): resets
  `linelen`; if the last output byte is space/tab, replaces it with `=XX`
  (the `Spectre` of trailing whitespace protection); emits optional CR + LF
  based on global `crlf`; consumes 1 byte for LF or 2 for CRLF.
- Literal branch: if not last, next is not LF, and `linelen + 1 >= 76`, emits
  soft break; increments `linelen`; in header mode maps space to `_`, otherwise
  copies byte.
- Output capacity is conservative `4*n + 8` (checked); actual output is exact.
  No data-dependent error path.

### Decoding (`a2b_qp`)

Lenient CPython state machine:

- On `=`: advance; EOF drops trailing `=`; `\n` removes it; `\r` skips through
  and including the next `\n` (or EOF); second `=` emits one literal `=`;
  two hex digits decode a byte; otherwise emit `=` without consuming the
  following byte, which is processed normally (so invalid escapes preserve
  both characters and header `_` rules still apply to the following byte).
- `header=True` maps raw `_` to space; `=5F`/`=5f` decode to `_` in both modes.
- All other bytes (including high bytes/NUL) pass through unchanged.
- No malformed-input error path was observed in CPython 3.12.3; output length
  is bounded by input length. `allocate_output(n)` applies the size guard.

## 8. Checksum implementation (`crc.mojo`)

- `crc32(data, crc: UInt32 = 0)`: uses an immutable `comptime
  StaticTuple[UInt32, 256]` table precomputed for polynomial `0xEDB88320`
  (generated algebraically; no mutable global state). Updates
  `value = table[(value ^ byte) & 0xFF] ^ (value >> 8)` with initial
  `crc ^ 0xFFFFFFFF` and final `^ 0xFFFFFFFF`. Matches CPython 3.12.3 vectors
  (`crc32(b"123456789") = 3421780262`, `crc32(b"abc") = 891568578`, all-256
  bytes = `688229491`) and incremental concatenation. Phase 5 replaced the
  earlier per-call `List` table construction with this static table (see
  [`OPTIMIZATION_REPORT.md`](OPTIMIZATION_REPORT.md)).
- `crc_hqx(data, crc: UInt16)`: MSB-first bit update using polynomial `0x1021`;
  for each byte XOR into high byte and perform 8 shifts/masks on `UInt16`.
  Matches vectors `crc_hqx(b"123456789", 0) = 12739`,
  `crc_hqx(b"123456789", 0xFFFF) = 10673`, `crc_hqx(b"abc", 0) = 40406`, and
  all-256-bytes values.
- Both functions return unsigned widths and are deterministic/total for typed
  inputs; `crc32` performs no heap allocation, and `crc_hqx` remains scalar
  bitwise.

## 9. Resource limits and safety

See [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md) and
[`ERRORS.md`](ERRORS.md). Implemented:

- `MAX_OUTPUT_BYTES = 1,073,741,824` logical output guard with checked multiply/
  add/ceiling division before allocation (`common.mojo`).
- `MAX_UU_BYTES = 45`.
- `bytes_per_sep` validation against `[-2147483648, 2147483647]`.
- No unchecked indexing: loops use derived bounds; defensive `require_range`
  helper tested.
- No fixed RSS claim: the 1 GiB guard is logical output accounting.
- No unsafe pointers, FFI, or Python runtime.

## 10. Compiler constraints observed in Phase 2

Using the pinned `Mojo 1.2.0 (2016d0cd)` compiler:

- Shift right/left operands must have compatible types: `UInt32` shift by an
  `Int` failed; shifting by `UInt32(leftbits)` was required (fixed in
  `uu.mojo`).
- `String(integer)` converts integers for dynamic error messages (used in the
  Base64 data-count message).
- `List` slices do not support negative start indices; tests use explicit
  positive ranges.
- `Optional[UInt8]` truthiness (`__bool__`) is presence-based; `Some(0)` is
  truthy. Typed default arguments and keyword arguments work as probed in
  Phase 1.
- List index OOB aborts the process (Phase 1 finding); implementation derives
  all indices from validated lengths.

## 11. Validation performed (Phase 2 baseline and later updates)

- Phase 2 baseline: Native Mojo tests: 7 executables, **34 tests**, all
  passing (see [`PHASE_2_REPORT.md`](PHASE_2_REPORT.md)).
- Python smoke tests: **5 pytest tests**, all passing via the framed CLI built
  from the native package. These are smoke tests; full differential, golden,
  randomized, metamorphic, and adversarial campaigns belong to Phase 3.
- Development oracle checks (not claimed as the Phase 3 suite) compared
  12,813 representative/exhaustive generated cases and 4,600 additional
  randomized cases including error categories; all matched CPython 3.12.3
  success/failure, output bytes/ints, and mapped categories.
- All six Phase 1 Mojo probes were re-run and still pass; Phase 1 CPython probe
  results remain deterministic and unchanged.
- Phase 3 (see [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md)): golden 6,920,
  curated differential 6,920, exhaustive single-byte 5,888, exhaustive
  two-byte 1,507,328, three-byte partition 62,192, randomized 4,800,
  metamorphic 960 assertions, adversarial 1,242 cases plus 10 CLI framing
  checks; zero mismatches; no production changes.
- Phase 4 (see [`PHASE_4_REPORT.md`](PHASE_4_REPORT.md) and
  [`CODE_REVIEW.md`](CODE_REVIEW.md)): production modules re-reviewed with no
  code changes; native suite now **35 tests** (added
  `test_decode_output_independence_and_input_immutability`); 232,279 additional
  independent edge-case probes matched CPython 3.12.3; Phase 3 suite rerun
  clean.
- Phase 5 (see [`PHASE_5_REPORT.md`](PHASE_5_REPORT.md),
  [`PERFORMANCE.md`](PERFORMANCE.md), [`OPTIMIZATION_REPORT.md`](OPTIMIZATION_REPORT.md)):
  benchmarked 152 correctness-gated workloads against CPython 3.12.3 (5 runs);
  replaced CRC-32 per-call table construction with an immutable comptime table;
  16 B CRC-32 batch latency improved 160.81 → 12.92 ns (vs CPython 0.56× →
  6.91×); full native/smoke/Phase 3 suites and golden drift re-run clean after
  the single production change.

## 12. Known limitations / intentional deviations

- No Python exception classes or compatibility symbols (`Error`/`Incomplete`);
  built-in Mojo `Error` categories instead.
- Typed `Span[UInt8, _]` only; no `str`/buffer protocol/non-contiguous views.
- `b2a_hex` separator is a single `UInt8`; CPython's Latin-1 `str` separator
  quirk is outside the typed API.
- CRC inputs are typed unsigned initial states; CPython's arbitrary Python-int
  masking/bool/float coercion is outside the typed API.
- `MAX_OUTPUT_BYTES` guard and conservative QP capacity bound `4*n + 8` are
  intentional Mojo resource protections; some very large QP inputs near the
  1 GiB output boundary may be rejected conservatively. No fixed RSS claim.
- CRC-32 uses a scalar table loop (immutable comptime table); its bulk
  per-byte cost remains ~9× CPython's optimized C loop, deferred to future
  optimization (slice-by-N/hardware) rather than Phase 5.
- No streaming/public append APIs or SIMD paths in v0.1.0.
- No root integration, release artifacts, or commits in Phase 2.

## 13. Release metadata and publication (Phase 6)

- **Version:** `binascii` v0.1.0 (`mojo_binascii`), directory
  `libraries/binascii/`.
- **Release form:** source release inside the PyroMojo monorepo; no standalone
  wheel/Conda/`.mojopkg` artifact.
- **Published release:** source tag `binascii-v0.1.0` (annotated, tag object
  `b2f0dde8b3eaece30dfa739368b02388b424d573`, pointing to release commit
  `8064ceab67169ca8fe014d22d20ec1cd752d8280`
  `release(binascii): prepare v0.1.0`); GitHub Release
  `PyroMojo binascii v0.1.0`
  (<https://github.com/adarshsoloman/pyromojo/releases/tag/binascii-v0.1.0>),
  source-only with 0 assets, published `2026-12-29T18:16:09Z` UTC
  (`draft=false`, `prerelease=false`).
- **Release documentation:** [`../CHANGELOG.md`](../CHANGELOG.md),
  [`../RELEASE_NOTES.md`](../RELEASE_NOTES.md),
  [`GITHUB_RELEASE_DRAFT.md`](GITHUB_RELEASE_DRAFT.md),
  [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md), and
  [`PHASE_6_REPORT.md`](PHASE_6_REPORT.md).
- **Root integration:** root `README.md` library row/counts/benchmark/license
  attribution/repository structure, `THIRD_PARTY_NOTICES.md` binascii notice,
  root `pixi.toml` `test-binascii`, `scripts/run_all_tests.py` `binascii_`
  native suite and exact CPython 3.12.3 golden drift check,
  `scripts/run_library_tests.py` `binascii` vector/pytest integration, and
  library `pixi.toml` `test = "python ../../scripts/run_library_tests.py binascii"`.
- **Release status:** validation passed on 2026-12-29 — 35 native tests,
  5 pytest smoke tests, complete Phase 3 suite (0 mismatches; full 16.7M
  three-byte space not exhausted), direct root library-runner pass, and
  benchmark validation 152/152 exact. Publication verified in
  [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md) and
  [`PHASE_6_REPORT.md`](PHASE_6_REPORT.md).
- **Environment limitation:** Pixi CLI unavailable (`pixi: not found`); no
  Pixi solve/install/lock or task execution validation claimed. Root
  `scripts/run_all_tests.py` exits at the existing Fractions/Pixi prerequisite;
  direct `scripts/run_library_tests.py binascii` passes.
