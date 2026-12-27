# Testing strategy — `mojo_re` v0.1.0 (Phase 1 plan + Phase 3 implementation)

Sections 1–8 preserve the Phase 1 testing plan. Phase 2 and Phase 3 have now
implemented the test layers and executed the differential campaigns; **Section
9 records the actual Phase 3 implementation, commands, and measured results.**
The pinned oracle is `/usr/bin/python3.12` (3.12.3); the Python driver
`.venv/bin/python` (3.13.14) orchestrates but is never the oracle. Phase 1
reconnaissance probes remain under [`../probes/`](../probes/).

## 1. Testing layers

1. **Native Mojo tests** (`libraries/re/tests/mojo/`) — unit and
   integration tests with no Python dependency; run with pinned Mojo 1.2.0.
2. **Python smoke tests** (`libraries/re/tests/python/`) — invoke the
   compiled native test/CLI entrypoint, verify public examples, exit codes,
   and framing; errors are not swallowed.
3. **CPython differential tests** (Phase 3) — execute the same operation
   against CPython 3.12.3 and the Mojo implementation, compare exact
   observable results, and fail with deterministic diagnostics.
4. **Golden corpus** (`libraries/re/tests/vectors/`) — versioned deterministic
   expected results generated with `/usr/bin/python3.12`, with drift checks.
5. **Randomized campaigns** — seeded generation of valid/malformed patterns,
   inputs, flags, and replacement templates.
6. **Metamorphic properties** — properties checkable without fixed expected
   outputs for generated cases.
7. **Adversarial/resource tests** — empty, zero-width, deep, long, Unicode,
   malformed, and bounded-backtracking cases; use small configurable limits,
   never real 1 GiB allocations.

## 2. Native Mojo tests (proposed modules/groups)

Tests should target each pipeline layer and the public API, with good failure
diagnostics and no hidden test-order dependencies. Planned coverage:

### 2.1 Tokenizer (`tokens.mojo`)

- Ordinary characters, escaped pairs (`\` + char), trailing backslash error,
  positions (including astral/combining code points), end-of-pattern tokens,
  punctuation vs escapes.

### 2.2 Parser/AST (`parser.mojo`, `ast.mojo`)

- Every syntax construct in the v0.1.0 scope; precedence/associativity of
  quantifiers/alternation; group numbering/named groups/groupindex order;
  Unicode identifier names; duplicates/open-group references; inline global
  vs scoped flags; verbose/comments; `{,m}`/`{,}`; malformed brace fallback.
- Errors for invalid patterns and deferred syntax; deterministic categories.
- AST shape (via public behavior or focused internal test seams only where
  necessary); width computation (fixed/variable) for lookbehind.
- Parser nesting limit boundary (small configurable test seam or direct
  limit check; do not rely on stack overflow).

### 2.3 Compiler/Program (`compiler.mojo`)

- Compiling each AST construct; character-class representation and
  ranges/categories; case-folding flags; lookbehind fixed-width validation;
  instruction/class growth guards; repeat bounds; no mutation after compile.
- Checked arithmetic boundaries for program/class size estimates.

### 2.4 Engine/VM (`engine.mojo`)

- Literals/classes/any/anchors/boundaries; greedy/lazy quantifiers and
  empty-body progress; alternation priority; captures/undo/lastindex/
  lastgroup; backreferences; lookahead/lookbehind captures and negative
  assertions; `pos`/`endpos` clamping; empty-match must-advance iteration;
  step-budget boundary using small configurable test limits.
- Unicode `\d`/`\w`/`\s`/case folding vs ASCII; astral/combining/multibyte
  input; grapheme boundary irrelevance; invalid pattern/escape handling.
- Deterministic `limit:`/`size:` errors; no partial results.

### 2.5 Match/Pattern/Replacement/API

- `Match` group/groups/groupdict/start/end/span/regs/expand/lastindex/
  lastgroup/pos/endpos; unmatched groups `None`/`-1`; owned text safety
  (results survive source temporaries); bounds errors for invalid groups.
- `Pattern` attributes/methods/reuse; top-level functions vs methods;
  `match_prefix` and `Pattern.match`; `findall` shape; eager `finditer`;
  `split` `None` groups; `sub`/`subn` templates/escapes/octal/count/empty
  matches/output guard; `escape` map; deferred features rejected.
- Public API import/compile example using only `mojo_re`.

### 2.6 Native test conventions

- Use existing PyroMojo patterns: test executables under `tests/mojo/`,
  `std.testing.TestSuite`, `assert_equal`/`assert_raises`, a test-support
  helper for exact match/error assertions, and no Python imports.
- Tests must be independent of Python and of the CPython golden corpus.
- Avoid duplicate tests with no additional value; keep test order
  independent; use temporary state safely and clean up.

## 3. CPython 3.12.3 behavior probes (Phase 1 artifact)

Phase 1 created:

- [`../probes/cpython_behavior_probes.py`](../probes/cpython_behavior_probes.py)
  — stdlib-only deterministic probe suite covering API/flags inventory,
  search/match/fullmatch, empty matches, findall/split/sub shapes, pos/endpos,
  anchors/boundaries, syntax compile results, errors, flag validation,
  Unicode classes/case folding, empty loops, escape map, and limits.
- [`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)
  — recorded output from `/usr/bin/python3.12` (3.12.3, `re` 2.2.1).

Run:

```bash
/usr/bin/python3.12 libraries/re/probes/cpython_behavior_probes.py \
  libraries/re/probes/cpython_behavior_results.json
```

This suite is a reconnaissance artifact and a starting point for Phase 3; it
does not replace the versioned golden corpus and drift checks planned for
Phase 3.

## 4. CPython differential testing (Phase 3 plan)

### 4.1 Oracle isolation and execution

- Oracle executes only under `/usr/bin/python3.12` (verified 3.12.3); never
  Python 3.13 and never system `mojo`.
- Mojo side runs through a compiled native test/CLI entrypoint with the pinned
  Mojo compiler; the Python oracle never imports or invokes the Mojo
  implementation.
- The Mojo entrypoint is a private development/test CLI (not exported from
  `mojo_re`), using binary-safe framing and explicit lengths (not delimiter
  framing) for arbitrary text; deterministic error serialization; process
  exit codes distinguish success/error; empty input vs missing options are
  distinguishable.
- Subprocess handling uses explicit timeouts, captures stdout/stderr/exit
  codes, and fails loudly on mismatch, crash, timeout, or malformed output.

### 4.2 Comparisons

Compare exact observable data, not only visual strings:

- Match success/failure and exact matched text.
- Match spans (code-point indices), `regs`, group spans, matched/unmatched
  group values, `groupdict`, `lastindex`/`lastgroup`, `pos`/`endpos`.
- `findall` adapted shape vs CPython group values; `finditer` match sequence;
  `split` parts and `None`s; `sub`/`subn` exact UTF-8 output and counts;
  `sub`/`expand` invalid-template errors.
- `escape` exact string.
- Pattern compile success/rejection with categories (`parse:`/`value:`/
  `limit:`/`size:`) and normalized condition details; acceptance vs rejection.
- Flags behavior (`Pattern.flags`, inline/scoped flags, rejected flags).
- Dialect-free arguments: `pos`, `endpos`, `maxsplit`, `count`, flags.
- Unicode: categories, case folding, astral/combining/multibyte, `(?a)` vs
  default, boundaries, `$`/`\Z`.

Do not normalize away differences in acceptance, spans, quoting/replacement
text, line endings, or Unicode behavior. For documented intentional
deviations (adapted result shapes, top-level `match_prefix`, error
categories, limits), compare against the documented Mojo contract and
transform CPython expected values only through explicitly documented
adapters; record every deviation.

### 4.3 Failure diagnostics

Every differential failure must print at minimum: category/case id, seed (if
randomized), case index, operation, pattern and flags, input (escaped
representation + lengths), replacement/count/pos/endpos/maxsplit where
applicable, expected CPython value (and expected error record), actual Mojo
value/error, and a minimal reproduction command. Avoid nondeterministic
failures; fixed seeds and stable iteration order.

## 5. Golden corpus format (proposed)

A deterministic JSON file under `libraries/re/tests/vectors/`, generated by a
script using `/usr/bin/python3.12` and drift-checked without automatic
overwrite:

```json
{
  "metadata": {
    "format": "pyromojo-re-golden-v1",
    "oracle": "CPython",
    "oracle_version": "3.12.3",
    "re_version": "2.2.1",
    "generator": "generate_re_golden.py",
    "seed": 20261227
  },
  "cases": [
    {
      "id": "reader_search_0001",
      "category": "reader|writer|flags|errors|unicode|replacement|...",
      "operation": "compile|search|match_prefix|fullmatch|findall|finditer|split|sub|subn|escape",
      "pattern": "...",
      "flags": 0,
      "string": "...",
      "repl": null,
      "pos": 0,
      "endpos": -1,
      "maxsplit": 0,
      "count": 0,
      "expected": {
        "value": {"span": [0, 2], "group": "ab", "groups": ["b"], "regs": [[0,2],[1,2]], "groupdict": {}, "lastindex": 1, "lastgroup": null, "pos": 0, "endpos": 2},
        "accept": true
      },
      "expected_error": null
    }
  ]
}
```

Golden case rules:

- Generated from the exact CPython 3.12.3 oracle; metadata records versions
  and format.
- Include valid cases (exact output/spans/groups/flags/escape/split/sub) and
  invalid cases (expected acceptance/rejection, normalized error
  classification).
- Store both valid and invalid patterns; include regression cases for every
  compatibility defect discovered during Phase 2/3.
- Deterministic ordering (stable category/order/ids); no environment-specific
  paths; reviewable diffs.
- Drift check: regenerate into a temporary location and compare to committed
  golden; fail if different. **Do not regenerate/overwrite the golden corpus
  to make failing tests pass**; investigate oracle/implementation changes and
  document reasoning before updating expected results.

## 6. Randomized and metamorphic campaigns (Phase 3 plan)

Use fixed seeds (e.g., `20261227`+) and bounded case counts; every failure
prints seed/index/inputs/expected/actual/reproduction. Categories:

### A. Valid-input generation

Generate grammar-based combinations of: field/row-like pattern sequences
(literals, classes/ranges, shorthand classes, quantifiers greedy/lazy,
alternation, anchors, groups/named groups, backrefs, lookaround, inline flags,
escapes/Unicode) and inputs (ASCII/Unicode, empty/empty fields, newlines/CRLF
in strings, astral/combining, repeated characters, long fields); flags
(`IGNORECASE`, `MULTILINE`, `DOTALL`, `VERBOSE`, `ASCII`, combinations
excluding invalid type conflicts); operations (`search`, `match_prefix`,
`fullmatch`, `findall`, `finditer`, `split`, `sub`, `subn`, `escape`) with
arguments (`pos`, `endpos`, `maxsplit`, `count`, replacement templates using
`\g`/numeric/escapes).

### B. Malformed/adversarial generation

Unclosed groups/quotes/classes, unexpected characters after groups, trailing
backslashes/escapes, invalid ranges, invalid group/name references, duplicate
names, bad flags/inline flags, invalid repetition bounds, deferred syntax
(atomic/possessive/conditional/`\N`), empty/very long patterns, deep nesting,
Unicode boundary values (0, surrogates, 0x10FFFF, astral, combining),
malformed replacement templates. Ensure generators stay within configured
limits and classify expected rejections separately from unexpected failures.

### C. Metamorphic properties (valid domain must be explicitly defined)

- **Literal escape identity:** for a string `s` and literal pattern
  `re.escape(s)`, `search(escaped, s)` matches the whole `s` at the expected
  position, and `fullmatch(escape(s), s)` succeeds; restrict to strings
  representable in Mojo/CPython without lone surrogates.
- **Quoting/escaping preservation:** `sub` with a template `\g<0>` alone
  reproduces the matched segments; `sub`/`split`/`findall` iteration matches
  are consistent with `finditer` spans where applicable.
- **Equivalent record/line forms:** for patterns/inputs where CPython's
  observed semantics are equivalent (e.g., `$`/`MULTILINE` on LF vs CRLF as
  defined by probes), results match CPython — compare to oracle rather than
  assuming equivalence universally.
- **Determinism:** repeated runs of the same operation/pattern/input produce
  identical results and error categories; no dependence on hash seed, dict
  insertion order, or previous calls.
- **Flag invariants:** `ASCII` versus default behavior follows documented
  observations; `NOFLAG` equals zero; `Pattern.flags` includes implicit
  `UNICODE` unless `ASCII`.
- Do not assume every arbitrary pattern/input roundtrips through every
  operation; define valid input domains per property and reject invalid cases
  in generators.

## 7. Adversarial and resource tests

- Empty pattern, empty input, zero-width matches, adjacent empty matches,
  patterns matching empty between characters, `findall`/`split`/`sub` empty
  behavior.
- Deeply nested groups (up to and just over `MAX_NESTING_DEPTH`), many groups
  at/over limits, long literal patterns, long quantifiers, repeated
  delimiters/escapes, invalid UTF-8 concerns (outside Mojo String domain,
  document), Unicode extremes (U+0000, combining, astral, noncharacters).
- Pathological backtracking candidates (`(a+)+b`, `(a|a)*b`, nested
  quantifiers) with small inputs and step-budget boundary tests using small
  configurable limits; verify `limit:` is deterministic and no unbounded run
  occurs. Do not run real stress tests that could destabilize the host.
- Output-size guard boundary tests using arithmetic/small configurable
  budgets; **never allocate a real 1 GiB buffer** to test the guard.
- Invalid group/name/index arguments, invalid flags, invalid replacement
  templates, deferred syntax; check deterministic categories and no partial
  public results.

## 8. Validation commands (planned; Phase 2/3)

Phase 1 did not run production tests. The established repository pattern is:

```bash
# Pinned compiler for native tests (example invocation; Phase 2 will define exact paths)
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/re/mojo <test-executable.mojo>

# Python smoke/differential tests (driver Python 3.13; oracle invoked explicitly as python3.12)
.venv/bin/python -m pytest -q libraries/re/tests/python
.venv/bin/ruff check libraries/re
.venv/bin/ruff format --check libraries/re
/usr/bin/python3.12 -m compileall -q libraries/re/tests/python

# Markdown link and whitespace checks (as used by repository phases)
git diff --check
```

Exact test-runner integration (`libraries/re/pixi.toml`, root scripts) is
deferred to Phase 2/6 per repository conventions; Pixi CLI is unavailable, so
no Pixi validation is claimed. Report actual test counts and exit statuses in
Phase 2/3; do not claim full CPython compatibility or Phase 3 campaigns
completed before they run.

## 9. Phase 3 implementation and measured results

### Implemented layout

```text
libraries/re/tests/
├── native/                      # 7 TestSuite modules + test_support.mojo (41 tests)
├── python/
│   ├── cli/re_cli.mojo          # private binary-framed JSON test CLI
│   ├── differential/
│   │   ├── re_oracle_model.py   # CPython 3.12.3 adapters + error classification
│   │   ├── oracle_cli.py        # JSONL oracle subprocess (run under 3.12.3)
│   │   ├── re_diff_support.py   # driver-side CLI bridge/comparison
│   │   ├── api_cases.py         # live API validation cases
│   │   ├── test_differential.py
│   │   └── test_unicode_matrix.py
│   ├── golden/
│   │   ├── case_definitions.py  # curated corpus definitions (no expected values)
│   │   ├── generate_golden.py   # CPython 3.12.3 generator + --check drift mode
│   │   ├── metadata.json        # format/oracle/version/counts
│   │   ├── patterns.jsonl ... unsupported.jsonl  # 9 corpus files (1,306 cases)
│   │   ├── checks.py
│   │   └── test_golden.py
│   ├── randomized/random_cases.py + test_randomized.py
│   ├── metamorphic/test_metamorphic.py
│   ├── adversarial/test_adversarial.py
│   ├── test_unicode_tables.py
│   ├── test_smoke.py + re_smoke_support.py + conftest.py
│   └── run_phase3.py            # all Phase 3 suites + reports/phase3_results.json
├── run_tests.py                 # native tests + Phase 3 runner + pytest
└── reports/phase3_results.json  # machine-readable Phase 3 results
```

### Oracle isolation and adapters

- All CPython behavior is evaluated by `/usr/bin/python3.12` through
  `oracle_cli.py`/`generate_golden.py` subprocesses. The driver Python 3.13
  never determines regex behavior; it only serializes cases and compares JSON.
- Documented adapters are centralized in `differential/re_oracle_model.py`:
  `endpos=-1` sentinel and pos/endpos clamping, `lastindex=None -> -1`,
  uniform `findall` rows, eager `finditer` list, `match_prefix` ↔ `re.match`,
  and error-category mapping. No spans, groups, text, counts, splits,
  substitutions, or other observable values are normalized away.
- Golden expected values are generated only from CPython 3.12.3; explicit
  deferred/unsupported cases record the scope-mandated `value:` rejection and
  retain CPython's `oracle_accepts`/error details.
- Oracle stdout/stderr is captured around evaluation (including DEBUG flag
  bytecode prints) and warnings are suppressed for deterministic output.

### Commands and results (executed 2026-12-27)

| Command | Result |
|---|---|
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py` | exit 0; 41 native + all Phase 3 suites + 14 pytest tests pass |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/python/run_phase3.py` | exit 0; report written; `failed_suites=[]` |
| `/usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --check` | exit 0; 1,306 golden cases across 9 files, no drift |
| `.venv/bin/python -m pytest -q libraries/re/tests/python` | exit 0; 14 passed |
| `.venv/bin/ruff check libraries/re` | exit 0; all checks passed |
| `.venv/bin/ruff format --check libraries/re` | exit 0; 45 files already formatted |
| `/usr/bin/python3.12 -m py_compile ...` (cache prefix outside repo) | exit 0 |

Measured counts:

- Golden corpus: **1,306 cases** (patterns 47, matching 210, captures 68,
  unicode 611, replacement 109, splitting 50, flags 79, errors 109,
  unsupported 23); **1,306 passed, 0 failed**.
- Live differential API: **392 operations** across every public operation
  (compile 44, search 43, match 21, match_prefix 20, fullmatch 41, findall 42,
  finditer 42, split 34, sub 37, subn 37, escape 6, expand 11, group_named 6,
  group_index 8); **392 passed, 0 failed**.
- Unicode matrix differential: **19,232 operations** (2,709 boundary
  codepoints × 6 class/ASCII patterns; all 1,433 `LOWER_PAIRS` and 56
  `EXTRA_FWD_PAIRS` pairs in both directions; 0 skipped specials); **all
  passed**.
- Randomized differential: seeds **20261227, 20261228, 20261229**; 72 generated
  patterns and 38 inputs per seed (216 patterns, 114 seed-input sets, 1,378
  operations per seed) = **4,134 operations**; **4,134 passed, 0 failed,
  4,134 oracle-accepted, 0 oracle-rejected, 0 oracle errors**.
- Metamorphic: **7 properties**, **1,131 CLI operations**, **730 checks**,
  **730 passed, 0 failed**.
- Adversarial: **57 cases** — limits 10, budget 11, output guard 5, malformed
  27, long input 2, nested assertions 2 — **57 passed, 0 failed**.
- Unicode table integrity: generator deterministic across runs; 71,306 bytes,
  10 tables, byte-for-byte match with checked-in `unicode_tables.mojo`;
  metadata Unicode 15.0.0 / CPython 3.12.3.

Mismatches encountered during initial golden generation (3) were classified as
intentional v0.1.0 contract/domain differences and explicitly recorded in the
corpus (lone surrogate rejection due to valid-UTF-8 `String`, inline `a`/`u`
removal `value:` category, and deferred possessive rejection precedence). No
in-scope production defects remained and no production implementation files
were changed in Phase 3.

See [`PHASE_3_COMPATIBILITY_REPORT.md`](PHASE_3_COMPATIBILITY_REPORT.md),
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md), and
[`../tests/reports/phase3_results.json`](../tests/reports/phase3_results.json).

## 10. Phase 4 review regression tests and validation

Phase 4 added targeted regression coverage for the review fixes without
changing the Phase 3 corpus or its measured counts:

- Native tests (44 total across 7 modules):
  - `test_api.mojo::test_group_named_empty_name_regression` — the fixed empty
    group-name lookup (CR-001).
  - `test_compiler.mojo::test_malformed_metadata_validation` — new compiler
    metadata validation (CR-002).
  - `test_security.mojo::test_malformed_metadata_protection` — new VM
    malformed-program guards (CR-002).
- Python tests (16 total: 5 smoke + 9 Phase 3 wrappers + 2 Phase 4 tests):
  - `test_phase4_regressions.py::test_group_named_empty_name_regression` —
    live CPython 3.12.3 differential regression for CR-001 (4 cases).
  - `test_phase4_regressions.py::test_oracle_tools_reject_non_oracle_python` —
    verifies `oracle_cli.py`, `generate_golden.py`, and
    `tools/gen_unicode_tables.py` refuse a non-3.12.3 driver (skipped only if
    the pytest driver itself is 3.12.3).

The Phase 3 report's historical counts (41 native, 14 pytest) are preserved;
Phase 3 suite results remain unchanged (1,306 golden; 392 live API; 19,232
Unicode matrix; 4,134 randomized; 730 metamorphic checks; 57 adversarial).

Final Phase 4 validation (executed 2026-12-27 with the pinned toolchain; all
exit 0):

| Command | Result |
|---|---|
| `PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --check` | golden drift check OK: 1,306 cases across 9 files |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py` | 44 native tests passed; all Phase 3 suites passed; 16 pytest tests passed; `re: all tests passed` |
| `.venv/bin/ruff check libraries/re` | all checks passed |
| `.venv/bin/ruff format --check libraries/re` | all files formatted |
| `/usr/bin/python3.12` `py_compile` over `libraries/re/**/*.py` | 28 files compiled |
| `tomllib.load` of `libraries/re/pixi.toml` | parsed; tasks `test`, `test-python` |
| Local Markdown link scan over `libraries/re/**/*.md` | 0 broken links |
| `git diff --check` | no whitespace errors |

See [`PHASE_4_REPORT.md`](PHASE_4_REPORT.md) and
[`REVIEW_FINDINGS.md`](REVIEW_FINDINGS.md).
