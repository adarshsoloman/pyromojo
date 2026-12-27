# Phase 3 Report — CPython Differential Testing & Compatibility Validation for `mojo_re` v0.1.0

## 1. Executive summary

Phase 3 validated the native Mojo regex engine (`libraries/re/mojo/mojo_re/`)
against CPython 3.12.3 with a reproducible differential harness, golden
corpus, and randomized, metamorphic, and adversarial suites.

- **Golden corpus:** 1,306 CPython-derived cases across 9 files — 1,306 passed,
  0 failed; byte-for-byte drift check passed.
- **Live differential API validation:** 392 operations across all 14
  implemented operations — 392 passed, 0 failed.
- **Unicode matrix differential:** 19,232 operations over 2,709 boundary
  codepoints, all 1,433 lowercase pairs, and 56 extra-case pairs — all passed.
- **Differential total:** 19,624 operations, 0 failed.
- **Randomized differential:** 4,134 operations across 3 fixed seeds — all
  passed, 0 oracle-rejected, 0 oracle errors.
- **Metamorphic properties:** 7 properties, 1,131 CLI operations, 730 checks —
  all passed.
- **Adversarial / resource limits:** 57 cases — all passed.
- **Unicode table integrity:** deterministic, byte-for-byte match (10 tables,
  71,306 bytes, Unicode 15.0.0 / CPython 3.12.3).
- **Native Mojo tests:** 41 passed. **Python pytest tests:** 14 passed.

Three mismatches encountered during initial golden generation were classified
as documented v0.1.0 scope/domain/category differences, not implementation
bugs, and recorded explicitly in the corpus. **No in-scope production defects
remained after validation; no production implementation files were modified in
Phase 3.** No performance benchmarking, root integration, release notes, or
publication activity was performed.

**Validated compatibility claim:** validated compatibility with the tested
CPython 3.12.3 behavior within the explicitly documented v0.1.0 scope — not
full Python standard-library `re` compatibility.

The detailed compatibility findings are in
[`PHASE_3_COMPATIBILITY_REPORT.md`](PHASE_3_COMPATIBILITY_REPORT.md);
machine-readable results are in
[`../tests/reports/phase3_results.json`](../tests/reports/phase3_results.json).

## 2. Environment verification

| Component | Verified value |
|---|---|
| Repository / branch / HEAD | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo`; `main` at `f5da19e` (`feat(re): add reconnaissance and native Mojo regex implementation (phases 1-2)`) |
| Working tree | Phase 3 changes uncommitted (see Section 20); Phase 1/2 files preserved; no production `mojo_re` changes; no commits/pushes/tags |
| Mojo | `Mojo 1.2.0 (2016d0cd)` at `.pixi/envs/default/bin/mojo` with `MODULAR_HOME="$PWD/.pixi/envs/default/share/max"`; system `mojo` never used |
| CPython oracle | `/usr/bin/python3.12` — Python 3.12.3, `re` 2.2.1, Unicode 15.0.0 |
| Python driver | `.venv/bin/python` — Python 3.13.14 (orchestration/serialization/comparison only; never the oracle) |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, `x86_64`; AMD Ryzen 7 6800H with Radeon Graphics, 16 logical CPUs, ~14 GiB RAM |
| Pixi CLI | **Unavailable** (`pixi: not found`); `libraries/re/pixi.toml` validated by TOML parsing only; no `pixi.lock` created or claimed |

## 3. Differential architecture

The harness is organized under `libraries/re/tests/python/`:

```text
cases (Python dicts)
   ├── serialized as binary-framed requests ──> private test CLI (re_cli.mojo)
   │        (built from mojo/mojo_re via pinned Mojo; strict JSON responses)
   └── serialized as JSONL ──> oracle_cli.py subprocess (/usr/bin/python3.12)
            -> re_oracle_model.py (CPython adapters + error-category mapping)
   compare normalized JSON records; record mismatches with full reproduction data
```

Key components:

- `differential/re_oracle_model.py` — centralizes all explicit adapters
  (`endpos=-1` sentinel, pos/endpos clamping, `lastindex=None -> -1`, uniform
  `findall` rows, eager `finditer` list, `match_prefix` ↔ `re.match`,
  CPython-exception-to-Mojo error-category mapping, stdout/stderr capture and
  warning suppression). No spans, groups, text, counts, splits, substitutions,
  or other observable values are normalized away.
- `differential/oracle_cli.py` — JSONL oracle process executed only under
  `/usr/bin/python3.12`; enforces the strict 3.12.3 oracle. Includes a
  startup check that refuses a non-3.12 interpreter.
- `differential/re_diff_support.py` — builds the private test CLI with the
  pinned Mojo, frames requests, runs batches, evaluates golden cases, and
  compares cases against the oracle.
- `tests/python/cli/re_cli.mojo` — expanded private development CLI (test
  infrastructure, not public API): binary framing with strict JSON payloads;
  opcodes 1–13 for pattern operations, 14–21 top-level operation forms,
  `OP_BUDGET_SEARCH=22` (configurable small step budget), and
  `OP_OUTPUT_GUARD=23` (checked append seam for logical output-byte
  accounting).
- `tests/python/run_phase3.py` — runs every Phase 3 suite in one invocation and
  writes `tests/reports/phase3_results.json`. Failure of any suite makes the
  process exit non-zero.
- `tests/python/golden/generate_golden.py` — regenerates the golden corpus
  from CPython 3.12.3 (`--write`) or verifies byte-for-byte drift (`--check`);
  must run under `/usr/bin/python3.12`.
- `tests/run_tests.py` — builds/runs the 7 native Mojo test modules, then
  `run_phase3.py`, then pytest.

## 4. CPython oracle details

- Executable: `/usr/bin/python3.12`; version checked at runtime (3.12.3);
  `re.__version__ = 2.2.1`; `unicodedata.unidata_version = 15.0.0`.
- The driver Python 3.13.14 never evaluates regex behavior. Every expected
  golden value and every live differential comparison is produced by the
  CPython 3.12.3 subprocess.
- Oracle evaluation redirects stdout/stderr (for example `DEBUG` flag bytecode
  output) and suppresses warnings to produce deterministic JSON.
- Error comparison uses the documented Mojo category prefixes, not CPython
  exception classes or exact messages, per the approved Phase 1 contract.
- Oracle failures and oracle-rejected inputs are tracked separately from
  mismatches; the final run recorded 0 oracle errors and 0 unexplained
  mismatches.

## 5. Golden corpus design and counts

- Location: `libraries/re/tests/python/golden/`.
- Format: `pyromojo-re-golden-v1` (one JSON case per line).
- `metadata.json` records `format`, oracle (`CPython`), `oracle_python`,
  `oracle_version` (`3.12.3`), `re_version` (`2.2.1`), `unicode_version`
  (`15.0.0`), generator path, schema notes, per-file counts, and total 1,306.
- Case schema includes: stable `id`, `category`, `operation`, `api`
  (`pattern|top_level`), `pattern`, `flags`, `string`, `repl`, `pos`,
  `endpos`, `maxsplit`, `count`, `group_index`, curated `notes`, CPython-derived
  `expected`, `expected_error`, `expected_error_contains`, `oracle_accepts`,
  and oracle error details where relevant.
- `case_definitions.py` contains only curated case specifications (no expected
  values). Expected values are generated from CPython 3.12.3 through
  `generate_golden.py`. Three explicitly documented override cases record the
  intentional scope/domain/category differences (Section 12).
- `checks.py` runs every corpus case through the native CLI and compares the
  adapted CPython expected values and error categories. `test_golden.py`
  provides pytest wrappers (including drift check).

Counts by file (from actual run):

| File | Cases | Passed | Failed |
|---|---:|---:|---:|
| `patterns.jsonl` | 47 | 47 | 0 |
| `matching.jsonl` | 210 | 210 | 0 |
| `captures.jsonl` | 68 | 68 | 0 |
| `unicode.jsonl` | 611 | 611 | 0 |
| `replacement.jsonl` | 109 | 109 | 0 |
| `splitting.jsonl` | 50 | 50 | 0 |
| `flags.jsonl` | 79 | 79 | 0 |
| `errors.jsonl` | 109 | 109 | 0 |
| `unsupported.jsonl` | 23 | 23 | 0 |
| **Total** | **1,306** | **1,306** | **0** |

## 6. API compatibility results

Live differential API suite: 392/392 passed across all 14 implemented
operations.

| Operation | Cases | Passed | Failed |
|---|---:|---:|---:|
| `compile` | 44 | 44 | 0 |
| `search` | 43 | 43 | 0 |
| `match` | 21 | 21 | 0 |
| `match_prefix` | 20 | 20 | 0 |
| `fullmatch` | 41 | 41 | 0 |
| `findall` | 42 | 42 | 0 |
| `finditer` | 42 | 42 | 0 |
| `split` | 34 | 34 | 0 |
| `sub` | 37 | 37 | 0 |
| `subn` | 37 | 37 | 0 |
| `escape` | 6 | 6 | 0 |
| `expand` | 11 | 11 | 0 |
| `group_named` | 6 | 6 | 0 |
| `group_index` | 8 | 8 | 0 |
| **Total** | **392** | **392** | **0** |

The requested API behavior was compared including match success/failure, spans,
matched text, capture groups, named groups, group dictionaries, group
numbering, `lastindex`/`lastgroup`, findall/finditer results, split results,
substitution output and counts, replacement expansion, pattern metadata, and
error categories. Intentional API adaptations are exercised and documented
(Section 17).

## 7. Randomized testing results

- Generator: `libraries/re/tests/python/randomized/random_cases.py`.
- Fixed seeds: **20261227, 20261228, 20261229** (recorded in results).
- Per seed: 72 generated valid patterns from a bounded grammar (literals,
  escapes, classes, ranges, negation, quantifiers greedy/lazy, groups,
  non-capturing/named groups, alternation, anchors, boundaries, lookaround,
  backreferences, inline/scoped flags) and 38 input strings (26 fixed + 12
  random from a Unicode-aware alphabet covering ASCII letters/digits/whitespace/
  punctuation, newlines, Unicode letters/digits/whitespace, combining
  characters, empty string, non-BMP characters).
- Per seed: 1,378 operations across compile/search/match/match_prefix/fullmatch/
  findall/finditer/split/sub/subn/escape. Total: **216 patterns, 114 input
  strings, 4,134 operations**.
- Results: **4,134 passed, 0 failed, 4,134 oracle-accepted, 0
  oracle-rejected, 0 oracle errors**.

Per-seed summary:

| Seed | Patterns | Inputs | Operations |
|---|---:|---:|---:|
| 20261227 | 72 | 38 | 1,378 |
| 20261228 | 72 | 38 | 1,378 |
| 20261229 | 72 | 38 | 1,378 |
| **Total** | **216** | **114** | **4,134** |

No failing randomized case was discarded; none occurred.

## 8. Metamorphic testing results

Implemented in `libraries/re/tests/python/metamorphic/test_metamorphic.py`
without calling the CPython oracle for expectations; domains are explicitly
restricted where regex semantics are subtle.

Seven properties (each with defined domain):

1. **Literal escape identity** — `escape(s)` fullmatches `s` and match text
   length equals span length.
2. **finditer/findall consistency** — `findall` rows correspond to eager
   `finditer` matches under the documented uniform shape.
3. **Match/fullmatch/search span and region invariants** — `match` starts at
   `pos` and ends within region; `fullmatch` consumes the region; `search`
   produces a valid span; empty regions (`endpos < pos`) produce no match.
4. **Substitution properties** — counts match performed substitutions;
   no-match substitution preserves input; replacement equal to matched text
   preserves text.
5. **Split properties** — deterministic repeated results and reconstruction
   invariants for non-capturing separators.
6. **Pattern recompilation/reuse determinism** — recompiling the same pattern
   and flags preserves behavior; compiled patterns are reusable across inputs
   and are not mutated by matching.
7. **Unicode properties** — deterministic classification, casefold symmetry
   over the documented simple-fold domain, and ASCII-mode word-boundary
   behavior (`ascii_boundary_word`, `ascii_boundary_nonword`).

Measured: **7 properties, 1,131 CLI operations, 730 checks, 730 passed,
0 failed**.

## 9. Unicode compatibility findings

- **Classes, ranges, boundaries:** all tested behavior matched CPython 3.12.3:
  `\d`, `\w`, `\s`, word boundaries, ranges, negated classes, ASCII-mode
  differences, combining characters, non-ASCII digits/whitespace, line
  separators, NUL, and non-BMP characters. The Unicode matrix sampled 2,709
  boundary codepoints (generated table range starts/ends ±1 plus selected
  ASCII/control/separator codepoints) against 6 class/ASCII patterns.
- **Case folding:** all 1,433 `LOWER_PAIRS` from `_sre.unicode_tolower` and 56
  `EXTRA_FWD_PAIRS` from CPython `_casefix._EXTRA_CASES` matched in both
  directions under `IGNORECASE`.
- **Known limitation:** simple case folding plus `_EXTRA_CASES` is supported;
  full multi-codepoint `casefold()` behavior is intentionally outside v0.1.0.
  Lone surrogates are outside the valid-UTF-8 `String` domain and are rejected
  with `parse: invalid Unicode code point` (CPython `str` can hold them).
- **Table provenance/integrity:** generated from CPython 3.12.3
  `unicodedata` / `_sre` / `re._casefix` by
  `libraries/re/tools/gen_unicode_tables.py` (Unicode 15.0.0 / CPython 3.12.3
  metadata embedded). Two generator runs were identical; 10 tables, 71,306
  bytes, byte-for-byte identical to checked-in
  `libraries/re/mojo/mojo_re/unicode_tables.mojo`; no drift.
- **External validation:** 611 golden Unicode cases + 19,232 matrix
  operations, all passed with zero mismatches.

## 10. Adversarial security findings

Python adversarial suite (`tests/python/adversarial/test_adversarial.py`):
**57/57 passed**, 0 failed.

| Group | Cases | Passed | Coverage |
|---|---:|---:|---|
| Limits | 10 | 10 | Pattern length exact/over 1,048,576; groups exact/over 65,535; nesting exact/over 256; repeat bounds / overflow / min>max |
| Budget | 11 | 11 | Nested quantifiers, ambiguous alternation, repeated branches, empty quantifier, lookahead, backreference-heavy, search scanning, zero limit; success/no-match distinguishability; zero-width loop progress |
| Output guard | 5 | 5 | Exact 1 GiB boundary arithmetic, multibyte over-limit, small output, negative accounting via checked append seam (no 1 GiB allocation) |
| Malformed inputs | 27 | 27 | Malformed classes, ranges, escapes, references, quantifiers, comments, flags, replacement templates, group access |
| Long input | 2 | 2 | 5,000-character search with span check; 10,000-character no-match |
| Nested assertions | 2 | 2 | 100-deep nested lookahead compile and search |

- Budget exhaustion uses the private CLI's internal small-budget seam
  (`OP_BUDGET_SEARCH`). All designed pathological cases terminated with
  deterministic `limit: match step budget exceeded`; exhaustion errors are
  distinguishable from ordinary status-0 no-match results.
- Output accounting uses `OP_OUTPUT_GUARD` (checked append seam) so exact
  1 GiB boundary arithmetic is tested without allocating a 1 GiB buffer.
- Native `test_security.mojo` (5 tests) continues to cover checked arithmetic,
  exact limit boundaries, malformed bytecode (instruction pointer, split
  fallback, unknown opcode, class/repeat/assert/slot/backreference indices),
  and shared budget enforcement including assertions.
- **Distinctions preserved:** these tests validate deterministic logical
  accounting and step budgets, not actual process RSS or wall-clock bounds.
  The engine remains a bounded backtracking engine and **is not ReDoS-immune**;
  the step budget is not publicly configurable in v0.1.0, and the 1 GiB guards
  bound tracked logical bytes rather than total process RSS.

## 11. Unsupported-syntax results

`unsupported.jsonl` contains 23 cases covering deferred Phase 1 syntax and
flags: `\N{name}`, atomic groups, possessive quantifiers, conditional groups,
`LOCALE`, `TEMPLATE`, `DEBUG`, bytes patterns/operations, and related deferred
forms.

- **23/23 correctly rejected** with the documented `value:` category prefix
  and a feature-reason substring.
- CPython 3.12.3 accepted 17 of these input forms and rejected 6; Mojo's
  rejection is an intentional scope boundary rather than silent acceptance.
- Additional deferred public APIs are absent from the package (for example
  `Scanner`, `Pattern.scanner`, `purge`, `template`, `RegexFlag`, callable
  replacements, deferred `Match`/`Pattern` members); absence and module export
  lists were reviewed, not differentially executed.

## 12. Mismatches discovered

Three mismatches were observed during initial golden generation and were
classified against the approved Phase 1 contract. All three are documented
scope/domain/category differences, explicitly recorded with override
expectations and notes, and not hidden production defects:

| Input | CPython 3.12.3 | Mojo v0.1.0 contract | Classification |
|---|---|---|---|
| `\uD800` | Accepts lone surrogate in `str` | `parse: invalid Unicode code point` | Domain difference (valid-UTF-8 `String`) |
| `(?a-u:a)` | `re.error` (bad inline flags) | `value: inline flags 'a' and 'u' cannot be turned off` | Documented error-category difference |
| `a+++` | Parses possessive then syntax error | `value: unsupported possessive quantifier` | Deferred-feature rejection precedence |

No other golden, differential, randomized, metamorphic, or adversarial
mismatch occurred. Observable values are compared without discarding or
sorting results.

## 13. Production defects fixed

**None in Phase 3.** No in-scope production defects remained after the
differential validation. Production files under
`libraries/re/mojo/mojo_re/` were not modified.

For completeness, two real implementation defects found and fixed earlier in
Phase 2 remain covered by native regression tests: nested assertion
table-index sharing, and replacement templates dropping the backslash on
unknown escapes. Those fixes were revalidated by the Phase 3 suites.

## 14. Regression tests added

Because no production fixes were required in Phase 3, no fix-specific
regression tests were added. The permanent regression surface added in Phase 3
includes:

- the 1,306-case golden corpus (including explicit cases for the three
  documented overrides),
- 392 live differential API cases and the 19,232-case Unicode matrix,
- deterministic randomized campaigns with recorded seeds,
- 7 metamorphic properties,
- 57 adversarial/resource-limit cases,
- the Unicode table drift checker and pytest wrappers.

Any future production change can be validated by rerunning
`libraries/re/tests/run_tests.py` and the golden drift check.

## 15. Final test results

Executed 2026-12-27 with the pinned toolchain:

| Command | Exit code | Result |
|---|---:|---|
| `MODULAR_HOME="$PWD/.pixi/envs/default/share/max" ./.pixi/envs/default/bin/mojo --version` | 0 | `Mojo 1.2.0 (2016d0cd)` |
| `/usr/bin/python3.12 -c 'import sys, re; print(sys.version.split()[0], re.__version__)'` | 0 | `3.12.3 2.2.1` |
| `.venv/bin/python -c 'import sys; print(sys.version.split()[0])'` | 0 | `3.13.14` |
| `.venv/bin/ruff --version` | 0 | `ruff 0.17.4` |
| `/usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --check` | 0 | `golden corpus drift check: OK (1306 cases across 9 files)` |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/python/run_phase3.py` | 0 | `golden=1306/1306 differential=392/392 unicode_matrix=19232/19232 randomized=4134/4134 metamorphic checks=730/730 adversarial=57/57 unicode_tables=OK`; `re phase 3: all suites passed` |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py` | 0 | 41 native tests across 7 modules (unicode 5, tokenizer 5, parser 6, compiler 6, vm 6, api 8, security 5); all Phase 3 suites passed; `14 passed`; `re: all tests passed` |
| `.venv/bin/ruff check libraries/re` | 0 | `All checks passed!` |
| `.venv/bin/ruff format --check libraries/re` | 0 | `45 files already formatted` |
| `/usr/bin/python3.12` `py_compile` of all `libraries/re/**/*.py` with `PYTHONPYCACHEPREFIX=/tmp/re-pycache` | 0 | `py_compile OK: 27 files` |
| `tomllib.load` of `libraries/re/pixi.toml` | 0 | parsed; tasks `['test', 'test-python']` |
| Local Markdown link check over `libraries/re/**/*.md` | 0 | 154 local links checked, 0 broken |
| `git diff --check` | 0 | no whitespace errors |
| `find libraries/re -name '__pycache__' -o -name '*.pyc'` | 0 | no cache artifacts remain |

Pixi execution was **not** validated because the Pixi CLI is unavailable
(`pixi: not found`). TOML structure was validated statically; no lockfile was
created or claimed.

## 16. Compatibility matrix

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
| Unsupported/deferred syntax and flags | Correctly rejected | 23 | 23 | 0 | Verified | All rejected with documented `value:` category and feature-reason substring; CPython accepted 17 and rejected 6; absent APIs listed in Section 11 |
| Unicode classes, case folding, boundaries | Supported | 19,843 | 19,843 | 0 | Verified | 611 golden Unicode + 19,232 Unicode matrix; `\d`/`\w`/`\s`, ASCII mode, boundaries, ranges, simple-lower/extra-case pairs, astral/combining/NUL; exhaustive per-codepoint classification beyond boundary sampling not run |
| Unicode generated tables integrity | Supported | 1 | 1 | 0 | Verified | Generator deterministic; checked-in `unicode_tables.mojo` byte-for-byte identical; metadata Unicode 15.0.0 / CPython 3.12.3; 10 tables |
| Resource limits, step budget, output guard | Deviation (bounded) | 57 | 57 | 0 | Verified | Python adversarial suite plus 5 native security tests; pattern/group/nesting/quantifier limits, shared step budget via internal seam, output byte guard arithmetic, malformed bytecode; no ReDoS immunity claimed |

Untested areas are explicitly not labeled compatible; see Section 18 and
[`PHASE_3_COMPATIBILITY_REPORT.md`](PHASE_3_COMPATIBILITY_REPORT.md) Section 6.

## 17. Known differences

Intentional, documented v0.1.0 adaptations (all exercised by the suites):

- Top-level `match_prefix` corresponds to Python `re.match`; `Pattern.match`
  retains the method name.
- `endpos = -1` is the end-of-string sentinel; `pos`/`endpos` clamp to
  `[0, len]`; `endpos < pos` yields no match or empty results.
- `findall` returns uniform `List[List[String]]` (unmatched groups as `""`);
  `finditer` returns an eager `List[Match]`; `split` returns
  `List[Optional[String]]`.
- `Match.lastindex` is `Int` (`-1` for none); `lastgroup` is
  `Optional[String]`; `Match` owns captured text and omits `.string`, `.re`,
  `__getitem__`, multi-argument `group`, and `groups(default=...)`;
  `group_named` provides named lookup.
- Errors are Mojo `Error` values with deterministic category prefixes; Python
  exception classes/messages, `re.error` attributes, warnings, and the
  `pattern:`/`compile:`/`match:` split are not reproduced.
- Deterministic resource limits replace CPython's unbounded/overflow/
  `RecursionError` behavior.
- Lone surrogates are rejected (`parse:`); inline `a`/`u` removal uses
  `value:`; deferred possessive syntax is rejected before trailing-quantifier
  validation.
- Simple case folding + `_EXTRA_CASES` is supported; full multi-codepoint
  `casefold()` is not. Deferred: `\N{name}`, atomic groups, possessive
  quantifiers, conditional groups, `LOCALE`/`TEMPLATE`/`DEBUG`, bytes
  patterns, `Scanner`, `Pattern.scanner`, `purge`, `template`, `RegexFlag`,
  callable replacements, global caching.

## 18. Remaining limitations

- Exhaustive classification of all 1,114,112 Unicode codepoints was not run;
  evidence is boundary-sampled, pair-complete for case folding, curated, and
  randomized.
- CPython exception messages/classes, warnings, and error attributes are
  intentionally not compared.
- Absent deferred APIs cannot be invoked through the public surface; their
  absence was reviewed rather than differentially executed.
- Resource-limit behavior is intentionally different; no 1 GiB allocation
  stress test was run, and output guards bound tracked logical bytes, not
  process RSS. No ReDoS immunity is claimed; the step budget is not publicly
  configurable in v0.1.0.
- Malformed bytecode coverage is native-test-only; malformed bytecode is not
  reachable through the public API.
- Performance benchmarking and optimization are Phase 5 work and were not
  performed. Root test-runner integration, catalog updates, release notes, and
  publication belong to Phase 6 and were not performed.

## 19. Files created or modified

**Modified (tracked, Phase 3 only):**

- `libraries/re/tests/python/cli/re_cli.mojo` — strict JSON payloads; added
  top-level operation opcodes 14–21, budget seam 22, output-guard seam 23
  (private test infrastructure; no production code).
- `libraries/re/tests/python/conftest.py` — adds `tests/python` to `sys.path`
  for Phase 3 test modules.
- `libraries/re/tests/python/test_smoke.py` — updated for strict JSON payload
  assertions; 5 smoke tests retained.
- `libraries/re/tests/run_tests.py` — runs native tests, then
  `run_phase3.py`, then pytest; failure propagation preserved.
- `libraries/re/README.md` — Phase 3 status, commands, measured results,
  documentation links.
- `libraries/re/docs/COMPATIBILITY_MATRIX.md` — Section 6 measured results.
- `libraries/re/docs/TESTING_STRATEGY.md` — Section 9 implementation and
  measured results.
- `libraries/re/docs/ERRORS.md` — Phase 3 error validation results.
- `libraries/re/docs/SECURITY.md` — Section 8 adversarial/Unicode results.

**Created (untracked, Phase 3):**

- `libraries/re/tests/python/differential/`: `__init__.py`,
  `re_oracle_model.py`, `oracle_cli.py`, `re_diff_support.py`,
  `api_cases.py`, `test_differential.py`, `test_unicode_matrix.py`.
- `libraries/re/tests/python/golden/`: `__init__.py`,
  `case_definitions.py`, `generate_golden.py`, `metadata.json`,
  `patterns.jsonl`, `matching.jsonl`, `captures.jsonl`, `unicode.jsonl`,
  `replacement.jsonl`, `splitting.jsonl`, `flags.jsonl`, `errors.jsonl`,
  `unsupported.jsonl`, `checks.py`, `test_golden.py`.
- `libraries/re/tests/python/randomized/`: `__init__.py`,
  `random_cases.py`, `test_randomized.py`.
- `libraries/re/tests/python/metamorphic/`: `__init__.py`,
  `test_metamorphic.py`.
- `libraries/re/tests/python/adversarial/`: `__init__.py`,
  `test_adversarial.py`.
- `libraries/re/tests/python/test_unicode_tables.py`.
- `libraries/re/tests/python/run_phase3.py`.
- `libraries/re/tests/reports/phase3_results.json`.
- `libraries/re/docs/PHASE_3_COMPATIBILITY_REPORT.md`.
- `libraries/re/docs/PHASE_3_REPORT.md` (this file).

**Not modified:** all production files under
`libraries/re/mojo/mojo_re/`, including `unicode_tables.mojo`; all Phase 1
reconnaissance documents and probes; all Phase 2 native tests; `pixi.toml`;
any other PyroMojo library or root repository file.

## 20. Git working-tree status

Branch `main`, HEAD `f5da19e`
(`feat(re): add reconnaissance and native Mojo regex implementation (phases 1-2)`).
At the end of Phase 3, `git status --short` showed:

```text
 M libraries/re/README.md
 M libraries/re/docs/COMPATIBILITY_MATRIX.md
 M libraries/re/docs/ERRORS.md
 M libraries/re/docs/SECURITY.md
 M libraries/re/docs/TESTING_STRATEGY.md
 M libraries/re/tests/python/cli/re_cli.mojo
 M libraries/re/tests/python/conftest.py
 M libraries/re/tests/python/test_smoke.py
 M libraries/re/tests/run_tests.py
?? libraries/re/docs/PHASE_3_COMPATIBILITY_REPORT.md
?? libraries/re/docs/PHASE_3_REPORT.md
?? libraries/re/tests/python/adversarial/
?? libraries/re/tests/python/differential/
?? libraries/re/tests/python/golden/
?? libraries/re/tests/python/metamorphic/
?? libraries/re/tests/python/randomized/
?? libraries/re/tests/python/run_phase3.py
?? libraries/re/tests/python/test_unicode_tables.py
?? libraries/re/tests/reports/
```

All changes are confined to `libraries/re/`. No production `mojo_re` files,
Phase 1/2 artifacts, unrelated libraries, or root files were modified. No
`__pycache__`/`*.pyc` artifacts remain. No commit, push, tag, or publication
was performed; all Phase 3 work remains uncommitted for review.

## 21. Phase 4 readiness assessment

Phase 3 exit criteria are met:

1. Reproducible CPython 3.12.3 oracle harness exists (`oracle_cli.py`,
   `re_oracle_model.py`, version enforcement).
2. Deterministic golden corpus exists (1,306 cases, drift-checked).
3. Every implemented public operation has live differential coverage (392
   cases across 14 operations).
4. Randomized testing is reproducible with fixed recorded seeds (4,134
   operations).
5. Metamorphic tests exist and pass (7 properties, 730 checks).
6. Adversarial resource-limit tests pass (57 cases).
7. Unicode behavior is evaluated (611 golden + 19,232 matrix) with table
   integrity verified.
8. Unsupported syntax is correctly rejected (23/23).
9. No in-scope production defects remain; three mismatches are explicitly
   classified as documented scope/domain/category differences.
10. No production fix required a regression test; permanent suites and
    explicit override cases are in place.
11. The complete test suite ran successfully (native 41, Python 14, all Phase 3
    suites; golden drift check OK).
12. Compatibility results are documented in this report and
    `PHASE_3_COMPATIBILITY_REPORT.md`.
13. No unexplained mismatches remain within the declared verified subset.
14. Phase 1 and Phase 2 artifacts remain intact.
15. The Git working tree was inspected and is clean of caches.

Phase 4 (Code Review & Documentation) can begin with review of the Phase 3
test infrastructure, suite code, and the documented compatibility boundary.
No compatibility blockers remain within the approved v0.1.0 scope.

**PHASE 3 COMPLETE — READY FOR PHASE 4**
