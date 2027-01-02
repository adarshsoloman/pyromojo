# Phase 3 report — PyroMojo `ipaddress` v0.1.0

CPython 3.12.3 differential testing and compatibility validation for the
native Mojo `ipaddress` implementation (`mojo_ipaddress`).

## 1. Environment

- Repository: `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo`
- Branch / HEAD before Phase 3 changes: `main` / `921e436`
  (`feat(ipaddress): implement native Mojo ipaddress library (Phase 2)`)
- OS: Linux 7.0.0-28-generic #28~24.04.1-Ubuntu SMP PREEMPT_DYNAMIC, x86_64
- CPU: AMD Ryzen 7 6800H with Radeon Graphics (16 logical CPUs)
- Memory: 14 GiB RAM
- Mojo (pinned): `.pixi/envs/default/bin/mojo` → `Mojo 1.2.0 (2016d0cd)`
- `MODULAR_HOME`: `.pixi/envs/default/share/max`
- CPython oracle: `/usr/bin/python3.12` → `3.12.3` (authoritative reference;
  `oracle_driver.py` refuses any other interpreter or version)
- Python driver: `.venv/bin/python` → `CPython 3.13.14` (harness only, never
  the behavioral oracle)
- Ruff: `.venv/bin/ruff` → `0.17.4`
- Pixi CLI: unavailable (`pixi` not found); no Pixi validation is claimed.
- The system `/usr/local/bin/mojo` (1.0.0) was never used.

## 2. Differential harness architecture

All Phase 3 additions and edits are inside `libraries/ipaddress/`. No
production Mojo source under `mojo/mojo_ipaddress/` was modified.

| File | Role |
|---|---|
| `tests/python/cli/ipaddress_cli.mojo` | Private framed test CLI (not public API), extended with opcodes 9–40 for the differential surface; opcodes 1–8 are unchanged and all smoke tests still pass |
| `tests/python/differential/protocol.py` | Request encoders for all differential opcodes and response frame parsing; `LINES_KINDS` marks list-returning operations |
| `tests/python/differential/oracle_driver.py` | CPython 3.12.3 oracle; reads a JSON document of cases on stdin, executes `ipaddress` operations, returns field/list/error results; supports `reference_args` (and optional `reference_kind`) for verifying documented scope deviations against CPython's own unscoped behavior |
| `tests/python/differential/normalize.py` | Normalizes Mojo field/line/error responses, compares results, maps CPython exception types to the documented error categories (`value`, `prefix`, `length`, `range`), and applies the documented deviation rules |
| `tests/python/differential/cases.py` | Deterministic case generator (curated lists + fixed-seed random generation + typed-deviation cases) |
| `tests/python/differential/run_differential.py` | Builds the CLI with the pinned compiler, runs the oracle and batched CLI requests, classifies every case, writes `results.json` |
| `tests/python/differential/results.json` | Machine-readable per-case results, summary, group counts, seeds, expected deviations, mismatches (empty), harness errors (empty) |
| `scripts/run_differential.py` | Thin entry point: `.venv/bin/python libraries/ipaddress/scripts/run_differential.py` |

Method:

- The CPython oracle executes all cases in one `/usr/bin/python3.12` process;
  the native CLI executes all supported cases in batches of 150 requests.
- Supported cases: 1,942; typed-deviation cases with no Mojo request: 8
  (mixed-family operations that cannot be expressed by the typed Mojo API).
- Field results and line lists are compared exactly. Error comparisons use the
  error category contract (`value:`, `prefix:`, `length:`, `range:`); message
  bodies are compared and reported separately because `API_SCOPE.md` §5 row 22
  documents that message wording is not a byte-for-byte contract.
- Expected deviations are only accepted when a specific rule verifies that the
  difference is fully explained by an approved deviation. For scoped addresses
  and scoped networks/interfaces, the oracle also evaluates an unscoped
  reference case and the Mojo result must match that reference.
- No behavior benchmarks, no release work, and no production code changes were
  performed.

## 3. Test groups and case counts

| Group | Cases | Pass | Expected deviations | Failures | Harness errors |
|---|---:|---:|---:|---:|---:|
| `ipv4_parse` | 109 | 109 | 0 | 0 | 0 |
| `ipv4_convert` | 87 | 87 | 0 | 0 | 0 |
| `ipv4_classification` | 91 | 91 | 0 | 0 | 0 |
| `ipv4_cmp` | 40 | 40 | 0 | 0 | 0 |
| `ipv6_parse` | 140 | 140 | 0 | 0 | 0 |
| `ipv6_convert` | 100 | 100 | 0 | 0 | 0 |
| `ipv6_classification` | 78 | 78 | 0 | 0 | 0 |
| `ipv6_cmp` | 38 | 36 | 2 | 0 | 0 |
| `ipv4_network` | 243 | 239 | 4 | 0 | 0 |
| `ipv4_network_classification` | 20 | 20 | 0 | 0 | 0 |
| `ipv6_network` | 226 | 223 | 3 | 0 | 0 |
| `ipv6_network_classification` | 22 | 22 | 0 | 0 | 0 |
| `ipv4_interface` | 64 | 56 | 8 | 0 | 0 |
| `ipv6_interface` | 62 | 58 | 4 | 0 | 0 |
| `scoped_address` | 73 | 48 | 25 | 0 | 0 |
| `scoped_interface` | 30 | 16 | 14 | 0 | 0 |
| `scoped_network` | 23 | 7 | 16 | 0 | 0 |
| `summarize` | 42 | 42 | 0 | 0 | 0 |
| `collapse` | 41 | 41 | 0 | 0 | 0 |
| `factories` | 64 | 61 | 3 | 0 | 0 |
| `tagged` | 39 | 37 | 2 | 0 | 0 |
| `exhaustive` | 256 | 256 | 0 | 0 | 0 |
| `errors` | 54 | 54 | 0 | 0 | 0 |
| `typed_deviations` | 8 | 0 | 8 | 0 | 0 |
| **Total** | **1,950** | **1,861** | **89** | **0** | **0** |

Coverage summary:

- **IPv4Address:** canonical parsing/formatting, `to_int()`, `packed()`,
  `to_string()`, `compressed()`, `exploded()`, reverse pointer, all 7
  classification predicates, equality/ordering/hash-consistency, boundaries
  (`0`, `1`, max), valid/invalid dotted-quad forms (leading zeros, empty/extra
  octets, whitespace, signs, hex, embedded `/prefix`), packed lengths
  `0..32` around the 4-byte boundary, deterministic random addresses, plus an
  exhaustive 256-case `192.0.0.0..255` classification sweep.
- **IPv6Address:** canonical/compressed/exploded formatting, integer/packed
  construction, reverse pointer, all 8 classification predicates,
  `ipv4_mapped()`/`sixtofour()`/`teredo()`, equality/ordering/hash-consistency,
  maximum `UInt128` and boundary addresses, zero-compression edge cases (equal
  runs, leading/trailing, single zero group, all zero), embedded IPv4,
  uppercase/lowercase, invalid groups/characters/part counts/multiple `::`/
  malformed scopes.
- **Scoped IPv6:** scope parsing/preservation, empty/duplicate/malformed scope
  errors, equality/hash differences, ordering across scope values, formatting
  methods that intentionally ignore scope (`exploded()`, `reverse_pointer()`,
  `packed()`, `to_int()`), embedded accessors on scoped addresses, scoped
  interfaces, and deterministic random scoped values.
- **Networks:** CIDR construction, strict/non-strict and host-bit rejection,
  prefix/netmask/hostmask parsing, fields, `hosts()`, `subnets()` (default and
  explicit `new_prefix`), `supernet()`, `address_exclude()`, `overlaps()`,
  `subnet_of()`, `supernet_of()`, containment, equality/ordering/hash,
  classification, IPv4 boundaries `/0,/1,/30,/31,/32` and IPv6 boundaries
  `/0,/1,/126,/127,/128`; IPv6 `/0` address count is compared as `2**128`.
  Huge ranges are sampled (first N cursor items) and never materialized.
- **Interfaces:** IPv4/IPv6 CIDR, bare addresses (`/32`, `/128`), netmask and
  hostmask text, `with_prefixlen()`/`with_netmask()`/`with_hostmask()`, `ip()`,
  `network()`, netmask/hostmask, prefixlen, integer/packed conversion,
  `compressed()`/`exploded()`, classification, equality/ordering/hash, scoped
  IPv6 interfaces.
- **Utilities/factories:** complete ordered `summarize_address_range()` and
  `collapse_addresses()` outputs (empty, duplicates, nested, sibling merging,
  unsorted, boundary ranges), packed conversions, `ip_address()`/
  `ip_network()`/`ip_interface()`, tagged `IPAddress`/`IPNetwork`/`IPInterface`
  ordering (compared with CPython `get_mixed_type_key`) and `as_ipv4()`/
  `as_ipv6()`.
- **Errors:** 275 error comparisons across invalid addresses, prefixes, masks,
  packed lengths, host bits, scopes, reversed ranges, exclusions, subnet and
  supernet requests, and factory inputs. All 275 error **categories** matched;
  113 message bodies were byte-equal between CPython and Mojo and 162 differed
  in wording only (documented deviation `API_SCOPE.md` §5 row 22).

## 4. Random seeds

All random case generation uses Python's `random.Random(seed)` with recorded
fixed seeds (also stored in `results.json` under `methodology.random_seeds`):

| Generator | Seed |
|---|---:|
| `ipv4_parse` | 41001 |
| `ipv4_int` | 41002 |
| `ipv4_classification` | 41003 |
| `ipv4_cmp` | 41004 |
| `ipv6_parse` | 42001 |
| `ipv6_convert` | 42002 |
| `ipv6_classification` | 42003 |
| `ipv6_cmp` | 42004 |
| `network_random` | 43001 |
| `interface_random` | 44001 |
| `utility_random` | 45001 |
| `scope_random` | 46001 |

## 5. Results

Command:

```bash
.venv/bin/python libraries/ipaddress/scripts/run_differential.py
```

Final summary (`tests/python/differential/results.json`):

```json
{
  "total_cases": 1950,
  "passed": 1861,
  "expected_deviations": 89,
  "failed": 0,
  "harness_errors": 0,
  "error_comparisons": {
    "total": 275,
    "categories_matched": 275,
    "message_bodies_equal": 113
  }
}
```

- Exact compatible results: **1,861** cases (including all 256 exhaustive
  `192.0.0.x` cases and all 54 dedicated error cases).
- Unexplained mismatches (`mismatches` in `results.json`): **0**.
- Harness/execution errors (`harness_errors` in `results.json`): **0**.

## 6. Expected deviations and references

All 89 expected deviations are individually recorded in `results.json` with the
input description, reason, and documentation reference.

| Deviation | Cases | Reference |
|---|---:|---|
| Scoped IPv6 `exploded()`/`reverse_pointer()` return the address form; CPython raises `AddressValueError` | 10 | [`API_SCOPE.md`](API_SCOPE.md) §5 row 5 |
| Scoped IPv6 ordering is a consistent total order; CPython `__lt__`/`__gt__` ignore scope | 20 | [`API_SCOPE.md`](API_SCOPE.md) §5 row 6 |
| Scoped `IPv6Interface` `ip()`/`with_prefixlen()`/`with_netmask()`/`with_hostmask()` retain scope; CPython drops it | 6 | [`API_SCOPE.md`](API_SCOPE.md) §5 row 20 |
| Network/interface `reverse_pointer()` ignores prefix and scope; CPython embeds the prefix in the first label | 19 | [`API_SCOPE.md`](API_SCOPE.md) §5 row 21 |
| Cross-family concrete ordering is a compile-time rejection instead of `TypeError` | 6 | [`API_SCOPE.md`](API_SCOPE.md) §5 row 7; [`ERROR_MODEL.md`](ERROR_MODEL.md) §4.6 |
| Mixed-family `collapse_addresses`/`summarize_address_range` are compile-time rejections instead of `TypeError` | 2 | [`ERROR_MODEL.md`](ERROR_MODEL.md) §4.6 |
| Scoped IPv6 network values (`IPv6Network` strings, `network_address()`, `with_*()`, `IPv6Interface.network()`) drop the `%scope`; CPython retains it only when the input address coincides with the network address | 20 | [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) §4 clarifications |
| `IPv4Interface.is_unspecified()` delegates to the address value (`0.0.0.0` → `True`); CPython returns `False` for every `IPv4Interface` because its equality with a plain `IPv4Address` is `False` | 6 | [`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md) §4 clarifications |

The last two rows are **new compatibility clarifications recorded during
Phase 3** (added to `COMPATIBILITY_MATRIX.md` §4 and the README). They are
CPython 3.12.3 quirks that were not documented in Phases 1–2; they were not
silently accepted:

- `IPv6Network` scope retention in CPython 3.12.3 is accidental: scope is kept
  in `network_address`/`str` only when the parsed address has no host bits, and
  dropped when masking reconstructs the network address. It also makes CPython
  network equality/hash inconsistent with its ordering for scoped inputs.
  PyroMojo's Phase 2 architecture already states that network values drop scope
  when they embed an address; this clarification records the exact boundary.
- `IPv4Interface.is_unspecified` in CPython 3.12.3 inherits `_BaseV4`'s
  equality-based test against an `IPv4Address`, but `IPv4Interface.__eq__`
  against a plain address returns `False`, so CPython always reports `False`.
  PyroMojo delegates to the address value, which is deterministic and
  semantically consistent with the rest of the classification surface.

Per the Phase 3 rules these were classified as documented expected deviations
(with documentation added) rather than changing production behavior to
reproduce a CPython quirk. No production source was modified.

## 7. Genuine failures, harness errors, and production fixes

- Final genuine failures: **0**.
- Final harness errors: **0**.
- Production fixes made in Phase 3: **none** (production package source under
  `mojo/mojo_ipaddress/` is byte-for-byte unchanged from Phase 2).
- Development bring-up issues found and fixed before the final run (test
  infrastructure only):
  1. The new `interface_flags_of` helper initially computed flags from
     `interface.ip()` (address predicates), masking interface-specific
     `is_loopback()`/`is_unspecified()` semantics. It now calls the interface's
     own predicate methods; this fixed the initial failures for
     `IPv4Interface('0.0.0.0/0')`, `IPv6Interface('::/0')` and
     `IPv6Interface('::/127')`.
  2. `oracle_driver.py` used `case.get("reference_kind", case["kind"])`, which
     kept an explicit JSON `null` and executed `UnknownKind` for reference
     cases. Changed to `case.get("reference_kind") or case["kind"]`; reference
     shapes for scoped deviations then matched.
  3. After those fixes, the remaining initial mismatches were exactly the two
     CPython quirks documented in §6; they are covered by explicit deviation
     rules that verify the complete result (and, for scoped networks, compare
     against CPython evaluated on the scope-stripped inputs).

## 8. Validation results

All commands were run from the repository root with the pinned toolchain.

| Check | Command | Result |
|---|---|---|
| Native Mojo tests | `.venv/bin/python libraries/ipaddress/tests/run_tests.py` | 9 executables, 61 test functions, 61 passed; Python smoke 7 passed |
| Differential suite | `.venv/bin/python libraries/ipaddress/scripts/run_differential.py` | 1,950 cases: 1,861 pass, 89 expected deviations, 0 failures, 0 harness errors |
| Phase 1 CPython probe | `/usr/bin/python3.12 libraries/ipaddress/scripts/probe_cpython.py --check` | 8 stored results matched |
| Phase 1 edge-case probe | `/usr/bin/python3.12 libraries/ipaddress/scripts/probe_edge_cases.py --check` | matched stored results |
| Phase 1 Mojo capability probe | `.venv/bin/python libraries/ipaddress/scripts/inspect_mojo_capabilities.py --check` | matched stored result |
| Probe/JSON/TOML/Markdown validation | `.venv/bin/python libraries/ipaddress/scripts/validate_probe_results.py` | 9 JSON ok, 0 TOML, 65 Markdown local links ok |
| Ruff lint | `.venv/bin/ruff check libraries/ipaddress` | all checks passed |
| Ruff format | `.venv/bin/ruff format --check libraries/ipaddress` | all files formatted |
| Python byte-compilation | `.venv/bin/python -m compileall -q libraries/ipaddress` | passed |
| Diff whitespace | `git diff --check` | passed |

The existing 61 native Mojo tests and 7 Python smoke tests were re-run after
the CLI extension and still pass; Phase 1 probe JSON artifacts were not
regenerated or modified.

## 9. Git status

Phase 3 work was **not committed, tagged, pushed, or published**. Final
`git status --short` contains only `libraries/ipaddress/` entries:

```text
 M libraries/ipaddress/README.md
 M libraries/ipaddress/docs/COMPATIBILITY_MATRIX.md
 M libraries/ipaddress/tests/python/cli/ipaddress_cli.mojo
?? libraries/ipaddress/docs/PHASE_3_REPORT.md
?? libraries/ipaddress/scripts/run_differential.py
?? libraries/ipaddress/tests/python/differential/
```

No other library, root manifest, lockfile, or test orchestration file was
modified. Benchmarking (Phase 5), code review (Phase 4), and release
preparation/publication (Phase 6) were not performed.
