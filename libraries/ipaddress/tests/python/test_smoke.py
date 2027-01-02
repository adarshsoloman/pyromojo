"""Lightweight smoke tests for the native mojo_ipaddress package.

These exercise the private framed CLI built from the native Mojo
implementation, with expectations recorded from CPython 3.12.3 (see the
Phase 1 probes). They are not the Phase 3 differential suite.
"""

from __future__ import annotations

from pathlib import Path

from smoke_support import (
    FLAG_GLOBAL,
    FLAG_LINK_LOCAL,
    FLAG_LOOPBACK,
    FLAG_MULTICAST,
    FLAG_PRIVATE,
    FLAG_RESERVED,
    FLAG_SITE_LOCAL,
    FLAG_UNSPECIFIED,
    encode_address_request,
    encode_collapse_request,
    encode_contains_request,
    encode_hosts_request,
    encode_interface_request,
    encode_network_request,
    encode_subnets_request,
    encode_summarize_request,
    error_text,
    ok_fields,
    ok_lines,
    run_cli,
)


def test_ipv4_smoke(ipaddress_cli: Path) -> None:
    requests = [
        encode_address_request("192.168.1.10"),
        encode_address_request("100.64.0.1"),
        encode_address_request("8.8.8.8"),
        encode_address_request("240.0.0.1"),
        encode_address_request("0.0.0.0"),
        encode_address_request("224.0.0.1"),
    ]
    responses = run_cli(ipaddress_cli, requests)
    first = ok_fields(responses[0])
    assert first["version"] == "4"
    assert first["canonical"] == "192.168.1.10"
    assert first["compressed"] == "192.168.1.10"
    assert first["exploded"] == "192.168.1.10"
    assert first["packed"] == "c0a8010a"
    assert first["reverse"] == "10.1.168.192.in-addr.arpa"
    assert int(first["flags"]) == FLAG_PRIVATE

    assert int(ok_fields(responses[1])["flags"]) == 0
    assert int(ok_fields(responses[2])["flags"]) == FLAG_GLOBAL
    assert int(ok_fields(responses[3])["flags"]) == FLAG_PRIVATE | FLAG_RESERVED
    assert int(ok_fields(responses[4])["flags"]) == FLAG_PRIVATE | FLAG_UNSPECIFIED
    assert int(ok_fields(responses[5])["flags"]) == FLAG_GLOBAL | FLAG_MULTICAST


def test_ipv6_smoke(ipaddress_cli: Path) -> None:
    requests = [
        encode_address_request("2001:0db8:0000:0000:0000:0000:0000:0001"),
        encode_address_request("fe80::1%eth0"),
        encode_address_request("::1"),
        encode_address_request("fec0::1"),
        encode_address_request("::ffff:192.0.2.1"),
    ]
    responses = run_cli(ipaddress_cli, requests)
    first = ok_fields(responses[0])
    assert first["version"] == "6"
    assert first["canonical"] == "2001:db8::1"
    assert first["compressed"] == "2001:db8::1"
    assert first["exploded"] == "2001:0db8:0000:0000:0000:0000:0000:0001"
    assert first["packed"] == "20010db8000000000000000000000001"
    assert (
        first["reverse"]
        == "1.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.8.b.d.0.1.0.0.2.ip6.arpa"
    )
    assert int(first["flags"]) == FLAG_PRIVATE

    scoped = ok_fields(responses[1])
    assert scoped["canonical"] == "fe80::1%eth0"
    assert scoped["compressed"] == "fe80::1%eth0"
    assert scoped["exploded"] == "fe80:0000:0000:0000:0000:0000:0000:0001"
    assert int(scoped["flags"]) == FLAG_PRIVATE | FLAG_LINK_LOCAL

    assert int(ok_fields(responses[2])["flags"]) == FLAG_PRIVATE | FLAG_RESERVED | FLAG_LOOPBACK
    assert int(ok_fields(responses[3])["flags"]) == FLAG_GLOBAL | FLAG_SITE_LOCAL
    mapped = ok_fields(responses[4])
    assert mapped["canonical"] == "::ffff:c000:201"
    assert int(mapped["flags"]) == FLAG_PRIVATE | FLAG_RESERVED


def test_network_smoke(ipaddress_cli: Path) -> None:
    requests = [
        encode_network_request("192.168.1.0/24"),
        encode_network_request("192.168.1.10/24", strict=False),
        encode_network_request("192.168.1.10/24", strict=True),
        encode_network_request("2001:db8::/32"),
        encode_contains_request("192.168.1.0/24", "192.168.1.5"),
        encode_contains_request("192.168.1.0/24", "192.168.2.5"),
        encode_contains_request("2001:db8::/32", "2001:db8::1"),
    ]
    responses = run_cli(ipaddress_cli, requests)
    first = ok_fields(responses[0])
    assert first["version"] == "4"
    assert first["str"] == "192.168.1.0/24"
    assert first["network_address"] == "192.168.1.0"
    assert first["broadcast_address"] == "192.168.1.255"
    assert first["netmask"] == "255.255.255.0"
    assert first["hostmask"] == "0.0.0.255"
    assert first["prefixlen"] == "24"
    assert first["num_addresses"] == "256"
    assert first["with_prefixlen"] == "192.168.1.0/24"
    assert first["with_netmask"] == "192.168.1.0/255.255.255.0"
    assert first["with_hostmask"] == "192.168.1.0/0.0.0.255"
    assert int(first["flags"]) == FLAG_PRIVATE

    assert ok_fields(responses[1])["str"] == "192.168.1.0/24"
    assert "192.168.1.10/24 has host bits set" in error_text(responses[2])

    v6 = ok_fields(responses[3])
    assert v6["version"] == "6"
    assert v6["str"] == "2001:db8::/32"
    assert v6["broadcast_address"] == "2001:db8:ffff:ffff:ffff:ffff:ffff:ffff"
    assert v6["netmask"] == "ffff:ffff::"
    assert v6["hostmask"] == "::ffff:ffff:ffff:ffff:ffff:ffff"
    assert v6["prefixlen"] == "32"
    assert v6["num_addresses"] == "79228162514264337593543950336"
    assert v6["with_netmask"] == "2001:db8::/ffff:ffff::"
    assert int(v6["flags"]) == FLAG_PRIVATE

    assert ok_fields(responses[4])["contains"] == "1"
    assert ok_fields(responses[5])["contains"] == "0"
    assert ok_fields(responses[6])["contains"] == "1"


def test_subnets_and_hosts_smoke(ipaddress_cli: Path) -> None:
    requests = [
        encode_subnets_request("192.168.1.0/24", new_prefix=26),
        encode_subnets_request("192.168.1.0/24"),
        encode_subnets_request("2001:db8::/32", new_prefix=48, limit=2),
        encode_subnets_request("192.168.1.0/24", new_prefix=16),
        encode_hosts_request("192.168.1.0/30"),
        encode_hosts_request("192.168.1.0/31"),
        encode_hosts_request("2001:db8::/126"),
        encode_hosts_request("0.0.0.0/0", limit=2),
    ]
    responses = run_cli(ipaddress_cli, requests)
    assert ok_lines(responses[0]) == [
        "192.168.1.0/26",
        "192.168.1.64/26",
        "192.168.1.128/26",
        "192.168.1.192/26",
    ]
    assert ok_lines(responses[1]) == [
        "192.168.1.0/25",
        "192.168.1.128/25",
    ]
    assert ok_lines(responses[2]) == ["2001:db8::/48", "2001:db8:1::/48"]
    assert "new prefix must be longer" in error_text(responses[3])
    assert ok_lines(responses[4]) == ["192.168.1.1", "192.168.1.2"]
    assert ok_lines(responses[5]) == ["192.168.1.0", "192.168.1.1"]
    assert ok_lines(responses[6]) == [
        "2001:db8::1",
        "2001:db8::2",
        "2001:db8::3",
    ]
    assert ok_lines(responses[7]) == ["0.0.0.1", "0.0.0.2"]


def test_summarize_and_collapse_smoke(ipaddress_cli: Path) -> None:
    requests = [
        encode_summarize_request("192.168.1.5", "192.168.1.10"),
        encode_summarize_request("192.168.1.0", "192.168.1.255"),
        encode_summarize_request("2001:db8::", "2001:db8::ff"),
        encode_summarize_request("192.168.1.10", "192.168.1.5"),
        encode_collapse_request(["192.0.2.128/25", "192.0.2.0/25"]),
        encode_collapse_request(["192.0.2.128/25", "192.0.2.0/25", "10.0.0.0/8"]),
        encode_collapse_request([]),
    ]
    responses = run_cli(ipaddress_cli, requests)
    assert ok_lines(responses[0]) == [
        "192.168.1.5/32",
        "192.168.1.6/31",
        "192.168.1.8/31",
        "192.168.1.10/32",
    ]
    assert ok_lines(responses[1]) == ["192.168.1.0/24"]
    assert ok_lines(responses[2]) == ["2001:db8::/120"]
    assert "last IP address must be greater than first" in error_text(responses[3])
    assert ok_lines(responses[4]) == ["192.0.2.0/24"]
    assert ok_lines(responses[5]) == ["10.0.0.0/8", "192.0.2.0/24"]
    assert ok_lines(responses[6]) == []


def test_interface_smoke(ipaddress_cli: Path) -> None:
    requests = [
        encode_interface_request("192.168.1.10/24"),
        encode_interface_request("2001:db8::1/64"),
        encode_interface_request("fe80::1%eth0/64"),
        encode_interface_request("192.168.1.10"),
    ]
    responses = run_cli(ipaddress_cli, requests)
    v4 = ok_fields(responses[0])
    assert v4["version"] == "4"
    assert v4["str"] == "192.168.1.10/24"
    assert v4["ip"] == "192.168.1.10"
    assert v4["network"] == "192.168.1.0/24"
    assert v4["netmask"] == "255.255.255.0"
    assert v4["hostmask"] == "0.0.0.255"
    assert v4["prefixlen"] == "24"
    assert v4["with_prefixlen"] == "192.168.1.10/24"
    assert v4["with_netmask"] == "192.168.1.10/255.255.255.0"
    assert v4["with_hostmask"] == "192.168.1.10/0.0.0.255"
    assert int(v4["flags"]) == FLAG_PRIVATE

    v6 = ok_fields(responses[1])
    assert v6["version"] == "6"
    assert v6["str"] == "2001:db8::1/64"
    assert v6["ip"] == "2001:db8::1"
    assert v6["network"] == "2001:db8::/64"
    assert v6["netmask"] == "ffff:ffff:ffff:ffff::"
    assert v6["prefixlen"] == "64"

    scoped = ok_fields(responses[2])
    assert scoped["str"] == "fe80::1%eth0/64"
    assert scoped["ip"] == "fe80::1%eth0"
    assert scoped["network"] == "fe80::/64"
    assert scoped["with_prefixlen"] == "fe80::1%eth0/64"
    assert int(scoped["flags"]) == FLAG_PRIVATE | FLAG_LINK_LOCAL

    assert ok_fields(responses[3])["str"] == "192.168.1.10/32"


def test_errors_smoke(ipaddress_cli: Path) -> None:
    requests = [
        encode_address_request("not-an-address"),
        encode_network_request("192.168.1.0/33"),
        encode_interface_request(""),
        encode_network_request("not-a-network"),
        encode_summarize_request("192.168.1.10", "192.168.1.5"),
        encode_network_request("192.168.1.10/24"),
    ]
    responses = run_cli(ipaddress_cli, requests)
    assert "does not appear to be an IPv4 or IPv6 address" in error_text(responses[0])
    assert "does not appear to be an IPv4 or IPv6 network" in error_text(responses[1])
    assert "does not appear to be an IPv4 or IPv6 interface" in error_text(responses[2])
    assert "does not appear to be an IPv4 or IPv6 network" in error_text(responses[3])
    assert error_text(responses[4]).startswith("range:")
    assert "192.168.1.10/24 has host bits set" in error_text(responses[5])
