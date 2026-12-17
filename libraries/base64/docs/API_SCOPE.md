# API scope — `base64` v0.1.0 (implemented; Stage 5 verified)

This document defines the frozen Stage 1 public API and records the Stage 2
implementation status. The behavioral reference is CPython 3.12.3 at
`/usr/bin/python3.12`. Stage 5 added only private scalar fast paths and
benchmark tooling; the public API, option structs, error contract, and output
behavior below are unchanged (see `PERFORMANCE_REPORT.md`).

## 1. Design principles

- **Byte-oriented and explicit:** inputs are `Span[UInt8, _]`; outputs are owned
  `List[UInt8]`. No Python runtime, FFI, `str` coercion, or buffer-protocol
  emulation.
- **Mojo-idiomatic first, CPython-compatible behavior second:** functions use
  CPython names where compatibility is the goal, but accept Mojo spans and
  return Mojo lists.
- **Failures are Mojo `Error` values** with deterministic category prefixes;
  Python exception classes/messages are not reproduced (diagnostic facts such
  as bad-character positions and overflow hunk offsets are retained where
  useful).
- **No hidden mutation:** public allocating functions return new lists. Internal
  private helpers validate inputs and checked sizes before writing; failed
  internal helpers can leave bytes in a caller-provided temporary list, so they
  are never exposed publicly.
- **Independent implementation:** no Python import, no other PyroMojo library
  import, no `std.base64` wrapping, no third-party Mojo source/tables copied.

## 2. Frozen scope matrix (implemented)

Status key: **Implemented** = built and covered by Stage 2 native/pytest smoke
tests; **Deferred** = not in v0.1.0; **Excluded** = intentionally not planned.

| Feature / function | Status | Rationale / notes |
|---|---|---|
| `b16encode`, `b16decode(s, casefold=False)` | **Implemented** | Exact error ordering and case sensitivity verified live; native + golden tests. |
| `b32encode`, `b32decode(s, options)` with `casefold`/`map01` | **Implemented** | RFC 4648 base; padding/`map01`/`casefold` ordering preserved; native + golden tests. |
| `b32hexencode`, `b32hexdecode(s, casefold=False)` | **Implemented** | RFC 4648 extended hex; no `map01`; shares base32 engine. |
| `b64encode(s, options)`, `b64decode(s, options)` with `altchars`/`validate` | **Implemented** | Core compatibility surface; state-machine decode reproduces observed strict/permissive quirks. |
| `standard_b64encode`, `standard_b64decode` | **Implemented** | Thin standard-alphabet wrappers; required by `__all__`. |
| `urlsafe_b64encode`, `urlsafe_b64decode` | **Implemented** | Thin `-`/`_` wrappers; padding retained; decoder accepts standard chars like CPython. |
| `encodebytes`, `decodebytes` | **Implemented** | 76-column multiline helpers; included in v0.1.0 (Stage 1 question 1: include). |
| `MAXLINESIZE`, `MAXBINSIZE` | **Implemented** | Exported constants (`76`, `57`). |
| `b85encode(data, pad=False)`, `b85decode(data)` | **Implemented** | RFC 1924 Base85; included in v0.1.0 (question 2: include). |
| `a85encode(data, options)`, `a85decode(data, options)` | **Implemented** | Full option surface (`foldspaces`, `wrapcol`, `pad`, `adobe`, `ignorechars`); scalar implementation. |
| `encode(input, output)`, `decode(input, output)` | **Deferred** | Legacy file-object read/write protocol has no clean native equivalent. |
| `python -m base64` CLI / `main()` | **Excluded** | Script entry point, not library API. |
| Public `*_into` append APIs | **Deferred (internal only)** | Internal private helpers only in v0.1.0 (question 5). |
| Streaming encoder/decoder structs | **Deferred** | Not part of CPython `base64`; requires writer/reader abstraction. |
| SIMD encode/decode paths | **Deferred** | Scalar baseline and scalar Stage 5 optimizations only; Stage 5 measured that scalar fast paths address the main bottlenecks. SIMD remains a future candidate (`PERFORMANCE_REPORT.md` §14). |
| Python `str`, buffer protocol, `memoryview` format/dimension checks, dynamic coercion | **Excluded** | Byte-span API only; `String.as_bytes()` is the caller's conversion. |
| Python exception classes / exact exception messages | **Excluded** | Mojo `Error` with category prefixes; diagnostic facts retained. |
| Python's unbounded allocation behavior | **Intentional difference** | Allocating APIs apply a documented 1 GiB output guard (see §5). |

Question resolutions (Stage 1, unchanged):
1. `encodebytes`/`decodebytes`: **included** and implemented.
2. Base85/Ascii85: **included in v0.1.0** and implemented.
3. Optional parameters: **small options structs with verified default
   constructors and validating builders**; no nullable `Span` hacks.
4. Output-size limit: **yes, 1 GiB guard on allocating APIs**.
5. `*_into`: **internal helpers only in v0.1.0**.

## 3. Public Mojo API (implemented)

All functions are `raises` because checked size arithmetic and the 1 GiB
allocation guard can raise `Error("size: ...")`; normal inputs do not raise.
The package root `mojo_base64/__init__.mojo` re-exports exactly the public
surface below (plus `MAX_OUTPUT_BYTES`).

### 3.1 Constants

```mojo
comptime MAXLINESIZE: Int = 76
comptime MAXBINSIZE: Int = 57
comptime MAX_OUTPUT_BYTES: Int = 1073741824
```

### 3.2 Base64

```mojo
struct B64EncodeOptions(Copyable, Movable, ImplicitlyCopyable):
    var has_altchars: Bool
    var alt0: UInt8
    var alt1: UInt8
    def __init__(out self)                       # no altchars
    @staticmethod
    def with_altchars(altchars: Span[UInt8, _]) raises -> Self

struct B64DecodeOptions(Copyable, Movable, ImplicitlyCopyable):
    var validate: Bool
    var has_altchars: Bool
    var alt0: UInt8
    var alt1: UInt8
    def __init__(out self)                       # validate=False, no altchars
    @staticmethod
    def with_altchars(altchars: Span[UInt8, _]) raises -> Self
    @staticmethod
    def with_validate(validate: Bool) -> Self

def b64encode(data: Span[UInt8, _],
              options: B64EncodeOptions = B64EncodeOptions()) raises -> List[UInt8]
def b64decode(data: Span[UInt8, _],
              options: B64DecodeOptions = B64DecodeOptions()) raises -> List[UInt8]

def standard_b64encode(data: Span[UInt8, _]) raises -> List[UInt8]
def standard_b64decode(data: Span[UInt8, _], validate: Bool = False) raises -> List[UInt8]
def urlsafe_b64encode(data: Span[UInt8, _]) raises -> List[UInt8]
def urlsafe_b64decode(data: Span[UInt8, _], validate: Bool = False) raises -> List[UInt8]
# Note: CPython's standard_b64decode(s) / urlsafe_b64decode(s) wrappers do not
# accept `validate`; the optional parameter is a documented Mojo API extension
# whose default (False) matches CPython behavior.
```

`B64*Options.with_altchars` validates `len(altchars) == 2` and raises
`Error("value: altchars must have length 2")`; CPython's `AssertionError` is
intentionally replaced by a controlled error. `with_validate` returns a default
options value with `validate` set (users can also set the `validate` field on a
constructed options value, as the private compatibility CLI does).

### 3.3 Base32 and Base32hex

```mojo
struct B32DecodeOptions(Copyable, Movable, ImplicitlyCopyable):
    var casefold: Bool
    var has_map01: Bool
    var map01: UInt8
    var map01_length: Int
    def __init__(out self)                       # casefold=False, no map01
    @staticmethod
    def with_map01(map01: Span[UInt8, _]) -> Self  # records length; does not raise
    @staticmethod
    def with_casefold(casefold: Bool) -> Self

def b32encode(data: Span[UInt8, _]) raises -> List[UInt8]
def b32decode(data: Span[UInt8, _],
              options: B32DecodeOptions = B32DecodeOptions()) raises -> List[UInt8]
def b32hexencode(data: Span[UInt8, _]) raises -> List[UInt8]
def b32hexdecode(data: Span[UInt8, _], casefold: Bool = False) raises -> List[UInt8]
```

Implementation note (refined during Stage 2, verified Stage 3):
`B32DecodeOptions.with_map01` records the supplied `map01_length` and the
first byte but **does not raise** at construction. `b32decode` checks input
length `% 8 == 0` first, then rejects `map01_length != 1` with
`Error("value: map01 must have length 1")`. It applies map01 translation and
case folding before counting trailing `=` (matching CPython's
translate→casefold→rstrip order), which matters for arbitrary `map01` bytes
such as `map01=b"="`; this was fixed and regression-tested in Stage 3.
`b32hexdecode` never applies `map01`.

### 3.4 Base16

```mojo
def b16encode(data: Span[UInt8, _]) raises -> List[UInt8]
def b16decode(data: Span[UInt8, _], casefold: Bool = False) raises -> List[UInt8]
```

### 3.5 Base85 and Ascii85

```mojo
def b85encode(data: Span[UInt8, _], pad: Bool = False) raises -> List[UInt8]
def b85decode(data: Span[UInt8, _]) raises -> List[UInt8]

struct A85EncodeOptions(Copyable, Movable, ImplicitlyCopyable):
    var foldspaces: Bool
    var wrapcol: Int
    var pad: Bool
    var adobe: Bool
    def __init__(out self)                       # False, 0, False, False
    @staticmethod
    def with_pad(pad: Bool) -> Self
    @staticmethod
    def with_adobe(adobe: Bool) -> Self
    @staticmethod
    def with_foldspaces(foldspaces: Bool) -> Self

struct A85DecodeOptions(Copyable, Movable, ImplicitlyCopyable):
    var foldspaces: Bool
    var adobe: Bool
    var ignore_mask: StaticTuple[UInt64, 4]      # 256-bit ignore set
    def __init__(out self)                       # default ignore set: space, \t, \n, \r, \v (not \f)
    @staticmethod
    def with_adobe(adobe: Bool) -> Self
    @staticmethod
    def with_foldspaces(foldspaces: Bool) -> Self
    @staticmethod
    def from_ignorechars(chars: Span[UInt8, _]) -> Self
    def ignores(self, byte: UInt8) -> Bool

def a85encode(data: Span[UInt8, _],
              options: A85EncodeOptions = A85EncodeOptions()) raises -> List[UInt8]
def a85decode(data: Span[UInt8, _],
              options: A85DecodeOptions = A85DecodeOptions()) raises -> List[UInt8]
```

Implementation note (refined during Stage 2): `A85DecodeOptions` does **not**
own a `List[UInt8]`; it stores a 256-bit ignore mask as
`StaticTuple[UInt64, 4]`. This avoids a Mojo 1.2 ownership/copy-init issue found
in probes, is trivially copyable (`ImplicitlyCopyable`), and still represents
empty vs default vs arbitrary `ignorechars` distinctly. The default mask is
`b" \t\n\r\v"` (space, tab, newline, CR, vertical tab) and excludes form feed
`\f`. Negative non-zero `wrapcol` is accepted and clamped like CPython
(`max(2 if adobe else 1, wrapcol)` when `wrapcol != 0`); no range error is
raised. The `with_*` static builders set a single flag on a default options
value; callers needing combinations set fields directly.

### 3.6 Multiline helpers

```mojo
def encodebytes(data: Span[UInt8, _]) raises -> List[UInt8]
def decodebytes(data: Span[UInt8, _]) raises -> List[UInt8]
```

`encodebytes` chunks at `MAXBINSIZE=57` bytes and emits `MAXLINESIZE=76`-column
Base64 lines with a trailing `\n` per chunk (empty input gives empty output).
`decodebytes` uses permissive Base64 decode semantics. CPython's legacy
memoryview dimension/format checks are not applicable to a `Span[UInt8, _]`.

## 4. Error contract

All fallible public functions use Mojo `Error` with deterministic category
prefixes:

| Prefix | Meaning | Implemented examples |
|---|---|---|
| `alphabet:` | Byte outside the active alphabet (with position/hunk when useful) | `non-base16 digit found`; `non-base32 digit found`; `only base64 data is allowed`; `bad base85 character at position N`; `non-ascii85 digit found`; `z inside Ascii85 5-tuple`; `y inside Ascii85 5-tuple` |
| `padding:` | Incorrect, leading, discontinuous, or excess padding | `incorrect padding`; `leading padding not allowed`; `discontinuous padding not allowed`; `excess data after padding`; `ascii85 stream must end with ~>` |
| `length:` | Structural input length violation distinct from padding | `odd-length string`; `invalid base64-encoded string: number of data characters cannot be 1 more than a multiple of 4` |
| `overflow:` | Numeric overflow in Base85/Ascii85 group decode | `base85 overflow in hunk starting at byte N`; `ascii85 overflow` |
| `value:` | Invalid option/argument values | `altchars must have length 2`; `map01 must have length 1` |
| `size:` | Output-size arithmetic overflow or 1 GiB allocation guard | `encoded output exceeds 1073741824 bytes`; `negative output size`; `invalid size division` |

Internal defensive helpers in `common.mojo` also use `buffer:` for invalid
contiguous byte ranges (`require_range`, covered by `test_safety.mojo`); public
codec calls do not reach that path with validated loop bounds. Messages retain
CPython diagnostic facts where CPython provides them, but exact Python exception
class/message parity is not claimed. See `COMPATIBILITY_MATRIX.md` §5.

## 5. Allocation and size policy

- Every allocating API computes output length with checked arithmetic
  (`checked_output_mul`, `checked_output_add`, `ceil_div`) before allocating.
- Actual output capacity bounds by family:
  - Base16 encode: `2 * n`; decode: `n // 2` after length validation (single-pass
    arithmetic decode for even lengths; validation-before-length for odd).
  - Base32 encode: `8 * ceil_div(n, 5)`; decode: `5 * (n // 8)`.
  - Base64 encode: `4 * ceil_div(n, 3)`; decode: `3 * ceil_div(n, 4)`
    (the clean-quad and permissive fast paths use the same capacity bound as
    the scalar path).
  - Base85 encode: `5 * (n // 4) + (remainder + 1 if remainder else 0)`, or
    `5 * ceil_div(n, 4)` when `pad=True`; decode: `4 * ceil_div(n, 5)`.
  - Ascii85 encode: raw `5 * ceil_div(n, 4)`; with `adobe` adds 4 bytes; with
    `wrapcol != 0` uses conservative `2 * encoded_max + 8`; decode upper bound
    `4 * n + 4`; encodebytes `4 * ceil_div(n, 3) + ceil_div(n, 57)`.
- If arithmetic would exceed `MAX_OUTPUT_BYTES` (1 GiB), raise
  `Error("size: ...")` before allocation. This is an intentional Mojo DoS guard;
  CPython has no such fixed limit.
- Private append helpers do not apply the 1 GiB guard (they append to local
  temporary lists); public allocating APIs enforce it. No public function
  accepts a caller-owned output span/list in v0.1.0.

## 6. Compatibility policy

- **Supported behavior is byte-exact** for successful encode/decode outputs
  against CPython 3.12.3, including padding and non-obvious strict/permissive
  Base64 cases verified live.
- **Input types are typed:** `Span[UInt8, _]` only. Non-ASCII bytes are data,
  not text; the CPython `str`-only `ValueError` for non-ASCII text is not
  applicable to the byte API.
- **Errors are controlled:** rejection behavior and category mapping are
  tested; Python exception classes/messages are intentionally different.
- **Deviations are explicit:** file-object APIs, `main`, public `*_into`,
  streaming, SIMD, and the 1 GiB guard are documented in
  `COMPATIBILITY_MATRIX.md`.
- **No silent simplification:** Base64 strict/permissive padding quirks,
  Base32 padding/`map01` order, and Ascii85/Base85 special sequences are
  covered by the Stage 3 differential campaign and sign-off (see
  `DIFFERENTIAL_TEST_REPORT.md` and `COMPATIBILITY_SIGNOFF.md`). Stage 5
  scalar fast paths preserve these behaviors, fall back to the original scalar
  state machines on unusual inputs, and were revalidated by the full test suite
  and 200-workload exact benchmark gate (`PERFORMANCE_REPORT.md`).
