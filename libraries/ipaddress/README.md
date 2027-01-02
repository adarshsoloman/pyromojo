# IP address (Mojo port)

**Status:** Phase 2 — native Mojo implementation **complete**; Phase 3 —
CPython 3.12.3 differential validation **complete** (1,950 cases: 1,861 exact
passes, 89 documented deviations, 0 unexplained failures, 0 harness errors).
This is an independent native Mojo implementation of the approved CPython
3.12.3 `ipaddress` subset. See [docs/PHASE_3_REPORT.md](docs/PHASE_3_REPORT.md).

- **Package:** `mojo_ipaddress` under `mojo/mojo_ipaddress/`
- **Behavioral reference:** CPython 3.12.3 `ipaddress` at `/usr/bin/python3.12`
  (oracle only, never a runtime dependency)
- **Target compiler:** Mojo 1.2.0 (`2016d0cd`)
- **Proposed release:** `v0.1.0`
- **License:** Apache-2.0 (implementation)
- **Repository:** <https://github.com/adarshsoloman/pyromojo>

The library is native Mojo: no Python runtime calls, no FFI, no external
dependency. Python is used only as an offline oracle and test driver.

## What is implemented (v0.1.0)

- **Address types:** `IPv4Address` (`UInt32` payload), `IPv6Address`
  (`UInt128` payload plus an optional scope/zone identifier), and the
  family-tagged `IPAddress`.
- **Networks:** `IPv4Network`, `IPv6Network`, `IPNetwork`.
- **Interfaces:** `IPv4Interface`, `IPv6Interface`, `IPInterface`.
- **Parsing:** strict dotted-quad IPv4; parts-based IPv6 with `::` compression,
  embedded IPv4 suffix and `%scope`; CIDR text, IPv4 dotted netmask/hostmask
  text, and typed prefix-length constructors.
- **Formatting:** canonical IPv4, canonical compressed IPv6, exploded IPv6,
  reverse DNS pointers, `with_prefixlen` / `with_netmask` / `with_hostmask`,
  and `Writable` (`String(x)`, `print(x)`).
- **Conversion:** integer and 4/16-byte packed representations.
- **Classification:** `is_private`, `is_global`, `is_reserved`, `is_loopback`,
  `is_link_local`, `is_multicast`, `is_unspecified` (plus `is_site_local` for
  IPv6) using the exact CPython 3.12.3 tables.
- **Network operations:** `hosts()` and `subnets()` as lazy iterable cursors,
  `supernet()`, `address_exclude()`, `overlaps()`, `subnet_of()`,
  `supernet_of()`, `contains()` / `__contains__`, equality, ordering and
  hashing.
- **IPv6 extras:** `ipv4_mapped()`, `sixtofour()`, `teredo()`, scope-aware
  equality/hash and a consistent scoped total order.
- **Utilities and factories:** `summarize_address_range()`,
  `collapse_addresses()`, `v4_int_to_packed()`, `v6_int_to_packed()`,
  `ip_address()`, `ip_network()`, `ip_interface()`, `IPV4LENGTH`,
  `IPV6LENGTH`.

Not implemented (deferred or excluded in Phase 1): `get_mixed_type_key`,
whole-network iteration / `net[n]`, `compare_networks`, Python `repr()` /
pickle / buffer-protocol / exception-class compatibility, and arbitrary
Python-style input coercion. See [docs/API_SCOPE.md](docs/API_SCOPE.md).

## Usage

Compile programs against the package include root:

```bash
MODULAR_HOME="$PWD/.pixi/envs/default/share/max" \
  ./.pixi/envs/default/bin/mojo build your_program.mojo \
  -I libraries/ipaddress/mojo -o /tmp/your_program
```

```mojo
from mojo_ipaddress import (
    IPv4Address,
    IPv4Network,
    IPv6Address,
    ip_address,
    summarize_address_range,
)

def main() raises:
    # IPv4 address parsing, formatting, classification.
    var addr = IPv4Address("192.168.1.10")
    print(addr.to_string(), addr.is_private(), addr.reverse_pointer())

    # IPv6 address with compression and a scope identifier.
    var v6 = IPv6Address("2001:0db8::1")
    print(v6.compressed(), v6.exploded())
    var scoped = IPv6Address("fe80::1%eth0")
    print(scoped.to_string(), scoped.scope_id().value())

    # Networks, containment, lazy host/subnet cursors.
    var net = IPv4Network("192.168.1.0/24")
    print(net.broadcast_address().to_string(), net.num_addresses())
    print(IPv4Address("192.168.1.5") in net)
    for subnet in net.subnets(26):
        print(subnet.to_string())

    # Supernet, exclusion, summarization, collapsing.
    print(net.supernet().to_string())
    for left in net.address_exclude(IPv4Network("192.168.1.5/32")):
        print(left.to_string())
    for block in summarize_address_range(
        IPv4Address("192.168.1.5"), IPv4Address("192.168.1.10")
    ):
        print(block.to_string())

    # Family-tagged factories.
    var tagged = ip_address("::1")
    print(tagged.version(), tagged.to_string())
```

`collapse_addresses(networks: List[IPv4Network])` (and the IPv6 overload)
accepts a `List` of networks and returns the sorted, merged list; see
`tests/mojo/test_utilities.mojo` for examples.

## Testing

Phase 2 native tests and Python smoke tests:

```bash
.venv/bin/python libraries/ipaddress/tests/run_tests.py
```

- 9 native Mojo test executables (61 test functions) under
  `libraries/ipaddress/tests/mojo/`.
- 7 Python smoke tests under `libraries/ipaddress/tests/python/` driving a
  private framed CLI built from the native package.

Phase 3 CPython 3.12.3 differential suite (separate from the smoke baseline):

```bash
.venv/bin/python libraries/ipaddress/scripts/run_differential.py
```

Phase 1 reconnaissance probes remain reproducible:

```bash
/usr/bin/python3.12 libraries/ipaddress/scripts/probe_cpython.py --check
/usr/bin/python3.12 libraries/ipaddress/scripts/probe_edge_cases.py --check
.venv/bin/python libraries/ipaddress/scripts/inspect_mojo_capabilities.py --check
.venv/bin/python libraries/ipaddress/scripts/validate_probe_results.py
```

## Documentation

- [docs/API_SCOPE.md](docs/API_SCOPE.md) — CPython API inventory, implemented
  Mojo API, scope decisions, intentional deviations.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — representations, module
  layout, parsing/formatting/network algorithms, dependency direction,
  implementation notes.
- [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md) — recorded
  CPython 3.12.3 behaviour vs implemented behaviour.
- [docs/ERROR_MODEL.md](docs/ERROR_MODEL.md) — deterministic error prefixes and
  catalog.
- [docs/SECURITY_ANALYSIS.md](docs/SECURITY_ANALYSIS.md) — integer safety,
  input validation, allocation analysis, classification limitations.
- [docs/PHASE_1_REPORT.md](docs/PHASE_1_REPORT.md) — reconnaissance and design
  record.
- [docs/PHASE_2_REPORT.md](docs/PHASE_2_REPORT.md) — implementation record.
- [docs/PHASE_3_REPORT.md](docs/PHASE_3_REPORT.md) — differential validation
  record (harness, case totals, seeds, expected deviations).

## Known limitations

- Public types are `Copyable`/`Movable` but not `ImplicitlyCopyable`; use
  `.copy()` (or `^` transfer) for explicit copies.
- CPython `@property` accessors are methods here (`is_private()`, `packed()`,
  `prefixlen()`, ...) because Mojo 1.2.0 has no `@property`.
- CPython attributes that drop a scope identifier are handled more
  consistently: `IPv6Interface.ip()`, `with_prefixlen()`, `with_netmask()` and
  `with_hostmask()` retain the scope, while `network()`, `exploded()` and
  `reverse_pointer()` drop it.
- Network/interface `reverse_pointer()` uses the standard address form and
  ignores prefix/scope; CPython 3.12.3 embeds the prefix in the first label.
- Scoped IPv6 addresses use a consistent total order (value, then unscoped
  before scoped, then scope text); CPython's `__lt__` ignores scope and is
  inconsistent with `==`.
- Scoped IPv6 `exploded()` and `reverse_pointer()` return the address form
  instead of raising as CPython 3.12.3 does.
- Scoped IPv6 networks/interfaces drop the `%scope` suffix in network values
  (`IPv6Network` strings, `network_address()`, `IPv6Interface.network()`);
  CPython 3.12.3 retains it only when the input address coincides with the
  network address. `IPv4Interface.is_unspecified()` delegates to the address
  value, whereas CPython 3.12.3 returns `False` for every `IPv4Interface`.
  Both clarifications are recorded in
  [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md) §4.
- Classification tables are version-specific to CPython 3.12.3 and are **not**
  a network security policy.
- The library does not claim complete DoS protection, constant-time behaviour,
  secure erasure, or security suitability.
