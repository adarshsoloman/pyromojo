# Compatibility matrix — CPython 3.12.3 `re` vs Mojo v0.1.0

Phase 1 design matrix, updated with Phase 3 measured validation. The original
design rows (Sections 1–5) are preserved as design rationale; Section 6 records
the Phase 3 measured results. Measured compatibility is scoped to the tested
inputs described in [`PHASE_3_COMPATIBILITY_REPORT.md`](PHASE_3_COMPATIBILITY_REPORT.md)
and [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md).

**Validated claim:** validated compatibility with the tested CPython 3.12.3
behavior within the explicitly documented v0.1.0 scope. This is not full
Python standard-library `re` compatibility. Evidence and Phase 1 probes are in
[`RECONNAISSANCE.md`](RECONNAISSANCE.md) and
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json);
Phase 3 evidence is in `libraries/re/tests/python/` and
`libraries/re/tests/reports/phase3_results.json`.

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
| Unicode case-insensitive | Simple lowercase + 56 extra-case pairs; ASCII restricted | **Supported** | Medium–High | generated tables | Target; backrefs compare lowercase |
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
| Error categories/messages | `re.error`/`ValueError`/`OverflowError`/`RecursionError`/`IndexError` and exact messages | **Deviation**: Mojo `Error` with deterministic `pattern:`/`parse:`/`compile:`/`match:`/`limit:`/`replacement:`/`value:`/`size:` prefixes (see `ERRORS.md`); no exception classes/attrs | Low–Medium | common | Documented contract; differential compares acceptance/category, not Python messages |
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

## 6. Measured Phase 3 results (CPython 3.12.3 oracle)

All counts below are from actual Phase 3 runs on 2026-12-27 with pinned Mojo
1.2.0 (`2016d0cd`), CPython `/usr/bin/python3.12` 3.12.3 (`re` 2.2.1,
Unicode 15.0.0), driver Python 3.13.14, Ruff 0.17.4. Machine-readable results:
[`../tests/reports/phase3_results.json`](../tests/reports/phase3_results.json).

### Suite totals

| Validation dimension | Cases / operations | Passed | Failed | Notes |
|---|---:|---:|---:|---|
| Golden corpus (`golden/*.jsonl`) | 1,306 cases | 1,306 | 0 | 9 files; CPython-derived expected values; drift check byte-for-byte |
| Live differential API validation | 392 operations | 392 | 0 | Every public operation; Pattern and top-level variants |
| Unicode matrix differential | 19,232 operations | 19,232 | 0 | 2,709 boundary codepoints × 6 class patterns + all 1,433 lower pairs and 56 extra pairs |
| Differential operations total | 19,624 | 19,624 | 0 | API + Unicode matrix |
| Randomized differential | 4,134 operations | 4,134 | 0 | 3 seeds; 216 patterns; 38 inputs/seed; accepted 4,134, rejected 0, oracle errors 0 |
| Metamorphic properties | 730 checks | 730 | 0 | 7 properties; 1,131 CLI operations |
| Adversarial / resource limits | 57 cases | 57 | 0 | Budget 11, limits 10, malformed 27, output guard 5, long input 2, nested assertions 2 |
| Unicode table integrity | 10 tables | 1 check | 0 | 71,306 bytes generated deterministically; byte-for-byte match; Unicode 15.0.0 / CPython 3.12.3 metadata |
| Native Mojo tests | 41 tests | 41 | 0 | 7 native modules |
| Python pytest tests | 14 tests | 14 | 0 | 5 smoke + 9 Phase 3 test functions |

### Compatibility matrix (measured)

Rows aggregate the dedicated cases from the named suites; counts overlap where
a feature is exercised by multiple suites (for example captures are also
observed through finditer). Every listed row has zero failures.

| Feature | Scope | Cases tested | Passed | Failed | Status | Notes |
|---|---|---:|---:|---:|---|---|
| Pattern compilation and metadata | Supported | 307 | 307 | 0 | Verified | 47 golden patterns + 44 differential compile + 216 randomized compile; groups, flags, groupindex, inline/scoped flags; CPython cache/identity not in scope |
| Basic matching, quantifiers, anchors, boundaries | Supported | 1,796 | 1,796 | 0 | Verified | 210 golden matching + 125 differential search/match_prefix/fullmatch/match + 1,461 randomized matching ops; greedy/lazy/braces/empty loops/regions/anchors |
| Captures, groups, backreferences, lookaround, accessors | Supported | 124 | 124 | 0 | Verified | 68 golden captures + 42 differential finditer + 6 group_named + 8 group_index; repeated/nested/unmatched captures, positive/negative assertions, capture retention/rollback |
| Iteration (`findall` / `finditer`) | Adapted | 1,070 | 1,070 | 0 | Verified | 42+42 differential API + 476+510 randomized; empty-match must-advance, pos/endpos, uniform findall shape, eager finditer |
| Splitting | Adapted | 577 | 577 | 0 | Verified | 50 golden + 34 differential + 493 randomized; capturing separators, unmatched None, maxsplit including negative, empty matches |
| Replacement, substitution, expansion | Adapted | 1,142 | 1,142 | 0 | Verified | 109 golden replacement + 37+37+11 differential sub/subn/expand + 470+478 randomized; numeric/named/whole/octal/unknown escapes, counts, zero-width, Unicode |
| Flags, scoped inline flags, verbose | Supported | 79 | 79 | 0 | Verified | 79 golden flags-focused cases plus flag combinations in compile/randomized suites; ASCII/IGNORECASE/MULTILINE/DOTALL/VERBOSE, scoped and global flags, comments/whitespace |
| Error handling and malformed inputs | Adapted | 136 | 136 | 0 | Verified | 109 golden errors + 27 adversarial malformed; category prefixes compared, not CPython exception classes/messages; 84 parse, 12 replacement, 9 value, 2 limit, 1 domain override, 1 inline-category override |
| Unsupported/deferred syntax and flags | Correctly rejected | 23 | 23 | 0 | Verified | All rejected with documented `value:` category and feature-reason substring; CPython accepted 17 and rejected 6; absent APIs listed below |
| Unicode classes, case folding, boundaries | Supported | 19,843 | 19,843 | 0 | Verified | 611 golden Unicode + 19,232 Unicode matrix; `\d`/`\w`/`\s`, ASCII mode, boundaries, ranges, simple-lower/extra-case pairs, astral/combining/NUL; exhaustive per-codepoint classification beyond boundary sampling not run |
| Unicode generated tables integrity | Supported | 1 | 1 | 0 | Verified | Generator deterministic; checked-in `unicode_tables.mojo` byte-for-byte identical; metadata Unicode 15.0.0 / CPython 3.12.3; 10 tables |
| Resource limits, step budget, output guard | Deviation (bounded) | 57 | 57 | 0 | Verified | Python adversarial suite plus 5 native security tests; pattern/group/nesting/quantifier limits, shared step budget via internal seam, output byte guard arithmetic, malformed bytecode; no ReDoS immunity claimed |

### Supported but with known differences

These are intentional, documented v0.1.0 differences, not test failures:

- Top-level `match_prefix` (Python `re.match`); `Pattern.match` keeps the
  method name.
- `endpos = -1` is the end-of-string sentinel (documented adapter); other
  clamping follows observed CPython behavior.
- `findall` returns uniform `List[List[String]]`; `finditer` returns an eager
  `List[Match]`; `split` returns `List[Optional[String]]`.
- `Match.lastindex` is `Int` (`-1` for none); `lastgroup` is
  `Optional[String]`; `Match` owns captured text and omits `.string`, `.re`,
  `__getitem__`, multi-argument `group`, and `groups(default=...)`;
  `group_named` provides named lookup.
- Errors are Mojo `Error` values with deterministic category prefixes; Python
  exception classes/messages, `re.error` attributes, warning emission, exact
  message text, and `pattern:`/`compile:`/`match:` category split are not
  reproduced.
- Deterministic resource limits (`MAX_PATTERN_CODEPOINTS`, `MAX_GROUPS`,
  `MAX_NESTING_DEPTH`, `MAX_MATCH_STEPS`, `MAX_OUTPUT_BYTES`, repeat bounds)
  replace CPython's unbounded/overflow/RecursionError behavior.
- Lone surrogates (`\uD800`) are rejected with `parse: invalid Unicode code
  point` because a Mojo `String` is valid UTF-8; CPython `str` can hold them.
- Inline `a`/`u` removal uses the documented `value:` category (CPython raises
  `re.error`); deferred possessive syntax is rejected with `value:` before
  trailing-quantifier syntax validation.
- Simple case folding plus CPython `_EXTRA_CASES` is supported; full
  multi-codepoint `casefold()` is not. `\N{name}` named escapes, atomic groups,
  possessive quantifiers, conditional groups, `LOCALE`/`TEMPLATE`/`DEBUG`,
  bytes patterns, `Scanner`, `Pattern.scanner`, `purge`, `template`,
  `RegexFlag`, callable replacements, and global caching are deferred/absent.

### Defects

No in-scope production defects remained after Phase 3 validation. Three
initial golden-generation mismatches were classified as documented
scope/category differences (lone surrogate domain, inline `a`/`u` category,
and deferred possessive precedence) and recorded explicitly in the corpus;
they were not production implementation bugs. Production package files were
not modified in Phase 3.

### Untested / boundary of evidence

- Exhaustive classification of every Unicode codepoint (1,114,112) was not run;
  evidence uses all generated table range boundaries (±1), every lower/extra
  case pair, curated cases, and randomized Unicode inputs.
- Exact CPython exception messages, warning behavior, error attributes, and
  exception classes are intentionally not compared.
- Deferred APIs that are absent from the Mojo package (bytes patterns,
  `Scanner`, `purge`, `template`, `RegexFlag`, callable replacements, deferred
  `Match`/`Pattern` members) cannot be invoked through the public API; absence
  and source export list were reviewed, not differential execution.
- Resource limits use the Mojo contract and an internal small-budget seam;
  CPython equivalents (unbounded backtracking, `OverflowError`, `RecursionError`)
  are not treated as matching behavior. No 1 GiB allocation stress test was run.
- Malformed bytecode / checked-arithmetic invariants are covered by native
  tests; malformed bytecode is not reachable through the public API.
- Performance benchmarking and optimization are Phase 5 work and were not
  performed.

## 7. Phase 4 review update (post-Phase 3)

Phase 4 reviewed the implementation and test infrastructure without changing
the approved v0.1.0 scope or the measured Phase 3 results above. One additional
in-scope lookup defect was found and fixed: `Match.group_named("")` previously
returned the first unnamed group because the name list uses `""` as the
unnamed sentinel; it now raises `value: no such group`, matching the unknown
name contract and CPython's `IndexError` category. Regression coverage was
added in native and Python tests.

Defense-in-depth hardening (malformed internal `Program` validation/runtime
guards) and a pattern-limit allocation-order fix were also applied; they do
not change observable behavior for compiler-generated patterns. Oracle tooling
now enforces the pinned CPython 3.12.3 interpreter. The Phase 1 tables above
were corrected for the actual 56 extra-case pairs and the full error-category
list; see [`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md) and
[`PHASE_4_REPORT.md`](PHASE_4_REPORT.md).
