# IP address (Mojo port) — Phase 1 design

**Status:** Phase 1 — Lightweight Reconnaissance & Design **complete** for a
proposed native Mojo port of CPython 3.12.3's `ipaddress`. **No production Mojo
code exists yet**; this directory currently contains reconnaissance artifacts
and design documentation only.

- **Target package:** `mojo_ipaddress` (created in Phase 2 under
  `mojo/mojo_ipaddress/`)
- **Behavioral reference:** CPython 3.12.3 `ipaddress` at `/usr/bin/python3.12`
  (oracle only, not a runtime dependency)
- **Target compiler:** Mojo 1.2.0 (`2016d0cd`)
- **Proposed release:** `v0.1.0`
- **License:** Apache-2.0 (implementation)
- **Repository:** <https://github.com/adarshsoloman/pyromojo>

## What this library will provide (v0.1.0 scope)

- Native IPv4 and IPv6 address types (`IPv4Address`, `IPv6Address`) with
  strict text parsing, integer and packed-bytes constructors, canonical
  formatting, reverse DNS formatting, classification predicates, and IPv6
  scope (`%zone`) support.
- Network types (`IPv4Network`, `IPv6Network`) with CIDR/netmask/hostmask
  construction, `strict` mode, host/subnet iteration, supernet, exclusion,
  overlap/containment, and classification.
- Interface types (`IPv4Interface`, `IPv6Interface`) combining address and
  prefix.
- Family-tagged wrappers (`IPAddress`, `IPNetwork`, `IPInterface`) and
  factories (`ip_address`, `ip_network`, `ip_interface`).
- Utilities: `summarize_address_range`, `collapse_addresses`,
  `v4_int_to_packed`, `v6_int_to_packed`.

Not included in v0.1.0: `pbkdf2`-style helpers do not exist in `ipaddress`;
`get_mixed_type_key`, full-address iteration/indexing, `compare_networks`, and
Python `repr()`/exception-class/buffer-protocol compatibility are deferred or
excluded — see [docs/API_SCOPE.md](docs/API_SCOPE.md).

## Design documentation

- [docs/API_SCOPE.md](docs/API_SCOPE.md) — CPython API inventory and proposed
  Mojo v0.1.0 API, scope classification, intentional deviations.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — representations (IPv4
  `UInt32`, IPv6 `UInt128` + scope), module layout, parsing/formatting/network
  algorithms, dependency direction, Mojo 1.2.0 capability evidence.
- [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md) — recorded
  CPython 3.12.3 behaviour vs proposed Mojo behaviour.
- [docs/ERROR_MODEL.md](docs/ERROR_MODEL.md) — deterministic error taxonomy
  (`value:`, `prefix:`, `length:`, `family:`, `range:`).
- [docs/SECURITY_ANALYSIS.md](docs/SECURITY_ANALYSIS.md) — integer safety,
  input validation, allocation/DoS analysis, classification limitations.
- [docs/PHASE_1_REPORT.md](docs/PHASE_1_REPORT.md) — full Phase 1 report,
  including testing (Phases 2–3) and benchmarking (Phase 5) strategy.

## Phase 1 reconnaissance artifacts

- `probes/` — machine-readable CPython 3.12.3 behaviour (`cpython_api.json`,
  `ipv4_results.json`, `ipv6_results.json`, `network_results.json`,
  `interface_results.json`, `utility_results.json`, `errors.json`) and Mojo
  1.2.0 capability probe results (`results/mojo_probe_results.json`).
- `scripts/` — deterministic probe and validation scripts.
- `probes/probe_*.mojo` — isolated Mojo 1.2.0 capability probes.

Reproduce from the repository root:

```bash
# CPython 3.12.3 oracle probes (pinned interpreter)
/usr/bin/python3.12 libraries/ipaddress/scripts/probe_cpython.py
/usr/bin/python3.12 libraries/ipaddress/scripts/probe_edge_cases.py

# Mojo 1.2.0 capability probes (pinned compiler)
.venv/bin/python libraries/ipaddress/scripts/inspect_mojo_capabilities.py

# Validation (JSON / TOML / Markdown links)
.venv/bin/python libraries/ipaddress/scripts/validate_probe_results.py
```
