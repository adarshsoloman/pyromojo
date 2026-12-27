# Phase 4 Report — Code Review & Documentation for `mojo_re` v0.1.0

## 1. Executive summary

Phase 4 completed an engineering review of the native Mojo regex
implementation, Unicode generator, testing infrastructure, and documentation
without expanding the approved v0.1.0 scope or performing performance tuning.

- **Production modules reviewed:** all 12 implementation modules plus the
  generated Unicode table module; dependencies verified acyclic and ownership
  model verified.
- **Public defect found and fixed:** `Match.group_named("")` previously
  returned the first unnamed group instead of raising `value: no such group`
  (CR-001, Medium).
- **Defense-in-depth hardening:** compiler validation and VM runtime guards now
  cover malformed internal `Program` metadata/slots/spans/assertion regions
  (CR-002, Medium). Public-API paths were already safe because compiler output
  is validated.
- **Other fixes:** early pattern-size enforcement during codepoint collection
  (CR-003), pinned-CPython interpreter guards for oracle/golden/Unicode tooling
  (CR-004), documentation corrections for replacement error categories and
  output/result-memory boundaries (CR-005/CR-006), and unused import/dead-code
  cleanup (CR-007).
- **Review probes:** 202 targeted edge-case operations (2 documented deferred
  category differences, no in-scope mismatch) and 3,066 class/case/API
  operations; the latter surfaced CR-001 before the fix. All suites were rerun
  after the fixes.
- **Final validation:** **44 native Mojo tests passed**, **16 Python pytest
  tests passed**, golden corpus **1,306/1,306**, live differential **392/392**,
  Unicode matrix **19,232/19,232**, differential total **19,624 operations with
  0 failures**, randomized **4,134/4,134**, metamorphic **730/730 checks**,
  adversarial **57/57**, Unicode table integrity OK, golden drift check OK,
  Ruff clean, `py_compile` clean, TOML parsed, Markdown links 0 broken (after
  final docs), `git diff --check` clean.
- **Findings:** 2 Medium, 5 Low, 6 Informational; all Medium/Low fixed; no
  Critical/High findings; no unresolved Medium findings.

The compatibility boundary and public API are unchanged. The review record is
in [`CODE_REVIEW.md`](CODE_REVIEW.md) and
[`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md).

## 2. Environment verification

| Component | Verified value |
|---|---|
| Repository / branch / HEAD | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo`; `main` at `f5da19e` |
| Mojo | `Mojo 1.2.0 (2016d0cd)` at `.pixi/envs/default/bin/mojo`, `MODULAR_HOME="$PWD/.pixi/envs/default/share/max"` |
| CPython oracle | `/usr/bin/python3.12` — Python 3.12.3, `re` 2.2.1, Unicode 15.0.0 |
| Python driver | `.venv/bin/python` — 3.13.14 (orchestration/tests only) |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, x86_64; AMD Ryzen 7 6800H, 16 logical CPUs, ~14 GiB RAM |
| Pixi CLI | unavailable (`pixi: not found`); `libraries/re/pixi.toml` TOML-validated only; no lockfile claimed |

The system `mojo` executable was never used; Python 3.13 was never used as the
compatibility oracle. Phase 1–3 artifacts were preserved.

## 3. Review scope

Reviewed: all production modules under `libraries/re/mojo/mojo_re/`; the
Unicode generator; all native tests and the complete Python test infrastructure
(`tests/python/{cli,differential,golden,randomized,metamorphic,adversarial}`,
runners, smoke tests, result report); `libraries/re/pixi.toml`;
`libraries/re/README.md`; and all Phase 1–3 documents. Review used line-by-line
inspection, invariant tracing across the full pipeline, documentation
cross-checks, and focused CPython 3.12.3 differential probes. No benchmarking,
optimization, feature addition, or root integration was performed.

## 4. Architecture findings

The implementation matches the approved Phase 1 architecture: tokenizer →
recursive-descent parser → flat AST arena → bytecode compiler → iterative
bounded backtracking VM → owned Match/results. Module boundaries and dependency
direction are acyclic; `common` has no internal dependencies; `__init__`
exports only the approved constants, `Pattern`, `Match`, and public functions.
Compilation metadata is owned by `Program`, execution state is operation-local
(`DecodedText`, slots, frames, undo log), and results own their data; no
borrowed input view escapes and no unsafe/unmanaged memory is used.

No architectural redesign was required. Compile-time copy chains and
`Match`-materialization overhead in `findall`/`split`/`sub` were identified as
Phase 5 performance candidates (INFO-002) and intentionally not optimized here.
`Program.flags`/`names` duplicate Pattern metadata but are asserted by native
tests; retained.

## 5. Parser and tokenizer findings

Tokenizer positions, escape/codepoint handling, class scanning, octal/hex/
Unicode escapes, `getuntil`, trailing backslash, and pattern limits were
reviewed; no behavioral defect was found. Parser precedence, concatenation and
alternation flattening, group numbering/uniqueness, named groups and Unicode
identifiers, lookbehind context and fixed-width inputs, quantifiers (`* + ? {}`
`{,m}` `{,}` lazy/possessive rejection), inline/global/scoped flags, verbose
mode/comments, deferred-syntax rejection, and nesting limits were reviewed and
probed against CPython with no in-scope mismatch.

One finding: `parse_pattern` built the complete pattern codepoint list before
the tokenizer enforced `MAX_PATTERN_CODEPOINTS` (CR-003, Low). Fixed by
enforcing the limit while collecting codepoints, retaining the tokenizer guard.

## 6. Compiler findings

Instruction emission, repeat lowering, assertion lowering (including the Phase 2
nested-assertion reservation fix, verified correct), class table construction,
capture-slot allocation, jump targeting, and error propagation were reviewed.
Compiler failure still occurs before a `Program` is returned.

Finding CR-002 (Medium): `Compiler._validate` did not validate `RepeatInfo`
slot ranges/bounds, `AssertInfo` direction/width/subprogram/termination, or
capture-slot layout. Phase 4 extended validation to all of these; malformed
metadata is rejected with deterministic `compile:` errors. Bytecode format
unchanged.

## 7. VM findings

The iterative VM, explicit `(pc, pos, undo_mark)` frames, instruction dispatch,
greedy/lazy repeat ordering, empty-progress rule, anchor/boundary semantics,
backreferences, search progression, `must_advance`, assertions, and shared
budget accounting were reviewed. Additional probes (lazy empty matches, region
clamping, octal escapes, classes, CRLF anchors, lookbehind, groups, etc.)
matched CPython except documented deferred/category differences.

Finding CR-002 (Medium): VM runtime had direct slot-index reads and lacked
checks for repeat/backref slots, capture spans, assertion direction/width,
match region, and group/last-slot layout for hand-built malformed programs.
Phase 4 added `_require_slot`, entry region validation, capture-span bounds,
assertion direction/width checks, and `_raw_from_result` layout validation.
The shared budget remains charged per instruction and failed branch (INFO-004,
conservative); exhaustion is distinct from no-match. No ReDoS immunity is
claimed.

## 8. Capture rollback findings

All capture mutations pass through `_set_slot`, which records prior values in
the undo log before mutation; `OP_SPLIT` and repeat frames store undo marks;
failure restores slots to the frame mark. Repeat count/start slots use the same
machinery. Assertion subruns operate on a slot copy; positive assertions commit
only changed slots through `_set_slot` (outer undo log), negative assertions
discard their state. Probes for captures in positive/negative assertions,
repeated/optional groups, unmatched groups, backrefs, and lastindex/lastgroup
matched CPython. No rollback defect was found; new runtime guards do not alter
valid backtracking semantics.

## 9. Pattern and Match API findings

Public exports, signatures, region clamping (`endpos = -1` sentinel),
`findall` uniform shape, eager `finditer`, `split` optional elements,
`lastindex = -1`, `lastgroup`, `groupdict`, `regs`, `expand`, and top-level
`match_prefix` adaptations were confirmed unchanged. No public API was added or
renamed.

Finding CR-001 (Medium): `Match.group_named("")` matched the first unnamed group
because the group-name list uses `""` for unnamed groups. Fixed by skipping
empty names; it now raises `value: no such group`, matching the documented
unknown-name contract and CPython's error category. Native and Python
differential regression tests were added.

## 10. Unicode findings

Tables are immutable `comptime` tuples with bounds-checked lookups; metadata
records Unicode 15.0.0 and CPython 3.12.3. `tools/gen_unicode_tables.py` is
deterministic; two runs are byte-identical and match the checked-in
`unicode_tables.mojo` (10 tables, 71,306 bytes). Phase 4 added a pinned-Python
guard to the generator (CR-004). Licensing provenance is documented (CPython
PSF-2.0 behavioral reference only; Unicode Character Database under the Unicode
License); no blocker was found, and root `THIRD_PARTY_NOTICES.md` updates remain
Phase 6 work.

Classes, boundaries, simple lowercase pairs, `_EXTRA_CASES`, ASCII mode, and
case-insensitive class behavior matched CPython in Phase 3 suites and Phase 4
probes (including all 1,433 lower pairs and 56 extra pairs inside classes).
Full multi-codepoint `casefold()` remains an explicitly documented v0.1.0
limitation. `LINEBREAK_RANGES`/`is_linebreak`/linebreak category bits are
generated/tested at helper level but not emitted by v0.1.0 syntax (INFO-003).

## 11. Replacement findings

Template parsing for `\g<name>`, `\g<number>`, `\g<0>`, numeric references,
octal disambiguation (`\0`, `\0oo`, three-octal-digit), standard escapes,
unknown ASCII-letter errors, and preservation of unknown non-ASCII-letter
escapes was reviewed and probed; behavior matches CPython 3.12.3 in the tested
scope (including the Phase 2 backslash-preservation fix). Invalid references
and malformed templates raise deterministic `replacement:` errors; unmatched
groups expand to empty strings; output accounting uses `checked_output_add`
before append. No new defect found.

## 12. Security findings

All documented limits and checked arithmetic were reviewed. Findings:
CR-002 hardened malformed internal `Program` handling (descriptive detail in
Section 7 and `REVIEW_FINDINGS.md`); CR-003 moved pattern-limit enforcement
before full list construction; CR-006 corrected documentation that could imply
`MAX_OUTPUT_BYTES` covered split/findall/finditer/Match materialization and
clarified `checked_output_mul` is a tested helper rather than a production
path. `SECURITY.md` now explicitly states that result materialization,
including nested-group amplification, is outside the output-byte guard, and
that the 1 GiB guard tracks logical bytes, not process RSS. No Critical/High
security finding; no ReDoS immunity claimed; step budget is not publicly
configurable in v0.1.0.

## 13. Testing infrastructure findings

Reviewed the oracle harness, golden corpus, randomized generator, metamorphic
properties, adversarial suite, Unicode matrix/table checks, smoke tests,
runners, and result serialization. Confirmed fixed seeds, deterministic output,
stable IDs, pinned-toolchain checks, no vacuous pass paths, centralized
explicit adapters (no semantic normalization beyond documented ones), and
proper distinction of oracle errors/rejected cases. Finding CR-004 (Low):
`oracle_cli.py`, `generate_golden.py`, and `gen_unicode_tables.py` lacked a
runtime CPython 3.12.3 guard despite documented intent (and the Phase 3 report's
claim about `oracle_cli.py`). Fixed with `ensure_oracle_interpreter` and
generator guards; regression test verifies rejection under the driver Python
3.13. INFO-006 notes the full runner executes Phase 3 suites via both
`run_phase3.py` and pytest wrappers (intentional redundancy).

## 14. Documentation findings

Reviewed `README.md`, `API_SCOPE.md`, `REGEX_SYNTAX.md`, `ARCHITECTURE.md`,
`COMPATIBILITY_MATRIX.md`, `IMPLEMENTATION.md`, `ERRORS.md`, `SECURITY.md`,
`TESTING_STRATEGY.md`, and Phase 1–3 reports. Findings CR-005/CR-006/INFO-001:
corrected replacement error category/size example in the historical
`API_SCOPE.md` proposal (with Phase 4 note), corrected `SECURITY.md` memory
coverage, corrected stale 50→56 extra-pair counts, updated
`ERRORS.md` raised-by/error messages, updated `IMPLEMENTATION.md` to the final
reviewed source model, and added an implementation-delta note to
`ARCHITECTURE.md`. Updated `README.md` status, Phase 4 docs links, and current
test counts. Historical Phase 1–3 reports and proposals were preserved. The
README Quick start example was compiled and executed with pinned Mojo and
produced the documented output; local Markdown links validated with zero
broken links (180 local links checked). No unsupported feature is advertised.

## 15. Code-quality findings

Removed verified unused imports/dead helper/unused constant (CR-007) in
`pattern.mojo`, `unicode.mojo`, `compiler.mojo`, `engine.mojo`, `parser.mojo`,
`replacement.mojo`, and `common.mojo`; retained documented reserved
`pattern_error` and test-used checked arithmetic helpers. Ruff check clean;
Ruff format clean; `py_compile` clean for all Python files; TOML parsed;
whitespace clean. No misleading comments or inconsistent naming found in the
reviewed production code; no broad exception swallowing in production.

## 16. Severity summary

| Severity | Count | IDs |
|---|---:|---|
| Critical | 0 | — |
| High | 0 | — |
| Medium | 2 | CR-001, CR-002 |
| Low | 5 | CR-003, CR-004, CR-005, CR-006, CR-007 |
| Informational | 6 | INFO-001 … INFO-006 |

No severity was inflated; CR-002 is rated Medium because public API paths
could not construct malformed `Program` values, while the gap contradicted the
defense-in-depth safety claim.

## 17. Findings fixed

CR-001 through CR-007 were fixed:

- **CR-001:** `Match.group_named` skips unnamed entries; empty name raises
  `value: no such group`. Tests: native `test_api.mojo` and Python
  `test_phase4_regressions.py`.
- **CR-002:** compiler validates repeat/assert/slot metadata; VM guards match
  region, slot reads, capture spans, assertion direction/width, and
  `_raw_from_result` layout. Tests: native `test_compiler.mojo` and
  `test_security.mojo`; existing malformed-bytecode tests still pass.
- **CR-003:** `parse_pattern` enforces `MAX_PATTERN_CODEPOINTS` during
  codepoint collection. Existing tokenizer/adversarial limit tests pass.
- **CR-004:** oracle/golden/Unicode generator tooling rejects non-3.12.3
  interpreters. Test: Python regression guard test (runs under driver 3.13).
- **CR-005–CR-007:** documentation corrections, test counts, and dead-code
  cleanup.

## 18. Findings remaining

No Critical, High, or Medium findings remain unresolved. The six informational
items remain as documented observations/future work:
historical-doc deltas handled by notes (INFO-001); compile/result allocation
overhead reserved for Phase 5 (INFO-002); linebreak category support retained
(INFO-003); conservative double budget charge retained (INFO-004); reserved
`pattern:` error constructor retained (INFO-005); intentional duplicate suite
execution in the full runner (INFO-006). No blocker for Phase 5.

## 19. Tests executed

All final checks were run after the fixes and documentation updates:

| Command | Exit code | Result |
|---|---:|---|
| `MODULAR_HOME=... ./.pixi/envs/default/bin/mojo --version` | 0 | `Mojo 1.2.0 (2016d0cd)` |
| `/usr/bin/python3.12 -c ...` (version/re) | 0 | `3.12.3`, `re` 2.2.1 |
| `.venv/bin/python -c ...` (driver) | 0 | `3.13.14` |
| `.venv/bin/ruff --version` | 0 | `ruff 0.17.4` |
| `PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --check` | 0 | `golden corpus drift check: OK (1306 cases across 9 files)` |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py` | 0 | 44 native tests passed (unicode 5, tokenizer 5, parser 6, compiler 7, vm 6, api 9, security 6); Phase 3 summary `golden=1306/1306 differential=392/392 unicode_matrix=19232/19232 randomized=4134/4134 metamorphic checks=730/730 adversarial=57/57 unicode_tables=OK`; `16 passed`; `re: all tests passed` |
| `.venv/bin/ruff check libraries/re` | 0 | `All checks passed!` |
| `.venv/bin/ruff format --check libraries/re` | 0 | 50 files already formatted |
| `/usr/bin/python3.12` `py_compile` over `libraries/re/**/*.py` (`PYTHONPYCACHEPREFIX=/tmp/...`) | 0 | 28 files compiled |
| `tomllib.load` of `libraries/re/pixi.toml` | 0 | parsed; tasks `['test', 'test-python']` |
| Local Markdown link scan over `libraries/re/**/*.md` | 0 | 0 broken links |
| `git diff --check` | 0 | no whitespace errors |
| Cache scan (`__pycache__`/`*.pyc` under `libraries/re`) | 0 | 0 files |

Additional targeted review probes (before fixes): 202 edge-case operations
produced 2 mismatches, both documented deferred/category differences
(`(?au)` inline flag category; `\N{x}` deferred escape category); 3,066
class/case/API operations produced exactly 2 mismatches, both CR-001
(`group_named("")`), which is now fixed and covered by regression tests. No
benchmarks were run. Pixi task execution was not verified because the Pixi CLI
is unavailable.

## 20. Files created or modified

**Created (Phase 4):**

- `libraries/re/docs/CODE_REVIEW.md`
- `libraries/re/docs/REVIEW_FINDINGS.md`
- `libraries/re/docs/PHASE_4_REPORT.md`
- `libraries/re/tests/python/test_phase4_regressions.py`

**Modified — production:**

- `libraries/re/mojo/mojo_re/match_result.mojo` (CR-001)
- `libraries/re/mojo/mojo_re/compiler.mojo` (CR-002, CR-007)
- `libraries/re/mojo/mojo_re/engine.mojo` (CR-002, CR-007)
- `libraries/re/mojo/mojo_re/parser.mojo` (CR-003, CR-007)
- `libraries/re/mojo/mojo_re/pattern.mojo` (CR-007)
- `libraries/re/mojo/mojo_re/replacement.mojo` (CR-007)
- `libraries/re/mojo/mojo_re/unicode.mojo` (CR-007)
- `libraries/re/mojo/mojo_re/common.mojo` (CR-007)

**Modified — tests/tooling:**

- `libraries/re/tests/native/test_api.mojo` (CR-001 regression)
- `libraries/re/tests/native/test_compiler.mojo` (CR-002 regression)
- `libraries/re/tests/native/test_security.mojo` (CR-002 regression)
- `libraries/re/tests/python/differential/re_oracle_model.py` (CR-004)
- `libraries/re/tests/python/differential/oracle_cli.py` (CR-004)
- `libraries/re/tests/python/golden/generate_golden.py` (CR-004)
- `libraries/re/tools/gen_unicode_tables.py` (CR-004)

**Modified — documentation:**

- `libraries/re/README.md`
- `libraries/re/docs/IMPLEMENTATION.md`
- `libraries/re/docs/SECURITY.md`
- `libraries/re/docs/ERRORS.md`
- `libraries/re/docs/COMPATIBILITY_MATRIX.md`
- `libraries/re/docs/API_SCOPE.md`
- `libraries/re/docs/ARCHITECTURE.md`
- `libraries/re/docs/TESTING_STRATEGY.md`

**Preserved:** all Phase 1 reconnaissance/design documents and probes, the
Phase 2 implementation report, the Phase 3 reports and measured corpus/results
(no expected golden values or Phase 3 counts were changed), `pixi.toml`, and
all unrelated libraries/root files. No public API change, bytecode format
change, or compatibility-scope change was introduced.

## 21. Git working-tree status

Branch `main`, HEAD `f5da19e`. Phase 3 and Phase 4 work remain uncommitted and
interleaved in the working tree (no commit, push, tag, or publication was
performed in Phase 4). Modified tracked files:

```text
 M libraries/re/README.md
 M libraries/re/docs/API_SCOPE.md
 M libraries/re/docs/ARCHITECTURE.md
 M libraries/re/docs/COMPATIBILITY_MATRIX.md
 M libraries/re/docs/ERRORS.md
 M libraries/re/docs/IMPLEMENTATION.md
 M libraries/re/docs/SECURITY.md
 M libraries/re/docs/TESTING_STRATEGY.md
 M libraries/re/mojo/mojo_re/common.mojo
 M libraries/re/mojo/mojo_re/compiler.mojo
 M libraries/re/mojo/mojo_re/engine.mojo
 M libraries/re/mojo/mojo_re/match_result.mojo
 M libraries/re/mojo/mojo_re/parser.mojo
 M libraries/re/mojo/mojo_re/pattern.mojo
 M libraries/re/mojo/mojo_re/replacement.mojo
 M libraries/re/mojo/mojo_re/unicode.mojo
 M libraries/re/tests/native/test_api.mojo
 M libraries/re/tests/native/test_compiler.mojo
 M libraries/re/tests/native/test_security.mojo
 M libraries/re/tests/python/cli/re_cli.mojo
 M libraries/re/tests/python/conftest.py
 M libraries/re/tests/python/test_smoke.py
 M libraries/re/tests/run_tests.py
 M libraries/re/tools/gen_unicode_tables.py
```

Untracked Phase 3/4 artifacts under `libraries/re/`:

```text
?? libraries/re/docs/CODE_REVIEW.md
?? libraries/re/docs/PHASE_3_COMPATIBILITY_REPORT.md
?? libraries/re/docs/PHASE_3_REPORT.md
?? libraries/re/docs/PHASE_4_REPORT.md
?? libraries/re/docs/REVIEW_FINDINGS.md
?? libraries/re/tests/python/adversarial/
?? libraries/re/tests/python/differential/
?? libraries/re/tests/python/golden/
?? libraries/re/tests/python/metamorphic/
?? libraries/re/tests/python/randomized/
?? libraries/re/tests/python/run_phase3.py
?? libraries/re/tests/python/test_phase4_regressions.py
?? libraries/re/tests/python/test_unicode_tables.py
?? libraries/re/tests/reports/
```

All changes are confined to `libraries/re/`; no caches remain; no unrelated
files or libraries were modified.

## 22. Phase 5 readiness assessment

Phase 4 exit criteria are met: all production modules reviewed; tokenizer/
parser/compiler/VM/capture-rollback/budget invariants assessed; malformed
program handling hardened; Unicode provenance verified without blockers;
replacement behavior reviewed; security documentation matches actual
guarantees; testing infrastructure reviewed and its oracle guard strengthened;
documentation aligned with implementation; all Medium/Low findings fixed with
regression tests; no Critical/High findings; Phase 1–3 artifacts intact. The
library is correct and maintainable within the documented v0.1.0 scope.

Phase 5 (Performance Benchmarking & Analysis) can begin. Candidate areas
recorded for measurement include compile-time copy chains, `Match`
materialization in `findall`/`split`/`sub`, `copy_string`, linear extra-case/
range scans, and input decoding; no optimization was performed or benchmarked
in Phase 4.

**PHASE 4 COMPLETE — READY FOR PHASE 5**
