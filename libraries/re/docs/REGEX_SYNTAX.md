# Regex syntax inventory — CPython 3.12.3 oracle → Mojo v0.1.0

This document inventories the regular-expression language implemented by
CPython 3.12.3 `re` and classifies each construct against the proposed Mojo
v0.1.0 engine. It is a Phase 1 design artifact; no parser or compiler exists
yet. Observed facts were gathered from `/usr/bin/python3.12` (3.12.3,
`re` 2.2.1) and static inspection of `Lib/re/_parser.py` / `_compiler.py` /
`_constants.py`; reproducible probes and results are in
[`../probes/cpython_behavior_probes.py`](../probes/cpython_behavior_probes.py)
and [`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json).

Legend for the support matrix:

- **Yes** — planned for v0.1.0.
- **Deferred** — explicitly rejected with a deterministic error; not
  implemented in v0.1.0.
- **N/A** — not part of CPython 3.12.3 `str` regex syntax.

Columns:

- **Backtracking?** — whether matching the construct naturally requires
  ordered backtracking for CPython-compatible semantics.
- **Automaton?** — whether it can be represented in a regular automaton
  without context (NFA/DFA).
- **Capture state?** — whether it needs capture-slot bookkeeping/rollback.
- **Difficulty** — implementation complexity estimate for v0.1.0 (Low /
  Medium / High / Deferred).

## 1. Literals and escaped characters (Category A)

### CPython parsing/behavior

- Ordinary characters match themselves; special characters
  `. \ [ ] { } ( ) * + ? ^ $ |` require escaping or context.
- `ESCAPES` map: `\a` (0x07), `\b` (backspace **inside a class**, boundary
  outside), `\f` (0x0c), `\n`, `\r`, `\t`, `\v`, `\\`.
- Numeric escapes: `\xHH` (exactly 2 hex digits), `\uHHHH` (4 hex digits),
  `\UHHHHHHHH` (8 hex digits, valid Unicode scalar), octal forms
  (`\0oo`, `\ooo` with up to three octal digits; range ≤ 0o377), and group
  references (`\1`...; ambiguity rules below). `\N{NAME}` looks up Unicode
  character names.
- A backslash followed by an unknown ASCII letter is an error (`bad escape
  \q`); a backslash followed by a non-alphanumeric or non-ASCII character is
  that literal character. A trailing backslash raises
  `bad escape (end of pattern)`.
- Unicode escapes are validated: `\U00110000` / surrogate values are errors
  (`chr()` raises ValueError in CPython parsing, reported as an error).

### v0.1.0 support

`\a\b\f\n\r\t\v\\`, `\xHH`, `\uHHHH`, `\UHHHHHHHH`, octal, escaped
punctuation/non-ASCII literals: **Yes**. `\N{NAME}`: **Deferred** (143,041
Unicode names require a large table; rejected with `value: unsupported \N
escape`). `\p{...}`, `\z`, `\cX`, `\e` are not Python 3.12 syntax and are
rejected as bad escapes (as in CPython 3.12.3; probe verified `\z`, `\p`, `\c`,
`\e` errors).

## 2. Character classes (Category B)

### CPython parsing/behavior

- `[abc]`, ranges `[a-z]`, negation `[^abc]`. A `]` immediately after `[` or
  `[^` is a literal; `-` at the start/end or before `]` is literal. Empty
  `[]` and `[^]` are errors (`unterminated character set`); `[z-a]` is
  `bad character range`.
- Class members can be escapes: `\d`, `\D`, `\s`, `\S`, `\w`, `\W`, `\b`
  (backspace), `\x`, `\u`, `\U`, octal, literal escapes. A class shorthand
  cannot be a range endpoint (`[\d-a]` errors `bad character range \d-a`).
- Nested-set-like sequences (`[a&&b]`, `[a--b]`, etc.) are treated as literal
  members by CPython 3.12.3 with a `FutureWarning`; observed evaluation is
  literal membership. Class members are de-duplicated; a single literal class
  is optimized to `LITERAL`/`NOT_LITERAL`; other sets compile to `IN`.
- Unicode vs ASCII: default `str` patterns use Unicode categories for
  `\d`/`\w`/`\s`; `(?a)`/`re.ASCII` switches them to ASCII definitions.
  `\d` is Unicode decimal (`isdecimal`, 64 ranges); `\w` is Unicode alphanumeric
  plus `_` (748 ranges); `\s` is Unicode whitespace (`isspace`, 10 ranges).
  `\d` does **not** match `²` (which is `isdigit` but not `isdecimal`), while
  `\w` does; combining marks are not `\w`.
- Class case-insensitivity: `(?i)` expands members using simple lowercase and
  the 50 `_EXTRA_CASES` entries; `(?i)[a-z]` matches `s/S/ſ`, `k/K/K`,
  `i/I/İ/ı`. ASCII `IGNORECASE` folds only ASCII letters.
- CPython compiler optimizes character sets into compact literal/range/category
  descriptions; this is an optimization, not a language difference.

### v0.1.0 support

Classes, ranges, negation, class escapes, categories, ASCII/Unicode
definitions, class case-insensitivity: **Yes**. Nested-set warnings are not
emitted; evaluation matches CPython 3.12.3's literal treatment. `\N` inside a
class: **Deferred** (`value:` error).

## 3. Quantifiers (Category C)

### CPython parsing/behavior

- Greedy: `*` (0..MAXREPEAT), `+` (1..), `?` (0..1), `{m}`, `{m,n}`, `{m,}`.
- Lazy variants: `*?`, `+?`, `??`, `{m,n}?` (min repeat; lazy opcodes).
- CPython 3.12.3 observed `{,m}` as `{0,m}` and `{,}` as `{0,}` (verified
  AST `MAX_REPEAT(0, m)` / `MAX_REPEAT(0, MAXREPEAT)`). Malformed brace forms
  such as `a{`, `a{,2`, `a{2` are parsed as literals (`{` is ordinary when the
  quantifier syntax is invalid).
- `{2}` at the start of a pattern is `nothing to repeat`; a second quantifier
  (`a**`) is `multiple repeat`; `a{3,2}` is `min repeat greater than max
  repeat`; repeat numbers ≥ `MAXREPEAT (4294967295)` raise `OverflowError`;
  `a{4294967294}` compiles.
- Greedy/lazy priority is observable via backtracking: `(a|ab)+` on `"aab"`
  captures `a` for group 1 (last iteration), not `ab`; `(a?)*` on `"aa"`
  consumes both `a`s and leaves group 1 as `""` (one final empty iteration
  is allowed, then looping stops); lazy `(a?)*?` can stop with group 1
  `None`.
- Possessive variants (`a++`, `a*+`, `a?+`, `a{m,n}+`) are supported by
  CPython 3.11+ (observed AST `POSSESSIVE_REPEAT`).

### v0.1.0 support

Greedy and lazy `* + ? {m} {m,n} {m,} {,m} {,}`: **Yes**, including empty-body
progress rules and CPython's observed priority. Possessive quantifiers:
**Deferred** (`value: unsupported possessive quantifier`).

## 4. Anchors and boundary assertions (Category D)

### CPython parsing/behavior

- `^` matches at the start of the string; with `MULTILINE`, also immediately
  after `\n` (only `\n`, not `\r` alone; CRLF observed as `a\r` ending line).
- `$` matches at the end of the region; also before a final `\n` at the end of
  the region even without `MULTILINE` (`a$` matches `"a\n"` at `(0,1)`); with
  `MULTILINE`, also before any `\n`. `$` with `endpos=2` on `"a\nb"` matches
  `(0,1)`.
- `\A` matches only at position 0 (not at `pos > 0`); `\Z` matches only at the
  region end (including `endpos`), not before a trailing newline.
- `\b`/`\B` use word-character classification (`\w`); with ASCII flag they use
  ASCII word classification. When the match region is empty (`pos == endpos`,
  including an empty string), both `\b` and `\B` fail (verified). `\B` matches
  non-word/non-word positions in non-empty regions (e.g., spaces at each edge).
- An assertion of a capture group (e.g., `(?=(a))a`, `(?<=(a))b`) participates
  in groups/`lastindex`.

### v0.1.0 support

`^`, `$`, `\A`, `\Z`, `\b`, `\B`, `MULTILINE`, ASCII/Unicode boundary rules:
**Yes**. Exact empty-region boundary behavior and final-newline `$` behavior
are mandatory regression tests.

## 5. Groups, capturing, backreferences (Category E)

### CPython parsing/behavior

- `(...)` capturing group; `(?:...)` non-capturing; `(?P<name>...)` named
  capturing group; `(?P=name)` named backreference; `\1` numeric
  backreference; `(?#...)` comment.
- Groups are numbered left-to-right by opening parenthesis, including groups
  inside lookaround. `Pattern.groups` is the count; `Pattern.groupindex`
  maps names to numbers in insertion order. Named group names must be valid
  Unicode identifiers (e.g., `(?P<é>a)` accepted; `(?P<1a>a)`, `(?P<na me>a)`,
  `(?P<>a)` rejected); duplicate names error
  (`redefinition of group name ...`).
- Backreferences to open/unclosed groups error (`cannot refer to an open
  group`); references after a group closes are valid; references to unknown
  groups error. A backreference to an unmatched group fails the overall match.
- Captures inside repeated groups keep the last iteration's span/text; nested
  outer groups close last (`(?P<x>(?P<y>a))` on `"a"` has `lastindex=1`,
  `lastgroup="x"`, `groups=("a","a")`).
- Numeric `\1` parsing has octal/group-reference ambiguity: three octal digits
  can form an octal escape; rules follow `_parser._escape`/`parse_template`.
- Backreferences make a pattern non-regular (context-sensitive); automata
  cannot represent them without backtracking/state.

### v0.1.0 support

Capturing/non-capturing/named groups, numeric and named backreferences,
comment groups, group numbering, Unicode name validation, open-group/unknown
group errors, last-capture semantics: **Yes** (planned using generated XID
identifier tables: 667 start ranges / 775 continue ranges). Conditional groups
`(?(id/name)yes|no)` and atomic `(?>` groups: **Deferred**.

## 6. Alternation (Category F)

### CPython parsing/behavior

- `a|b|c` is leftmost-first ordered choice. CPython's parser collapses
  single-literal/character-class alternatives into a character class and
  extracts common prefixes as an optimization; observable matching is
  ordered alternation.
- Empty alternatives are allowed (`a|`, `|a`, `(a|)`); empty matches follow
  the must-advance iteration rule. `(?<=a)b|` compiles (observed).
- Alternation inside lookbehind requires all branches to have the same fixed
  width (`(?<=a|b)` accepted, `(?<=a|bc)` rejected).

### v0.1.0 support

Ordered alternation, empty alternatives, prefix/class optimizations optional:
**Yes**.

## 7. Lookaround (Category G)

### CPython parsing/behavior

- `(?=...)` positive lookahead, `(?!...)` negative lookahead;
  `(?<=...)` positive lookbehind, `(?<!...)` negative lookbehind.
- Lookahead does not consume input; captures inside it are retained on
  success (verified `(?=(a))a` gives group 1 `"a"`, `lastindex=1`).
- Lookbehind requires a fixed-width subpattern; variable-width (`a*`, `a|ab`)
  raises `look-behind requires fixed-width pattern`. Alternations with equal
  widths (`a|b`) are allowed. The lookbehind sees characters before `pos` as
  context (probed).
- Negative assertions discard captures made inside them.
- Backreferences within lookbehind have restrictions (referring to a group
  defined in the same lookbehind is rejected by CPython's
  `checklookbehindgroup`; see `_parser.py`).

### v0.1.0 support

Positive/negative lookahead and fixed-width lookbehind, capture retention,
width validation: **Yes** (High complexity; requires subprogram execution and
capture save/restore in the VM). Restrictions on groups defined/used inside
lookbehind will mirror CPython's observed rules.

## 8. Inline flags, comments, verbose mode (Category H)

### CPython parsing/behavior

- Global inline flags `(?aiLmsux)` at the start of the pattern; may be
  combined (`(?im)`). They modify `Pattern.flags` (verified `(?i)a` flags=34;
  `(?i)(?m)a` flags=42). Global flags after pattern content raise
  `global flags not at the start of the expression`. Global `-`/scoped syntax
  `(?i:...)` / `(?-i:...)` does not change `Pattern.flags`.
- Scoped flags `(?aiLmsux-imsx:...)`; `a`/`u` are type flags that cannot be
  turned off together with type conflicts; `L` is invalid with `str`;
  `ASCII|UNICODE` incompatible. `(?i-i:a)` is rejected
  (`flag turned on and off`).
- `(?x)`/`VERBOSE`: unescaped whitespace (` \t\n\r\v\f`) and `#` comments to
  newline are ignored outside character classes; escaped whitespace and `#`
  inside classes remain literal (verified).
- `(?#...)` comments are ignored; unterminated comment errors
  (`missing ), unterminated comment`).
- `(?P<name>...)`, `(?P=name)`, `(?=...)`, `(?!...)`, `(?<=...)`, `(?<!...)`
  are Python extensions; other `(?...)` forms error (`unknown extension ?...`).

### v0.1.0 support

Global/scoped flags `i m s x a u`, `-` scoping, comments, verbose mode:
**Yes**. `L`, `TEMPLATE`, `DEBUG`, unknown bits, and global flag errors follow
the error contract. Atomic `(?>...)`, conditional `(?(...)...)`, and
possessive syntax: **Deferred** (explicit deterministic errors).

## 9. Advanced constructs and edge cases (Category I)

### CPython parsing/behavior

- **Atomic groups** `(?>...)` and **possessive quantifiers** (`a++`, `a*+`,
  `a?+`, `a{m,n}+`): supported in CPython 3.11+; atomic group AST
  `ATOMIC_GROUP`, possessive AST `POSSESSIVE_REPEAT`; used to prevent
  backtracking into a subpattern. Numeric example probe: `a++a` on `"aaa"`
  returns no match, while `a+a` matches `"aaa"`.
- **Conditional groups** `(?(id/name)yes|no)`: match `yes` if the group
  participated, otherwise optional `no`; more than two branches is an error;
  invalid/unknown group references error; conditional references do not create
  capture groups.
- **Unicode escapes/names:** `\u`, `\U`, `\x`, `\N{NAME}`; invalid values
  error; `\N{EM DASH}` works in CPython (verified). CPython's `\N` depends on
  `unicodedata` names (143,041 named code points in this install).
- **Octal/backreference ambiguity:** `\0` and leading-zero forms are octal;
  `\1`..`\9` may be group references or octal depending on following digits;
  rules verified against CPython probes.
- **Character-class edge cases:** leading `]`, literal `-`, ranges;
  `[]`/`[^]` errors; nested-set-like sequences literal with FutureWarning;
  shorthand-range errors.
- **Case-insensitive subtleties:** `_EXTRA_CASES` (50 entries) and simple
  lowercase; backreferences compare lowercase (not full casefold);
  `(?i)ß` vs `ẞ`; `(?i)k` vs Kelvin sign; `(?i)s` vs long s; `(?i)i` vs dotted/
  dotless I; `(?i)[a-z]` matches extra cases. `(?a)` restricts to ASCII.
- **Empty-loop subtleties:** `(a?)*`, `(a*)*`, `(a?)+`, `(a?)*?`, `(a*)+`,
  `(a|)*`, `((a)*)*` capture/stop behavior observed (see probe results).
- **Pattern/compile limits:** nesting depth 200 succeeds, 500 raises
  `RecursionError`; 1,000 groups compile; 100,000-character literal pattern
  compiles; repeat values at `MAXREPEAT` error; `MAXGROUPS=1073741823`.
- **Replacement template:** `\1`, `\g<name>`, `\g<number>`, `\g<0>`, octal,
  `\a\b\f\n\r\t\v\\`; `\x` is a bad escape in replacement; unmatched groups
  expand empty; invalid group refs error; callable replacements are a Python
  callable feature.

### v0.1.0 decisions

- Atomic groups, possessive quantifiers, conditional groups, `\N{NAME}`:
  **Deferred** (deterministic `value:` errors; not silently reinterpreted).
- Unicode categories/case folding, class edge cases, empty-loop behavior,
  replacement template parsing: **Yes**.
- Bytes patterns/`re.escape(bytes)`: **Deferred** (String-only API).
- CPython's FutureWarnings for nested sets are not reproduced; evaluation
  matches observed 3.12.3 values. Python's warning/deprecation classes are not
  part of the v0.1.0 contract.

## 10. Syntax support matrix (summary)

| Category / construct | CPython 3.12.3 | Backtracking? | Automaton? | Capture state? | v0.1.0 | Difficulty |
|---|---|---|---|---|---|---|
| Literals | Match themselves | No | Yes | No | Yes | Low |
| Escapes `\a\b\f\n\r\t\v\\`, `\x`, `\u`, `\U`, octal | Supported; validation errors | No | Mostly (values) | No | Yes | Low–Medium |
| `\N{NAME}` | `unicodedata.lookup` | No | Yes with table | No | Deferred | Medium (table size) |
| Classes/ranges/negation | `[...]`, `[^...]`, ranges | No (set predicate) | Yes | No | Yes | Medium |
| Shortcuts `\d\D\s\S\w\W` | Unicode/ASCII categories | No | Yes | No | Yes | Medium (tables) |
| `.` / `DOTALL` | Any except `\n` / any | No | Yes | No | Yes | Low |
| Greedy quantifiers | Greedy with backtracking | Yes (priority) | Yes | No | Yes | Medium |
| Lazy quantifiers | Lazy with priority | Yes | Yes | No | Yes | Medium |
| `{,m}`, `{,}` | Observed `{0,m}`/`{0,}` | Yes | Yes | No | Yes | Medium |
| Possessive quantifiers | 3.11+ | Yes (cut) | No | No | Deferred | Medium |
| Alternation | Ordered leftmost-first | Yes (priority) | Yes | No | Yes | Medium |
| Anchors `^ $ \A \Z` | Position/lines; `$` final newline | No | Yes (position) | No | Yes | Medium |
| Word boundaries `\b \B` | Position/word class; empty-region fails | No | Yes (context) | No | Yes | Medium |
| Capturing/non-capturing groups | Numbering, `(?:...)` | Yes (capture) | Yes | Yes | Yes | Medium |
| Named groups `(?P<name>...)`, `(?P=name)` | Unicode identifiers, backref | Yes | Backref no | Yes | Yes | Medium–High |
| Numeric backrefs `\1` | Context-sensitive | Yes | No | Yes | Yes | High |
| Lookahead `(?=) (?! )` | Subpattern assertion | Yes | Not regular | Yes | Yes | High |
| Lookbehind `(?<=) (?<!)` | Fixed width only | Yes | Not regular | Yes | Yes | High |
| Inline/scoped flags | Global/scoped, `a/u/L` rules | No | Yes | No | Yes (except deferred flags) | Medium |
| Verbose/comments | `(?x)`, `(?#...)` | No | Yes | No | Yes | Low |
| Atomic `(?>...)` | 3.11+ | Yes (cut) | No | Yes | Deferred | Medium |
| Conditional group | Group-participation branch | Yes | No | Yes | Deferred | Medium |
| Replacement templates | `\g`, numeric, escapes | N/A | N/A | N/A | Yes (String repl) | Medium |
| Bytes patterns | CPython supports bytes `re` | Yes | Yes | Yes | Deferred | Medium |
| `LOCALE`, `TEMPLATE`, `DEBUG`, `Scanner`, `purge` | CPython features/deprecations | N/A | N/A | N/A | Deferred | Low–Medium |

## 11. Test requirements implied by the inventory

- Every **Yes** construct needs native AST/compiler/VM tests and Phase 3
  CPython differential cases, including the empty-match, lookaround capture,
  empty-loop, ASCII/Unicode, case-insensitive, class-edge, and replacement
  behaviors listed above.
- Every **Deferred** construct needs a deterministic rejection test
  (`value:` or documented category) and must not be silently reinterpreted as
  another construct. Differential harnesses should classify these as expected
  unsupported cases rather than matches.
- Phase 1's probe suite covers a cross-section of these cases; Phase 3 will
  expand into a versioned golden corpus and randomized/metamorphic campaigns
  as planned in [`TESTING_STRATEGY.md`](TESTING_STRATEGY.md).
