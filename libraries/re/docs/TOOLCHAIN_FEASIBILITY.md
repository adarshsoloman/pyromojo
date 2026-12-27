# Toolchain feasibility — Mojo 1.2.0 live probes

Phase 1 reconnaissance record for the pinned PyroMojo `re` toolchain, verified
live on 2026-12-27. Detailed language/API findings are in
[`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md); this document focuses on the
environment, invocation, and probe artifacts. **No production code was
written in Phase 1.**

Evidence labels:

- **Verified live** — compiled/executed in this checkout on 2026-12-27 with
  the pinned toolchain and `/usr/bin/python3.12`.
- **Static source** — read from installed CPython 3.12.3 `Lib/re/*.py`.
- **External** — public GitHub metadata/READMEs checked on 2026-12-27.
- **Planned / unverified** — Phase 2 design items that require implementation
  confirmation.

## 1. Environment verification (verified live)

| Item | Verified value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main` at `d9544cbfeebb8b3593922757fcebcd38ef4b9981` (`docs(csv): record v0.1.0 release in TIMESTAMP.md`) |
| Working tree | Clean at start; `?? libraries/re/` is the Phase 1 work; no unrelated changes |
| OS / kernel / arch | Ubuntu 24.04.5 LTS; Linux `7.0.0-28-generic`; x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H, 16 logical CPUs; 14 GiB RAM (8.2 GiB available at probe), 4 GiB swap |
| Mojo binary | `.pixi/envs/default/bin/mojo` |
| Mojo version | **`Mojo 1.2.0 (2016d0cd)`** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` (directory exists) |
| System `mojo` | Not used (may be 1.0.0; never invoked) |
| CPython oracle | `/usr/bin/python3.12` → **Python 3.12.3** (`main, Dec 15 2026 18:28:39`, GCC 13.3.0) |
| Oracle `re` | `re.__version__` = 2.2.1; `_sre.MAGIC` = 20221023; `MAXREPEAT` = 4294967295; `MAXGROUPS` = 1073741823; `CODESIZE` = 4 |
| Driver Python | `.venv/bin/python` → Python 3.13.14 (never used as oracle) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi CLI | `pixi: not found`; no solve/install/lock validation claimed |

## 2. Mojo probe invocation

Probe sources live under [`../probes/mojo/`](../probes/mojo/) and are
reconnaissance artifacts, not production modules. Invocation used:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo run libraries/re/probes/mojo/<probe>.mojo
```

The `-I` flag is not required for these standalone probes (no package
imports); production Phase 2 tests will use the package include path
convention (`-I libraries/re/mojo`). Every probe file remaining in
`probes/mojo/` compiled and ran successfully under the pinned compiler after
correcting initial exploratory failures (recorded below).

### Deliberately failing / corrected probes (verified compiler diagnostics)

1. `len(s)` on `String` — compile error explaining UTF-8 length ambiguity;
   replaced with `byte_length()` / `len(s.codepoints())` / `len(s.graphemes())`.
2. Positional `s[i]`/`s[a:b]` — compile error requiring `s[byte=i]`,
   `s[codepoint=i]`, `s[byte=a:b]`, etc.
3. `Codepoint(UInt32(...))` — no matching constructor; safe `UInt8`/literal
   constructors exist; arbitrary integer construction uses
   `Codepoint(unsafe_unchecked_codepoint=...)` after validation (probe
   `probe_codepoint`) or UTF-8 byte construction.
4. Recursive `struct Node { var children: List[Node] }` — compile error:
   field has non-`Deinitable` type `List[Node]`; flat arena works.
5. `enum Kind:` / `union U:` at file scope — parser errors ("expressions must
   not appear at file scope"); not used.
6. `def match(...)` at top level — compile error `'match' cannot be used as a
   function name in this context`; method `def match(self, ...)` works.
7. `List[T]` implicit copy — compile error requiring `^` move or `.copy()`.
8. `Dict.items()` tuple unpacking — compiler error (entries are not unpackable
   into two values); `for k in d.keys(): d[k]` works.
9. `List.remove` — no such attribute; `pop(index)`/`insert` work.
10. `try_cast` — unknown declaration; explicit range validation + conversion
    used.
11. Non-boundary `s[byte=i]` — runtime assertion
    (`String span index, ... does not lie on a codepoint boundary`); corrected
    probe walks valid offsets.
12. `re.D` — `module 're' has no attribute 'D'` (CPython alias for `DEBUG` is
    not exposed; `re.DEBUG` is); probe uses `re.DEBUG` value in flags table
    only and does not compile with DEBUG to avoid disassembly side effects.

## 3. Verified Mojo language/API capabilities relevant to `re`

Summarized from [`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md) (all verified
live in probes):

- UTF-8 `String` with byte/codepoint iteration, `byte_length()`,
  `len(codepoints())`/`len(graphemes())`, `Byte`/`Codepoint` access, explicit
  labeled indexing/slicing, `StringSlice` → `String`, `String.append(Codepoint)`,
  and `String(from_utf8=Span(List[UInt8]))`.
- `List`/`Dict`/`Set`/`Tuple`/`Optional`, insertion-ordered `Dict`, `Span`
  construction from `List`, nested `List[List[String]]`, flat arenas, and
  explicit ownership (`^`/`.copy()`).
- Recursion (probe depth 5,000); `try/except e` error propagation; printable
  error messages.
- No stdlib regex module (`from std.regex import ...` fails module lookup).
- Codepoint classification only ASCII helpers (`is_ascii`, `is_ascii_digit`,
  `is_ascii_lower`, `is_ascii_upper`, `is_ascii_printable`); no Unicode
  category/case/identifier APIs on `String`/`Codepoint`. String `lower`/`upper`
  perform full Unicode casing and differ from regex simple lowercase context.
- Table sizes measured from CPython 3.12.3 for planning: 748/64/10/4 ranges
  (`\w`/`\d`/`\s`/linebreak), 1,433 simple-lowercase differences, 50 extras,
  667/775 XID ranges, 143,041 Unicode names. Tables will be generated and
  checked in during Phase 2 (dev-time generator; no runtime Python).

## 4. CPython oracle verification and probe suite

- `/usr/bin/python3.12 --version` output: `Python 3.12.3`.
- `/usr/bin/python3.12 -c 'import sys; print(sys.version_info[:3])'` is
  effectively asserted by `re` probe metadata (`oracle_version_short` =
  `3.12.3`); the probe script warns to stderr if run with a non-3.12.3
  interpreter.
- Probe script:
  [`../probes/cpython_behavior_probes.py`](../probes/cpython_behavior_probes.py)
  (stdlib-only, deterministic JSON). Recorded output:
  [`../probes/cpython_behavior_results.json`](../probes/cpython_behavior_results.json)
  (oracle Python 3.12.3, `re` 2.2.1; ~123 KB JSON).
- Driver Python `.venv/bin/python` is 3.13.14 and is used only for test
  orchestration/inspection, never as the CPython compatibility oracle.

## 5. Toolchain constraints and implications

| Constraint | Implication for Phase 2 |
|---|---|
| Mojo 1.2.0, no `len(String)`/positional indexing | Use explicit codepoint/byte helpers; no accidental byte/codepoint confusion |
| No recursive value structs | Flat AST/program arenas with integer indices |
| No top-level `match` function name | Top-level `match_prefix`; `Pattern.match` method; documented |
| No Unicode classification/case APIs | Generate compact tables from pinned CPython 3.12.3; verify table boundaries |
| Mojo `lower()` differs from regex simple lower | Use generated simple-lower + `_EXTRA_CASES` tables; differential tests |
| Explicit ownership/moves | Design `Pattern`/`Match`/`AST` constructors and returns carefully; compile probes early |
| Recursion exists but parser stack can be deep | Iterative VM; bounded parser nesting (`MAX_NESTING_DEPTH = 256`) |
| Pixi CLI unavailable | Create `libraries/re/pixi.toml` following convention in Phase 2; no lockfile claim/validation; use direct pinned mojo/pytest/ruff commands |
| No unsafe pointers needed | Decode input to owned lists; construct output Strings via UTF-8 bytes/validated codepoints; no FFI |

## 6. Probe artifacts and limitations

- `probes/mojo/` contains 15 standalone `.mojo` probes (see
  [`MOJO_FEASIBILITY.md`](MOJO_FEASIBILITY.md) for the table).
- `probes/cpython_behavior_probes.py` and
  `probes/cpython_behavior_results.json` are Phase 1 artifacts; the JSON is
  observed behavior, not a finalized Phase 3 golden corpus.
- No benchmark was run in Phase 5 style; no performance claim is made.
- No Pixi execution, no root integration, no production module compilation
  was performed in Phase 1.
- Probe results are specific to Mojo 1.2.0 (`2016d0cd`) and this Linux x86-64
  environment; they do not establish behavior on other Mojo versions or
  platforms. Phase 2 must re-confirm critical assumptions if they affect
  implementation.
