# Code Review — `mojo_re` v0.1.0 (Phase 4)

**Scope:** engineering review of the native Mojo regex implementation, Unicode
generator, testing infrastructure, and documentation for the approved v0.1.0
scope. No feature expansion or performance tuning was performed.

**Inputs inspected:** all Phase 1–3 reports and design documents; the complete
production package (`libraries/re/mojo/mojo_re/`); the complete test
infrastructure (`libraries/re/tests/`); the Unicode generator
(`libraries/re/tools/gen_unicode_tables.py`); `libraries/re/pixi.toml`;
`libraries/re/README.md`; and the Phase 3 result report
(`libraries/re/tests/reports/phase3_results.json`).

**Method:** line-by-line source review, invariant tracing across
tokenizer → parser → AST → compiler → VM → Match/Pattern, documentation
cross-checks against source, and focused CPython 3.12.3 differential probes
(202 + 3,066 additional operation cases during review, beyond the existing
corpus). All findings are recorded in [`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md).
No benchmark was run during Phase 4; performance observations are recorded for
Phase 5 only.

## 1. Modules reviewed

| Module | Review result |
|---|---|
| `common.mojo` | Flags, limits, error constructors, checked arithmetic sound. Removed unused `TYPE_FLAGS`; documented reserved `pattern_error`. |
| `ast.mojo` | Flat arena and width arithmetic sound; child/sibling links are validated by parser construction and compiler traversal. |
| `tokens.mojo` | Codepoint positions, escapes, class/numeric scanners, `getuntil`, trailing backslash, and pattern limit verified. No behavioral defect found. |
| `unicode.mojo` / `unicode_tables.mojo` | Bounds-safe binary/linear lookups, immutable `comptime` tables, deterministic generator and provenance verified. Simple-case-fold boundary accurately documented. Removed two unused imports. |
| `parser.mojo` | Precedence, group numbering/uniqueness, lookbehind context, fixed-width inputs, quantifiers, inline/scoped flags, verbose mode, deferred rejection, and flat-link construction reviewed. Added early pattern-limit enforcement; removed unused imports. |
| `compiler.mojo` | Instruction emission, repeat/assert lowering, Phase 2 nested-assertion reservation fix, and index validation reviewed. Extended validation of repeat/assert metadata and slot layout (CR-002). |
| `engine.mojo` | Iterative VM, branch frame ordering, greedy/lazy repeats, anchors/boundaries, backreferences, assertions, capture undo log, shared budget, and memory bounds reviewed. Hardened malformed-program guards (CR-002); removed unused imports. |
| `match_result.mojo` | Span/text ownership, accessors, named lookup, groupdict, regs, expand reviewed. Fixed empty-name `group_named` defect (CR-001). |
| `pattern.mojo` | Clamping, iteration/must-advance, findall shape, split, sub/subn, match materialization, and output accounting reviewed. Removed unused import. |
| `replacement.mojo` | Template grammar, octal/unknown-escape handling, unmatched groups, output guard reviewed. Removed dead helper; no behavioral defect found. |
| `api.mojo` / `__init__.mojo` | Public exports and signatures match the documented v0.1.0 adaptations; no API additions or renames. |
| `tools/gen_unicode_tables.py` | Deterministic generation and provenance verified; added pinned-interpreter guard (CR-004). |
| `tests/` | Native tests, oracle/differential harness, golden corpus, randomized, metamorphic, adversarial, Unicode matrix, table integrity, smoke tests, and runners reviewed. Added regression tests and oracle guards (CR-001, CR-004). |

## 2. Architecture assessment

The implementation matches the approved Phase 1 architecture: a native
tokenizer, recursive-descent parser over a flat AST arena, bytecode compiler,
and iterative bounded backtracking VM. Dependencies are acyclic in the
documented direction (`common`/`unicode`/`tokens`/`ast` → `parser` →
`compiler` → `engine` → `match_result`/`pattern` → `api` → `__init__`).
No production module imports `api`, and `__init__` re-exports only the
approved public surface.

Separation of concerns is coherent: compilation metadata lives in `Program`,
matching state is operation-local (`DecodedText`, slots, frames, undo log),
and results are owned `Match`/`String`/list values. `Match` holds no borrowed
references; no unsafe pointers or unmanaged memory are used. Parser and
compiler recursion is bounded by `MAX_NESTING_DEPTH`; VM matching is iterative
except for nested assertion subprograms, which are bounded by the same depth.

Observations (non-blocking, documented for Phase 5 in `REVIEW_FINDINGS.md`):
- Compile-time data is copied several times (`parse_pattern` → `Parser`/
  `Tokenizer` → `ParsedPattern` → `Compiler` → `Program` → `Pattern`), and
  `Tokenizer` copies its input list. These are performance/memory concerns, not
  correctness issues; no optimization was attempted in Phase 4.
- `Program.flags`/`Program.names` duplicate `Pattern` metadata but are asserted
  by native compiler tests; retained.
- `findall`, `split`, and `sub` construct a full `Match` (copying all captured
  texts) even when only a subset is needed; recorded for Phase 5.

## 3. Tokenizer and parser assessment

The tokenizer emits `TOK_CHAR`, `TOK_ESCAPE`, and `TOK_END` with codepoint
positions; trailing backslash and malformed escape conditions are
deterministic. Character classes parse initial `]`/`-`, negation, ranges,
category escapes, octal/hex/Unicode escapes, and reject category ranges and
out-of-range octal values consistently with observed CPython behavior. Parser
precedence, alternation/concatenation flattening, group numbering, duplicate
name checks, open-group and same-lookbehind reference checks, lookbehind
context handling, quantifier bounds, lazy/possessive handling, inline/global
flags, scoped flags, verbose comments, and deferred-syntax rejection were
reviewed and probed (including brace literals, comments with escaped `)`,
global flags after comments, `{,m}`/`{,}`, octal disambiguation, class edge
cases, and Unicode group names) with no behavioral mismatch beyond documented
deferred/category choices.

One review fix is in this area: `parse_pattern` previously converted the whole
pattern `String` to `List[Int]` before `Tokenizer` enforced
`MAX_PATTERN_CODEPOINTS`. It now checks the limit while collecting codepoints
(CR-003), retaining the tokenizer guard. Flat AST child/sibling links are
initialized to `-1` and linked once by `_concat_node`/`_branch_node`; no
invalid node references were found.

## 4. Compiler assessment

The compiler lowers the flat arena into flat instructions, character-class
tables, repeat metadata, and assertion metadata. Repeat lowering preserves
greedy/lazy branch ordering, empty-progress handling, and distinct undo-logged
slots for count/start. The Phase 2 nested-assertion fix is present and
correct: the assertion entry (`AssertInfo`) is appended and its index emitted
before compiling the child subprogram, so nested assertions get distinct
indices; each subprogram terminates with `OP_MATCH`. Jump targets, class/
repeat/assertion indices, capture slots, and backreference indices were
validated before Phase 4.

Phase 4 hardening (CR-002) extends validation to capture-slot layout, repeat
slot ranges/bounds, assertion direction/width, assertion subprogram
start/continuation bounds, and required `OP_MATCH` termination. Compiler
failures occur before a `Program` is returned; no partially valid program is
exposed.

## 5. VM assessment

The VM is iterative with an explicit `(pc, pos, undo_mark)` frame stack and an
undo log for slot mutations. Branch ordering (greedy/lazy), repetition state,
backreferences, anchors/boundaries, region semantics, and assertions were
reviewed and matched CPython in the existing suites and additional probes.
Empty-progress repeats cannot loop indefinitely; search progression and
`must_advance` behavior matched CPython, including lazy empty patterns.

Capture rollback was traced through all paths: `_set_slot` records the previous
value before mutation; `OP_SPLIT` and `OP_REPEAT_CHECK` frames store the undo
mark; failure restores down to that mark, restoring captures, `last_slot`, and
repeat counters. Assertion subruns receive a copy of `slots`; positive
assertions commit changed slots through `_set_slot` (outer undo log), while
negative assertions discard subrun state. Probes for captures inside positive
and negative assertions, repeated/optional groups, and lastindex/lastgroup
matched CPython.

The shared `MatchBudget` is threaded through `_run_vm`, nested assertion
subprograms, search-position scanning, and all iteration operations; exhaustion
raises `limit: match step budget exceeded` and is distinct from no-match.
Budget is charged at instruction entry and on failed-branch backtrack (a
conservative double charge on failure; documented, not a defect).

Phase 4 hardening (CR-002) adds region validation at `_run_vm` entry,
`_require_slot` for repeat/backreference slot reads, capture-span bounds against
`DecodedText.length`, assertion direction/non-negative-width checks, and
group/last-slot validation in `_raw_from_result`. These close unguarded direct
list/index accesses reachable only via hand-built malformed internal
`Program` values; public API paths always produce validated programs. No
ReDoS immunity is claimed.

## 6. Pattern, Match, and public API assessment

Documented adaptations are preserved exactly: top-level `match_prefix`,
`Pattern.match`, `endpos = -1` sentinel and region clamping, uniform
`findall` rows, eager `finditer`, `split` optional elements, `lastindex = -1`,
`group_named` named lookup, omitted Python-only members, and deterministic
error categories. No public API was added or renamed.

Review found one in-scope defect: `Match.group_named("")` returned the first
unnamed group because the shared name list uses `""` for unnamed groups
(CR-001). The lookup now skips empty names and raises `value: no such group`,
matching the documented unknown-name contract and CPython's `IndexError`
category. Regression coverage is in native and Python tests.

## 7. Unicode assessment

The generated tables are immutable `comptime` tuples with bounds-checked binary
searches for range tables and linear scans for small pair tables. Provenance is
recorded in the generated module (`UNICODE_VERSION = "15.0.0"`,
`CPYTHON_ORACLE_VERSION = "3.12.3"`, `TABLE_SOURCE`) and generated from
CPython 3.12.3 stdlib data by `tools/gen_unicode_tables.py`. The generator is
deterministic (two runs byte-identical; checked-in table matches), and no
external runtime dependency exists. Licensing: CPython reference is PSF-2.0
(behavioral reference only; no source copied), and Unicode Character Database
data is under the Unicode License. Root `THIRD_PARTY_NOTICES.md` integration
belongs to Phase 6; no licensing blocker was found.

Behavior for `\d`, `\w`, `\s`, boundaries, ranges, ASCII mode, simple case
folding, and `_EXTRA_CASES` matched CPython across the Phase 3 corpus/matrix and
additional class-extra probes. Full multi-codepoint `casefold()` is an
intentional v0.1.0 limitation and remains documented as such. The
`LINEBREAK_RANGES`/`is_linebreak`/`CAT_LINEBREAK` support is generated and
tested at helper level but no v0.1.0 parser construct emits those category
bits; recorded as informational (INFO-003) rather than removed.

## 8. Replacement assessment

Template parsing handles `\g<name>`, `\g<number>`, `\g<0>`, numeric references,
triple-octal disambiguation, standard escapes, unknown ASCII-letter errors, and
preservation of unknown non-ASCII-letter escapes (the Phase 2 regression fix
remains correct). Malformed templates and references produce `replacement:`
errors. Unmatched groups expand to empty strings; `Match.expand` shares the
parser/expander. Output accounting uses `checked_output_add` before appending;
the guard's scope (`sub`/`subn`/`Match.expand`) and its non-guarantees for
split/findall/finditer/Match materialization are now stated explicitly in
`SECURITY.md`.

## 9. Security assessment

All five documented limits (`MAX_PATTERN_CODEPOINTS`, `MAX_GROUPS`,
`MAX_NESTING_DEPTH`, `MAX_MATCH_STEPS`, `MAX_OUTPUT_BYTES`), repeat bounds,
lookbehind width, and checked arithmetic are enforced at the documented
locations. Phase 4 corrected documentation that could have implied broader
output-byte coverage than exists (CR-006), hardened malformed internal
`Program` handling (CR-002), and moved pattern-length enforcement ahead of
full codepoint-list construction (CR-003). The residual risks remain as
documented: bounded backtracking is not linear-time and not ReDoS-immune; the
step budget is not publicly configurable; the 1 GiB guard tracks logical bytes,
not process RSS; result materialization (including nested captures) and
compiled-pattern memory are not covered by the output guard. No security
overclaim remains.

## 10. Testing infrastructure assessment

- **Reproducibility:** fixed seeds (`20261227`, `20261228`, `20261229`),
  sorted JSON serialization, stable case IDs, recorded environment metadata,
  and pinned toolchain checks are present.
- **Oracle integrity:** CPython 3.12.3 is invoked through
  `/usr/bin/python3.12`; the driver Python 3.13 never evaluates regex behavior;
  oracle failures and rejected cases are distinguished from passing
  comparisons. Review found that direct script invocation lacked a runtime
  interpreter guard despite documented intent; Phase 4 added guards to
  `oracle_cli.py`, `generate_golden.py`, and `gen_unicode_tables.py` (CR-004).
- **Test quality:** no vacuous pass paths were found; comparisons preserve
  spans, text, groups, counts, splits, and substitutions; adapters are
  centralized and documented; overrides are limited to the documented
  scope/domain/category differences; golden metadata/IDs/counts are validated;
  result normalization does not hide semantic differences.
- **Coverage:** all 14 implemented operations, all supported syntax groups,
  Unicode classes/case pairs, error categories, deferred rejection, resource
  limits, and metric/property checks are covered. `run_phase3.py` exits
  non-zero on any failed suite, and `run_tests.py` propagates failures.
- **Observation:** `run_tests.py` executes the Phase 3 suites via
  `run_phase3.py` and then again through pytest wrappers; this is redundant
  validation time but exercises both report and pytest paths
  (INFO-006).

## 11. Documentation assessment

Documentation was cross-checked against source and test evidence:

- `README.md` API exports, syntax summary, deferrals, examples, toolchain, and
  Phase 3 results matched the implementation; status and test counts updated
  for Phase 4.
- `ERRORS.md` categories and messages matched source, except the raised-by list
  included modules without production `value:` call sites; corrected, and new
  Phase 4 invariant messages documented.
- `API_SCOPE.md` historical error table listed malformed replacement templates
  under `parse:`; corrected with an explicit Phase 4 note (CR-005).
- `COMPATIBILITY_MATRIX.md` contained a stale "50 extra cases" count and an
  incomplete category list; corrected to 56/actual categories, with a Phase 4
  update section preserving Phase 3 measured results.
- `SECURITY.md` limit/output/result-memory wording was corrected and clarified
  (CR-006); Phase 4 hardening/results recorded.
- `IMPLEMENTATION.md` updated for Phase 4 validation/hardening and final status.
- Phase 1 proposal `ARCHITECTURE.md` received an implementation-delta note
  (module name, 56 extra pairs, pointer to final docs); historical proposals
  and Phase 1–3 reports were preserved.
- All local Markdown links validated; no placeholder paths or obsolete
  filenames remain in current documentation.

## 12. Finding summary

| ID | Severity | Summary | Status |
|---|---|---|---|
| CR-001 | Medium | `Match.group_named("")` matched first unnamed group | Fixed |
| CR-002 | Medium | Malformed internal `Program` metadata/slot accesses lacked validation/guards | Fixed |
| CR-003 | Low | Pattern size limit enforced after full codepoint-list allocation | Fixed |
| CR-004 | Low | Oracle/generator scripts lacked runtime CPython 3.12.3 guard | Fixed |
| CR-005 | Low | `API_SCOPE.md` replacement error category/size message drift | Fixed |
| CR-006 | Low | `SECURITY.md` output-guard/result-memory coverage imprecise | Fixed |
| CR-007 | Low | Unused imports/dead helper/constant | Fixed |
| INFO-001 | Informational | Historical Phase 1 document deltas (module name, extra pairs) | Noted/patched |
| INFO-002 | Informational | Redundant compile-time copies and Match-materialization overhead | Phase 5 candidate |
| INFO-003 | Informational | Linebreak category/table not emitted by v0.1.0 parser | Reserved/retained |
| INFO-004 | Informational | Failure path double-charges step budget | Documented/conservative |
| INFO-005 | Informational | `pattern:` error category is reserved with no call site | Documented |
| INFO-006 | Informational | Phase 3 suites run twice in full runner | Intentional |

No Critical or High findings. All Medium and Low findings were fixed; no
Medium finding was deferred.

## 13. Fixed findings

Detailed evidence and regression coverage are in
[`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md). Production code changes:
`match_result.mojo` (CR-001); `compiler.mojo` and `engine.mojo` (CR-002);
`parser.mojo` (CR-003); unused-import/dead-code cleanup in `common.mojo`,
`compiler.mojo`, `engine.mojo`, `parser.mojo`, `pattern.mojo`, `replacement.mojo`,
and `unicode.mojo` (CR-007). Test-infrastructure changes: interpreter guards in
`re_oracle_model.py`, `oracle_cli.py`, `generate_golden.py`, and
`tools/gen_unicode_tables.py` (CR-004); new regression tests (CR-001/CR-002).
Documentation corrections are listed in Section 11.

## 14. Unresolved findings

No Critical, High, or Medium findings remain unresolved. The informational
items in Section 12 are documented observations: performance-related copies and
result materialization belong to Phase 5; historical Phase 1 documents are
retained with notes; reserved/unused-error and linebreak helpers are
intentional or documented. No release-blocking architectural issue was found.

## 15. Final engineering assessment

The implementation is a coherent, native Mojo engine with explicit ownership,
validated compilation, iterative bounded execution, deterministic resource
limits, and strong CPython 3.12.3 differential evidence within the documented
scope. Phase 4 found and fixed one public lookup defect and closed
defense-in-depth gaps around malformed internal programs, tightened oracle
integrity, and corrected documentation drift. The code is maintainable and
ready for Phase 5 performance benchmarking without further scope changes.
