# Changelog

All notable changes to the `re` native Mojo port will be documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and
[Semantic Versioning](https://semver.org/).

## [re-v0.1.0] — 2026-12-28 (released)

Initial native Mojo implementation of the approved v0.1.0 subset of CPython
3.12.3's `re` module, verified differentially against the exact CPython 3.12.3
oracle and benchmarked on 185 workloads. Released as the `re-v0.1.0` source tag
plus source-only GitHub Release
(<https://github.com/adarshsoloman/pyromojo/releases/tag/re-v0.1.0>).

### Added

- **Native Mojo package** (`libraries/re/mojo/mojo_re/`) with public exports
  in `__init__.mojo`:
  - **Flag constants:** `NOFLAG = 0`, `TEMPLATE = 1`, `IGNORECASE = 2`,
    `LOCALE = 4`, `MULTILINE = 8`, `DOTALL = 16`, `UNICODE = 32`,
    `VERBOSE = 64`, `DEBUG = 128`, `ASCII = 256`, and short aliases `T`, `I`,
    `L`, `M`, `S`, `U`, `X`, `A`.
  - **Limit constants:** `MAX_PATTERN_CODEPOINTS = 1048576`,
    `MAX_GROUPS = 65535`, `MAX_NESTING_DEPTH = 256`,
    `MAX_MATCH_STEPS = 100000000`, `MAX_OUTPUT_BYTES = 1073741824` (1 GiB).
  - **Types:** `Pattern` and `Match`.
  - **Functions:** `compile`, `search`, `match_prefix`, `fullmatch`,
    `findall`, `finditer`, `split`, `sub`, `subn`, and `escape`.
- **Supported syntax:** literals and escapes (`\a\b\f\n\r\t\v\\`, `\xHH`,
  `\uHHHH`, `\UHHHHHHHH`, octal, escaped punctuation/non-ASCII), character
  classes with ranges and negation, `\d \D \s \S \w \W`, `.`, anchors `^ $ \A
  \Z`, word boundaries `\b \B`, alternation, capturing/non-capturing/named
  groups (`(?P<name>...)`, `(?P=name)`), numeric and named backreferences,
  greedy and lazy quantifiers (`* + ? {m} {m,n} {m,} {,m} {,}`),
  positive/negative lookahead and fixed-width lookbehind, global and scoped
  inline flags (`i m s x a u`, `-` scoping), verbose mode, and `(?#...)`
  comments.
- **Operations:** leftmost-first matching; `pos`/`endpos` clamping with
  `endpos = -1` as the Mojo end-of-string sentinel; empty-match progression;
  `findall`, `finditer`, `split`, `sub`, and `subn`; replacement templates
  (`\1`, `\g<name>`, `\g<number>`, `\g<0>`, standard escapes, preserved
  unknown escapes); `Match.expand`; and `escape` over CPython's 24 special
  ASCII characters.
- **Unicode support:** code-point indexing/spans (Python `str` semantics);
  generated Unicode 15.0.0 tables for `\d`/`\w`/`\s`, line breaks, and
  identifier ranges; simple lowercase folding plus CPython `_EXTRA_CASES`
  behavior; ASCII mode (`(?a)` / `ASCII`); bounds-checked table lookups.
  Tables are generated at development time from CPython 3.12.3 by
  `tools/gen_unicode_tables.py` (Unicode License V3 data attribution recorded
  in `THIRD_PARTY_NOTICES.md`).
- **Engine:** explicit tokenizer, recursive-descent parser over a flat AST
  arena with integer links, bytecode compiler with validated jump/table/slot/
  group indices, and an iterative bounded backtracking VM with explicit
  execution stack, capture undo log, shared execution budget, and
  `VMScratch` buffer reuse. Ownership is explicit: `Pattern` owns its compiled
  program and metadata; `Match` owns spans and captured text; no borrowed input
  view escapes an operation.
- **Resource limits and safety:** pattern-codepoint, group, nesting-depth,
  quantifier, lookbehind-width, match-step, and tracked output/working-memory
  guards; checked integer/output arithmetic; deterministic Mojo `Error`
  categories `pattern:`, `parse:`, `compile:`, `match:`, `limit:`,
  `replacement:`, `value:`, and `size:`; no unsafe pointers, Python runtime,
  CPython FFI, global mutable state, or third-party regex implementation.
- **Testing infrastructure:** 44 native Mojo tests across seven executables,
  16 Python pytest tests, a private binary-framed development CLI, a 1,306-case
  golden corpus generated from CPython 3.12.3, differential/Unicode/
  randomized/metamorphic/adversarial suites, Unicode table integrity checks,
  and a reproducible performance benchmark harness under `benchmarks/`.
- **Documentation:** release-ready README, Phase 1–5 design/review/performance
  reports (preserved), Phase 6 release artifacts, compatibility and security
  records, this changelog, release notes, release checklist, and GitHub
  Release draft.

### Compatibility

- **Reference oracle:** exact CPython 3.12.3 `re`/`_sre` at
  `/usr/bin/python3.12` (PSF-2.0), used only for tests and behavioral/
  differential comparison, never as a runtime dependency. No CPython source is
  vendored or copied.
- **Validated claim:** validated compatibility with the tested CPython 3.12.3
  behavior within the explicitly documented v0.1.0 scope. This is **not** full
  Python standard-library `re` compatibility.
- **Differential evidence:** 1,306 golden cases (drift check clean), 392 live
  differential operations, 19,232 Unicode matrix operations, 4,134 randomized
  operations across 3 fixed seeds, 730 metamorphic checks (1,131 CLI
  operations), and 57 adversarial/resource-limit cases, all passing within the
  approved scope. Phase 4 fixed `Match.group_named("")` and hardened malformed
  program/pattern-limit guards; no remaining in-scope mismatch is documented.
- **Intentional API adaptations:** top-level `match_prefix` because Mojo
  rejects `def match` (with `Pattern.match` preserving the method name);
  `endpos = -1` sentinel; uniform `findall` `List[List[String]]` (unmatched
  groups become `""`); eager `finditer` `List[Match]`; `split` returning
  `List[Optional[String]]`; `Match.lastindex` as `Int` (`-1` when none);
  `Match.group_named` instead of string-key indexing; owned `Match` results
  without `.string`, `.re`, or `__getitem__`; deterministic Mojo error
  categories instead of Python exception classes/exact messages; no global
  compile cache/`purge`.
- **Deferred/excluded in v0.1.0 (rejected deterministically):** `\N{name}`
  Unicode named escapes, atomic groups `(?>...)`, possessive quantifiers,
  conditional groups `(?(id)...)`, `LOCALE`/`TEMPLATE`/`DEBUG` modes, bytes
  patterns, `Scanner`, `purge`, `template`, a `RegexFlag` type, global compile
  cache, callable replacement functions, `Pattern.scanner`, multi-argument
  `group`, and full CPython `re` compatibility.

### Performance

Measured against CPython 3.12.3 `re` over 185 deterministic timing workloads
(12 categories, 100–1,000,000 code-point inputs) and 11 fresh-process memory
cases; details in [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md) and
[`docs/PHASE_5_REPORT.md`](docs/PHASE_5_REPORT.md):

- **Correctness gate:** all 185 timing workloads matched CPython 3.12.3
  byte-for-byte before timing (14,079,561-byte validation stream, SHA-256
  `b40fd1c8580cc68d586885906926ad6dcbb1d8c210129bb1b860f4646f215d80`). Memory
  guard checksums matched across implementations and fresh-process repeats.
- **Compilation:** Mojo faster on **31/34** compile workloads, **6.21×–20.11×**
  (for example 131,072 code points: 13.522 ms vs 84.026 ms; 512 groups:
  101.68 us vs 2.045 ms).
- **Overall execution:** **37** workloads favor Mojo, **148** favor CPython,
  **0** similar. `escape` is 8.2×–10.5× faster in Mojo and long `(a+)\1`
  backreference scaling reaches 108.7× at 100k input, while eager decoding,
  VM dispatch, capture/result materialization, and many Unicode/replacement/
  splitting workloads favor CPython's C engine.
- **Optimization:** reusable VM scratch buffers (no semantic change) reduced
  the 3-run Mojo benchmark campaign wall time from 20.13–20.62 s to
  12.28–12.79 s; 74 workloads improved >1.05×, 44 regressed <0.95× (worst
  0.80× on a bounded ambiguous-alternation backtracking case), 67 similar.
- **Memory:** 1M single match adds ~18.9 MB incremental RSS for Mojo
  (codepoint/byte-offset decode); eager `finditer` 1M adds ~107.5 MB because it
  returns an owned list of `Match` values. `MAX_OUTPUT_BYTES` is a logical
  guard, not an RSS ceiling.
- Performance is single-host and workload-scoped; **no universal speedup is
  claimed**, and slower workloads are recorded explicitly.

### Testing

- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py`:
  44 native Mojo tests pass, Phase 3 suites pass (golden 1,306/1,306,
  differential 392/392, Unicode matrix 19,232/19,232, randomized 4,134/4,134,
  metamorphic 730/730, adversarial 57/57, Unicode tables OK), 16 pytest tests
  pass, final line `re: all tests passed`.
- Golden drift check:
  `/usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py
  --check` → `1306 cases across 9 files`, drift check clean.
- Root integration: `scripts/run_library_tests.py re` (with the pinned Mojo on
  `PATH`) and the root `test-re` Pixi task wiring; root custom runner and
  library runner include Regex native tests, golden drift check, and pytest
  path.
- Static checks: Ruff check/format clean, Python byte-compilation clean, TOML
  parsing clean, Markdown local-link validation clean, `git diff --check`
  clean.
- Toolchain: Mojo 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` with
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; exact CPython 3.12.3 at
  `/usr/bin/python3.12`; Python 3.13.14 at `.venv/bin/python` for orchestration
  only; Ruff 0.17.4.
- Pixi CLI is unavailable in this environment (`pixi: not found`); no
  `pixi.lock`, solve, install, or Pixi task validation is claimed.

### Known limitations

- This is a bounded backtracking VM, not a linear-time engine; the step budget
  is a deterministic mitigation, not ReDoS immunity, and can still consume up
  to 100,000,000 steps of CPU time. The budget is not publicly configurable in
  v0.1.0.
- `MAX_OUTPUT_BYTES` guards tracked logical working/output bytes only; it does
  not cap total process RSS, compiled-pattern memory, caller input size, or
  eager `findall`/`finditer`/`split`/`Match` result memory. Nested-group capture
  copies can amplify owned result memory.
- Unicode support follows CPython's simple lowercase/`_EXTRA_CASES` model, not
  full multi-character `casefold()`; `\N{name}` and locale-aware behavior are
  deferred.
- Eager full-input decoding, per-instruction VM dispatch, owned `Match`
  materialization, eager `finditer`, and range-table lookups remain measured
  bottlenecks; several scaling/Unicode/replacement workloads are slower than
  CPython on the recorded host.
- No SIMD, NFA/DFA, or alternative engine architecture is implemented in
  v0.1.0; optimization and profiling work belongs to a future release.
- Performance results are single-host, workload-scoped measurements; small
  compile workloads have high timer noise, and memory is process-level peak
  RSS, not internal allocation accounting.
- Pixi CLI is unavailable in this environment; no Pixi validation or lockfile
  is claimed. No standalone packaged artifact (wheel/Conda/`.mojopkg`) exists;
  v0.1.0 is a source release inside the PyroMojo monorepo.
- No standalone packaged distribution artifact (wheel/Conda/`.mojopkg`) exists;
  v0.1.0 is a source release inside the PyroMojo monorepo, published as source
  tag `re-v0.1.0` plus GitHub Release on 2026-12-28
  (<https://github.com/adarshsoloman/pyromojo/releases/tag/re-v0.1.0>).
