# Testing strategy — `mojo_re` v0.1.0 (Phase 1 plan)

This is the Phase 1 testing plan for the native Mojo `re` port. It defines
how Phase 2 native tests and Phase 3 CPython 3.12.3 differential validation
will be built. **No production tests or golden corpus exist yet; Phase 1
created only reconnaissance probes under [`../probes/`](../probes/).** The
pinned oracle is `/usr/bin/python3.12` (3.12.3); the Python driver
`.venv/bin/python` (3.13.14) orchestrates but is never the oracle.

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
