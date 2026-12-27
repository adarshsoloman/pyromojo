# Phase 3 Compatibility Report — `mojo_re` v0.1.0 vs CPython 3.12.3

**Status:** Phase 3 — CPython Differential Testing & Compatibility Validation complete.
**Release under validation:** `re-v0.1.0` (library `re`, package `mojo_re`).
**Behavioral oracle:** `/usr/bin/python3.12` — CPython 3.12.3 (`re` 2.2.1,
Unicode 15.0.0).
**Compiler:** pinned Mojo 1.2.0 (`2016d0cd`).
**Driver Python:** `.venv/bin/python` — 3.13.14 (orchestration and JSON
comparison only; never the oracle).

**Validated compatibility claim:** validated compatibility with the tested
CPython 3.12.3 behavior within the explicitly documented v0.1.0 scope. This is
**not** a claim of full Python standard-library `re` compatibility. Deferred
features are listed in Section C and are rejected deterministically.

Measured suite totals are recorded in
[`../tests/reports/phase3_results.json`](../tests/reports/phase3_results.json).
All counts below come from actual Phase 3 runs on 2026-12-27.

---

## 1. Suite totals

| Validation dimension | Cases / operations | Passed | Failed | Notes |
|---|---:|---:|---:|---|
| Golden corpus (`tests/python/golden/*.jsonl`) | 1,306 cases | 1,306 | 0 | 9 files; expected values generated from CPython 3.12.3; drift check byte-for-byte; `patterns` 47, `matching` 210, `captures` 68, `unicode` 611, `replacement` 109, `splitting` 50, `flags` 79, `errors` 109, `unsupported` 23 |
| Live differential API validation | 392 operations | 392 | 0 | Every implemented public operation, Pattern and top-level variants |
| Unicode matrix differential | 19,232 operations | 19,232 | 0 | 2,709 boundary codepoints × 6 patterns + all 1,433 lower pairs and 56 extra pairs in both directions |
| Differential operations total | 19,624 | 19,624 | 0 | API + Unicode matrix |
| Randomized differential | 4,134 operations | 4,134 | 0 | 3 fixed seeds; 216 patterns; 114 input strings; 0 oracle-rejected, 0 oracle errors |
| Metamorphic properties | 730 checks | 730 | 0 | 7 properties; 1,131 CLI operations |
| Adversarial / resource limits | 57 cases | 57 | 0 | Budget 11, limits 10, malformed 27, output guard 5, long input 2, nested assertions 2 |
| Unicode table integrity | 10 tables | 1 check | 0 | 71,306 bytes deterministic; byte-for-byte match with `unicode_tables.mojo`; Unicode 15.0.0 / CPython 3.12.3 |
| Native Mojo tests | 41 tests | 41 | 0 | 7 native test modules |
| Python pytest tests | 14 tests | 14 | 0 | 5 smoke + 9 Phase 3 test wrappers |

Other reported totals: production defects found in Phase 3 **0**; production
defects fixed in Phase 3 **0**; remaining mismatches **0**; unsupported cases
correctly rejected **23**; oracle failures **0**.

Reproduction:

```bash
# Golden corpus drift check (must run under the pinned oracle)
/usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --check

# All Phase 3 suites + machine-readable report (driver Python 3.13)
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/python/run_phase3.py

# Native tests + Phase 3 suites + pytest wrappers
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py
```

---

## 2. A. Supported and verified

Features within the approved v0.1.0 scope that passed differential testing
against CPython 3.12.3:

- **Pattern compilation and metadata:** valid and invalid patterns, group
  counts, group numbering, named-group mappings (`groupindex` equivalent),
  inline and scoped flags, verbose mode, metadata accessors; CPython's internal
  pattern cache and object identity are not in scope.
- **Core matching:** literals, escaped literals, dot, character classes,
  ranges, negated classes, common escapes, alternation, concatenation,
  grouping, anchors (`^`, `$`, `\A`, `\Z`), word boundaries (`\b`, `\B`).
- **Quantifiers:** `*`, `+`, `?`, `{m}`, `{m,n}`, `{m,}`; greedy and lazy
  variants; nested repetition; empty-body loop progress.
- **Groups and captures:** capturing, non-capturing, named, optional, repeated,
  nested, unmatched captures; numbered and named backreferences; capture
  retention and rollback on backtracking.
- **Assertions:** positive/negative lookahead, positive/negative fixed-width
  lookbehind, nested assertions, captures inside assertions.
- **Flags:** `ASCII`, `IGNORECASE`, `MULTILINE`, `DOTALL`, `VERBOSE`, scoped
  inline flags, comments and whitespace handling.
- **Operations:** `compile`, `search`, `match`, `match_prefix`, `fullmatch`,
  `findall`, `finditer`, `split`, `sub`, `subn`, `escape`, Match accessors
  (`group`, `group_named`, `groups`, `groupdict`, `start`, `end`, `span`,
  `regs`, `expand`, `lastindex`, `lastgroup`, `pos`, `endpos`, group index
  lookup).
- **Regions and positions:** `pos`/`endpos` handling, clamping, empty regions,
  anchors at region boundaries, zero-width and adjacent empty matches, iteration
  advancement.
- **Unicode:** `\d`, `\w`, `\s`, word boundaries, ranges, negated classes,
  ASCII-mode differences, simple case folding plus CPython `_EXTRA_CASES`,
  combining characters, non-ASCII digits and whitespace, line separators,
  non-BMP/astral characters, embedded NUL.
- **Error handling within contract:** deterministic `pattern:`, `parse:`,
  `compile:`, `match:`, `limit:`, `replacement:`, and `value:` category
  prefixes; malformed patterns, classes, ranges, escapes, quantifiers, inline
  flags, group references, and replacement templates rejected deterministically.
- **Unsupported/deferred syntax:** deterministically rejected with the
  documented `value:` category and a feature-reason substring (Section C).
- **Resource limits:** pattern codepoint, group count, nesting depth, quantifier
  bounds, shared matching-step budget, checked output-byte guard; verified by
  the Python adversarial suite and native security tests. No ReDoS immunity is
  claimed.

---

## 3. B. Supported with known differences

These are intentional, documented v0.1.0 contract adaptations, not test
failures. No observable spans, groups, text, counts, splits, substitutions, or
other result values are normalized away; only the explicitly listed adapters
exist.

| Area | Mojo v0.1.0 contract | CPython 3.12.3 behavior |
|---|---|---|
| Top-level match | `match_prefix`; `Pattern.match` keeps the method name | `re.match` and `Pattern.match` |
| End position sentinel | `endpos = -1` means end of string | omitted argument means end of string |
| `findall` return shape | Uniform `List[List[String]]`: one row per match, groups as row entries, `""` for unmatched groups | `list[str]` when 0/1 group; `list[tuple]` with `None` for unmatched |
| `finditer` | Returns an eager `List[Match]` | Returns a lazy iterator |
| `split` return type | `List[Optional[String]]`; unmatched captures surface as absent/`None` | `list[str \| None]` |
| `Match.lastindex` | `Int` (`-1` for none) | `int \| None` |
| `Match` ownership and members | Owns captured text; `group_named` for named access; omits `.string`, `.re`, `__getitem__`, multi-argument `group`, `groups(default=...)` | Python `re.Match` exposes those members |
| Errors | Mojo `Error` values with deterministic category prefixes; exact exception classes, messages, attributes, warning emission, and the `pattern:`/`compile:`/`match:` split are not reproduced | Python exception classes (`re.error`, `ValueError`, etc.) with messages |
| Limits | Deterministic `MAX_PATTERN_CODEPOINTS`, `MAX_GROUPS`, `MAX_NESTING_DEPTH`, `MAX_MATCH_STEPS`, `MAX_OUTPUT_BYTES`, repeat bounds | Unbounded execution; `OverflowError`/`RecursionError`/memory-dependent behavior |
| Lone surrogates | Rejected with `parse: invalid Unicode code point` because Mojo `String` is valid UTF-8 | `str` can hold lone surrogates |
| Inline `a`/`u` removal | `value: inline flags 'a' and 'u' cannot be turned off` | `re.error` (bad inline flags) |
| Deferred possessive precedence | `value: unsupported possessive quantifier` before trailing-quantifier syntax validation | Parses possessive then reports trailing syntax error |
| Case folding | Simple lowercase mapping plus CPython `_EXTRA_CASES` | Same simple mapping, but additionally full multi-codepoint `casefold()` behavior in some contexts is not reproduced |
| Inline/compile errors | Some parse errors use deterministic categories per `ERRORS.md` | Python `re.error` with positional messages |

Additional documented behavior notes:

- `pos`/`endpos` are clamped to `[0, len]`; `endpos < pos` yields no match or
  empty results consistently with the documented adapter.
- `groupdict` ordering is deterministic for the compiled pattern.
- Errors include useful context without nondeterministic output.

---

## 4. C. Unsupported and correctly rejected

Deferred Phase 1 features remain absent and are rejected deterministically
(`value:` category with a feature-reason substring). The golden corpus records
23 such cases in `unsupported.jsonl`; **23/23 were rejected as documented**.
CPython 3.12.3 accepted 17 of these input forms and rejected 6, so Mojo's
rejection is an intentional scope boundary, not silent acceptance or accidental
rejection.

Deferred syntax and flags:

- `\N{name}` named Unicode escapes.
- Atomic groups `(?>...)`.
- Possessive quantifiers (`*+`, `++`, `?+`, `{m,n}+`).
- Conditional groups `(?(id/name)yes|no)`.
- `LOCALE`, `TEMPLATE`, and `DEBUG` flags.
- Bytes patterns and bytes operations.

Deferred APIs and members:

- `re.Scanner` / `Pattern.scanner`.
- `re.purge`.
- `Pattern.template`.
- `RegexFlag` enum type.
- Callable replacement functions in `sub`/`subn` (templates only).
- Deferred `Match`/`Pattern` attributes and Python-specific indexing behavior.
- Global pattern caching.

Also absent by scope: full multi-codepoint `casefold()` matching and lone
surrogate acceptance (a valid-UTF-8 `String` domain choice).

---

## 5. D. Defects

**No in-scope production compatibility defects remain after Phase 3
validation.**

Three mismatches were encountered during initial golden generation. Each was
analyzed against the Phase 1 approved contract and classified as a documented
scope, domain, or error-category difference, not an implementation bug. They
are recorded explicitly in the golden corpus with `expected_error_override` and
notes, retaining CPython's observed `oracle_accepts`/error details:

1. `\uD800` lone surrogate — CPython `str` accepts it; Mojo `String` is valid
   UTF-8 and raises `parse: invalid Unicode code point` (`errors_0081`).
2. `(?a-u:a)` — CPython raises `re.error`; Mojo raises the documented
   `value: inline flags 'a' and 'u' cannot be turned off`.
3. `a+++` — CPython parses the possessive quantifier then reports a trailing
   syntax error; Mojo rejects the deferred possessive construct first with
   `value: unsupported possessive quantifier`.

No expected values were rewritten to hide production mismatches. Production
implementation files under `libraries/re/mojo/mojo_re/` were **not modified**
during Phase 3. Phase 2 had fixed two real implementation bugs (nested
assertion table index; replacement backslash on unknown escapes), each with
native regression tests; those fixes remain in place and are validated here.

---

## 6. E. Untested — boundary of evidence

The following are not claimed as verified by Phase 3:

- **Exhaustive per-codepoint Unicode classification.** The full Unicode space
  (1,114,112 codepoints) was not iterated. Evidence covers all generated table
  range boundaries (±1 codepoint), all 1,433 lowercase pairs and 56 extra-case
  pairs in both directions, 611 curated golden Unicode cases, and randomized
  Unicode inputs.
- **Exact CPython exception classes, messages, warning emission, and error
  attributes.** Only category prefixes and documented overrides are compared by
  contract.
- **Absent/deferred APIs through differential execution.** APIs that do not
  exist in the Mojo package (for example bytes patterns, `Scanner`, `purge`,
  `template`, `RegexFlag`, callable replacements, and deferred `Match`/`Pattern`
  members) cannot be invoked through the public surface; their absence and the
  module export list were reviewed, not differentially executed.
- **Resource-limit equivalents in CPython.** CPython has unbounded backtracking
  and raises `OverflowError`/`RecursionError` in places where Mojo applies
  deterministic `limit:` errors. These are contract differences, not compared
  as matching behavior. No 1 GiB allocation stress test was run; output-guard
  arithmetic is validated through the checked append seam.
- **Wall-clock security behavior.** Budget exhaustion is validated through a
  deterministic step counter and internal small-budget seam, not timing.
- **Malformed bytecode reachability.** Native tests cover malformed-bytecode
  invariants; malformed bytecode is not reachable through the public API.
- **Performance.** Benchmarking and optimization are Phase 5 work and were not
  performed in Phase 3.

---

## 7. Compatibility matrix (measured)

Rows aggregate dedicated cases from the named suites; counts overlap where a
feature is exercised by multiple suites (for example captures are also observed
through `finditer`). Every listed row has zero failures.

| Feature | Scope | Cases tested | Passed | Failed | Status | Notes |
|---|---|---:|---:|---:|---|---|
| Pattern compilation and metadata | Supported | 307 | 307 | 0 | Verified | 47 golden patterns + 44 differential compile + 216 randomized compile; groups, flags, groupindex, inline/scoped flags; CPython cache/identity not in scope |
| Basic matching, quantifiers, anchors, boundaries | Supported | 1,796 | 1,796 | 0 | Verified | 210 golden matching + 125 differential search/match_prefix/fullmatch/match + 1,461 randomized matching ops; greedy/lazy/braces/empty loops/regions/anchors |
| Captures, groups, backreferences, lookaround, accessors | Supported | 124 | 124 | 0 | Verified | 68 golden captures + 42 differential finditer + 6 group_named + 8 group_index; repeated/nested/unmatched captures, positive/negative assertions, capture retention/rollback |
| Iteration (`findall` / `finditer`) | Adapted | 1,070 | 1,070 | 0 | Verified | 42+42 differential API + 476+510 randomized; empty-match must-advance, pos/endpos, uniform findall shape, eager finditer |
| Splitting | Adapted | 577 | 577 | 0 | Verified | 50 golden + 34 differential + 493 randomized; capturing separators, unmatched `None`, maxsplit including negative, empty matches |
| Replacement, substitution, expansion | Adapted | 1,142 | 1,142 | 0 | Verified | 109 golden replacement + 37+37+11 differential sub/subn/expand + 470+478 randomized; numeric/named/whole/octal/unknown escapes, counts, zero-width, Unicode |
| Flags, scoped inline flags, verbose | Supported | 79 | 79 | 0 | Verified | 79 golden flags-focused cases plus flag combinations in compile/randomized suites; ASCII/IGNORECASE/MULTILINE/DOTALL/VERBOSE, scoped and global flags, comments/whitespace |
| Error handling and malformed inputs | Adapted | 136 | 136 | 0 | Verified | 109 golden errors + 27 adversarial malformed; category prefixes compared, not CPython exception classes/messages; 84 parse, 12 replacement, 9 value, 2 limit, 1 domain override, 1 inline-category override |
| Unsupported/deferred syntax and flags | Correctly rejected | 23 | 23 | 0 | Verified | All rejected with documented `value:` category and feature-reason substring; CPython accepted 17 and rejected 6; absent APIs listed in Section C |
| Unicode classes, case folding, boundaries | Supported | 19,843 | 19,843 | 0 | Verified | 611 golden Unicode + 19,232 Unicode matrix; `\d`/`\w`/`\s`, ASCII mode, boundaries, ranges, simple-lower/extra-case pairs, astral/combining/NUL; exhaustive per-codepoint classification beyond boundary sampling not run |
| Unicode generated tables integrity | Supported | 1 | 1 | 0 | Verified | Generator deterministic; checked-in `unicode_tables.mojo` byte-for-byte identical; metadata Unicode 15.0.0 / CPython 3.12.3; 10 tables |
| Resource limits, step budget, output guard | Deviation (bounded) | 57 | 57 | 0 | Verified | Python adversarial suite plus 5 native security tests; pattern/group/nesting/quantifier limits, shared step budget via internal seam, output byte guard arithmetic, malformed bytecode; no ReDoS immunity claimed |

No row is marked "Untested"; the evidence boundary items in Section 6 are
explicitly **not** labeled compatible.

---

## 8. Unicode findings

- **Classes and boundaries:** `\d`, `\w`, `\s`, word boundaries, ranges,
  negated classes, and ASCII-mode differences matched CPython 3.12.3 on all
  tested inputs, including boundary codepoints from the generated
  `WORD_RANGES`, `DIGIT_RANGES`, `SPACE_RANGES`, `LINEBREAK_RANGES`, and
  selected ASCII/control/separator codepoints (2,709 codepoints × 6 patterns).
- **Case folding:** all 1,433 simple-lowercase pairs from
  `_sre.unicode_tolower` and 56 CPython `_EXTRA_CASES` pairs matched in both
  directions with `IGNORECASE`. Full multi-codepoint `casefold()` behavior is
  an intentional v0.1.0 limitation (Section B).
- **Table provenance and integrity:** tables are generated from CPython 3.12.3
  `unicodedata` / `_sre` / `re._casefix` by
  `libraries/re/tools/gen_unicode_tables.py`; `unicode_tables.mojo` contains
  `UNICODE_VERSION = "15.0.0"` and `CPYTHON_ORACLE_VERSION = "3.12.3"`. Two
  generator runs produced identical output; 10 tables, 71,306 bytes,
  byte-for-byte identical to the checked-in file. No drift.
- **Great care point:** lone surrogates are outside the valid-UTF-8 `String`
  domain and are rejected (`parse:`), not simulated as CPython `str` code
  points.

---

## 9. Error and unsupported-syntax behavior

- Golden errors: 109/109 passed; derived categories `parse:` 84,
  `replacement:` 12, `value:` 9, `limit:` 2, plus the two documented overrides
  (`parse: invalid Unicode code point` for `\uD800`; `value: inline flags 'a'
  and 'u' cannot be turned off` for `(?a-u:a)`).
- Unsupported corpus: 23/23 rejected with the documented `value:` prefix and
  feature-reason substring.
- Adversarial malformed inputs: 27/27 rejected with deterministic categories
  (malformed classes, ranges, escapes, references, quantifiers, comments,
  flags, replacement templates, group access).
- Live differential API includes invalid-pattern/replacement/group-access/flag
  errors whose Mojo categories were mapped from observed CPython exceptions by
  the documented oracle model.

---

## 10. Related documents and artifacts

- [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md) — Phase 3 completion report.
- [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) — approved scope plus
  measured Phase 3 results.
- [`TESTING_STRATEGY.md`](TESTING_STRATEGY.md) — testing plan and implemented
  Phase 3 layout/commands.
- [`ERRORS.md`](ERRORS.md) — error categories and Phase 3 error results.
- [`SECURITY.md`](SECURITY.md) — resource limits and adversarial validation.
- [`../tests/reports/phase3_results.json`](../tests/reports/phase3_results.json)
  — machine-readable suite results.
- [`../tests/python/golden/metadata.json`](../tests/python/golden/metadata.json)
  — golden corpus metadata.
- [`../README.md`](../README.md) — library overview and usage.

---

**Final compatibility assessment:** validated compatibility with the tested
CPython 3.12.3 behavior within the explicitly documented v0.1.0 scope.
All in-scope suites passed with zero mismatches and zero unresolved in-scope
defects. Deferred features are deterministically rejected.
