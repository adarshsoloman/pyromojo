# Phase 2 Report — Native Mojo Implementation of `mojo_re` v0.1.0

## 1. Executive summary

Phase 2 implemented the approved Phase 1 architecture as a native Mojo regular
expression engine under `libraries/re/mojo/mojo_re/`:

- tokenizer, recursive-descent parser, flat AST arena, bytecode compiler, and
  iterative bounded backtracking VM with explicit capture rollback;
- reusable immutable `Pattern` and self-contained owned `Match` values;
- replacement-template processing and guarded output construction;
- generated Unicode 15.0.0 tables derived from CPython 3.12.3;
- public API functions and constants per [`API_SCOPE.md`](API_SCOPE.md);
- deterministic error categories and centralized resource limits.

Validation results: **41 native Mojo tests passed** across seven modules and
**5 Python smoke tests passed**. All production modules compile under pinned
Mojo 1.2.0 (`2016d0cd`), and the documented README example compiles and runs
with the expected output. During development, an ad hoc cross-check against
CPython 3.12.3 over 3,216 operation cases was used for implementation quality;
this is **not** the Phase 3 differential campaign or golden corpus.

Two real implementation bugs found during review were fixed and covered by
native regression tests: nested assertions shared the wrong assertion table
index, and replacement templates dropped the backslash on unknown escapes.
No Phase 3 golden corpus, benchmarks, root test-runner integration, release
notes, commits, or publication work was performed.

## 2. Environment verification

| Component | Verified value |
|---|---|
| Repository branch / HEAD | `main` / `d9544cb` (`docs(csv): record v0.1.0 release in TIMESTAMP.md`) |
| Working tree | Only `?? libraries/re/` untracked; no tracked modifications; Phase 1 artifacts preserved |
| Mojo | Mojo 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` — 3.12.3 (`re` 2.2.1, Unicode 15.0.0) |
| Python driver | `.venv/bin/python` — 3.13.14 (orchestration/tests only) |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, Linux x86_64; AMD Ryzen 7 6800H, 16 logical CPUs, ~14 GiB RAM |
| Pixi CLI | Unavailable (`pixi: not found`); `pixi.toml` validated only by TOML parsing; no lockfile created or claimed |

The system `mojo` executable was never used. Python 3.13 was not used as a
compatibility oracle.

## 3. Implemented architecture

The implementation follows Phase 1's bounded backtracking bytecode VM design:

```text
Pattern String -> Tokenizer -> Parser -> flat AST arena -> Compiler -> Program
Input String   -> DecodedText (codepoints + byte offsets) -> VM -> RawMatch
RawMatch       -> owned Match / iteration / split / replacement results
Replacement    -> Template parser -> guarded output expander
```

Key properties:

- Native Mojo only: no Python runtime, no CPython FFI, no third-party regex
  engine, no unsafe pointers, and no unmanaged memory.
- Flat AST arena (`List[Node]` with integer child/sibling links), avoiding the
  Mojo recursive value-struct limitation identified in Phase 1.
- Iterative VM with explicit backtracking/undo state; recursion is limited to
  nested assertion subprograms and bounded by parser nesting depth.
- Explicit ownership: `Pattern` owns its compiled program and metadata;
  `Match` owns spans and copied text with no input/pattern references;
  operation state (`DecodedText`, frames, undo logs, templates) is local.
- Deterministic limits and error categories; unsupported/deferred syntax
  fails deterministically rather than being interpreted as literals.

Mojo-specific adaptations documented in [`IMPLEMENTATION.md`](IMPLEMENTATION.md):

- `match_result.mojo` filename (Mojo treats `match` as a keyword in imports).
- Top-level `match_prefix` because top-level `def match` is not viable;
  `Pattern.match` provides the method name.
- Non-ASCII output construction uses validated UTF-8 byte encoding with
  `String(from_utf8=Span(bytes))`; no unsafe codepoint constructor.

## 4. Module structure

```text
libraries/re/
├── mojo/mojo_re/
│   ├── __init__.mojo
│   ├── common.mojo
│   ├── unicode_tables.mojo
│   ├── unicode.mojo
│   ├── tokens.mojo
│   ├── ast.mojo
│   ├── parser.mojo
│   ├── compiler.mojo
│   ├── engine.mojo
│   ├── match_result.mojo
│   ├── pattern.mojo
│   ├── replacement.mojo
│   └── api.mojo
├── tests/
│   ├── native/ (7 test modules + test_support.mojo)
│   ├── python/ (smoke tests, support, conftest, cli/re_cli.mojo)
│   └── run_tests.py
├── tools/gen_unicode_tables.py
├── probes/ (Phase 1 artifacts preserved)
├── docs/ (Phase 1 + Phase 2 documents)
├── README.md
└── pixi.toml
```

Dependencies are acyclic: `common -> unicode_tables/unicode -> tokens/ast/
replacement -> parser -> compiler -> engine -> match_result/pattern -> api ->
__init__`. No empty placeholder modules were created; every module is used.

## 5. Tokenizer implementation

`tokens.mojo` tokenizes a `List[Int]` of pattern codepoints into
`TOK_CHAR`, `TOK_ESCAPE`, and `TOK_END` tokens with codepoint source
positions. It provides current-token checks (`is_end`, `is_char`, `is_escape`,
`pos`), consuming helpers (`get`, `match_char`, `seek`), and scanners for
decimal, hex, octal, and delimited group-name text (`getwhile_dec`,
`getwhile_hex`, `getwhile_oct`, `getuntil`). Trailing backslashes raise
`parse: bad escape (end of pattern) at position N`; patterns longer than
`MAX_PATTERN_CODEPOINTS` raise `limit: pattern too long`. Tokenization is
iterative, avoids unnecessary string work, and reports malformed delimiters
with proper character text (not numeric byte values).

## 6. Parser and AST implementation

`ast.mojo` defines the flat arena node kinds (`NK_LITERAL`, `NK_ANY`,
`NK_CLASS`, `NK_BRANCH`, `NK_CONCAT`, `NK_GROUP`, `NK_REPEAT`, `NK_ASSERT`,
`NK_AT`, `NK_GROUPREF`), anchor kinds, class descriptors, `ParsedPattern`
metadata, and capped width arithmetic (`capped_add`, `capped_mul`,
`WIDTH_INFINITY = 1_000_000_000`).

`parser.mojo` implements CPython-mirroring recursive descent:

- **Literals/escapes/classes:** standard escapes (`\a\b\f\n\r\t\v\\`),
  `\xHH`, `\uHHHH`, `\UHHHHHHHH`, octal rules, escaped punctuation and
  non-ASCII; character classes with ranges, negation, leading `]`, literal
  `-`, class escapes (`\d\D\s\S\w\W`, `\b` backspace), range validation, and
  octal/Unicode scalar validation.
- **Quantifiers:** `* + ? {m} {m,n} {m,} {,m} {,}` plus lazy `?` variants;
  malformed brace literals (`a{}`, `a{`, `a{2`); overflow/limit checks
  (`< MAX_REPEAT`); `min > max`; multiple/nothing-to-repeat; possessive
  suffixes rejected as `value:`.
- **Groups/references:** capturing, non-capturing, named `(?P<name>...)`,
  numbered/named backreferences (`\1`, `(?P=name)`), comment groups
  `(?#...)`, open-group/unknown-name/duplicate-name checks, Unicode identifier
  validation, and lookbehind-context reference restrictions.
- **Assertions/anchors:** `^ $ \A \Z \b \B`, lookahead and lookbehind with
  direction/polarity recording.
- **Flags/verbose:** global/scoped `i m s x a u` with `-` scoping, verbose
  whitespace/comments, global-flags-only-at-start validation, explicit
  rejection of `L`/`t` inline flags.
- **Limits:** `MAX_NESTING_DEPTH` enforced at `parse_sub` entry (depth > 256
  raises `limit: pattern nesting depth exceeds 256`); `MAX_GROUPS` enforced at
  group open; pattern length enforced in the tokenizer.
- **Deferred rejections:** `\N{...}` (`value: unsupported \N escape`), atomic
  groups, possessive quantifiers, conditional groups, `LOCALE`/`TEMPLATE`/
  `DEBUG` flags.
- **Widths:** min/max widths computed with capped arithmetic for groups,
  references, repeats, branches, and concatenations; fixed-width lookbehind
  validated in the compiler.

## 7. Bytecode design

`compiler.mojo` emits a validated `Program` containing:

- `Instruction` stream with 20 opcodes (`OP_MATCH`, `OP_FAIL`, `OP_LITERAL`,
  `OP_LITERAL_ICASE_UNI`, `OP_LITERAL_ICASE_ASCII`, `OP_ANY`, `OP_ANY_ALL`,
  `OP_CLASS`, `OP_AT`, `OP_JUMP`, `OP_SPLIT`, `OP_SAVE_START`, `OP_SAVE_END`,
  `OP_BACKREF`, `OP_BACKREF_ICASE_UNI`, `OP_BACKREF_ICASE_ASCII`,
  `OP_REPEAT_BEGIN`, `OP_REPEAT_CHECK`, `OP_REPEAT_MARK`, `OP_ASSERT`);
- `CharClass` table (negation, ranges, category bits, ignorecase, ASCII mode);
- `RepeatInfo` table (count/start slots, min/max, lazy);
- `AssertInfo` table (subprogram start, continuation pc, direction, polarity,
  fixed width);
- group count, names, flags, `num_slots`, `last_slot`.

Repeats compile as `REPEAT_BEGIN -> loop: CHECK -> MARK -> body -> JUMP loop`
with the stop target patched into `REPEAT_CHECK`. Assertions reserve their
`AssertInfo` slot before compiling the subprogram so nested assertions get
distinct indices (the bug found and fixed in this phase). `Compiler._validate`
checks jump targets, repeat indices/stop targets, assertion/class indices,
capture slot bounds, and backreference indices before returning. The full
instruction table and worked example are in
[`IMPLEMENTATION.md`](IMPLEMENTATION.md).

## 8. VM execution model

`engine.mojo` implements `DecodedText` (owned codepoints plus UTF-8 byte
offsets), `MatchBudget`, and `_run_vm`:

- State is explicit: `pc`, input position, slot array, backtrack frame stacks
  (`pc`, `pos`, undo mark), and undo log lists.
- `OP_MATCH` enforces full-match, lookbehind end, and non-empty requirements.
- Anchors/boundaries honor `MULTILINE`, ASCII word membership, and region
  end-position semantics via `_anchor_matches`.
- Literals/classes support Unicode simple folding and CPython extra-case
  handling; ASCII mode restricts folding/ranges as appropriate.
- Backreferences compare captured text exactly or case-insensitively via
  simple lowercasing (matching observed CPython backref behavior).
- Assertions execute subprograms with the shared budget; positive results
  commit changed slots through the undo-log path, negative results discard.
- `search_first` handles `pos`/`endpos` regions and the `must_advance`
  empty-match progression rule.
- `MatchBudget.tick()` guards every instruction and failure path; exhaustion
  raises `limit: match step budget exceeded` and cannot be bypassed by
  lookaround or search iteration.

## 9. Capture rollback implementation

Capture slots are initialized to `-1` (`_initial_slots`). `_set_slot` records
the previous slot value in `undo_idx`/`undo_val` before mutation.
`_restore_slots` unwinds to a frame's recorded mark on backtracking. Frames
for `OP_SPLIT` and repeat branches store `(pc, pos, undo_mark)`, so captures,
`last_slot`, repeat counters, and iteration start positions are restored
consistently.

Verified rollback/retention cases (CPython-observed, covered by native tests):

- repeated capture groups preserve/lose captures correctly when backtracking:
  `((a)?b)+` on `abb` → group 1 `(2,3)`, group 2 `(0,1)` retained, lastindex 1;
  `(a*)*` on `aaa` → group 1 `(3,3)`; `(a?)+` on `a` → group 1 `(1,1)`;
  alternation priority and backtracking covered by `(a|ab)+` and `(ab|a)+`;
- greedy/lazy split examples `(a+)(a+)` vs `(a+?)(a+)`;
- positive lookahead/lookbehind capture commitment and negative assertion
  capture discard (`(?=(a+))a`, `(?!(a))b`, `(?<=(a)(b))c`);
- nested lookahead/lookbehind captures `(?=(a(?=(b))))ab`,
  `(?<=a(?=b))b`, `(?<=(?=a)a)b`, `(?<!x(?=a))b`;
- zero-width empty-progress handling in repeated bodies;
- unmatched optional groups and `lastindex`/`lastgroup` semantics.

## 10. Pattern and Match APIs

`pattern.mojo` implements `Pattern` owning `pattern`, `flags`, `groups`,
`groupindex`, and the compiled `Program`/names. Methods:

- `search`, `match`, `fullmatch` with `pos`/`endpos` clamping
  (`endpos = -1` is the documented end-of-string sentinel; `endpos < pos`
  yields no match even for an empty pattern);
- `finditer` (eager `List[Match]`) and `findall` (uniform
  `List[List[String]]`: whole match for zero groups, groups with `""` for
  unmatched findings);
- `split` (`List[Optional[String]]`, capturing groups included with `None`
  for unmatched; negative maxsplit means no split);
- `sub` and `subn` (count 0 unlimited, negative count no substitutions;
  output guarded by `MAX_OUTPUT_BYTES`);
- empty-match progression via `must_advance` in all iterative operations.

`match_result.mojo` implements owned `Match` with `spans`, `texts`, copied
`names`, `lastindex` (`Int`, `-1` when none), `lastgroup`, `pos`, `endpos`,
and methods `group`, `group_named`, `groups`, `groupdict`, `start`, `end`,
`span`, `regs`, `expand`. Out-of-range/unknown group requests raise
`value: no such group`; unmatched groups return `None`/`(-1,-1)`; `Match`
remains valid after the operation returns and after the original `Pattern`
goes out of scope.

`api.mojo` exposes `compile`, `search`, `match_prefix`, `fullmatch`,
`findall`, `finditer`, `split`, `sub`, `subn`, and `escape` (exact CPython
24-character special set, non-ASCII unchanged).

## 11. Unicode implementation and provenance

Unicode data is generated by `tools/gen_unicode_tables.py` (development-time
only, run with `/usr/bin/python3.12`) from CPython 3.12.3 / Unicode 15.0.0:

- `WORD_RANGES` (748 ranges), `DIGIT_RANGES` (64), `SPACE_RANGES` (10),
  `LINEBREAK_RANGES` (4);
- `LOWER_PAIRS` (1,433 simple-lowercase pairs) and `PREIMAGE_PAIRS`;
- `EXTRA_FWD_PAIRS`/`EXTRA_INV_PAIRS` (56 CPython `_EXTRA_CASES` pairs each
  direction);
- `XID_START_RANGES` (667) and `XID_CONTINUE_RANGES` (775).

Metadata in `unicode_tables.mojo` records `UNICODE_VERSION = "15.0.0"`,
`CPYTHON_ORACLE_VERSION = "3.12.3"`, and `TABLE_SOURCE`. CPython material is a
behavioral reference under PSF-2.0; Unicode database data is under the Unicode
License. The generator output was re-generated to a temporary path during
validation and matched `unicode_tables.mojo` byte-for-byte (drift check OK).

Runtime behavior (`unicode.mojo`):

- `\d` uses decimal digits (`is_decimal`; superscript `²` excluded, `\w`
  includes it); `\w` is alphanumeric plus `_`; `\s` matches `str.isspace`
  including `\x1c`; linebreak table covers CPython's linebreak codepoints.
- Case-insensitive literals/classes use simple lowercase plus the extra-case
  equivalence map (`s`/`ſ`, `k`/`K`, `i`/`İ`/`ı`, `ß`/`ẞ`, Greek sigma, etc.);
  `[a-z]`/`[A-Z]` match the observed CPython set; ASCII mode restricts to
  ASCII.
- Group names use Python-identifier-compatible XID checks.
- All table lookups are bounds-checked; UTF-8 output appends validate Unicode
  scalars and avoid unsafe constructors. No invalid UTF-8 input can be
  represented as a Mojo `String` through this API.

Known Unicode boundary: simple case folding (not full multi-codepoint
`casefold()`), no `\N{name}`, no locale modes; documented for Phase 3
differential validation.

## 12. Replacement implementation

`replacement.mojo` implements CPython-style replacement templates:

- `\g<name>`, `\g<number>`, `\g<0>`, numeric `\1`–`\99` group references with
  octal disambiguation, standard escapes `\a\b\f\n\r\t\v\\`, octal `\0oo`,
  and preserved unknown non-ASCII-letter escapes (`\&`, `\é`).
- Validates identifiers/group references and raises `replacement:` errors
  for bad escapes, malformed `\g`, unknown names, and out-of-range values.
- `sub`/`subn`/`Match.expand` expand into an owned `String`; `append_output`
  updates checked output byte accounting with `checked_output_add` before
  appending, enforcing `MAX_OUTPUT_BYTES` (`size:`).
- Unmatched groups expand to empty string; callable replacement is deferred
  and not part of the API.

## 13. Security limits and enforcement

Implemented limits and locations:

- `MAX_PATTERN_CODEPOINTS = 1,048,576` — tokenizer length check;
- `MAX_GROUPS = 65,535` — parser group open;
- `MAX_NESTING_DEPTH = 256` — parser `parse_sub` depth check, bounding parser
  and compiler recursion;
- `MAX_MATCH_STEPS = 100,000,000` — shared per-operation VM budget, applying
  to all instructions, search positions, matches in iterations, and assertion
  subprograms;
- `MAX_OUTPUT_BYTES = 1,073,741,824` — checked output math, replacement
  append guard, and decoded-input working/offset guards;
- repeat bounds `< MAX_REPEAT = 4,294,967,295` with overflow detection;
- fixed-width lookbehind requirement and width cap.

Checked arithmetic (`checked_add`, `checked_mul`, `checked_output_add`,
`checked_output_mul`, `checked_working_add`) prevents overflow in size/index
calculations. The compiler validates all program indices; the VM bounds-checks
instruction pointer, class/repeat/assert indices, slots, backreferences, and
spans at runtime. Malformed-bytecode and small-budget behavior are covered by
native security tests.

**The engine is not claimed to be immune to ReDoS.** Backtracking remains
superlinear in worst-case patterns; the step budget caps work and returns
`limit:` on exhaustion, but up to 100M steps can still consume CPU, and the
budget is not publicly configurable in v0.1.0. The 1 GiB guard bounds tracked
logical bytes, not total process RSS/allocation capacity; memory details and
residual risks are documented in [`SECURITY.md`](SECURITY.md).

## 14. Native test coverage and exact results

Command:

```bash
.venv/bin/python libraries/re/tests/run_tests.py
```

(which builds/runs each native module with the pinned Mojo compiler and then
runs pytest smoke tests).

| Native test module | Tests | Result |
|---|---:|---|
| `test_unicode.mojo` | 5 | 5 passed |
| `test_tokenizer.mojo` | 5 | 5 passed |
| `test_parser.mojo` | 6 | 6 passed |
| `test_compiler.mojo` | 6 | 6 passed |
| `test_vm.mojo` | 6 | 6 passed |
| `test_api.mojo` | 8 | 8 passed |
| `test_security.mojo` | 5 | 5 passed |
| **Total** | **41** | **41 passed, 0 failed, 0 skipped** |

Coverage areas: Unicode predicates/case/identifiers/UTF-8; tokenizer flow,
scanners, escapes, length limit; parser shapes/precedence/escapes/classes/
metadata/flags/verbose/errors/deferred syntax; compiler program/bytecode/
ancestor indices/lookbehind/invalid AST; VM literals/classes/anchors/regions/
greedy-lazy-backtracking/capture rollback/backrefs/lookaround/Unicode spans/
budget; public API functions/types/accessors/escape/templates/regressions;
security checked arithmetic/limits/nesting/groups/quantifiers/budget/malformed
bytecode. Tests are deterministic (no timing-based pass/fail).

## 15. Python smoke-test results

Command:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py
```

Pytest result: **5 passed** (`libraries/re/tests/python`). The smoke tests
build the private framed development CLI (`tests/python/cli/re_cli.mojo`) with
pinned Mojo 1.2.0 and verify pinned CPython 3.12.3 oracle availability. Cases
cover representative search/match/fullmatch behavior, groups/named access,
compile metadata, expand, findall/split/finditer shapes, sub/subn, escape,
Unicode/astral content, and deterministic error category prefixes. They use
hardcoded expectations observed from CPython and are explicitly **not** a
Phase 3 differential campaign or golden corpus.

## 16. Documentation created

- [`../README.md`](../README.md) — updated from Phase 1 "under
  reconnaissance" status to Phase 2 implementation status; public API,
  implemented/deferred features, deviations, quick start with verified
  output, test instructions, and links to Phase 1 and Phase 2 docs.
- [`IMPLEMENTATION.md`](IMPLEMENTATION.md) — module map, pipeline, tokenizer/
  parser/AST, bytecode opcode table, repeat/assertion lowering, VM execution,
  capture rollback, ownership, Unicode provenance, replacement processing,
  limits, and a worked `(?P<w>ab|c)+` pipeline example with Mermaid diagram.
- [`ERRORS.md`](ERRORS.md) — deterministic error categories, validation order,
  representative messages per category, deferred-feature failures.
- [`SECURITY.md`](SECURITY.md) — limits/enforcement, execution budget/ReDoS
  limitations, memory non-guarantees, parser/compiler/VM safety, ownership,
  and residual risks.
- [`PHASE_2_REPORT.md`](PHASE_2_REPORT.md) — this report.

Phase 1 documents (`RECONNAISSANCE.md`, `API_SCOPE.md`, `REGEX_SYNTAX.md`,
`ENGINE_RESEARCH.md`, `ARCHITECTURE.md`, `COMPATIBILITY_MATRIX.md`,
`MOJO_FEASIBILITY.md`, `SECURITY_ANALYSIS.md`, `TESTING_STRATEGY.md`,
`IMPLEMENTATION_PLAN.md`, `TOOLCHAIN_FEASIBILITY.md`, `PHASE_1_REPORT.md`)
and probes were left intact. Local Markdown links were validated (all pass).

## 17. Files created or modified

Created in Phase 2 (all untracked under `libraries/re/`):

- Production: `mojo/mojo_re/{__init__,common,unicode_tables,unicode,tokens,ast,parser,compiler,engine,match_result,pattern,replacement,api}.mojo`.
- Tests: `tests/native/{test_support,test_unicode,test_tokenizer,test_parser,test_compiler,test_vm,test_api,test_security}.mojo`, `tests/python/{re_smoke_support,conftest,test_smoke}.py`, `tests/python/cli/re_cli.mojo`, `tests/run_tests.py`.
- Tooling: `tools/gen_unicode_tables.py` (development-time only).
- Manifest: `pixi.toml`.
- Docs: `README.md` (updated from Phase 1), `docs/IMPLEMENTATION.md`, `docs/ERRORS.md`, `docs/SECURITY.md`, `docs/PHASE_2_REPORT.md`.

Temporary reconnaissance probes `probes/mojo/_tmp_*.mojo` created during
implementation were removed; the original 15 Phase 1 `probe_*.mojo` files,
`cpython_behavior_probes.py`, and `cpython_behavior_results.json` remain.
No files outside `libraries/re/` were created or modified.

## 18. Known compatibility gaps

- `match_prefix` top-level name (Python `re.match`); `Pattern.match` exists.
- `endpos = -1` is a Mojo sentinel for end of string; raw CPython
  `endpos=-1` clamping semantics differ.
- `findall` returns uniform `List[List[String]]` (unmatched groups `""`);
  `split` returns `List[Optional[String]]`; `finditer` is eager.
- `Match.lastindex` is `Int` (`-1` for none); `lastgroup` `Optional[String]`;
  `Match` omits `.string`, `.re`, `__getitem__`, multi-argument `group`, and
  `groups(default=...)`; named groups use `group_named`.
- Errors are Mojo `Error` values with category prefixes, not Python exception
  classes/exact messages; `pattern:` is defined/reserved but current pattern
  failures use `parse:`/`compile:`.
- Deferred syntax/features are rejected deterministically (`\N`, atomic,
  possessive, conditional, `LOCALE`/`TEMPLATE`/`DEBUG`, bytes, callable
  replacement, `Scanner`, `purge`, `template`, `RegexFlag`, cache).
- No full `casefold()` multi-codepoint folding; simple folding plus extra
  cases only; no `\N{name}`; lookbehind must be fixed-width.
- No full CPython compatibility claim; differential/golden validation is
  Phase 3 work.

## 19. Deferred functionality

Deferred and not advertised as implemented: `\N{NAME}` escapes, atomic groups
`(?>...)`, possessive quantifiers, conditional groups, `LOCALE`/`TEMPLATE`/
`DEBUG` modes and constants behavior, bytes patterns, `Scanner`,
`Pattern.scanner`, `purge`, global compiled-pattern cache, `template`,
`RegexFlag` type, callable replacement functions, `Match.string`/`.re`/
`__getitem__`/multi-arg group/`groups(default=...)`, Python exception classes
and exact messages, and full CPython golden differential test corpus (Phase 3).

## 20. Unresolved issues

- Pixi CLI is unavailable: `libraries/re/pixi.toml` is structurally validated
  with `tomllib` and follows CSV conventions, but Pixi solve/task execution
  and lockfile generation were not run or claimed.
- No known implementation blockers remain for Phase 2 scope. Phase 3 must
  build the full CPython 3.12.3 differential/golden/randomized/metamorphic/
  adversarial corpus to validate compatibility boundaries.
- Compile-time memory is bounded structurally (pattern/group/nesting/repeat
  limits) but not by a fixed byte budget; runtime decoded/output guards bound
  tracked logical bytes, not total process RSS. These limitations are
  documented in [`SECURITY.md`](SECURITY.md) and will be revisited in later
  phases if needed.

## 21. Git working-tree status

- Branch: `main`; HEAD: `d9544cb`.
- `git status --short` reports only `?? libraries/re/` (all Phase 1–2 library
  files are untracked in this workspace state); no tracked files modified.
- No commits, pushes, tags, or releases were created.
- `git diff --check` reports no whitespace errors.
- Generated Python caches under `libraries/re/` were removed before final
  status; no `__pycache__` or benchmark/release artifacts are included.

## 22. Phase 3 readiness assessment

Phase 2 is ready for Phase 3 differential testing. Validation summary:

- All production Mojo modules compile through the pinned toolchain (verified
  by building the smoke CLI, all seven native test modules, and the README
  example; no compiler warnings/errors).
- Native Mojo tests: **41 passed, 0 failed**.
- Python smoke tests: **5 passed**.
- Public API imports and documented README example compile/run with verified
  output.
- Ruff `check`: **All checks passed**; Ruff `format --check`: **22 files
  already formatted** (23 files).
- Python byte-compilation (`py_compile` with cache prefix outside repo):
  **passed**.
- `libraries/re/pixi.toml` TOML parse: **passed** (`pyromojo-re 0.1.0`,
  tasks `test`, `test-python`); Pixi execution not verified (unavailable).
- Local Markdown links: **validated, all pass**.
- Unicode table drift: **generator output matches `unicode_tables.mojo`**.
- Phase 1 CPython probe artifact reproducibility: **unchanged, matches
  `/usr/bin/python3.12` output**.
- `git diff --check`: clean; working tree only `?? libraries/re/`.
- No Phase 3 differential campaign, golden corpus, benchmarks, root
  test-runner integration, root README catalog update, release notes,
  commits, or publication were performed.

**PHASE 2 COMPLETE — READY FOR PHASE 3**
