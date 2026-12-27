# Review Findings Register — `mojo_re` v0.1.0 (Phase 4)

This register records every finding from the Phase 4 code review of the native
Mojo regex library. Severity definitions:

| Severity | Meaning |
|---|---|
| Critical | Fundamental correctness, memory-safety, or release-blocking security issue |
| High | Serious behavioral defect, architectural flaw, or data-integrity issue |
| Medium | Maintainability, reliability, documentation, or meaningful compatibility issue |
| Low | Minor clarity, consistency, or cleanup issue |
| Informational | Observation or future improvement |

No Critical or High findings were identified. All Medium and Low findings were
fixed during Phase 4. Informational items are recorded for Phase 5 or future
work.

## Summary

| ID | Severity | Affected area | Summary | Status |
|---|---|---|---|---|
| CR-001 | Medium | `match_result.mojo` | `Match.group_named("")` matched the first unnamed group | Fixed |
| CR-002 | Medium | `compiler.mojo`, `engine.mojo` | Malformed internal `Program` metadata and direct slot reads lacked validation/runtime guards | Fixed |
| CR-003 | Low | `parser.mojo` | Pattern codepoint limit enforced after full codepoint-list allocation | Fixed |
| CR-004 | Low | Oracle/generator tooling | Scripts had no runtime CPython 3.12.3 interpreter guard | Fixed |
| CR-005 | Low | `docs/API_SCOPE.md` | Replacement error category and `size:` example drifted from implementation | Fixed |
| CR-006 | Low | `docs/SECURITY.md` | Output-guard and result-memory non-guarantees were imprecise | Fixed |
| CR-007 | Low | Production modules | Unused imports, dead helper, unused constant | Fixed |
| INFO-001 | Informational | Phase 1 proposal docs | Historical module-name/count deltas | Noted/patched |
| INFO-002 | Informational | Compile/result paths | Redundant copies and Match materialization overhead | Phase 5 candidate |
| INFO-003 | Informational | `unicode.mojo`/`common.mojo`/`engine.mojo` | Linebreak category/table not emitted by v0.1.0 syntax | Reserved/retained |
| INFO-004 | Informational | `engine.mojo` | Failure path charges the step budget twice | Documented/conservative |
| INFO-005 | Informational | `common.mojo` | `pattern:` error category has no production call site | Documented/reserved |
| INFO-006 | Informational | `tests/run_tests.py` | Phase 3 suites run twice in full runner | Intentional |

---

## CR-001 — `Match.group_named("")` returns the first unnamed group

- **ID:** CR-001
- **Severity:** Medium (behavioral/compatibility defect on the public API)
- **Affected file:** `libraries/re/mojo/mojo_re/match_result.mojo`
- **Function/module:** `Match.group_named`
- **Root cause:** The parser stores group names in a list indexed by group
  number, using the empty string as the sentinel for unnamed groups
  (`names[0] = ""`, unnamed groups `""`). `group_named` compared the requested
  name against every entry without skipping empty names, so a request for
  `""` matched the first unnamed group.
- **Reproduction evidence:** Review differential probe cases `p2_0001` and
  `p2_0002`:
  - pattern `(a)`, string `a`, `group_named("")` returned `"a"` in Mojo;
    CPython `re.match("(a)", "a").group("")` raises `IndexError: no such
    group`.
  - pattern `(?P<x>a)(b)`, string `ab`, `group_named("")` returned `"b"` in
    Mojo; CPython raises `IndexError: no such group`.
  The 3,066-case Phase 4 probe batch reported these as the only
  `expected_error_but_matched` mismatches; the 202-case probe batch had none
  for this behavior.
- **Impact:** A caller deriving a group name (for example from configuration or
  an untrusted string) could silently receive the wrong capture instead of the
  documented unknown-name error. This violates the documented contract
  (`group_named` unknown names raise `value: no such group`) and CPython's
  error category.
- **Recommended correction:** Skip unnamed entries (`names[g].byte_length() ==
  0`) when comparing; keep the existing `value_error("no such group")`.
- **Fixed:** Yes. `Match.group_named` now requires a non-empty stored name
  before comparing.
- **Regression coverage:**
  - Native: `tests/native/test_api.mojo::test_group_named_empty_name_regression`.
  - Python differential: `tests/python/test_phase4_regressions.py::test_group_named_empty_name_regression`
    (unnamed-only, mixed named/unnamed, valid named lookup, unknown-name cases
    compared live against CPython 3.12.3).

## CR-002 — Malformed internal `Program` metadata lacked validation/runtime guards

- **ID:** CR-002
- **Severity:** Medium (defense-in-depth memory-safety/security gap; not
  reachable through public API inputs)
- **Affected files/functions:** `libraries/re/mojo/mojo_re/compiler.mojo`
  (`Compiler._validate`); `libraries/re/mojo/mojo_re/engine.mojo` (`_run_vm`,
  `_raw_from_result`, slot reads in `OP_BACKREF`/`OP_REPEAT_MARK`/
  `OP_REPEAT_CHECK`, assertion setup).
- **Root cause:** Compiler validation checked instruction operands but not
  `RepeatInfo` slot indices/bounds, `AssertInfo` direction/width/subprogram/
  termination, or capture-slot layout. The VM also had direct list reads
  (`slots[info.count_slot]`, `slots[info.start_slot]`, backreference slots,
  `result.slots[...]`, `result.slots[program.last_slot]`) and used assertion
  `width` to compute a sub-run position without runtime validation. A
  hand-built malformed `Program` (or a future compiler bug) could therefore
  read out of bounds or run an assertion from an invalid region. Public API
  inputs always produce compiler-validated programs, so normal callers were
  unaffected.
- **Reproduction evidence:** Source inspection identified unguarded indexing at
  the listed sites and missing validation checks. Native regression tests now
  construct malformed `Program`/`RepeatInfo`/`AssertInfo` values directly and
  assert deterministic `compile:`/`match:` errors instead of out-of-bounds
  access:
  - `tests/native/test_compiler.mojo::test_malformed_metadata_validation`
    (bad repeat slot; assertion subprogram not terminated by `OP_MATCH`).
  - `tests/native/test_security.mojo::test_malformed_metadata_protection`
    (`OP_REPEAT_MARK`/`OP_REPEAT_CHECK` with out-of-range slot metadata,
    backreference group vs slot-layout mismatch, out-of-range `last_slot`,
    negative assertion width, invalid assertion direction).
- **Impact:** Defense-in-depth violation only: malformed internal programs
  could cause out-of-bounds list access (or undefined behavior in Mojo) rather
  than a deterministic `match:` error, contradicting the documented safety
  property that malformed bytecode cannot cause out-of-bounds access. No
  public-API path triggered it.
- **Recommended correction:** Extend compiler validation to all metadata
  invariants; add runtime region validation and slot/span/assertion guards in
  the VM and `_raw_from_result`. Keep the validation defensive and cheap.
- **Fixed:** Yes.
  - `compiler.mojo`: validates group count, capture-slot layout, repeat
    slot ranges/distinctness/bounds, assertion direction/width/subprogram/
    continuation and `OP_MATCH` termination.
  - `engine.mojo`: `_require_slot` guards direct/undo slot access;
    `_run_vm` validates initial region; `OP_BACKREF` bounds capture spans;
    `OP_ASSERT` validates direction and non-negative width; `_raw_from_result`
    validates group/last-slot layout and now propagates `raises`.
  - New deterministic messages documented in `ERRORS.md`.
- **Regression coverage:** The two native tests above; existing
  `test_malformed_bytecode_protection` and full native/Python suites re-run.

## CR-003 — Pattern-size limit checked after full codepoint-list allocation

- **ID:** CR-003
- **Severity:** Low (resource-limit ordering; no compatibility change)
- **Affected file:** `libraries/re/mojo/mojo_re/parser.mojo`
- **Function/module:** `parse_pattern` (with `tokens.mojo::Tokenizer.__init__`
  retaining the existing guard)
- **Root cause:** `parse_pattern` iterated the entire pattern `String` into a
  `List[Int]` before constructing `Tokenizer`, which is where
  `MAX_PATTERN_CODEPOINTS` was enforced. An over-limit pattern therefore
  allocated a full codepoint list (and a second copy inside `Tokenizer`) before
  being rejected. The limit was still enforced deterministically.
- **Reproduction evidence:** Source inspection; existing Python adversarial
  case `pattern_length_over_limit` compiles `"a" * 1,048,577` and expects
  `limit: pattern too long`. Behavior is unchanged after the fix.
- **Impact:** Avoidable memory amplification for very large hostile pattern
  inputs before deterministic rejection; part of the Phase 4 goal to enforce
  limits before dangerous allocation where possible. The caller-owned input
  `String` already exists in memory.
- **Recommended correction:** Check the limit while collecting codepoints:
  raise `limit: pattern too long` once `len(cps) >= MAX_PATTERN_CODEPOINTS`
  before appending another codepoint; keep the tokenizer guard as defense in
  depth.
- **Fixed:** Yes.
- **Regression coverage:** Existing `tests/python/adversarial/test_adversarial.py`
  exact/over pattern-length cases and `tests/native/test_tokenizer.mojo::test_pattern_length_limit`
  continue to pass. No new test was added because the observable contract is
  unchanged and the improvement is allocation ordering.

## CR-004 — Oracle/generator scripts lacked runtime CPython 3.12.3 guard

- **ID:** CR-004
- **Severity:** Low (test-infrastructure/oracle integrity)
- **Affected files/functions:**
  - `libraries/re/tests/python/differential/re_oracle_model.py`
    (`ensure_oracle_interpreter` added)
  - `libraries/re/tests/python/differential/oracle_cli.py` (`main`)
  - `libraries/re/tests/python/golden/generate_golden.py` (`main`)
  - `libraries/re/tools/gen_unicode_tables.py` (`main`)
- **Root cause:** Docstrings (and the Phase 3 report's claim that
  `oracle_cli.py` enforces the strict 3.12 oracle) stated the requirement, but
  none of these scripts checked `sys.version_info` at runtime. The automated
  runner always invoked `/usr/bin/python3.12` (and
  `re_diff_support.check_oracle_python` verifies the pinned path), so suite
  runs were correct; direct/manual invocation under Python 3.13 could evaluate
  or generate non-oracle data.
- **Reproduction evidence:** Source inspection showed no version check in the
  scripts or oracle model; the Phase 3 report's "startup check" wording was
  inaccurate at Phase 3 close. New test runs each script with the driver Python
  3.13 and asserts non-zero exit with `requires CPython 3.12.3`.
- **Impact:** Oracle/golden/Unicode-data integrity risk for manual or
  misconfigured invocation; no library runtime dependency.
- **Recommended correction:** Centralize an interpreter guard and call it at
  the start of each script; fail with a clear `SystemExit` message. Keep
  automated invocation on `/usr/bin/python3.12`.
- **Fixed:** Yes. `ensure_oracle_interpreter()` checks exact
  `(3, 12, 3)`; `oracle_cli.py` and `generate_golden.py` call it before
  argument parsing; `gen_unicode_tables.py` performs the same check before
  writing.
- **Regression coverage:**
  `tests/python/test_phase4_regressions.py::test_oracle_tools_reject_non_oracle_python`
  invokes all three scripts with the driver interpreter (skipped only if the
  driver itself is 3.12.3) and asserts refusal, no output file created, and the
  expected message.

## CR-005 — `API_SCOPE.md` replacement error category and `size:` example drift

- **ID:** CR-005
- **Severity:** Low (documentation accuracy)
- **Affected file:** `libraries/re/docs/API_SCOPE.md`
- **Section/module:** Section 6 error contract table (and top status note)
- **Root cause:** The Phase 1 design draft listed malformed replacement
  templates under `parse:` and gave `parse: bad escape \x at position 0` as an
  example; the Phase 2 implementation and `ERRORS.md` report replacement
  failures as `replacement:`. The `size:` example text also did not match the
  implemented `size: output exceeds 1073741824 bytes` message. Because
  `API_SCOPE.md` is preserved as a Phase 1 proposal, the drift was not
  corrected during implementation.
- **Reproduction evidence:** `API_SCOPE.md` Section 6 versus `ERRORS.md`,
  `replacement.mojo`, and golden replacement/error cases (for example
  `replacement: bad escape \q` in the golden errors corpus).
- **Impact:** Contributor/user confusion about replacement error categories.
  No runtime defect.
- **Recommended correction:** Add a Phase 4 implementation note and correct the
  table row/examples, pointing to `ERRORS.md` as authoritative.
- **Fixed:** Yes. A Phase 4 note was added at the top and after the error
  table; the `parse:` row no longer claims replacement templates use `parse:`;
  the `size:` example now uses the implemented message; `group_named` notes
  empty-string unknown names.
- **Regression coverage:** Documentation review and local link validation; no
  code change.

## CR-006 — `SECURITY.md` output-guard/result-memory coverage imprecise

- **ID:** CR-006
- **Severity:** Low (documentation/security claim accuracy)
- **Affected file:** `libraries/re/docs/SECURITY.md`
- **Sections:** 2 limits table, 4 memory behavior, 6 residual risks, header
  status
- **Root cause:** The text could be read as suggesting `MAX_OUTPUT_BYTES`
  covered `split`/result accumulation, and did not explicitly say that
  `split` pieces, `findall`/`finditer` result lists, and `Match` captured-text
  materialization (including nested-group amplification) are outside the
  output-byte guard. It also implied `checked_output_mul` was a production
  enforcement path, whereas production uses `checked_output_add` and
  `checked_working_add` (the multiplication helper is unit-tested).
- **Reproduction evidence:** `append_output`/`expand_into` are used by
  `sub`/`subn`/`Match.expand`; `Pattern.split` uses slices and a `List`;
  `Pattern._make_match` copies group texts; `checked_output_mul` has no
  production call site (only native tests).
- **Impact:** Overstated memory-protection expectation for callers retaining
  results; documentation risk, no runtime behavior change.
- **Recommended correction:** State exact enforcement points and explicit
  non-guarantees; note nested capture amplification; update status to Phase 4
  reviewed and record hardening results.
- **Fixed:** Yes. Sections 2, 4, 5, 6 updated; new Section 9 records Phase 4
  review results.
- **Regression coverage:** Documentation review; no code behavior change.

## CR-007 — Unused imports, dead helper, unused constant

- **ID:** CR-007
- **Severity:** Low (maintainability/cleanup)
- **Affected files:** `libraries/re/mojo/mojo_re/pattern.mojo`,
  `unicode.mojo`, `compiler.mojo`, `engine.mojo`, `parser.mojo`,
  `replacement.mojo`, `common.mojo`
- **Root cause:** Iterative implementation left unused imports
  (`value_error` in `pattern.mojo`/`unicode.mojo`, `ASCII`/`UNICODE` in
  `unicode.mojo`, `ASCII`/`IGNORECASE` in `engine.mojo`, `MAX_REPEAT` in
  `compiler.mojo`, `Token`/`CAT_LINEBREAK`/`CAT_NOT_LINEBREAK` in
  `parser.mojo`), unused helper `_cp_to_string` in `replacement.mojo`, and
  unused `TYPE_FLAGS` constant in `common.mojo`.
- **Reproduction evidence:** Static reference search showed no uses outside
  import/definition locations. `pattern_error` (reserved per `ERRORS.md`) and
  linebreak category bits/helpers are intentionally retained (INFO-003/005).
- **Impact:** Maintainability noise only; no behavioral effect.
- **Recommended correction:** Remove confirmed-unused imports/helper/constant;
  retain documented reserved symbols.
- **Fixed:** Yes.
- **Regression coverage:** All native modules recompiled and tests rerun.

---

## Informational findings

### INFO-001 — Historical Phase 1 document deltas

- **Severity:** Informational
- **Affected files:** `docs/ARCHITECTURE.md`, `docs/COMPATIBILITY_MATRIX.md`,
  `docs/API_SCOPE.md`
- **Observation:** `ARCHITECTURE.md` is a Phase 1 proposal naming `match.mojo`
  (implementation uses `match_result.mojo`) and estimating 50 extra-case pairs
  (generated table has 56). `COMPATIBILITY_MATRIX.md` also listed 50.
- **Action:** Preserved historical proposals; added Phase 4 notes and corrected
  the stale 50→56 counts in the proposal/matrix where authoritative; final
  architecture remains in `IMPLEMENTATION.md`.

### INFO-002 — Compile-time and result-materialization overhead (Phase 5)

- **Severity:** Informational
- **Affected area:** `parser.mojo`, `compiler.mojo`, `pattern.mojo`,
  `unicode.mojo`, `engine.mojo`
- **Observation:** Compile path copies codepoint/node/class/name lists multiple
  times (`parse_pattern` → `Parser`/`Tokenizer` → `ParsedPattern` → `Compiler`
  → `Program` → `Pattern`). `findall`/`split`/`sub` construct full `Match`
  values (copying all group texts) to extract subsets. `copy_string` copies via
  codepoint iteration; `_extra_forward_contains` and `_list_ranges_contains`
  are linear scans; each operation decodes the input into new lists.
- **Action:** No optimization in Phase 4 (performance work belongs to Phase 5).
  Recorded as candidates for measurement and tuning.

### INFO-003 — Linebreak category/table not emitted by v0.1.0 parser

- **Severity:** Informational
- **Affected area:** `common.mojo` (`CAT_LINEBREAK`, `CAT_NOT_LINEBREAK`),
  `engine.mojo` (`_class_matches`), `unicode.mojo` (`is_linebreak`),
  `unicode_tables.mojo` (`LINEBREAK_RANGES`)
- **Observation:** The generated linebreak table, helper, and engine category
  branches exist and are tested at helper level (`test_unicode.mojo`), but no
  v0.1.0 parser escape emits `CAT_LINEBREAK`/`CAT_NOT_LINEBREAK`.
- **Action:** Retained as documented category support/precomputed table; no
  behavior change. Candidate for cleanup or future syntax support.

### INFO-004 — Failure path double-charges step budget

- **Severity:** Informational
- **Affected area:** `engine.mojo::_run_vm`
- **Observation:** `budget.tick()` is charged at instruction entry and again
  in the failure/backtrack handler. This is conservative (budget may exhaust
  earlier than an instruction-only count) and is documented in `SECURITY.md`
  as charged on every instruction and failed-branch backtrack.
- **Action:** No change.

### INFO-005 — `pattern:` error category reserved

- **Severity:** Informational
- **Affected area:** `common.mojo::pattern_error`
- **Observation:** Defined and documented as reserved; no production call site.
  Malformed pattern paths use `parse:`/`compile:`.
- **Action:** Retained intentionally per `ERRORS.md`.

### INFO-006 — Phase 3 suites run twice in full validation runner

- **Severity:** Informational
- **Affected area:** `libraries/re/tests/run_tests.py`
- **Observation:** `run_tests.py` runs `run_phase3.py` (all Phase 3 suites and
  report), then pytest, whose wrappers execute the same suites plus smoke and
  Phase 4 regression tests. This duplicates work but validates both the
  report-generation path and pytest integration.
- **Action:** No change in Phase 4; could add a fast path later if desired.
