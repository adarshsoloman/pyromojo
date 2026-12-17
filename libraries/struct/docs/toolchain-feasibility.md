# Toolchain feasibility and probe evidence

## 1. Pinned environment

| Item | Verified value / path |
|---|---|
| Mojo | `Mojo 1.2.0 (2016d0cd)` |
| Mojo binary | `.pixi/envs/default/bin/mojo` (run as `MODULAR_HOME="$PWD/.pixi/envs/default/share/max" ./.pixi/envs/default/bin/mojo run <probe>.mojo`) |
| System `mojo` | 1.0.0 on `PATH`; **not used** |
| CPython reference | `/usr/bin/python3.12` — `Python 3.12.3 (main, Dec 15 2026, 18:28:39) [GCC 13.3.0]` |
| OS / kernel | Linux `sunny-IdeaPad-Gaming-3-15ARH7 7.0.0-28-generic #28~24.04.1-Ubuntu SMP PREEMPT_DYNAMIC Wed Jul 1 15:50:57 UTC 2 x86_64` |
| CPU | AMD Ryzen 7 6800H with Radeon Graphics; 16 logical CPUs (`nproc`) |
| RAM | `MemTotal: 15528948 kB` (~14.8 GiB) |
| Endianness | little-endian x86-64 |
| Pixi CLI | `which pixi` found nothing (rechecked in Phases 4–6); no Pixi solve/install/lock validation performed. `.pixi/envs/default` pre-existed in the checkout and was used directly. |
| Probe location | `/tmp/mojo_probe*.mojo` (temporary, not committed) |

Python reference probes were executed with `/usr/bin/python3.12` and outputs
were inspected locally. Mojo probes were compiled and executed with the pinned
binary; outputs below are actual observed results.

## 2. Probe inventory

| Probe | Purpose | Result |
|---|---|---|
| `/tmp/mojo_probe1.mojo` … `probe5.mojo` (earlier Phase 1 probes) | Scalar types, sizes, `Endian`, `to_endian`/`from_endian`, float bit conversions, `List`/`Span`, `String.as_bytes`, `Dict` context | Verified core primitives; later re-verified compactly. |
| `/tmp/mojo_probe_final.mojo` | `Span`, mutable span writes, slicing, `from_bytes` on `Array`, `to_endian`/`from_endian`, `bitcast` round trip, `String.as_bytes`, `List.resize`, scalar sizes | Passed (output below); `from_bytes` with `Span` rejected in follow-up. |
| `/tmp/mojo_probe_own2.mojo` | Runtime casts, `align_of`, `size_of`, Float16/Float32 bit patterns | Passed (output below). |
| `/tmp/mojo_probe_bs.mojo` | `std.bit.byte_swap` on UInt32/UInt16/UInt8 | Passed (output below). |
| `/tmp/mojo_probe_oob.mojo` | Out-of-bounds `List` indexing | Process abort/crash, exit code 1; not catchable. |
| `/tmp/mojo_probe_own3.mojo` / `own4.mojo` | `List.copy`, `a^` transfer, constructor with `List` field | `copy()` independent; `var d = c^` transfers; `Holder(a^)` produced borrow warning with copy-style constructor. |
| `/tmp/mojo_probe_span_struct.mojo` / `span2.mojo` | Struct field holding `Span[UInt8, _]` | Failed to compile (`Span[UInt8, _] is not concrete`); `Origin` import from `std.memory` failed. |
| `/tmp/mojo_probe_listvar.mojo` | Constructor `var` parameter alternative | Parser rejected `Holder(var=a^)`; existing repository pattern uses `def __init__(out self, var data: List[UInt8])`. |
| Python probes (`/tmp/probe_python_struct*.py/.out` and inline probes) | CPython 3.12.3 `struct` behavior | Recorded in `reference-audit.md`; key outputs below. |

## 3. Key Mojo probe sources and outputs

### 3.1 Buffer, span, endian, bitcast, and sizes

Probe source (final version after removing `from_bytes` on `Span`):

```mojo
from std.sys.info import size_of, Endian
from std.memory import bitcast

def main() raises:
    var l = List[UInt8](capacity=8)
    l.append(0x11)
    l.append(0x22)
    l.append(0x33)
    l.append(0x44)
    var s: Span[UInt8, _] = Span(l)
    print("span len:", len(s), "bytes:", s[0], s[3])
    var ms: Span[mut=True, UInt8, _] = Span[mut=True](l)
    ms[1] = 0xAA
    print("after mut span write:", l[1])
    var sliced = l[1:3]
    print("slice len:", len(sliced), "first:", sliced[0])

    var arr: Array[UInt8, 4] = [0x44, 0x33, 0x22, 0x11]
    var u_le = UInt32.from_bytes[endian=Endian.little](arr)
    var u_be = UInt32.from_bytes[endian=Endian.big](arr)
    print("from Array LE:", u_le, "BE:", u_be)

    var x: UInt32 = 0x11223344
    var xb = x.to_endian[Endian.big]()
    print("to_endian big:", xb)
    print("from_endian back:", UInt32.from_endian[Endian.big](xb))

    var d: Float64 = 1.5
    var bits = d.to_bits()
    var d2 = bitcast[DType.float64, 1](bits)
    print("float64 roundtrip:", d2)

    var st = String("hi")
    var sb = st.as_bytes()
    print("string bytes len:", len(sb), sb[0])

    var buf = List[UInt8](capacity=16)
    buf.resize(4, 0)
    print("resize len:", len(buf))

    print("sizes:", size_of[UInt8](), size_of[UInt16](), size_of[UInt32](), size_of[UInt64](), size_of[Float16](), size_of[Float32](), size_of[Float64]())
```

Output:

```text
span len: 4 bytes: 17 68
after mut span write: 170
slice len: 2 first: 170
from Array LE: 287454020 BE: 1144201745
to_endian big: 1144201745
from_endian back: 287454020
float64 roundtrip: 1.5
string bytes len: 2 104
resize len: 4
sizes: 1 2 4 8 2 4 8
```

Restrictions verified during earlier versions of this probe:

- `UInt32.from_bytes(endian=Endian.little)(arr)` was rejected (compile-time
  `endian` parameter must be passed in `[...]`, and `bytes` positional
  argument was missing).
- `UInt32.from_bytes[endian=Endian.little](sp)` where `sp: Span[UInt8, _]`
  failed with:

```text
error: invalid call to 'from_bytes': value passed to 'bytes' cannot be converted from
'Span[UInt8, origin_of(arr)]' to 'Array[UInt8, bytes.length]', it depends on an
unresolved parameter 'bytes.length'
```

- `x.to_endian[Endian.big]()` returns the value with byte-order conversion;
  `UInt32.from_endian[Endian.big](xb)` reverses it.

### 3.2 Runtime casts, alignment, Float16/Float32

Probe source:

```mojo
from std.sys import size_of, align_of
from std.sys.info import Endian

def main():
    print("cast UInt8(300):", UInt8(300))
    print("cast Int8(200):", Int8(200))
    print("cast UInt64(Int64(-1)):", UInt64(Int64(-1)))
    print("cast Int64(Int8(-1)):", Int64(Int8(-1)))
    print("align_of U8/U16/U32/U64/F16/F32/F64:", align_of[UInt8](), align_of[UInt16](), align_of[UInt32](), align_of[UInt64](), align_of[Float16](), align_of[Float32](), align_of[Float64]())
    print("size_of Int/Int64/UInt64:", size_of[Int](), size_of[Int64](), size_of[UInt64]())
    print("Float16(65519) bits:", Float16(65519.0).to_bits())
    print("Float16(65520) bits:", Float16(65520.0).to_bits())
    print("Float16(-0.0) bits:", Float16(-0.0).to_bits())
    print("Float32(max) bits:", Float32(3.4028235e38).to_bits())
    print("Float32(3.5e38) bits:", Float32(3.5e38).to_bits())
    print("Float16(from_bits=0x7e00):", Float16(from_bits=UInt16(0x7e00)))
```

Output:

```text
cast UInt8(300): 44
cast Int8(200): -56
cast UInt64(Int64(-1)): 18446744073709551615
cast Int64(Int8(-1)): -1
align_of U8/U16/U32/U64/F16/F32/F64: 1 2 4 8 2 4 8
size_of Int/Int64/UInt64: 8 8 8
Float16(65519) bits: 31743
Float16(65520) bits: 31744
Float16(-0.0) bits: 32768
Float32(max) bits: 2139095039
Float32(3.5e38) bits: 2139334598
Float16(from_bits=0x7e00): nan
```

Implications:

- Runtime narrowing casts wrap/truncate; range validation is mandatory.
- `align_of` is available from `std.sys` (not `std.sys.info`; importing from
  `std.sys.info` failed in the probe).
- `Float16(65520.0)` produces +inf bits (31744), whereas CPython raises
  `OverflowError`; compatibility packing needs explicit overflow detection.
- `Float32(3.5e38)` produced NaN bits `2139334598` (`0x7f83a7c6`), while
  `Float32(1e40)` produced infinity bits `2139095040` (`0x7f800000`). Overflow
  conversion is not uniformly saturating to infinity and is not CPython's
  `OverflowError`; explicit validation and differential tests are required.
- `Float16(65519.0)` yields bits 31743 (0x7bff, max finite half), matching
  CPython's accepted boundary.

### 3.3 `byte_swap`

```mojo
from std.bit import byte_swap

def main():
    var x: UInt32 = 0x11223344
    print("byte_swap u32:", byte_swap(x))
    var y: UInt16 = 0x1234
    print("byte_swap u16:", byte_swap(y))
    var z: UInt8 = 0x12
    print("byte_swap u8:", byte_swap(z))
```

Output:

```text
byte_swap u32: 1144201745
byte_swap u16: 13330
byte_swap u8: 18
```

`byte_swap` works as a runtime call on scalar integer values. An earlier probe
attempting explicit `byte_swap[DType.uint16, 1](v)` parameter syntax failed
(`unexpected parameter`); use scalar `to_endian`/`from_endian` or runtime
`byte_swap`.

### 3.4 Out-of-bounds indexing aborts the process

Probe:

```mojo
def main():
    var l = List[UInt8](capacity=2)
    l.append(1)
    l.append(2)
    var i: Int = 5
    print("before")
    print(l[i])
    print("after")
```

Output (compiled/run with pinned Mojo):

```text
before
At: /tmp/mojo_probe_oob.mojo:7:12: Assert Error: index 5 is out of bounds, valid range is 0 to 1
...
./.pixi/envs/default/bin/mojo: error: execution crashed
EXIT_CODE=1
```

This confirms bounds checks must be explicit in library code; catching Mojo
index errors is not a viable safety strategy.

### 3.5 List copy, move, and constructors

Probe (`own4.mojo`):

```mojo
struct Holder:
    var data: List[UInt8]
    def __init__(out self, data: List[UInt8]):
        self.data = data.copy()

def main():
    var a = List[UInt8](capacity=4)
    a.append(1)
    a.append(2)
    var b = a.copy()
    b.append(3)
    print("copy indep:", len(a), len(b), a[0], b[2])
    var h = Holder(a^)
    print("holder len:", len(h.data), "b len:", len(b))
    var c = List[UInt8](capacity=2)
    c.append(5)
    var d = c^
    print("moved d:", len(d))
```

Output:

```text
warning: this value is borrowed here, so the transfer has no effect and can be removed
    var h = Holder(a^)
                    ^
copy indep: 2 3 1 3
holder len: 2 b len: 3
moved d: 1
```

Existing repository ownership pattern (`libraries/msgpack/mojo/mojo_msgpack/integer.mojo`):

```mojo
def __init__(out self, var data: List[UInt8]):
    self.data = data^
    self.pos = 0
```

That pattern is used by existing compiled Mojo code in this repository. Phase 2
should follow it for owning constructors and add move/copy semantics explicitly
where needed.

### 3.6 Borrowed span as struct field fails

Probe (`mojo_probe_span_struct.mojo`):

```mojo
struct Reader:
    var buf: Span[UInt8, _]
    var pos: Int
```

Compiler error:

```text
error: 'Span[UInt8, _]' is not concrete, use '[]' to bind missing parameters
    var buf: Span[UInt8, _]
```

Importing `Origin` from `std.memory` failed (`package 'memory' does not contain
'Origin'`). Storing borrowed spans in structs was therefore not verified;
stateless functions taking `Span[UInt8, _]` and an owning `BinaryReader` are
the safe design.

### 3.7 Mojo 1.2.0 syntax observations

- `fn main() raises:` -> `error: 'fn' has been removed; use 'def' instead`.
- `x: UInt32 = ...` -> `error: implicit declaration of 'x' is not allowed; add
  'var'`.
- Constructors require `out self` for initialization
  (`error: __init__ method must return Self type with 'out' argument`).
- A parameter declaration using `owned data: List[UInt8]` failed to parse
  (`expected ')' in argument list`); use the repository's `var data` pattern.

### 3.8 Follow-up Float32 overflow probe

```mojo
def main():
    var v = Float32(3.5e38)
    print("f32 value:", v)
    print("f32 bits:", v.to_bits(), "hex", hex(v.to_bits()))
    var inf = Float32(1e40)
    print("inf bits:", inf.to_bits(), "hex", hex(inf.to_bits()))
```

Output:

```text
f32 value: nan
f32 bits: 2139334598 hex 0x7f83a7c6
inf bits: 2139095040 hex 0x7f800000
```

## 4. CPython reference probe evidence summary

Full details are in [`reference-audit.md`](reference-audit.md). Key verified
facts:

- Host C sizes: `long = 8` on native x86-64, standard `l = 4`.
- Format chars: `x c b B ? h H i I l L q Q n N e f d s p P`; `n`/`N`/`P` are
  native-only and rejected in standard modes (`>n` -> `bad char in struct
  format`).
- Native alignment examples: `@llh` 18, `@llh0l` 24, `@llh0i` 20, `@llh0x` 18,
  `@llh0s` 18, `@bh` 4, `@bi` 8, `@bq` 16, `@hl` 16; no trailing pad.
- Integer range errors do not wrap; half overflow at 65520 raises
  `OverflowError`; `Float16` boundary 65519 yields `0x7bff`.
- `s` truncates/zero-pads; `p` has length byte clamp and `pack("p", b"ab") ==
  b"\x00"`; `unpack("0p", b"")` raises `SystemError`; `0s` behavior;
  `iter_unpack` size-0 and non-multiple errors; `unpack` exact size;
  `unpack_from` extra bytes allowed; negative offsets follow a narrow CPython
  release rule.
- `Struct` identity equality is `False` for distinct instances; module cache
  `MAXCACHE = 100` and `_clearcache()`.

## 5. Verified versus unverified capability summary

### Verified (compiler + execution)

- Mojo 1.2.0 pinned toolchain runs and compiles; Python 3.12.3 pinned oracle.
- Scalar types and sizes/alignments; `Endian`; `to_endian`/`from_endian`;
  `byte_swap`; integer `to_bits`/`from_bits`/`bitcast`; `List[UInt8]`/`Span`
  reads/writes/slices/resizes/copies/moves; `String.as_bytes`.
- OOB indexing aborts the process; runtime narrowing casts wrap; Float16
  overflow silently becomes infinity; Float32 overflow produced NaN bits for
  `3.5e38` and infinity bits for `1e40`; Span struct-field storage fails;
  `from_bytes` limited to integral fixed-size arrays.

### Unverified at end of Phase 1 (Phase 2 status in §7)

- Exact Float16/Float32 rounding (ties, subnormals, overflow threshold) vs
  CPython binary16/32 conversion. *Phase 2 targeted probes established
  conversion parity on the tested values and a NaN payload caveat; Phase 3
  added 45 golden float cases and 1,000 seeded randomized float cases with no
  mismatches; Phase 4 reviewed the conversion and overflow gates without
  finding new defects.*
- NaN payload behavior through Mojo float bit conversions and narrowing.
  *Phase 2 binary16 decode sweep confirmed non-NaN parity and documented NaN
  payload differences (see §7).*
- Borrowed-span struct storage with origin/lifetime parameters in Mojo 1.2.0.
- Cross-target native ABI sizes (`long`, `ssize_t`, pointer) beyond this host.
- Memory allocation failure behavior and reliable peak-memory measurement.
- Compile-time format string parsing and performance characteristics.
- Generic dictionary ownership limits if a format cache is ever considered
  (not required by the proposed API).

## 6. Feasibility verdict

A native Mojo 1.2.0 implementation of the proposed v0.1.0 scope is **feasible**
and was implemented in Phase 2 (see §7 for implementation verification):

- Scalar integer/float byte encoding can be built from verified bit/endian
  primitives with explicit bounds and range checks.
- Format parsing, layout calculation, `StructValue`, and buffer APIs are all
  expressible using verified stdlib types and existing repo patterns.
- Native alignment and pointer-sized formats are intentionally deferred; no
  unverified ABI assumption is required for the v0.1.0 standard modes.
- The main correctness gate is floating-point parity (especially `e`).
  Phase 2 completed targeted conversion/decode probes and included `e` with
  documented NaN-payload boundaries; Phase 3 completed differential validation
  with golden and seeded randomized float cases and no mismatches outside the
  documented NaN payload caveat.

## 7. Phase 2 implementation verification

The Phase 2 implementation was compiled and exercised with the pinned
Mojo 1.2.0 binary (`.pixi/envs/default/bin/mojo`, `MODULAR_HOME` set to the
`share/max` directory). The exact reference interpreter remains
`/usr/bin/python3.12` (3.12.3). Pixi CLI remained unavailable; the library
manifest `libraries/struct/pixi.toml` was added, but no `pixi.lock` was generated
or validated.

- **Native tests:** built and run directly from
  `libraries/struct/tests/mojo/` with `-I libraries/struct/mojo -I
  libraries/struct/tests/mojo`: `test_codec` (5), `test_io` (5), `test_value`
  (3), and `test_format` (14) — 27 tests passed, 0 failed.
- **README example:** the quick example in `libraries/struct/README.md` was
extracted, compiled with `-I libraries/struct/mojo`, and executed successfully.
- **Environment check:** `libraries/struct/tests/python_compat/test_environment.py`
  ran under the repository Python test environment (2 tests passed) and
  verified the `/usr/bin/python3.12` 3.12.3 oracle and Phase 2 file layout.
- **Targeted float conversion probe:** 426 representative Float64 values
  (explicit boundaries, specials, random bit patterns, near-threshold deltas)
  were converted with `float64_to_f16_bits` and `float64_to_f32_bits` and
  compared against CPython 3.12.3 `struct.pack(">e")` / `struct.pack(">f")`:
  **0 mismatches**, including matching finite-overflow error behavior.
- **Targeted binary16 decode probe:** all 65,536 `UInt16` patterns widened via
  `f16_bits_to_float64` were compared with CPython `struct.unpack(">e")`
  widened to double: **0 non-NaN mismatches**; 2,044 NaN patterns differed only
  in payload bits (CPython canonicalizes to `0x7ff8000000000000`, Mojo preserves
  payload bits). NaN payload preservation is not claimed.

Implementation-time toolchain observations (also recorded in
`IMPLEMENTATION_NOTES.md` §8):

- Compiling a standalone main file that defines explicit
  `__copyinit__`/`__moveinit__` methods with `out self` produced
  `'None' has no attributes` at `self` field assignments; importing the same
  definitions through a package module compiles and runs correctly (existing
  repository lifecycle types show the same standalone behavior).
- Integer/float `to_bits()` results are `Scalar[...]` values and require
  explicit `UInt16`/`UInt32`/`UInt64` conversion before integer bit operations.
- `len(String)` is rejected as ambiguous UTF-8 length; format parsing uses
  `format.as_bytes()` and byte length.
- A struct field cannot hold `Span[UInt8, _]` directly (`not concrete`);
  mutable span arguments must be bound to a local before being passed to a
  mutable-parameter helper.
- `List` values are not implicitly copyable; `.copy()` and `^` moves are
  needed explicitly in tests and constructors.

These were Phase 2 targeted probes and native tests; Phase 3 later completed
the full differential campaign (213 golden cases including Phase 4 additions,
4,000 seeded randomized cases, 36 pytest tests) and Phase 4 reviewed the
implementation and harness. Phase 5 validated all 137 benchmark workloads
against CPython 3.12.3 before timing, and Phase 6 re-ran the release checks
with the same pinned Mojo 1.2.0 and CPython 3.12.3 toolchain; Pixi CLI remained
unavailable. See [`PHASE3_REPORT.md`](PHASE3_REPORT.md),
[`PHASE4_REVIEW.md`](PHASE4_REVIEW.md), and [`../RELEASE_CHECKLIST.md`](../RELEASE_CHECKLIST.md).
