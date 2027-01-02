# Phase 1 reconnaissance probes — `ipaddress`

Artifacts in this directory are **deterministic, reproducible, and generated
only with the pinned toolchain**:

- CPython oracle: `/usr/bin/python3.12` → **3.12.3**
- Mojo compiler: `.pixi/envs/default/bin/mojo` → **Mojo 1.2.0 (2016d0cd)**

No production `mojo_ipaddress` code is exercised here.

## CPython 3.12.3 artifacts

| File | Produced by | Contents |
|---|---|---|
| `cpython_api.json` | `scripts/probe_cpython.py` | module inventory, signatures, class bases/MRO, public attributes, classification tables |
| `ipv4_results.json` | `scripts/probe_edge_cases.py` | 92 IPv4 cases: parsing, non-string inputs, classification, representation, network boundaries |
| `ipv6_results.json` | `scripts/probe_edge_cases.py` | 91 IPv6 cases: parsing (incl. scope, embedded IPv4), compression/explosion, classification, scope semantics, boundaries |
| `network_results.json` | `scripts/probe_edge_cases.py` | 68 network cases: construction/strict/masks, fields, hosts, subnets (large enumerations sampled as count + first/last four), supernet, exclusion, relations, containment, comparison |
| `interface_results.json` | `scripts/probe_edge_cases.py` | 22 interface cases: construction, fields, comparison |
| `utility_results.json` | `scripts/probe_edge_cases.py` | 38 utility cases: summarize, collapse, mixed keys, packed conversions |
| `errors.json` | `scripts/probe_edge_cases.py` | 53 error cases across 15 categories with CPython exception type and message |

Each JSON file records the oracle (`implementation`, `version`, `executable`,
`module_file`) in its header. Regenerate or verify drift with `--check`:

```bash
/usr/bin/python3.12 libraries/ipaddress/scripts/probe_cpython.py --check
/usr/bin/python3.12 libraries/ipaddress/scripts/probe_edge_cases.py --check
```

## Mojo 1.2.0 artifacts

| File | Produced by | Contents |
|---|---|---|
| `results/mojo_probe_results.json` | `scripts/inspect_mojo_capabilities.py` | build/run results and output lines for 10 isolated Mojo probes |

Probe sources live in `probes/*.mojo`:

| Probe | Purpose |
|---|---|
| `probe_int_widths.mojo` | `UInt8`–`UInt256` widths, masks, guarded shifts, conversions |
| `probe_storage_types.mojo` | `StaticTuple` storage/copy, `List` ordering (no `List.sort`), struct copy semantics |
| `probe_struct_api.mojo` | plain `Error("prefix: ...")`, overloads, defaults, string building |
| `probe_string_parse_format.mojo` | string byte access, slicing, `Int(String)`, `String(UInt128)`, `find` |
| `probe_packing.mojo` | big-endian packed conversion and dotted-quad/hex parse+format feasibility |
| `probe_type_overloads.mojo` | constructor overloads by argument type, `raises`, absence of `@property` |
| `probe_string_methods.mojo` | `lower/upper/startswith/endswith/find/count/strip/split` |
| `probe_writable_optional.mojo` | `Writable` custom formatting, `Optional[String]`, `Variant.isa` |
| `probe_hashable_ordering.mojo` | `Comparable` operators, `Hashable` with `Set`/`Dict`, `ImplicitlyCopyable` |
| `probe_iteration_contains.mojo` | `__iter__`/`__next__`/`StopIteration` and `__contains__` |

```bash
.venv/bin/python libraries/ipaddress/scripts/inspect_mojo_capabilities.py --check
```

The Mojo probes build into a temporary directory and are not committed as
binaries. `probe_int_widths` records a guarded `shr128` helper because
unguarded `UInt128` shifts by ≥ 128 bits were observed to be unstable across
runs; see `docs/SECURITY_ANALYSIS.md` §2.2.
