# Compatibility matrix — `mojo_ipaddress` v0.1.0 (implemented in Phase 2)

Oracle: CPython 3.12.3 (`/usr/bin/python3.12`, `/usr/lib/python3.12/ipaddress.py`).
All "CPython behaviour" entries below are recorded facts from
[`../probes/`](../probes/cpython_api.json) (`cpython_api.json`,
`ipv4_results.json`, `ipv6_results.json`, `network_results.json`,
`interface_results.json`, `utility_results.json`, `errors.json`), not
assumptions. The "Implemented Mojo v0.1.0" column describes the Phase 2
implementation; see [`PHASE_2_REPORT.md`](PHASE_2_REPORT.md).

Status legend: **Match** — intended to reproduce CPython output/behaviour;
**Typed deviation** — intentional API-shape difference documented in
[`API_SCOPE.md`](API_SCOPE.md) §5; **Deferred** — not in v0.1.0; **Excluded** —
not planned; **CPython quirk** — CPython behaviour that PyroMojo deliberately
does not reproduce.

## 1. Core features

| Feature | CPython 3.12.3 behaviour (recorded) | Implemented Mojo v0.1.0 | Status |
|---|---|---|---|
| IPv4 parsing | strict dotted-quad; leading-zero octets rejected (`192.168.001.010` → `AddressValueError`); exactly 4 non-empty decimal octets; no whitespace/sign/hex | `IPv4Address(text: String) raises`, same accept/reject rules; `value:` errors | Match |
| IPv6 parsing | 8 groups, `::` at most once, leading-zero omission, case-insensitive hex, embedded IPv4 suffix, `%scope`; rejects `1::2::3`, `:::`, `1:2:3:4:5:6:7`, `:1:2:3:4:5:6:7`, `2001:db8::g`, whitespace | `IPv6Address(text: String) raises`, same algorithm and accept/reject set; `value:` errors | Match |
| Integer input | `IPv4Address(16909060)`; `IPv6Address(1)`; out-of-range/negative raise `AddressValueError` | typed overloads `IPv4Address(UInt32)` / `IPv6Address(UInt128)`; out-of-range unrepresentable | Typed deviation |
| Packed input | `bytes` length 4/16; wrong length raises `AddressValueError` | `Span[UInt8, _]` length 4/16; wrong length raises `length:` | Typed deviation |
| CIDR parsing | `address/prefix`, `address/netmask`, `address/hostmask` for IPv4; prefix only for IPv6 | `IPv4Network(text, strict)` / `IPv6Network(text, strict)` with the same mask rules | Match |
| Strict network mode | `IPv4Network("192.168.1.10/24")` → `ValueError: ... has host bits set`; `strict=False` masks to `192.168.1.0/24` | raises `value: ... has host bits set`; `strict=False` masks | Match |
| Address comparison | value ordering; `IPv4Address < IPv6Address` raises `TypeError`; `addr == "1.2.3.4"` is `False` | typed `Comparable`/`Equatable`; cross-family not expressible; `IPAddress` orders by `(version, value, scope)` | Typed deviation |
| Scope equality | `fe80::1%eth0 != fe80::1`, `!= fe80::1%2`; hashes differ | same (scope part of equality and hash) | Match |
| Scope ordering | `__lt__` ignores scope (`fe80::1%eth0 < fe80::1` is `False`, `>` is `True`) | total order: value, then unscoped < scoped, then scope text | Typed deviation (consistent order) |
| Scoped `exploded`/`reverse_pointer` | raise `AddressValueError: Only hex digits permitted in '1%eth0' ...` | format address value, ignore scope | CPython quirk |
| Address classification | 7 IPv4 / 8 IPv6 `is_*` properties, exact tables in §3 | methods `is_*()` with identical results | Match |
| Embedded IPv4 (`ipv4_mapped`, `sixtofour`, `teredo`) | `::ffff:c000:201` → `192.0.2.1`; `2002:c000:0201::` → `192.0.2.1`; `2001::1` → teredo `(0.0.0.0, 255.255.254)` | typed accessors returning `Optional[IPv4Address]` / `Optional[TeredoInfo]` | Match (typed) |
| Network containment | `addr in net` true; `"str" in net` / `int in net` raise `AttributeError`; `net2 in net1` returns `False` | `contains(addr)` and `__contains__(addr)`; network containment via `subnet_of()`; other types rejected by the compiler | Typed deviation |
| Subnet generation | `subnets(new_prefix=26)` yields 4 `/26`; default halves prefix; `new_prefix < prefix` → `ValueError: new prefix must be longer`; `> max` → `ValueError: prefix length diff ... invalid` | iterable cursor `subnets()` / `subnets(new_prefix)`; same results and error categories (`prefix:`) | Match (cursor) |
| Supernet calculation | `supernet()` → previous prefix; `/0` returns self; `new_prefix > prefixlen` → `ValueError: new prefix must be shorter` | `supernet()` / `supernet(new_prefix)`; same results | Match |
| Address exclusion | yields remaining networks in CPython order; not-contained → `ValueError: ... not contained in ...`; excluding self → empty | `address_exclude(other) raises -> List[...]` same order and `range:` error | Match |
| Overlap detection | `overlaps()` true when either endpoint of one lies in the other; mixed family returns `False` | `overlaps(other)` same for same-family typed networks | Match |
| Subnet/supernet relations | `subnet_of`/`supernet_of`; mixed family raises `TypeError` | typed same-family `subnet_of`/`supernet_of` returning `Bool`; cross-family concrete types are not comparable at compile time | Match (typed) |
| Network comparison | ordering by `(network_address, netmask)`; `==` by version/network/netmask; mixed family `<` raises `TypeError` | `Comparable`/`Equatable` on typed networks; `IPNetwork` orders family-first | Match (typed) |
| Interface construction | address + prefix/netmask/hostmask; bare address → `/32` or `/128`; non-contiguous mask raises `NetmaskValueError` | `IPv4Interface(text)` / `IPv4Interface(address, prefix)`; same for IPv6 with `%scope`; bare address → `/32` or `/128` | Match |
| Scoped interface accessors | `IPv6Interface("fe80::1%eth0/64")`: `str`/`compressed` keep scope; `ip`, `with_prefixlen`, `with_netmask`, `with_hostmask`, `network`, `exploded` drop it | `to_string()`, `compressed()`, `with_prefixlen()`, `with_netmask()`, `with_hostmask()`, `ip()` retain scope; `network()`, `exploded()`, `reverse_pointer()` drop it | Typed deviation |
| Interface fields | `ip`, `network`, `netmask`, `hostmask`, `with_prefixlen`, `with_netmask`, `with_hostmask`, `compressed`, `exploded` | methods with same values (scope retained in strings per §4 note) | Match |
| Reverse DNS | IPv4 `4.3.2.1.in-addr.arpa`; IPv6 32-nibble `.ip6.arpa`; network/interface variants append the prefix to the first label (3.12.3 quirk) | address forms match; network/interface `reverse_pointer()` formats the address value and ignores prefix/scope | CPython quirk (documented deviation) |
| Address summarization | `summarize_address_range(first, last)` yields minimal CIDR blocks; reversed → `ValueError: last IP address must be greater than first`; mixed family → `TypeError` | per-family overloads returning `List[...]`; same output and `range:` error | Match |
| Network collapsing | sorts input, deduplicates, merges adjacent/overlapping; mixed IPv4+IPv6 → `TypeError`; empty → empty | per-family overloads returning sorted `List[...]`; same output | Match |
| Mixed-type sorting | `get_mixed_type_key` returns `(version, ...)` tuples | not provided; `IPAddress`/`IPNetwork`/`IPInterface` order family-first | Deferred |
| Address iteration / indexing | `for addr in net`, `net[n]` | not implemented; derive from `network_address()` + `num_addresses()` | Deferred |
| `compare_networks` | −1/0/1 method | not provided; use `Comparable` | Excluded |
| Python `repr()` | `IPv4Address('1.2.3.4')` etc. | `Writable`/`to_string()`; no Python-style repr | Excluded |
| Python exceptions | `AddressValueError`, `NetmaskValueError`, `ValueError`, `TypeError` | `Error` with prefixes (`value`, `prefix`, `length`, `range`; `family` and `size` reserved unused) | Typed deviation |

## 2. Recorded IPv4 / IPv6 behaviour baseline

### 2.1 IPv4 parsing (`ipv4_results.json`, 92 cases)

Accepted: `192.168.1.1`, `0.0.0.0`, `255.255.255.255`, integer `0`,
`16909060`, `4294967295`, `bytes` of length 4, `bool` (as int 0/1 — **not**
reproduced; typed API has no bool→int conversion).

Rejected with `AddressValueError`: leading-zero octets (`192.168.001.010`,
`01.02.03.004`, `1.2.3.04`), wrong octet counts (`192.168.1`, `1.2.3.4.5`,
`0`, `16909060` as text, `4294967296`), empty octets (`1..2.3`, `1.2.3.`,
`.1.2.3`), out-of-range octets (`256.0.0.1`, `1.2.3.256`), signs/whitespace/
hex/scientific (`-1.2.3.4`, `+1.2.3.4`, `" 1.2.3.4"`, `"1.2.3.4 "`, `"1.2.3.4\n"`,
`1.2.3.0x10`, `0x01020304`, `1e2.2.3.4`), embedded slash (`192.168.1.1/24`),
empty string, `abc`, `None`, negative/oversized ints, bytes of wrong length.

### 2.2 IPv6 parsing and formatting (`ipv6_results.json`, 91 cases)

Accepted: `::`, `::1`, full/expanded/uppercase forms, scoped
`fe80::1%eth0` and `fe80::1%2`, embedded IPv4 (`::ffff:192.0.2.1`,
`::192.0.2.1`, `1:2:3:4:5:6:192.0.2.1`), integer and 16-byte packed inputs.

Rejected: empty scope (`fe80::1%`), double scope/percent (`fe80::1%eth0%1`,
`fe80::1%%`), multiple `::` (`1::2::3`), wrong group counts
(`1:2:3:4:5:6:7:8:9`, `1:2:3:4:5:6:7`, `1:2:3:4:5:6:7:8:`),
leading single colon (`:1:2:3:4:5:6:7`), `:::`, `:`, empty string, whitespace
(`" "`, `"2001:db8::1 "`), invalid hex (`2001:db8::g`), slash forms, wrong
packed lengths, out-of-range integers.

Compression (matches RFC 5952 longest-zero-run, first-longest wins, no
compression of a single zero group): e.g. `1:0:0:1:0:0:0:1` → `1:0:0:1::1`,
`2001:db8:0:0:1:0:0:1` → `2001:db8::1:0:0:1`, `1:0:1:0:1:0:1:0` unchanged,
`1:0:0:0:0:0:0:0` → `1::`.

### 2.3 Network boundaries (`network_results.json`)

Recorded IPv4 network boundary fields for `/0`, `/1`, `/8`, `/16`, `/24`,
`/30`, `/31`, `/32` (e.g. `/0`: netmask `0.0.0.0`, hostmask `255.255.255.255`,
`num_addresses = 4294967296`; `/31` hosts = both addresses; `/32` hosts =
single address). IPv6 boundary fields for `/0`, `/32`, `/48`, `/64`, `/96`,
`/127`, `/128` (e.g. `2001:db8::/32`: netmask `ffff:ffff::`, hostmask
`::ffff:ffff:ffff:ffff:ffff:ffff`, `num_addresses = 79228162514264337593543950336`;
`/127` hosts = both addresses; `/128` hosts = one address).

Network `reverse_pointer` in 3.12.3 includes the prefix inside the label:
`192.168.1.0/24` → `0/24.1.168.192.in-addr.arpa`,
`2001:db8::/32` → `2.3./.0.0...ip6.arpa`. Address `reverse_pointer` is the
standard RFC 3596 form. PyroMojo will implement the standard address form and
the recorded network/interface forms (they are deterministic), documenting the
CPython quirk.

## 3. Classification tables (CPython 3.12.3)

### 3.1 IPv4 (`cpython_api.json` → `classification_tables.IPv4Constants`)

`_private_networks`: `0.0.0.0/8`, `10.0.0.0/8`, `127.0.0.0/8`,
`169.254.0.0/16`, `172.16.0.0/12`, `192.0.0.0/24`, `192.0.0.170/31`,
`192.0.2.0/24`, `192.168.0.0/16`, `198.18.0.0/15`, `198.51.100.0/24`,
`203.0.113.0/24`, `240.0.0.0/4`, `255.255.255.255/32`.
`_private_networks_exceptions`: `192.0.0.9/32`, `192.0.0.10/32`.
`_public_network`: `100.64.0.0/10`.
`_reserved_network`: `240.0.0.0/4`.
`_linklocal_network`: `169.254.0.0/16`.
`_loopback_network`: `127.0.0.0/8`.
`_multicast_network`: `224.0.0.0/4`.
`_unspecified_address`: `0.0.0.0/32`.

Recorded sample: `0.0.0.0` private+unspecified; `100.64.0.1` neither private
nor global; `100.128.0.0` global; `169.254.0.1` private+link-local;
`192.0.0.1` private; `192.0.0.9`/`192.0.0.10` private-exception handling;
`192.0.2.1` private; `192.88.99.1` global; `198.18.0.1` private;
`224.0.0.1` multicast+global; `240.0.0.1` private+reserved;
`255.255.255.255` private+reserved.

### 3.2 IPv6 (`cpython_api.json` → `classification_tables.IPv6Constants`)

`_private_networks`: `::1/128`, `::/128`, `::ffff:0:0/96`, `64:ff9b:1::/48`,
`100::/64`, `2001::/23`, `2001:db8::/32`, `2002::/16`, `fc00::/7`,
`fe80::/10`.
`_private_networks_exceptions`: `2001:1::1/128`, `2001:1::2/128`,
`2001:3::/32`, `2001:4:112::/48`, `2001:20::/28`, `2001:30::/28`.
`_reserved_networks`: `::/8`, `100::/8`, `200::/7`, `400::/6`, `800::/5`,
`1000::/4`, `4000::/3`, `6000::/3`, `8000::/3`, `a000::/3`, `c000::/3`,
`e000::/4`, `f000::/5`, `f800::/6`, `fe00::/9`.
`_linklocal_network`: `fe80::/10`; `_multicast_network`: `ff00::/8`;
`_sitelocal_network`: `fec0::/10`.

Recorded sample: `::` private+reserved+unspecified; `::1`
private+reserved+loopback; `fe80::1` private+link-local; `fc00::1` private;
`fec0::1` site-local, **not** private, global; `ff02::1` multicast+global;
`2001:db8::1` private; `2001:4860:4860::8888` global; `::ffff:192.0.2.1`
private+reserved, `ipv4_mapped=192.0.2.1`; `::ffff:10.0.0.1` private+reserved;
`2002::1` private; `2002:c000:0201::` private, `sixtofour=192.0.2.1`; `100::1`
private+reserved; `64:ff9b::1` global+reserved; `64:ff9b:1::1` private+reserved;
`2001:1::1`, `2001:3::1`, `2001:20::1` global; `2001::1` private,
teredo `(0.0.0.0, 255.255.254)`.

> The tables above are the reference data encoded by `classification.mojo`.
> They are version-specific to CPython 3.12.3 and its bundled IANA registry
> data; they are not a network security policy (see
> [`SECURITY_ANALYSIS.md`](SECURITY_ANALYSIS.md)).

## 4. Interface and utility baselines

- Interface fields recorded for `192.168.1.10/24`, its netmask/hostmask forms,
  bare address (`/32`), `2001:db8::1/64`, `fe80::1%eth0/64`
  (`interface_results.json`).
- `IPv4Interface("192.168.1.10/24") == IPv4Address("192.168.1.10")` → `False`;
  `IPv4Interface("192.168.1.10/24") == IPv4Interface("192.168.1.10/32")` →
  `False`; `<` compares network then address.
- Utility results recorded in `utility_results.json`: `summarize_address_range`
  (single address → `/32`, `192.168.1.0..255` → `/24`, `192.168.1.5..10` →
  four blocks, full IPv4 range → single `/0`, IPv6 `2001:db8::..ff` → `/120`,
  reversed → error, mixed family → `TypeError`);
  `collapse_addresses` (adjacent → `/24`, overlap/duplicate/nested → outer
  network, unsorted → sorted output, non-contiguous preserved, IPv6 works,
  mixed → `TypeError`, empty → empty); `v4_int_to_packed`/`v6_int_to_packed`
  endianness and out-of-range errors.
- `IPv6Interface("fe80::1%eth0/64")`: `str` includes scope
  (`fe80::1%eth0/64`), `with_prefixlen` drops it (`fe80::1/64`), `ip` drops it
  (`fe80::1`), `network` drops it (`fe80::/64`), `compressed` includes scope
  (`fe80::1%eth0/64`), `exploded` uses the unscoped address. PyroMojo keeps
  scope in `to_string()`, `compressed()`, `with_prefixlen()`, `with_netmask()`,
  `with_hostmask()` and `ip()`, and drops it in `network()`, `exploded()` and
  `reverse_pointer()`; see [`API_SCOPE.md`](API_SCOPE.md) §5.
- **Clarification (scoped IPv6 network/interface scope):** PyroMojo's
  `IPv6Network` drops a `%scope` suffix when a network embeds an address, so
  network strings, `network_address()`, `with_*()`, equality, hashing and
  `IPv6Interface.network()` never carry a scope. CPython 3.12.3 preserves the
  scope in `IPv6Network` text/`network_address` only when the input address has
  no host bits (and in `IPv6Interface.network()` only when the interface address
  is exactly the network address); otherwise CPython also drops it. This
  follows the Phase 2 architecture decision that network values do not retain
  scope and was verified by the Phase 3 differential suite (`scoped_network`
  and `scoped_interface` groups against unscoped CPython reference results).
- **Clarification (`IPv4Interface.is_unspecified`):** PyroMojo delegates
  `IPv4Interface.is_unspecified()` to the address value, so a `0.0.0.0`
  interface reports unspecified. CPython 3.12.3 returns `False` for every
  `IPv4Interface` because its implementation compares equality with an
  `IPv4Address`, and `IPv4Interface.__eq__` is `False` against a plain address.
  The Phase 3 differential suite records this CPython equality quirk as a
  documented deviation (`interface_parse`/`factory_interface` flag comparison).

## 5. Error behaviour comparison

| Trigger | CPython 3.12.3 (recorded) | PyroMojo plan |
|---|---|---|
| Invalid IPv4 text | `AddressValueError` | `Error("value: ...")` |
| Invalid IPv6 text | `AddressValueError` | `Error("value: ...")` |
| Empty scope / duplicate `%` | `AddressValueError: Invalid IPv6 address: ...` | `Error("value: invalid IPv6 scope identifier")` |
| Host bits set (strict) | `ValueError: <cidr> has host bits set` | `Error("value: <cidr> has host bits set")` |
| Invalid prefix length / netmask / hostmask | `NetmaskValueError` (subnets/supernet use `ValueError`) | `Error("prefix: ...")` |
| Wrong packed length | `AddressValueError` (length in message) | `Error("length: packed IPv4 address must be 4 bytes")` / 16 for IPv6 |
| Mixed address families | `TypeError: X and Y are not of the same version` | compile-time rejection for concrete types; tagged wrappers order family-first and never raise (the `family:` prefix is reserved but unused) |
| Reversed summarize range | `ValueError: last IP address must be greater than first` | `Error("range: last IP address must be greater than first")` |
| Excluded network not contained | `ValueError: X not contained in Y` | `Error("range: X not contained in Y")` |
| Subnet/supernet invalid prefix | `ValueError` | `Error("prefix: ...")` |
| `collapse_addresses` mixed list | `TypeError` | typed `List[IPv4Network]` vs `List[IPv6Network]` overloads; tagged mixed list rejected by type |
| `contains` with non-address | `AttributeError: 'str' object has no attribute '_version'` | impossible by type (compiler rejects `"str" in network`) |
| Integer out of family range | `AddressValueError` / `ValueError` | impossible by type (`UInt32` / `UInt128`) |

All 53 recorded error cases are in
[`../probes/errors.json`](../probes/errors.json) (15 categories).

## 6. Deferred and excluded summary

- **Deferred:** `get_mixed_type_key`; full-address iteration and `net[n]`
  indexing; `return_scope`-style optional refinements; performance-oriented
  caching (`lru_cache`) and prefix/netmask micro-optimisations.
- **Excluded:** `compare_networks`; Python `repr()`/`__reduce__`/pickle;
  Python buffer protocol and `__int__`/`__index__`; Python exception classes;
  `functools`-style helpers; internal `_Base*` classes; host-dependent
  behaviour (none exists in `ipaddress`).

## 7. Phase 2 verification status

- Native Mojo tests: 61 test functions across 9 executables, all passing;
  they embed expectations recorded from CPython 3.12.3.
- Python smoke tests: 7 tests passing through the framed native CLI.
- Development-time fixture sanity check (not the Phase 3 differential suite):
  126 checks replaying recorded CPython fixture values through the native CLI
  matched 124 exactly; the 2 differences are the documented
  `IPv6Interface.with_netmask`/`with_hostmask` scope-retention deviations.
- Phase 3 differential validation is recorded separately in
  [`PHASE_3_REPORT.md`](PHASE_3_REPORT.md) and
  `../tests/python/differential/results.json`.
- Full CPython differential validation, randomized testing, and official
  vector suites are Phase 3 work and have not been run or claimed here.
