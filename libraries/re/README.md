# Regular Expressions (`re`) — Mojo port

**Status:** Published 2026-12-28 as source tag `re-v0.1.0` plus source-only
GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/re-v0.1.0>). This
directory contains a native, self-contained Mojo regex engine in
`mojo/mojo_re/`, native Mojo tests, the Phase 3 CPython 3.12.3 oracle/
differential/golden/randomized/metamorphic/adversarial test suites and
reports, Phase 4 review findings and regression tests, the Phase 5
reproducible benchmark harness and results under `benchmarks/`, and Phases
1–6 implementation, performance, and release documentation. The library is
released as a v0.1.0 source release inside the PyroMojo monorepo.

Validated compatibility claim: **validated compatibility with the tested
CPython 3.12.3 behavior within the explicitly documented v0.1.0 scope.** It is
not a claim of full Python standard-library `re` compatibility.

- **Package:** `mojo_re` under `libraries/re/mojo/mojo_re/`.
- **Version:** `v0.1.0` (released).
- **Supported compiler:** Mojo 1.2.0 (`2016d0cd`) at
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

## Why it exists

`mojo_re` provides a native Mojo regular-expression engine without a Python
runtime, CPython FFI, or third-party regex dependency. It targets the
approved CPython 3.12.3 `str` regex subset used by common text-processing
workloads (groups, named groups, backreferences, lookaround, inline flags,
Unicode classes, and replacement templates), while making resource behavior
explicit through bounded execution and deterministic errors. It is intended
for Mojo code that wants Python-like regex semantics without embedding Python,
and for users who value a documented, testable compatibility boundary.

## Installation and workspace usage

There is no standalone packaged distribution artifact (wheel/Conda/
`.mojopkg`) for v0.1.0; this is a source release inside the PyroMojo monorepo.
From the repository root, compile and run against the pinned Mojo 1.2.0
compiler using the package include directory:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run -I libraries/re/mojo /tmp/re_example.mojo
```

Import instructions in Mojo source:

```mojo
from mojo_re import Pattern, Match, compile, search, match_prefix, fullmatch
from mojo_re import findall, finditer, split, sub, subn, escape, IGNORECASE
```

`libraries/re/pixi.toml` declares the `pyromojo-re` workspace (`version =
"0.1.0"`) and delegates `test` to the root library runner
(`python ../../scripts/run_library_tests.py re` from the library workspace).
From the repository root, validate directly with the pinned toolchain:

```bash
PATH="$PWD/.pixi/envs/default/bin:$PATH" \
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
.venv/bin/python scripts/run_library_tests.py re
```

The root `pixi.toml` exposes the matching `test-re` task. The Pixi CLI is
unavailable in the verified environment (`pixi: not found`), so no Pixi
solve/install/task execution is claimed and no `pixi.lock` is committed.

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

## Resource limits and security

| Limit | Value | Behavior |
|---|---:|---|
| `MAX_PATTERN_CODEPOINTS` | 1,048,576 | Longer patterns rejected with `limit:` |
| `MAX_GROUPS` | 65,535 | Group 65,536 rejected with `limit:` |
| `MAX_NESTING_DEPTH` | 256 | Deeper parser/group nesting rejected with `limit:` |
| `MAX_MATCH_STEPS` | 100,000,000 | Per-operation VM step budget; exhaustion raises `limit:` |
| `MAX_OUTPUT_BYTES` | 1 GiB | Checked tracked working-memory/output guard (`size:`) |

Repeat bounds are validated (`< 4,294,967,295`); lookbehind must be fixed-width
and `<= 100,000,000`. The matching engine is a bounded backtracking VM: the
step budget turns unbounded backtracking into a deterministic error, but the
engine is **not ReDoS-immune**, the budget is not publicly configurable in
v0.1.0, and `MAX_OUTPUT_BYTES` bounds tracked logical bytes rather than total
process RSS or retained eager results. See [`docs/SECURITY.md`](docs/SECURITY.md)
for enforcement points, residual risks, and tested boundaries, and
[`docs/ERRORS.md`](docs/ERRORS.md) for deterministic error categories.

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

The complete local test runner uses the pinned Mojo compiler and CPython
3.12.3 oracle:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py
```

It builds and runs the seven native Mojo test modules (44 tests), runs the
Phase 3 differential suites and writes the machine-readable report at
[`tests/reports/phase3_results.json`](tests/reports/phase3_results.json), and
runs the Python pytest suite (16 tests: 5 smoke tests, 9 Phase 3 suite
wrappers, and 2 Phase 4 regression tests). Phase 3's historical report records
41 native and 14 pytest tests at Phase 3 close.

The Phase 3 suites can also be run directly:

```bash
# All Phase 3 suites + machine report (driver Python 3.13 orchestrates;
# CPython 3.12.3 is invoked as a separate oracle subprocess)
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/python/run_phase3.py

# Golden corpus drift check (must run under the pinned oracle)
/usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --check

# Python smoke + Phase 3 pytest wrappers
.venv/bin/python -m pytest -q libraries/re/tests/python
```

Measured results (Phase 3 suites plus Phase 4 regressions; all passing):

| Suite | Result |
|---|---:|
| Golden corpus (`tests/python/golden/`) | 1,306 / 1,306 cases across 9 files |
| Live differential API validation | 392 / 392 operations |
| Unicode matrix differential | 19,232 / 19,232 operations (2,709 boundary codepoints; all 1,433 lower pairs + 56 extra pairs) |
| Randomized differential | 4,134 / 4,134 operations across 3 fixed seeds |
| Metamorphic properties | 730 / 730 checks (1,131 CLI operations, 7 properties) |
| Adversarial / resource limits | 57 / 57 cases |
| Unicode table integrity | deterministic, byte-for-byte match (10 tables, 71,306 bytes) |
| Native Mojo tests | 44 / 44 passed (7 modules) |
| Python pytest tests | 16 / 16 passed (5 smoke + 9 Phase 3 + 2 Phase 4 regression tests) |

The private development CLI (`tests/python/cli/re_cli.mojo`) uses binary request
framing and strict JSON payloads; it is test infrastructure, not public API.
See [`docs/PHASE_3_REPORT.md`](docs/PHASE_3_REPORT.md) and
[`docs/PHASE_3_COMPATIBILITY_REPORT.md`](docs/PHASE_3_COMPATIBILITY_REPORT.md).

Individual native tests can be built manually:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build libraries/re/tests/native/test_api.mojo \
  -I libraries/re/mojo -I libraries/re/tests/native -o /tmp/test_api
/tmp/test_api
```

## Performance benchmarks

Phase 5 added a reproducible benchmark harness under
[`benchmarks/`](benchmarks/README.md) comparing the native Mojo engine with
CPython 3.12.3 on 185 timing workloads (12 categories, 100–1,000,000
codepoint inputs) and 11 fresh-process memory cases. Timing is accepted only
when both implementations produce byte-for-byte identical canonical results
on all 185 workloads (14,079,561 bytes).

Recorded high-level results (single host, Mojo 1.2.0 vs CPython 3.12.3):

- Compilation: 31/34 compile workloads favor Mojo, 6.21x–20.11x faster
  (e.g. 131,072-codepoint literal: 13.522 ms vs 84.026 ms; 512 groups:
  101.68 us vs 2.045 ms).
- Matching/features: 37 Mojo-faster / 148 CPython-faster / 0 similar; the
  native intentional backtracking VM is currently slower than CPython's C
  engine on most input-scaling and decode-heavy workloads, while `escape`
  (8.2x–10.5x) and long `(a+)\1` backreference scaling (up to 108.7x on
  100k input) favor Mojo.
- A focused VM scratch-buffer reuse optimization (no semantic change) reduced
  the 3-run Mojo benchmark campaign wall time from 20.13–20.62 s to
  12.28–12.79 s; 74 workloads improved >1.05x and 44 regressed <0.95x (worst
  0.80x on a bounded ambiguous-alternation backtracking case).
- Eager full-input decoding (`DecodedText`) and eager owned `Match` results
  are measured memory/CPU bottlenecks (1M single match: ~18.9 MB incremental
  RSS; eager `finditer` 1M: ~107.5 MB).

These results are environment-specific and not a universal performance claim;
some timing workloads remain slower than CPython and are reported explicitly.
See [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md) and
[`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md).

Reproduce (pinned toolchain, from the repository root):

```bash
# Timing campaign + correctness gate (3 driver processes per implementation)
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  libraries/re/benchmarks/runners/run_benchmarks.py \
  --runs 3 --label baseline \
  --output libraries/re/benchmarks/results/baseline.json --overwrite

# Validate result document and render tables
/usr/bin/python3.12 libraries/re/benchmarks/runners/validate_results.py \
  libraries/re/benchmarks/results/baseline.json
/usr/bin/python3.12 libraries/re/benchmarks/runners/compare_results.py \
  libraries/re/benchmarks/results/baseline.json \
  --memory libraries/re/benchmarks/results/memory_optimized.json \
  --output libraries/re/benchmarks/results/optimized_tables.md

# Fresh-process peak RSS measurement (default 3 repeats)
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  libraries/re/benchmarks/runners/measure_memory.py \
  --label optimized \
  --output libraries/re/benchmarks/results/memory_optimized.json --overwrite

# Before/after optimization comparison
/usr/bin/python3.12 libraries/re/benchmarks/runners/compare_optimizations.py \
  libraries/re/benchmarks/results/baseline.json \
  libraries/re/benchmarks/results/optimized.json \
  --output libraries/re/benchmarks/results/optimized_vs_baseline_tables.md
```

## Documentation

### Phase 6 release documents

| Document | Contents |
|---|---|
| [`CHANGELOG.md`](CHANGELOG.md) | v0.1.0 added features, compatibility, performance, testing, and known limitations |
| [`docs/RELEASE_NOTES_v0.1.0.md`](docs/RELEASE_NOTES_v0.1.0.md) | Concise technical release summary for v0.1.0 |
| [`docs/GITHUB_RELEASE_DRAFT.md`](docs/GITHUB_RELEASE_DRAFT.md) | Published GitHub Release description |
| [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md) | Release gate checklist and publication checkpoint status |
| [`docs/PHASE_6_REPORT.md`](docs/PHASE_6_REPORT.md) | Phase 6 audit, integration, validation, and approval status |

### Phase 5 performance documents

| Document | Contents |
|---|---|
| [`benchmarks/README.md`](benchmarks/README.md) | Harness layout, prerequisites, reproduction commands, workload inventory, formats, measurement conventions, limitations |
| [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md) | Environment, methodology, compilation/matching/feature/scaling/backtracking/memory results, bottlenecks, optimization experiment, limitations |
| [`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md) | Phase 5 completion report, before/after results, production changes, validation, files, git status, Phase 6 readiness |
| [`benchmarks/results/optimized_tables.md`](benchmarks/results/optimized_tables.md) | Final CPython vs Mojo workload tables and memory section |
| [`benchmarks/results/optimized_vs_baseline_tables.md`](benchmarks/results/optimized_vs_baseline_tables.md) | Before/after optimization comparison |

### Phase 4 review documents

| Document | Contents |
|---|---|
| [`docs/CODE_REVIEW.md`](docs/CODE_REVIEW.md) | Scope, architecture/VM/capture/Unicode/security/testing/documentation assessments, finding summary |
| [`docs/REVIEW_FINDINGS.md`](docs/REVIEW_FINDINGS.md) | Structured finding register with severity, evidence, fixes, and regression coverage |
| [`docs/PHASE_4_REPORT.md`](docs/PHASE_4_REPORT.md) | Phase 4 completion report, fixes, validation results, and Phase 5 readiness |

### Phase 3 validation documents

| Document | Contents |
|---|---|
| [`docs/PHASE_3_COMPATIBILITY_REPORT.md`](docs/PHASE_3_COMPATIBILITY_REPORT.md) | Supported/verified, documented differences, unsupported/rejected, defects, untested areas, and measured compatibility matrix |
| [`docs/PHASE_3_REPORT.md`](docs/PHASE_3_REPORT.md) | Phase 3 completion report, architecture, oracle details, corpus design, all suite results, files, and Phase 4 readiness |
| [`tests/reports/phase3_results.json`](tests/reports/phase3_results.json) | Machine-readable Phase 3 suite results and environment metadata |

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
- Phase 2 native implementation: complete; artifacts preserved.
- Phase 3 differential testing and compatibility validation: complete;
  artifacts preserved.
- Phase 4 code review and documentation: complete; artifacts preserved.
- Phase 5 performance benchmarking and analysis: complete; artifacts preserved.
- Phase 6 release preparation: complete; v0.1.0 published 2026-12-28 as
  source tag `re-v0.1.0` plus source-only GitHub Release
  (<https://github.com/adarshsoloman/pyromojo/releases/tag/re-v0.1.0>;
  no assets uploaded).

Root test-runner, Pixi task, catalog, and third-party-notice integration are
committed on `main`. No standalone packaged distribution artifact exists; the
release is a source tag and source-only GitHub Release inside the PyroMojo
monorepo.

## License and provenance

- **PyroMojo implementation code:** Apache-2.0 (root [`LICENSE`](../../LICENSE)).
- **Behavioral reference:** CPython 3.12.3 standard-library `re`/`_sre`
  (PSF-2.0), used only for tests and behavioral/differential comparison; no
  CPython source code is vendored or copied. The implementation is native
  Mojo and does not invoke Python or link a third-party regex engine.
- **Generated Unicode tables:** `mojo/mojo_re/unicode_tables.mojo` is
  generated at development time by `tools/gen_unicode_tables.py` from CPython
  3.12.3 / Unicode 15.0.0 data (`unicodedata`, `_sre.unicode_tolower`,
  `re._casefix._EXTRA_CASES`, and `str.isdecimal`/`isspace`/`isidentifier`).
  The file records `UNICODE_VERSION = "15.0.0"`,
  `CPYTHON_ORACLE_VERSION = "3.12.3"`, and `TABLE_SOURCE`. Unicode Character
  Database data is under the Unicode License V3
  (<https://www.unicode.org/license.txt>). The generator is not a runtime
  dependency.
- **Derived data:** golden corpus files, probe results, and benchmark results
  are derived from observed CPython 3.12.3 behavior or pinned-toolchain test
  runs; generated benchmark datasets are not committed.
- **Full notices:** root [`THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md).
