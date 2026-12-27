# Reconnaissance — CPython 3.12.3 `re` → native Mojo

Phase 1 reconnaissance for the PyroMojo `re` port (v0.1.0). This document
records verified environment facts, CPython 3.12.3 implementation observations,
API and syntax inventories, live behavioral probes, Mojo 1.2.0 feasibility
findings, the ecosystem duplication audit, and licensing conclusions. **No
production code was written in Phase 1.** Design details are in
[`API_SCOPE.md`](API_SCOPE.md), [`ARCHITECTURE.md`](ARCHITECTURE.md), and the
other Phase 1 documents linked from [`../README.md`](../README.md).

Evidence labels used throughout:

- **Verified live** — executed in this checkout on 2026-12-27 with the pinned
  toolchain and `/usr/bin/python3.12`.
- **Static source** — read from the installed CPython 3.12.3 `Lib/re/*.py`
  files listed below.
- **Planned** — Phase 2 design intent; not implemented in Phase 1.
- **External** — fetched from public GitHub metadata/READMEs on 2026-12-27;
  not vendored.

## 1. Live environment (verified)

| Item | Verified value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main` at `d9544cbfeebb8b3593922757fcebcd38ef4b9981` (`docs(csv): record v0.1.0 release in TIMESTAMP.md`) |
| Working tree at start | Clean; no tracked modifications. `?? libraries/re/` was created by this Phase 1 work only. |
| OS / kernel / arch | Ubuntu 24.04.5 LTS, Linux `7.0.0-28-generic`, x86-64 |
| CPU / RAM | AMD Ryzen 7 6800H, 16 logical CPUs; 14 GiB total RAM (8.2 GiB available at probe time), 4 GiB swap |
| Pinned Mojo | `.pixi/envs/default/bin/mojo` → **`Mojo 1.2.0 (2016d0cd)`** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` (exists) |
| CPython oracle | `/usr/bin/python3.12` → **Python 3.12.3** (`main, Dec 15 2026`) |
| CPython `re` | `re.__version__ == "2.2.1"`; `_sre.MAGIC == 20221023`; `MAXREPEAT == 4294967295`; `MAXGROUPS == 1073741823`; `CODESIZE == 4` |
| Python driver | `.venv/bin/python` → Python 3.13.14 (orchestration only; never the oracle) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi CLI | `pixi: not found` — no solve/install/lock validation claimed |
| System `mojo` | Not used (may be 1.0.0) |

## 2. Repository conventions inspected

- Existing library roots: `base64`, `bitarray`, `bisect`, `csv`, `difflib`,
  `fractions`, `heapq`, `levenshtein`, `msgpack`, `resampy`, `statistics`,
  `struct`, `audioop`.
- Native packages follow `libraries/<name>/mojo/mojo_<name>/`. The proposed
  package is `libraries/re/mojo/mojo_re/` (package name `mojo_re`, avoiding
  Python's `re` module name).
- Phase 1 design records live under `libraries/<name>/docs/` (see `csv`,
  `base64`, `struct`). This port follows that layout with
  `libraries/re/docs/` and a top-level `libraries/re/README.md`.
- Text inputs/outputs in existing ports are owned Mojo `String`/`List[String]`
  values for text libraries (`csv`, `difflib`); byte libraries
  (`base64`, `struct`) borrow `Span[UInt8, _]` and return owned `List[UInt8]`.
  `re` is a text library: proposed public inputs are `String`
  (valid UTF-8, Mojo-validated) and outputs are owned values.
- Error convention: Mojo `Error` with deterministic category prefixes, not
  Python exception classes or exact messages. `csv` uses
  `dialect:`, `parse:`, `limit:`, `value:`, `size:`; `re` proposes
  `parse:`, `value:`, `limit:`, `size:`.
- Size/allocation safety convention: checked arithmetic before allocation or
  growth, a 1 GiB logical output/allocation guard (`MAX_OUTPUT_BYTES`), and a
  documented distinction between logical budget estimates and allocator bytes.
- Test convention: `tests/mojo/` native tests, `tests/python/` Python
  compatibility/smoke tests, `tests/vectors/` deterministic CPython-generated
  golden vectors; private framed CLI for subprocess compatibility tests.
  Phase 1 created only reconnaissance probes under `probes/`, not tests.
- Root integration (`pixi.toml`, `scripts/run_library_tests.py`,
  `scripts/run_all_tests.py`, root README catalog, `THIRD_PARTY_NOTICES.md`)
  was **not modified** in Phase 1. `libraries/re/pixi.toml` and production
  package files were not created.

## 3. CPython 3.12.3 `re` implementation structure

Static source inspection of the installed files:

| File | Lines | Role |
|---|---:|---|
| `/usr/lib/python3.12/re/__init__.py` | 385 | Public API wrappers, `RegexFlag`, `Pattern`/`Match` aliases, `escape`, compile caches, `Scanner` |
| `/usr/lib/python3.12/re/_parser.py` | 1,080 | Tokenizer, parser state, AST (`SubPattern` tuples), group/width/lookbehind validation, replacement template parser |
| `/usr/lib/python3.12/re/_compiler.py` | 765 | AST → flat opcode list, charset optimization, literal/charset prefix info, case-fold opcode selection, `_sre.compile` handoff |
| `/usr/lib/python3.12/re/_constants.py` | 220 | Opcode/AT/category/flag constants, `error` class, `MAXREPEAT`/`MAXGROUPS` re-exports |
| `/usr/lib/python3.12/re/_casefix.py` | 106 | `_EXTRA_CASES`: 50 lowercase → equivalent-lowercase entries for CPython case-insensitive matching |

The `_sre` extension is a builtin C module with no `__file__` in this install.
Its observable surface was probed (`_sre.MAGIC`, `MAXREPEAT`, `MAXGROUPS`,
`CODESIZE`, `unicode_tolower`, `unicode_iscased`, `ascii_tolower`,
`ascii_iscased`, `compile`, `template`). Its execution model is a backtracking
bytecode VM with an explicit stack and capture-slot marks; this is described
at the behavioral/architecture level in [`ENGINE_RESEARCH.md`](ENGINE_RESEARCH.md).
No CPython source code was copied into this repository.

### Component interaction (static source + live probes)

1. **Public wrapper (`re/__init__.py`).** Functions `match`, `fullmatch`,
   `search`, `sub`, `subn`, `split`, `findall`, `finditer`, `compile`,
   `purge`, `template`, `escape` compile or reuse a `Pattern` (LRU cache 512
   plus FIFO cache 256) and delegate to `Pattern` methods. `compile` also
   accepts an already-compiled `Pattern` (with flags equal to 0), and rejects
   flags with a compiled pattern (`ValueError`). `Pattern` and `Match` are C
   `_sre` types. `escape` maps 24 ASCII characters (`()[]{}?*+-|^$\.&~# \t\n\r\v\f`)
   to backslash-escaped forms and leaves non-ASCII text unchanged.
2. **Tokenization + parsing (`_parser.py`).** `Tokenizer` turns the pattern
   into one-character tokens, or two-character tokens for `\` + next character;
   a trailing `\` raises a `bad escape (end of pattern)` error. `State` tracks
   flags, group count, group name dictionary, group widths, lookbehind group
   context, and group-reference positions. Recursive descent `_parse_sub` /
   `_parse` handles alternation, literals/escapes, classes, quantifiers,
   groups/extensions, inline flags, comments, anchors and assertions, building
   `SubPattern` lists of `(opcode, argument)` tuples. `_parse_sub` collapses
   common prefixes and single-literal alternations into character sets.
   `getwidth()` computes minimum/maximum/fixed widths; lookbehind requires a
   fixed width. `parse_template` separately parses replacement strings.
3. **Compilation (`_compiler.py`).** `_compile` lowers the AST to a flat
   opcode list. It selects case-insensitive opcode variants based on
   ASCII/Unicode flags and `_casefix._EXTRA_CASES`, optimizes character sets
   (`_optimize_charset`/`_compile_charset`), and emits an `INFO` block with
   pattern width and literal/charset prefix for search acceleration. `compile`
   passes the code list, group count, group index maps, and flags to
   `_sre.compile`.
4. **Matching execution (`_sre`, probed behaviorally).** CPython's engine is a
   backtracking virtual machine over the compiled code; captures are stored in
   a mark array, and assertions/backreferences/conditionals/atomic/possessive
   constructs are executed as specialized operations. Greedy/lazy ambiguity is
   resolved by backtracking priority (leftmost-first, lazy opcodes reverse
   preference). The engine uses `_sre.unicode_tolower`/`unicode_iscased` and
   `ascii_tolower`/`ascii_iscased` for case-insensitive matching and Unicode
   category tables for `\d`/`\w`/`\s`/boundaries.
5. **Result objects (`Pattern`, `Match`).** `Pattern` exposes
   `pattern`, `flags`, `groups`, `groupindex`, `search`, `match`, `fullmatch`,
   `findall`, `finditer`, `split`, `sub`, `subn`, `scanner`. `Match` exposes
   `group`, `groups`, `groupdict`, `start`, `end`, `span`, `regs`, `expand`,
   `lastindex`, `lastgroup`, `pos`, `endpos`, `string`, `re`, `__getitem__`.
   Positions are code-point indices for `str` patterns.
6. **Errors.** The public error type is `re.error` (alias to
   `_compiler.error`) with `msg`, `pattern`, `pos`, `lineno`, `colno`; invalid
   flag combinations raise `ValueError`; repetition overflow raises
   `OverflowError`; excessive parser nesting raises `RecursionError`; unknown
   replacement group names raise `IndexError`. Observed messages and
   positions are recorded in
   [`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json).

## 4. Public API inventory

Verified live from CPython 3.12.3 (`re.__all__` has 31 names; `dir(re)`
additionally exposes `DEBUG`, `TEMPLATE`, `T` and `Scanner`):

### Functions

| Function | CPython signature | Returns | Feasibility in native Mojo |
|---|---|---|---|
| `compile` | `compile(pattern, flags=0)` | `Pattern` | Feasible (String pattern; compiled-Pattern input adaptation needed) |
| `search` | `search(pattern, string, flags=0)` | `Optional[Match]` | Feasible (`Optional[Match]`) |
| `match` | `match(pattern, string, flags=0)` | `Optional[Match]` | Feasible as `Pattern.match` method; **top-level name `match` is reserved in Mojo 1.2.0** (probe error), so top-level API uses `match_prefix` |
| `fullmatch` | `fullmatch(pattern, string, flags=0)` | `Optional[Match]` | Feasible |
| `findall` | `findall(pattern, string, flags=0)` | list (shape depends on groups) | Feasible with documented static-shape adaptation (`List[List[String]]`) |
| `finditer` | `finditer(pattern, string, flags=0)` | iterator of `Match` | Feasible as eager `List[Match]`; laziness deferred |
| `split` | `split(pattern, string, maxsplit=0, flags=0)` | list of strings/`None` | Feasible (`List[Optional[String]]` because unmatched capture groups are `None`) |
| `sub` | `sub(pattern, repl, string, count=0, flags=0)` | `str` | Feasible for string replacement templates; callable replacement deferred |
| `subn` | `subn(pattern, repl, string, count=0, flags=0)` | `(str, int)` | Feasible (`Tuple[String, Int]`) |
| `escape` | `escape(pattern)` | `str` (or `bytes`) | Feasible for `String`; bytes deferred |
| `purge` | `purge()` | `None` | Not applicable without a global cache; deferred (no global mutable cache planned) |
| `template` | `template(pattern, flags=0)` | `Pattern` | Deprecated/undocumented; deferred |

### Classes and methods/attributes

`Pattern` public attributes: `pattern`, `flags`, `groups`, `groupindex`.
Public methods: `search`, `match`, `fullmatch`, `findall`, `finditer`, `split`,
`sub`, `subn`, `scanner` (legacy/experimental; deferred).
`Pattern.search/match/fullmatch/findall/finditer` accept `(string, pos=0,
endpos=sys.maxsize)`; `split(string, maxsplit=0)`; `sub/subn(repl, string,
count=0)`. Verified live.

`Match` public attributes: `string`, `re`, `pos`, `endpos`, `lastindex`,
`lastgroup`, `regs`. Public methods: `group`, `groups`, `groupdict`, `start`,
`end`, `span`, `expand`, `__getitem__`. Observed semantics: unmatched groups
are `None`; `start/end/span` for unmatched groups return `-1` / `(-1, -1)`;
`findall` substitutes empty string for unmatched groups; `split` includes
`None` for unmatched groups; `sub` expands unmatched groups to empty string.
`Match.string/re` are reference-holding attributes in Python; the proposed
Mojo `Match` owns captured text/spans and omits those attributes (documented
deviation, see [`API_SCOPE.md`](API_SCOPE.md)).

`re.Scanner` (legacy/experimental) and `re.TEMPLATE` / `re.template` are
deferred. `re.RegexFlag` is an `IntFlag`; Mojo will expose `Int` constants
(no `RegexFlag` class in v0.1.0).

### Flags and constants (verified live)

| Constant | Value | Aliases | Proposed v0.1.0 |
|---|---:|---|---|
| `NOFLAG` | 0 | | Supported |
| `TEMPLATE` | 1 | `T` | Exported; rejected at compile (`value:`) |
| `IGNORECASE` | 2 | `I` | Supported |
| `LOCALE` | 4 | `L` | Exported; rejected for String patterns (`value:`) |
| `MULTILINE` | 8 | `M` | Supported |
| `DOTALL` | 16 | `S` | Supported |
| `UNICODE` | 32 | `U` | Supported (default for String patterns) |
| `VERBOSE` | 64 | `X` | Supported |
| `DEBUG` | 128 | | Exported; rejected (no disassembly dump) |
| `ASCII` | 256 | `A` | Supported |

Observed CPython details: `Pattern.flags` includes implicit `UNICODE = 32`
for `str` patterns unless `ASCII` is set; global inline flags OR into
`Pattern.flags`, scoped flags do not; `LOCALE` with `str` raises `ValueError`;
`ASCII | UNICODE` raises `ValueError`; unknown high flag bits are accepted and
preserved by CPython (proposed Mojo rejects unknown bits deterministically —
documented deviation); `TEMPLATE` compiles with a deprecation warning;
`DEBUG` prints a bytecode dump during compilation.

## 5. Observed CPython 3.12.3 behavior (live probes)

The full reproducible probe suite is
[`../probes/cpython_behavior_probes.py`](../probes/cpython_behavior_probes.py);
recorded output is
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)
(generated with `/usr/bin/python3.12`, 3.12.3, `re` 2.2.1, 123 KB JSON). Key
observations:

- **Search/match/fullmatch:** `match` anchors at the start position; `search`
  scans; `fullmatch` requires the whole region. `pos`/`endpos` are clamped:
  negative `pos` → 0, negative `endpos` → 0, values above length → length;
  `endpos < pos` yields no match even for an empty pattern.
- **Empty matches and iteration:** `finditer` includes zero-width matches.
  After an empty match at a position, CPython tries a non-empty match at the
  same position (if one exists) and otherwise advances one code point:
  `re.finditer(r"|a", "a")` yields spans `(0,0)`, `(0,1)`, `(1,1)`;
  `r"x*|y"` on `"xy"` yields `(0,1)`, `(1,1)`, `(1,2)`, `(2,2)`.
  `r""` on `"abxd"` yields five empty matches; `sub` replaces at every empty
  position (`re.sub(r"", "-", "ab") == "-a-b-"`).
- **Quantifiers:** greedy/lazy semantics; `{,m}` and `{,}` are accepted in
  3.12.3 as `{0,m}`/`{0,}` (verified AST `MAX_REPEAT(0, m)`); malformed `{`
  forms fall back to literals; `a**` is "multiple repeat"; `a{3,2}` is "min
  repeat greater than max repeat"; values ≥ `MAXREPEAT` raise `OverflowError`.
  Empty-body loops such as `(a?)*` capture an empty final group and stop;
  lazy `(a?)*?` can stop with an unmatched group.
- **Anchors/boundaries:** `^`/`$` follow `\n` with `MULTILINE`; `$` also
  matches before a final `\n` at the end of the region even without
  `MULTILINE`; `\Z` matches only at the end (including `endpos`), not before a
  trailing newline; `\A` only at position 0. `\b`/`\B` never match when the
  match region is empty (`pos == endpos`); otherwise `\B` matches
  non-word/non-word positions (including spaces), and `\b`/`\B` use Unicode
  word classification unless `ASCII` is set.
- **Groups/backreferences:** group numbering includes captures inside
  lookarounds; named group names are validated as Unicode identifiers (e.g.,
  `(?P<é>a)` is accepted; `(?P<1a>a)` and `(?P<na me>a)` are rejected);
  duplicate names error; open-group references error; unmatched backreferences
  fail the match; repeated captures retain the last iteration's value;
  `lastindex`/`lastgroup` reflect the last group closed (e.g.,
  `(?P<x>(?P<y>a))` → `lastindex=1`, `lastgroup="x"`).
- **Lookaround:** positive/negative lookahead and fixed-width lookbehind;
  captures inside lookaround participate in groups/lastindex; variable-width
  lookbehind is rejected (`look-behind requires fixed-width pattern`).
- **Unicode and case:** `\d` is Unicode decimal (`isdecimal`, 64 ranges);
  `\w` is Unicode alphanumeric plus `_` (748 ranges); `\s` is Unicode
  whitespace (`isspace`, 10 ranges); `(?a)` makes `\d\w\s\b` ASCII-only.
  Unicode case-insensitive matching uses simple lowercase plus 50
  `_EXTRA_CASES` entries: `(?i)[a-z]` matches `ſ`, `K`/`K`, `i`/`İ`/`ı`;
  `(?i)ß` matches `ẞ`; ASCII ignore-case does not fold non-ASCII characters;
  `(?i)(s)\1` matches `sS` but not `sſ`.
- **Replacement:** `\g<name>`, `\g<number>`, `\g<0>`, numeric backrefs and
  octal escapes are supported; unmatched groups expand to empty string;
  invalid group references/escapes error; `\x` is not allowed in replacement
  templates (`bad escape \x`); callable replacements invoke a Python callable
  (deferred in Mojo).
- **Split/findall shape:** `split` includes capturing groups and `None` for
  unmatched ones; `findall` returns whole matches when there are no groups,
  group strings when there is one group, and tuples of group strings when
  there are multiple groups, with empty string for unmatched groups; both
  include empty matches. `maxsplit=0` is unlimited and negative `maxsplit`
  performs no splits; `sub` `count=0` is unlimited and negative `count`
  performs no substitutions.
- **Errors and limits:** malformed patterns produce `re.error` with message,
  pattern, codepoint `pos`, and line/column when newlines exist. Verified
  limits: `MAXREPEAT = 4294967295` (valid max repeat 4294967294),
  `MAXGROUPS = 1073741823`, 1,000 groups compile, a 100,000-character literal
  pattern compiles, nesting depth 200 succeeds and 500 raises `RecursionError`.
  The probe suite includes 30 error cases and records observed messages.
- **Catastrophic backtracking (bounded probe):** CPython `(a+)+b` on
  `"a"*n + "c"` took ≈0.0002 s (`n=12`), 0.00213 s (`n=16`), 0.03451 s
  (`n=20`) in a subprocess with timeout; larger inputs were not run. See
  [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md).

## 6. Mojo 1.2.0 feasibility findings (summary)

Verified via isolated probes under [`../probes/mojo/`](../probes/mojo/) (details
in [`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md) and
[`TOOLCHAIN_FEASIBILITY.md`](TOOLCHAIN_FEASIBILITY.md)):

- Mojo standard library: no `std.regex` module (`from std.regex import ...` fails).
- `String` is UTF-8; `len(String)` is intentionally unsupported. Use
  `byte_length()`, `len(bytes())`, `len(codepoints())`, `len(graphemes())`.
  Codepoint values are accessible as `Int(cp)`; multibyte and astral codepoints
  work; `String.append(Codepoint)` builds valid UTF-8; combining sequences
  have 2 codepoints/1 grapheme; byte and codepoint iteration work.
- Indexing/slicing requires explicit labels: `s[byte=i]`,
  `s[codepoint=i]`, `s[byte=a:b]`, `s[codepoint=a:b]`. `s[byte=i]` requires a
  codepoint boundary and returns a codepoint view; raw bytes require
  `s.bytes()`. Slices are `StringSlice` and convert to owned `String`.
- No unsafe pointers are needed: `List[UInt8]` + `String(from_utf8=Span(...))`
  constructs strings from UTF-8 bytes; `List`/`Dict`/`Set`/`Tuple`/`Optional`
  and `Span(List)` work; `Dict` iteration order is insertion order; `List` has
  `append`/`insert`/`pop` (no `remove`); values are not implicitly copyable
  without `^`/`.copy()`.
- Recursive value structs are not `Deinitable` (`List[Node]` inside `Node`
  fails); the AST and program must use flat arenas with index links. `enum`
  and `union` declarations did not parse at file scope in 1.2.0; use `comptime`
  tag constants + structs.
- Function recursion works (depth 5,000 probe succeeded). Top-level function
  name `match` is rejected by the parser (`match` cannot be used as a function
  name in this context); method `match` works. Other API names
  (`compile`, `search`, `fullmatch`, `findall`, `finditer`, `split`, `sub`,
  `subn`, `escape`) compile.
- String classification is ASCII-only on `Codepoint` (`is_ascii`,
  `is_ascii_digit`, `is_ascii_lower`, `is_ascii_upper`, `is_ascii_printable`);
  no `is_alpha`/`is_digit`/`is_space`/`is_identifier` on `String`/`Codepoint`.
  Unicode tables are required: measured CPython ranges are 748 (`\w`), 64
  (`\d`), 10 (`\s`), 667/775 (XID start/continue), 1,433 simple-lowercase
  differences + 50 extra cases, and 143,041 Unicode names (the name table is
  the reason `\N{name}` is deferred). `String.lower()` is full Unicode and
  differs from Python simple lowercase/contextual behavior (`"ΑΣ".lower()` in
  Mojo gives `"ασ"` vs Python `"ας"`; `"İ".lower()` differs), so the engine
  will use generated simple-lowercase/extras tables.
- `Codepoint` construction from arbitrary integers requires
  `Codepoint(unsafe_unchecked_codepoint=UInt32(...))` after our own validation,
  or UTF-8 byte construction + `String(from_utf8=...)`; no pointer operations
  are required. Range validation 0..0x10FFFF and surrogate exclusion are
  planned before any construction.

## 7. Ecosystem duplication audit (External + local verification)

Search date: 2026-12-27. GitHub repository search API (unauthenticated;
`language:Mojo`, query `mojo regex`) returned 7 repositories. Mojo stdlib
module probe confirmed no regex module. Local repository search found no
regex implementation in PyroMojo libraries or `shared/`. Limitations: GitHub
search is repository metadata/README based (no authenticated code search), and
results are not a proof of universal absence; metadata can change.

| Project | License | Activity / stars | Features and relevance | Assessment |
|---|---|---|---|---|
| [`msaelices/mojo-regex`](https://github.com/msaelices/mojo-regex) | MIT (`LICENSE`) | 18 stars, 5 forks; created 2025-06-22; pushed 2026-12-27; version 0.22.1; pins Mojo 1.3.0 | Hybrid DFA/NFA/PikeVM/LazyDFA; Python-`re`-like API (`search`, `match_first`, `findall`, `sub`, `split`); explicitly missing named groups, case-insensitive, non-greedy, `\b`, Unicode classes, multiline/dotall, lookaround, backreferences, possessive, non-ASCII class chars; byte semantics differ from `str` `re`; 76-benchmark claims vs Python/Rust | Closest external overlap; **not** a CPython 3.12.3 `str`-compatible replacement and targets Mojo 1.3.0 (not pinned 1.2.0). Do not copy/vendor. Independent implementation remains justified. |
| [`randyzwitch/regex_mojo`](https://github.com/randyzwitch/regex_mojo) | MIT | 0 stars; created 2026-11-12; pushed 2026-12-17; requires Mojo `>=1.3.0,<2` | Pure Mojo Unicode regex extracted from dataframe_mojo; bounded automata (Thompson NFA, lazy DFAs, Pike VM, backtracker); byte offsets; no lookaround/backreferences/CRLF mode; depends on `unicode_mojo`; 8,112-case corpus | Strong architectural reference for Unicode/automata, but targets Mojo 1.3+ and a different API/offset contract; no dependency, no copying. |
| [`bgreni/EmberRegex`](https://github.com/bgreni/EmberRegex) | No license in API metadata (README has no license grant) | 1 star; created 2026-03-24; pushed 2026-12-26; Mojo 1.1.0 build dependency; README calls itself "basically entirely vibe coded" | Compile-time regex (`Regex[pattern]`), NFA/DFA/Pike/backtracker lanes, `RegexSet`, lookaround/backrefs; extensive syntax; compile-time specialisation | No license means no code reuse; useful as public behavior/architecture context only. Mojo 1.1.0 not our toolchain. |
| [`tamnd/mojo.core`](https://github.com/tamnd/mojo.core) | Apache-2.0 | 1 star; created 2026-09-02; pushed 2026-11-25; pre-alpha (23.1% Go symbol parity); pins Mojo 1.0.0 | Monorepo of Go-stdlib-like packages, including `core.regexp` (Go/RE2 semantics, no CPython backrefs/lookaround); docs explicitly note regexp AST as integer-indexed arenas because Mojo structs cannot hold themselves | Useful Mojo idiom reference (arenas, error handling) but different semantics and toolchain; no copying/dependency. |
| [`Verdagon/MojoCompileTimeRegex`](https://github.com/Verdagon/MojoCompileTimeRegex) | No license in API metadata | 3 stars; created 2025-10-24; last push 2025-10-27; 16 KB, 6 files, no README | Compile-time regex experiment (`main_ct.mojo`, hand-written comparisons) | Too small/unlicensed; not a compatibility engine; no reuse. |
| [`Conobi/re2-mojo`](https://github.com/Conobi/re2-mojo) | NOASSERTION | 0 stars; created 2026-05-04; last push 2026-09-06 | Mojo bindings for Google RE2 via FFI | Not pure native Mojo and requires external C library; conflicts with "no FFI/unnecessary dependencies"; excluded. |
| [`mikeleppane/mojo-tiktoken`](https://github.com/mikeleppane/mojo-tiktoken) | MIT | 0 stars; created 2026-07-12; last push 2026-07-13 | Pure Mojo tiktoken with hand-compiled Unicode scanners instead of a regex engine | Not a regex library; no overlap beyond Unicode scanning ideas. |

Also noted in the Phase 1 ideation audit:
`ideation/pyromojo_python_3_13_stdlib_audit_explorer.html` lists `re` as rank 4
(Tier 2, 7–10 days) with "SIMD literal prefiltering + Thompson NFA / lazy DFA"
as a suggested direction. Phase 1 research recommends a bounded backtracking VM
first for exact CPython semantics; SIMD/automata fast paths are future
optimization work (Phase 5 or later), not v0.1.0 requirements.

**Conclusion:** no existing Mojo package provides the pinned Mojo 1.2.0 +
CPython 3.12.3 `str` `re` compatibility boundary proposed here. The port is
justified as an independent native implementation. No external code or
dependency is imported.

## 8. Licensing assessment

- PyroMojo implementation code is Apache-2.0 (root [`LICENSE`](../../../LICENSE)).
- CPython 3.12.3 `re`/`_sre` is the behavioral oracle and static analysis
  reference under PSF-2.0. No CPython source code was copied into the Mojo
  implementation or this repository. A third-party notice for the CPython
  reference (and for generated Unicode data tables, if used) should be added in
  the appropriate release/documentation integration phase; Phase 1 did **not**
  modify root `THIRD_PARTY_NOTICES.md`.
- Unicode classification/case/identifier tables planned for Phase 2 will be
  generated from the pinned CPython 3.12.3 environment (PSF-2.0 / Unicode data
  provenance). The generator is a development-time Python script; it will not
  be a runtime dependency. Provenance and notice requirements must be recorded
  when the tables are committed.
- External Mojo projects audited above are not copied, vendored, imported, or
  used as build dependencies. Their licenses (MIT, Apache-2.0, none) impose no
  direct obligations on this independent implementation; no code from
  unlicensed projects may be used.
- Golden vectors/probe results are derived test data recorded from observed
  CPython behavior; benchmark/probe datasets introduce no new third-party
  license obligations.

## 9. Open questions and risks carried into design

1. **Top-level `match` name:** Mojo 1.2.0 rejects `def match(...)` at module
   scope. `Pattern.match` works. Proposed top-level `match_prefix` documented
   as the mapping of Python `re.match`; this is an intentional API deviation.
2. **Exact `Match` attribute contract:** Python's `.string`, `.re`, and
   `__getitem__` require references to input/compiled pattern. Proposed Mojo
   `Match` owns captured text/spans and omits `.string`/`.re`; `pos`/`endpos`
   are stored. This avoids borrowed lifetimes and per-match input copies.
3. **Step budget policy:** A hard step budget (`MAX_MATCH_STEPS`) protects
   against ReDoS but differs from CPython (which has no budget). Exact default
   value and configurability in a later version need review; see
   [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md).
4. **Unicode table provenance/size:** Table generation from CPython 3.12.3
   must be reproducible and attributed; `\N{name}` (143,041 names) is deferred
   to keep v0.1.0 manageable.
5. **Parser nesting limit:** CPython's recursive parser fails with
   `RecursionError` around 500; proposed deterministic limit 256 is stricter.
   Documented compatibility boundary.
6. **Empty-loop and capture semantics:** CPython's SRE subtleties for empty
   repeated bodies, lazy loops, `lastindex`/`lastgroup` and lookaround captures
   require differential regression tests in Phase 3; probe cases are recorded.

## 10. Links and Phase 1 artifacts

- [`API_SCOPE.md`](API_SCOPE.md)
- [`REGEX_SYNTAX.md`](REGEX_SYNTAX.md)
- [`ENGINE_RESEARCH.md`](ENGINE_RESEARCH.md)
- [`ARCHITECTURE.md`](ARCHITECTURE.md)
- [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md)
- [`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md)
- [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md)
- [`TESTING_STRATEGY.md`](TESTING_STRATEGY.md)
- [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md)
- [`TOOLCHAIN_FEASIBILITY.md`](TOOLCHAIN_FEASIBILITY.md)
- [`PHASE_1_REPORT.md`](PHASE_1_REPORT.md)
- [`../probes/cpython_behavior_probes.py`](../probes/cpython_behavior_probes.py)
- [`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)
- [`../probes/mojo/`](../probes/mojo/)
