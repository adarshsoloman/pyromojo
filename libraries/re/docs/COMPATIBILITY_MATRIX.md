# Compatibility matrix — CPython 3.12.3 `re` vs proposed Mojo v0.1.0

Phase 1 design matrix. **No implementation exists yet; nothing in this file
is a claim of completed compatibility.** Rows record observed CPython 3.12.3
behavior, the proposed Mojo v0.1.0 support, implementation difficulty,
dependencies, compatibility impact, and deferred status/reason. Evidence and
probes are in [`RECONNAISSANCE.md`](RECONNAISSANCE.md) and
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json).

Support values:

- **Supported** — planned for v0.1.0 and intended to match observed CPython
  behavior within the documented API adaptation.
- **Adapted** — semantically covered with a Mojo-specific type/name/shape
  difference documented below.
- **Deferred** — not implemented in v0.1.0; must fail deterministically rather
  than silently behave differently.
- **Deviation** — intentionally different observable behavior (e.g., limits,
  errors, eager results).

## 1. Public API functions

| Feature | CPython 3.12.3 behavior | Proposed Mojo v0.1.0 support | Difficulty | Dependencies | Compatibility impact |
|---|---|---|---|---|---|
| `compile(pattern, flags=0)` | Returns cached `Pattern`; accepts `Pattern` with flags=0; `ValueError` for compiled+flags | **Supported** for `String` patterns; no global cache; `Pattern` input not accepted | Low | parser/compiler | Caching/identity and compiled-input fast path differ; observable results same |
| `search(pattern, string, flags=0)` | Leftmost match anywhere; returns a match or `None` | **Supported**; returns `Optional[Match]` | Medium | engine/Match | Same spans/groups; errors are Mojo categories |
| `match(pattern, string, flags=0)` | Anchored at string start; returns a match or `None` | **Adapted**: top-level function named `match_prefix` (Mojo 1.2.0 rejects top-level `def match`); `Pattern.match` method keeps the Python name | Low | engine | Name/deviation only; semantics preserved at start position |
| `fullmatch(pattern, string, flags=0)` | Requires entire region match | **Supported**; `Optional[Match]` | Medium | engine | Same semantics |
| `findall(pattern, string, flags=0)` | List of matches; dynamic shape: string list (0/1 groups) or tuple list (>1 groups); `''` for unmatched groups; includes empty matches | **Adapted**: uniform `List[List[String]]` (one inner list per match; `[whole]` for 0 groups, `[g1..gN]` otherwise; unmatched `""`); includes empty matches | Medium | engine/match | Result type is uniform, not Python's dynamic string/tuple shape |
| `finditer(pattern, string, flags=0)` | Lazy iterator of `Match`, includes empty matches | **Adapted**: eager `List[Match]`; same match sequence | Medium | engine/Match | Eagerness/memory differs; match order/content preserved |
| `split(pattern, string, maxsplit=0, flags=0)` | List of strings/`None`; includes capturing groups; `maxsplit=0` unlimited; negative `maxsplit` → no splits | **Adapted**: `List[Optional[String]]` (unmatched groups `None`; no groups → all strings); same maxsplit rules | Medium | engine/match | Container type explicit; semantics preserved |
| `sub(pattern, repl, string, count=0, flags=0)` | String replacement or Python callable; template `\1`, `\g<...>`, escapes/octal; `count=0` unlimited; negative count → no replacements; empty-match replacement | **Adapted**: `String` template only (callable deferred); same template semantics/count rules/empty-match progression | Medium–High | engine/replacement | Callable replacements unavailable; template behavior target |
| `subn(...)` | Returns `(new_string, count)` | **Supported**: returns `Tuple[String, Int]` | Medium | replacement | Same values |
| `escape(pattern)` | Escapes 24 ASCII characters from `_special_chars_map`; non-ASCII unchanged; accepts `str`/`bytes` | **Supported** for `String`; bytes deferred; exact map | Low | common | Bytes API differs; String behavior target |
| `purge()` | Clears global compile caches | **Deferred** (no global cache) | Low | — | Omitted; no global mutable state |
| `template(pattern, flags=0)` | Deprecated/undocumented template flag | **Deferred** | Low | — | Omitted/rejected |
| `Scanner` class | Legacy lexicon scanner using compiled branch pattern | **Deferred** | Medium | engine | Omitted |

## 2. Public constants, flags, and classes

| Feature | CPython 3.12.3 behavior | Proposed Mojo v0.1.0 | Difficulty | Compatibility impact |
|---|---|---|---|---|
| `NOFLAG` 0 | IntFlag 0 | **Supported** `Int` constant | Low | Same value |
| `IGNORECASE` 2 | Case-insensitive Unicode/ASCII | **Supported** | Medium | Unicode simple-lower + extras tables required |
| `MULTILINE` 8 | `^`/`$` line behavior | **Supported** | Medium | Same observed semantics |
| `DOTALL` 16 | `.` matches `\n` | **Supported** | Low | Same |
| `UNICODE` 32 | Implicit for `str` | **Supported**, implicit unless ASCII | Low | `Pattern.flags` target matches |
| `VERBOSE` 64 | Ignore whitespace/comments outside classes | **Supported** | Medium | Same |
| `ASCII` 256 | ASCII classes/boundaries/case folding | **Supported** | Medium | Same |
| `LOCALE` 4 | Invalid with `str` (`ValueError`) | **Deferred/exported constant**; rejected `value:` | Low | Same rejection for str; no locale support |
| `TEMPLATE` 1 / `T` | Deprecated/warning; template mode | **Deferred/exported**; rejected `value:` | Low | CPython accepts with warning; Mojo rejects deterministically |
| `DEBUG` 128 | Prints bytecode dump, returns Pattern | **Deferred/exported**; rejected `value:` | Low | CPython has side effect; Mojo rejects |
| Aliases `A,I,L,M,S,X,U,T` | Exposed in `__all__`/attributes | **Supported** as Int aliases | Low | Same numeric values |
| Unknown flag bits | Accepted/preserved by CPython | **Deviation**: rejected `value: unsupported flag bits` | Low | Deliberate deterministic configuration |
| `ASCII` combined with `UNICODE` | `ValueError` | **Supported**: rejected `value:` | Low | Same rejection, different error type |
| `RegexFlag` class | `IntFlag` with bitwise ops/str behavior | **Deferred** (Int constants) | Low | API type differs |
| `error` exception class/attrs | `re.error(msg, pattern, pos, lineno, colno)` | **Deviation**: Mojo `Error` text with category/position; no exception class attrs | Low | Error class identity differs; deterministic contract |
| `Pattern` attributes/methods | `pattern, flags, groups, groupindex`; `search, match, fullmatch, findall, finditer, split, sub, subn, scanner` | **Supported** planned: attributes and methods except `scanner` **Deferred** | Medium | `Pattern.flags`/groups/groupindex target |
| `Match` attributes/methods | `group, groups, groupdict, start, end, span, regs, expand, lastindex, lastgroup, pos, endpos, string, re, __getitem__` | **Supported** planned: group/groups/groupdict/start/end/span/regs/expand/lastindex/lastgroup/pos/endpos; **Deferred**: `string`, `re`, `__getitem__`, multi-arg `group`, `groups(default=...)` | Medium | Owned Match avoids dangling refs; several Python attributes omitted |
| `Match.group` unmatched | returns `None` | **Adapted**: returns `Optional[String]` | Low | Explicit optional |
| `Match.start/end/span` unmatched | `-1` / `(-1,-1)` | **Supported**: `-1` / `(-1,-1)` | Low | Same |
| `lastindex`/`lastgroup` | `None` when no matched group / unnamed | **Adapted**: `-1` int for `lastindex`; `Optional[String]` for `lastgroup` | Low | Sentinel difference for no group |
| `Match.pos`/`endpos` | Clamped search bounds | **Supported** stored ints | Low | Same values |
| `Match.string`/`re` | Reference input/Pattern | **Deferred** | Medium | Ownership/size simplification; Match is self-contained |
| `findall`/`finditer` pos/endpos | Pattern methods accept `(string, pos=0, endpos=maxsize)` | **Supported** Pattern methods; top-level functions keep Python signature | Medium | Same behavior for Pattern methods |

## 3. Regex syntax and matching semantics

| Feature | CPython 3.12.3 behavior (observed) | Proposed v0.1.0 | Difficulty | Dependencies | Deferred/impact |
|---|---|---|---|---|---|
| Literals, escaped punctuation | Match themselves; backslash non-ASCII literal | **Supported** | Low | parser/compiler | Target |
| Standard escapes `\a\b\f\n\r\t\v\\` | Control chars; `\b` backspace in class | **Supported** | Low | parser | Target |
| `\xHH`, `\uHHHH`, `\UHHHHHHHH` | Validated codepoints | **Supported** | Low–Medium | unicode | Range/surrogate validation |
| Octal escapes | `\0`, `\0oo`, `\ooo`; ≤ 0o377 | **Supported** | Medium | parser | Ambiguity rules mirrored |
| `\N{NAME}` | Unicode name lookup (`unicodedata`) | **Deferred** | Medium | Unicode name table (143,041 names) | Rejected `value:` |
| Character classes/ranges/negation | `[...]`, `[^...]`, leading `]`, literal `-`; empty class errors | **Supported** | Medium | unicode/parser | Target |
| Class shorthands `\d\D\s\S\w\W` | Unicode categories default; ASCII with `(?a)` | **Supported** | Medium | unicode tables (748/64/10 ranges) | Target |
| `.` / `DOTALL` | Any except `\n` / any | **Supported** | Low | engine | Target |
| Greedy quantifiers `* + ? {m} {m,n} {m,} {,m} {,}` | Greedy priority; empty-body progress; malformed brace literals | **Supported** | Medium | compiler/VM | Target including `{,m}`/`{,}` |
| Lazy quantifiers `*? +? ?? {m,n}?` | Lazy priority; `(a?)*?` can leave group unmatched | **Supported** | Medium | compiler/VM | Target |
| Possessive quantifiers `a++` etc. | 3.11+; no backtrack into repeat | **Deferred** | Medium | VM cut | Rejected `value:` |
| Alternation (vertical bar) | Ordered leftmost-first; empty alternatives allowed | **Supported** | Medium | compiler/VM | Target |
| `^` `$` `\A` `\Z` | `^`/`$` line/string semantics; `$` final newline; `\Z` end only; `pos`/`endpos` interaction | **Supported** | Medium | VM | Target |
| `\b` `\B` | Word boundary; empty region never matches; Unicode/ASCII word classes | **Supported** | Medium | unicode/VM | Target |
| Capturing/non-capturing groups | Numbering, captures, last iteration | **Supported** | Medium | parser/VM | Target |
| Named groups `(?P<name>...)`, `(?P=name)` | Unicode identifier validation; duplicate/unknown errors | **Supported** | Medium–High | unicode XID tables | Target |
| Numeric backrefs `\1` | Context-sensitive comparison; unmatched fails | **Supported** | High | parser/VM | Target |
| Comment group `(?#...)` | Ignored; unterminated error | **Supported** | Low | parser | Target |
| Lookahead `(?=) (?! )` | Assertion; captures retained/discarded | **Supported** | High | VM | Target |
| Lookbehind `(?<=) (?<!)` | Fixed width only; captures in lookbehind retained; `pos` context | **Supported** | High | VM/width analysis | Variable-width error target |
| Inline global flags `(?aimsux)` | At pattern start only; OR into `Pattern.flags` | **Supported** | Medium | parser | `L` rejected; global-after-content error |
| Scoped flags `(?imsx-imsx:...)` | Scoped; type flags rules | **Supported** | Medium | parser | Target |
| Verbose mode `(?x)` | Whitespace/comments ignored outside classes | **Supported** | Medium | tokenizer/parser | Target |
| Atomic group `(?>...)` | 3.11+; prevents backtracking | **Deferred** | Medium | VM cut | Rejected `value:` |
| Conditional group (`(?(id/name)...)`) | Branch on group participation | **Deferred** | Medium | VM | Rejected `value:` |
| Empty-body loops | `(a?)*` captures `''`; stops; lazy variants differ | **Supported** | High | compiler/VM | Must match probe cases |
| Empty-match iteration | Must-advance rule; empty-alternative and alternation examples from probes | **Supported** | High | engine iteration | Target |
| Replacement templates | `\g`, numeric, octal, standard escapes; unmatched → `""`; `\x` bad escape | **Supported** (String repl) | Medium | replacement | Callable deferred |
| Callable replacement | Python callable gets Match | **Deferred** | Low | — | No Python callable in Mojo |
| Unicode categories | `\d`=isdecimal, `\w`=isalnum/underscore, `\s`=isspace | **Supported** | Medium | generated tables | Target |
| Unicode case-insensitive | Simple lowercase + 50 extra cases; ASCII restricted | **Supported** | Medium–High | generated tables | Target; backrefs compare lowercase |
| Bytes patterns | CPython supports `bytes` regex | **Deferred** | Medium | — | Public API String-only |
| `LOCALE` mode | Invalid for str, locale-dependent for bytes | **Deferred** | Medium | locale | Rejected value |
| `TEMPLATE` mode | Deprecated | **Deferred** | Low | — | Rejected value |
| `DEBUG` mode | Prints bytecode dump | **Deferred** | Low | — | Rejected value |
| `Scanner` | Legacy lexicon | **Deferred** | Medium | engine | Omitted |
| Pattern nesting | 200 OK; 500 `RecursionError` (observed) | **Deviation**: deterministic limit 256, `limit:` error | Low | parser | Stricter than CPython for deep nesting |
| Repeat limits | Valid max 4294967294; `>=MAXREPEAT` overflow | **Supported** with deterministic `limit:` | Low | parser/compiler | Error type differs |
| Group limits | CPython MAXGROUPS 1,073,741,823; 1,000 groups OK | **Deviation**: 65,535 groups cap, `limit:` | Low | parser/VM | Lower cap for bounded capture memory |
| Pattern length | 100,000 literal chars compiles | **Deviation**: 1,048,576 code-point cap, `limit:` | Low | parser | High cap; documented limit |
| Catastrophic backtracking | Can run exponential time (observed timings; no built-in budget) | **Deviation**: `MAX_MATCH_STEPS` budget → `limit:` | Medium | VM | Pathological patterns fail deterministically instead of running unbounded |
| Error categories/messages | `re.error`/`ValueError`/`OverflowError`/`RecursionError`/`IndexError` and exact messages | **Deviation**: Mojo `Error` with `parse:`/`value:`/`limit:`/`size:` prefixes and diagnostics; no exception classes/attrs | Low–Medium | common | Documented contract; differential compares acceptance/category, not Python messages |
| Warnings (nested sets, template deprecation) | `FutureWarning`/`DeprecationWarning` | **Deviation**: no warning mechanism; literal evaluation matches 3.12.3 | Low | — | Warnings not part of v0.1.0 contract |

## 4. Intentional API adaptations (summary)

1. **`match_prefix` top-level name** because Mojo 1.2.0 rejects top-level
   `def match`; `Pattern.match` keeps the Python method name.
2. **Uniform `findall` return** `List[List[String]]` instead of Python's
   dynamic string/tuple shapes.
3. **Eager `finditer`** returning `List[Match]` instead of a lazy iterator.
4. **`split` returns `List[Optional[String]]`** to represent unmatched
   capturing groups as `None`.
5. **`Match` owns captured text/spans**; omits `.string`, `.re`, `__getitem__`,
   multi-arg `group`, and `groups(default=...)`.
6. **`lastindex` uses `-1`** for "none"; `lastgroup` is `Optional[String]`.
7. **`endpos` sentinel `-1`** means end of string on `Pattern` methods (Python
   uses `sys.maxsize`); clamping behavior matches observed CPython.
8. **No global cache/purge**, no `Scanner`, no `template`, no `RegexFlag` type.
9. **String-only API**; bytes patterns and callable replacements deferred.
10. **Deterministic `Error` categories** for all failures.

## 5. What Phase 3 must verify

- Exact spans, matched text, groups, groupdict, regs, lastindex/lastgroup, pos/
  endpos for supported patterns/operations against CPython 3.12.3.
- Empty-match progression for `findall`/`finditer`/`split`/`sub`/`subn`.
- Unicode classes/case folding across scripts, astral codepoints, combining
  marks, and ASCII-vs-Unicode flags.
- Lookahead/lookbehind captures and width errors; backreference semantics.
- Empty-loop behavior (`(a?)*`, `(a?)*?`, nested loops).
- Error acceptance/rejection boundaries and documented Mojo error categories.
- Deferred features produce deterministic rejection, not silent different
  behavior.
- Resource guards (pattern/group/nesting/step/output limits) at small
  configurable boundaries without allocating 1 GiB buffers.
- This matrix must be updated with measured Phase 3 results; no row should be
  marked verified based on Phase 1 probes alone.
