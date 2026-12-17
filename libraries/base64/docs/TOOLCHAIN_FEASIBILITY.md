# Toolchain feasibility — Mojo 1.2.0 live probes

This document records the live Stage 1 verification performed on 2026-12-18
using the pinned repository toolchain. Probe sources were temporary files under
`/tmp/pyromojo_base64_probes/`; they are not committed and contain no
production library code.

Environment labels:
- **Verified (live)** = executed during Stage 1 with exact outputs recorded here.
- **Repo-recorded** = previously observed in PyroMojo and recorded in-repo; not
  re-executed in Stage 1 unless stated.
- **Unverified** = not yet tested; listed as Stage 2 risk.

## 1. Verified pinned environment

| Item | Verified value |
|---|---|
| Mojo binary | `.pixi/envs/default/bin/mojo` |
| Mojo version | **`Mojo 1.2.0 (2016d0cd)`** |
| Environment | `MODULAR_HOME="$PWD/.pixi/envs/default/share/max"` |
| System `mojo` on `PATH` | `/usr/local/bin/mojo` = `Mojo 1.0.0 (ed45d567)` — **not used** |
| CPython oracle | `/usr/bin/python3.12` = **Python 3.12.3** |
| Test driver Python | `.venv/bin/python` = Python 3.13.14; pytest 9.2.0 |
| Ruff | `.venv/bin/ruff` = ruff 0.17.4 |
| Pixi CLI | `pixi: not found`; no solve/install/lock claims |
| OS / arch | Ubuntu 24.04.5 LTS, Linux 7.0.0-28-generic x86-64 |
| CPU / RAM | AMD Ryzen 7 6800H, 16 logical CPUs; ~14 GiB RAM |
| Repo state | `main` at `1af99d2`, only pre-existing `M TIMESTAMP.md` |
| `std.base64` | Exists and imports in pinned Mojo 1.2.0 (see §4) |

Common probe invocation:

```bash
MODULAR_HOME='/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo/.pixi/envs/default/share/max' \
  '/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo/.pixi/envs/default/bin/mojo' \
  run /tmp/pyromojo_base64_probes/<probe>.mojo
```

## 2. Core language and buffer probes (verified live)

### 2.1 List, Span, bitwise, String, StaticTuple, Error

Probe `probe_core.mojo`:

```mojo
from std.collections import List
from std.utils import StaticTuple

comptime TABLE: StaticTuple[UInt8, 8] = StaticTuple[UInt8, 8](65, 66, 67, 68, 69, 70, 71, 72)

def main() raises:
    var l = List[UInt8](capacity=4)
    l.append(1)
    l.append(2)
    var s = Span(l)
    var ms = Span[mut=True](l)
    ms[0] = 9
    var v: UInt8 = (s[0] >> 1) & 0xFF
    var st = "AbC"
    var bytes = st.as_bytes()
    print("len", len(l), "v", v, "byte", bytes[0], "table", TABLE[3])
    try:
        raise Error("alphabet: bad")
    except e:
        print("err", String(e))
```

Observed output:

```text
len 2 v 4 byte 65 table 68
err alphabet: bad
```

Verified implications:
- `List[UInt8](capacity=...)`, `append`, `len`, indexing and slicing work.
- `Span(l)` and `Span[mut=True](l)` work; mutation through mutable span is
  visible through read span (`ms[0] = 9`; `s[0] >> 1 == 4`).
- Bitwise shifts/masks on `UInt8` work.
- `String.as_bytes()` is indexable (`"AbC"` first byte 65) and `len` works.
- `comptime StaticTuple` is usable for lookup tables; indexing with `Int` works
  (and live `probe_options.mojo` confirmed `Int(UInt8_index)` as well).

### 2.2 Options structs, default arguments, Optional

Probe `probe_options.mojo`:

```mojo
struct DecodeOptions(Copyable, Movable, ImplicitlyCopyable):
    var validate: Bool
    var has_altchars: Bool
    var alt0: UInt8
    var alt1: UInt8
    def __init__(out self):
        self.validate = False
        self.has_altchars = False
        self.alt0 = 0
        self.alt1 = 0

def probe(data: Span[UInt8, _], options: DecodeOptions = DecodeOptions()) -> Int:
    var n = len(data)
    if options.validate:
        n += 1
    return n
```

Observed output:

```text
table_u8 68 table_int 68
probe_default 4
probe_opts 5
slice_len 2
```

Probe `probe_optional.mojo` observed:

```text
-1
65
```

Verified implications:
- Structs with default constructors work as default function arguments.
- `List.resize(n, fill)` works (`l.resize(4, 0)` in probe).
- `Optional[UInt8]` with `None` default and `.value()` works. This supports
  options structs for optional arguments; the API design still uses explicit
  `has_*` fields + validating constructors for `altchars`/`map01` to preserve
  length-validation semantics.

### 2.3 Narrowing casts (verified live)

Probe `probe_casts.mojo`:

```mojo
def main():
    var a: UInt8 = 300
    var b: Int8 = 200
    var c: UInt64 = UInt64(Int64(-1))
    print("casts", Int(a), Int(b), UInt64(c))
```

Observed output:

```text
casts 44 -56 18446744073709551615
```

Verified: narrowing casts truncate/wrap silently; negative-to-unsigned conversion
wraps. Range/overflow validation must be explicit for Base85/Ascii85 accumulators
and any narrowing from `Int`/`UInt64`.

### 2.4 Out-of-bounds indexing aborts (verified live)

Probe `probe_bounds.mojo` indexed `List[UInt8]` length 2 at index 5:

```text
before
At: /tmp/pyromojo_base64_probes/probe_bounds.mojo:7:12: Assert Error: index 5 is out of bounds, valid range is 0 to 1
...
mojo: error: execution crashed
exit=1
```

Verified: OOB is a process-aborting assertion, not a catchable `Error`. Every
codec loop must bounds-check before indexing.

### 2.5 Span as struct field fails (verified live)

Probe `probe_span_field.mojo` declaring `var data: Span[UInt8, _]` in a struct:

```text
error: 'Span[UInt8, _]' is not concrete, use '[]' to bind missing parameters
exit=1
```

Verified: spans may be function parameters/locals, but cannot be stored in
struct fields as written. Options structs must not store spans; use owned
`List[UInt8]` for `ignorechars` and pass input spans as function parameters.

### 2.6 List copy/move and `std.bit` (verified live)

Probe `probe_extras.mojo` (after correcting call syntax) observed:

```text
simd_byte_width 32
rotate 2166572391
lens 2 3
moved_len 2
```

Verified: `List.copy()` is independent (`lens 2 3`), `^` transfer works,
`simd_byte_width()` is 32 on this host, and
`rotate_bits_right[shift=4](SIMD[DType.uint32, 1](...))` works.

## 3. SIMD probes (verified live)

### 3.1 Basic SIMD

Probe `probe_simd.mojo`:

```mojo
from std.math import iota

def main():
    var v = SIMD[DType.uint8, 16](0)
    print("width", Int(v.length))
    var m = iota[DType.uint8, 16]()
    print("iota", Int(m[0]), Int(m[15]))
    var s = v + m
    print("sum", Int(s[0]), Int(s[15]))
```

Observed output:

```text
width 16
iota 0 15
sum 0 15
```

### 3.2 Shuffle and select

Probe `probe_simd_shuffle.mojo`:

```mojo
from std.utils import IndexList

def make_mask() -> IndexList[8]:
    var res = IndexList[8]()
    for i in range(8):
        res[i] = 7 - i
    return res

def main():
    var v = SIMD[DType.uint8, 8](1, 2, 3, 4, 5, 6, 7, 8)
    var out = v.shuffle[mask=make_mask()]()
    print("shuffled", Int(out[0]), Int(out[7]))
    var m = v.gt(SIMD[DType.uint8, 8](4))
    var sel = m.select(v, SIMD[DType.uint8, 8](0))
    print("selected", Int(sel[0]), Int(sel[7]))
```

Observed output:

```text
shuffled 8 1
selected 0 8
```

Earlier attempt with a runtime `IndexList` variable failed to compile:

```text
error: no matching method in call to 'shuffle'
... candidate: def shuffle[mask: IndexList[...]](self) -> Self
... cannot use a dynamic value in a parameter list
```

Verified implications:
- Elementwise SIMD arithmetic, comparison/select, and compile-time-mask shuffle
  work in Mojo 1.2.0.
- Shuffle masks must be compile-time values (helper returning `IndexList` works
  in parameter position); runtime masks are rejected.
- `simd_byte_width() == 32`; SIMD Base64 encode is feasible in principle, but
  v0.1.0 defers SIMD to avoid unstable/unsafe APIs and prioritize correctness.
- Mojo 1.3 changed `SIMD.shuffle` mask handling (`IndexList` → `Array`); any
  future SIMD code must be version-targeted and re-probed.

## 4. `std.base64` live availability and behavior

Live probe `probe_std_base64.mojo`:

```mojo
from std.collections import List
from std.base64 import b64encode, b64decode, b16encode, b16decode

def main() raises:
    var data = List[UInt8](capacity=1)
    data.append(97)
    var encoded = b64encode(Span(data))
    print("encoded", encoded)
    var decoded = b64decode(encoded)
    print("decoded_len", len(decoded), "byte", decoded[0])
    var text = String("AbC")
    var hex = b16encode(text)
    print("hex", hex)
    var raw = b16decode("414243")
    print("raw_len", len(raw), "first", raw[0])
```

Observed output:

```text
encoded YQ==
decoded_len 1 byte 97
hex 416243
raw_len 3 first 65
```

`probe_std_base64_edges.mojo` observed:

```text
YQ== OK 1
Y Q = = OK 1
YQ ERR ValueError: Input length '2' (ignoring whitespace) must be divisible by 4
Y!Q== ERR ValueError: Input length '5' (ignoring whitespace) must be divisible by 4
YWJj
 OK 3
```

Also verified:
- `b16encode("AbC".as_bytes())` **fails to compile** because the overload takes
  `StringSpan`: `value passed to 'str' cannot be converted from
  'Span[UInt8, ImmStaticOrigin]'`.
- `std.base64` exists at tag `mojo/v1.2.0` (static source verified) and imports
  live.
- `std.base64` behavior differs from CPython: only whitespace ignored on decode
  (other invalid chars rejected), length must be divisible by 4 (no missing
  padding tolerance), and its API is String/StringSlice-oriented. It lacks
  `altchars`, `validate`, URL-safe, Base32/Base32hex, Base85/Ascii85, multiline.
  It is **not** a dependency or source for this port; no source copied.

## 5. Verified versus unverified capability summary

**Verified live in Mojo 1.2.0:**
- `List[UInt8]` capacity/append/resize/copy/move/index/slice.
- `Span[UInt8, _]` and `Span[mut=True, UInt8, _]` parameters/locals.
- Bitwise ops and shifts on signed/unsigned ints; narrowing truncation.
- `comptime StaticTuple` lookup tables with runtime indexing.
- `String.as_bytes()`, `String(...)`, `Error`/`raises`/`try`/`except`.
- Default option structs and default function arguments; `Optional[UInt8]`.
- SIMD byte vectors, `iota`, `gt`/`select`, compile-time `IndexList` shuffle,
  `simd_byte_width=32`, `std.bit.rotate_bits_right`.
- `std.base64` import/behavior.
- OOB indexing abort; const `Span` struct-field failure.

**Repo-recorded (not re-run during Stage 1):**
- `fn` keyword removed; use `def`; `var` required for locals.
- Existing library patterns for `List` constructors, ownership, framed CLI, and
  test harness integration.
- `comptime List` cannot be indexed at runtime (use `StaticTuple`).

**Unverified / Stage 2 risks (status after Stage 2 probes in §7):**
- Full 256-entry `StaticTuple` literal compile time and code size — **resolved**:
  verified working, including runtime `UInt8`/`Int` indexing.
- Exact behavior/performance of `List[UInt8](capacity=...)` with large sizes
  near the 1 GiB guard — arithmetic/size guards tested without huge allocation;
  giant allocation behavior itself is not exercised (documented limitation).
- `List[UInt8]` field in an options struct (`A85DecodeOptions`) — **resolved**
  by design change: 256-bit `StaticTuple[UInt64, 4]` ignore mask instead of an
  owned `List`; scalar/StaticTuple fields copy independently.
- `std.simd`/LLVM intrinsic portability across Mojo 1.2/1.3 if SIMD is later
  added — still unverified/deferred.
- Full performance profile of scalar Mojo vs CPython C `binascii` and pure
  Python Base32/Base85 paths — completed in Stage 5 (see §8 and
  `docs/PERFORMANCE_REPORT.md`).

## 6. Feasibility verdict (Stage 1)

**Feasible with limitations.** The scalar implementation is buildable with
verified primitives. Required disciplines: explicit bounds checks, checked size
arithmetic, explicit range validation before narrowing, no spans stored in
structs, and Stage 2 verification of large lookup-table literals and options
struct ownership. SIMD is feasible but intentionally deferred.

## 7. Stage 2 implementation probes (verified live)

Re-executed on 2026-12-18 with the pinned compiler:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  .pixi/envs/default/bin/mojo --version
# Mojo 1.2.0 (2016d0cd)
```

Probe sources remain temporary files under `/tmp/pyromojo_base64_probes/` and
are not committed.

### 7.1 256-entry StaticTuple, options mask, helper error behavior

`probe_stage2.mojo` declares a full 256-entry `comptime StaticTuple[Int8, 256]`,
indexes it with `UInt8` via `Int(b)`, constructs an
`A85DecodeOptions`-style struct holding `StaticTuple[UInt64, 4]`, copies it,
tests default ignore-mask membership (space true, form feed false), and checks
a helper that appends one byte then raises.

Observed output (`/usr/bin/time` around the full `mojo run`):

```text
lookup 0 -1 42
opts False True True False
err padding: boom len 1
after 2 90
elapsed 0.93 s
```

Verified implications:
- A 256-entry `Int8` `StaticTuple` compiles and runs in under a second on this
  host in this probe (not an isolated compile-time benchmark); runtime indexing
  with `UInt8` (`Int(b)`) and `Int` works with correct `-1` sentinel values.
- `ImplicitlyCopyable` options with scalar + `StaticTuple[UInt64, 4]` fields copy
  with value semantics: mutating `copied.foldspaces` did not alter `opts`, and
  ignore-mask lookups work.
- A raising helper called with a mutable list leaves previously appended bytes
  in the list (`len 1` after failure); the caller can continue using the list.
  Therefore private helpers are not exposed as public `*_into` APIs, and public
  allocating functions discard their local list on error.

### 7.2 Static builder methods and default options

`probe_static_method.mojo` defines a `Copyable, Movable, ImplicitlyCopyable`
options struct with `@staticmethod from_bytes(data: Span[UInt8, _]) raises ->
Self` and uses `Opts()` as a default function argument.

Observed output:

```text
default 0
custom 65
err value: expected length 1
```

Verified: static builders taking `Span[UInt8, _]` and returning `Self` work, can
raise controlled `Error` messages, and default options values work as default
function arguments.

### 7.3 Package import and public export smoke

`probe_import.mojo` imports every public symbol from `mojo_base64`, encodes and
decodes `"foo"` through all families, and prints constants, built with
`-I libraries/base64/mojo`:

```text
b64 Zm9v
b64dec 3
b32 MZXW6===
b32dec 3
b16 666F6F
b16dec 3
b85 W^Zo
b85dec 3
a85 AoDS
a85dec 3
lines Zm9v

linesdec 3
consts 76 57 1073741824
```

Verified: `__init__.mojo` exports the complete approved public surface; all
family codecs compile together without circular imports; `encodebytes` output
has the trailing newline (blank line after `lines Zm9v`); constants are
`76`, `57`, `1073741824`.

### 7.4 Compiler/API details discovered during implementation

- `Span[UInt8, _]` still cannot be a struct field; options structs only store
  scalars and `StaticTuple` masks.
- Avoid explicit `__copyinit__`/`__moveinit__` in a top-level probe for an
  options struct with an owned `List` field; the compiler reported `'None' has
  no attributes`. Using `ImplicitlyCopyable` with scalar/StaticTuple fields
  avoided the issue and is what the library uses.
- `String(from_utf8=Span(bytes))` raises (or is used in a `raises` context) and
  was used successfully to print ASCII outputs in probes and the README
  example.
- `mojo run` requires the include path before the source file:
  `mojo run -I libraries/base64/mojo app.mojo` succeeded; passing
  `app.mojo -I libraries/base64/mojo` failed with `unable to locate module
  'mojo_base64'`.
- The README quick-start example was compiled and run live with the pinned
  compiler; output matched the recorded values (`base64: Zm9v`, `base32:
  MZXW6===`, `base16: 666F6F`, multiline `Zm9v` + newline, ascii85 `<~AoDS~>`).

### 7.5 Remaining limitations

- SIMD paths remain intentionally unverified/deferred in v0.1.0; scalar
  benchmark results are in `docs/PERFORMANCE_REPORT.md`.
- Allocation behavior at/near 1 GiB was not exercised (guard tested via checked
  arithmetic and small inputs); this is an intentional test-safety limitation.
- `pixi` CLI remains unavailable; Pixi manifest/task execution was not
  validated and no lockfile exists.
- Performance comparison against CPython and `std.base64`: CPython comparison
  completed in Stage 5 (`PERFORMANCE_REPORT.md`); `std.base64` was not
  benchmarked.

## 8. Stage 5 experimental findings (verified live)

Stage 5 ran temporary Mojo microbenchmarks (under `/tmp/b64probe/`, not
committed) and full benchmark drivers with the pinned compiler. Relevant newly
verified facts:

- **`StaticTuple` runtime indexing cost matters in tight loops:** in a
  temporary decode-loop probe over 1.4 MiB of valid Base64, a 256-entry
  `StaticTuple[Int8, 256]` lookup loop took ~12.8 ms per operation versus
  ~1.3–1.8 ms for a no-table arithmetic loop on the same data; a 64-entry
  `UInt8` alphabet lookup was much cheaper than the 256-entry `Int8` reverse
  map. This motivated the Stage 5 arithmetic fast paths for Base16 and Base64
  decode and the arithmetic Base64 encoder; the original reverse-table scalar
  paths remain as exact fallbacks. (Microbenchmark values are exploratory,
  not part of the committed benchmark baseline.)
- **`List` pre-sizing/append works as designed:** `List[UInt8](capacity=n)`
  followed by `append` was as fast as or faster than `resize` + index
  assignment for encode loops in the probe; existing capacity + append style
  was retained.
- **Large stdin reads:** `List.extend(Span)` works in Mojo 1.2.0 and is used by
  the benchmark driver in 64 KiB chunks for stdin dataset loading; per-byte
  append loops were avoided for the 121 MB dataset. `RawFileDescriptor`
  `read_bytes`/`write_bytes` with chunked writes works for validation output.
- **Struct/ownership limitation confirmed:** returning a struct containing a
  `List` and conditionally moving its field out (`fast.output^`) failed to
  compile (`field ... destroyed out of the middle of a value`); fast paths were
  therefore expressed as inline loops or `mut List` helpers returning `Bool`,
  not a result struct with partial moves.
- **Performance comparison completed:** full baseline and optimized results,
  process-level peak RSS, and six scalar optimization experiments are in
  `benchmarks/results/` and documented in `docs/PERFORMANCE_REPORT.md` /
  `docs/PERFORMANCE_CHECKLIST.md`. No new Mojo APIs were introduced beyond
  those already verified in Stage 1/2; SIMD primitives remain verified but
  deferred.
