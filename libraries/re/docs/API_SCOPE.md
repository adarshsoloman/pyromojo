# API scope — `re` v0.1.0 native Mojo API (Phase 1 design proposal)

This document records the proposed v0.1.0 public API for the native Mojo `re`
port. **No production implementation exists yet; this is a Phase 1 design
proposal for approval before Phase 2.** The behavioral reference is CPython
3.12.3 `re`/`_sre` at `/usr/bin/python3.12`; observed behavior is recorded in
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)
and summarized in [`RECONNAISSANCE.md`](RECONNAISSANCE.md). Compatibility
boundaries and deferrals are in
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md).

Status: **Phase 1 — reconnaissance/design only.** No source modules under
`libraries/re/mojo/` exist yet.

> **Phase 4 implementation note:** this is the preserved Phase 1 design
> proposal. The library is now implemented; authoritative current details are
> in [`IMPLEMENTATION.md`](IMPLEMENTATION.md) and [`ERRORS.md`](ERRORS.md). See
> the Phase 4 correction after the Section 6 error table (malformed replacement
> templates use `replacement:`).

## 1. Design principles

- **Native and independent:** pure Mojo 1.2.0 implementation; no Python
  runtime, no CPython FFI, no external regex library dependency, no copied
  CPython or third-party implementation code.
- **Text-native and explicit:** public patterns/inputs are Mojo `String`
  (valid UTF-8). Match spans are Unicode code-point indices matching Python
  `str` semantics. Outputs own their data; no borrowed input views escape a
  call.
- **Mojo-idiomatic first, CPython behavior second:** value structs
  (`Pattern`, `Match`), `Optional[T]` for optional results, `Tuple` for
  `(start, end)`/`subn`, explicit `raises` for fallible operations, no mutable
  global state, and deterministic Mojo `Error` categories.
- **Deliberate v0.1.0 subset:** the core regex language, groups/backreferences,
  lookaround, inline flags, verbose mode, Unicode classes/case folding, and
  replacement templates are included. Advanced or environment-heavy features
  listed in Section 7 are explicitly deferred and rejected deterministically.
- **Safety before behavior:** checked arithmetic, bounded allocations,
  compile-time limits, and a matching step budget are part of the contract;
  no unsafe pointer operations are planned.
- **Independent validation:** correctness claims require Phase 3 CPython
  3.12.3 differential evidence; Phase 1 makes no compatibility claim beyond
  observed probes.

## 2. Public constants

All constants are `comptime ...: Int`. Flag values match CPython 3.12.3
(verified live); aliases mirror Python's public short names.

```mojo
comptime NOFLAG: Int = 0
comptime TEMPLATE: Int = 1
comptime IGNORECASE: Int = 2
comptime LOCALE: Int = 4
comptime MULTILINE: Int = 8
comptime DOTALL: Int = 16
comptime UNICODE: Int = 32
comptime VERBOSE: Int = 64
comptime DEBUG: Int = 128
comptime ASCII: Int = 256

# Python-compatible short aliases
comptime T: Int = TEMPLATE
comptime I: Int = IGNORECASE
comptime L: Int = LOCALE
comptime M: Int = MULTILINE
comptime S: Int = DOTALL
comptime U: Int = UNICODE
comptime X: Int = VERBOSE
comptime A: Int = ASCII
```

Supported at compile time: `NOFLAG`, `IGNORECASE`, `MULTILINE`, `DOTALL`,
`UNICODE`, `VERBOSE`, `ASCII`. `LOCALE`, `TEMPLATE`, `DEBUG`, unknown flag
bits, and `ASCII | UNICODE` are rejected with `value:...` errors (see Section
6). `UNICODE` is implicitly added for `String` patterns unless `ASCII` is set,
matching CPython's `Pattern.flags` behavior; `Pattern.flags` reports the
effective compile-time flags including implicit `UNICODE` and global inline
flags, but not scoped inline flags.

Safety/limit constants (proposed; see [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md)):

```mojo
comptime MAX_PATTERN_CODEPOINTS: Int = 1048576    # 1 Mi code points
comptime MAX_GROUPS: Int = 65535                  # capture groups
comptime MAX_NESTING_DEPTH: Int = 256             # parser/group nesting
comptime MAX_MATCH_STEPS: Int = 100000000         # per-operation VM budget
comptime MAX_OUTPUT_BYTES: Int = 1073741824       # 1 GiB logical budget
```

`MAXREPEAT = 4294967295` (CPython's `_sre.MAXREPEAT`) is enforced internally:
valid repeat bounds must be `< MAXREPEAT`; values at or above it raise a
deterministic limit/value error.

## 3. Public types

### 3.1 `Pattern`

Immutable compiled regular expression; reusable and borrow-safe for method
calls. Owns its pattern text, group metadata, and compiled program.

Public attributes (struct fields, read-only by convention):

```mojo
struct Pattern(Movable):
    var pattern: String          # original pattern text
    var flags: Int               # effective compile-time flags
    var groups: Int              # number of capturing groups
    var groupindex: Dict[String, Int]  # name -> group number (insertion order)
```

Public methods (all fallible methods are `raises`):

```mojo
def search(
    self, string: String, pos: Int = 0, endpos: Int = -1
) raises -> Optional[Match]

def match(
    self, string: String, pos: Int = 0, endpos: Int = -1
) raises -> Optional[Match]

def fullmatch(
    self, string: String, pos: Int = 0, endpos: Int = -1
) raises -> Optional[Match]

def findall(
    self, string: String, pos: Int = 0, endpos: Int = -1
) raises -> List[List[String]]

def finditer(
    self, string: String, pos: Int = 0, endpos: Int = -1
) raises -> List[Match]

def split(self, string: String, maxsplit: Int = 0) raises -> List[Optional[String]]

def sub(
    self, repl: String, string: String, count: Int = 0
) raises -> String

def subn(
    self, repl: String, string: String, count: Int = 0
) raises -> Tuple[String, Int]
```

- `Pattern.match` (method name) is verified allowed in Mojo 1.2.0; the
  top-level function uses `match_prefix` because top-level `match` is reserved
  (see Section 4).
- `endpos = -1` is a sentinel meaning the end of `string` (matching the
  existing PyroMojo `difflib` convention; Python uses `sys.maxsize`).
- `pos`/`endpos` clamping matches CPython observed behavior: values are clamped
  to `[0, len(string)]`; if `endpos < pos`, no match is produced (even for an
  empty pattern). `findall`/`finditer` accept `pos`/`endpos` as Python's
  `Pattern` methods do; `split`/`sub`/`subn` do not take positions, matching
  Python.
- `findall` returns a uniform `List[List[String]]`: each inner list is
  `[whole_match]` for patterns with zero groups, or `[group1, ..., groupN]` for
  patterns with capturing groups; unmatched groups are `""`, matching
  CPython's `findall` group values. (Python's heterogeneous
  string/tuple-of-strings return shape is adapted; see Section 7.)
- `finditer` returns an eager `List[Match]` (no Python iterator protocol in
  Mojo; eager list is documented).
- `split` returns `List[Optional[String]]`; unmatched capturing groups are
  `None` as in Python. With no groups every element is present.
- `Pattern.scanner` is deferred.

### 3.2 `Match`

Self-contained owned match result. It owns spans and captured text; it does
**not** hold a reference to the input `String` or `Pattern` (no borrowed views
or dangling references). Spans are code-point indices into the input string.

```mojo
struct Match(Movable):
    # Public read-only attributes by convention:
    var lastindex: Int                 # 1-based last matched group, or -1 if none
    var lastgroup: Optional[String]    # name of last matched named group, or None
    var pos: Int                       # clamped search start
    var endpos: Int                    # clamped search end
```

Methods:

```mojo
def group(self, index: Int = 0) -> Optional[String]
def group_named(self, name: String) -> Optional[String]
def groups(self) -> List[Optional[String]]
def groupdict(self) -> Dict[String, Optional[String]]
def start(self, index: Int = 0) -> Int
def end(self, index: Int = 0) -> Int
def span(self, index: Int = 0) -> Tuple[Int, Int]
def regs(self) -> List[Tuple[Int, Int]]
def expand(self, template: String) raises -> String
```

- `group(0)` returns the whole match; unmatched groups return `None`;
  out-of-range indices raise `value:no such group`. `group_named(name)` looks
  up a named group; unknown names (including the empty string) raise
  `value:no such group` (or the documented `value:` error; no Python
  `IndexError` class is promised).
- `groups()` returns groups `1..N` in order, with `None` for unmatched groups
  (no `default` argument in v0.1.0; callers can replace `None` themselves).
- `groupdict()` returns named groups in group-index/insertion order with
  `None` for unmatched ones.
- `start/end/span/regs` return `-1`/`(-1, -1)` for unmatched groups, matching
  CPython's Match semantics.
- `expand(template)` applies the same replacement-template syntax as `sub`,
  including `\g<0>`, `\g<name>`, numeric refs, and escapes; unmatched groups
  expand to empty string; invalid references raise deterministic errors.
- Deferred Match features: `.string`, `.re`, `__getitem__`, multi-argument
  `group(a, b)`, `groups(default=...)`, pickling/equality/repr. These would
  require referencing input/pattern or Python-shaped tuples; see Section 7.

### 3.3 No `RegexFlag` type in v0.1.0

Flag constants are `Int` bitmasks with Python-compatible values. A Mojo
`RegexFlag` type/operator wrapper is deferred; callers combine flags with `|`.

## 4. Public functions

Package root `mojo_re/__init__.mojo` will export exactly the constants and
types above plus these functions:

```mojo
def compile(pattern: String, flags: Int = 0) raises -> Pattern

def search(
    pattern: String, string: String, flags: Int = 0
) raises -> Optional[Match]

def match_prefix(
    pattern: String, string: String, flags: Int = 0
) raises -> Optional[Match]

def fullmatch(
    pattern: String, string: String, flags: Int = 0
) raises -> Optional[Match]

def findall(
    pattern: String, string: String, flags: Int = 0
) raises -> List[List[String]]

def finditer(
    pattern: String, string: String, flags: Int = 0
) raises -> List[Match]

def split(
    pattern: String, string: String, maxsplit: Int = 0, flags: Int = 0
) raises -> List[Optional[String]]

def sub(
    pattern: String, repl: String, string: String, count: Int = 0, flags: Int = 0
) raises -> String

def subn(
    pattern: String, repl: String, string: String, count: Int = 0, flags: Int = 0
) raises -> Tuple[String, Int]

def escape(pattern: String) -> String
```

- **`match_prefix`:** Mojo 1.2.0 rejects a top-level function named `match`
  (verified compiler error: `'match' cannot be used as a function name in this
  context`), while a `Pattern.match` method compiles and runs. `match_prefix`
  provides Python `re.match` semantics (attempt a match at the start position,
  not a full-string match); `Pattern.match` provides the Python method name.
- Top-level functions compile `pattern` on each call (no global mutable cache
  in v0.1.0). Users who reuse a pattern should call `compile` and use `Pattern`
  methods. Python's `re.compile(compiled_pattern)` fast path is not present
  (`compile` takes `String`).
- Top-level functions do not accept `pos`/`endpos`, matching Python's
  module-level `findall`/`finditer` signatures; use `Pattern` methods for
  position arguments.
- `escape(pattern)` maps exactly CPython's 24-character set
  `()[]{}?*+-|^$\.&~# \t\n\r\v\f` to backslash-escaped forms and leaves all
  other characters (including non-ASCII) unchanged. It never raises.
- `purge`, `template`, `Scanner` are not exported (deferred).
- Exact names were checked with
  [`../probes/mojo/probe_names.mojo`](../probes/mojo/probe_names.mojo) and
  [`../probes/mojo/probe_method_names.mojo`](../probes/mojo/probe_method_names.mojo).

## 5. Operation behavior contract

- **Matching priority:** leftmost-first with greedy/lazy quantifier priorities
  and ordered alternation matching CPython 3.12.3 for the supported syntax.
- **Empty matches:** `finditer`/`findall`/`sub`/`split` follow CPython's
  must-advance rule (after an empty match, retry at the same position for a
  non-empty match; otherwise advance one code point). Exact observed examples
  are in [`RECONNAISSANCE.md`](RECONNAISSANCE.md) Section 5 and the probe JSON.
- **`findall`:** uniform `List[List[String]]` shape; unmatched groups `""`;
  includes empty matches.
- **`split`:** `maxsplit = 0` is unlimited; negative `maxsplit` performs no
  splits (matching observed CPython); capturing groups are included, with
  `None` for unmatched groups; empty pattern yields leading/trailing empty
  strings.
- **`sub`/`subn`:** `count = 0` is unlimited; negative `count` performs no
  substitutions; replacement templates support `\g<name>`,
  `\g<number>`, `\g<0>`, numeric refs, octal, and the standard `\a\b\f\n\r\t\v\\`
  escapes; unmatched groups expand to `""`; invalid templates/refs error.
  `subn` returns `(owned string, count)`. Output is guarded by
  `MAX_OUTPUT_BYTES` with `size:` errors.
- **`pos`/`endpos`:** clamped to `[0, len]`; `endpos < pos` yields no match.
  `Match.pos`/`endpos` store the clamped values.
- **`Pattern.flags`:** implicit `UNICODE` (32) for `String` patterns unless
  `ASCII`; global inline flags included; scoped flags not included.
- **Spans:** code-point indices (Python `str` semantics), not UTF-8 byte
  offsets.

## 6. Error contract

Errors are Mojo `Error` values with deterministic category prefixes. Python
exception classes and exact messages are not promised (though messages may
include similar diagnostics and positions for usability).

| Category | Meaning | Examples |
|---|---|---|
| `parse:` | Malformed regex pattern syntax (malformed replacement templates are reported as `replacement:` in the implementation; see [`ERRORS.md`](ERRORS.md)) | `parse: missing ), unterminated subpattern at position 0`; `parse: unterminated character set at position 0`; `parse: nothing to repeat at position 0`; `parse: bad character range z-a at position 1`; `parse: bad escape \q at position 0`; `parse: invalid group reference 2 at position 4`; `parse: look-behind requires fixed-width pattern` |
| `value:` | Invalid API argument, unsupported flag/mode, deferred feature, or invalid group name/index | `value: LOCALE flag is not supported with String patterns`; `value: ASCII and UNICODE flags are incompatible`; `value: unsupported TEMPLATE flag`; `value: unsupported DEBUG flag`; `value: unsupported flag bits`; `value: unsupported atomic group`; `value: unsupported possessive quantifier`; `value: unsupported conditional group`; `value: unsupported \N escape`; `value: no such group`; `value: unknown group name` |
| `limit:` | Resource/limit guard exceeded | `limit: pattern nesting depth exceeds 256`; `limit: too many groups (limit 65535)`; `limit: pattern too long`; `limit: repetition number too large`; `limit: match step budget exceeded` |
| `size:` | Logical allocation/output budget exceeded (1 GiB guard) | `size: decoded input working memory exceeds 1073741824 bytes`; `size: output exceeds 1073741824 bytes` |

Ordering: argument/flag validation before pattern compilation; compile-time
pattern validation before input decoding; input/limit checks before VM
execution; output guard checks before each output append. Unsupported modes
never silently alias a supported mode. The `parse:` category is used for
syntax; `value:` for unsupported features/flags and invalid API values;
`limit:` for bounded resource limits; `size:` for allocation/output guards.

**Phase 4 correction:** replacement-template failures (for example
`bad escape \x`, unknown group names, invalid group references) are reported
with the `replacement:` category in the implemented contract and golden
corpus; the Phase 1 draft above listed `parse:` for those. The authoritative
category summary and representative messages are in [`ERRORS.md`](ERRORS.md).

## 7. v0.1.0 scope, adaptations, and deferrals

### Included syntax (proposed)

- Literals and escapes: `\a\b\f\n\r\t\v\\`, `\xHH`, `\uHHHH`, `\UHHHHHHHH`,
  octal (`\0oo`/`\ooo` rules), escaped punctuation/non-ASCII literals; bad
  ASCII-letter escapes error.
- Character classes: `[...]`, ranges, `^` negation, leading `]`, literal `-`,
  `\d\D\s\S\w\W`, `\b` backspace inside classes, class escapes; ASCII/Unicode
  categories.
- `.` with/without `DOTALL` (`.`, matches any code point except `\n` by
  default).
- Quantifiers: `*`, `+`, `?`, `{m}`, `{m,n}`, `{m,}`, `{,m}`, `{,}` (CPython
  3.12.3 observed `{,m}`/`{,}` support), greedy and lazy variants.
- Alternation, `^`, `$`, `\A`, `\Z`, `\b`, `\B` with `MULTILINE`/ASCII rules.
- Capturing/non-capturing/named groups, `(?P<name>...)`, `(?P=name)`,
  numeric backreferences, group numbering and Unicode-identifier name rules.
- Positive/negative lookahead and fixed-width lookbehind (width validation,
  captures in lookaround retained).
- Inline global/scoped flags `i`, `m`, `s`, `x`, `a`, `u`, `-`; comments
  `(?#...)`; verbose whitespace/comments.
- Replacement template parsing and `Match.expand`.

### Deferred/excluded (not advertised as implemented)

| Deferred item | Reason / proposed behavior |
|---|---|
| `\N{NAME}` escapes | Requires the 143,041-entry Unicode name database; table size/complexity deferred. Rejected with `value: unsupported \N escape`. |
| Atomic groups `(?>...)` | Deferred syntax; rejected `value: unsupported atomic group`. |
| Possessive quantifiers (`a++`, `a*+`, `a?+`, `a{m,n}+`) | Deferred; rejected `value: unsupported possessive quantifier`. |
| Conditional groups (`(?(id/name)...)`) | Deferred; rejected `value: unsupported conditional group`. |
| `LOCALE` flag / locale-aware classes | `String` patterns are Unicode; Python itself rejects `LOCALE` with `str`; export constant and reject with `value:`. |
| `TEMPLATE` flag / `template()` | Deprecated/undocumented in Python; rejected `value: unsupported TEMPLATE flag`. |
| `DEBUG` flag / disassembly | Printing CPython-style bytecode is not a v0.1.0 feature; rejected `value: unsupported DEBUG flag`. |
| Unknown flag bits | CPython preserves them; Mojo rejects with `value: unsupported flag bits` for deterministic configuration. |
| Bytes patterns (`bytes`/`bytearray`) and `re.escape(bytes)` | Public API is `String` (valid UTF-8); byte-oriented patterns and byte indices are deferred. `re.error` with bytes patterns not applicable. |
| `Scanner`, `Pattern.scanner` | Legacy/experimental; deferred. |
| `purge`, global compile cache | No mutable global state/cache in v0.1.0; deferred. |
| Callable replacement (`repl(match)`) | Mojo has no Python callable protocol; deferred. String templates are supported. |
| `finditer` laziness / generator protocol | Eager `List[Match]` in v0.1.0; no streaming class. |
| `findall` Python dynamic shape | Uniform `List[List[String]]`; documented adaptation. |
| `Match.string`, `Match.re`, `Match.__getitem__`, multi-arg `group`, `groups(default=...)` | Ownership/lifetime simplification; `Match` owns captured text and spans; `.string`/`.re` deferred. `pos`/`endpos` retained. |
| Python exception classes/messages, `re.error` attributes | Deterministic Mojo `Error` categories only; positions may be included in text. |
| `RegexFlag` type | Flags are `Int` constants; deferred. |
| `\N` / Unicode name lookup, `\p{...}` | Not Python syntax or deferred; `\p` is a bad escape as in CPython 3.12. |
| Locale, PCRE extensions, other engines' syntax | Out of scope; bad escapes/extensions error. |

## 8. Verification notes for Phase 2/3

- Public API names and methods must compile under pinned Mojo 1.2.0; a small
  external usage example importing `mojo_re` is a Phase 2 exit gate.
- Every supported feature needs native tests and Phase 3 CPython differential
  cases. Phase 1's probe suite is a starting point, not the Phase 3 golden
  corpus.
- No feature in Section 7 may be silently accepted with an unintended
  interpretation; rejection categories must match the table above and be
  covered by tests.
