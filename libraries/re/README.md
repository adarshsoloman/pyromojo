# Regular Expressions (`re`) — Mojo port

**Status:** Phase 2 — Native Mojo Implementation **complete, pending Phase 3
CPython differential compatibility validation**. This directory now contains a
native, self-contained Mojo regex engine in `mojo/mojo_re/`, native Mojo tests,
minimal Python smoke tests, and implementation documentation. The Phase 1
reconnaissance documents and probes are preserved unchanged for reference.
The library is **not released** yet; root test-runner integration, release
notes, tags, and publication belong to later phases.

- **Package:** `mojo_re` under `libraries/re/mojo/mojo_re/`.
- **Version:** `v0.1.0` (development).
- **Target compiler:** Mojo 1.2.0 (`2016d0cd`) at
  `.pixi/envs/default/bin/mojo`, `MODULAR_HOME` set to
  `.pixi/envs/default/share/max`.
- **Behavioral reference (oracle):** CPython 3.12.3 `re` / `_sre` at
  `/usr/bin/python3.12` (PSF-2.0; reference only, not a runtime dependency).
  The implementation is written in native Mojo and does not invoke Python or
  link any CPython/third-party regex engine.
- **License:** Apache-2.0 for PyroMojo implementation code (root
  [`LICENSE`](../../LICENSE)).
- **Pixi CLI:** unavailable in the verified environment (`pixi: not found`);
  `libraries/re/pixi.toml` follows repository conventions, but Pixi solve,
  install, and task execution are **not** verified and no `pixi.lock` is
  claimed.

## What this is

`mojo_re` is a native Mojo regular-expression engine implementing the approved
v0.1.0 compatibility subset of CPython 3.12.3 `re`. It uses a tokenizer, a
recursive-descent parser producing a flat AST arena, a bytecode compiler, and
an iterative bounded backtracking VM with explicit capture rollback and step
accounting. Ownership is explicit: `Pattern` owns its compiled program and
metadata, `Match` owns its spans and captured text, and no borrowed input view
or pointer escapes.

## Public API (v0.1.0)

Exports from `mojo_re` (`libraries/re/mojo/mojo_re/__init__.mojo`):

- **Flag constants:** `NOFLAG`, `TEMPLATE`, `IGNORECASE`, `LOCALE`,
  `MULTILINE`, `DOTALL`, `UNICODE`, `VERBOSE`, `DEBUG`, `ASCII`, plus one-letter
  aliases `T`, `I`, `L`, `M`, `S`, `U`, `X`, `A`.
- **Limit constants:** `MAX_PATTERN_CODEPOINTS = 1048576`,
  `MAX_GROUPS = 65535`, `MAX_NESTING_DEPTH = 256`,
  `MAX_MATCH_STEPS = 100000000`, `MAX_OUTPUT_BYTES = 1073741824`.
- **Functions:** `compile`, `search`, `match_prefix`, `fullmatch`, `findall`,
  `finditer`, `split`, `sub`, `subn`, `escape`.
- **Types:** `Pattern`, `Match`.

`match_prefix` is the module-level equivalent of Python `re.match` because
`match` is reserved at Mojo top level; `Pattern.match` is available as a
method. `Pattern` exposes `pattern`, `flags`, `groups`, `groupindex` and
methods `search`, `match`, `fullmatch`, `findall`, `finditer`, `split`, `sub`,
`subn`. `Match` exposes `group`, `group_named`, `groups`, `groupdict`, `start`,
`end`, `span`, `regs`, `expand`, and fields `lastindex` (1-based, or `-1`),
`lastgroup`, `pos`, `endpos`.

### Implemented behavior

- **Syntax:** literals and escapes (`\a\b\f\n\r\t\v\\`, `\xHH`, `\uHHHH`,
  `\UHHHHHHHH`, octal, escaped punctuation/non-ASCII), character classes,
  ranges, negation, `\d \D \s \S \w \W`, `.`, anchors `^ $ \A \Z`, word
  boundaries `\b \B`, alternation, capturing/non-capturing/named groups
  (`(?P<name>...)`, `(?P=name)`), numeric and named backreferences, greedy and
  lazy quantifiers (`* + ? {m} {m,n} {m,} {,m} {,}`), positive/negative
  lookahead and fixed-width lookbehind, global and scoped inline flags
  (`i m s x a u`, `-` scoping), verbose mode, and `(?#...)` comments.
- **Operations:** leftmost-first matching with CPython-compatible priority,
  `pos`/`endpos` clamping (`endpos = -1` is the Mojo sentinel for end of
  string), empty-match `must_advance` iteration, `findall`/`split`/`finditer`
  shapes, replacement templates (`\1`, `\g<name>`, `\g<number>`, `\g<0>`,
  standard escapes, preserved unknown escapes), `Match.expand`, and
  `escape` over CPython's 24 special characters.
- **Unicode:** codepoint-based indexing/spans (Python `str` semantics),
  generated Unicode 15.0.0 tables for `\d`/`\w`/`\s`, linebreak and identifier
  checks, simple case folding plus CPython `_EXTRA_CASES` behavior, and ASCII
  mode (`(?a)` / `ASCII`). Tables are generated from CPython 3.12.3 by
  `tools/gen_unicode_tables.py` (development-time only).
- **Errors:** deterministic Mojo `Error` values with category prefixes
  `pattern:`, `parse:`, `compile:`, `match:`, `limit:`, `replacement:`,
  `value:`, `size:` (see [`docs/ERRORS.md`](docs/ERRORS.md)).
- **Safety:** checked arithmetic, explicit parser nesting/group/pattern limits,
  bounded VM step budget (`MAX_MATCH_STEPS`), validated bytecode indices,
  bounds-checked tables, and a 1 GiB logical working-memory/output guard.

### Deferred / intentionally excluded in v0.1.0

These fail deterministically rather than silently approximating behavior:
`\N{name}` Unicode named escapes (`value: unsupported \N escape`), atomic
groups `(?>...)`, possessive quantifiers, conditional groups `(?(id)...)`,
`LOCALE`/`TEMPLATE`/`DEBUG` modes, bytes patterns, `Scanner`, `purge`,
`template`, a `RegexFlag` type, global compile cache, callable replacement
functions, `Pattern.scanner`, `Match.string` / `Match.re` / `__getitem__`,
multi-argument `group`, and Python exception classes/exact messages.

Intentional API adaptations: `match_prefix` (top-level name), `endpos = -1`
sentinel, `findall` uniform `List[List[String]]` (unmatched groups become
`""`), `finditer` eager `List[Match]`, `split` returning
`List[Optional[String]]`, `Match.lastindex` as `Int` (`-1` when no group),
`Match.group_named` instead of string-key indexing, and owned `Match` results
with no input/pattern references. These are documented in Phase 1's
[`docs/API_SCOPE.md`](docs/API_SCOPE.md) and
[`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md); this is not
full Python standard-library `re` compatibility.

## Quick start (verified with pinned Mojo 1.2.0)

Save this as a temporary file (for example `/tmp/re_example.mojo`), then from
the repository root run:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/re/mojo /tmp/re_example.mojo
```

```mojo
from mojo_re import IGNORECASE, compile, escape, search, split, sub

def main() raises:
    var m = search(r"(?P<word>[a-z]+)", "Hello World", IGNORECASE)
    if m.__bool__():
        print(m.value().span(0), m.value().group_named("word").value())
    var p = compile(r"(\d+)-(\d+)")
    var rows = p.findall("10-20 and 30-40")
    print(len(rows), rows[0][0], rows[0][1])
    print(split(r"[,;]", "a,b;c"))
    print(sub(r"(?P<digit>\d)", r"[\g<digit>]", "a1b2"))
    print(escape("a.b c"))
```

Expected output:

```text
(0, 5) Hello
2 10 20
[a, b, c]
a[1]b[2]
a\.b\ c
```

## Testing

The local test runner uses the pinned Mojo compiler and CPython 3.12.3 oracle:

```bash
.venv/bin/python libraries/re/tests/run_tests.py
```

This compiles and runs the seven native Mojo test modules under
`tests/native/` and then runs the minimal Python smoke tests under
`tests/python/` with pytest. The smoke tests invoke the native package through
a private development CLI (`tests/python/cli/re_cli.mojo`); they are not the
Phase 3 differential campaign.

Individual native tests can be built manually:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build libraries/re/tests/native/test_api.mojo \
  -I libraries/re/mojo -I libraries/re/tests/native -o /tmp/test_api
/tmp/test_api
```

## Documentation

### Phase 2 implementation documents

| Document | Contents |
|---|---|
| [`docs/IMPLEMENTATION.md`](docs/IMPLEMENTATION.md) | Module map, pipeline, bytecode instruction set, VM/capture rollback, ownership, Unicode provenance, pipeline example |
| [`docs/ERRORS.md`](docs/ERRORS.md) | Deterministic error categories, ordering, examples, and deferred-feature errors |
| [`docs/SECURITY.md`](docs/SECURITY.md) | Resource limits, enforcement points, execution budget, residual ReDoS risks, and safety properties |
| [`docs/PHASE_2_REPORT.md`](docs/PHASE_2_REPORT.md) | Phase 2 completion report, tests, known gaps, and Phase 3 readiness |

### Phase 1 reconnaissance and design documents (preserved)

| Document | Contents |
|---|---|
| [`docs/RECONNAISSANCE.md`](docs/RECONNAISSANCE.md) | Environment, repository conventions, CPython implementation study, API/system inventory, probe summary, ecosystem audit, licensing |
| [`docs/API_SCOPE.md`](docs/API_SCOPE.md) | Frozen v0.1.0 constants, types, signatures, defaults, returns, errors, deferrals |
| [`docs/REGEX_SYNTAX.md`](docs/REGEX_SYNTAX.md) | Syntax inventory and support matrix |
| [`docs/ENGINE_RESEARCH.md`](docs/ENGINE_RESEARCH.md) | Backtracking vs Thompson NFA vs DFA/hybrid analysis and recommendation |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Proposed module responsibilities, pipeline, data structures, ownership, limits, example pipeline |
| [`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md) | Feature-by-feature CPython behavior, support, deviations, deferrals |
| [`docs/MOJO_FEASIBILITY.md`](docs/MOJO_FEASIBILITY.md) | Verified Mojo 1.2.0 language/API probes and implications |
| [`docs/SECURITY_ANALYSIS.md`](docs/SECURITY_ANALYSIS.md) | ReDoS/catastrophic backtracking, resource limits, threat model, residual risks |
| [`docs/TESTING_STRATEGY.md`](docs/TESTING_STRATEGY.md) | Native, differential, golden, randomized, adversarial, metamorphic plans |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | Phase 2 sequence, gates, risks, and validation |
| [`docs/TOOLCHAIN_FEASIBILITY.md`](docs/TOOLCHAIN_FEASIBILITY.md) | Pinned toolchain verification and probe invocation |
| [`docs/PHASE_1_REPORT.md`](docs/PHASE_1_REPORT.md) | Phase 1 completion report and decision |

Probes and tooling:

- [`probes/cpython_behavior_probes.py`](probes/cpython_behavior_probes.py) —
  deterministic CPython 3.12.3 probe suite (reusable in Phase 3).
- [`probes/cpython_behavior_results.json`](probes/cpython_behavior_results.json) —
  recorded Phase 1 oracle output.
- [`probes/mojo/`](probes/mojo/) — isolated Mojo 1.2.0 feasibility probes.
- [`tools/gen_unicode_tables.py`](tools/gen_unicode_tables.py) — development-time
  Unicode table generator (run with `/usr/bin/python3.12`; not a runtime
  dependency).

## Toolchain requirements (verified)

| Component | Value |
|---|---|
| Mojo | 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` — 3.12.3 |
| Python driver | `.venv/bin/python` — 3.13.14 (orchestration/tests only) |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Platform | Ubuntu 24.04.5 LTS, x86_64; AMD Ryzen 7 6800H, 16 logical CPUs, ~14 GiB RAM |
| Pixi CLI | unavailable (`pixi: not found`) |

The system `mojo` executable is never used. Python 3.13 is never used as the
compatibility oracle.

## Current development status

- Phase 1 reconnaissance and design: complete; artifacts preserved.
- Phase 2 native implementation: complete (this tree), pending Phase 3
  compatibility validation.
- Phase 3 differential testing: not started.
- Phase 4 code review: not started.
- Phase 5 benchmarking: not started.
- Phase 6 release: not started.

No root test-runner/catalog integration or release artifacts exist yet.
Approval is required before Phase 3 begins.
