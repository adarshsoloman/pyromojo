#!/usr/bin/env python3
"""Deterministic CPython 3.12.3 `ipaddress` behavioural probes for PyroMojo Phase 1.

This script records CPython 3.12.3 behaviour for IPv4, IPv6, networks,
interfaces, utilities, and errors. It is an oracle artifact only; it does not
import or exercise any Mojo code.

Run with the pinned oracle:

    /usr/bin/python3.12 libraries/ipaddress/scripts/probe_edge_cases.py

Use ``--check`` to verify that stored result files match a fresh run.

Outputs (under libraries/ipaddress/probes/):
    ipv4_results.json
    ipv6_results.json
    network_results.json
    interface_results.json
    utility_results.json
    errors.json
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any

warnings.filterwarnings("ignore", category=DeprecationWarning)

ORACLE_VERSION = "3.12.3"
SCHEMA_VERSION = 1
SCRIPT_DIR = Path(__file__).resolve().parent
PROBES_DIR = SCRIPT_DIR.parent / "probes"


def _require_oracle() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise SystemExit(
            "probe_edge_cases.py requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version.split()[0]}"
        )


def _encode(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [_encode(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _encode(item) for key, item in value.items()}
    return str(value)


def _attempt(fn: Callable[[], Any]) -> dict[str, Any]:
    try:
        return {"ok": True, "value": _encode(fn())}
    except Exception as error:  # noqa: BLE001 - oracle records exact behaviour
        return {
            "ok": False,
            "error_type": type(error).__name__,
            "error_message": str(error),
        }


def _case(case_id: str, fn: Callable[[], Any], **inputs: Any) -> dict[str, Any]:
    record: dict[str, Any] = {"id": case_id}
    record.update(_encode(inputs))
    record["result"] = _attempt(fn)
    return record


def _header() -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "oracle": {
            "implementation": sys.implementation.name,
            "version": ".".join(str(part) for part in sys.version_info[:3]),
            "executable": sys.executable,
            "module_file": ipaddress.__file__,
        },
    }


def _document(section: str, cases: list[dict[str, Any]]) -> dict[str, Any]:
    document = _header()
    document["section"] = section
    document["cases"] = cases
    return document


def _address_properties(address: Any) -> dict[str, Any]:
    props = [
        "version",
        "max_prefixlen",
        "compressed",
        "exploded",
        "packed",
        "reverse_pointer",
        "is_private",
        "is_global",
        "is_reserved",
        "is_loopback",
        "is_link_local",
        "is_multicast",
        "is_unspecified",
    ]
    if address.version == 6:
        props.extend(["is_site_local", "scope_id", "ipv4_mapped", "sixtofour", "teredo"])
    out: dict[str, Any] = {}
    for prop in props:
        try:
            value = getattr(address, prop)
            if prop == "packed":
                value = value.hex()
            out[prop] = _encode(value)
        except Exception as error:  # noqa: BLE001
            out[prop] = {"error_type": type(error).__name__, "error_message": str(error)}
    return out


# ---------------------------------------------------------------------------
# IPv4
# ---------------------------------------------------------------------------

IPV4_PARSE_STRINGS = (
    "192.168.1.1",
    "0.0.0.0",
    "255.255.255.255",
    "192.168.001.010",
    "192.168.1",
    "1.2.3.4.5",
    "1..2.3",
    "1.2.3.",
    ".1.2.3",
    "01.02.03.004",
    "0",
    "1",
    "16909060",
    "4294967295",
    "4294967296",
    "256.0.0.1",
    "1.2.3.256",
    "-1.2.3.4",
    "+1.2.3.4",
    " 1.2.3.4",
    "1.2.3.4 ",
    "1.2.3.4\n",
    "1.2.3.04",
    "1.2.3.0x10",
    "0x01020304",
    "1e2.2.3.4",
    "192.168.1.1/24",
    "",
    "abc",
    "255.255.255.256",
)

IPV4_NON_STRING_INPUTS: tuple[tuple[str, Any], ...] = (
    ("int_16909060", 16909060),
    ("int_0", 0),
    ("int_4294967295", 4294967295),
    ("int_4294967296", 4294967296),
    ("int_negative", -1),
    ("bool_true", True),
    ("bytes_4", b"\x01\x02\x03\x04"),
    ("bytes_3", b"\x01\x02\x03"),
    ("bytes_5", b"\x01\x02\x03\x04\x05"),
    ("none", None),
)

IPV4_CLASSIFICATION_ADDRESSES = (
    "0.0.0.0",
    "0.0.0.1",
    "8.8.8.8",
    "1.1.1.1",
    "9.255.255.255",
    "10.0.0.1",
    "10.255.255.255",
    "11.0.0.0",
    "100.64.0.1",
    "100.127.255.255",
    "100.128.0.0",
    "127.0.0.1",
    "127.255.255.255",
    "128.0.0.0",
    "169.253.255.255",
    "169.254.0.1",
    "172.15.255.255",
    "172.16.0.1",
    "172.31.255.255",
    "172.32.0.0",
    "192.0.0.0",
    "192.0.0.1",
    "192.0.0.9",
    "192.0.0.10",
    "192.0.0.170",
    "192.0.0.255",
    "192.0.2.1",
    "192.88.99.1",
    "192.168.1.1",
    "192.169.0.0",
    "198.18.0.1",
    "198.19.255.255",
    "198.20.0.0",
    "198.51.100.1",
    "203.0.113.1",
    "223.255.255.255",
    "224.0.0.1",
    "239.255.255.255",
    "240.0.0.1",
    "255.255.255.255",
)


def _ipv4_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for text in IPV4_PARSE_STRINGS:
        cases.append(
            _case(
                f"parse_str:{text!r}",
                lambda text=text: _ipv4_parse_detail(text),
                input_type="str",
                input_value=text,
            )
        )
    for label, value in IPV4_NON_STRING_INPUTS:
        encoded_input: Any = value
        if isinstance(value, bytes):
            encoded_input = {"hex": value.hex(), "length": len(value)}
        cases.append(
            _case(
                f"parse_input:{label}",
                lambda value=value: _ipv4_parse_detail(value),
                input_type=label,
                input_value=encoded_input,
            )
        )
    for text in IPV4_CLASSIFICATION_ADDRESSES:
        address = ipaddress.IPv4Address(text)
        cases.append(
            _case(
                f"classify:{text}",
                lambda address=address: {
                    "is_private": address.is_private,
                    "is_global": address.is_global,
                    "is_reserved": address.is_reserved,
                    "is_loopback": address.is_loopback,
                    "is_link_local": address.is_link_local,
                    "is_multicast": address.is_multicast,
                    "is_unspecified": address.is_unspecified,
                },
                address=text,
            )
        )
    for text in ("0.0.0.0", "1.2.3.4", "192.168.1.10", "255.255.255.255"):
        address = ipaddress.IPv4Address(text)
        cases.append(
            _case(
                f"represent:{text}",
                lambda address=address: _address_properties(address),
                address=text,
            )
        )
    return cases


def _ipv4_parse_detail(value: Any) -> dict[str, Any]:
    address = ipaddress.IPv4Address(value)
    return {
        "text": str(address),
        "int": int(address),
        "packed_hex": address.packed.hex(),
        "version": address.version,
        "max_prefixlen": address.max_prefixlen,
    }


def _ipv4_network_boundary_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    specifications = (
        ("0.0.0.0/0", 0),
        ("0.0.0.0/1", 1),
        ("192.0.0.0/8", 8),
        ("192.168.0.0/16", 16),
        ("192.168.1.0/24", 24),
        ("192.168.1.0/30", 30),
        ("192.168.1.0/31", 31),
        ("192.168.1.0/32", 32),
    )
    for text, prefix in specifications:
        network = ipaddress.IPv4Network(text)
        detail: dict[str, Any] = {
            "network_address": str(network.network_address),
            "broadcast_address": str(network.broadcast_address),
            "netmask": str(network.netmask),
            "hostmask": str(network.hostmask),
            "prefixlen": network.prefixlen,
            "num_addresses": network.num_addresses,
            "version": network.version,
        }
        if prefix >= 30:
            detail["hosts"] = [str(host) for host in network.hosts()]
        cases.append(
            _case(
                f"boundary:/{prefix}",
                lambda detail=detail: detail,
                network=text,
            )
        )
    return cases


# ---------------------------------------------------------------------------
# IPv6
# ---------------------------------------------------------------------------

IPV6_PARSE_STRINGS = (
    "::",
    "::1",
    "2001:db8::1",
    "2001:0db8:0000:0000:0000:0000:0000:0001",
    "2001:DB8::1",
    "fe80::1%eth0",
    "fe80::1%2",
    "fe80::1%",
    "fe80::1%eth0%1",
    "fe80::1%eth 0",
    "fe80::1%%",
    "::ffff:192.0.2.1",
    "::ffff:0:0",
    "::192.0.2.1",
    "2001:db8:0:0:0:0:192.0.2.1",
    "1::2::3",
    "1:2:3:4:5:6:7:8:9",
    "1:2:3:4:5:6:7",
    "1:2:3:4:5:6:7:8:",
    ":1:2:3:4:5:6:7",
    ":::",
    ":",
    "",
    " ",
    "2001:db8::1 ",
    "::1/128",
    "2001:db8::g",
    "2001:db8::1.2.3.4",
    "1:2:3:4:5:6:192.0.2.1",
    "::ffff:999.0.0.1",
    "0:0:0:0:0:ffff:192.0.2.1",
    "2001:db8::1%eth0/64",
)

IPV6_NON_STRING_INPUTS: tuple[tuple[str, Any], ...] = (
    ("int_0", 0),
    ("int_1", 1),
    ("int_max", 2**128 - 1),
    ("int_minus1", -1),
    ("int_2pow128", 2**128),
    ("bytes_16", b"\x00" * 15 + b"\x01"),
    ("bytes_15", b"\x00" * 15),
    ("bytes_17", b"\x00" * 17),
    ("bool_true", True),
)

IPV6_COMPRESSION_INPUTS = (
    "0:0:0:0:0:0:0:0",
    "0:0:0:0:0:0:0:1",
    "1:0:0:0:0:0:0:1",
    "1:0:0:1:0:0:0:1",
    "1:0:0:0:1:0:0:1",
    "1:0:1:0:1:0:1:0",
    "1:0:0:1:0:0:1:0",
    "1:0:0:0:0:0:2:3",
    "0:0:1:0:0:0:0:1",
    "1:0:0:0:2:0:0:0",
    "2001:db8:0:0:1:0:0:1",
    "2001:0:0:1:0:0:0:1",
    "fe80:0:0:0:0:0:0:1",
    "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
    "1:0:0:0:0:0:0:0",
    "0:0:0:0:0:0:0:2",
)

IPV6_CLASSIFICATION_ADDRESSES = (
    "::",
    "::1",
    "fe80::1",
    "fc00::1",
    "fec0::1",
    "ff02::1",
    "2001:db8::1",
    "2001:4860:4860::8888",
    "::ffff:192.0.2.1",
    "::ffff:10.0.0.1",
    "2002::1",
    "2002:c000:0201::",
    "100::1",
    "64:ff9b::1",
    "64:ff9b:1::1",
    "2001:1::1",
    "2001:3::1",
    "2001::1",
    "2001:20::1",
)


def _ipv6_parse_detail(value: Any) -> dict[str, Any]:
    address = ipaddress.IPv6Address(value)
    return {
        "text": str(address),
        "compressed": address.compressed,
        "int": int(address),
        "packed_hex": address.packed.hex(),
        "scope_id": address.scope_id,
        "version": address.version,
        "max_prefixlen": address.max_prefixlen,
    }


def _ipv6_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for text in IPV6_PARSE_STRINGS:
        cases.append(
            _case(
                f"parse_str:{text!r}",
                lambda text=text: _ipv6_parse_detail(text),
                input_type="str",
                input_value=text,
            )
        )
    for label, value in IPV6_NON_STRING_INPUTS:
        encoded_input: Any = value
        if isinstance(value, bytes):
            encoded_input = {"hex": value.hex(), "length": len(value)}
        cases.append(
            _case(
                f"parse_input:{label}",
                lambda value=value: _ipv6_parse_detail(value),
                input_type=label,
                input_value=encoded_input,
            )
        )
    for text in IPV6_COMPRESSION_INPUTS:
        address = ipaddress.IPv6Address(text)
        cases.append(
            _case(
                f"format:{text}",
                lambda address=address: {
                    "compressed": address.compressed,
                    "exploded": address.exploded,
                },
                address=text,
            )
        )
    for text in IPV6_CLASSIFICATION_ADDRESSES:
        address = ipaddress.IPv6Address(text)
        cases.append(
            _case(
                f"classify:{text}",
                lambda address=address: {
                    "is_private": address.is_private,
                    "is_global": address.is_global,
                    "is_reserved": address.is_reserved,
                    "is_loopback": address.is_loopback,
                    "is_link_local": address.is_link_local,
                    "is_multicast": address.is_multicast,
                    "is_unspecified": address.is_unspecified,
                    "is_site_local": address.is_site_local,
                    "ipv4_mapped": str(address.ipv4_mapped)
                    if address.ipv4_mapped is not None
                    else None,
                    "sixtofour": str(address.sixtofour) if address.sixtofour is not None else None,
                    "teredo": [str(part) for part in address.teredo]
                    if address.teredo is not None
                    else None,
                },
                address=text,
            )
        )
    for text in ("::", "::1", "2001:db8::1", "fe80::1", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"):
        address = ipaddress.IPv6Address(text)
        cases.append(
            _case(
                f"represent:{text}",
                lambda address=address: _address_properties(address),
                address=text,
            )
        )
    cases.append(
        _case(
            "scope:comparison",
            lambda: _ipv6_scope_comparison(),
        )
    )
    cases.append(
        _case(
            "scope:representation",
            lambda: _ipv6_scope_representation(),
        )
    )
    cases.append(
        _case(
            "reverse_pointer:addresses",
            lambda: [
                ipaddress.ip_address(text).reverse_pointer
                for text in (
                    "0.0.0.0",
                    "1.2.3.4",
                    "255.255.255.255",
                    "192.168.1.10",
                    "::",
                    "::1",
                    "2001:db8::1",
                    "fe80::1",
                    "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
                )
            ],
        )
    )
    return cases


def _ipv6_scope_comparison() -> dict[str, Any]:
    scoped_named = ipaddress.IPv6Address("fe80::1%eth0")
    scoped_numeric = ipaddress.IPv6Address("fe80::1%2")
    unscoped = ipaddress.IPv6Address("fe80::1")
    return {
        "eq_named_numeric": scoped_named == scoped_numeric,
        "eq_named_unscoped": scoped_named == unscoped,
        "lt_named_unscoped": scoped_named < unscoped,
        "gt_named_unscoped": scoped_named > unscoped,
        "hash_named_eq_unscoped": hash(scoped_named) == hash(unscoped),
        "int_eq": int(scoped_named) == int(unscoped),
    }


def _ipv6_scope_representation() -> dict[str, Any]:
    scoped = ipaddress.IPv6Address("fe80::1%eth0")
    result: dict[str, Any] = {}
    for label, operation in (
        ("str", lambda: str(scoped)),
        ("compressed", lambda: scoped.compressed),
        ("exploded", lambda: scoped.exploded),
        ("packed_hex", lambda: scoped.packed.hex()),
        ("reverse_pointer", lambda: scoped.reverse_pointer),
        ("scope_id", lambda: scoped.scope_id),
    ):
        result[label] = _attempt(operation)
    return result


def _ipv6_network_boundary_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    specifications = (
        ("::/0", 0),
        ("2001:db8::/32", 32),
        ("2001:db8::/48", 48),
        ("2001:db8::/64", 64),
        ("2001:db8::/96", 96),
        ("2001:db8::/127", 127),
        ("2001:db8::1/128", 128),
    )
    for text, prefix in specifications:
        network = ipaddress.IPv6Network(text)
        detail: dict[str, Any] = {
            "network_address": str(network.network_address),
            "broadcast_address": str(network.broadcast_address),
            "netmask": str(network.netmask),
            "hostmask": str(network.hostmask),
            "prefixlen": network.prefixlen,
            "num_addresses": network.num_addresses,
            "version": network.version,
        }
        if prefix >= 126:
            detail["hosts"] = [str(host) for host in network.hosts()]
        cases.append(_case(f"boundary:/{prefix}", lambda detail=detail: detail, network=text))
    return cases


# ---------------------------------------------------------------------------
# Networks
# ---------------------------------------------------------------------------

NETWORK_CONSTRUCT_CASES: tuple[tuple[str, tuple[Any, ...], dict[str, Any]], ...] = (
    ("v4_network", ("192.168.1.0/24",), {}),
    ("v4_host_bits_strict", ("192.168.1.10/24",), {}),
    ("v4_host_bits_nonstrict", ("192.168.1.10/24",), {"strict": False}),
    ("v4_bare_addr_strict", ("192.168.1.1",), {}),
    ("v4_netmask", ("192.168.1.0/255.255.255.0",), {}),
    ("v4_hostmask", ("192.168.1.0/0.0.0.255",), {}),
    ("v4_non_contiguous_mask", ("192.168.1.0/255.0.255.0",), {}),
    ("v4_prefix_0", ("0.0.0.0/0",), {}),
    ("v4_prefix_32", ("192.168.1.1/32",), {}),
    ("v4_prefix_33", ("192.168.1.1/33",), {}),
    ("v4_prefix_negative", ("192.168.1.1/-1",), {}),
    ("v4_prefix_leading_zero", ("192.168.1.0/024",), {}),
    ("v4_prefix_plus", ("192.168.1.0/+24",), {}),
    ("v4_prefix_empty", ("192.168.1.0/",), {}),
    ("v4_int", (3232235776,), {}),
    ("v4_tuple_int", ((3232235776, 24),), {}),
    ("v4_tuple_str", (("192.168.1.0", 24),), {}),
    ("v4_address_object", (ipaddress.IPv4Address("192.168.1.1"),), {}),
    ("v4_network_object", (ipaddress.IPv4Network("192.168.1.0/24"),), {}),
    ("v4_netmask_prefix", ("192.168.1.0/255.255.0.0",), {}),
    ("v4_int_6", (6,), {}),
    ("v6_network", ("2001:db8::/32",), {}),
    ("v6_host_bits_strict", ("2001:db8::1/64",), {}),
    ("v6_host_bits_nonstrict", ("2001:db8::1/64",), {"strict": False}),
    ("v6_bare_addr_strict", ("2001:db8::1",), {}),
    ("v6_prefix_129", ("2001:db8::/129",), {}),
    ("v6_netmask_string", ("2001:db8::/ffff:ffff::",), {}),
    ("v6_scoped_strict", ("fe80::1%eth0/64",), {}),
    ("v6_scoped_nonstrict", ("fe80::1%eth0/64",), {"strict": False}),
    ("v4_wrong_type_list", ([1, 2, 3],), {}),
    ("v4_tuple_negative", ((1, -1),), {}),
)


def _network_construct_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for case_id, args, kwargs in NETWORK_CONSTRUCT_CASES:
        family = ipaddress.IPv6Network if "v6" in case_id else ipaddress.IPv4Network

        def build(family: Any = family, args: Any = args, kwargs: Any = kwargs) -> str:
            return str(family(*args, **kwargs))

        representable_args = [
            arg if isinstance(arg, (str, int, bool, type(None))) else repr(arg) for arg in args
        ]
        cases.append(
            _case(
                f"construct:{case_id}",
                build,
                args=representable_args,
                kwargs=kwargs,
            )
        )
    return cases


def _network_operation_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    v4 = ipaddress.IPv4Network("192.168.1.0/24")
    v4_small = ipaddress.IPv4Network("192.168.1.0/30")
    v6 = ipaddress.IPv6Network("2001:db8::/32")
    v6_host = ipaddress.IPv6Network("2001:db8::/126")

    for label, network in (
        ("v4_24", v4),
        ("v4_30", v4_small),
        ("v6_32", v6),
        ("v6_126", v6_host),
    ):

        def fields(network: Any = network) -> dict[str, Any]:
            return {
                "str": str(network),
                "repr": repr(network),
                "compressed": network.compressed,
                "exploded": network.exploded,
                "with_prefixlen": network.with_prefixlen,
                "with_netmask": network.with_netmask,
                "with_hostmask": network.with_hostmask,
                "network_address": str(network.network_address),
                "broadcast_address": str(network.broadcast_address),
                "netmask": str(network.netmask),
                "hostmask": str(network.hostmask),
                "prefixlen": network.prefixlen,
                "num_addresses": network.num_addresses,
                "version": network.version,
                "max_prefixlen": network.max_prefixlen,
                "reverse_pointer": network.reverse_pointer,
            }

        cases.append(_case(f"fields:{label}", fields, network=str(network)))

    def hosts_for(text: str) -> list[str]:
        return [str(host) for host in ipaddress.ip_network(text).hosts()]

    for text in (
        "192.168.1.0/30",
        "192.168.1.0/31",
        "192.168.1.0/32",
        "2001:db8::/126",
        "2001:db8::/127",
        "2001:db8::1/128",
    ):
        cases.append(
            _case(
                f"hosts:{text}",
                lambda text=text: hosts_for(text),
                network=text,
            )
        )

    def subnet_list(text: str, new_prefix: int | None) -> dict[str, Any]:
        network = ipaddress.ip_network(text)
        iterator = (
            network.subnets() if new_prefix is None else network.subnets(new_prefix=new_prefix)
        )
        items = [str(item) for item in iterator]
        if len(items) <= 8:
            return {"count": len(items), "networks": items}
        return {"count": len(items), "first": items[:4], "last": items[-4:]}

    subnet_cases = (
        ("2001:db8::/32", 48),
        ("192.168.1.0/24", 26),
        ("192.168.1.0/24", None),
        ("192.168.1.0/24", 24),
        ("192.168.1.0/24", 16),
        ("192.168.1.0/24", 33),
    )
    for text, new_prefix in subnet_cases:
        cases.append(
            _case(
                f"subnets:{text}->{new_prefix}",
                lambda text=text, new_prefix=new_prefix: subnet_list(text, new_prefix),
                network=text,
                new_prefix=new_prefix,
            )
        )

    def supernet_str(text: str, new_prefix: int | None) -> str:
        network = ipaddress.ip_network(text)
        if new_prefix is None:
            return str(network.supernet())
        return str(network.supernet(new_prefix=new_prefix))

    for text, new_prefix in (
        ("192.168.1.0/24", None),
        ("192.168.1.0/24", 16),
        ("192.168.1.0/24", 0),
        ("0.0.0.0/0", None),
        ("192.168.1.0/24", 25),
        ("2001:db8::/32", 16),
        ("2001:db8::/32", None),
    ):
        cases.append(
            _case(
                f"supernet:{text}->{new_prefix}",
                lambda text=text, new_prefix=new_prefix: supernet_str(text, new_prefix),
                network=text,
                new_prefix=new_prefix,
            )
        )

    def exclude(text: str, other: str) -> list[str]:
        return [
            str(item)
            for item in ipaddress.ip_network(text).address_exclude(ipaddress.ip_network(other))
        ]

    for text, other in (
        ("192.168.1.0/24", "192.168.1.5/32"),
        ("192.168.1.0/24", "192.168.1.128/25"),
        ("192.168.1.0/24", "10.0.0.0/24"),
        ("192.168.1.0/24", "192.168.1.0/24"),
        ("192.168.1.0/24", "192.168.2.0/24"),
        ("2001:db8::/32", "2001:db8::/33"),
    ):
        cases.append(
            _case(
                f"address_exclude:{text} minus {other}",
                lambda text=text, other=other: exclude(text, other),
                network=text,
                excluded=other,
            )
        )

    def relation(text: str, other: str) -> dict[str, Any]:
        left = ipaddress.ip_network(text)
        right = ipaddress.ip_network(other)
        return {
            "overlaps": left.overlaps(right),
            "subnet_of": _attempt(lambda: left.subnet_of(right)),
            "supernet_of": _attempt(lambda: left.supernet_of(right)),
            "compare_networks": _attempt(lambda: left.compare_networks(right)),
        }

    for text, other in (
        ("192.168.1.0/24", "192.168.0.0/16"),
        ("192.168.0.0/16", "192.168.1.0/24"),
        ("192.168.1.0/24", "10.0.0.0/8"),
        ("192.168.1.0/24", "::/0"),
        ("2001:db8::/32", "2001:db8::/48"),
    ):
        cases.append(
            _case(
                f"relation:{text} vs {other}",
                lambda text=text, other=other: relation(text, other),
                left=text,
                right=other,
            )
        )

    def containment(text: str) -> dict[str, Any]:
        network = ipaddress.ip_network(text)
        address = ipaddress.ip_address("192.168.1.5" if network.version == 4 else "2001:db8::5")
        inner_network = ipaddress.ip_network(
            "192.168.1.128/25" if network.version == 4 else "2001:db8::/48"
        )
        return {
            "contains_address": address in network,
            "contains_network": inner_network in network,
            "contains_str": _attempt(
                lambda: ("192.168.1.5" if network.version == 4 else "2001:db8::5") in network
            ),
            "contains_int": _attempt(lambda: (int(address)) in network),
        }

    for text in ("192.168.1.0/24", "2001:db8::/32"):
        cases.append(
            _case(
                f"containment:{text}",
                lambda text=text: containment(text),
                network=text,
            )
        )

    def compare_networks() -> dict[str, Any]:
        a = ipaddress.IPv4Network("192.168.1.0/24")
        b = ipaddress.IPv4Network("192.168.1.0/25")
        c = ipaddress.IPv4Network("192.168.2.0/24")
        v6 = ipaddress.IPv6Network("::/0")
        return {
            "a_eq_rebuilt": a == ipaddress.IPv4Network("192.168.1.0/24"),
            "hash_equal": hash(a) == hash(ipaddress.IPv4Network("192.168.1.0/24")),
            "a_lt_b": a < b,
            "b_lt_a": b < a,
            "a_lt_c": a < c,
            "a_le_a": a <= a,
            "a_ge_a": a >= a,
            "eq_v6": a == v6,
            "lt_v6": _attempt(lambda: a < v6),
            "eq_str": a == "192.168.1.0/24",
            "eq_address": a == ipaddress.IPv4Address("192.168.1.0"),
            "lt_address": _attempt(lambda: a < ipaddress.IPv4Address("192.168.1.0")),
            "address_lt": _attempt(lambda: ipaddress.IPv4Address("192.168.1.0") < a),
        }

    cases.append(_case("compare_networks", compare_networks))
    return cases


# ---------------------------------------------------------------------------
# Interfaces
# ---------------------------------------------------------------------------

INTERFACE_CONSTRUCT_CASES: tuple[tuple[str, tuple[Any, ...]], ...] = (
    ("v4_prefix", ("192.168.1.10/24",)),
    ("v4_netmask", ("192.168.1.10/255.255.255.0",)),
    ("v4_hostmask", ("192.168.1.10/0.0.0.255",)),
    ("v4_non_contiguous", ("192.168.1.10/255.0.255.0",)),
    ("v4_bare", ("192.168.1.10",)),
    ("v4_bad_prefix", ("192.168.1.10/33",)),
    ("v4_empty", ("",)),
    ("v4_int", (3232235786,)),
    ("v4_tuple", ((3232235786, 24),)),
    ("v4_packed", (b"\xc0\xa8\x01\x0a",)),
    ("v4_bad_address", ("999.1.1.1/24",)),
    ("v6_prefix", ("2001:db8::1/64",)),
    ("v6_bad_prefix", ("2001:db8::/129",)),
    ("v6_scoped", ("fe80::1%eth0",)),
    ("v6_scoped_prefix", ("fe80::1%eth0/64",)),
)


def _interface_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for case_id, args in INTERFACE_CONSTRUCT_CASES:
        family = ipaddress.IPv6Interface if "v6" in case_id else ipaddress.IPv4Interface

        def build(family: Any = family, args: Any = args) -> str:
            return repr(family(*args))

        representable_args = [
            arg if isinstance(arg, (str, int, bool, type(None))) else repr(arg) for arg in args
        ]
        cases.append(_case(f"construct:{case_id}", build, args=representable_args))

    for text in (
        "192.168.1.10/24",
        "192.168.1.10/255.255.255.0",
        "192.168.1.10/0.0.0.255",
        "192.168.1.10",
        "2001:db8::1/64",
        "fe80::1%eth0/64",
    ):

        def fields(text: str = text) -> dict[str, Any]:
            interface = ipaddress.ip_interface(text)
            return {
                "str": str(interface),
                "repr": repr(interface),
                "ip": str(interface.ip),
                "network": str(interface.network),
                "netmask": str(interface.netmask),
                "hostmask": str(interface.hostmask),
                "prefixlen": interface.network.prefixlen,
                "with_prefixlen": interface.with_prefixlen,
                "with_netmask": interface.with_netmask,
                "with_hostmask": interface.with_hostmask,
                "int": int(interface),
                "packed_hex": interface.packed.hex(),
                "version": interface.version,
                "max_prefixlen": interface.max_prefixlen,
                "compressed": interface.compressed,
                "exploded": interface.exploded,
                "reverse_pointer": _attempt(lambda: interface.reverse_pointer),
                "scope_id": getattr(interface, "scope_id", None),
                "ipv4_mapped": str(interface.ipv4_mapped)
                if getattr(interface, "ipv4_mapped", None) is not None
                else None,
            }

        cases.append(_case(f"fields:{text}", fields, interface=text))

    def comparisons() -> dict[str, Any]:
        base = ipaddress.IPv4Interface("192.168.1.10/24")
        injected = ipaddress.IPv4Interface("192.168.1.10/32")
        bare_address = ipaddress.IPv4Address("192.168.1.10")
        v6 = ipaddress.IPv6Interface("2001:db8::1/64")
        return {
            "eq_same": base == ipaddress.IPv4Interface("192.168.1.10/24"),
            "eq_other_prefix": base == injected,
            "lt_other_prefix": base < injected,
            "gt_other_prefix": base > injected,
            "eq_bare_address": base == bare_address,
            "lt_bare_address": base < bare_address,
            "eq_v6": base == v6,
            "lt_v6": _attempt(lambda: base < v6),
            "hash_equal": hash(base) == hash(ipaddress.IPv4Interface("192.168.1.10/24")),
            "isinstance_of_address": isinstance(base, ipaddress.IPv4Address),
            "is_private": base.is_private,
            "is_global": base.is_global,
            "is_loopback": base.is_loopback,
        }

    cases.append(_case("compare:interfaces", comparisons))
    return cases


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------


def _utility_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    def summarize(first: str, last: str) -> list[str]:
        return [
            str(network)
            for network in ipaddress.summarize_address_range(
                ipaddress.ip_address(first), ipaddress.ip_address(last)
            )
        ]

    for first, last in (
        ("192.168.1.5", "192.168.1.5"),
        ("192.168.1.0", "192.168.1.255"),
        ("192.168.1.5", "192.168.1.10"),
        ("0.0.0.0", "255.255.255.255"),
        ("192.168.1.10", "192.168.1.5"),
        ("2001:db8::", "2001:db8::ff"),
        ("::", "::"),
        ("192.168.1.10", "::1"),
    ):
        cases.append(
            _case(
                f"summarize:{first}..{last}",
                lambda first=first, last=last: summarize(first, last),
                first=first,
                last=last,
            )
        )

    def collapse(networks: list[str]) -> list[str]:
        return [
            str(network)
            for network in ipaddress.collapse_addresses(
                [ipaddress.ip_network(text) for text in networks]
            )
        ]

    collapse_inputs = (
        ("adjacent", ["192.0.2.0/25", "192.0.2.128/25"]),
        ("overlap", ["192.0.2.0/24", "192.0.2.0/25"]),
        ("duplicates", ["192.0.2.0/24", "192.0.2.0/24"]),
        ("unsorted", ["192.0.2.128/25", "192.0.2.0/25", "10.0.0.0/8"]),
        ("non_contiguous", ["192.0.2.0/25", "192.0.3.0/25"]),
        ("nested", ["192.0.2.0/25", "192.0.2.0/24"]),
        ("v6_adjacent", ["2001:db8::/33", "2001:db8:8000::/33"]),
        ("v6_nested", ["2001:db8::/64", "2001:db8::/48"]),
        ("mixed_families", ["192.0.2.0/24", "2001:db8::/32"]),
        ("empty", []),
    )
    for label, networks in collapse_inputs:
        cases.append(
            _case(
                f"collapse:{label}",
                lambda networks=networks: collapse(networks),
                networks=networks,
            )
        )

    def mixed_key(label: str, value: Any) -> dict[str, Any]:
        return {"label": label, "key": [str(part) for part in ipaddress.get_mixed_type_key(value)]}

    for label, value in (
        ("v4_address", ipaddress.IPv4Address("1.2.3.4")),
        ("v6_address", ipaddress.IPv6Address("::1")),
        ("v4_network", ipaddress.IPv4Network("1.2.3.0/24")),
        ("v6_network", ipaddress.IPv6Network("::/0")),
        ("v4_interface", ipaddress.IPv4Interface("1.2.3.4/24")),
        ("v6_interface", ipaddress.IPv6Interface("::1/64")),
    ):
        cases.append(
            _case(
                f"mixed_key:{label}",
                lambda label=label, value=value: mixed_key(label, value),
            )
        )
    cases.append(
        _case(
            "mixed_sort",
            lambda: [
                str(item)
                for item in sorted(
                    [
                        ipaddress.IPv6Address("::1"),
                        ipaddress.IPv4Address("9.9.9.9"),
                        ipaddress.IPv4Address("1.1.1.1"),
                    ],
                    key=ipaddress.get_mixed_type_key,
                )
            ],
        )
    )
    for label, value in (
        ("v4_zero", 0),
        ("v4_16909060", 0x01020304),
        ("v4_max", 0xFFFFFFFF),
        ("v4_negative", -1),
        ("v4_overflow", 2**32),
        ("v4_bytes", b"\x01\x02\x03\x04"),
    ):
        cases.append(
            _case(
                f"v4_int_to_packed:{label}",
                lambda value=value: _packed_hex(lambda: ipaddress.v4_int_to_packed(value)),
                value=value if not isinstance(value, bytes) else {"hex": value.hex()},
            )
        )
    for label, value in (
        ("v6_zero", 0),
        ("v6_one", 1),
        ("v6_max", 2**128 - 1),
        ("v6_negative", -1),
        ("v6_overflow", 2**128),
    ):
        cases.append(
            _case(
                f"v6_int_to_packed:{label}",
                lambda value=value: _packed_hex(lambda: ipaddress.v6_int_to_packed(value)),
                value=value,
            )
        )
    for label, _value in (("v4", 32), ("v6", 128)):
        cases.append(
            _case(
                f"constant:{label}_length",
                lambda label=label: getattr(ipaddress, f"IPV{label.upper()}LENGTH"),
            )
        )
    return cases


def _packed_hex(fn: Callable[[], bytes]) -> str:
    return fn().hex()


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

ERROR_CASES: tuple[tuple[str, str, Callable[[], Any]], ...] = (
    (
        "invalid_ipv4_address",
        "octet_overflow",
        lambda: ipaddress.IPv4Address("256.0.0.1"),
    ),
    (
        "invalid_ipv4_address",
        "too_few_octets",
        lambda: ipaddress.IPv4Address("192.168.1"),
    ),
    (
        "invalid_ipv4_address",
        "leading_zero_octet",
        lambda: ipaddress.IPv4Address("192.168.001.010"),
    ),
    (
        "invalid_ipv4_address",
        "empty",
        lambda: ipaddress.IPv4Address(""),
    ),
    (
        "invalid_ipv4_address",
        "slash_in_address",
        lambda: ipaddress.IPv4Address("192.168.1.1/24"),
    ),
    (
        "invalid_ipv4_address",
        "integer_out_of_range",
        lambda: ipaddress.IPv4Address(2**32),
    ),
    (
        "invalid_ipv4_address",
        "integer_negative",
        lambda: ipaddress.IPv4Address(-1),
    ),
    (
        "invalid_ipv4_address",
        "packed_wrong_length",
        lambda: ipaddress.IPv4Address(b"\x01\x02\x03"),
    ),
    (
        "invalid_ipv6_address",
        "multiple_compressions",
        lambda: ipaddress.IPv6Address("1::2::3"),
    ),
    (
        "invalid_ipv6_address",
        "too_many_groups",
        lambda: ipaddress.IPv6Address("1:2:3:4:5:6:7:8:9"),
    ),
    (
        "invalid_ipv6_address",
        "leading_single_colon",
        lambda: ipaddress.IPv6Address(":1:2:3:4:5:6:7"),
    ),
    (
        "invalid_ipv6_address",
        "invalid_hex",
        lambda: ipaddress.IPv6Address("2001:db8::g"),
    ),
    (
        "invalid_ipv6_address",
        "trailing_space",
        lambda: ipaddress.IPv6Address("2001:db8::1 "),
    ),
    (
        "invalid_ipv6_address",
        "slash_in_address",
        lambda: ipaddress.IPv6Address("::1/128"),
    ),
    (
        "invalid_ipv6_address",
        "integer_out_of_range",
        lambda: ipaddress.IPv6Address(2**128),
    ),
    (
        "invalid_ipv6_address",
        "integer_negative",
        lambda: ipaddress.IPv6Address(-1),
    ),
    (
        "invalid_ipv6_address",
        "packed_wrong_length",
        lambda: ipaddress.IPv6Address(b"\x00" * 15),
    ),
    (
        "invalid_network",
        "v4_host_bits_set",
        lambda: ipaddress.IPv4Network("192.168.1.10/24"),
    ),
    (
        "invalid_network",
        "v6_host_bits_set",
        lambda: ipaddress.IPv6Network("2001:db8::1/64"),
    ),
    (
        "invalid_network",
        "v4_missing_address",
        lambda: ipaddress.IPv4Network("/24"),
    ),
    (
        "invalid_prefix_length",
        "v4_prefix_33",
        lambda: ipaddress.IPv4Network("192.168.1.1/33"),
    ),
    (
        "invalid_prefix_length",
        "v4_prefix_negative",
        lambda: ipaddress.IPv4Network("192.168.1.1/-1"),
    ),
    (
        "invalid_prefix_length",
        "v4_prefix_empty",
        lambda: ipaddress.IPv4Network("192.168.1.0/"),
    ),
    (
        "invalid_prefix_length",
        "v4_prefix_plus_sign",
        lambda: ipaddress.IPv4Network("192.168.1.0/+24"),
    ),
    (
        "invalid_prefix_length",
        "v6_prefix_129",
        lambda: ipaddress.IPv6Network("2001:db8::/129"),
    ),
    (
        "invalid_netmask",
        "v4_non_contiguous",
        lambda: ipaddress.IPv4Network("192.168.1.0/255.0.255.0"),
    ),
    (
        "invalid_netmask",
        "v4_octet_overflow",
        lambda: ipaddress.IPv4Network("192.168.1.0/255.255.255.256"),
    ),
    (
        "invalid_netmask",
        "v6_netmask_string",
        lambda: ipaddress.IPv6Network("2001:db8::/ffff:ffff::"),
    ),
    (
        "invalid_hostmask",
        "v4_non_contiguous",
        lambda: ipaddress.IPv4Network("192.168.1.0/255.255.0.255"),
    ),
    (
        "invalid_interface",
        "v4_bad_prefix",
        lambda: ipaddress.IPv4Interface("192.168.1.10/33"),
    ),
    (
        "invalid_interface",
        "v6_bad_prefix",
        lambda: ipaddress.IPv6Interface("2001:db8::/129"),
    ),
    (
        "invalid_interface",
        "empty",
        lambda: ipaddress.IPv4Interface(""),
    ),
    (
        "invalid_address_family",
        "ip_address_ambiguous",
        lambda: ipaddress.ip_address("1.2.3"),
    ),
    (
        "invalid_address_family",
        "summarize_mixed_families",
        lambda: list(
            ipaddress.summarize_address_range(
                ipaddress.IPv4Address("192.168.1.10"),
                ipaddress.IPv6Address("::1"),
            )
        ),
    ),
    (
        "invalid_address_family",
        "address_lt_v6",
        lambda: ipaddress.IPv4Address("1.2.3.4") < ipaddress.IPv6Address("::1"),
    ),
    (
        "invalid_address_family",
        "network_lt_v6",
        lambda: ipaddress.IPv4Network("1.2.3.0/24") < ipaddress.IPv6Network("::/0"),
    ),
    (
        "invalid_address_family",
        "interface_lt_v6",
        lambda: ipaddress.IPv4Interface("1.2.3.4/24") < ipaddress.IPv6Interface("::1/64"),
    ),
    (
        "invalid_address_family",
        "subnet_of_mixed",
        lambda: ipaddress.IPv4Network("192.168.1.0/24").subnet_of(ipaddress.IPv6Network("::/0")),
    ),
    (
        "mixed_network_collection",
        "collapse_mixed_families",
        lambda: list(
            ipaddress.collapse_addresses(
                [
                    ipaddress.IPv4Network("192.0.2.0/24"),
                    ipaddress.IPv6Network("2001:db8::/32"),
                ]
            )
        ),
    ),
    (
        "invalid_summarize_range",
        "reversed",
        lambda: list(
            ipaddress.summarize_address_range(
                ipaddress.IPv4Address("192.168.1.10"),
                ipaddress.IPv4Address("192.168.1.5"),
            )
        ),
    ),
    (
        "invalid_subnet_prefix",
        "shorter_than_network",
        lambda: list(ipaddress.IPv4Network("192.168.1.0/24").subnets(new_prefix=16)),
    ),
    (
        "invalid_subnet_prefix",
        "longer_than_max",
        lambda: list(ipaddress.IPv4Network("192.168.1.0/24").subnets(new_prefix=33)),
    ),
    (
        "invalid_supernet_prefix",
        "longer_than_network",
        lambda: ipaddress.IPv4Network("192.168.1.0/24").supernet(new_prefix=25),
    ),
    (
        "invalid_supernet_prefix",
        "negative",
        lambda: ipaddress.IPv4Network("192.168.1.0/24").supernet(new_prefix=-1),
    ),
    (
        "invalid_scope_identifier",
        "empty_scope",
        lambda: ipaddress.IPv6Address("fe80::1%"),
    ),
    (
        "invalid_scope_identifier",
        "double_percent",
        lambda: ipaddress.IPv6Address("fe80::1%%"),
    ),
    (
        "invalid_scope_identifier",
        "double_scope",
        lambda: ipaddress.IPv6Address("fe80::1%eth0%1"),
    ),
    (
        "invalid_scope_identifier",
        "slash_after_scope",
        lambda: ipaddress.IPv6Address("fe80::1%eth/0"),
    ),
    (
        "invalid_exclusion",
        "outside_network",
        lambda: list(
            ipaddress.IPv4Network("192.168.1.0/24").address_exclude(
                ipaddress.IPv4Network("10.0.0.0/24")
            )
        ),
    ),
    (
        "invalid_constructor_input_type",
        "ip_address_none",
        lambda: ipaddress.ip_address(None),
    ),
    (
        "invalid_constructor_input_type",
        "network_tuple_too_long",
        lambda: ipaddress.IPv4Network((1, 2, 3)),
    ),
    (
        "invalid_constructor_input_type",
        "network_non_string",
        lambda: ipaddress.IPv4Network([1, 2, 3]),
    ),
    (
        "invalid_constructor_input_type",
        "contains_string",
        lambda: "192.168.1.5" in ipaddress.IPv4Network("192.168.1.0/24"),
    ),
)


def _error_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for category, label, fn in ERROR_CASES:
        record = _case(f"{category}:{label}", fn, category=category, label=label)
        result = record["result"]
        if result["ok"]:
            record["error"] = None
        else:
            record["error"] = {
                "type": result["error_type"],
                "message": result["error_message"],
            }
        cases.append(record)
    return cases


def build_documents() -> dict[str, dict[str, Any]]:
    _require_oracle()
    ipv4_cases = _ipv4_cases()
    ipv4_cases.extend(_ipv4_network_boundary_cases())
    ipv6_cases = _ipv6_cases()
    ipv6_cases.extend(_ipv6_network_boundary_cases())
    network_cases = _network_construct_cases()
    network_cases.extend(_network_operation_cases())
    return {
        "ipv4_results.json": _document("ipv4", ipv4_cases),
        "ipv6_results.json": _document("ipv6", ipv6_cases),
        "network_results.json": _document("network", network_cases),
        "interface_results.json": _document("interface", _interface_cases()),
        "utility_results.json": _document("utility", _utility_cases()),
        "errors.json": _document("errors", _error_cases()),
    }


def canonical_json(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROBES_DIR,
        help=f"directory for result JSON files (default: {PROBES_DIR})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="regenerate and compare against stored results instead of writing",
    )
    args = parser.parse_args(argv)
    documents = build_documents()
    if args.check:
        for name, document in documents.items():
            path = args.output_dir / name
            if not path.is_file():
                print(f"missing result file: {path}", file=sys.stderr)
                return 1
            if path.read_text(encoding="utf-8") != canonical_json(document):
                print(f"CPython probe result drift detected in {path}", file=sys.stderr)
                return 1
            print(f"CPython probe results match stored result: {path}")
        return 0
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, document in documents.items():
        path = args.output_dir / name
        path.write_text(canonical_json(document), encoding="utf-8")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
