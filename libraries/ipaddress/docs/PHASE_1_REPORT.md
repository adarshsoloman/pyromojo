# Phase 1 report — PyroMojo `ipaddress` v0.1.0

**Task:** Phase 1 — Lightweight Reconnaissance & Design for a native Mojo port
of CPython 3.12.3's `ipaddress`. **Date:** 2027-01-02. **Status:**
reconnaissance and design complete; **no production `mojo_ipaddress` code
exists**.

## 1. Executive summary

Phase 1 investigated CPython 3.12.3's `ipaddress`
(`/usr/bin/python3.12`, `/usr/lib/python3.12/ipaddress.py`) as the behavioural
oracle. The full public API was inventoried (8 functions, 6 public classes, 2
constants, no `__all__`) and **364 deterministic behaviour cases** were
recorded across six machine-readable JSON files covering IPv4 parsing,
classification and boundaries; IPv6 parsing, formatting, scope semantics,
embedded IPv4 and classification; networks (strict mode, masks, hosts, subnets,
supernet, exclusion, relations, containment, comparison); interfaces;
utilities; and 53 error cases across 15 categories.

The pinned Mojo 1.2.0 (`2016d0cd`) toolchain was probed with **10 isolated
capability probes** (all build and run cleanly). Key findings: `UInt128` and
`UInt256` are fully usable (with a guarded-shift requirement); `StaticTuple`
storage, struct value semantics, `Copyable`/`Movable`/`Equatable`/`Comparable`/
`Hashable`/`Writable`, `Optional`, `Variant`, `Set`/`Dict`, `__iter__`/`__next__`
and `__contains__` all work; `@property`, `InlineArray`, and `List.sort` are
**not** available; user structs cannot subclass `Error` (plain
`Error("prefix: message")` is used, matching `mojo_hashlib`).

Recommendation: implement v0.1.0 **natively in Mojo** using `UInt32` for IPv4
and `UInt128` (+ `Optional[String]` scope) for IPv6, with separate IPv4/IPv6
address, network and interface structs plus family-tagged wrappers. Deferred
or excluded items (`get_mixed_type_key`, network `__iter__`/`__getitem__`,
`compare_networks`, Python `repr()`/exception-class/buffer-protocol
compatibility) are documented with rationale in
[`API_SCOPE.md`](API_SCOPE.md).

No production Mojo module, test suite, manifest, root integration, commit, or
publication was created. All new files are under `libraries/ipaddress/`.

## 2. Environment verification

Verified live on 2027-01-02:

| Component | Verified value |
|---|---|
| Repository | `/mnt/games/ADARSH/7_Programming Files/4. my_projects/1_pyromojo` |
| Branch / HEAD | `main` at `ff1d8d07cc357d83448053f61a35bf749ff90626` |
| Alignment | `origin/main` at same commit; clean working tree at entry |
| OS / kernel | Ubuntu 24.04.5 LTS; Linux `7.0.0-28-generic`; x86_64 |
| CPU / RAM | AMD Ryzen 7 6800H; 16 logical CPUs; ~14 GiB RAM |
| Mojo executable | `.pixi/envs/default/bin/mojo` |
| Mojo version | `Mojo 1.2.0 (2016d0cd)` |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| CPython oracle | `/usr/bin/python3.12` → **3.12.3** (`main, Dec 15 2026, 18:28:39`, GCC 13.3.0) |
| `ipaddress` module | `/usr/lib/python3.12/ipaddress.py` (2360 lines) |
| Driver Python | `.venv/bin/python` → Python 3.13.14 (orchestration only; never the oracle) |
| Ruff | `.venv/bin/ruff` → ruff 0.17.4 |
| Pixi CLI | unavailable (`pixi: not found`); no Pixi validation claimed |
| System `mojo` | not used; only the pinned executable was invoked |

## 3. Repository state at entry

- `git status --short` was empty; branch `main`, HEAD
  `ff1d8d07cc357d83448053f61a35bf749ff90626`, synchronized with `origin/main`.
- `libraries/ipaddress/` did not exist. Existing libraries (`hashlib`,
  `struct`, `binascii`, `base64`, `re`, `statistics`, etc.) were not modified.
- Only `libraries/ipaddress/` was created/modified in Phase 1.

## 4. Deliverables and probe infrastructure

```text
libraries/ipaddress/
├── README.md
├── docs/
│   ├── API_SCOPE.md
│   ├── ARCHITECTURE.md
│   ├── COMPATIBILITY_MATRIX.md
│   ├── ERROR_MODEL.md
│   ├── SECURITY_ANALYSIS.md
│   └── PHASE_1_REPORT.md
├── probes/
│   ├── README.md
│   ├── cpython_api.json
│   ├── ipv4_results.json          (92 cases)
│   ├── ipv6_results.json          (91 cases)
│   ├── network_results.json       (68 cases)
│   ├── interface_results.json     (22 cases)
│   ├── utility_results.json       (38 cases)
│   ├── errors.json                (53 cases, 15 categories)
│   ├── probe_int_widths.mojo
│   ├── probe_storage_types.mojo
│   ├── probe_struct_api.mojo
│   ├── probe_string_parse_format.mojo
│   ├── probe_packing.mojo
│   ├── probe_type_overloads.mojo
│   ├── probe_string_methods.mojo
│   ├── probe_writable_optional.mojo
│   ├── probe_hashable_ordering.mojo
│   ├── probe_iteration_contains.mojo
│   └── results/mojo_probe_results.json
├── scripts/
│   ├── probe_cpython.py
│   ├── probe_edge_cases.py
│   ├── inspect_mojo_capabilities.py
│   └── validate_probe_results.py
├── python_reference/results/      (empty scaffold; CPython JSON lives in probes/)
├── tests/mojo/                    (empty scaffold)
├── tests/python/                  (empty scaffold)
└── benchmarks/                    (empty scaffold)
```

All CPython probes refuse to run under any interpreter other than CPython
3.12.3. All probe outputs are deterministic and verified with `--check`.

## 5. CPython 3.12.3 public API inventory

- No `__all__`.
- Public names (19), of which `functools` is a leaked import and not API:
  `AddressValueError`, `IPV4LENGTH`, `IPV6LENGTH`, `IPv4Address`,
  `IPv4Interface`, `IPv4Network`, `IPv6Address`, `IPv6Interface`,
  `IPv6Network`, `NetmaskValueError`, `collapse_addresses`, `ip_address`,
  `ip_interface`, `ip_network`, `summarize_address_range`,
  `v4_int_to_packed`, `v6_int_to_packed`, `get_mixed_type_key`.
- Functions and signatures: see
  [`API_SCOPE.md`](API_SCOPE.md) §1 and `probes/cpython_api.json`.
- Classes: `IPv4Address`/`IPv6Address` take `(address)`;
  `IPv4Network`/`IPv6Network` take `(address, strict=True)`;
  `IPv4Interface`/`IPv6Interface` take `(address)`; `AddressValueError` and
  `NetmaskValueError` subclass `ValueError`.
- Public instance attributes per class are recorded in `cpython_api.json`
  (`public_properties`, `public_methods`).
- `IPV4LENGTH = 32`, `IPV6LENGTH = 128`.

## 6. IPv4 findings

- **Parsing is strict**: exactly four non-empty decimal octets; leading-zero
  octets rejected (`192.168.001.010` → `AddressValueError: Leading zeros are not
  permitted in '001' ...`); whitespace, signs, hex, scientific notation,
  out-of-range octets, empty octets, wrong octet counts, embedded `/`, and
  numeric strings such as `"16909060"` are all rejected.
- **Non-string inputs**: `int` (0..2^32-1), 4-byte `bytes`, and `bool` are
  accepted by CPython; out-of-range/negative ints and wrong-length bytes raise
  `AddressValueError`. PyroMojo will accept typed `UInt32` / `Span[UInt8]`
  only (documented typed deviation).
- **Classification (recorded sample)**: `0.0.0.0` private+unspecified;
  `10.0.0.1` private; `100.64.0.1` **neither** private nor global; `100.128.0.0`
  global; `127.0.0.1` private+loopback; `169.254.0.1` private+link-local;
  `192.0.0.1` private; `192.0.0.9`/`192.0.0.10` hit private-exception handling;
  `192.0.2.1` private; `192.88.99.1` global; `192.168.1.1` private; `198.18.0.1`
  private; `224.0.0.1` multicast+global; `240.0.0.1` private+reserved;
  `255.255.255.255` private+reserved.
- **Exact tables** (`_IPv4Constants`): 14 private networks, 2 exceptions,
  `_public_network = 100.64.0.0/10`, `_reserved_network = 240.0.0.0/4`,
  link-local `169.254.0.0/16`, loopback `127.0.0.0/8`, multicast
  `224.0.0.0/4`, unspecified `0.0.0.0/32`.
- **Packed/int/format**: `packed` is 4 bytes big-endian; `int()` gives the
  `UInt32` value; `compressed`/`exploded` equal the dotted string; `reverse_pointer`
  reverses octets into `in-addr.arpa`.
- **Boundaries `/0`–`/32`** recorded (netmask, hostmask, broadcast,
  `num_addresses`; hosts for `/30`, `/31`, `/32`). `/31` hosts yields both
  addresses; `/32` yields one.

## 7. IPv6 findings

- **Parsing** implements the parts-based algorithm: scope split at first `%`
  (non-empty, no second `%`), ≥ 3 colon-parts, optional embedded IPv4 last part
  expanded to two hextets, ≤ 9 parts, a single interior `::`, leading/trailing
  single-colon rejection, 8 groups without `::`, 1–4 hex digits per group,
  case-insensitive. Accepted/rejected set recorded in `ipv6_results.json`.
- **Scope IDs**: `fe80::1%eth0` and `fe80::1%2` accepted; `fe80::1%`,
  `fe80::1%%`, `fe80::1%eth0%1` rejected; spaces allowed inside scope
  (`fe80::1%eth 0` accepted).
- **Scope semantics (recorded)**: `fe80::1%eth0 != fe80::1`,
  `!= fe80::1%2`, hashes differ; `__lt__` ignores scope so
  `fe80::1%eth0 < fe80::1` is `False` while `>` is `True` (inconsistent order);
  `packed` and `int` ignore scope; `exploded` and `reverse_pointer` **raise**
  `AddressValueError: Only hex digits permitted in '1%eth0'` on scoped
  addresses in 3.12.3.
- **Formatting**: longest run of zero hextets compressed when length ≥ 2, first
  longest run wins, no compression for a single zero group (`1:0:1:0:1:0:1:0`
  unchanged; `1:0:0:1:0:0:0:1` → `1:0:0:1::1`; `::` for all-zero).
- **Classification (recorded)**: `::` private+reserved+unspecified; `::1`
  private+reserved+loopback; `fe80::1` private+link-local; `fc00::1` private;
  `fec0::1` site-local but **not** private and global; `ff02::1`
  multicast+global; `2001:db8::1` private; `2001:4860:4860::8888` global;
  `::ffff:192.0.2.1` private+reserved (mapped `192.0.2.1`);
  `2002:c000:0201::` private, 6to4 `192.0.2.1`; `64:ff9b::1` global+reserved;
  `64:ff9b:1::1` private+reserved; `2001:1::1`, `2001:3::1`, `2001:20::1`
  global; `2001::1` private, teredo `(0.0.0.0, 255.255.254)`.
- **Exact tables** (`_IPv6Constants`): 10 private networks, 6 exceptions,
  15 reserved networks, link-local `fe80::/10`, multicast `ff00::/8`,
  site-local `fec0::/10`.
- **`is_global = not is_private`** for IPv6; mapped addresses delegate
  `is_private` to the embedded IPv4 address; IPv6 network `is_private` checks
  both endpoints against the tables (no mapped delegation).

## 8. Network findings

- Construction accepts CIDR text, IPv4 dotted netmask/hostmask (contiguous
  only; all-zero/all-one treated as netmask), typed int/bytes/address objects
  in CPython; IPv6 accepts only prefix digits (mask strings rejected).
- `strict=True` rejects host bits (`192.168.1.10/24 has host bits set`);
  `strict=False` masks to `192.168.1.0/24`. Bare addresses default to `/32` or
  `/128`.
- Prefix string rules: digits only (no `+`, `-`, whitespace, empty); leading
  zeros accepted (`/024` → 24); `0..32`/`0..128`.
- Fields: `network_address`, `broadcast_address`, `netmask`, `hostmask`,
  `prefixlen`, `num_addresses`, `with_prefixlen`, `with_netmask`,
  `with_hostmask`, `compressed`, `exploded`, `reverse_pointer` —
  recorded for IPv4 `/0,/1,/8,/16,/24,/30,/31,/32` and IPv6
  `/0,/32,/48,/64,/96,/127,/128`.
- `hosts()` rules recorded (IPv4 excludes network+broadcast except `/31`,`/32`;
  IPv6 excludes only the subnet-router anycast except `/127`,`/128`).
- `subnets()`: default `prefixlen_diff=1`; `new_prefix == prefixlen` yields
  itself; `/32`/`/128` yields itself; errors for shorter prefix or too-long
  prefix.
- `supernet()`: `/0` returns itself; errors for longer `new_prefix` or negative.
- `address_exclude()`: order preserved (largest remaining block first);
  self-exclusion yields nothing; not-contained raises.
- `overlaps()`, `subnet_of()`, `supernet_of()`, `compare_networks()` recorded;
  CPython 3.12.3 network `__contains__` returns **`False`** when the operand is
  another network, and raises `AttributeError` for `str`/`int` operands.
- Network `reverse_pointer` in 3.12.3 embeds the prefix in the first label
  (`0/24.1.168.192.in-addr.arpa`), recorded as a CPython quirk.

## 9. Interface findings

- `IPv4Interface`/`IPv6Interface` combine address + prefix and derive
  `network`, `netmask`, `hostmask`, `ip`, `with_*`, `compressed`, `exploded`.
- Bare address → `/32` (`/128`); non-contiguous masks and out-of-range prefixes
  raise `NetmaskValueError`.
- Equality requires equal address **and** equal network; `IPv4Interface ==
  IPv4Address` is `False`; ordering compares network then address.
- Scoped `IPv6Interface("fe80::1%eth0/64")`: `str` and `compressed` include
  `%eth0`, `with_prefixlen` drops it, `network` is `fe80::/64`, `exploded`
  formats the unscoped address. Recorded in `interface_results.json`.

## 10. Utility findings

- `summarize_address_range`: single → `/32`, `192.168.1.0..255` → `/24`,
  `192.168.1.5..10` → four blocks, full IPv4 range → single `/0`, IPv6
  `2001:db8::..ff` → `/120`; reversed → `ValueError`; mixed family →
  `TypeError` on the second family attempt.
- `collapse_addresses`: sorts, deduplicates, merges adjacent/overlapping/nested;
  non-contiguous preserved; IPv6 works; mixed IPv4+IPv6 → `TypeError`;
  empty → empty.
- `v4_int_to_packed`/`v6_int_to_packed`: big-endian; out-of-range raises
  `ValueError`.
- `get_mixed_type_key`: returns `(version, address)` for addresses,
  `(version, network_address, netmask)` for networks, `(version, interface)` for
  interfaces; adds a family tag; mixed sort orders IPv4 before IPv6.
- `IPV4LENGTH = 32`, `IPV6LENGTH = 128`.

## 11. Error behaviour findings

53 cases across 15 categories recorded in
[`../probes/errors.json`](../probes/errors.json). Key mappings:

- `AddressValueError` for invalid IPv4/IPv6 text, packed length, integer range,
  scope errors, slash-in-address.
- `NetmaskValueError` for invalid prefix/mask/hostmask strings.
- `ValueError` for host-bits-set strict mode, reversed summarize ranges,
  not-contained exclusions, invalid `subnets`/`supernet` prefixes.
- `TypeError` for mixed-family ordering, `subnet_of`, `summarize`, `collapse`.
- `AttributeError` for `str`/`int` membership tests in CPython (compile-time
  rejected in Mojo).

Proposed Mojo taxonomy: `value:`, `prefix:`, `length:`, `family:`, `range:`
(plus reserved-but-unused `size:`), detailed in
[`ERROR_MODEL.md`](ERROR_MODEL.md).

## 12. Mojo 1.2.0 capability findings

All 10 probes built and ran (`build_exit = 0`, `run_exit = 0`, 80 output lines,
recorded in `../probes/results/mojo_probe_results.json`):

| Capability | Result |
|---|---|
| `UInt8`…`UInt128`, `UInt256` arithmetic/shifts/masks/conversions | works; `2**128` represented in `UInt256`; shifts ≥ width are **unstable** and must be guarded |
| `StaticTuple[T, N]` fixed storage and copy isolation | works |
| `InlineArray` | **not available** |
| `List.sort` | **not available** (manual insertion sort verified) |
| `@property` | **not available** (methods only) |
| `Copyable`/`Movable`/`Equatable`/`Comparable`/`Hashable` | works; `Comparable` supplies `<`, `<=`, `>`, `>=`, `!=` |
| `ImplicitlyCopyable` | works for trivial structs |
| `String` byte access/slicing/`lower`/`upper`/`startswith`/`endswith`/`find`/`count`/`strip`/`split`/ordering | works |
| `Int(String)` | works (decimal; raises `Error` with its own message) |
| `String(Int)`, `String(UInt128)`, `String(from_utf8=Span(List[UInt8]))` | works (`from_utf8` raises) |
| `Writable.write_to` + `String(custom)` | works |
| Type-overloaded `__init__` (`String`/`UInt32`/`Span`) | works |
| `Optional[T]` (`std.collections`), `Variant.is[T]()` (`std.utils`) | works |
| `__iter__`/`__next__` + `StopIteration` with `for` | works |
| `__contains__` with `in` | works |
| `Set`/`Dict` with `Hashable` structs | works |
| Struct subclassing `Error` | **not allowed**; use `Error("prefix: message")` |
| `Span[UInt8, _]` from `List[UInt8]` | works; `Span(StaticTuple)` is awkward |

Notable hazard: unguarded `u128 >> UInt128(128)` returned different non-zero
values in successive runs. The architecture mandates a guarded `shr128` helper
and prefix-mask construction that never shifts by `0` or `>= width`.

## 13. IPv6 representation decision

Options evaluated: **A** `UInt128`; **B** two `UInt64` words; **C** fixed
16-byte `StaticTuple`.

**Chosen: A — `UInt128` plus `Optional[String]` scope**, with `UInt256` for
IPv6 address counts. Rationale: native shifts/masks/comparisons/conversions;
single-value equality/ordering; group parsing/formatting by shifts; `UInt256`
covers `2**128` at `/0`. Option B duplicates logic that `UInt128` provides;
Option C was awkward in Mojo 1.2.0 (`Span` conversion/interior-reference
issues observed in `probe_packing`) and would require integer conversion for
every operation. Full comparison is in
[`ARCHITECTURE.md`](ARCHITECTURE.md) §2.2.

## 14. Proposed architecture (summary)

Modules under `libraries/ipaddress/mojo/mojo_ipaddress/`: `common.mojo`,
`parsing.mojo`, `classification.mojo`, `ipv4.mojo`, `ipv6.mojo`,
`address.mojo`, `network.mojo`, `interface.mojo`, `utilities.mojo`,
`__init__.mojo`.

Dependency direction: `std → common → {parsing, classification}`; address
modules depend on those; `ipv6 → ipv4` only; `network`, `interface`, `utilities`
depend on address modules; `__init__` re-exports. No cycles; classification
tables are raw `(network, prefix)` entries so `classification` stays a leaf.
Details: [`ARCHITECTURE.md`](ARCHITECTURE.md) §4–§9.

## 15. Proposed v0.1.0 scope

**Required:** IPv4/IPv6 parsing (text, `UInt32`/`UInt128`, packed `Span`),
formatting (`to_string`/`compressed`/`exploded`/`reverse_pointer`), all
classification predicates, IPv6 scope IDs and embedded IPv4 accessors, CIDR
network/interface construction with `strict`, masks/netmask/hostmask,
`hosts()`/`subnets()` cursors, `supernet()`, `address_exclude()`, `overlaps()`,
`subnet_of()`, `supernet_of()`, `contains()`/`__contains__`, interfaces,
`ip_address`/`ip_network`/`ip_interface` with family-tagged wrappers,
`summarize_address_range`, `collapse_addresses`, `v4_int_to_packed`,
`v6_int_to_packed`, `IPV4LENGTH`/`IPV6LENGTH`, `Writable` formatting,
`Equatable`/`Comparable`/`Hashable`.

**Deferred:** `get_mixed_type_key`, full-address iteration and `net[n]`
indexing, `prefixlen_diff`-specific convenience overloads, caching.

**Excluded:** `compare_networks`, Python `repr()`/pickle/`__reduce__`, Python
buffer protocol, Python exception classes, arbitrary-object coercion, private
`_Base*` classes, `functools` helpers.

Full classification: [`API_SCOPE.md`](API_SCOPE.md) §2.

## 16. Intentional compatibility deviations

Summarised in [`API_SCOPE.md`](API_SCOPE.md) §5 (19 rows) and
[`COMPATIBILITY_MATRIX.md`](COMPATIBILITY_MATRIX.md). Principal deviations:

1. Typed inputs only; no `str()`/`int`/`bytes`/tuple coercion.
2. `Error` prefixes instead of `AddressValueError`/`NetmaskValueError`/
   `ValueError`/`TypeError`.
3. Out-of-range integers and mixed-family concrete operations rejected at
   compile time.
4. Scoped IPv6 `exploded`/`reverse_pointer` format the address (CPython raises);
   scoped ordering is a consistent total order (CPython's is inconsistent).
5. Methods instead of `@property`.
6. Lazy iterable cursors instead of Python generators; `subnets(new_prefix)`
   instead of two keyword arguments.
7. `get_mixed_type_key`, `compare_networks`, network iteration/indexing, and
   Python `repr()` are deferred/excluded.
8. `Hashable` values are deterministic, not Python's salted hashes.

## 17. Security and robustness findings

- No integer overflow in validated paths: `UInt32`/`UInt128` payloads,
  `UInt64`/`UInt256` counts, validated prefixes, guarded shifts (`shr128`).
- Packed inputs validated for exact length before access.
- IPv6 parser is iterative (no recursion) and linear in input length; no naive
  string replacement for `::`.
- No materialisation of `hosts()`/`subnets()`; `address_exclude` and
  `summarize_address_range` outputs bounded by `2 × bits` (≤ 256 networks).
  `collapse_addresses` is O(n log n) in the caller-owned list.
- Classification tables are CPython 3.12.3/IANA-version-specific and are **not**
  a security policy (CGNAT neither private nor global; `192.88.99.0/24` global;
  `2001:db8::/32` private; `fec0::/10` site-local but global).
- No network I/O, no DNS resolution, no FFI, no external runtime dependency,
  no constant-time or secure-erasure claims, no FIPS/`usedforsecurity` concept.
- Scope strings are opaque and unvalidated (matching CPython); callers should
  treat them as untrusted text.

Full analysis: [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md).

## 18. Testing strategy for Phases 2 and 3

### Phase 2 — native Mojo tests (`libraries/ipaddress/tests/mojo/`)

Proposed executables (each with `main() raises`, printing a pass/fail summary):

- `test_ipv4.mojo` — accepted/rejected text forms, leading-zero and boundary
  octets, int/packed constructors, formatting, reverse pointer, all 7
  classification predicates, comparison/hash/equality.
- `test_ipv6.mojo` — groups, `::` rules, embedded IPv4, scope parse/equality/
  order/format, compression/explosion edge cases (first-longest-tie, single
  zero group, all-zero/all-ones), embedded accessors, all 8 predicates.
- `test_network.mojo` — every prefix boundary `/0..max` sampled at `/0,/1,/8,/16,
  /24,/30,/31,/32` and `/0,/32,/48,/64,/96,/127,/128`; strict/non-strict;
  netmask/hostmask text; masks; `hosts()` boundaries; `subnets()` default and
  explicit; `supernet()`; `address_exclude()` order and errors; overlap/
  containment/relations; ordering/equality; `__contains__`.
- `test_interface.mojo` — construction forms, fields, string forms, scope,
  equality/ordering.
- `test_utilities.mojo` — `summarize_address_range`, `collapse_addresses`
  (adjacent/overlap/duplicate/nested/unsorted/mixed), packed conversions,
  `ip_address`/`ip_network`/`ip_interface` dispatch, tagged wrappers.
- `test_errors.mojo` — one assertion per error category and per recorded
  error trigger boundary.
- `test_vectors.mojo` — embedded CPython-recorded fixtures and RFC-derived
  expected values (no CPython runtime dependency).

Vector sources: RFC 791/4291/5952/4007 (address forms, compression, scope),
RFC 1918/4193/3927/5737/6598/3849 (classification ranges) with expected values
taken from the recorded CPython 3.12.3 probes; `ipv4_results.json` /
`ipv6_results.json` / `network_results.json` / `interface_results.json` /
`utility_results.json` / `errors.json` as the oracle fixtures in Phase 2/3.

### Phase 3 — CPython differential testing (`libraries/ipaddress/tests/python/`)

- Deterministic seeds (documented per run) for random IPv4 (`UInt32`) and IPv6
  (`UInt128`) values, random prefix lengths, random valid networks and
  interfaces, random containment/relation checks, random scope strings,
  random IPv6 text forms (compressed/expanded/mixed case), and random valid/
  invalid text inputs (`1::2::3`, leading zeros, out-of-range octets, and
  mutations of valid text).
- Compare: parse result or error category, formatting strings, classification
  predicates, network fields, `hosts()`/`subnets()` samples, `supernet()`,
  `address_exclude()` lists, `overlaps`/`subnet_of`/`supernet_of`,
  `summarize_address_range()` and `collapse_addresses()` outputs, interfaces,
  packed conversions.
- Avoid enumerating huge ranges: for `hosts()`/`subnets()` compare the first N
  items and counts, not full ranges.
- Test errors against the recorded `errors.json` categories rather than Python
  exception identities.
- Planned scale (not executed in Phase 1): fixed seeds × multiple input sizes;
  report seed, case count, algorithm/feature, input length, mismatch count.
- Any mismatch with CPython beyond the documented deviations in
  [`API_SCOPE.md`](API_SCOPE.md) §5 must be treated as a defect or documented
  as an intentional difference with rationale.

## 19. Benchmarking strategy for Phase 5

Phase 5 will benchmark native Mojo in-process and compare against CPython
3.12.3 `ipaddress` in-process (no process launch inside timed regions).

Workloads:

- IPv4 parsing (valid, invalid), IPv6 parsing (compressed, expanded, embedded
  IPv4, scoped), formatting (`to_string`/`compressed`/`exploded`/
  `reverse_pointer`), `to_int`, `packed`, classification predicates,
  comparison/ordering, containment (`contains`), network construction with
  prefix masking, `supernet`, `address_exclude`, `summarize_address_range`,
  `collapse_addresses` (sizes 10, 100, 1 000, 10 000 networks), `hosts()` and
  `subnets()` iteration (small ranges), interface construction/formatting,
  scope parse/format.

Inputs:

- single-value latency (nanoseconds per operation) for address-level work;
- collections of 100–100 000 items for collapse/aggregate work;
- text lengths from short canonical forms to 45-character expanded IPv6;
- valid and invalid inputs for parsing workloads.

Methodology: pre-built Mojo benchmark binaries, warm-up runs, multiple batches,
median/mean/std/min/max, throughput where meaningful (MB/s for parse/format),
digests/results cross-checked against CPython before accepting timings,
environment recorded. Likely bottlenecks to watch (no claims yet):
hex/decimal formatting through `List[UInt8]`/`String(from_utf8=...)`
allocations; per-call string allocation in formatting methods; linear scan of
classification tables; `collapse_addresses` manual sort; cursor per-step
overhead.

No performance claims are made in Phase 1.

## 20. Validation results

Commands run from the repository root on 2027-01-02:

| Check | Command | Result |
|---|---|---|
| Mojo version | `.pixi/envs/default/bin/mojo --version` | `Mojo 1.2.0 (2016d0cd)` |
| CPython oracle | `/usr/bin/python3.12 --version` | `Python 3.12.3` |
| Driver Python | `.venv/bin/python --version` | `Python 3.13.14` |
| Ruff | `.venv/bin/ruff --version` | `ruff 0.17.4` |
| CPython API probes | `/usr/bin/python3.12 libraries/ipaddress/scripts/probe_cpython.py --check` | 1 file matches stored result |
| CPython behaviour probes | `/usr/bin/python3.12 libraries/ipaddress/scripts/probe_edge_cases.py --check` | 6 files match (364 cases) |
| Mojo capability probes | `.venv/bin/python libraries/ipaddress/scripts/inspect_mojo_capabilities.py --check` | 1 file matches (10 probes) |
| JSON / TOML / Markdown links | `.venv/bin/python libraries/ipaddress/scripts/validate_probe_results.py` | 8 JSON files, 0 TOML files, 42 local links ok |
| Python byte-compile | `.venv/bin/python -m compileall -q libraries/ipaddress` | ok |
| Ruff lint | `.venv/bin/ruff check libraries/ipaddress` | All checks passed |
| Ruff format | `.venv/bin/ruff format --check libraries/ipaddress` | all files formatted |
| Whitespace check | `git diff --check` | clean |
| Production code guard | `libraries/ipaddress/mojo` absent | confirmed |
| Pixi CLI | `pixi` | unavailable; no Pixi validation claimed |

## 21. Git status

At the end of Phase 1:

- Branch `main`, HEAD `ff1d8d07cc357d83448053f61a35bf749ff90626` (unchanged).
- Only new untracked files under `libraries/ipaddress/` (docs, probes,
  scripts, README, empty test/benchmark scaffold directories are not tracked by
  Git until they contain files).
- No tracked files modified, no commits, no tags, no releases.
- Existing libraries and root configuration untouched.

## 22. Risks and open questions for Phase 2

1. **String construction error handling** — `String(from_utf8=Span(...))` is
   `raises` in Mojo 1.2.0. Formatting methods (`to_string`, `compressed`,
   `exploded`, `reverse_pointer`, `with_*`) should ideally be non-raising.
   Phase 2 must choose: mark them `raises`, or use an ASCII-guaranteed
   constructor/`String` assembly path that is non-raising; verify with the
   compiler before locking the public signature.
2. **`hosts()`/`subnets()` cursor implementation details** — confirm
   `__iter__`/`__next__` copy semantics for large IPv6 cursors and that
   `StopIteration` works through generic wrapper types.
3. **`UInt256` printing/formatting** — `String(UInt256)` was not probed; only
   `UInt128` formatting is verified. `num_addresses()` callers comparing values
   do not need string formatting; if needed, verify in Phase 2.
4. **Network `is_private`/`is_global` for IPv6** — CPython's network-level
   `is_private` checks the endpoints against the tables without IPv4-mapped
   address delegation; reproduce exactly and add differential cases.
5. **`collapse_addresses` ordering** — CPython sorts using `(network_address,
   netmask)`; confirm the same tie-breaking on equal network addresses with
   different prefixes and duplicates.
6. **Empty test/benchmark scaffold directories** are not tracked by Git; Phase 2
   will populate them.

## 23. Completion criteria check

| Criterion | Status |
|---|---|
| CPython 3.12.3 public API inventoried | ✅ `cpython_api.json`, `API_SCOPE.md` §1 |
| IPv4 behaviour investigated | ✅ `ipv4_results.json` (92 cases) |
| IPv6 behaviour investigated | ✅ `ipv6_results.json` (91 cases) |
| Address/network/interface behaviour investigated | ✅ `network_results.json`, `interface_results.json` |
| Network utilities investigated | ✅ `utility_results.json` |
| Error behaviour probed | ✅ `errors.json` (53 cases, 15 categories) |
| Mojo integer/storage capabilities tested | ✅ 10 probes, all pass |
| IPv6 representation options evaluated | ✅ `ARCHITECTURE.md` §2.2, Option A chosen |
| Parsing/formatting strategies designed | ✅ `ARCHITECTURE.md` §5–§6 |
| v0.1.0 scope defined | ✅ `API_SCOPE.md` §2 |
| Architecture documented | ✅ `ARCHITECTURE.md` |
| Compatibility matrix populated | ✅ `COMPATIBILITY_MATRIX.md` |
| Security/robustness concerns documented | ✅ `SECURITY_ANALYSIS.md` |
| Testing strategy documented | ✅ this report §18 |
| Benchmarking strategy documented | ✅ this report §19 |
| Machine-readable CPython probe results generated | ✅ 7 JSON files |
| `PHASE_1_REPORT.md` complete | ✅ this file |
| Validation checks pass | ✅ §20 |
| Git status documented | ✅ §21 |
| No production implementation created | ✅ no `libraries/ipaddress/mojo/` |

## 24. Verdict

All Phase 1 completion criteria pass; no production Mojo code was introduced;
CPython 3.12.3 and Mojo 1.2.0 evidence is recorded and reproducible.

**PHASE 1 COMPLETE — READY FOR PHASE 2**
