# Implementation plan — `re` v0.1.0 (Phase 2 plan; not started)

Phase 1 completed design and reconnaissance only. This document is the
proposed Phase 2 implementation sequence for the approved scope in
[`API_SCOPE.md`](API_SCOPE.md) and architecture in
[`ARCHITECTURE.md`](ARCHITECTURE.md). **No production code has been written yet;
Phase 2 begins only after explicit approval.**

The plan favors a vertical slice first (literal/class search through the full
pipeline), then syntax and VM features incrementally, with native tests at
each layer and differential/smoke checks where Phase 2 allows. Full Phase 3
differential campaigns, golden corpus, and Phase 5 benchmarks are out of scope
for Phase 2 (Phase 2 may add a private framed test CLI and smoke harness as
established by previous ports).

## 1. Preconditions and environment

- Pinned toolchain verified in Phase 1: Mojo **1.2.0 (`2016d0cd`)** at
  `.pixi/envs/default/bin/mojo`, `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`;
  CPython oracle `/usr/bin/python3.12` = **3.12.3**; driver
  `.venv/bin/python` = 3.13.14 (orchestration only); Ruff 0.17.4.
- Pixi CLI unavailable (`pixi: not found`): create `libraries/re/pixi.toml`
  following repository convention but do not fabricate a `pixi.lock` or claim
  Pixi validation.
- Preserve existing repository state: `main` HEAD `d9544cb`; Phase 1 added
  only `libraries/re/` untracked artifacts. Do not reset/clean/stash or modify
  unrelated libraries.
- Frozen scope/API: any necessary deviation discovered during implementation
  must be documented in Phase 2 notes and reflected in API/compatibility docs
  rather than silently changed. Do not expand deferred features.
- Root integration (`scripts/run_library_tests.py`, `scripts/run_all_tests.py`,
  root `pixi.toml`, root README, `THIRD_PARTY_NOTICES.md`) is not modified in
  Phase 2 unless a concrete implementation requirement makes it unavoidable;
  document any minimal integration.

## 2. Module breakdown and dependencies

```text
libraries/re/mojo/mojo_re/
├── __init__.mojo      # public exports only
├── common.mojo        # flags, limits, error helpers, checked arithmetic
├── unicode.mojo       # generated Unicode tables + predicates/case/identifier/UTF-8 helpers
├── tokens.mojo        # pattern tokenizer
├── ast.mojo           # flat AST arena + width analysis
├── parser.mojo        # parser, escapes/classes/groups/flags, group metadata
├── compiler.mojo      # AST -> Program (instructions/classes), width/lookbehind validation
├── engine.mojo        # DecodedText + bounded backtracking VM + iteration helpers
├── match.mojo         # owned Match value type + accessors/expand
├── pattern.mojo       # immutable Pattern + public methods
├── replacement.mojo   # replacement template parser/expander
└── api.mojo           # top-level public functions
```

Dependency direction as in [`ARCHITECTURE.md`](ARCHITECTURE.md):
`common → unicode → tokens/ast/replacement → parser → compiler → engine →
match/pattern → api → __init__`. No parser/writer cross-imports; no Python
runtime; no external libraries; no mutable global state. Private helpers stay
module-private; `__init__` re-exports only approved symbols.

## 3. Implementation sequence and gates

### Phase 2a — Scaffold, constants, checked safety, Unicode tables

1. Create `libraries/re/mojo/mojo_re/`, `common.mojo`, `__init__.mojo`
   (initial exports), and a minimal compile check.
2. Implement flag/limit constants, checked add/mul/output helpers, and
   deterministic error constructors:
   - `parse:`, `value:`, `limit:`, `size:` prefixes; checked arithmetic;
     `MAX_OUTPUT_BYTES = 1 GiB`; `MAX_PATTERN_CODEPOINTS`, `MAX_GROUPS`,
     `MAX_NESTING_DEPTH`, `MAX_MATCH_STEPS`; `MAXREPEAT` validation.
3. Create a development-time Python table generator (documented as dev-only,
   not runtime) run with `/usr/bin/python3.12` to emit `unicode.mojo` tables:
   - Unicode `\d` decimal (64 ranges), `\w` alnum/underscore (748 ranges),
     `\s` whitespace (10 ranges), linebreak (4 ranges); ASCII ranges.
   - simple lowercase map (1,433 differences from `_sre.unicode_tolower`) and
     50 `_EXTRA_CASES` entries; XID identifier start/continue ranges
     (667/775).
   - Record provenance/version in module comments and later notice phase.
4. Implement `unicode.mojo` predicates/case helpers/UTF-8 byte helpers; test
   ASCII/multibyte/astral/combining/case-set/identifier ranges; verify table
   lookup boundaries.

**Gate:** `common`/`unicode` compile; table checks and UTF-8 helper tests pass;
no production regex module yet.

### Phase 2b — Tokenizer, AST, parser

5. Implement `tokens.mojo` tokenizer over `List[Int]` codepoints with
   positions and error handling; tests for ordinary/escaped/trailing/
   special tokens.
6. Implement `ast.mojo` flat arena, `comptime Int` node tags, append/link
   helpers, width analysis (`NodeWidth` min/max/fixed) for lookbehind.
7. Implement `parser.mojo` parser + `ParserState`:
   - literals/escapes/octal/hex/Unicode (`\x`, `\u`, `\U`), bad escape errors;
   - classes/ranges/negation/shorthands, class escapes, literal rules;
   - quantifiers `* + ? {m} {m,n} {m,} {,m} {,}` greedy/lazy; malformed-brace
     literal fallback; repeat bounds; multiple/nothing-to-repeat errors;
   - alternation; anchors/boundaries;
   - groups capturing/non-capturing/named, group numbering/names/duplicate/
     open refs, backrefs (`\1`, `(?P=name)`), comment groups;
   - lookahead/lookbehind (record direction/polarity; width checked later);
   - global/scoped inline flags, verbose mode, `(?#...)`;
   - deferred syntax detection (`\N`, atomic `(?>)`, possessive quantifiers,
     conditional `(?(`) → deterministic `value:` errors;
   - group-name identifier validation via `unicode`; parser nesting limit.
8. Tests: parser/group metadata/AST width/error categories; deferred
   rejection tests; probe-driven edge cases (`{,m}`, malformed braces, names,
   escapes).

**Gate:** parser tests pass for all v0.1.0 syntax/error cases; AST widths
correct; no engine yet.

### Phase 2c — Compiler and program representation

9. Implement `compiler.mojo` `CharClass`/`Instruction`/`Program`; lower AST to
   flat bytecode (opcodes for literal/class/any/anchors/boundaries, jump/
   branch/split, save/capture, repeat with min/max/greedy/lazy, backref,
   assertions); character class table with Unicode/ASCII/case flags; lookbehind
   fixed-width validation (error `parse:`); instruction/class growth checks
   with logical budget; repeat bounds.
10. Tests: compile each syntax construct; inspect/execute program through a
    small test harness; checked arithmetic boundary tests; lookbehind width
    tests; ensure immutable/reusable `Program`.

**Gate:** compiler tests pass; program built from AST for all supported
constructs; width/lookbehind errors deterministic.

### Phase 2d — Engine/VM core and vertical slice

11. Implement `engine.mojo` `DecodedText` (codepoint list + byte offsets,
    checked growth/size guard, slice-to-String helper) and backtracking VM:
    - explicit frame stack/undo log/step counter;
    - instructions for literals/classes/any/anchors/boundaries, jumps/splits,
      captures, repeats with empty-progress rule, backrefs, assertions;
    - search/match_prefix/fullmatch execution;
    - `MAX_MATCH_STEPS` budget (`limit:`); bounds checks.
12. Vertical slice first: literal/class/anchor search through full pipeline
    (`compile` → `Pattern.search` → `Match`), then expand to quantifiers/
    alternation/groups; run native tests at each increment.
13. Implement native `Pattern`/`Match` construction of owned texts/spans and
    basic methods (`search`, `match`, `fullmatch`, `group`, spans,
    `groups`, `groupdict`, `regs`, `lastindex`/`lastgroup`, `pos`/`endpos`).
14. Implement flags/case-insensitive/ASCII/Unicode categories/boundaries;
    lookahead/lookbehind; backrefs; empty-match must-advance iteration.

**Gate:** core engine, captures, flags/Unicode, lookaround/backref tests pass;
step-budget/error boundaries tested; no borrowed views escape.

### Phase 2e — Iteration APIs and replacement

15. Implement `findall` (`List[List[String]]` shape), eager `finditer`
    (`List[Match]`), `split` (`List[Optional[String]]`) with empty-match
    progression and maxsplit/pos/endpos semantics.
16. Implement `replacement.mojo` template parser/expander and
    `sub`/`subn`/`Match.expand`:
    - `\g<name>`, `\g<number>`, `\g<0>`, numeric refs, octal, standard
      escapes; `\x` bad escape; invalid refs errors; unmatched groups → empty.
    - `count=0` unlimited / negative no substitutions; output `MAX_OUTPUT_BYTES`
      guard with `size:`.
17. Implement `escape` exact 24-character map; top-level `api.mojo` functions
    (`compile`, `search`, `match_prefix`, `fullmatch`, `findall`, `finditer`,
    `split`, `sub`, `subn`, `escape`) with no global cache; `__init__` public
    exports exact.
18. Compile/run external public-package usage example under pinned Mojo 1.2.0.

**Gate:** all public API methods/functions compile and pass native tests;
replacement/empty-match/output guard tests pass; deferred features rejected
with `value:`.

### Phase 2f — Native tests, Python smoke harness, documentation

19. Complete native Mojo test suite under `libraries/re/tests/mojo/` covering
    tokenizer/AST/parser/compiler/engine/Match/Pattern/replacement/API/errors/
    Unicode/limits; independent of Python.
20. Create Python smoke harness under `libraries/re/tests/python/` (and a
    private framed test CLI if needed) using `/usr/bin/python3.12` only as
    expected-value oracle for small smoke cases; verify exit codes/framing and
    errors loudly. Do not start the full Phase 3 differential/golden campaigns
    in Phase 2.
21. Update documentation (`README.md`, `API_SCOPE.md`, `ARCHITECTURE.md`,
    `COMPATIBILITY_MATRIX.md`, `IMPLEMENTATION_PLAN.md`, add Phase 2 notes as
    needed) to reflect actual implementation; do not mark Phase 3
    compatibility complete.
22. Create `libraries/re/pixi.toml` following conventions (no fabricated
    lockfile); run validation: native tests, Python smoke tests, public import
    example, ruff, Python compileall, markdown link check, whitespace check,
    `git diff --check`. Record exact counts/results; preserve unrelated files.

## 4. Suggested implementation risks and mitigations

| Risk | Mitigation |
|---|---|
| Parser/VM scope too large for first pass | Vertical slice (literals/classes/search) first; add constructs incrementally with tests; keep engine one backtracking VM; defer atomic/possessive/conditional/`\N` as scoped |
| Empty-loop/iteration semantics subtle | Encode CPython-observed rules (`(a?)*`, empty-alternative and alternation examples) as targeted tests early; drive VM design from probes |
| Lookaround capture/lastindex semantics | Implement capture save/restore + close order; differential-test capture retention/negative discard |
| Unicode tables incorrect/large | Generate from pinned CPython 3.12.3 via dev script; verify against CPython probes; check table sizes/provenance; defer `\N` |
| Ownership/compiler friction in Mojo | Use flat arenas and explicit `^`/`.copy()`; probe compile early; avoid recursive structs/enums; test Pattern/Match moves/copies |
| Backtracking blowup/security | Step budget + compile limits from day one; test budget with small configurable limits; never allocate 1 GiB in tests |
| `match` name reserved | Use `match_prefix` top-level and `Pattern.match`; test public example |
| Mojo `String` indexing/case pitfalls | Use explicit codepoint/byte-offset representation and owned String slices; own simple-lower/extras tables, not Mojo `full lower` |
| Error category inconsistency | Centralize helpers in `common`; table-driven error tests; use `parse:` syntax, `value:` args/unsupported, `limit:` limits, `size:` allocations |

## 5. Phase 2 exit criteria (draft)

- Approved v0.1.0 API implemented and exported exactly from `mojo_re`.
- Parser/compiler/engine implement the approved syntax and behavior, including
  Unicode/ASCII classes/case folding, groups/backrefs/lookaround, empty-match
  progression, flags/verbose, replacement templates, `pos`/`endpos`, limits.
- Ownership is explicit; no borrowed views escape; checked arithmetic and
  output/step guards present; no Python/FFI/unsafe pointers.
- Native Mojo tests pass; Python smoke tests pass; external import/compile
  example works with pinned Mojo 1.2.0.
- Deferred features fail deterministically (`value:`) and are documented;
  documentation matches actual implementation; no Phase 3 compatibility claim
  or performance claim is made without evidence.
- Existing repository changes/unrelated libraries preserved; exact validation
  results and files reported.
