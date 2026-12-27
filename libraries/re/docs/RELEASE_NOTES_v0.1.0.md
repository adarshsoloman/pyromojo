# PyroMojo Regex v0.1.0

**Release status:** Prepared release candidate — publication awaiting explicit
approval. Expected source tag `re-v0.1.0` and GitHub Release
`PyroMojo Regex v0.1.0` have **not** been created yet.

## Overview

PyroMojo Regex is an independent native Mojo implementation of the approved
v0.1.0 subset of CPython 3.12.3's `re` standard-library module. It is a
self-contained regex engine with a tokenizer, flat AST parser, bytecode
compiler, and iterative bounded backtracking VM, written in native Mojo under
`libraries/re/mojo/mojo_re/`.

It does not invoke Python at runtime, use CPython FFI, copy CPython or
third-party regex implementation code, or depend on another library.
Compatibility claims are deliberately scoped to the documented v0.1.0 API and
limitations; this is **not** full CPython `re` compatibility.

## Key features

- Native Mojo implementation with explicit ownership: `Pattern` owns its
  compiled program and metadata; `Match` owns spans and copied captured text;
  no borrowed input view escapes an operation.
- Tokenizer, recursive-descent parser over a flat AST arena, bytecode compiler
  with validated indices, and an iterative backtracking VM with explicit
  execution stack, capture undo log, and shared step budget.
- Capturing, non-capturing, and named groups; backreferences; positive and
  negative lookahead; fixed-width lookbehind; greedy and lazy quantifiers;
  anchors and word boundaries; global/scoped inline flags; verbose mode.
- Unicode 15.0.0 character-class/case tables generated from CPython 3.12.3,
  code-point indexing/spans, ASCII mode, and CPython `_EXTRA_CASES` handling.
- Replacement templates (`\1`, `\g<name>`, `\g<number>`, `\g<0>`, standard
  escapes), `Match.expand`, `escape`, `split`, `sub`, and `subn`.
- Deterministic Mojo `Error` categories (`pattern:`, `parse:`, `compile:`,
  `match:`, `limit:`, `replacement:`, `value:`, `size:`), checked arithmetic,
  validated bytecode, and bounded resource limits.

## Supported public API

Exports from `mojo_re` (`libraries/re/mojo/mojo_re/__init__.mojo`):

- **Constants:** `NOFLAG`, `TEMPLATE`, `IGNORECASE`, `LOCALE`, `MULTILINE`,
  `DOTALL`, `UNICODE`, `VERBOSE`, `DEBUG`, `ASCII`; aliases `T`, `I`, `L`,
  `M`, `S`, `U`, `X`, `A`; limit constants `MAX_PATTERN_CODEPOINTS = 1048576`,
  `MAX_GROUPS = 65535`, `MAX_NESTING_DEPTH = 256`,
  `MAX_MATCH_STEPS = 100000000`, `MAX_OUTPUT_BYTES = 1073741824`.
- **Types:** `Pattern`, `Match`.
- **Functions:** `compile`, `search`, `match_prefix`, `fullmatch`, `findall`,
  `finditer`, `split`, `sub`, `subn`, `escape`.

`Pattern` exposes `pattern`, `flags`, `groups`, `groupindex`, and methods
`search`, `match`, `fullmatch`, `findall`, `finditer`, `split`, `sub`, `subn`.
`Match` exposes `group`, `group_named`, `groups`, `groupdict`, `start`, `end`,
`span`, `regs`, `expand`, and fields `lastindex`, `lastgroup`, `pos`, `endpos`.

## Compatibility limitations

- **Oracle:** exact CPython 3.12.3 `re`/`_sre` at `/usr/bin/python3.12`
  (PSF-2.0; behavioral reference only, never a runtime dependency).
- **Validated claim:** validated compatibility with the tested CPython 3.12.3
  behavior within the explicitly documented v0.1.0 scope.
- **Intentional API adaptations:** top-level `match_prefix` (Mojo rejects a
  top-level `match`; `Pattern.match` keeps that method name); `endpos = -1`
  sentinel; uniform `findall` `List[List[String]]` with `""` for unmatched
  groups; eager `finditer` `List[Match]`; `split` returning
  `List[Optional[String]]`; `Match.lastindex` as `Int` (`-1` when none);
  `Match.group_named` instead of string-key indexing; owned `Match` results
  without `.string`, `.re`, or `__getitem__`; deterministic Mojo error
  categories instead of Python exception classes/exact messages; no global
  compile cache/`purge`.
- **Deferred/excluded (rejected deterministically):** `\N{name}` escapes,
  atomic groups `(?>...)`, possessive quantifiers, conditional groups
  `(?(id)...)`, `LOCALE`/`TEMPLATE`/`DEBUG` flag modes, bytes patterns,
  `Scanner`, `purge`, `template`, a `RegexFlag` type, global compile cache,
  callable replacements, `Pattern.scanner`, multi-argument `group`, and full
  CPython `re` compatibility.
- Unicode uses CPython's simple lowercase plus `_EXTRA_CASES` model, not full
  multi-character `casefold()`; locale-aware behavior is deferred.

## Security limits

| Limit | Value | Enforcement |
|---|---:|---|
| `MAX_PATTERN_CODEPOINTS` | 1,048,576 | Pattern parsing/tokenizer; `limit:` |
| `MAX_GROUPS` | 65,535 | Parser; `limit:` |
| `MAX_NESTING_DEPTH` | 256 | Parser recursion; `limit:` |
| `MAX_MATCH_STEPS` | 100,000,000 | Shared per-operation VM budget; `limit:` |
| `MAX_OUTPUT_BYTES` | 1 GiB | Checked tracked working/output bytes; `size:` |

Repeat bounds are validated (`< 4,294,967,295`), and lookbehind must be
fixed-width and `<= 100,000,000`. The backtracking engine is **not
ReDoS-immune**; the step budget bounds execution and returns a deterministic
error rather than silently reporting no match. `MAX_OUTPUT_BYTES` bounds
tracked logical bytes, not total process RSS or retained eager result objects.
See [`SECURITY.md`](SECURITY.md) for full details and residual risks.

## Performance summary

Measured against CPython 3.12.3 `re` over 185 deterministic workloads (12
categories, 100–1,000,000 code-point inputs) and 11 fresh-process memory cases,
with exact-match validation of all 185 workloads before timing
(14,079,561-byte validation stream):

- **Compilation:** Mojo faster on 31/34 workloads, 6.21×–20.11×.
- **Overall execution:** 37 workloads favor Mojo, 148 favor CPython, 0 similar.
- **Notable Mojo wins:** `escape` 8.2×–10.5×; long `(a+)\1` backreference
  scaling up to 108.7× at 100k input.
- **Optimization:** VM scratch-buffer reuse reduced the 3-run Mojo campaign
  wall time from 20.13–20.62 s to 12.28–12.79 s (74 workloads >1.05× faster,
  44 <0.95× slower, worst 0.80×).
- **Bottlenecks:** eager input decoding, bytecode dispatch, owned `Match`
  materialization, eager `finditer`, and Unicode range-table lookup. A 1M
  single match adds ~18.9 MB RSS for Mojo; eager `finditer` 1M adds ~107.5 MB.
- Performance is single-host and workload-scoped; several workloads are slower
  than CPython, and no universal speedup is claimed.

Full results and caveats: [`PERFORMANCE.md`](PERFORMANCE.md) and
[`PHASE_5_REPORT.md`](PHASE_5_REPORT.md).

## Testing summary

Release-gate evidence from the prepared tree:

| Suite | Result |
|---|---:|
| Native Mojo tests (`tests/native/`, 7 executables) | 44/44 passed |
| Golden corpus (`tests/python/golden/`) | 1,306/1,306; drift check clean |
| Live differential API validation | 392/392 |
| Unicode matrix differential | 19,232/19,232 |
| Randomized differential (3 fixed seeds) | 4,134/4,134 |
| Metamorphic properties | 730/730 checks |
| Adversarial / resource limits | 57/57 |
| Python pytest (`tests/python`) | 16/16 |
| Unicode table integrity | deterministic, byte-for-byte match |

Run the full local validator from the repository root with the pinned
toolchain:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python libraries/re/tests/run_tests.py
```

## Usage

There is no standalone packaged artifact (wheel/Conda/`.mojopkg`) for v0.1.0;
this is a source release inside the PyroMojo monorepo. From the repository
root with the pinned Mojo 1.2.0 compiler:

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

Root integration: `libraries/re/pixi.toml` delegates `test` to
`python ../../scripts/run_library_tests.py re`, and root `pixi.toml` exposes
`test-re`. The Pixi CLI is unavailable in this environment, so no Pixi
solve/install/lock validation is claimed.

## Documentation

- [Library README](../README.md)
- [API scope](API_SCOPE.md)
- [Compatibility matrix](COMPATIBILITY_MATRIX.md)
- [Implementation](IMPLEMENTATION.md)
- [Errors](ERRORS.md)
- [Security and limits](SECURITY.md)
- [Performance](PERFORMANCE.md)
- [Phase 3 compatibility report](PHASE_3_COMPATIBILITY_REPORT.md)
- [Phase 4 code review](CODE_REVIEW.md)
- [Phase 5 report](PHASE_5_REPORT.md)
- [Phase 6 report](PHASE_6_REPORT.md)
- [Changelog](../CHANGELOG.md)

## License and attribution

- **PyroMojo implementation code:** Apache-2.0 (root [`LICENSE`](../../../LICENSE)).
- **Behavioral reference:** CPython 3.12.3 standard-library `re`/`_sre`
  (PSF-2.0); tests/behavioral comparison only, no CPython source vendored or
  copied.
- **Generated Unicode tables:** Unicode 15.0.0 data generated at development
  time from CPython 3.12.3; Unicode data under the Unicode License V3
  (<https://www.unicode.org/license.txt>).
- **Full notices:** root [`THIRD_PARTY_NOTICES.md`](../../../THIRD_PARTY_NOTICES.md).

*Release candidate prepared 2026-12-28; source tag `re-v0.1.0` and GitHub
Release are pending explicit publication approval and are not yet created.*
