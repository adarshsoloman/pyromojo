# Toolchain feasibility — Mojo 1.2.0 live probes

> **Historical Phase 1 record.** Phase 2 implemented the CSV package and Phase
> 3 completed CPython 3.12.3 differential verification; current results are in
> [`COMPATIBILITY_REPORT.md`](COMPATIBILITY_REPORT.md) and
> [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md).

This document records isolated probes run on 2026-12-19 for the proposed CSV
implementation. Probe sources were temporary files under
`/tmp/pyromojo_csv_probe/` (not committed, removed after recording). They
contained no production CSV code.

Evidence labels:

- **Verified live** — compiled/executed with the pinned toolchain during
  Phase 1; output recorded below.
- **Repo-recorded** — observed in an earlier PyroMojo phase and recorded in
  this repository; not re-executed here unless stated.
- **Unverified** — requires Phase 2 confirmation; listed as a risk.

## 1. Environment verification

| Item | Verified value |
|---|---|
| Mojo binary | `.pixi/envs/default/bin/mojo` |
| Mojo version | **`Mojo 1.2.0 (2016d0cd)`** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| System `mojo` | Not used (may be 1.0.0) |
| CPython oracle | `/usr/bin/python3.12` = **Python 3.12.3** |
| Driver Python | `.venv/bin/python` = Python 3.13.14 |
| Ruff | `.venv/bin/ruff` = ruff 0.17.4 |
| Pixi CLI | `pixi: not found`; no solve/install/lock claims |
| OS / CPU / RAM | Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic`, x86-64; AMD Ryzen 7 6800H, 16 logical CPUs; ~14 GiB RAM |
| Git | `main` at `183432d`; only pre-existing `M TIMESTAMP.md` |

Probe invocation pattern used:

```bash
MODULAR_HOME='/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo/.pixi/envs/default/share/max' \
  '/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo/.pixi/envs/default/bin/mojo' \
  run -I /tmp/pyromojo_csv_probe <probe>.mojo
```

## 2. String and Unicode probes (verified live)

### 2.1 UTF-8 String API

Probe `probe1.mojo`/`probe3.mojo` used `var s = "hé,llo"` and printed:

```text
byte_length: 7 codepoints: 6 graphemes: 6
iterate bytes: 7
  codepoint: h
  codepoint: é
  codepoint: ,
  codepoint: l
  codepoint: l
  codepoint: o
iterate codepoints: 6
List[UInt8] len: 7 sum: 839
rebuilt: hé,llo equal: True
```

Key verified facts:

- `len(s)` is rejected at compile time for `String`/`StringSlice`:
  `len(String/StringSlice) is not supported because Mojo strings are UTF-8
  encoded... Use s.byte_length()`, `s.codepoints()`, or `s.graphemes()`.
- Available APIs verified live: `.byte_length()`, `.bytes()`, `.codepoints()`,
  `.graphemes()`, `s.as_bytes()` (prior base64 probe pattern), `.split(",")`
  (returns `List[String]`), `",".join(parts)`, `+=` string concatenation,
  `String(from_utf8=Span(bytes))`.
- Iterating `s.codepoints()` yields a `Codepoint` value; `Int(cp)` converts to
  its code point integer (probe: `é` → `233`; `h` → `104`; quotes could not be
  compared directly to a string literal in the probe). `String(cp)` constructs
  the one-codepoint string (probe rebuilt `"α,β"` codepoint-by-codepoint and
  `"aé"` via `+=`).
- `String` indexed/sliced only with explicit units: `s[byte=i]`,
  `s[codepoint=i]`, `s[byte=a:b]`, `s[codepoint=a:b]`; direct `s[i]`/`s[a:b]`
  fails compile with a UTF-8 ambiguity diagnostic. Probes printed
  `byte slice: bc`, `codepoint slice: bc`, `byte index: b`, `codepoint index: b`.
- Constructing `String(from_utf8=Span([0xFF]))` raises:
  `Cannot construct a String from invalid UTF-8 data`. Valid UTF-8 slices
  round-trip and compare equal (`rebuilt == s` → `True`).
- `String("")` has `byte_length() == 0` and `len(codepoints()) == 0`.
- `Codepoint` values can be compared as integers; dialect validation should
  count `len(s.codepoints()) == 1` rather than byte length to support
  non-ASCII single-character delimiters/quote/escape characters.

**Design consequence:** public text is `String` (valid UTF-8), not raw bytes;
parser/writer match dialect characters by Unicode code point and preserve
UTF-8 content. Lone surrogates/invalid UTF-8 are unrepresentable (documented
deviation).

### 2.2 String/list/dictionary behavior

Probe `probe4.mojo`/`probe7.mojo` verified:

- `Dialect`-like struct with `String`/`Bool`/`Int` fields derives
  `Copyable, Movable, ImplicitlyCopyable`; copying is value-independent
  (`d.delimiter = ";"`; `d2 = d.copy()` preserved values).
- `List[Field]`, `List[Row]` where `Row` owns `List[String]`, and nested
  `List[List[String]]` all compile and move correctly (`rows.append(r1^)`).
- Struct constructor with `var fields: List[String]` takes ownership via
  `self.fields = fields^` (the `owned` keyword spelling failed to parse;
  `var` parameter matches existing repository `Signal` pattern). Assigning a
  borrowed field needed `.copy()`.
- `List.copy()` produces independent storage.
- `Dict[String, Int]` supports `in`, `[]` set/get, `.keys()`, `len()`; probes
  printed insertion order for string and integer keys in 20-key/10-key cases
  (`k0 ... k19`, `9 8 ... 0`) and after overwrite. **Do not rely on undocumented
  dictionary iteration order**; v0.1.0 defers dictionary APIs, and any future
  ordered mapping should carry explicit key order.
- `Dict` had `m["k0"]` set/get; missing-key behavior was not tested in this
  phase (no dict API in v0.1.0).

### 2.3 Optional and tagged values

Probe `probe7.mojo` verified `Optional[String]` (`None`, truthiness,
`.value()`):

```text
opt false: no
opt true: yes
```

A tagged `Cell`/`Field` struct (`is_null: Bool`, `text: String`) with explicit
constructors works as a future representation for Python `None` vs empty
string; v0.1.0 uses `String` only and defers null/value models.

## 3. Struct, Span, ownership, and iterator probes (verified live)

### 3.1 Span in structs requires an origin parameter

Probe `probe2.mojo` failed compiling:

```mojo
struct InputView:
    var data: Span[UInt8, _]
```

with `'Span[UInt8, _]' is not concrete, use '[]' to bind missing parameters`.
Probe `probe3.mojo` compiled and ran:

```mojo
struct InputView[origin: Origin]:
    var data: Span[UInt8, Self.origin]
    def __init__(out self, data: Span[UInt8, Self.origin]):
        self.data = data
```

and printed `view total: 1241` over raw bytes. A read-only `Span(buf)` and
mutable span `Span[mut=True](buf)` were verified in `probe7.mojo` (`write_span[0]
= 9` was visible through the read span; the alternative `Span(mut=True)(buf)`
spelling failed syntax). The repository's `libraries/levenshtein/mojo/cli.mojo`
uses the same `[origin: Origin]` convention for `RequestReader`.

**Design consequence:** v0.1.0 eager functions take borrowed `String`/rows and
store no spans in public structs. A future streaming reader holding borrowed
bytes can use a generic origin parameter or own its input; this was not
promised in v0.1.0.

### 3.2 Custom iterator protocol works

Probe `probe4.mojo` defined `Counter(Copyable, Movable, ImplicitlyCopyable)`
with `__iter__` and `__next__(mut self) raises -> Int`, raising `StopIteration()`
at exhaustion. `for v in counter:` printed `0 1 2` and total `3`. This confirms
a streaming `CsvReader`/`CsvWriter` can be implemented later if approved; it is
not included in the v0.1.0 API to avoid lifetime/ownership API breadth.

### 3.3 Error propagation

Probe `probe1.mojo` verified controlled errors:

```mojo
try:
    fail_if(True)
except e:
    print("caught:", e)
```

printed `caught: boom: controlled`. Functions marked `raises` propagate errors
to callers; no Python exception classes are needed. Error values print as their
message string, supporting deterministic category prefixes. Probe `probe4`
verified `String` equality and `List` copy; `probe1` verified `for i in
range(3)` and `while` loops.

## 4. Integer and safety probes (verified live)

Probe `probe5.mojo` (runtime values to avoid constant folding) printed:

```text
Int.MAX + 1 => -9223372036854775808
UInt8(300) => 44
```

- Mojo 1.2.0 integer overflow **wraps silently** at runtime (no exception);
  narrowing conversion `UInt8(300)` **truncates silently** to 44.
- Therefore size arithmetic, output budget accumulation, field limits,
  codepoint-to-byte narrowing, and any conversion before indexing must be
  explicitly range-checked with `if` guards / checked helper functions.
- Mojo `Int` is 64-bit on this host; the native parser uses `Int` counts and
  checks limits before use, never relying on overflow behavior.
- Repository-recorded from base64/struct phases: Mojo out-of-bounds indexing
  aborts the process with an assertion (not catchable as `Error`); every
  indexed access must be bounds-validated first. Iterating with `for cp in
  text.codepoints()`/`for b in bytes` avoids raw input indexing for parser
  loops, and any list indexing in helpers needs explicit bounds checks.

## 5. Module-global state probe (verified live)

Probe `probe8.mojo`:

```mojo
var GLOBAL_COUNT: Int = 0
```

failed to compile:

```text
error: global variables are not supported; move this into a function body or
use 'comptime' to declare a constant
```

**Design consequence:** CPython's process-global dialect registry and mutable
`field_size_limit()` cannot be transcribed literally. The proposed native API
uses immutable built-in dialect factories plus `get_dialect`/`list_dialects`
for built-ins, and per-call `ReaderOptions.field_size_limit`. Custom dialect
registration is deferred (a caller-owned registry value type can be added
later). `comptime` constants (quote values, the 1 GiB limit) are supported.

## 6. Container/capacity probes (verified live/previous)

- `List[UInt8](capacity=n)`, `append`, `len`, indexing, `List.copy()`, and
  `capacity()` (requires call parentheses) were verified in probes and prior
  base64 work. `List[String]`, `List[List[String]]`, nested structs, and moves
  with `^` were verified live in `probe1`/`probe4`/`probe7`.
- `StaticTuple` compile-time tables and bitwise operations were verified in
  the base64 Stage 1/2 probes (`libraries/base64/docs/TOOLCHAIN_FEASIBILITY.md`);
  CSV does not currently require large tables, but constants are supported.
- `Dict` exists and is usable but is deferred from the v0.1.0 CSV API.

## 7. Unverified items and Phase 2 risks

1. **Production module compilation — resolved Phase 2:** all six `mojo_csv`
   modules compile with pinned Mojo 1.2.0; default struct arguments,
   `@staticmethod` builders, `String.append(Codepoint)`, nested lists, and
   error propagation were exercised by the native tests.
2. **Field-builder append — resolved Phase 2:** `String.append(Codepoint)` was
   verified live and used directly for field building, avoiding per-codepoint
   `String` allocation. Performance/throughput is still unmeasured and belongs
   to a future benchmark phase.
3. **Astral/combining codepoints — partially verified Phase 2:** native tests
   cover `😀`, `é`, combining `e` + U+0301, multibyte/astral dialect controls,
   and code-point field limits. Lone surrogates remain unrepresentable in
   `String` (documented). Broader randomized differential coverage was
   executed in Phase 3 (see `PHASE_3_REPORT.md`).
4. **Output budget accounting — implemented Phase 2:** writer tracks exact
   emitted UTF-8 bytes with checked helpers; parser uses documented native
   structural estimates (16 bytes per field + field UTF-8 bytes, 16 bytes per
   row). Boundary arithmetic is unit-tested; no real 1 GiB allocation occurs.
5. **`String.codepoints()` performance/lifetime:** iteration is verified and
   used; large-input throughput is not measured and no performance claim is
   made.
6. **Exception/message parity — intentionally not attempted:** native `Error`
   categories are implemented (`dialect:`, `parse:`, `limit:`, `value:`,
   `size:`). Phase 3 mapped CPython exception classes (`_csv.Error`,
   `ValueError`, `TypeError`) carefully in differential comparison so
   normalization did not hide accept/reject differences (see
   `DIFFERENTIAL_TESTING.md`).
7. **Pixi — still unavailable:** `pixi: not found`; `libraries/csv/pixi.toml`
   exists following convention, no lockfile was fabricated, and no solve/
   install/task validation is claimed. Root test-runner/Pixi integration was
   not modified in Phase 2.
