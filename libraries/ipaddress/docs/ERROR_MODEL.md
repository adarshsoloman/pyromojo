# Error model — `mojo_ipaddress` v0.1.0 (implemented in Phase 2)

Updated in Phase 2 to match the implemented error messages and prefix usage.
Evidence: [`../probes/errors.json`](../probes/errors.json) (53 recorded CPython
3.12.3 error cases across 15 categories) and
[`../probes/results/mojo_probe_results.json`](../probes/results/mojo_probe_results.json)
(`probe_struct_api` verified `raise Error("prefix: message")` is catchable and
stringifies with the prefix intact). See [`PHASE_2_REPORT.md`](PHASE_2_REPORT.md).

## 1. Principles

1. **Deterministic categories, not exception classes.** `mojo_ipaddress` uses
   Mojo's `Error` with a lowercase category prefix followed by `": "`, matching
   `mojo_hashlib` convention (`value:`, `prefix:`, `length:`, `range:`;
   `family:` and `size:` are reserved).
2. **Validate before doing work.** Text parsing, prefix validation, range
   checks and packed-length checks happen before any allocation or
   computation that depends on the result.
3. **Typed inputs remove whole error classes.** `UInt32`/`UInt128` constructors
   cannot receive negative or out-of-family integers, so CPython's integer
   range errors have no Mojo counterpart (documented deviation).
4. **No Python exception classes.** `AddressValueError` and `NetmaskValueError`
   are not recreated. Callers can distinguish categories by the prefix.
5. **No implementation-specific failures leak.** Bounds and shift guards are
   explicit; no index-out-of-range, divide-by-zero or shifted-UB paths are
   reachable from validated inputs.
6. **Internal invariants are not user errors.** The only defensive branch is the
   unreachable "not contained" fallback inside `address_exclude`, which raises
   `range: error performing address exclusion` if an invariant were ever
   violated; no other internal assertion is exposed.

## 2. Error taxonomy

| Prefix | Meaning | Typical triggers | CPython 3.12.3 analogue |
|---|---|---|---|
| `value:` | Invalid value / malformed text or semantically invalid address/network | bad octet, wrong octet count, leading-zero octet, bad IPv6 groups/`::`/hex, empty input, unexpected `/`, invalid `%scope`, host bits set with `strict=True`, factory "does not appear" errors | `AddressValueError`, `ValueError` for host bits, factory `ValueError` |
| `prefix:` | Invalid prefix length, netmask or hostmask | non-numeric prefix, `> 32` / `> 128`, negative, non-contiguous mask, empty mask, `subnets`/`supernet` target prefix out of bounds | `NetmaskValueError`, `ValueError` from `subnets`/`supernet` |
| `length:` | Fixed-size length mismatch | packed address span length not 4 (IPv4) or 16 (IPv6) | `AddressValueError` from packed checks |
| `family:` | Reserved — **not raised in v0.1.0** | concrete families are incompatible at compile time; family-tagged wrappers order family-first and never raise | `TypeError: X and Y are not of the same version` |
| `range:` | Semantically invalid range operation | `summarize_address_range` with `first > last`; `address_exclude` target not contained in the network | `ValueError: last IP address must be greater than first`; `ValueError: X not contained in Y` |

A sixth prefix, `size:`, is **reserved but unused** in v0.1.0: `hosts()` and
`subnets()` are lazy cursors and `address_exclude`/`summarize_address_range`
have output bounded by `2 × bits` (≤ 256 networks), so no input can force a
large allocation from a single call. `collapse_addresses` allocates in
proportion to its input list, which the caller owns. If a guard is ever needed
it will use `size:`.

## 3. Message format

```text
<category>: <deterministic lowercase message>
```

- Messages are ASCII and deterministic for a given input class; they do not
  include pointer values, hashes, or nondeterministic content.
- CPython's messages are recorded verbatim in `errors.json` for comparison;
  PyroMojo messages mirror the CPython wording where practical (e.g.
  `value: 192.168.1.10/24 has host bits set`,
  `range: last IP address must be greater than first`), but parity is **not**
  guaranteed and is not part of the compatibility contract.
- `Error` is raised through Mojo `raises` functions. Constructors that cannot
  fail (typed `UInt32`/`UInt128` overloads, same-family network operations with
  validated prefixes) are non-raising.

## 4. Catalog by input class

### 4.1 IPv4 text (`parse_ipv4`)

| Condition | CPython 3.12.3 (recorded) | Mojo error |
|---|---|---|
| empty text | `AddressValueError: Address cannot be empty` | `value: address cannot be empty` |
| `/` in address | `AddressValueError: Unexpected '/' in '...'` | `value: unexpected '/' in address` |
| wrong number of components | `AddressValueError: Expected 4 octets in '...'` | `value: expected 4 octets` |
| empty component | `AddressValueError: Empty octet not permitted in '...'` | `value: empty octet not permitted` |
| non-digit character | `AddressValueError: Only decimal digits permitted in '...' in '...'` | `value: only decimal digits permitted` |
| leading zero (`001`) | `AddressValueError: Leading zeros are not permitted in '001' in '...'` | `value: leading zeros are not permitted` |
| octet > 255 | `AddressValueError: Octet 256 (> 255) not permitted in '...'` | `value: octet out of range (0-255)` |

### 4.2 IPv6 text (`parse_ipv6`)

| Condition | CPython 3.12.3 (recorded) | Mojo error |
|---|---|---|
| empty text | `AddressValueError: Address cannot be empty` | `value: address cannot be empty` |
| `/` | `AddressValueError: Unexpected '/' in '...'` | `value: unexpected '/' in address` |
| empty `%zone` or second `%` | `AddressValueError: Invalid IPv6 address: "..."` | `value: invalid IPv6 scope identifier` |
| too few parts | `AddressValueError: At least 3 parts expected in '...'` | `value: at least 3 parts expected` |
| too many parts | `AddressValueError: At most 8 colons permitted in '...'` | `value: at most 8 colons permitted` |
| more than one `::` | `AddressValueError: At most one '::' permitted in '...'` | `value: at most one '::' permitted` |
| leading single colon | `AddressValueError: Leading ':' only permitted as part of '::' in '...'` | `value: leading ':' only permitted as part of '::'` |
| trailing single colon | `AddressValueError: Trailing ':' only permitted as part of '::' in '...'` | `value: trailing ':' only permitted as part of '::'` |
| too many groups with `::` | `AddressValueError: Expected at most 7 other parts with '::' in '...'` | `value: expected at most 7 other parts with '::'` |
| wrong group count without `::` | `AddressValueError: Exactly 8 parts expected without '::' in '...'` | `value: exactly 8 parts expected without '::'` |
| non-hex char | `AddressValueError: Only hex digits permitted in 'g' in '...'` | `value: only hex digits permitted` |
| group > 4 hex digits | `AddressValueError: At most 4 characters permitted in '...'` | `value: at most 4 characters permitted in group` |
| embedded IPv4 invalid | `AddressValueError: <IPv4 message> in '...'` | `value: <IPv4 error text>` |

### 4.3 Packed and integer inputs

| Condition | CPython 3.12.3 | Mojo error |
|---|---|---|
| IPv4 packed length ≠ 4 | `AddressValueError: b'...' (len 3 != 4) is not permitted as an IPv4 address` | `length: packed IPv4 address must be 4 bytes` |
| IPv6 packed length ≠ 16 | `AddressValueError: b'...' (len 15 != 16) is not permitted as an IPv6 address` | `length: packed IPv6 address must be 16 bytes` |
| integer negative / ≥ 2^32 (v4), ≥ 2^128 (v6) | `AddressValueError: -1 (< 0) is not permitted as an IPv4 address` | impossible: `UInt32` / `UInt128` arguments |

### 4.4 Network / interface construction

| Condition | CPython 3.12.3 | Mojo error |
|---|---|---|
| host bits set, `strict=True` | `ValueError: 192.168.1.10/24 has host bits set` | `value: <address>/<prefix> has host bits set` |
| prefix string not all digits / empty / sign | `NetmaskValueError: '+24' is not a valid netmask` | `prefix: '+24' is not a valid netmask` |
| prefix out of range | `NetmaskValueError: '33' is not a valid netmask` | `prefix: '33' is not a valid netmask` |
| non-contiguous IPv4 mask | `NetmaskValueError: '255.0.255.0' is not a valid netmask` | `prefix: '255.0.255.0' is not a valid netmask` |
| IPv6 mask string | `NetmaskValueError: 'ffff:ffff::' is not a valid netmask` | `prefix: 'ffff:ffff::' is not a valid netmask` |
| more than one `/` | `AddressValueError: Only one '/' permitted in '...'` | `value: only one '/' permitted in '<text>'` |
| interface with non-contiguous mask / bad prefix | `NetmaskValueError` | `prefix: ...` |
| typed `prefix: Int` out of range | `NetmaskValueError` | `prefix: prefix length must be between 0 and 32` (or 128) |

### 4.5 Network operations

| Condition | CPython 3.12.3 | Mojo error |
|---|---|---|
| `subnets(new_prefix)` shorter than network | `ValueError: new prefix must be longer` | `prefix: new prefix must be longer` |
| `subnets(new_prefix)` above family max | `ValueError: prefix length diff 33 is invalid for netblock ...` | `prefix: prefix length diff 33 is invalid for netblock ...` |
| `supernet(new_prefix)` longer than network | `ValueError: new prefix must be shorter` | `prefix: new prefix must be shorter` |
| `supernet(new_prefix)` below zero | `ValueError: current prefixlen is ..., cannot have a prefixlen_diff ...` | `prefix: prefix length diff is invalid` |
| `address_exclude` target outside network | `ValueError: 10.0.0.0/24 not contained in 192.168.1.0/24` | `range: 10.0.0.0/24 not contained in 192.168.1.0/24` |
| `address_exclude` self | yields nothing | yields empty `List` (no error) |

### 4.6 Mixed-family and factory operations

| Condition | CPython 3.12.3 | Mojo error |
|---|---|---|
| `IPv4Address < IPv6Address` | `TypeError: 1.2.3.4 and ::1 are not of the same version` | not expressible for concrete types; tagged `IPAddress`/`IPNetwork`/`IPInterface` order IPv4 before IPv6 (no error) |
| `IPv4Network < IPv6Network` | `TypeError` | same as above |
| `collapse_addresses([v4net, v6net])` | `TypeError` | not expressible: overloads take homogeneous `List`; a list is family-checked by its overload type |
| `summarize_address_range(v4, v6)` | `TypeError` | overloads require same family |
| `subnet_of` across families | `TypeError` | not expressible for concrete types |
| `ip_address('nonsense')` | `ValueError: 'nonsense' does not appear to be an IPv4 or IPv6 address` | `value: 'nonsense' does not appear to be an IPv4 or IPv6 address` |
| `ip_network('nonsense')` | `ValueError: 'nonsense' does not appear to be an IPv4 or IPv6 network` | `value: 'nonsense' does not appear to be an IPv4 or IPv6 network` |
| `ip_interface('nonsense')` | `ValueError: 'nonsense' does not appear to be an IPv4 or IPv6 interface` | `value: 'nonsense' does not appear to be an IPv4 or IPv6 interface` |
| `ip_network('192.168.1.10/24')` | `ValueError: 192.168.1.10/24 has host bits set` | `value: 192.168.1.10/24 has host bits set` (propagated, not swallowed) |
| `ip_network('192.168.1.0/33')` | `ValueError: ... does not appear ...` (netmask error swallowed by factory) | same: `value: '192.168.1.0/33' does not appear to be an IPv4 or IPv6 network` |

Because concrete IPv4/IPv6 types are distinct Mojo structs, most cross-family
errors that CPython raises at runtime are **compile-time** rejections in
`mojo_ipaddress`. The `family:` prefix is therefore reserved but unused in
v0.1.0; the family-tagged wrappers order family-first instead of raising.

## 5. Overflow and checked arithmetic

- IPv4 address value: `UInt32`. Assembly `(acc << 8) | octet` stays in range
  because each octet is validated ≤ 255 before shifting.
- IPv6 address value: `UInt128`. Assembly `(acc << 16) | hextet` stays in range
  because each hextet is validated ≤ 0xFFFF.
- Prefix masks: `mask = ~0 << (bits - prefix)` for `prefix > 0`, `0` for
  `prefix == 0`, all-ones for `prefix >= bits`. The shift amount is in
  `1..bits-1`, always `< width`, so it never reaches the unstable `>= width`
  shift range (see [`ARCHITECTURE.md`](ARCHITECTURE.md) §2.2). `mask` is never
  computed with a negative shift because `prefix <= bits` is validated first.
  Variable shifts elsewhere use the guarded helpers in `common.mojo`
  (`shr32`, `shl32`, `shr128`, `shl128`, `shl256`).
- `num_addresses = 1 << (bits - prefix)`: for IPv4 the result fits `UInt64`
  (max `2^32`); for IPv6 it fits `UInt256` (including `/0` = `2^128`, verified
  in `probe_int_widths`: `u256_two_pow_128: 340282366920938463463374607431768211456`).
  The result type is therefore `UInt64` for IPv4 and `UInt256` for IPv6; the
  family-tagged `IPNetwork` widens to `UInt256`. No wraparound is possible.
- `hosts()` and `subnets()` cursor counts use `(bits - prefix)`-bounded
  arithmetic with guarded shifts.
- `address_exclude` output length ≤ `2 × bits`.
- `summarize_address_range` output length ≤ `2 × bits`.

No arithmetic wraps silently in validated paths; every address/count value is
representable in the chosen unsigned widths (`UInt32`, `UInt64`, `UInt128`,
`UInt256`).

## 6. Validation order

For constructors the order is fixed so that error categories are predictable:

1. Split CIDR on `/` (at most one; `value:` on violation).
2. Parse address text (`value:`) — including scope validation for IPv6.
3. Parse/validate prefix or mask (`prefix:`); default prefix is the family max.
4. Compute network address; if host bits set and `strict` → `value:`.
5. Store `{address, prefixlen}`.

For `summarize_address_range`: check `first <= last` (`range:`) before building
the output list.

For `address_exclude`: check containment (`range:`) before splitting.

## 7. Comparison with CPython error behaviour

- Same accept/reject decisions for all 53 recorded error triggers (see
  `errors.json`), except where typed inputs make the error impossible
  (integer range, cross-family concrete comparisons, non-address membership).
- Error **identity** differs by design: Mojo `Error` string with prefix instead
  of Python exception classes. Callers matching on Python exception types must
  adapt; callers matching on the prefix get a stable category.
- CPython's `AddressValueError` is a `ValueError` subclass; `NetmaskValueError`
  also subclasses `ValueError`. PyroMojo's categories are finer (`value:` vs
  `prefix:`), matching the CPython distinction.
- No error message in `mojo_ipaddress` will include Python object reprs such as
  `b'...'` or `IPv4Address(...)`; the `errors.json` messages are the oracle
  record, not a byte-for-byte contract.
