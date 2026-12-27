# Phase 1 completion report — PyroMojo Regex (`re`) v0.1.0

**Task:** Phase 1 — Lightweight Reconnaissance & Design for the Python `re`
module port. **Date:** 2026-12-27. **Status:** Research and design complete;
no production regex engine implemented in Phase 1.

## 1. Executive summary

Phase 1 investigated CPython 3.12.3's `re` implementation as the compatibility
oracle, inventoried its public API and regex language, evaluated regex-engine
architectures, audited the Mojo regex ecosystem and licensing, verified Mojo
1.2.0 language/API feasibility through isolated probes, recorded a reusable
CPython behavior-probe suite, and produced an implementation-ready v0.1.0 API
scope, bounded-backtracking-VM architecture, security analysis, testing
strategy, and Phase 2 plan.

The research found the proposed scope feasible in native Mojo 1.2.0 with
explicit adaptations (notably a flat AST arena because recursive value structs
fail; generated Unicode tables because Mojo 1.2.0 lacks Unicode
classification/case APIs; and top-level `match_prefix` because Mojo rejects a
top-level function named `match`, while `Pattern.match` remains valid).
No existing Mojo package provides the proposed CPython 3.12.3 `str`-compatible
scope under the pinned toolchain. No production code, tests, package manifest,
or root integration was created in Phase 1.

## 2. Environment verification

Verified live on 2026-12-27 (`main` at `d9544cb`; working tree clean at start,
`?? libraries/re/` from this work only):

| Component | Verified value |
|---|---|
| Mojo | `Mojo 1.2.0 (2016d0cd)` at `.pixi/envs/default/bin/mojo` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → Python 3.12.3; `re.__version__` 2.2.1; `_sre.MAGIC` 20221023; `MAXREPEAT` 4294967295; `MAXGROUPS` 1073741823; `CODESIZE` 4 |
| Driver Python | `.venv/bin/python` → 3.13.14 (never the oracle) |
| Ruff | `.venv/bin/ruff` → 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, Linux 7.0.0-28-generic, x86_64; AMD Ryzen 7 6800H, 16 logical CPUs, 14 GiB RAM |
| Pixi CLI | `pixi: not found` — no Pixi validation claimed |
| System `mojo` | Not used (may be 1.0.0) |

## 3. CPython implementation research

Static inspection of CPython 3.12.3 `Lib/re/__init__.py` (385 lines),
`_parser.py` (1,080), `_compiler.py` (765), `_constants.py` (220), and
`_casefix.py` (106), plus live behavior probes, established the interaction:

- Public wrappers compile/cache `Pattern`s and define flags/`escape`/`Scanner`.
- `_parser.py` tokenizes and recursively descends into AST tuples; tracks
  flags, group numbering/names/widths, lookbehind context; parses replacement
  templates separately.
- `_compiler.py` lowers AST to a flat opcode list, optimizes charsets, emits
  prefix/width info, selects case-fold opcodes, hands off to `_sre.compile`.
- `_sre` executes a backtracking bytecode VM with capture marks, backtracking
  stack, assertions, backrefs, repeats, and Unicode case/category helpers.
- `Match`/`Pattern` expose spans/groups/lastindex/regs/etc.; `re.error` carries
  message/pattern/position attributes. No CPython source was copied.

## 4. Public API inventory

Documented in [`RECONNAISSANCE.md`](RECONNAISSANCE.md) Section 4 and
[`API_SCOPE.md`](API_SCOPE.md):

- **Functions:** `compile`, `search`, `match`, `fullmatch`, `findall`,
  `finditer`, `split`, `sub`, `subn`, `escape`, `purge`, `template`.
- **Classes/types:** `Pattern` (attrs `pattern, flags, groups, groupindex`;
  methods `search, match, fullmatch, findall, finditer, split, sub, subn,
  scanner`), `Match` (methods `group, groups, groupdict, start, end, span,
  regs, expand`; attrs `lastindex, lastgroup, pos, endpos, string, re`; plus
  `__getitem__`), `Scanner`, `RegexFlag`, `error`.
- **Constants/flags:** `NOFLAG=0`, `TEMPLATE=1/T`, `IGNORECASE=2/I`,
  `LOCALE=4/L`, `MULTILINE=8/M`, `DOTALL=16/S`, `UNICODE=32/U`,
  `VERBOSE=64/X`, `DEBUG=128`, `ASCII=256/A` (verified live).
- **Mojo API mapping:** top-level `match_prefix` for Python `re.match`
  (top-level `match` is reserved in Mojo 1.2.0), `Pattern.match` method
  available; uniform `findall` return; eager `finditer`; `split` with
  `Optional[String]`; owned `Match` with `Optional` groups; no global cache/
  `purge`; deferred items listed in [`API_SCOPE.md`](API_SCOPE.md) Section 7.

## 5. Regex syntax inventory

Documented per construct in [`REGEX_SYNTAX.md`](REGEX_SYNTAX.md) with CPython
observations, parsing/backtracking/automaton/capture-state needs, v0.1.0
support, difficulty, and test requirements. Categories covered: literals and
escapes, character classes/ranges/categories, quantifiers (greedy/lazy,
`{,m}`/`{,}` observed in 3.12.3), anchors/boundaries, groups and
backreferences, alternation, lookahead/lookbehind, inline flags/comments/
verbose mode, and advanced constructs (`\N{NAME}`, atomic groups, possessive
quantifiers, conditional groups, class/octal/case edge cases, replacement
templates). Proposed v0.1.0 support matrix is summarized there and in
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md).

## 6. Regex engine architecture comparison

Documented in [`ENGINE_RESEARCH.md`](ENGINE_RESEARCH.md): comparison table for
backtracking VM, Thompson NFA/Pike VM, DFA, and hybrid engines across feature
support, captures/backrefs/lookaround, worst-case behavior, complexity, memory,
and Mojo suitability. Recommendation: **bounded backtracking bytecode VM** with
explicit stack/undo log, compile-time limits, and `MAX_MATCH_STEPS` for v0.1.0
because it most directly matches CPython semantics including backreferences/
lookaround, while the step budget gives predictable resource behavior. NFA/DFA
hybrid fast paths and SIMD literal prefilters are future optimizations.

## 7. Ecosystem duplication audit

Documented in [`RECONNAISSANCE.md`](RECONNAISSANCE.md) Section 7: `mojo-regex`
(MIT, Mojo 1.3.0, hybrid but missing many CPython features and byte-oriented),
`regex_mojo` (MIT, Mojo >=1.3.0, Unicode bounded automata, no lookaround/
backrefs), `EmberRegex` (no license, Mojo 1.1.0, compile-time), `mojo.core`
(Apache-2.0, Mojo 1.0.0, Go-style regexp), `MojoCompileTimeRegex` (no license,
tiny), `re2-mojo` (C FFI bindings), and `mojo-tiktoken` (not regex). Mojo
stdlib has no regex module (`from std.regex import ...` failed). No package
provides the proposed pinned-toolchain + CPython 3.12.3 `str` scope; no code or
dependency is taken.

## 8. Licensing assessment

PyroMojo implementation is Apache-2.0. CPython 3.12.3 is a PSF-2.0 behavioral
reference/oracle only; no CPython source was copied. Planned generated Unicode
tables (Phase 2) require provenance/notice recording in the appropriate release
phase. External Mojo projects are not copied/imported; unlicensed projects are
not used. `THIRD_PARTY_NOTICES.md` and root files were not modified in Phase 1.
Golden/probe data is derived from observed CPython behavior; no new third-party
dependency/license was introduced.

## 9. Mojo feasibility findings

Verified by 15 isolated probes under [`../probes/mojo/`](../probes/mojo/) (details
in [`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md) and
[`TOOLCHAIN_FEASIBILITY.md`](TOOLCHAIN_FEASIBILITY.md)):

- UTF-8 `String` supports byte/codepoint iteration, `byte_length()`,
  `len(codepoints())`/`len(graphemes())`, labeled byte/codepoint indexing/
  slicing, `StringSlice` → `String`, `append(Codepoint)`, and
  `String(from_utf8=Span(List[UInt8]))`; `len(String)`/positional indexing are
  intentionally rejected by the compiler.
- `List`, `Dict` (insertion-ordered), `Set`, `Tuple`, `Optional`, `Span`,
  nested lists, flat arenas, explicit ownership (`^`/`.copy()`), recursion
  (depth 5,000 probe), and `try/except` work.
- Recursive value structs fail (`List[Node]` non-Deinitable); flat arenas are
  required. `enum`/`union` file-scope declarations did not parse; use tag
  constants + structs.
- Top-level `def match` is rejected; method `match` works; alternate top-level
  names compile. `Codepoint`/`String` have ASCII-only classification methods;
  Unicode tables are required (measured sizes: 748/64/10/4 ranges; 1,433 simple
  lowercase diffs; 50 extras; 667/775 XID ranges; 143,041 Unicode names).
- No stdlib regex module; no Python/FFI/unsafe pointers needed.

## 10. CPython behavioral probe results

Created and ran [`../probes/cpython_behavior_probes.py`](../probes/cpython_behavior_probes.py)
under `/usr/bin/python3.12`; recorded
[`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)
(3.12.3, `re` 2.2.1). It covers API/flags inventory, operations, empty matches,
findall/split/sub shapes, pos/endpos, anchors/boundaries, 44 syntax compile
cases, 30 error cases, flag validation, Unicode classes/case folding, empty
loops, escape map, and limit observations. Selected findings (search/match/
fullmatch, `{,m}`, empty-loop/capture rules, empty-region `\b`/`\B`,
final-newline `$` vs `\Z`, `pos`/`endpos` clamping, Unicode `\d`/`\w`/`\s`,
case extras, replacement template rules, `MAXREPEAT`/nesting/pattern/group
observations) are summarized in [`RECONNAISSANCE.md`](RECONNAISSANCE.md)
Section 5 and drive Phase 2/3 tests.

## 11. Security and complexity analysis

Documented in [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md): threat model,
catastrophic backtracking/ReDoS (bounded CPython probe timings recorded),
output amplification, compile exhaustion, large input decoding, empty-match
loops, input/UTF-8 validation, memory safety, and test-harness considerations.
Proposed limits with justification:

- `MAX_PATTERN_CODEPOINTS = 1,048,576` (pattern length; `limit:`).
- `MAX_GROUPS = 65,535` (capture/compile memory; `limit:`).
- `MAX_NESTING_DEPTH = 256` (parser stack; `limit:`; CPython accepts 200,
  fails ~500).
- `MAX_MATCH_STEPS = 100,000,000` per operation (ReDoS budget; `limit:`).
- `MAX_OUTPUT_BYTES = 1,073,741,824` logical guard (output/worked memory;
  `size:`), checked arithmetic before allocation, never allocating real 1 GiB
  buffers for tests.
- Repeat values valid only `< MAXREPEAT (4,294,967,295)`.
- Compatibility impact of limits is explicit; differential campaigns
  classify limit cases; future configurability deferred.

## 12. Proposed v0.1.0 scope

Included: core literals/escapes/classes/quantifiers/alternation/anchors/
boundaries/groups; named groups, backreferences, lookahead/lookbehind
(fixed-width), inline global/scoped flags, verbose/comments, ASCII/Unicode
classes and simple-lowercase+extras case folding, replacement templates;
`compile`, `search`, `match_prefix`/`Pattern.match`, `fullmatch`, `findall`,
`finditer`, `split`, `sub`, `subn`, `escape`, `Pattern`, `Match`, flag
constants; codepoint spans; empty-match progression; `pos`/`endpos`; checked
limits; deterministic `parse:`/`value:`/`limit:`/`size:` errors.

Deferred (deterministic `value:` rejection or omitted API; details in
[`API_SCOPE.md`](API_SCOPE.md) Section 7): `\N{NAME}`, atomic groups,
possessive quantifiers, conditional groups, `LOCALE`/`TEMPLATE`/`DEBUG` modes,
unknown flag bits, bytes patterns, `Scanner`, `purge`, `template`, global
cache, callable replacements, `RegexFlag` type, `Match.string`/`re`/
`__getitem__`/multi-arg `group`/`groups(default)`, lazy `finditer`, Python
dynamic `findall` shape, Python exception classes/messages.

## 13. Proposed architecture

Documented in [`ARCHITECTURE.md`](ARCHITECTURE.md), including a Mermaid diagram
and a pattern pipeline example. Proposed modules: `__init__`, `common`,
`unicode`, `tokens`, `ast`, `parser`, `compiler`, `engine`, `match`, `pattern`,
`replacement`, `api` under `libraries/re/mojo/mojo_re/`. Flat AST arena;
immutable `Program`/`Pattern`; `DecodedText` owned codepoint/byte-offset
buffers; iterative backtracking VM with capture undo log and step budget; owned
`Match` values with captured text/spans; replacement template parser/expander;
acyclic module dependencies; public exports limited to approved symbols; no
unsafe pointers/recursive structs/global state.

## 14. Testing strategy

Documented in [`TESTING_STRATEGY.md`](TESTING_STRATEGY.md): native Mojo tests
by layer (tokenizer/parser/AST/compiler/engine/Match/Pattern/replacement/API/
errors/Unicode/limits); Python smoke harness; Phase 3 CPython 3.12.3
differential harness with oracle isolation, exact output/span/error
comparison, deterministic failure diagnostics; proposed golden corpus JSON
format with metadata/oracle version, valid+invalid cases, regression cases,
drift check without silent golden rewriting; fixed-seed randomized,
metamorphic, adversarial, and resource tests (small configurable boundaries,
no real 1 GiB allocations); binary-safe private CLI framing. No exact test
counts are invented in Phase 1.

## 15. Proposed module structure

Created in Phase 1: no production modules. Proposed Phase 2 structure is in
[`ARCHITECTURE.md`](ARCHITECTURE.md) Section 1 and
[`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) Section 2:
`libraries/re/mojo/mojo_re/{__init__,common,unicode,tokens,ast,parser,compiler,
engine,match,pattern,replacement,api}.mojo`, with tests planned under
`libraries/re/tests/{mojo,python,vectors}/` and `libraries/re/pixi.toml`
(deferred to Phase 2, no lockfile fabrication).

## 16. Implementation plan for Phase 2

Detailed sequence in [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md):
Phase 2a scaffold/constants/checked safety/Unicode table generation; 2b
tokenizer/AST/parser; 2c compiler/program/lookbehind width; 2d engine/VM core
vertical slice, captures, flags/Unicode, lookaround/backrefs, empty-match
iteration; 2e findall/finditer/split/sub/subn/escape/top-level API/exports;
2f native tests, Python smoke harness, docs, validation. Includes gates,
risks/mitigations, and exit criteria; Phase 3 campaigns and Phase 5 benchmarks
are out of Phase 2 scope.

## 17. Files created

- `libraries/re/README.md` (under-reconnaissance status and proposed scope).
- `libraries/re/docs/`: `RECONNAISSANCE.md`, `API_SCOPE.md`,
  `REGEX_SYNTAX.md`, `ENGINE_RESEARCH.md`, `ARCHITECTURE.md`,
  `COMPATIBILITY_MATRIX.md`, `MOJO_FEASIBILITY.md`, `SECURITY_ANALYSIS.md`,
  `TESTING_STRATEGY.md`, `IMPLEMENTATION_PLAN.md`,
  `TOOLCHAIN_FEASIBILITY.md`, `PHASE_1_REPORT.md`.
- `libraries/re/probes/cpython_behavior_probes.py` and
  `libraries/re/probes/cpython_behavior_results.json`.
- `libraries/re/probes/mojo/` isolated probes (15 `.mojo` files; see
  [`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md) Section 1).

No production Mojo modules, tests, `pixi.toml`, lockfiles, or root files were
created/modified.

## 18. Git working-tree status

At report time: branch `main`, HEAD
`d9544cbfeebb8b3593922757fcebcd38ef4b9981`; working tree shows only
untracked `libraries/re/` (Phase 1 artifacts). No tracked modifications from
Phase 1; no commits/pushes/tags. Pre-existing repository state preserved.

## 19. Open questions and unresolved risks

- Top-level `match` name adaptation (`match_prefix`; method `match` OK) needs
  approval as part of API scope.
- `Match` attribute deviations (no `.string`/`.re`/`__getitem__`, etc.) and
  `findall` uniform shape / eager `finditer` / `split` Optional list are
  deliberate ownership/type adaptations requiring approval.
- Step-budget default (`MAX_MATCH_STEPS`) and fixed compile limits
  (`MAX_PATTERN_CODEPOINTS`, `MAX_GROUPS`, `MAX_NESTING_DEPTH`) are proposals
  with documented compatibility impact; configurability deferred.
- Exact `lastindex`/`lastgroup`, empty-loop, lookaround capture, and
  case-folding table behavior must be validated in Phase 2/3; probe cases are
  recorded but implementation/differential verification has not occurred.
- Unicode table generation provenance/licensing notice must be handled in
  Phase 2/release; `\N{NAME}` remains deferred.
- Pixi remains unavailable; package manifest/lock validation unresolved for
  Phase 2/6.

## 20. Final feasibility decision

The reconnaissance found no design blocker: Mojo 1.2.0 supports the required
primitives with documented adaptations, CPython 3.12.3 behavior is observable
and probe-recorded, the scope is bounded, and the architecture/
implementation plan are ready for Phase 2. No production implementation was
started in Phase 1.

**PHASE 1 COMPLETE — READY FOR PHASE 2**

Phase 2 has not started and will not begin automatically; explicit approval is
required.
