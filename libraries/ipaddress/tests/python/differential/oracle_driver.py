#!/usr/bin/env python3
"""CPython 3.12.3 ``ipaddress`` oracle driver for differential tests.

The driver refuses to run under any interpreter other than CPython 3.12.3 and
reads a JSON document on stdin describing independent cases. Each case has an
``id``, a ``kind`` and ``args``; an optional ``reference_args`` is evaluated
with the same handler and returned as ``reference`` (used to verify
documented scope deviations against CPython's own unscoped semantics).
"""

from __future__ import annotations

import ipaddress as ip
import json
import sys


def require_oracle() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise SystemExit(
            "oracle_driver.py requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version_info[:3]} at {sys.executable}"
        )


def bool_text(value: bool) -> str:
    return "1" if value else "0"


def flags_of(obj, version: int) -> str:
    bits = 0
    if obj.is_private:
        bits |= 1
    if obj.is_global:
        bits |= 2
    if obj.is_reserved:
        bits |= 4
    if obj.is_loopback:
        bits |= 8
    if obj.is_link_local:
        bits |= 16
    if obj.is_multicast:
        bits |= 32
    if obj.is_unspecified:
        bits |= 64
    if version == 6 and obj.is_site_local:
        bits |= 128
    return str(bits)


def fields_result(fields: dict[str, str]) -> dict[str, object]:
    return {"status": "ok", "fields": fields}


def lines_result(lines: list[str]) -> dict[str, object]:
    return {"status": "ok", "lines": lines}


def address_class(version: int):
    return ip.IPv4Address if version == 4 else ip.IPv6Address


def network_class(version: int):
    return ip.IPv4Network if version == 4 else ip.IPv6Network


def interface_class(version: int):
    return ip.IPv4Interface if version == 4 else ip.IPv6Interface


def address_fields(address) -> dict[str, str]:
    version = address.version
    if version == 6:
        scope = address.scope_id
        scope_present = "1" if scope is not None else "0"
        scope_text = scope if scope is not None else ""
    else:
        scope_present = "0"
        scope_text = ""
    return {
        "version": str(version),
        "max_prefixlen": str(address.max_prefixlen),
        "canonical": str(address),
        "compressed": address.compressed,
        "scope_present": scope_present,
        "scope_id": scope_text,
        "to_int": str(int(address)),
        "packed": address.packed.hex(),
        "flags": flags_of(address, version),
    }


def network_fields(network) -> dict[str, str]:
    return {
        "version": str(network.version),
        "max_prefixlen": str(network.max_prefixlen),
        "canonical": str(network),
        "network_address": str(network.network_address),
        "broadcast_address": str(network.broadcast_address),
        "netmask": str(network.netmask),
        "hostmask": str(network.hostmask),
        "prefixlen": str(network.prefixlen),
        "num_addresses": str(network.num_addresses),
        "with_prefixlen": network.with_prefixlen,
        "with_netmask": network.with_netmask,
        "with_hostmask": network.with_hostmask,
        "compressed": network.compressed,
        "flags": flags_of(network, network.version),
    }


def interface_fields(interface) -> dict[str, str]:
    version = interface.version
    if version == 6:
        scope = interface.scope_id
        scope_present = "1" if scope is not None else "0"
        scope_text = scope if scope is not None else ""
        mapped = interface.ipv4_mapped
        mapped_present = "1" if mapped is not None else "0"
        mapped_text = str(mapped) if mapped is not None else ""
        six = interface.sixtofour
        six_present = "1" if six is not None else "0"
        six_text = str(six) if six is not None else ""
    else:
        scope_present = "0"
        scope_text = ""
        mapped_present = "0"
        mapped_text = ""
        six_present = "0"
        six_text = ""
    return {
        "version": str(version),
        "max_prefixlen": str(interface.max_prefixlen),
        "canonical": str(interface),
        "network": str(interface.network),
        "netmask": str(interface.netmask),
        "hostmask": str(interface.hostmask),
        "prefixlen": str(interface.network.prefixlen),
        "compressed": interface.compressed,
        "exploded": interface.exploded,
        "to_int": str(int(interface)),
        "packed": interface.packed.hex(),
        "scope_present": scope_present,
        "scope_id": scope_text,
        "ipv4_mapped_present": mapped_present,
        "ipv4_mapped": mapped_text,
        "sixtofour_present": six_present,
        "sixtofour": six_text,
        "flags": flags_of(interface, version),
    }


def cmp_fields(a, b) -> dict[str, str]:
    equal = a == b
    consistent = (not equal) or (hash(a) == hash(b))
    return {
        "eq": bool_text(equal),
        "lt": bool_text(a < b),
        "gt": bool_text(a > b),
        "hash_consistent": bool_text(consistent),
    }


# ---------------------------------------------------------------------------
# Address handlers
# ---------------------------------------------------------------------------


def h_address_parse(args):
    address = address_class(int(args["version"]))(args["text"])
    return fields_result(address_fields(address))


def h_address_exploded(args):
    address = address_class(int(args["version"]))(args["text"])
    return fields_result({"exploded": address.exploded})


def h_address_reverse(args):
    address = address_class(int(args["version"]))(args["text"])
    return fields_result({"reverse_pointer": address.reverse_pointer})


def h_address_int(args):
    version = int(args["version"])
    value = int(args["value_hex"], 16)
    address = address_class(version)(value)
    return fields_result(address_fields(address))


def h_address_packed(args):
    version = int(args["version"])
    raw = bytes.fromhex(args["packed_hex"])
    address = address_class(version)(raw)
    return fields_result(address_fields(address))


def h_address_cmp(args):
    version = int(args["version"])
    cls = address_class(version)
    a = cls(args["a"])
    b = cls(args["b"])
    return fields_result(cmp_fields(a, b))


def h_address_embedded(args):
    address = ip.IPv6Address(args["text"])
    scope = address.scope_id
    mapped = address.ipv4_mapped
    six = address.sixtofour
    teredo = address.teredo
    fields = {
        "scope_present": "1" if scope is not None else "0",
        "scope_id": scope if scope is not None else "",
        "ipv4_mapped_present": "1" if mapped is not None else "0",
        "ipv4_mapped": str(mapped) if mapped is not None else "",
        "sixtofour_present": "1" if six is not None else "0",
        "sixtofour": str(six) if six is not None else "",
        "teredo_present": "1" if teredo is not None else "0",
        "teredo_server": str(teredo[0]) if teredo is not None else "",
        "teredo_client": str(teredo[1]) if teredo is not None else "",
    }
    return fields_result(fields)


# ---------------------------------------------------------------------------
# Network handlers
# ---------------------------------------------------------------------------


def h_network_parse(args):
    version = int(args["version"])
    network = network_class(version)(args["text"], strict=bool(args["strict"]))
    return fields_result(network_fields(network))


def h_network_typed(args):
    version = int(args["version"])
    network = network_class(version)(
        (args["address"], int(args["prefix"])), strict=bool(args["strict"])
    )
    return fields_result(network_fields(network))


def h_network_hosts(args):
    version = int(args["version"])
    network = network_class(version)(args["text"])
    limit = int(args["limit"])
    lines: list[str] = []
    for index, host in enumerate(network.hosts()):
        if index >= limit:
            break
        lines.append(str(host))
    return lines_result(lines)


def h_network_subnets(args):
    version = int(args["version"])
    network = network_class(version)(args["text"])
    limit = int(args["limit"])
    new_prefix = args["new_prefix"]
    iterator = (
        network.subnets() if new_prefix is None else network.subnets(new_prefix=int(new_prefix))
    )
    lines: list[str] = []
    for index, subnet in enumerate(iterator):
        if index >= limit:
            break
        lines.append(str(subnet))
    return lines_result(lines)


def h_network_supernet(args):
    version = int(args["version"])
    network = network_class(version)(args["text"])
    new_prefix = args["new_prefix"]
    result = (
        network.supernet() if new_prefix is None else network.supernet(new_prefix=int(new_prefix))
    )
    return fields_result({"network": str(result)})


def h_network_exclude(args):
    version = int(args["version"])
    cls = network_class(version)
    network = cls(args["text"])
    other = cls(args["other"])
    return lines_result([str(item) for item in network.address_exclude(other)])


def h_network_relation(args):
    version = int(args["version"])
    cls = network_class(version)
    a = cls(args["a"])
    b = cls(args["b"])
    relation = args["relation"]
    if relation == "overlaps":
        result = a.overlaps(b)
    elif relation == "subnet_of":
        result = a.subnet_of(b)
    elif relation == "supernet_of":
        result = a.supernet_of(b)
    else:
        raise ValueError(f"unknown relation {relation!r}")
    return fields_result({"result": bool_text(result)})


def h_network_contains(args):
    version = int(args["version"])
    network = network_class(version)(args["network"])
    address = address_class(version)(args["address"])
    return fields_result({"contains": bool_text(address in network)})


def h_network_cmp(args):
    version = int(args["version"])
    cls = network_class(version)
    a = cls(args["a"])
    b = cls(args["b"])
    return fields_result(cmp_fields(a, b))


def h_network_reverse(args):
    version = int(args["version"])
    network = network_class(version)(args["text"])
    return fields_result({"reverse_pointer": network.reverse_pointer})


def h_network_exploded(args):
    version = int(args["version"])
    network = network_class(version)(args["text"])
    return fields_result({"exploded": network.exploded})


# ---------------------------------------------------------------------------
# Interface handlers
# ---------------------------------------------------------------------------


def h_interface_parse(args):
    interface = interface_class(int(args["version"]))(args["text"])
    return fields_result(interface_fields(interface))


def h_interface_ip(args):
    interface = interface_class(int(args["version"]))(args["text"])
    return fields_result({"ip": str(interface.ip)})


def h_interface_with(args):
    interface = interface_class(int(args["version"]))(args["text"])
    return fields_result(
        {
            "with_prefixlen": interface.with_prefixlen,
            "with_netmask": interface.with_netmask,
            "with_hostmask": interface.with_hostmask,
        }
    )


def h_interface_reverse(args):
    interface = interface_class(int(args["version"]))(args["text"])
    return fields_result({"reverse_pointer": interface.reverse_pointer})


def h_interface_cmp(args):
    version = int(args["version"])
    cls = interface_class(version)
    a = cls(args["a"])
    b = cls(args["b"])
    return fields_result(cmp_fields(a, b))


# ---------------------------------------------------------------------------
# Utility handler
# ---------------------------------------------------------------------------


def h_summarize(args):
    version = int(args["version"])
    cls = address_class(version)
    first = cls(args["first"])
    last = cls(args["last"])
    networks = ip.summarize_address_range(first, last)
    return lines_result([str(network) for network in networks])


def h_collapse(args):
    version = int(args["version"])
    cls = network_class(version)
    networks = [cls(text) for text in args["networks"]]
    collapsed = ip.collapse_addresses(networks)
    return lines_result([str(network) for network in collapsed])


def h_packed_convert(args):
    version = int(args["version"])
    value = int(args["value_hex"], 16)
    converter = ip.v4_int_to_packed if version == 4 else ip.v6_int_to_packed
    return fields_result({"packed": converter(value).hex()})


# ---------------------------------------------------------------------------
# Factory and tagged-wrapper handlers
# ---------------------------------------------------------------------------


def h_factory_address(args):
    address = ip.ip_address(args["text"])
    return fields_result(
        {
            "version": str(address.version),
            "canonical": str(address),
            "packed": address.packed.hex(),
            "flags": flags_of(address, address.version),
        }
    )


def h_factory_network(args):
    network = ip.ip_network(args["text"], strict=bool(args["strict"]))
    return fields_result(
        {
            "version": str(network.version),
            "canonical": str(network),
            "network_address": str(network.network_address),
            "broadcast_address": str(network.broadcast_address),
            "netmask": str(network.netmask),
            "hostmask": str(network.hostmask),
            "prefixlen": str(network.prefixlen),
            "num_addresses": str(network.num_addresses),
            "with_prefixlen": network.with_prefixlen,
            "with_netmask": network.with_netmask,
            "with_hostmask": network.with_hostmask,
            "compressed": network.compressed,
            "flags": flags_of(network, network.version),
        }
    )


def h_factory_interface(args):
    interface = ip.ip_interface(args["text"])
    return fields_result(
        {
            "version": str(interface.version),
            "canonical": str(interface),
            "network": str(interface.network),
            "netmask": str(interface.netmask),
            "hostmask": str(interface.hostmask),
            "prefixlen": str(interface.network.prefixlen),
            "compressed": interface.compressed,
            "exploded": interface.exploded,
            "flags": flags_of(interface, interface.version),
        }
    )


def factory_object(subject: str, text: str):
    if subject == "address":
        return ip.ip_address(text)
    if subject == "network":
        return ip.ip_network(text)
    if subject == "interface":
        return ip.ip_interface(text)
    raise ValueError(f"unknown tagged subject {subject!r}")


def h_tagged_cmp(args):
    subject = args["subject"]
    a = factory_object(subject, args["a"])
    b = factory_object(subject, args["b"])
    key_a = ip.get_mixed_type_key(a)
    key_b = ip.get_mixed_type_key(b)
    return fields_result(
        {
            "eq": bool_text(a == b),
            "lt": bool_text(key_a < key_b),
            "gt": bool_text(key_a > key_b),
            "a_version": str(a.version),
            "b_version": str(b.version),
        }
    )


def h_tagged_as(args):
    obj = factory_object(args["subject"], args["text"])
    if obj.version == 4:
        return fields_result(
            {
                "version": "4",
                "as_ipv4_present": "1",
                "as_ipv4": str(obj),
                "as_ipv6_present": "0",
                "as_ipv6": "",
            }
        )
    return fields_result(
        {
            "version": "6",
            "as_ipv4_present": "0",
            "as_ipv4": "",
            "as_ipv6_present": "1",
            "as_ipv6": str(obj),
        }
    )


def h_repeat(args):
    subject = args["subject"]
    version = int(args["version"])
    text = args["text"]
    count = int(args["count"])
    if subject == "address":
        cls = address_class(version)
    elif subject == "network":
        cls = network_class(version)
    elif subject == "interface":
        cls = interface_class(version)
    else:
        raise ValueError(f"unknown repeat subject {subject!r}")
    canonical = None
    stable = True
    for _ in range(count):
        item = cls(text)
        rendered = str(item)
        if canonical is None:
            canonical = rendered
        elif rendered != canonical:
            stable = False
    return fields_result({"canonical": canonical or "", "stable": bool_text(stable)})


# ---------------------------------------------------------------------------
# Typed / documented-deviation handlers (no Mojo request is issued)
# ---------------------------------------------------------------------------


def h_collapse_mixed(args):
    networks = [ip.ip_network(text) for text in args["networks"]]
    return lines_result([str(n) for n in ip.collapse_addresses(networks)])


def h_summarize_mixed(args):
    first = ip.ip_address(args["first"])
    last = ip.ip_address(args["last"])
    return lines_result([str(n) for n in ip.summarize_address_range(first, last)])


def h_cross_family_cmp(args):
    a = factory_object(args["subject"], args["a"])
    b = factory_object(args["subject"], args["b"])
    return fields_result({"lt": bool_text(a < b)})


HANDLERS = {
    "address_parse": h_address_parse,
    "address_exploded": h_address_exploded,
    "address_reverse": h_address_reverse,
    "address_int": h_address_int,
    "address_packed": h_address_packed,
    "address_cmp": h_address_cmp,
    "address_embedded": h_address_embedded,
    "network_parse": h_network_parse,
    "network_typed": h_network_typed,
    "network_hosts": h_network_hosts,
    "network_subnets": h_network_subnets,
    "network_supernet": h_network_supernet,
    "network_exclude": h_network_exclude,
    "network_relation": h_network_relation,
    "network_contains": h_network_contains,
    "network_cmp": h_network_cmp,
    "network_reverse": h_network_reverse,
    "network_exploded": h_network_exploded,
    "interface_parse": h_interface_parse,
    "interface_ip": h_interface_ip,
    "interface_with": h_interface_with,
    "interface_reverse": h_interface_reverse,
    "interface_cmp": h_interface_cmp,
    "summarize": h_summarize,
    "collapse": h_collapse,
    "packed_convert": h_packed_convert,
    "factory_address": h_factory_address,
    "factory_network": h_factory_network,
    "factory_interface": h_factory_interface,
    "tagged_cmp": h_tagged_cmp,
    "tagged_as": h_tagged_as,
    "repeat": h_repeat,
    "collapse_mixed": h_collapse_mixed,
    "summarize_mixed": h_summarize_mixed,
    "cross_family_cmp": h_cross_family_cmp,
}


def execute(kind: str, args: dict[str, object]) -> dict[str, object]:
    handler = HANDLERS.get(kind)
    if handler is None:
        return {
            "status": "error",
            "error": {
                "type": "UnknownKind",
                "message": f"no oracle handler for kind {kind!r}",
            },
        }
    try:
        return handler(args)
    except Exception as exc:  # noqa: BLE001 - oracle records exact type/message
        return {
            "status": "error",
            "error": {"type": type(exc).__name__, "message": str(exc)},
        }


def main() -> int:
    require_oracle()
    document = json.loads(sys.stdin.read())
    results = []
    for case in document["cases"]:
        entry = {
            "id": case["id"],
            "result": execute(case["kind"], case["args"]),
        }
        reference_args = case.get("reference_args")
        if reference_args is not None:
            reference_kind = case.get("reference_kind") or case["kind"]
            entry["reference"] = execute(reference_kind, reference_args)
        results.append(entry)
    sys.stdout.write(json.dumps({"results": results}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
