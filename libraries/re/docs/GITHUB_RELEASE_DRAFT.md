# PyroMojo Regex v0.1.0

**Status:** Prepared release candidate — publication awaiting explicit approval.
This description is ready for the GitHub Release but the release has **not**
been created. Expected tag: `re-v0.1.0` · Expected title:
`PyroMojo Regex v0.1.0` · Release type: initial stable release · Repository:
<https://github.com/adarshsoloman/pyromojo> · Source-only release (no assets
uploaded).

## Overview

PyroMojo Regex is an independent native Mojo implementation of the approved
v0.1.0 subset of CPython 3.12.3's `re` standard-library module. It provides
searching, matching, full-match, find-all/find-iter, splitting, replacement,
escaping, groups and named groups, backreferences, lookahead/fixed-width
lookbehind, inline flags, Unicode classes/case handling, and replacement
templates. The implementation lives under `libraries/re/mojo/mojo_re/` and
does not invoke Python at runtime, use CPython FFI, copy CPython/third-party
regex code, or depend on another library.

This is a source release inside the PyroMojo monorepo; no standalone package
artifact (wheel/Conda/`.mojopkg`) is published for v0.1.0. Compatibility is
deliberately scoped to the approved API and documented limitations; this is
**not** full CPython `re` compatibility.

## Key features

- Native Mojo tokenizer, recursive-descent parser over a flat AST arena,
  bytecode compiler, and iterative bounded backtracking VM with explicit
  execution stack and capture undo log.
- `Pattern` and `Match` own their metadata, spans, and copied captured text;
  no borrowed input views escape an operation.
- Unicode 15.0.0 tables generated from CPython 3.12.3 for `\d`, `\w`, `\s`,
  line breaks, identifier checks, and simple case folding including CPython
  `_EXTRA_CASES` behavior; ASCII mode supported.
- Checked integer/output arithmetic, validated bytecode/table/slot indices,
  deterministic Mojo error categories, and bounded execution with
  `MAX_MATCH_STEPS = 100,000,000`.
- No unsafe pointers, Python runtime, CPython FFI, global mutable state, or
  third-party regex dependency.

## Public API

Package: `mojo_re` (`libraries/re/mojo/mojo_re/`). Exports from `__init__.mojo`:

- **Flag constants:** `NOFLAG`, `TEMPLATE`, `IGNORECASE`, `LOCALE`,
  `MULTILINE`, `DOTALL`, `UNICODE`, `VERBOSE`, `DEBUG`, `ASCII`; aliases `T`,
  `I`, `L`, `M`, `S`, `U`, `X`, `A`.
- **Limit constants:** `MAX_PATTERN_CODEPOINTS = 1048576`,
  `MAX_GROUPS = 65535`, `MAX_NESTING_DEPTH = 256`,
  `MAX_MATCH_STEPS = 100000000`, `MAX_OUTPUT_BYTES = 1073741824`.
- **Types:** `Pattern`, `Match`.
- **Functions:** `compile`, `search`, `match_prefix`, `fullmatch`, `findall`,
  `finditer`, `split`, `sub`, `subn`, `escape`.

`Pattern` exposes `pattern`, `flags`, `groups`, `groupindex` and methods
`search`, `match`, `fullmatch`, `findall`, `finditer`, `split`, `sub`, `subn`.
`Match` exposes `group`, `group_named`, `groups`, `groupdict`, `start`, `end`,
`span`, `regs`, `expand`, `lastindex`, `lastgroup`, `pos`, `endpos`.

## Supported syntax

Literals and escapes (`\a\b\f\n\r\t\v\\`, `\xHH`, `\uHHHH`, `\UHHHHHHHH`,
octal, escaped punctuation/non-ASCII); character classes with ranges/negation;
`\d \D \s \S \w \W`; `.`; anchors `^ $ \A \Z`; word boundaries `\b \B`;
alternation; capturing/non-capturing/named groups (`(?P<name>...)`,
`(?P=name)`); numeric and named backreferences; greedy/lazy quantifiers
(`* + ? {m} {m,n} {m,} {,m} {,}`); positive/negative lookahead; fixed-width
lookbehind; global/scoped inline flags (`i m s x a u`, `-` scoping); verbose
mode; `(?#...)` comments. Replacement templates support `\1`, `\g<name>`,
`\g<number>`, `\g<0>`, standard escapes, and preserved unknown escapes.

## Compatibility limitations

- **Oracle:** exact CPython 3.12.3 `re`/`_sre` at `/usr/bin/python3.12`
  (PSF-2.0; behavioral reference only, never a runtime dependency).
- **Validated claim:** validated compatibility with the tested CPython 3.12.3
  behavior within the explicitly documented v0.1.0 scope.
- **Intentional API adaptations:** top-level `match_prefix` (Mojo rejects
  top-level `match`; `Pattern.match` keeps that method name); `endpos = -1`
  sentinel; uniform `findall` `List[List[String]]` (`""` for unmatched
  groups); eager `finditer` `List[Match]`; `split` returning
  `List[Optional[String]]`; `Match.lastindex` as `Int` (`-1` when none);
  `Match.group_named` instead of string-key indexing; owned `Match` results
  without `.string`, `.re`, or `__getitem__`; deterministic Mojo error
  categories instead of Python exception classes/exact messages; no global
  compile cache/`purge`.
- **Deferred/excluded in v0.1.0 (deterministically rejected):** `\N{name}`,
  atomic groups `(?>...)`, possessive quantifiers, conditional groups
  `(?(id)...)`, `LOCALE`/`TEMPLATE`/`DEBUG` modes, bytes patterns, `Scanner`,
  `purge`, `template`, `RegexFlag` type, global compile cache, callable
  replacements, `Pattern.scanner`, multi-argument `group`, and full CPython
  `re` compatibility.
- Unicode uses CPython's simple lowercase/`_EXTRA_CASES` model, not full
  multi-character `casefold()`; locale behavior is deferred.

### Deferred features and known differences

Deferred syntax fails deterministically rather than being interpreted as
literals. Error categories are Mojo `Error` strings (`pattern:`, `parse:`,
`compile:`, `match:`, `limit:`, `replacement:`, `value:`, `size:`), not Python
exceptions. The engine is a bounded backtracking VM; it is not ReDoS-immune,
and the 1 GiB `MAX_OUTPUT_BYTES` guard bounds tracked logical working/output
bytes rather than total process RSS or eager result memory.

## Security limits

| Limit | Value |
|---|---:|
| `MAX_PATTERN_CODEPOINTS` | 1,048,576 |
| `MAX_GROUPS` | 65,535 |
| `MAX_NESTING_DEPTH` | 256 |
| `MAX_MATCH_STEPS` | 100,000,000 per operation (shared across searches/assertions) |
| `MAX_OUTPUT_BYTES` | 1 GiB tracked logical bytes |

Repeat bounds must be `< 4,294,967,295`; lookbehind must be fixed-width and
`<= 100,000,000`. Budget exhaustion raises `limit: match step budget exceeded`
and never silently returns no-match. Callers processing untrusted input
should bound input size, retained results, and wall-clock execution externally.

## Performance summary

185 deterministic workloads (12 categories, 100–1,000,000 code-point inputs)
and 11 fresh-process memory cases against CPython 3.12.3, with byte-for-byte
exact validation of all 185 timing workloads before timing (14,079,561-byte
validation stream):

- **Compilation:** Mojo faster on 31/34 workloads, 6.21×–20.11× (e.g. 131,072
  code points: 13.522 ms vs 84.026 ms; 512 groups: 101.68 us vs 2.045 ms).
- **Overall execution:** 37 workloads favor Mojo, 148 favor CPython, 0 similar.
- **Mojo wins:** `escape` 8.2×–10.5×; long `(a+)\1` backreference scaling up to
  108.7× at 100k input.
- **Optimization:** VM scratch-buffer reuse (no semantic change) reduced the
  3-run Mojo campaign wall time from 20.13–20.62 s to 12.28–12.79 s (74
  workloads >1.05× faster, 44 <0.95× slower, worst 0.80× on a bounded
  ambiguous-alternation case).
- **Bottlenecks and memory:** eager full-input decoding, VM dispatch, owned
  `Match` materialization, eager `finditer`, and Unicode table lookup dominate
  slower workloads; a 1M single match adds ~18.9 MB incremental RSS and eager
  `finditer` 1M adds ~107.5 MB.
- Results are single-host and workload-scoped; many workloads are slower than
  CPython, and **no universal speedup is claimed**. Full results, methodology,
  regressions, and caveats:
  [`docs/PERFORMANCE.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/docs/PERFORMANCE.md)
  and [`docs/PHASE_5_REPORT.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/docs/PHASE_5_REPORT.md).

## Testing summary

- Native Mojo tests: **44/44** across seven executables.
- Python pytest: **16/16**.
- Golden corpus: **1,306/1,306**, drift check clean against exact CPython
  3.12.3.
- Live differential API validation: **392/392**.
- Unicode matrix differential: **19,232/19,232** (2,709 boundary code points;
  all 1,433 lower pairs and 56 extra pairs).
- Randomized differential: **4,134/4,134** across 3 fixed seeds.
- Metamorphic properties: **730/730** checks (1,131 CLI operations).
- Adversarial / resource limits: **57/57** cases.
- Unicode table integrity: deterministic, byte-for-byte match (10 tables,
  71,306 bytes).

Run the full local validator from the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py
```

## Usage

From the repository root with the pinned Mojo 1.2.0 compiler:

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

No standalone package artifact exists for v0.1.0; this is a source release in
the monorepo. `libraries/re/pixi.toml` and root `pixi.toml` (`test-re`) provide
Pixi task wiring, but the Pixi CLI was unavailable in the preparation
environment, so Pixi execution and lockfiles are not validated or committed.

## Toolchain

Mojo 1.2.0 (`2016d0cd`) at `.pixi/envs/default/bin/mojo` with
`MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; exact CPython 3.12.3 at
`/usr/bin/python3.12` for oracle/golden/benchmark reference; Python 3.13.14 at
`.venv/bin/python` for test orchestration only; Ruff 0.17.4. The system `mojo`
executable is never used.

## License and attribution

- **Implementation:** Apache-2.0 (root `LICENSE`).
- **Behavioral reference:** CPython 3.12.3 standard-library `re`/`_sre`
  (PSF-2.0); used only for tests and behavioral/differential comparison, not a
  runtime dependency; no CPython source vendored or copied.
- **Generated Unicode tables:** Unicode 15.0.0 data generated at development
  time from CPython 3.12.3; Unicode data under the Unicode License V3
  (<https://www.unicode.org/license.txt>).
- **Independent implementation:** no third-party Mojo/regex implementation is
  copied, imported, or used as a dependency.
- **Notices:** `THIRD_PARTY_NOTICES.md` includes the reference and Unicode
  License attribution.

## Links

- Repository: <https://github.com/adarshsoloman/pyromojo>
- Source directory: `libraries/re/`
- Documentation: [`libraries/re/README.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/README.md)
- Changelog: [`libraries/re/CHANGELOG.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/CHANGELOG.md)
- Release notes: [`libraries/re/docs/RELEASE_NOTES_v0.1.0.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/docs/RELEASE_NOTES_v0.1.0.md)
- Compatibility report: [`libraries/re/docs/PHASE_3_COMPATIBILITY_REPORT.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/docs/PHASE_3_COMPATIBILITY_REPORT.md)
- Security and limits: [`libraries/re/docs/SECURITY.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/docs/SECURITY.md)
- Performance: [`libraries/re/docs/PERFORMANCE.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/docs/PERFORMANCE.md)
- Benchmark tables: [`libraries/re/benchmarks/results/optimized_tables.md`](https://github.com/adarshsoloman/pyromojo/blob/main/libraries/re/benchmarks/results/optimized_tables.md)

*Prepared 2026-12-28 as a release candidate; source tag `re-v0.1.0` and GitHub
Release publication are pending explicit approval and have not been created.*
