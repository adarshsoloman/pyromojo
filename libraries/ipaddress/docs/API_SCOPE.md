# API scope — `mojo_ipaddress` v0.1.0 (implemented in Phase 2)

Reference implementation: **CPython 3.12.3** `/usr/lib/python3.12/ipaddress.py`
recorded with `/usr/bin/python3.12`. Evidence artifacts:

- [`../probes/cpython_api.json`](../probes/cpython_api.json) — module inventory,
  signatures, class bases/MRO, public attributes, classification tables.
- [`../probes/ipv4_results.json`](../probes/ipv4_results.json),
  [`../probes/ipv6_results.json`](../probes/ipv6_results.json),
  [`../probes/network_results.json`](../probes/network_results.json),
  [`../probes/interface_results.json`](../probes/interface_results.json),
  [`../probes/utility_results.json`](../probes/utility_results.json),
  [`../probes/errors.json`](../probes/errors.json) — recorded CPython behaviour.
- [`../probes/results/mojo_probe_results.json`](../probes/results/mojo_probe_results.json)
  — Mojo 1.2.0 capability probes.

**Implementation status (Phase 2):** all `Required` items in §2 are implemented
in `mojo/mojo_ipaddress/` and covered by the native test suite and Python smoke
tests. Deferred and excluded items remain unimplemented; nothing in those lists
is stubbed. See [`PHASE_2_REPORT.md`](PHASE_2_REPORT.md) for the implementation
record and [`PHASE_1_REPORT.md`](PHASE_1_REPORT.md) for the Phase 1 design
record.

## 1. CPython 3.12.3 public API inventory

`ipaddress` has **no `__all__`**. `dir(ipaddress)` public names in this build
(19; one of them, `functools`, is an imported module leaked into the namespace
and is not API):

```text
AddressValueError, IPV4LENGTH, IPV6LENGTH,
IPv4Address, IPv4Interface, IPv4Network,
IPv6Address, IPv6Interface, IPv6Network, NetmaskValueError,
collapse_addresses, functools, get_mixed_type_key,
ip_address, ip_interface, ip_network,
summarize_address_range, v4_int_to_packed, v6_int_to_packed
```

Recorded signatures (`inspect.signature`):

| Name | Signature |
|---|---|
| `ip_address` | `(address)` |
| `ip_network` | `(address, strict=True)` |
| `ip_interface` | `(address)` |
| `summarize_address_range` | `(first, last)` |
| `collapse_addresses` | `(addresses)` |
| `get_mixed_type_key` | `(obj)` |
| `v4_int_to_packed` | `(address)` |
| `v6_int_to_packed` | `(address)` |
| `IPv4Address` / `IPv6Address` | `(address)` |
| `IPv4Network` / `IPv6Network` | `(address, strict=True)` |
| `IPv4Interface` / `IPv6Interface` | `(address)` |
| `AddressValueError` | `ValueError` subclass |
| `NetmaskValueError` | `ValueError` subclass |

Module constants: `IPV4LENGTH = 32`, `IPV6LENGTH = 128`.

Class inheritance as recorded: `IPv4Address(_BaseV4, _BaseAddress)`,
`IPv6Address(_BaseV6, _BaseAddress)`, `IPv4Network(_BaseV4, _BaseNetwork)`,
`IPv6Network(_BaseV6, _BaseNetwork)`, `IPv4Interface(IPv4Address)`,
`IPv6Interface(IPv6Address)`.

Public instance attributes (`properties` / `methods`) recorded per class are in
`cpython_api.json`; they are reproduced in sections 3–5 below.

## 2. Scope classification for v0.1.0

| Feature | CPython 3.12.3 | Mojo v0.1.0 (implemented) | Status |
|---|---|---|---|
| IPv4 address text parsing | strict dotted-quad, no leading zeros | same rules, deterministic errors | **Required** |
| IPv6 address text parsing | groups, `::`, embedded IPv4, `%scope` | same rules, deterministic errors | **Required** |
| Address from integer | `int` within family bounds | typed `UInt32` / `UInt128` overloads | **Required** |
| Address from packed bytes | `bytes` of length 4/16 | `Span[UInt8, _]` of length 4/16 | **Required** |
| `packed` / integer conversion | `packed`, `int(obj)` | `packed()`, `to_int()` | **Required** |
| IPv4/IPv6 string forms | `str`, `compressed`, `exploded` | `to_string()`, `compressed()`, `exploded()` | **Required** |
| Reverse DNS | `reverse_pointer` | `reverse_pointer()` | **Required** |
| IPv4 classification | 7 `is_*` properties | 7 `is_*()` methods | **Required** |
| IPv6 classification | 8 `is_*` properties | 8 `is_*()` methods | **Required** |
| IPv6 embedded forms | `ipv4_mapped`, `sixtofour`, `teredo` | typed accessors | **Required** |
| IPv6 scope/zone IDs | `%zone` on parse, string, compare, hash | `%zone` supported (typed `Optional[String]`) | **Required** |
| CIDR network construction | prefix, netmask, hostmask strings; `strict` | typed overloads + text CIDR; `strict` flag | **Required** |
| Network fields | address, broadcast, netmask, hostmask, prefixlen, num_addresses | methods | **Required** |
| subnets / supernet | generator / network | cursor + typed overloads | **Required** |
| `address_exclude` | generator of networks | `List` (output bounded by 2×bits) | **Required** |
| overlaps / subnet_of / supernet_of | methods | methods | **Required** |
| Membership | `addr in net` | `contains()` + `__contains__` | **Required** |
| Interface type | address + network + mask accessors | typed interface structs | **Required** |
| `summarize_address_range` | generator of networks | v4/v6 overloads returning `List` | **Required** |
| `collapse_addresses` | generator, sorted | v4/v6 overloads returning sorted `List` | **Required** |
| `v4_int_to_packed` / `v6_int_to_packed` | int → bytes | `UInt32`/`UInt128` → `List[UInt8]` | **Required** |
| `ip_address` / `ip_network` / `ip_interface` | family dispatch factories | typed family-tagged wrappers | **Required** |
| `get_mixed_type_key` | Python sort-key tuple | family-tagged ordering instead | **Deferred** |
| Iteration over all addresses and `net[n]` | `__iter__`, `__getitem__` | derived from address+num_addresses | **Deferred** |
| `compare_networks` | −1/0/1 method | `Comparable` ordering on networks | **Excluded** (redundant) |
| Python `repr()` strings | `IPv4Address('1.2.3.4')` | `Writable`/`to_string()` only | **Excluded** (Python-specific) |
| Python exception classes | `AddressValueError`, `NetmaskValueError` | deterministic `Error` prefixes | **Typed deviation** |
| Python dynamic input coercion | `str()`, `bytes`, `int`, tuples | typed overloads only | **Typed deviation** |
| `ipaddress` subclassing / `_Base*` internals | private | not exposed | **Excluded** (internal) |

## 3. Mojo public API (implemented)

Every type conforms to `Copyable`, `Movable`, `Equatable`, `Comparable`,
`Hashable` and `Writable`. Mojo 1.2.0 has no `@property` (verified in
`probe_type_overloads`), so CPython properties are methods here. Non-raising
string methods build owned ASCII buffers and use
`String(unsafe_from_utf8=Span(buffer))` internally; only ASCII is ever written.

Package `mojo_ipaddress`, imported as:

```mojo
from mojo_ipaddress import (
    IPV4LENGTH,
    IPV6LENGTH,
    IPv4Address,
    IPv4HostCursor,
    IPv4Interface,
    IPv4Network,
    IPv4SubnetCursor,
    IPv6Address,
    IPv6HostCursor,
    IPv6Interface,
    IPv6Network,
    IPv6SubnetCursor,
    IPAddress,
    IPNetwork,
    IPInterface,
    TeredoInfo,
    collapse_addresses,
    ip_address,
    ip_interface,
    ip_network,
    summarize_address_range,
    v4_int_to_packed,
    v6_int_to_packed,
)
```

### 3.1 Constants

```mojo
comptime IPV4LENGTH: Int = 32
comptime IPV6LENGTH: Int = 128
```

### 3.2 `IPv4Address`

```mojo
struct IPv4Address(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    def __init__(out self, text: String) raises
    def __init__(out self, value: UInt32)
    def __init__(out self, packed: Span[UInt8, _]) raises

    def to_int(self) -> UInt32
    def packed(self) -> List[UInt8]
    def to_string(self) -> String
    def compressed(self) -> String
    def exploded(self) -> String
    def reverse_pointer(self) -> String
    def version(self) -> Int
    def max_prefixlen(self) -> Int

    def is_private(self) -> Bool
    def is_global(self) -> Bool
    def is_reserved(self) -> Bool
    def is_loopback(self) -> Bool
    def is_link_local(self) -> Bool
    def is_multicast(self) -> Bool
    def is_unspecified(self) -> Bool
```

### 3.3 `IPv6Address`

```mojo
struct TeredoInfo(Copyable, Movable, Equatable):
    var server: IPv4Address
    var client: IPv4Address

struct IPv6Address(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    def __init__(out self, text: String) raises
    def __init__(out self, value: UInt128)
    def __init__(out self, packed: Span[UInt8, _]) raises

    def to_int(self) -> UInt128
    def packed(self) -> List[UInt8]
    def to_string(self) -> String        # includes %scope when present
    def compressed(self) -> String       # includes %scope when present
    def exploded(self) -> String         # eight 4-digit groups; scope omitted
    def reverse_pointer(self) -> String  # scope omitted
    def version(self) -> Int
    def max_prefixlen(self) -> Int
    def scope_id(self) -> Optional[String]
    def ipv4_mapped(self) -> Optional[IPv4Address]
    def sixtofour(self) -> Optional[IPv4Address]
    def teredo(self) -> Optional[TeredoInfo]

    def is_private(self) -> Bool
    def is_global(self) -> Bool
    def is_reserved(self) -> Bool
    def is_loopback(self) -> Bool
    def is_link_local(self) -> Bool
    def is_multicast(self) -> Bool
    def is_unspecified(self) -> Bool
    def is_site_local(self) -> Bool
```

Scope semantics (documented deviation, see §5):

- Equality and hashing include the scope (`fe80::1%eth0 != fe80::1`), matching
  CPython 3.12.3.
- Ordering compares address value first, then unscoped < scoped, then scope
  string; this is a consistent total order (CPython's `__lt__` ignores scope).
- `exploded()` and `reverse_pointer()` ignore the scope. CPython 3.12.3 raises
  `AddressValueError` for both on scoped addresses (recorded in
  `ipv6_results.json` `scope:representation`); that is treated as a CPython
  defect rather than reproduced.

### 3.4 `IPv4Network` / `IPv6Network`

```mojo
struct IPv4Network(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    def __init__(out self, text: String, strict: Bool = True) raises
    def __init__(
        out self,
        address: IPv4Address,
        prefix: Int = 32,
        strict: Bool = True,
    ) raises

    def network_address(self) -> IPv4Address
    def broadcast_address(self) -> IPv4Address
    def netmask(self) -> IPv4Address
    def hostmask(self) -> IPv4Address
    def prefixlen(self) -> Int
    def num_addresses(self) -> UInt64
    def version(self) -> Int
    def max_prefixlen(self) -> Int

    def to_string(self) -> String
    def compressed(self) -> String
    def exploded(self) -> String
    def reverse_pointer(self) -> String
    def with_prefixlen(self) -> String
    def with_netmask(self) -> String
    def with_hostmask(self) -> String

    def hosts(self) -> IPv4HostCursor
    def subnets(self) -> IPv4SubnetCursor
    def subnets(self, new_prefix: Int) raises -> IPv4SubnetCursor
    def supernet(self) -> IPv4Network
    def supernet(self, new_prefix: Int) raises -> IPv4Network
    def address_exclude(self, other: IPv4Network) raises -> List[IPv4Network]
    def overlaps(self, other: IPv4Network) -> Bool
    def subnet_of(self, other: IPv4Network) -> Bool
    def supernet_of(self, other: IPv4Network) -> Bool
    def contains(self, address: IPv4Address) -> Bool

    def is_private(self) -> Bool
    def is_global(self) -> Bool
    def is_reserved(self) -> Bool
    def is_loopback(self) -> Bool
    def is_link_local(self) -> Bool
    def is_multicast(self) -> Bool
    def is_unspecified(self) -> Bool
```

`IPv6Network` has the same surface with `UInt128` addresses, `prefix`
defaulting to 128, `num_addresses() -> UInt256`, and additionally
`is_site_local() -> Bool`.
(`UInt256` is required because `2**128` at IPv6 `/0` does not fit in
`UInt128`; `UInt256` was verified in `probe_int_widths` as
`u256_two_pow_128: 340282366920938463463374607431768211456`.)
`compare_networks` is **not** part of the public API (the `Comparable`
implementation uses the same ordering). The `is_*` network predicates follow
CPython: a property is true when it holds for both `network_address` and
`broadcast_address`, except `is_private`/`is_global`, which CPython implements
by checking both endpoints against the family tables (see
`classification_tables` in `cpython_api.json` and the recorded results in
`network_results.json`).

`__contains__` is also implemented so `address in network` compiles. A network
object passed to `in` is not accepted by the type system; use `subnet_of()`.

`reverse_pointer()` formats the network address value and ignores the prefix
(CPython 3.12.3 embeds the prefix inside the first label; documented
deviation). `IPv4Network(IPv4Address("..."))` and
`IPv4Network(IPv4Address("..."), 24, False)` are the typed constructor forms;
IPv4 dotted netmask/hostmask strings are accepted only through the CIDR text
constructor (`"192.168.1.0/255.255.255.0"`).

`IPv4HostCursor` / `IPv4SubnetCursor` (and IPv6 equivalents) are iterable
(`__iter__` returns a copy, `__next__` raises `StopIteration` at the end), which
probe `probe_iteration_contains` verified works with Mojo 1.2.0 `for` loops.
Cursors hold no borrowed state. IPv6 cursors use `UInt256` counters so `/0`
ranges cannot overflow.

### 3.5 `IPv4Interface` / `IPv6Interface`

```mojo
struct IPv4Interface(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    def __init__(out self, text: String) raises
    def __init__(out self, address: IPv4Address, prefix: Int = 32) raises

    def ip(self) -> IPv4Address
    def network(self) -> IPv4Network
    def netmask(self) -> IPv4Address
    def hostmask(self) -> IPv4Address
    def prefixlen(self) -> Int
    def to_int(self) -> UInt32
    def packed(self) -> List[UInt8]
    def to_string(self) -> String                # "addr/prefix"
    def with_prefixlen(self) -> String
    def with_netmask(self) -> String
    def with_hostmask(self) -> String
    def compressed(self) -> String
    def exploded(self) -> String
    def reverse_pointer(self) -> String
    def version(self) -> Int
    def max_prefixlen(self) -> Int

    def is_private(self) -> Bool
    # ... same classification surface as IPv4Address
```

`IPv6Interface` additionally has `scope_id()`, `ipv4_mapped()`, `sixtofour()`,
and `is_site_local()`. CPython's `IPv6Interface` equality compares both the
address (including scope) and the network; PyroMojo does the same.

Scope handling for `IPv6Interface`: `to_string()`, `compressed()`,
`with_prefixlen()`, `with_netmask()`, `with_hostmask()` and `ip()` retain the
scope; `network()`, `exploded()` and `reverse_pointer()` drop it. See §5.
The IPv4 interface constructors also accept dotted netmask/hostmask text and
bare addresses (`/32`); the IPv6 constructors accept CIDR text with an optional
`%scope` and bare addresses (`/128`).

### 3.6 Family-tagged wrappers

```mojo
struct IPAddress(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    def version(self) -> Int
    def to_string(self) -> String
    def compressed(self) -> String
    def exploded(self) -> String
    def reverse_pointer(self) -> String
    def packed(self) -> List[UInt8]
    def is_private(self) -> Bool
    # ... full classification surface incl. is_site_local()
    def as_ipv4(self) -> Optional[IPv4Address]
    def as_ipv6(self) -> Optional[IPv6Address]

struct IPNetwork(...):
    def version(self) -> Int
    def to_string(self) -> String
    def compressed(self) -> String
    def exploded(self) -> String
    def reverse_pointer(self) -> String
    def with_prefixlen(self) -> String
    def with_netmask(self) -> String
    def with_hostmask(self) -> String
    def network_address(self) -> IPAddress
    def broadcast_address(self) -> IPAddress
    def netmask(self) -> IPAddress
    def hostmask(self) -> IPAddress
    def prefixlen(self) -> Int
    def num_addresses(self) -> UInt256
    def is_private(self) -> Bool
    # ... full classification surface
    def as_ipv4(self) -> Optional[IPv4Network]
    def as_ipv6(self) -> Optional[IPv6Network]

struct IPInterface(...):
    def version(self) -> Int
    def to_string(self) -> String
    def ip(self) -> IPAddress
    def network(self) -> IPNetwork
    def netmask(self) -> IPAddress
    def hostmask(self) -> IPAddress
    def prefixlen(self) -> Int
    def with_prefixlen(self) -> String
    def with_netmask(self) -> String
    def with_hostmask(self) -> String
    def compressed(self) -> String
    def exploded(self) -> String
    def reverse_pointer(self) -> String
    def is_private(self) -> Bool
    # ... full classification surface
    def as_ipv4(self) -> Optional[IPv4Interface]
    def as_ipv6(self) -> Optional[IPv6Interface]
```

Ordering of tagged wrappers matches CPython's `get_mixed_type_key` ordering:
IPv4 before IPv6, then value, then scope/prefix as appropriate. Cross-family
comparison never raises in the tagged wrappers; it orders family-first.

### 3.7 Module-level functions and constructors

```mojo
def ip_address(text: String) raises -> IPAddress
def ip_address(address: IPv4Address) -> IPAddress
def ip_address(address: IPv6Address) -> IPAddress
def ip_network(text: String, strict: Bool = True) raises -> IPNetwork
def ip_network(network: IPv4Network) -> IPNetwork
def ip_network(network: IPv6Network) -> IPNetwork
def ip_interface(text: String) raises -> IPInterface
def ip_interface(interface: IPv4Interface) -> IPInterface
def ip_interface(interface: IPv6Interface) -> IPInterface

def summarize_address_range(
    first: IPv4Address, last: IPv4Address
) raises -> List[IPv4Network]
def summarize_address_range(
    first: IPv6Address, last: IPv6Address
) raises -> List[IPv6Network]

def collapse_addresses(networks: List[IPv4Network]) raises -> List[IPv4Network]
def collapse_addresses(networks: List[IPv6Network]) raises -> List[IPv6Network]

def v4_int_to_packed(value: UInt32) -> List[UInt8]
def v6_int_to_packed(value: UInt128) -> List[UInt8]
```

`ip_address` / `ip_network` / `ip_interface` try IPv4 first and then IPv6, the
same order CPython uses. The text overloads raise
`value: '<text>' does not appear to be an IPv4 or IPv6 address|network|interface`
when both families fail; `ip_network` preserves host-bits errors
(`value: <cidr> has host bits set`) instead of swallowing them, matching
CPython. Typed overloads wrap already-parsed values without raising.

`v4_int_to_packed` / `v6_int_to_packed` are non-raising in Mojo because the
typed arguments make negative and out-of-range integers unrepresentable;
CPython raises `ValueError` for those cases.

### 3.8 Explicit exclusions

- `pbkdf2`-style crypto helpers do not exist in `ipaddress`.
- No Python exception classes (`AddressValueError`, `NetmaskValueError`) — see
  [`ERROR_MODEL.md`](ERROR_MODEL.md).
- No Python buffer protocol, `__index__`, `__int__`, `__repr__`, pickling, or
  `str()` coercion of arbitrary objects.
- No `functools`-style internal helpers or private `_Base*` classes.
- No network `__getitem__` indexing or whole-network iteration in v0.1.0.
- No `compare_networks` method, no `get_mixed_type_key` function.

## 4. Input type contract

Following the `hashlib` precedent (typed `Span[UInt8, _]` inputs, no Python
coercion), every entry point in `mojo_ipaddress` accepts only these types:

| Concept | Accepted Mojo type |
|---|---|
| Text address / CIDR | `String` (valid UTF-8, ASCII digits/hex/dots/colons/`%`) |
| Address integer | `UInt32` (IPv4), `UInt128` (IPv6) |
| Packed address | `Span[UInt8, _]` (4 or 16 bytes) |
| Prefix length | `Int` |
| Network collection | `List[IPv4Network]` / `List[IPv6Network]` |

`StringSlice` is not accepted in v0.1.0 to avoid lifetime questions at the API
boundary; callers own their `String`. Empty `String`, non-ASCII bytes, and
wrong-shaped inputs are rejected by parsing with deterministic errors.

## 5. Intentional deviations from CPython 3.12.3

| # | Area | CPython 3.12.3 | PyroMojo v0.1.0 | Rationale |
|---|---|---|---|---|
| 1 | Input coercion | `str(anything)`, `bytes`, `int`, tuple, `IPv4Address` objects | typed overloads only | Mojo static typing; matches `hashlib` policy |
| 2 | Exception types | `AddressValueError`, `NetmaskValueError`, `ValueError`, `TypeError` | `Error` with deterministic prefixes (`value:`, `prefix:`, `length:`, `range:`; `family:` and `size:` reserved but unused) | No Python exception classes; see [`ERROR_MODEL.md`](ERROR_MODEL.md) |
| 3 | Integer range errors | `IPv4Address(2**32)` raises | unrepresentable in `UInt32` | typed constructor |
| 4 | `v4_int_to_packed` / `v6_int_to_packed` bounds | raises `ValueError` outside range | unrepresentable in `UInt32` / `UInt128` | typed input |
| 5 | Scoped IPv6 `exploded` / `reverse_pointer` | raises `AddressValueError` (internal re-parse quirk) | format value and ignore scope | CPython defect; deterministic useful result |
| 6 | Scoped IPv6 ordering | `__lt__` ignores scope, so `<` and `==` are inconsistent | total order `(value, unscoped < scoped, scope)` | `Comparable` must be a consistent order |
| 7 | Cross-family ordering | `IPv4Address < IPv6Address` raises `TypeError` | separate types cannot be compared; `IPAddress` orders by `(version, value, scope)` | typed API; mirrors `get_mixed_type_key` |
| 8 | Network membership of a network | `net2 in net1` returns `False` in 3.12.3 | not expressible; use `subnet_of()` / `contains(address)` | typed API, avoids misleading `False` |
| 9 | Equality with strings/ints | `addr == "1.2.3.4"` is `False` | not expressible (type mismatch) | typed API |
| 10 | Attributes vs methods | `@property` attributes | methods with `()` | Mojo 1.2.0 has no `@property` |
| 11 | `repr()` | Python-style constructor repr | `Writable`/`to_string()` | Python-specific formatting |
| 12 | `get_mixed_type_key()` | sort-key tuples | `IPAddress`/`IPNetwork`/`IPInterface` ordering | typed collections need no key function |
| 13 | `compare_networks()` | −1/0/1 method | `Comparable` on networks | redundant with ordering |
| 14 | Network `__contains__` of strings/ints | raises `AttributeError` | impossible by type | typed API |
| 15 | Hosts/subnets laziness | Python generators | iterable cursor structs | no generators in Mojo; lazy, allocation-free per step |
| 16 | `subnets(prefixlen_diff=..., new_prefix=...)` | two keyword arguments | `subnets()`, `subnets(new_prefix)`; diff use `new_prefix = prefixlen + diff` | avoids ambiguous sentinel defaults |
| 17 | Network `__iter__` / `net[i]` | supported | deferred | not needed for v0.1.0; derive manually |
| 18 | `is_private` / `is_global` caching | `lru_cache` per object | computed per call | Mojo value semantics; no cached mutable state |
| 19 | `usedforsecurity`-style hints | n/a | not applicable | not part of `ipaddress` |
| 20 | Scoped `IPv6Interface` accessors | `.ip`, `with_prefixlen`, `with_netmask`, `with_hostmask` drop the scope | `ip()`, `with_prefixlen()`, `with_netmask()`, `with_hostmask()` retain the scope; `network()`, `exploded()`, `reverse_pointer()` drop it | do not silently discard scope information |
| 21 | Network/interface `reverse_pointer` | network/interface forms embed the prefix in the first label (`0/24.1.168.192.in-addr.arpa`) and scoped addresses raise | formats the address value only, ignoring prefix and scope | deterministic standard RFC 3596 form; documented CPython 3.12.3 quirk not reproduced |
| 22 | Error message text | CPython wording with Python reprs | deterministic ASCII messages that mirror CPython wording where practical, not a byte-for-byte contract | typed API; categories are the contract |
| 23 | `family:` / `size:` error prefixes | n/a | reserved but unused in v0.1.0 (no runtime cross-family operation exists except tagged ordering, which is defined; no allocation-based guard is reachable) | avoid inventing errors that cannot occur |

## 6. CPython behaviour worth calling out (recorded facts)

These are recorded in the probe JSON and must be reproduced unless listed as a
deviation above:

- IPv4 parsing is **strict**: leading-zero octets (`192.168.001.010`) are
  rejected in 3.12.3, as are empty octets, fewer/more than four octets,
  whitespace, signs, hex, and integers passed as text (`"16909060"`).
- IPv4 `100.64.0.0/10` (CGNAT) is **neither** `is_private` nor `is_global`
  (`is_global` is `is_private`-opposite except for that range).
- IPv4 `192.88.99.0/24` is `is_global=True` and `is_private=False` in 3.12.3.
- IPv6 documentation prefix `2001:db8::/32` is `is_private=True`,
  `is_global=False`.
- IPv6 `fec0::/10` is `is_site_local=True`, `is_private=False`,
  `is_global=True` in 3.12.3 (deprecated site-local range is not in
  `_private_networks`).
- IPv6 `2001:1::1`, `2001:1::2`, `2001:3::/32`, `2001:4:112::/48`,
  `2001:20::/28`, `2001:30::/28` are exceptions to `2001::/23` private and are
  reported global.
- IPv4-mapped IPv6 addresses (`::ffff:0:0/96`) delegate `is_private` /
  `is_global` to the embedded IPv4 semantics.
- Network `strict=True` rejects host bits (`ValueError` in CPython); non-strict
  masks the address down to the network address.
- IPv4 network masks may be given as dotted-quad netmask or hostmask text;
  IPv6 masks only accept an integer or decimal-digit prefix string.
- `hosts()`: IPv4 yields `network+1 .. broadcast-1` except `/31` yields both
  addresses and `/32` yields the single address; IPv6 yields
  `network+1 .. broadcast` except `/127` yields both and `/128` yields one.
- `subnets()`: default doubles the prefix; `new_prefix < prefixlen` is an
  error; `new_prefix == prefixlen` yields the network itself; `/32` or `/128`
  yields itself; `new_prefixlen > max_prefixlen` errors.
- `supernet()`: default shortens by one; `/0` returns itself; `new_prefix >
  prefixlen` errors; a prefix below zero errors.
- `address_exclude()` yields networks in CPython's order (largest remaining
  block first); excluding the network itself yields nothing; excluding a
  network not contained raises.
- `summarize_address_range()` splits into minimal aligned CIDR blocks;
  reversed bounds raise; mixed families raise `TypeError`.
- `collapse_addresses()` sorts, removes duplicates and merges adjacent/overlapping
  networks; mixed IPv4+IPv6 collections raise `TypeError`; empty input yields
  empty output.
