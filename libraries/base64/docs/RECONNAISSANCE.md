# Reconnaissance — CPython 3.12.3 `base64` → native Mojo

This is the Stage 1 reconnaissance record for the PyroMojo `base64` port. It
combines live verification on the local checkout (2026-12-18), source
inspection of CPython 3.12.3 and Modular's Mojo repository, repository-recorded
Mojo probe evidence, and an ecosystem/licensing audit.

Evidence labels used throughout Stage 1 documents:

- **Verified (live)** — executed in this checkout during Stage 1.
- **Static source** — read from a pinned source tree/tag or repository file;
  not itself an execution result.
- **Repo-recorded** — observed in an earlier PyroMojo phase and recorded in this
  repository; not re-executed during Stage 1 unless stated.
- **Assumption** — design inference pending Stage 2 proof.
- **Unresolved** — requires further investigation or approval.

## 1. Live environment

Verified on 2026-12-18:

| Item | Value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main` at `1af99d29a2d7ddc7c95c1e3fd3b321b658efe6f8`, aligned with `origin/main` |
| Working tree | Only pre-existing `M TIMESTAMP.md`; preserved untouched |
| Host | Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic`, x86-64 |
| CPU / RAM | AMD Ryzen 7 6800H, 16 logical CPUs; ~14 GiB RAM visible |
| Pinned Mojo | `.pixi/envs/default/bin/mojo`: **`Mojo 1.2.0 (2016d0cd)`** |
| System `mojo` | `/usr/local/bin/mojo`: `Mojo 1.0.0 (ed45d567)` — **not used** |
| CPython oracle | `/usr/bin/python3.12`: **CPython 3.12.3** (`main, Dec 15 2026`) |
| Test driver Python | `.venv/bin/python`: Python 3.13.14, pytest 9.2.0 |
| Lint tool | `.venv/bin/ruff`: ruff 0.17.4 |
| Pixi CLI | Unavailable (`pixi: not found`); no solve/install/lock validation |
| Git | `/usr/bin/git` 2.56.1 |

The `.pixi/envs/default` and `.venv` environments are present; an earlier
session that observed them as empty was incorrect/stale. Live probes confirmed
the toolchain.

## 2. Repository conventions inspected

- Libraries live under `libraries/<name>/`, with native package layouts
  `mojo/mojo_<name>/` (for example `libraries/struct/mojo/mojo_struct/`,
  `libraries/audioop/mojo/mojo_audioop/`). The proposed `base64` package will be
  `libraries/base64/mojo/mojo_base64/` to match repository convention and avoid
  collision with the stdlib `std.base64` package.
- Tests are organized under `tests/mojo/`, `tests/python_compat/` (pytest +
  private framed Mojo CLI), and `tests/vectors/` (deterministic generator +
  checked-in golden JSON), as in `struct`, `difflib`, `audioop`, and others.
- Root integration points for an implemented library are
  `scripts/run_all_tests.py` (`MOJO_SUITES`), `scripts/run_library_tests.py`
  (`VECTOR_COMMANDS`, test invocation), root `pixi.toml` task entries, root
  `README.md` catalog, and `THIRD_PARTY_NOTICES.md`. **None of these were
  modified in Stage 1.**
- Library manifests are `libraries/<name>/pixi.toml` with pinned Python
  3.12.3, Mojo 1.2.0, pytest, and `test` / `test-python` tasks. `struct` has
  no `pixi.lock` because the Pixi CLI was unavailable; lockfiles must not be
  fabricated.
- Correctness baseline conventions: exact CPython 3.12.3 oracle, golden vector
  drift check, seeded randomized differential testing, native Mojo tests, and
  benchmark validation gates before timing.
- Error convention (from `struct`): Mojo `Error` with deterministic category
  prefixes, not Python exception classes/messages; bounds and size arithmetic
  are checked before indexing/allocating.

## 3. CPython 3.12.3 API analysis

Sources: `/usr/bin/python3.12` live probes on 2026-12-18; CPython `v3.12.3`
[`Lib/base64.py`](https://github.com/python/cpython/blob/v3.12.3/Lib/base64.py),
[`Lib/test/test_base64.py`](https://github.com/python/cpython/blob/v3.12.3/Lib/test/test_base64.py),
[`Doc/library/base64.rst`](https://github.com/python/cpython/blob/v3.12.3/Doc/library/base64.rst),
and [`Doc/library/binascii.rst`](https://github.com/python/cpython/blob/v3.12.3/Doc/library/binascii.rst).

### 3.1 Public inventory (verified live)

`base64.__all__` contains 20 names:
`encode`, `decode`, `encodebytes`, `decodebytes`, `b64encode`, `b64decode`,
`b32encode`, `b32decode`, `b32hexencode`, `b32hexdecode`, `b16encode`,
`b16decode`, `b85encode`, `b85decode`, `a85encode`, `a85decode`,
`standard_b64encode`, `standard_b64decode`, `urlsafe_b64encode`,
`urlsafe_b64decode`.

Constants (verified live): `MAXLINESIZE = 76`, `MAXBINSIZE = 57`.

Signatures (verified live via `inspect.signature`):

| Function | Signature | v0.1.0 decision |
|---|---|---|
| `b16encode` | `(s)` | Include |
| `b16decode` | `(s, casefold=False)` | Include |
| `b32encode` | `(s)` | Include |
| `b32decode` | `(s, casefold=False, map01=None)` | Include |
| `b32hexencode` | `(s)` | Include |
| `b32hexdecode` | `(s, casefold=False)` | Include |
| `b64encode` | `(s, altchars=None)` | Include |
| `b64decode` | `(s, altchars=None, validate=False)` | Include |
| `standard_b64encode` | `(s)` | Include |
| `standard_b64decode` | `(s)` | Include |
| `urlsafe_b64encode` | `(s)` | Include |
| `urlsafe_b64decode` | `(s)` | Include |
| `b85encode` | `(b, pad=False)` | Include (v0.1.0 target) |
| `b85decode` | `(b)` | Include (v0.1.0 target) |
| `a85encode` | `(b, *, foldspaces=False, wrapcol=0, pad=False, adobe=False)` | Include (v0.1.0 target) |
| `a85decode` | `(b, *, foldspaces=False, adobe=False, ignorechars=b' \t\n\r\v')` | Include (v0.1.0 target) |
| `encodebytes` | `(s)` | Include |
| `decodebytes` | `(s)` | Include |
| `encode` | `(input, output)` | Deferred |
| `decode` | `(input, output)` | Deferred |

### 3.2 Input types and error classes (live + source)

- Modern encode functions accept bytes-like objects (`bytes`, `bytearray`,
  `memoryview`, `array('B')`) and reject `str`/`list` with `TypeError`.
- Modern decode functions accept bytes-like or ASCII `str`; non-ASCII `str`
  raises `ValueError: string argument should contain only ASCII characters`;
  invalid non-buffer types raise `TypeError`.
- `encodebytes`/`decodebytes` use the stricter legacy `_input_type_check`:
  `str` raises `TypeError: expected bytes-like object, not str`; multi-dimensional
  or non-byte-format memoryviews are also rejected. (Live verified for `str`.)
- `binascii.Error` is a subclass of `ValueError`. Base64/Base32/Base16 decode
  malformed/incorrectly padded input raises `binascii.Error`; Ascii85/Base85
  decode errors are `ValueError`; wrong `altchars`/`map01` length raises
  `AssertionError` in CPython 3.12.3 (`assert len(...) == ...`); wrong
  `altchars` type raises `TypeError`.
- The Mojo port will use controlled `Error` categories rather than Python
  exception classes (see `API_SCOPE.md`).

### 3.3 Key behavior findings (verified live)

Exact observed cases worth preserving in tests/implementation:

**Base64**
- `b64decode(b"YQ")` and `b64decode(b"YQ=")` → `binascii.Error: Incorrect padding`.
- `b64decode(b"YQ===")` (permissive) → `b"a"`; strict (`validate=True`) →
  `binascii.Error: Excess data after padding`.
- `b64decode(b"YWJj====")` (strict!) → **`b"abc"` OK**; `b"YWJjZg==="` strict →
  `Excess data after padding`. Strict mode's excess-padding handling is nuanced
  and must be matched through differential tests, not guessed.
- Permissive mode discards non-alphabet characters before padding checks:
  `b"YW]3="` → `b"am"`, `b"!YQ=="` → `b"a"`, `b"=YQ=="` → `b"a"`,
  `b"Y W J j"` → `b"abc"`, `b"YQ==\nYQ=="` → `b"a"`.
- Strict mode errors observed: `Only base64 data is allowed` (whitespace /
  invalid byte), `Leading padding not allowed` (`=YQ==`, `==`),
  `Discontinuous padding not allowed` (`Y=Q=`, `YQ=Q`),
  `Excess data after padding` (`YQ==\n`, `YQ==YQ==`, `YQ===`),
  `Incorrect padding` (`Y=Q=` permissive too), and
  `Invalid base64-encoded string: number of data characters (5) cannot be 1
  more than a multiple of 4` (`YWJjZ`).
- `b64encode(b"a")` → `b"YQ=="`; `altchars=b"*$"` works; `altchars` wrong
  length raises `AssertionError`; `altchars="*$"` raises `TypeError`.
- URL-safe uses `-`/`_` and retains `=` padding.

**Base32 / Base32hex**
- Decode requires input length divisible by 8: `b"ME"`, `b"MFRGG"`,
  `b"ME======="`, `b"========"` → `Incorrect padding`.
- Valid partial quanta: `ME======` (`a`), `MFRGG===` (`abc`), `MFRG====` (`ab`).
- Lowercase default → `Non-base32 digit found`; `casefold=True` accepts.
- `map01` is applied before `casefold`; `M1023456` default fails; with
  `map01=b"L"` → `b"b\xdd\xad\xf3\xbe"`, with `map01=b"I"` different output;
  `casefold=True` + `map01=b"I"` on lowercase input works.
- Input length is checked before `map01` length: `b32decode(b"abc", False,
  b"LL")` → `Incorrect padding`, while valid-length input with `map01` length
  not 1 raises `AssertionError` (`b"LL"`, `b""`).
- `b32hexdecode(b"c5h66p35")` default → `Non-base32 digit found`;
  `casefold=True` → `b"abcde"`; no `map01` for base32hex.

**Base16**
- Encode is uppercase. Decode rejects non-hex before odd-length:
  `b"01G"` → `Non-base16 digit found`; `b"0"` → `Odd-length string`;
  with `casefold=True`, `b"abc"` → `Odd-length string` (uppercased first);
  `b"010"` → `Odd-length string`; lowercase default → `Non-base16 digit found`.

**Base85**
- RFC 1924 alphabet includes many printable characters (`!` through `~`
  minus a few), so e.g. `b85decode(b"bad!")` is **valid** (`b"tt\xe8"`).
- `b85decode(b"|NsC1")` → `ValueError: base85 overflow in hunk starting at
  byte 0`; `b85decode(b"|")` also reports overflow (not a bad-character error)
  because `|` is in the alphabet and internal `~` padding forms an overflowing
  hunk.
- `b85decode(b"{{")` → `b"\xff"` (`{` is valid alphabet).

**Ascii85**
- Default `ignorechars` is `b" \t\n\r\v"` (does **not** include form feed `\f`).
- `a85encode(b"\x00")` (no pad) → `b"!!"`; `pad=True` → `b"z"`.
- Space folding (`foldspaces=True`): 4 spaces → `b"y"`; 1/2/3/5/6/7 spaces use
  ordinary Ascii85 digits (`+9`, `+<U`, `+<Vd`, `y+9`, `y+<U`, `y+<Vd`), 8
  spaces → `b"yy"`.
- `a85decode(b"<~~>", adobe=True)` → `b""`; without `adobe` → `Non-Ascii85
  digit found: ~`; `b"<~!!!!~>"` with `adobe=True` → `b"\x00\x00\x00"`.
- `a85decode(b"s")` / `b"s8"` / ... → `Ascii85 overflow`; `b"aaaay"` with
  `foldspaces=True` → `y inside Ascii85 5-tuple`; `b"a z bc"` →
  `z inside Ascii85 5-tuple`.
`a85encode(b"www.python.org", wrapcol=1)` wraps one char per line;
  `a85encode(b"abc", wrapcol=-1)` is accepted and behaves like wrapcol=1
  (truthy, clamped to 1); `wrapcol=2, adobe=True` produces
  `<~\nGB\n...\nb>\n~>` style framing.

**Multiline**
- `encodebytes` emits 76-column lines with a trailing `\n` per chunk:
  lengths 0,1,56,57,58,114,115 produce 0,5,77,77,82,154,159 bytes; empty input
  produces empty output.
- `decodebytes` accepts the wrapped output and uses permissive Base64 decoding.

### 3.4 Input/output model for the Mojo port

The port will be byte-oriented: inputs are `Span[UInt8, _]`; outputs are owned
`List[UInt8]`. Python `str`/buffer-protocol/dynamic coercion and Python
exception classes are intentionally not reproduced (documented in
`COMPATIBILITY_MATRIX.md`). Callers with ASCII text pass `String.as_bytes()`;
because the API receives bytes, CPython's special non-ASCII `str` `ValueError`
does not apply — non-ASCII bytes follow the bytes semantics (for example,
permissive `b64decode` discards them). This is an intentional type-level
difference.

## 4. Mojo 1.2.0 capability summary

Detailed probe sources and outputs are in
[`TOOLCHAIN_FEASIBILITY.md`](TOOLCHAIN_FEASIBILITY.md). Live-verified highlights:

- Pinned `Mojo 1.2.0 (2016d0cd)` runs; `MODULAR_HOME` is required and set to
  `.pixi/envs/default/share/max`.
- `List[UInt8](capacity=...)`, `append`, `resize(n, fill)`, `copy()`, `^` move,
  indexing, slicing work. Out-of-bounds indexing **aborts** the process with an
  assertion (verified live); explicit bounds checks are mandatory.
- `Span[UInt8, _]` and `Span[mut=True, UInt8, _]` work as function parameters
  and locals; a struct field `var data: Span[UInt8, _]` fails to compile
  (`'Span[UInt8, _]' is not concrete`).
- Bitwise shifts/masks work; narrowing casts truncate/wrap silently
  (`UInt8(300) == 44`, `Int8(200) == -56`). Explicit range/overflow checks are
  required.
- `comptime StaticTuple[T, N]` lookup tables work (verified with 8 entries and
  `UInt8`/`Int` indexing). A full 256-entry literal and large-table compile cost
  remain to be tested in Stage 2.
- `String.as_bytes()`, `String(...)`, `Error`/`raises`/`try`/`except` work.
- Options structs with default constructor and default function arguments work;
  `Optional[UInt8]` works. This supports the planned options-struct design for
  optional `altchars`/`map01`/`ignorechars`.
- SIMD: `SIMD[DType.uint8, 16]`, `iota`, elementwise ops, `SIMD.gt`/`select`,
  and compile-time `IndexList` `shuffle` work. A runtime `IndexList` mask fails
  to compile (`cannot use a dynamic value in a parameter list`). `simd_byte_width()`
  returns 32 on this host; `rotate_bits_right` and `std.bit` work.
- **`std.base64` exists and imports in Mojo 1.2.0** (also confirmed at tag
  `mojo/v1.2.0`). It exposes `b64encode`/`b64decode`/`b16encode`/`b16decode`,
  is String/StringSlice-oriented, has a SIMD Base64 encode path, and is **not**
  CPython-compatible (it ignores only whitespace and rejects other non-alphabet
  bytes; requires length divisible by 4; no altchars/validate/urlsafe/Base32/
  Base85/Ascii85/multiline). `b16encode` requires a `StringSpan`, not a
  `Span[UInt8]` (compile error verified live). It is not used as a dependency or
  source copy.

## 5. Ecosystem and duplication audit

Searched 2026-12-18 via GitHub API/raw inspection and local repo search.

| Project | License | Scope / API | Mojo compatibility / status | Overlap / conclusion |
|---|---|---|---|---|
| Modular `std/base64` ([main](https://github.com/modular/modular/tree/main/Mojo/stdlib/std/base64), [mojo/v1.2.0](https://github.com/modular/modular/tree/mojo/v1.2.0/Mojo/stdlib/std/base64)) | Apache-2.0 with LLVM exception | `b64encode`/`b64decode`/`b16encode`/`b16decode`; String/StringSlice; SIMD b64 encode; whitespace-only decode ignoring; length %4 required | Present and importable in pinned Mojo 1.2.0 (verified live) | High overlap on basic Base16/Base64, but narrow and semantically different. Do not wrap; implement independently to cover CPython behavior and remaining formats. |
| [`amarbaro/mojo-base64`](https://github.com/amarbaro/mojo-base64) → moved to [`amarbaro/mojo-libs/libs/base64`](https://github.com/amarbaro/mojo-libs/tree/main/libs/base64) | Apache-2.0; `NOTICE` states portions derived from CPython `Lib/base64.py`/`Modules/binascii.c` (PSF) | Base16/32/32hex/64, altchars, validate, casefold, map01, `_into`; no Base85/Ascii85/multiline/file APIs; matches CPython 3.14.8/3.14.9 byte error messages | Mojo 1.2 stable and 1.3 nightly per README; archived old repo, active in mojo-libs | Closest competitor. Different oracle version (3.14 vs 3.12.3), PSF-derived code, narrower surface. No copying/vendoring; independent implementation. |
| [`atsentia/mojo-base64`](https://github.com/atsentia/mojo-base64) | Apache-2.0 | Standard + URL-safe encode/decode, string helpers, streaming classes; README says URL-safe has no padding | `pixi.toml` targets `max >=24.6,<25` (old); last push 2026-01-02 | Divergent API/semantics (URL-safe no padding), no CPython 3.12.3 compatibility focus. No dependency/copy. |
| [`mzaks/mojo-fast-base64`](https://github.com/mzaks/mojo-fast-base64) | BSD-2-Clause | Chromium/Lemire fast base64 encode/decode (adaptation of `lemire/fastbase64`); 2024 code | Last push 2024-05-07; old Mojo API | Performance experiment, not CPython-compatible; no copy. |
| [`tamnd/mojo.core`](https://github.com/tamnd/mojo.core/tree/main/core/encoding) | Apache-2.0 (Go test/data notices BSD) | Go stdlib-style `base64`, `base32`, `ascii85`, stream encoders/decoders; pre-alpha; Mojo 1.0 pinned | Active (last pushes late 2026); README says pre-alpha/API moving | Overlapping encodings with Go semantics/API (Encoding objects, Go padding/error behavior; no CPython altchars/validate/map01/Ascii85 options/Base85). No copy/dependency. |
| [`briancorbinxyz/post-400-bad-request-001`](https://github.com/briancorbinxyz/post-400-bad-request-001) | No license declared | AVX-512 Base64 store benchmark/article code | Not a library | Not reusable; no copy. |
| [`hirokazumiyaji/encoding-mojo`](https://github.com/hirokazumiyaji/encoding-mojo) | MIT | JSON/YAML/TOML/CSV | No base64 | No overlap. |

Existing PyroMojo libraries: no `base64` implementation found. Decision: build
an independent native Mojo implementation; do not wrap `std.base64`; do not
copy any third-party code or tables; document differences from community
projects.

## 6. Licensing audit

- **CPython 3.12.3** `base64.py` / `binascii.c` are PSF-2.0 (permissive).
  Used only as behavioral reference and test oracle; no source copied.
  Record CPython 3.12.3 reference in `THIRD_PARTY_NOTICES.md` when Stage 2
  implementation begins (not modified in Stage 1).
- **CPython Base85 provenance:** CPython notes its base85 section originated
  from Mercurial. Our implementation must be independently written from
  RFC 1924 and observed behavior, not copied from CPython/Mercurial code.
- **Standards:** RFC 4648 (Base16/32/64), RFC 1924 (Base85 alphabet),
  Adobe Ascii85 conventions. Alphabets/lookup tables are standard factual data;
  generate them independently.
- **Golden vectors:** derived from observed CPython behavior; PSF-2.0 permits
  use/derivation, recorded as derived data per repository policy; not copied
  implementation source.
- **Community implementations:** `amarbaro` includes PSF-derived code (do not
  copy); `mzaks` BSD-2-Clause; `atsentia` Apache-2.0; `tamnd` Apache-2.0;
  `std.base64` Apache-2.0 with LLVM exception. None are dependencies or copied.
- **Conclusion:** no licensing blocker identified; no new runtime dependency
  planned. No redistribution uncertainty currently identified for standard
  alphabets or generated vectors.

## 7. Feasibility verdict and unresolved questions

**Feasible with limitations.** All required primitives exist in Mojo 1.2.0.
The main limitations are:
- Out-of-bounds indexing aborts, so every byte access needs explicit checks.
- Narrowing casts truncate; size/overflow arithmetic must be checked.
- Borrowed spans cannot be stored as struct fields; use span-taking free
  functions and owned `List` results.
- SIMD shuffles require compile-time masks; SIMD paths are deferred until a
  scalar baseline and benchmark evidence.
- `pixi` CLI is unavailable; manifests/lockfiles cannot be validated here.

Unresolved items carried into Stage 2:
1. Exact CPython 3.12.3 strict Base64 excess-padding quirks (observed above)
   need a dedicated differential test matrix before implementation is declared
   compatible.
2. Full 256-entry `StaticTuple` literal compile/performance behavior needs a
   Stage 2 probe; fallback is explicit range checks / smaller tables.
3. Public `*_into` API timing and ownership design are deferred until after the
   scalar allocating baseline.
4. SIMD implementation remains deferred; `IndexList` compile-time masks are
   verified, but `std.simd` APIs changed between Mojo 1.2 and 1.3.
5. No live `pixi` validation; manifest creation waits for an authorized Pixi
   workflow.
