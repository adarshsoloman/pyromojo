# Security and robustness analysis — `mojo_ipaddress` v0.1.0 (implemented in Phase 2)

Updated in Phase 2 to describe the implemented library. This analysis is based
on the recorded CPython 3.12.3 probes
([`../probes/`](../probes/errors.json)) and the Mojo 1.2.0 capability probes
([`../probes/results/mojo_probe_results.json`](../probes/results/mojo_probe_results.json)).
See [`PHASE_2_REPORT.md`](PHASE_2_REPORT.md).

## 1. Scope and non-claims

`mojo_ipaddress` is a **pure value library**: it parses, formats, classifies,
and computes containment/aggregation over IPv4/IPv6 addresses, networks and
interfaces.

It is **not**:

- a network security policy engine: `is_private`, `is_global`, `is_reserved`,
  `is_link_local`, `is_site_local` etc. are replicated lookup tables from
  CPython 3.12.3, not a firewall, routing, or access-control decision;
- a network I/O library: it opens no sockets, performs no DNS lookups, and
  `reverse_pointer()` only formats a string — it never queries DNS;
- a cryptographic component: no constant-time behaviour is claimed, no key
  material is handled, and there is no FIPS/`usedforsecurity` concept;
- a substitute for CPython's `ipaddress` in security-sensitive code that
  relies on Python exception types or buffer-protocol inputs.

## 2. Integer safety

### 2.1 Widths

| Value | Type | Maximum | Guarantee |
|---|---|---|---|
| IPv4 address | `UInt32` | `2^32 - 1` | exact by type |
| IPv6 address | `UInt128` | `2^128 - 1` | exact by type (verified: `u128_max`, shifts, masks in `probe_int_widths`) |
| IPv4 prefix length | `Int`, validated `0..32` | 32 | validated before use |
| IPv6 prefix length | `Int`, validated `0..128` | 128 | validated before use |
| IPv4 `num_addresses` | `UInt64` | `2^32` | fits |
| IPv6 `num_addresses` | `UInt256` | `2^128` | fits (`u256_two_pow_128` verified) |
| cursor counters | `UInt64` (v4) / `UInt128` (v6) | address range | increment guarded by count |

### 2.2 Shift guard (important finding)

`probe_int_widths` observed that `UInt128` right-shift by `128` (or more) is
**not zero** and **varies between runs** (`140734719170536` and
`140724155712248` in two runs). The implementation policy is therefore:

- every variable shift goes through guarded helpers in `common.mojo`:
  `shr32`, `shl32`, `shr128`, `shl128`, `shl256` return `value` for
  `count <= 0`, `0` for `count >= width`, else the shift;
- prefix-mask construction (`v4_mask`, `v6_mask`) special-cases `prefix <= 0`
  (mask `0`) and `prefix >= width` (all ones) and otherwise shifts by
  `1..width-1`, never `0` or `>= width`;
- `hosts()`/`subnets()` cursor arithmetic uses `UInt256` counters for IPv6 and
  `UInt64` for IPv4, so `/0` ranges cannot wrap;
- `parse_ipv6` assembles groups with `shl128(result, 16 * parts_skipped)` so the
  `::` all-zero case (shift by 128) is guarded to `0`.

Boundary tests in `tests/mojo/test_safety.mojo` cover shifts by 0, 31/32,
64, 127, 128 and negative counts for both `UInt32` and `UInt128`.

### 2.3 Overflow in parsing

Octets are validated `<= 255` before accumulation (`(acc << 8) | octet`), and
hextets `<= 0xFFFF` before `(acc << 16) | hextet`; both stay inside their
unsigned widths by construction. No wrapping multiplication is used for address
or count arithmetic.

## 3. Input validation and malformed-input handling

### 3.1 Text inputs

- Parsing rejects: empty input, embedded `/` in address constructors, leading
  zero octets, non-ASCII digits, signs, whitespace, hex/scientific IPv4 forms,
  wrong octet/group counts, multiple `::`, leading/trailing single `:`, invalid
  hex, invalid scope suffixes. All 32 recorded IPv4 parse failures and 21
  recorded IPv6 parse failures in the probe set are rejected identically (see
  `ipv4_results.json`, `ipv6_results.json`).
- The IPv6 parser implements CPython's parts-based algorithm; it **does not**
  use `replace("::", ...)` or similar rewriting that could accept malformed
  addresses such as `1::2::3`, `:::`, `1:2:3:4:5:6:7:8:`, or `:1:2:3:4:5:6:7`.
- Text is scanned in a single pass with index bounds checked; no recursion is
  used, so long inputs cannot cause stack exhaustion.
- The parser is linear in input length `n` and allocates at most O(1) state
  beyond the owned scope string (which is bounded by input length). Callers
  handling untrusted text should apply their own length limit before parsing if
  they need a hard bound on work; the library does not impose an arbitrary
  string-length cap (consistent with CPython).
- Formatted output is built in ASCII-only `List[UInt8]` buffers and converted
  with `String(unsafe_from_utf8=Span(buffer))`; only ASCII digits, hex letters,
  `.`, `:`, `/`, `%`, `-` and `_` are ever written, so the conversion cannot
  produce invalid UTF-8.

### 3.2 Packed inputs

`Span[UInt8, _]` packed constructors check the exact length (`4` for IPv4,
`16` for IPv6) **before** reading any byte. Shorter or longer spans raise
`length:` and no out-of-bounds read can occur.

### 3.3 Scope (zone) identifiers

- Scope parsing follows CPython 3.12.3: split at the first `%`; a present scope
  must be non-empty and must not contain a second `%`; `/` is rejected in
  address constructors. Scope strings are copied into owned `String` storage.
- CPython does not validate scope contents beyond that (it accepts spaces such
  as `fe80::1%eth 0`). PyroMojo reproduces that policy and treats the scope as
  an opaque label: it is never interpreted, resolved, or used for any lookup.
- No filesystem, interface, or OS calls are made to validate a scope.

### 3.4 Prefixes and masks

- Prefix strings must be all ASCII digits and within `0..max_prefixlen`;
  `+24`, `-1`, empty, and non-numeric strings are rejected with `prefix:`.
- Non-contiguous IPv4 netmask/hostmask text is rejected (recorded:
  `255.0.255.0` → `NetmaskValueError`).
- IPv6 mask text is rejected (only integer/prefix digits accepted), matching
  the oracle.
- Typed `prefix: Int` constructors validate range before masking; masking uses
  only `prefix` values that passed the range check.

## 4. Allocation and large-enumeration risks

| Operation | Worst-case work / memory | Mitigation |
|---|---|---|
| `IPv4Address` / `IPv6Address` parsing | O(input length), O(1) extra | single pass, no recursion |
| `packed()` / `to_string()` / `exploded()` | O(1) (≤ 16 bytes / ≤ 45 chars) | fixed-size buffers |
| `hosts()` | up to `2^32 - 2` (v4) / `2^128` (v6) items | **lazy cursor** (`UInt64`/`UInt256` counters); no allocation per step; caller drives iteration |
| `subnets()` | up to `2^difference` items | **lazy cursor**; prefix validation at cursor creation |
| `address_exclude()` | ≤ `2 × bits` (≤ 64 v4, ≤ 256 v6) networks | bounded `List` |
| `summarize_address_range()` | ≤ `2 × bits` networks | bounded `List`; validates order first |
| `collapse_addresses(list)` | O(n log n) time, O(n) memory for the caller's list | no hidden amplification; sorts the input list copy; rejects mixed families |
| `num_addresses()` | O(1) | `UInt256` for IPv6 `/0` |

The library never materialises `hosts()` or `subnets()` internally and never
allocates based on a count derived from an attacker-controlled prefix without
the caller iterating. No function grows allocation proportional to a network
size. `address_exclude` and `summarize_address_range` cannot exceed 256 output
networks for any IPv6 input.

`IPv4Network("0.0.0.0/0").hosts()` or `IPv6Network("::/0").hosts()` will iterate
for an impractically long time if the caller consumes the whole cursor; this is
inherent to the operation, identical to CPython, and is not a defect. Callers
should bound iteration or check `prefixlen()` first.

## 5. Address-family mixing safety

- Concrete IPv4 and IPv6 types are distinct Mojo structs, so operations that
  mix families are rejected at compile time (ordering, `subnet_of`,
  `summarize_address_range`, `collapse_addresses`, `contains`).
- Family-tagged wrappers (`IPAddress`, `IPNetwork`, `IPInterface`) carry an
  explicit version tag and dispatch internally; a cross-family operation on
  wrappers raises `family:` deterministically rather than returning a
  misleading result.
- Unlike CPython 3.12.3, where `net2 in net1` returns `False` for networks and
  `"str" in net` raises `AttributeError`, Mojo's `__contains__` only accepts
  addresses (type-enforced); use `subnet_of()` for network containment.

## 6. Classification table limitations

- The `is_private` / `is_global` / `is_reserved` / `is_link_local` /
  `is_multicast` / `is_loopback` / `is_unspecified` / `is_site_local` results
  are copied from **CPython 3.12.3's** tables (recorded in
  `cpython_api.json` → `classification_tables`). They reflect the IANA
  special-purpose registries as bundled with that Python version and may not
  match newer or older registry snapshots.
- Notable recorded consequences that matter to callers:
  - IPv4 `100.64.0.0/10` (CGNAT) is **neither** `is_private` nor `is_global`;
  - IPv4 `192.88.99.0/24` is `is_global=True` in 3.12.3;
  - IPv6 `2001:db8::/32` (documentation) is `is_private=True`;
  - IPv6 `fec0::/10` (deprecated site-local) is `is_site_local=True` but
    `is_private=False`, `is_global=True`;
  - `2001::/23` exceptions (`2001:1::1`, `2001:1::2`, `2001:3::/32`,
    `2001:4:112::/48`, `2001:20::/28`, `2001:30::/28`) are global;
  - IPv4-mapped IPv6 addresses delegate `is_private` / `is_global` to the
    embedded IPv4 address.
- These predicates must not be used as the sole basis for security decisions
  (e.g. SSRF filtering). Treat them as descriptive metadata, not policy: apply
  an explicit allow/deny policy in the application.
- The library has no `usedforsecurity` switch and no FIPS mode. Nothing here
  is a cryptographic primitive.

## 7. Determinism and hash behaviour

- `Hashable` implementations are deterministic and **not** Python's salted
  hash values; do not persist them or compare them across languages.
- Hashing includes the IPv6 scope (consistent with equality).
- Formatting and error messages are deterministic ASCII; no pointer values or
  random state are included.

## 8. Dependency and supply-chain position

- v0.1.0 is native Mojo with **no external runtime dependency**: no FFI, no
  libc/OpenSSL linkage, no Python calls, no file or network I/O. The Phase 1
  capability probes confirm no cryptographic or FFI need exists for this
  library.
- The CPython `ipaddress` module is used only as an offline behavioural
  reference; no CPython source code is copied into `mojo_ipaddress`.
- The IANA special-purpose ranges are represented as plain `(network, prefix)`
  integer tables derived from the recorded CPython 3.12.3 behaviour.

## 9. Residual risks and follow-ups

1. **Scope-string policy** — scope contents are opaque and unvalidated (matching
   CPython). Applications that place scope strings into logs or keys should
   treat them as untrusted text.
2. **Text length** — no built-in maximum string length; callers processing
   untrusted input should bound input size (same as CPython).
3. **Iteration-time DoS** — caller-controlled `hosts()`/`subnets()` cursors can
   iterate huge ranges; that is the caller's loop, not hidden library work.
4. **Classification drift** — if CPython later changes its registry tables,
   `mojo_ipaddress` will continue to match 3.12.3 until deliberately updated.
   Any such update should add new recorded oracle cases.
5. **Mojo toolchain stability** — the unguarded `>= width` shift hazard in
   Mojo 1.2.0 is mitigated by the guarded-shift helpers and boundary tests
   (`test_safety.mojo`). Any future change touching masks, cursor steps, or
   prefix arithmetic must keep all shifts guarded.
6. **`unsafe_from_utf8` usage** — string formatting uses
   `String(unsafe_from_utf8=Span(buffer))` because `String(from_utf8=...)`
   raises. This is safe only while buffers contain ASCII; any future formatting
   change that could emit non-ASCII must revisit this helper.

No claim of complete DoS protection, constant-time behaviour, secure erasure,
or security suitability is made.
