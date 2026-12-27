# Mojo 1.2.0 feasibility — verified probes for `mojo_re`

This document records isolated Mojo 1.2.0 (`2016d0cd`) probes run on 2026-12-27
inside this checkout for the proposed native `re` engine. Probe sources are
under [`../probes/mojo/`](../probes/mojo/); they are reconnaissance artifacts,
not production implementation. Toolchain/environment details are in
[`TOOLCHAIN_FEASIBILITY.md`](TOOLCHAIN_FEASIBILITY.md).

Invocation pattern:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run libraries/re/probes/mojo/<probe>.mojo
```

All probes listed in Section 1 compiled and ran successfully under the pinned
compiler unless a probe is explicitly described as a deliberately failing
language probe (the `match` function-name probe and the recursive-struct probe
were run to record compiler errors; their corrected forms compile).

## 1. Probe inventory and results

| Probe | Verified behavior |
|---|---|
| `probe_string.mojo` | UTF-8 `String` `byte_length`, `len(codepoints())`, codepoint iteration (`Int(cp)`), byte iteration, `String.append(Codepoint)` rebuild, ASCII counts |
| `probe_string_ops.mojo` | `lower`/`upper`, `startswith`/`endswith`, `find`, `in`, `count`, `strip`, `split`; Unicode lower/upper examples; Codepoint ASCII methods |
| `probe_unicode_ops.mojo` | Same String/codepoint classification surface (`is_ascii`, `is_ascii_digit`, `is_ascii_lower`, `is_ascii_upper`, `is_ascii_printable`) |
| `probe_codepoint.mojo` | Byte-offset walking via `bytes()`, codepoint values, astral `Codepoint` construction with validated unchecked constructor, combining sequence counts, graphemes |
| `probe_byte_index.mojo` | `s[byte=i]` codepoint-boundary semantics, `s[byte=a:b]` slice, raw-byte codepoint start offsets |
| `probe_slice_type.mojo` | `StringSlice` from `s[byte=a:b]`; conversion to owned `String` |
| `probe_slice_recursion.mojo` | `s[codepoint=i]`, `s[codepoint=a:b]`, `s[byte=a:b]`; recursion depth 1,000; `try/except e`; nested `List[List[String]]` ownership transfer |
| `probe_containers.mojo` | `List` append/index/len; `Dict` set/get/`in`; `Set` add/`in`; flat node arena with child indices; `Optional`-like value struct |
| `probe_containers2.mojo` | `Dict.keys()` iteration; `List.insert`, `pop()`, `pop(index)`; integer widths (`Int`, `UInt8`) |
| `probe_misc.mojo` | Recursion depth 5,000; `Dict` insertion order preserved across 6 keys; `Optional[Struct]` true/false and `.value()`; `List[Struct]` |
| `probe_from_utf8.mojo` | `String(from_utf8=Span(List[UInt8]))` for astral codepoint; `Dict[String, Optional[String]]`; `List[Tuple[Int, Int]]` |
| `probe_optional_list.mojo` | `List[Optional[String]]`; struct fields holding `List`/`Dict`/`Optional` (Match-style layout) compile and run |
| `probe_names.mojo` | Top-level names `compile`, `search`, `fullmatch`, `findall`, `finditer`, `split`, `sub`, `subn`, `escape`, `match_prefix` compile; `Pattern` methods compile. (`def match(...)` at top level was verified to fail; see Section 3.) |
| `probe_method_names.mojo` | A `Pattern.match(self, s)` **method** compiles and runs |
| `probe_bytes_span.mojo` | `List[UInt8]` → `Span` via `Span(list)`; `s.bytes()` iteration; `s[byte=0]` ord |

Representative recorded outputs (verified live):

```text
probe_string:
  string: héllo😀
  byte_length: 10
  len(codepoints): 6
  cp values: 104, 233, 108, 108, 111, 128512
  byte iteration count: 10
  rebuilt equal: True

probe_codepoint:
  byte_length: 8
  byte offset starts: [0, 1, 3, 7]
  constructed emoji: 😀 bytes: 4
  combining bytes: 3 codepoints: 2 graphemes: 1

probe_string_ops:
  lower: abc1é😀
  upper: ABC1É😀
  É.lower: é
  İ.lower: i
  ß.upper: SS
  K.lower: k
  Σ.lower: σ
  ΑΣ.lower: ασ
  find C: 2 ; find missing: -1
  cp 49 ascii/digit True; cp 65 upper True; cp 233 ascii False

probe_misc:
  depth 5000: 5000
  dict order: k0 ... k5
  optional true: True 1 ; optional false: False

probe_from_utf8:
  from_utf8: 😀 bytes: 4 cps: 1
  optional dict: x True ; y False
  tuple list: 1 2
```

## 2. String and Unicode findings

### 2.1 Verified String API

- **No implicit length or positional indexing.** `len(s)` is rejected with a
  compile error explicitly explaining UTF-8 ambiguity. Use:
  - `s.byte_length()` (UTF-8 byte count),
  - `len(s.bytes())`,
  - `len(s.codepoints())` (Python `str` length / regex code-point semantics),
  - `len(s.graphemes())` (user-visible clusters; **not** regex semantics).
- **Iteration:** `for b in s.bytes()` yields `UInt8` bytes;
  `for cp in s.codepoints()` yields `Codepoint`; `Int(cp)` yields the Unicode
  scalar value (astral values e.g. `128512` work).
- **Indexing/slicing:** positional `s[i]`/`s[a:b]` are rejected with guidance:
  use `s[byte=i]`, `s[codepoint=i]`, `s[grapheme=i]` and `s[byte=a:b]` /
  `s[codepoint=a:b]`. `s[byte=i]` requires a codepoint boundary (non-boundary
  access asserts at runtime in the earlier probe attempt) and returns a
  codepoint view; raw bytes must come from `s.bytes()`.
- **Slicing type:** `s[byte=a:b]` produces a `StringSlice` convertible to an
  owned `String` (`String(slice)`), verified.
- **Construction:** `String("")` + `append(Codepoint)` works; `String(slice)`
  and `String(from_utf8=Span(List[UInt8]))` produce owned valid UTF-8 strings.
- **String methods verified:** `lower`, `upper`, `startswith`, `endswith`,
  `find`, `count`, `strip`, `lstrip`, `rstrip`, `split`, `in` substring;
  `replace`, `join`, `format`, `capitalize`, `title`, `swapcase` are absent.
- **Lower/upper caveat:** Mojo's `lower`/`upper` perform full Unicode casing
  (`İ.lower()` → `i`; `ΑΣ.lower()` → `ασ`) and are not identical to CPython
  regex's simple lowercase/context behavior (`_sre.unicode_tolower`,
  `_casefix`; Python `"ΑΣ".lower()` → `ας`, `"İ".lower()` → `i` + U+0307).
  The engine will **not** use Mojo `String.lower()` for regex case-insensitive
  matching; it will use generated simple-lowercase/extras tables.

### 2.2 Codepoints and classification

- `Codepoint` verified methods: `is_ascii()`, `is_ascii_digit()`,
  `is_ascii_lower()`, `is_ascii_upper()`, `is_ascii_printable()`. Methods
  such as `is_alpha`, `is_digit`, `is_space`, `is_whitespace`, `is_lower`,
  `is_upper`, `is_alphanumeric`, `is_alphabetic`, `to_ascii_lower`,
  `to_ascii_upper` are **not** present in 1.2.0 (probe compile diagnostics).
- `String` lacks `is_identifier`, `is_alpha`, `is_alnum`, `is_digit`,
  `is_space`, `is_whitespace` in 1.2.0. Therefore the engine needs generated
  Unicode tables for `\d`/`\w`/`\s`, linebreak, case mapping, and group-name
  identifier validation. Measured CPython 3.12.3 table sizes:
  - `\w` (alnum or `_`): **748** ranges
  - `\d` (`isdecimal`): **64** ranges
  - `\s` (`isspace`): **10** ranges
  - linebreak (`\n\v\f\r\x1c\x1d\x1e\x85\u2028\u2029`): **4** ranges
  - simple lowercase differences from `_sre.unicode_tolower`: **1,433**
  - `_EXTRA_CASES`: **50** entries
  - XID identifier start/continue: **667** / **775** ranges
  - Unicode character names (`unicodedata.name`): **143,041** named code points
    (the reason `\N{NAME}` is deferred).
- **Codepoint construction:** `Codepoint(UInt8)` works for 0..255;
  `Codepoint(lit: StringLiteral)` exists. Constructing an arbitrary integer
  codepoint requires `Codepoint(unsafe_unchecked_codepoint=UInt32(value))`
  (verified with U+1F600) after explicit validation (0..0x10FFFF, non-surrogate),
  or UTF-8 byte construction + `String(from_utf8=Span(bytes))`. No pointer
  operations are needed. The engine prefers UTF-8 byte output for generated
  text and validated construction only if a `Codepoint` object is required.

## 3. Language and API constraints relevant to `re`

### 3.1 Top-level `match` reserved; method `match` works

- `def match(...)` at module scope fails with:
  `error: 'match' cannot be used as a function name in this context`.
- A struct method `def match(self, s)` compiles and runs successfully.
- All other proposed function names (`compile`, `search`, `fullmatch`,
  `findall`, `finditer`, `split`, `sub`, `subn`, `escape`, `match_prefix`)
  compile. The public API therefore uses `match_prefix` at top level and
  `Pattern.match` as a method.

### 3.2 No recursive value structs; flat arenas required

Probe with `struct Node { var children: List[Node] }` failed:

```text
error: field 'children' has non-'Deinitable' type 'List[Node]'
```

Flat arena represented by `List[Node]` with integer `first_child`/
`next_sibling` indices compiled and ran (`probe_containers`). The AST and
compiled program metadata will use arenas/index links; no recursive value
types.

### 3.3 No `enum`/`union` declarations at file scope

A probe declaring `enum Kind:` or `union U:` produced parser errors
("expressions must not appear at file scope"), indicating these forms are not
available in this 1.2.0 surface. The implementation will use `comptime Int`
tag constants and flat structs, consistent with existing PyroMojo ports.

### 3.4 Containers and helpers

- `List[T]`: `append`, `insert`, `pop()`, `pop(index)`, indexing, `len`;
  `remove` is absent. `List` is **not** implicitly copyable; moving requires
  `^` and copying requires `.copy()`, verified by compiler diagnostics.
- `Dict[K, V]`: set/get/`in`, `keys()` iteration; insertion order preserved
  (verified 6-key probe). `Dict[String, Optional[String]]` works. No mutable
  global table is planned; groupindex/groupdict are owned per Pattern/Match.
- `Set[T]`: `add`, `in` verified.
- `Tuple[Int, Int]` and `List[Tuple[Int, Int]]` work; `Optional[T]` and
  `Optional[String]` work (`__bool__`, `.value()`, `None`).
- `Span[UInt8, _]` parameters and `Span(list)` construction work; existing
  ports use them for byte inputs. `re` will use `String` inputs plus internal
  byte-offset lists; no byte pointer views leave calls.
- Error handling: `raise Error("...")` and `try: ... except e:` work; error
  message accessible for diagnostics.
- Recursion: simple function recursion to depth 5,000 succeeded. The VM will
  nevertheless execute iteratively with an explicit stack; parser recursion
  will be bounded by `MAX_NESTING_DEPTH`.

## 4. Ownership and memory findings

- Mojo enforces explicit ownership for non-`ImplicitlyCopyable` values such as
  `List[T]` (`^` transfer or `.copy()`), verified by compiling errors in
  probes. `Pattern` (owns lists/dict/program), `Match` (owns lists/strings),
  and AST/program arenas must account for this in constructors and returns.
- Borrowed parameters (`String`, `Span`) are safe for call duration; no
  borrowed slice may escape. `Match` will own copied texts and spans; decoded
  input buffers are local and dropped after results are built.
- `StringSlice` from `s[byte=a:b]` must be converted to `String` before
  storage; verified conversion works.
- `Optional[Struct]`/`Optional[String]` return values work (probe
  `probe_misc`, `probe_from_utf8`), enabling `Optional[Match]` and
  `Optional[String]` group values.
- `String(from_utf8=Span(List[UInt8]))` provides a safe way to build
  replacement-escape output as bytes without unsafe pointer casts (verified
  for emoji bytes).

## 5. Performance feasibility observations (not benchmarks)

Phase 1 did not benchmark a regex engine. Forward-looking notes for Phase 2/5:

- Matching on decoded `List[Int]` codepoints gives O(1) code-point indexing and
  Python-compatible spans, at the cost of decoding each input (estimated
  12–16 bytes/codepoint including byte offsets; guarded by a 1 GiB logical
  budget). UTF-8 byte matching would avoid decoding but complicates classes,
  indices and case folding; byte-pattern support is deferred.
- Instruction dispatch over a flat `List`/struct program, an explicit
  backtracking stack with undo log, and binary-search/branch-based Unicode
  range lookups are the expected hot paths. A literal prefilter / first-byte
  scan / SIMD acceleration would be a Phase 5 optimization candidate and is
  not part of v0.1.0 correctness.
- `Dict` lookups for group names are metadata-only; groupindex is built at
  compile time and names are linear/small; matching itself uses integer slots.
- Mojo 1.2.0's `List` bounds checks and ownership are retained for safety;
  potential unchecked internal access would require a justified review and is
  not planned in Phase 1/2.

## 6. Risks and mitigations

| Risk | Evidence | Mitigation |
|---|---|---|
| Top-level `match` reserved | Compiler error in `probe_names` history; method probe OK | Use `match_prefix` top-level + `Pattern.match` method; document |
| Recursive AST structs unsupported | `List[Node]` field error | Flat arena + index links |
| No enum/union at file scope | Declaration parse errors | `comptime Int` tags + structs |
| No Unicode classification/case APIs | Missing-method compile errors | Generate tables from CPython 3.12.3 in Phase 2; check provenance/notice |
| Mojo full lower differs from regex simple lower | `İ`/`ΑΣ` probes vs Python | Own simple-lower/extras tables; differential tests |
| String indexing pitfalls | `len(String)` error; non-boundary `s[byte=i]` assertion; slice types | Explicit byte-offset list and `StringSlice`→`String` copies; no direct positional indexing |
| Recursion/stack depth | Simple recursion 5,000 works, but parser nesting can be deep | Iterative VM; bounded parser nesting (`MAX_NESTING_DEPTH`) |
| Ownership checker friction | `List` not implicitly copyable; `^`/`.copy()` needed | Explicit moves/copies in Pattern/Match/parser constructors; test compile early |
| Unicode table size | 748/64/10/667/775/1433+50 ranges/entries; 143,041 names | Check in generated compact tables; defer `\N` |

## 7. Conclusion

Mojo 1.2.0 supports all primitives needed for a native regex engine with the
proposed adaptations: UTF-8 `String` codepoint/byte access, `List`/`Dict`/
`Set`/`Tuple`/`Optional`, flat arenas, explicit ownership, spans, recursion,
error handling, and safe UTF-8 construction. No FFI, Python runtime, unsafe
pointers, recursive structs, enums, or external dependencies are required.
The feasibility risks are understood and have concrete mitigations recorded
above. No design blocker was found.
