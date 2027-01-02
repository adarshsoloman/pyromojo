# Architecture — `mojo_ipaddress` v0.1.0 (implemented in Phase 2)

Architecture document updated in Phase 2 to match the implemented native
package. The Phase 1 design record remains in [`PHASE_1_REPORT.md`](PHASE_1_REPORT.md);
the implementation record is in [`PHASE_2_REPORT.md`](PHASE_2_REPORT.md).
Capability evidence is in
[`../probes/results/mojo_probe_results.json`](../probes/results/mojo_probe_results.json).

## 1. Design principles

1. **Typed, value-semantic types** — IPv4 and IPv6 are separate structs with
   integer payloads; no `Any`, no dynamic dispatch, no Python runtime calls.
2. **Fixed-width arithmetic** — IPv4 uses `UInt32`, IPv6 uses `UInt128`; all
   shifts are guarded, all masks are width-checked.
3. **No borrowed input retention** — parsers copy what they need (scope strings
   are owned `String`); returned values own their storage.
4. **Deterministic errors** — invalid input raises `Error("prefix: message")`;
   no implementation-specific runtime failures leak to callers.
5. **CPython 3.12.3 behavioural reference** — parsing, formatting, containment,
   enumeration order, and classification tables follow the recorded oracle, with
   the intentional deviations listed in [`API_SCOPE.md`](API_SCOPE.md) §5.
6. **No external runtime dependency** — no FFI, no libc/OpenSSL, no `hashlib`.

## 2. Address representations

### 2.1 IPv4

`UInt32` holding the network-byte-order value as an integer
(`192.168.1.10` → `0xC0A8010A`). This matches CPython's integer representation
and makes masking, containment, and integer conversion trivial.

### 2.2 IPv6 — options evaluated

| Option | Representation | Arithmetic | Comparison | Prefix masking | Parsing | Formatting | Ownership | Mojo 1.2.0 support |
|---|---|---|---|---|---|---|---|---|
| **A** | `UInt128` (+ `Optional[String]` scope) | native `UInt128` shift/mask/compare | single `<` | `value & mask(prefix)` | group assembly by shifts | extract 8 groups by shifts | copyable scalar + optional string | **verified** |
| B | `high: UInt64`, `low: UInt64` | every op needs hi/lo carry logic | two-word compare | two masks | two-word assembly | hi/lo group extraction | copyable pair | available, but reimplements what A provides |
| C | `StaticTuple[UInt8, 16]` | none; convert to int for every op | loop compare | byte masks | byte stores | byte loops | `StaticTuple` is a trivial register type in 1.2.0 | available, but awkward (`Span` conversion / interior-ref issues observed in `probe_packing`) |

**Recommendation: Option A — single `UInt128` plus an owned optional scope
string.**

Evidence from `probe_int_widths` (Mojo 1.2.0):

- `UInt128` literal, `~0`, `>>`, `<<`, `&`, `|`, `-`, `+` and cross-width
  conversions (`UInt64(UInt128)` and `UInt128(UInt64)`) compile and produce
  exact results (`u128_max: 340282366920938463463374607431768211455`,
  `rebuilt_eq: True`).
- `shift64: 18446744073709551615` and `mask_127: 1` are correct.
- **Hazard:** `u128 >> UInt128(128)` is not zero and is **not stable across
  runs** (two runs produced `140734719170536` and `140724155712248`). Therefore
  all variable shifts must be guarded: `shr128(value, count)` returns `value`
  for `count <= 0`, `0` for `count >= 128`, otherwise `value >> UInt128(count)`.
  `probe_int_widths` records the guarded helper.
- Formatting a `UInt128` with `String(value)` works (`str_u128` probe), and
  canonical IPv6 formatting is done manually from the 8 groups using a
  hex-digit table (`probe_packing` verifies `format_hex16` and `parse_hex_group`
  round-trips).
- `UInt256` is also available and represents `2**128` exactly
  (`u256_two_pow_128: 340282366920938463463374607431768211456`), which is why
  `IPv6Network.num_addresses()` returns `UInt256`.

`StaticTuple` copy isolation and fixed-size storage were verified
(`probe_storage_types`), so fixed-size `StaticTuple` tables (hex digits,
classification nets) are used for constants, but the address payload is a
`UInt128` scalar, not a byte tuple.

Teredo/6to4/mapped extraction is bit-slicing on the same `UInt128`, so no extra
representation is needed.

### 2.3 Scope identifiers

`IPv6Address` stores `var _scope_id: Optional[String]`, default `None`. The
string is parsed from the text suffix after the first `%` and copied into owned
storage. `Optional[String]` and `Writable` formatting were verified in
`probe_writable_optional` (`has_scope: False True`, `scope_len: 4`).

Network and interface values drop scope when they embed an address, matching
CPython: `IPv6Network("fe80::1%eth0/64", strict=False)` has network address
`fe80::/64`; `IPv6Interface("fe80::1%eth0/64").network()` is `fe80::/64`, while
the interface address keeps its scope for `to_string()`/`scope_id()`.

## 3. Public type graph and ownership

```text
IPv4Address   { _value: UInt32 }                        Copyable, Movable,
IPv6Address   { _value: UInt128, _scope_id: Optional[String] }   Equatable,
                                                        Comparable, Hashable,
                                                        Writable

IPv4Network   { _address: IPv4Address, _prefixlen: Int }
IPv6Network   { _address: IPv6Address, _prefixlen: Int }

IPv4Interface { _address: IPv4Address, _prefixlen: Int }
IPv6Interface { _address: IPv6Address, _prefixlen: Int }

IPAddress     { _version: Int, _v4: IPv4Address, _v6: IPv6Address }
IPNetwork     { _version: Int, _v4: IPv4Network, _v6: IPv6Network }
IPInterface   { _version: Int, _v4: IPv4Interface, _v6: IPv6Interface }

IPv4HostCursor   { _current: UInt64, _end: UInt64, _done: Bool }
IPv4SubnetCursor { _current: UInt64, _step: UInt64, _remaining: UInt64, _prefix: Int }
IPv6HostCursor   { _current: UInt256, _end: UInt256, _done: Bool }
IPv6SubnetCursor { _current: UInt256, _step: UInt256, _remaining: UInt256, _prefix: Int }
```

Notes:

- All public types are `Copyable, Movable` with owned fields only. Mojo's
  `copy()` produces an independent value; no shared interior references exist.
- `IPv4Address` could conform to `ImplicitlyCopyable` (`probe_hashable_ordering`
  verified that for trivial structs), but `IPv6Address` carries an owned
  `Optional[String]`, so all public types use the uniform explicit `.copy()`
  convention instead.
- `Equatable`, `Comparable`, `Hashable` and `Writable` all verified as
  implementable traits in Mojo 1.2.0 (`probe_hashable_ordering`,
  `probe_writable_optional`, `probe_struct_api`). `Comparable` provides `<`,
  `<=`, `>`, `>=` and `!=` automatically (`ops: True True False False False True`).
- `Hashable` hashes are deterministic and **not** Python's salted hashes.
- `Writable` makes `String(address)` and `print(address)` work; the concrete
  `to_string()` methods return owned `String` values and are what other code
  should call.

## 4. Module layout

```text
libraries/ipaddress/
├── mojo/
│   └── mojo_ipaddress/
│       ├── __init__.mojo        # public exports, ip_address/ip_network/ip_interface
│       ├── common.mojo          # constants, masks, checked arithmetic, hex tables
│       ├── parsing.mojo         # IPv4/IPv6 text parsers, CIDR/mask splitting
│       ├── classification.mojo  # CPython 3.12.3 classification tables and predicates
│       ├── ipv4.mojo            # IPv4Address
│       ├── ipv6.mojo            # IPv6Address, TeredoInfo
│       ├── address.mojo         # family-tagged IPAddress wrapper
│       ├── network.mojo         # IPv4Network, IPv6Network, IPNetwork, cursors
│       ├── interface.mojo       # IPv4Interface, IPv6Interface, IPInterface
│       └── utilities.mojo       # summarize/collapse/packed helpers
├── probes/                      # Phase 1 reconnaissance artifacts (JSON)
├── scripts/                     # Phase 1 probe/validation scripts
└── docs/                        # this directory
```

Tests (`tests/mojo/`, `tests/python/`) and benchmarks (`benchmarks/`) are
created in later phases; the directories exist as Phase 1 scaffolds only.

### 4.1 Responsibilities

| Module | Responsibility | Depends on |
|---|---|---|
| `common.mojo` | `IPV4LENGTH`, `IPV6LENGTH`, family tags, prefix mask builders (`v4_mask`, `v6_mask`, host masks, `v4_mask_to_prefix`), guarded shifts (`shr32`, `shl32`, `shr128`, `shl128`, `shl256`), ASCII/hex/decimal formatting helpers, byte packing/unpacking helpers, prefix validators, string slice/copy helpers | std only |
| `parsing.mojo` | `ParsedIPv6` (value + scope), `CidrParts`, `parse_ipv4(text) -> UInt32`, `parse_ipv6(text) -> ParsedIPv6`, `split_cidr`, `parse_prefix_length`, `parse_ipv4_mask_prefix`, `parse_ipv6_mask_prefix`; never touches address structs | `common` |
| `classification.mojo` | Parallel `StaticTuple` value/prefix tables from CPython 3.12.3; predicates `ipv4_is_*` on `UInt32`, `ipv6_is_*` on `UInt128`; network-level `ipv4_network_is_private/is_global`, `ipv6_network_is_private/is_global`; IPv4-mapped delegation rule | `common` |
| `ipv4.mojo` | `IPv4Address`: constructors, `to_int`, `packed`, string forms, `reverse_pointer`, classification delegation, ordering/hashing, `Writable` | `common`, `parsing`, `classification` |
| `ipv6.mojo` | `IPv6Address`, `TeredoInfo`: constructors (scope aware), compression/explosion, `reverse_pointer`, embedded-IPv4 accessors, classification delegation, scope-aware equality/order/hash, `Writable` | `common`, `parsing`, `classification`, `ipv4` |
| `address.mojo` | `IPAddress` family-tagged wrapper and dispatch for the `ip_address()` factory | `common`, `ipv4`, `ipv6` |
| `network.mojo` | `IPv4Network`, `IPv6Network` (construction with `strict`/mask rules, fields, `hosts()`, `subnets()`, `supernet()`, `address_exclude()`, `overlaps()`, `subnet_of()`, `supernet_of()`, `contains()`/`__contains__`, classification, formatting), host/subnet cursors, `IPNetwork` | `common`, `parsing`, `classification`, `ipv4`, `ipv6`, `address` |
| `interface.mojo` | `IPv4Interface`, `IPv6Interface` (address + prefix, network derivation, fields, formatting, comparison) and `IPInterface` | `common`, `parsing`, `ipv4`, `ipv6`, `network`, `address` |
| `utilities.mojo` | `summarize_address_range`, `collapse_addresses`, `v4_int_to_packed`, `v6_int_to_packed`, iterative bottom-up merge sort helpers | `common`, `ipv4`, `ipv6`, `network` |
| `__init__.mojo` | Re-exports; `ip_address`, `ip_network`, `ip_interface` (text and typed overloads) | all of the above |

### 4.3 Implementation notes (Phase 2)

- **Tables as parallel `StaticTuple`s.** Mojo 1.2.0 `StaticTuple` elements must
  be `RegisterPassable & ImplicitlyCopyable & Deinitable`, so a struct element
  type is rejected. `classification.mojo` therefore stores each table as a pair
  of primitive tuples (`StaticTuple[UInt32, N]` values + `StaticTuple[Int, N]`
  prefixes, and the `UInt128` equivalents).
- **Non-raising string formatting.** `String(from_utf8=Span(...))` is `raises`
  in Mojo 1.2.0. All formatting methods build ASCII-only `List[UInt8]` buffers
  and convert with the non-raising `String(unsafe_from_utf8=Span(buffer))`, so
  `to_string`/`compressed`/`exploded`/`reverse_pointer`/`with_*` are
  non-raising. Only ASCII digits, hex letters, `.`, `:`, `/`, `%`, `-` and `_`
  are ever appended.
- **Non-implicitly-copyable structs.** Public types conform to
  `Copyable, Movable` but not `ImplicitlyCopyable` (IPv6 types own an
  `Optional[String]` scope), so value copies are explicit `.copy()` / move `^`.
- **Internal validated constructors.** `IPv4Network`/`IPv6Network` expose a
  keyword-only `_raw_value`/`_raw_prefix` constructor used by module helpers
  (`_make_v4_network`, `_make_v6_network`) after validation; public constructors
  route through `_build_v4_network`/`_build_v6_network`.
- **Cursors.** `IPv4HostCursor`/`IPv6HostCursor` iterate inclusive
  `[start, end]` ranges; IPv6 cursors use `UInt256` so `/0` ranges cannot
  overflow. Subnet cursors carry `current`, `step`, `remaining`, `prefix`.
  `__iter__` returns a copy and `__next__` raises `StopIteration`.
- **Sorting.** `collapse_addresses` uses an iterative bottom-up merge sort (no
  recursion), then nested-network removal and repeated adjacent-sibling merge
  passes.
- **No `@property`.** Mojo 1.2.0 has no `@property`; accessors are methods.

### 4.2 Dependency direction

```text
std
 └── common
      ├── parsing
      ├── classification
      ├── ipv4  ←──────────────┐
      │     ↑                  │
      │     └── ipv6 ──────────┤
      │            ↑           │
      ├── address ─┘           │
      ├── network ←────────────┤
      ├── interface ←──────────┤ (interface → network, ipv4, ipv6)
      └── utilities ←──────────┘ (utilities → network, ipv4, ipv6)
                        __init__ → everything (re-export only)
```

- `ipv6 → ipv4` is the only cross-family dependency (for `ipv4_mapped`,
  `sixtofour`, `teredo` and mapped-address classification).
- `parsing` and `classification` are leaves below the address structs, so there
  is no import cycle: parsers return raw integers and scope, not objects.
- `network`/`interface`/`utilities` depend on address modules; address modules
  never depend on networks. Classification tables live in `classification` as
  raw `(network, prefix)` entries instead of `IPv4Network` objects, which is
  what keeps `classification` a leaf (CPython builds `IPv4Network` objects,
  which Mojo cannot do without a cycle).

## 5. Parsing architecture

### 5.1 Shared text splitting (CIDR)

`_split_optional_netmask` in CPython splits on `/` and rejects more than one
separator. Mojo equivalent `split_cidr(text: String) raises -> (String, Optional[String])`
returns owned copies, rejects `> 1` slash with `value: only one '/' permitted`.

For address constructors (`IPv4Address(text)`), a `/` anywhere is rejected with
`value: unexpected '/'` (recorded as `AddressValueError` in CPython).

### 5.2 IPv4 parser

`parse_ipv4(text: String) raises -> UInt32`:

1. Reject empty text (`value: address cannot be empty`).
2. Reject `/` (`value: unexpected '/'`).
3. Scan bytes, splitting on `.`:
   - exactly 4 components; otherwise `value: expected 4 octets`;
   - each component non-empty (`value: empty octet`) and 1–3 ASCII digits
     (`value: only decimal digits permitted`);
   - leading zero when length > 1 → `value: leading zeros are not permitted`
     (CPython 3.12.3 rejects `192.168.001.010`);
   - value 0–255, otherwise `value: octet out of range`.
4. Accumulate `(acc << 8) | octet` in `UInt32` with bounded intermediate values
   (at most 3 digits before range check), so no overflow is possible.

`probe_packing` demonstrates the byte-scanning parser, formatting, and error
rejection in Mojo 1.2.0 (`parse_v4: 3232235786 format: 192.168.1.10 roundtrip:
True`, `rejected: 2`). The production parser adds the leading-zero and
error-message rules above.

### 5.3 IPv6 parser

`parse_ipv6(text: String) raises -> ParsedIPv6` where
`ParsedIPv6 { value: UInt128, scope: Optional[String] }`. Algorithm mirrors
CPython 3.12.3 exactly:

1. Empty text → error.
2. Reject `/`.
3. Scope split: partition at first `%`. If a `%` exists, the suffix must be
   non-empty and must not contain another `%`; otherwise
   `value: invalid IPv6 address`. The suffix is copied to an owned `String`.
4. Split the address part on `:` into parts, preserving empty parts. Fewer than
   3 parts → `value: at least 3 parts expected`.
5. If the last part contains `.`, parse it with the IPv4 parser and replace it
   with two hex parts (upper/lower 16 bits), as CPython does. IPv4 errors are
   propagated with `value:`.
6. More than 9 parts → `value: at most 8 colons permitted`.
7. Find an empty part among the interior indices (`1 .. len-2`): more than one
   → `value: at most one '::' permitted`.
8. If an interior empty part exists (`::`):
   - `parts_hi = skip_index`, `parts_lo = len - skip_index - 1`;
   - an empty first part decrements `parts_hi`; if `parts_hi` is then non-zero
     → `value: leading ':' only permitted as part of '::'`;
   - an empty last part decrements `parts_lo`; if non-zero →
     `value: trailing ':' only permitted as part of '::'`;
   - `skipped = 8 - (parts_hi + parts_lo)`; if `skipped < 1` →
     `value: expected at most 7 other parts with '::'`.
9. Without `::`: exactly 8 parts; empty first/last rejected with the same
   leading/trailing messages.
10. Parse each part as 1–4 ASCII hex digits (`value: only hex digits permitted`,
    `value: at most 4 characters permitted`) accumulating
    `((acc << 16) | hextet)` in `UInt128`, with `skipped` zero groups inserted.

The parser never uses string replacement for `::`; it implements the same parts
algorithm as the oracle so malformed inputs such as `1::2::3`, `:::`, `:1:2:3:4:5:6:7`,
`1:2:3:4:5:6:7:8:`, `2001:db8::g` are rejected identically. Recorded accept/reject
results are in [`../probes/ipv6_results.json`](../probes/ipv6_results.json).

### 5.4 Prefix, netmask and hostmask parsing

- Prefix length string: all characters ASCII digits (no `+`, `-`, whitespace),
  non-empty, value `0..max_prefixlen`. Otherwise `prefix: invalid netmask`.
  Leading zeros in the prefix are accepted (`/024` → 24), matching CPython.
- IPv4 netmask/hostmask text: parse as an IPv4 address; if it is a contiguous
  run of 1 bits (netmask) → prefix length; else invert and retry (hostmask);
  `255.255.255.255` and `0.0.0.0` are netmasks (`/32`, `/0`). Non-contiguous →
  `prefix: invalid netmask`.
- IPv6 masks: only an integer/prefix-string is accepted (CPython rejects
  `ffff:ffff::` as a mask text; recorded in `errors.json`
  `invalid_netmask:v6_netmask_string`).
- Typed `IPv4Network(address, prefix)` checks `0 <= prefix <= 32` directly
  (`prefix:` error), avoiding string paths.

## 6. Formatting architecture

- **IPv4**: 4 octets from the `UInt32`, each 1–3 decimal digits, joined with
  `.` into an owned `List[UInt8]` then `String(from_utf8=Span(...))` (verified in
  `probe_packing`: `format_ipv4`).
- **IPv6 compressed**: extract 8 16-bit groups; format each as lowercase hex
  with no leading zeros; find the longest run of zero groups (length ≥ 2, first
  longest run wins, matching CPython `_compress_hextets`); replace with `::`.
  Append `%scope` if scoped.
- **IPv6 exploded**: 8 groups of exactly 4 lowercase hex digits joined by `:`;
  no `::` compression. Formatting ignores scope (documented deviation; see
  `API_SCOPE.md` §5 row 5).
- **`exploded`** for IPv4 equals the normal dotted string.
- **Reverse pointer**: IPv4 = reversed octets + `.in-addr.arpa`; IPv6 = 32
  reversed nibbles of the exploded form joined by `.` + `.ip6.arpa`
  (CPython: `exploded[::-1].replace(':', '')` then `.` between characters).
  IPv6 scope is ignored.
- **CIDR**: `"<network_address>/<prefix>"`, `with_netmask` =
  `"<network_address>/<netmask>"`, `with_hostmask` likewise. Interface strings
  use the interface address, retaining scope: `"fe80::1%eth0/64"`. CPython's
  `str(IPv6Interface)` includes scope while its `with_*` drop it; PyroMojo keeps
  scope consistently in `to_string()`, `compressed()`, `with_prefixlen()`,
  `with_netmask()` and `with_hostmask()` for interfaces, and drops it in
  `network()`, `exploded()` and `reverse_pointer()` (documented deviations; see
  `interface_results.json`).
- **Network/interface `reverse_pointer()`** formats the address value and
  ignores prefix/scope (CPython 3.12.3 embeds the prefix in the first label).
- **`Writable.write_to`** delegates to the same formatting helpers, so
  `String(x)` and `print(x)` match `to_string()`.

Formatting strings are assembled into owned `List[UInt8]` buffers and converted
with the non-raising `String(unsafe_from_utf8=Span(buffer))` (`common.ascii_from_buffer`).
Buffers only ever contain ASCII.

## 7. Network operations architecture

The `IPv4Network`/`IPv6Network` value is `{network_address, prefixlen}` (CPython
also stores netmask, but it is derivable). Netmask/hostmask are computed from
the prefix:

- `mask(prefix) = ~0 << (bits - prefix)` for `prefix > 0`, else `0`
  (guard shifts, see §2.2);
- `hostmask = ~mask` truncated to the width;
- `num_addresses = 1 << (bits - prefix)` (IPv4 returned as `UInt64`, IPv6 as
  `UInt256` so IPv6 `/0` = `2**128` is representable);
- `broadcast = network_address | hostmask`.

Construction: parse address, parse/validate prefix, compute network address
`addr & mask`; if host bits are set and `strict` is true → `value: <cidr> has
host bits set`; otherwise replace with the masked value.

`hosts()` cursor semantics (exact CPython 3.12.3):

| Family / prefix | Yielded range |
|---|---|
| IPv4 `/0`–`/30` | `network+1 .. broadcast-1` |
| IPv4 `/31` | `network .. broadcast` (both) |
| IPv4 `/32` | single address |
| IPv6 `/0`–`/126` | `network+1 .. broadcast` |
| IPv6 `/127` | `network .. broadcast` (both) |
| IPv6 `/128` | single address |

`subnets()` cursor:

- `subnets()` → `new_prefix = prefixlen + 1`;
- `subnets(new_prefix)` requires `prefixlen <= new_prefix <= max_prefixlen`
  (error `prefix: new prefix must be longer` for `< prefixlen`, and
  `prefix: prefix length diff <n> is invalid for netblock ...` for `> max`);
- if `prefixlen == max_prefixlen` the cursor yields the network itself;
- step between subnets is `1 << (max_prefixlen - new_prefix)`; count is
  `1 << (new_prefix - prefixlen)`.

`supernet()`: prefix 0 returns self; `new_prefix` must be `<= prefixlen`
(`prefix: new prefix must be shorter` otherwise; `< 0` →
`prefix: prefix length diff <n> is invalid`); new network address is
`network_address & mask(new_prefix)`.

`address_exclude(other)`: validate same family (impossible across typed
families; tagged wrapper raises `family:`), validate `other.subnet_of(self)`
(`range: <other> not contained in <self>`), then implement CPython's
half-splitting algorithm with an explicit stack/list producing the same output
order. Output size is bounded by `2 * bits`.

`overlaps`, `subnet_of`, `supernet_of`, `contains` are pure mask/range checks.
`__contains__(address)` is the same as `contains(address)`.

## 8. Classification architecture

`classification.mojo` encodes CPython 3.12.3's tables as parallel primitive
`StaticTuple` arrays of `(network_value, prefixlen)` pairs per family (no
network objects, no cycle, no struct tuple elements):

- IPv4: `_private_networks` (14 entries), `_private_networks_exceptions` (2),
  `_public_network` (`100.64.0.0/10`), `_reserved_network` (`240.0.0.0/4`),
  `_linklocal_network` (`169.254.0.0/16`), `_loopback_network` (`127.0.0.0/8`),
  `_multicast_network` (`224.0.0.0/4`), `_unspecified_address` (`0.0.0.0/32`).
- IPv6: `_private_networks` (10 entries), `_private_networks_exceptions` (6),
  `_reserved_networks` (15), `_linklocal_network` (`fe80::/10`),
  `_multicast_network` (`ff00::/8`), `_sitelocal_network` (`fec0::/10`),
  unspecified `::/128`, loopback `::1/128`.

Predicates (source-verified against CPython 3.12.3):

- IPv4 `is_private` = in any private net and not in any exception;
- IPv4 `is_global` = not in `_public_network` (`100.64.0.0/10`) and not
  `is_private` (so `100.64.0.0/10` is neither);
- IPv6 `is_private` = if `ipv4_mapped()` is present, delegate to that
  `IPv4Address.is_private`; otherwise in any private net and not in any
  exception;
- IPv6 `is_global` = `not is_private` (there is no additional reservation
  exclusion);
- `is_reserved` = membership in the family's reserved set (IPv4
  `240.0.0.0/4`; IPv6 `_reserved_networks`);
- `is_loopback`, `is_link_local`, `is_multicast`, `is_unspecified`,
  `is_site_local` are direct network membership checks.

Network-level predicates:

- network `is_private` = `network_address` and `broadcast_address` both in a
  private network and neither in an exception (IPv6 networks intentionally do
  not use address-level `ipv4_mapped` delegation, matching CPython);
- IPv4 network `is_global` = neither endpoint in `100.64.0.0/10` and not
  `is_private`; IPv6 network `is_global` = `not is_private`;
- remaining network predicates are true iff both `network_address` and
  `broadcast_address` satisfy the corresponding address predicate.

## 9. Utilities architecture

- `v4_int_to_packed(value: UInt32) -> List[UInt8]`: 4 big-endian bytes;
  `v6_int_to_packed(value: UInt128) -> List[UInt8]`: 16 big-endian bytes.
  `probe_packing` verifies both directions and round-trips
  (`pack_u32 ... roundtrip: True`, `pack_u128_first: 32 1 roundtrip: True`).
- `summarize_address_range(first, last) -> List[Network]`: validate
  `first <= last` (`range: last IP address must be greater than first`);
  greedily emit the largest aligned block starting at `first` not exceeding
  `last`, advancing; output length bounded by `2 * bits`. Produces CPython's
  recorded results (`utility_results.json`).
- `collapse_addresses(networks) -> List[Network]`: copy input list, sort using
  copy input list, sort using
  the network ordering (network address, then netmask) with an iterative
  bottom-up merge sort helper in `utilities.mojo`, remove nested/duplicate
  networks, then repeatedly merge adjacent siblings until no merge applies;
  output sorted. Mojo 1.2.0 has **no `List.sort`** (`probe_storage_types`
  compile error confirmed).
- Family-tagged `IPAddress` ordering replaces `get_mixed_type_key`.

## 10. Error propagation design

All validation raises plain Mojo `Error` values with deterministic prefixes:
`value:`, `prefix:`, `length:`, `family:`, `range:` (see
[`ERROR_MODEL.md`](ERROR_MODEL.md)). `probe_struct_api` verifies
`raise Error("value: ...")` with a custom prefix is catchable and stringifies
with the prefix intact (`error_message: value: empty address`). Internal
invariants (e.g. impossible prefix after validation) are not exposed as user
errors; where a check cannot fail after earlier validation, it is omitted.

## 11. Mojo 1.2.0 capability summary (evidence)

| Capability | Result | Probe |
|---|---|---|
| `UInt8` … `UInt128` arithmetic, shifts, masks, conversions | works; variable shifts ≥ width must be guarded | `probe_int_widths` |
| `StaticTuple[T, N]` fixed storage and copy isolation | works | `probe_storage_types` |
| `InlineArray` | **not available** in this stdlib | `probe_storage_types` |
| `List.sort` | **not available**; manual sort verified | `probe_storage_types` |
| Struct `Copyable`/`Movable`/`Equatable`/`Comparable`/`Hashable` | works; `Comparable` yields all ordering operators | `probe_storage_types`, `probe_hashable_ordering` |
| `ImplicitlyCopyable` | works for trivial structs | `probe_hashable_ordering` |
| `String` byte access, slicing, `lower/upper/startswith/endswith/find/count/strip/split`, equality/ordering | works | `probe_string_methods`, `probe_string_parse_format` |
| `Int(String)` decimal parse | works, raises `Error` with its own message | `probe_string_parse_format`, `probe_struct_api` |
| `String(Int)`, `String(UInt128)`, `String(from_utf8=Span(List[UInt8]))` | works (`from_utf8` raises) | `probe_string_parse_format`, `probe_struct_api` |
| Custom formatting via `Writable.write_to` and `String(custom)` | works | `probe_writable_optional` |
| `@property` | **not available** | `probe_type_overloads` (compile error) |
| Type-overloaded constructors/`__init__` by argument type | works | `probe_type_overloads` |
| `Optional[T]` (`std.collections`) | works | `probe_writable_optional` |
| `Variant[T, U]` with `isa[T]()` (`std.utils`) | works | `probe_writable_optional` |
| `__iter__`/`__next__` raising `StopIteration` in `for` | works | `probe_iteration_contains` |
| `__contains__` for `in` | works | `probe_iteration_contains` |
| `Set`/`Dict` with `Hashable` custom structs | works | `probe_hashable_ordering` |
| `Error` subclassing by user structs | **not allowed**; use `Error("prefix: message")` | `probe_struct_api` compile error |
| `Span[UInt8, _]` from `List[UInt8]` | works; `Span(StaticTuple)` not supported/awkward | `probe_packing`, `probe_type_overloads` |

## 12. Phase 2 implementation record

Implemented in the planned dependency order (all 10 modules compile with Mojo
1.2.0 and are covered by 61 native tests in 9 executables plus 7 Python smoke
tests):

1. `common.mojo` + `parsing.mojo` + `classification.mojo`.
2. `ipv4.mojo`, `ipv6.mojo`.
3. `network.mojo` + cursors, `interface.mojo`.
4. `address.mojo`, `utilities.mojo`, `__init__.mojo` exports and factories.
5. `tests/mojo/` (9 test modules), `tests/python/` (framed CLI + 7 smoke
   tests), `tests/run_tests.py` runner.

The full CPython differential suite remains Phase 3 work.
