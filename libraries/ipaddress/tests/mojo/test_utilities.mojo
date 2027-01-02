"""Native utility, factory, and tagged-wrapper tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_ipaddress import (
    IPAddress,
    IPInterface,
    IPNetwork,
    IPv4Address,
    IPv4Interface,
    IPv4Network,
    IPv6Address,
    IPv6Interface,
    IPv6Network,
    collapse_addresses,
    ip_address,
    ip_interface,
    ip_network,
    summarize_address_range,
    v4_int_to_packed,
    v6_int_to_packed,
)
from test_support import hex_of


def test_summarize_address_range() raises:
    var single = summarize_address_range(
        IPv4Address("192.168.1.5"), IPv4Address("192.168.1.5")
    )
    assert_equal(len(single), 1)
    assert_equal(single[0].to_string(), String("192.168.1.5/32"))

    var whole = summarize_address_range(
        IPv4Address("192.168.1.0"), IPv4Address("192.168.1.255")
    )
    assert_equal(len(whole), 1)
    assert_equal(whole[0].to_string(), String("192.168.1.0/24"))

    var partial = summarize_address_range(
        IPv4Address("192.168.1.5"), IPv4Address("192.168.1.10")
    )
    assert_equal(len(partial), 4)
    assert_equal(partial[0].to_string(), String("192.168.1.5/32"))
    assert_equal(partial[1].to_string(), String("192.168.1.6/31"))
    assert_equal(partial[2].to_string(), String("192.168.1.8/31"))
    assert_equal(partial[3].to_string(), String("192.168.1.10/32"))

    var everything = summarize_address_range(
        IPv4Address("0.0.0.0"), IPv4Address("255.255.255.255")
    )
    assert_equal(len(everything), 1)
    assert_equal(everything[0].to_string(), String("0.0.0.0/0"))

    var v6 = summarize_address_range(
        IPv6Address("2001:db8::"), IPv6Address("2001:db8::ff")
    )
    assert_equal(len(v6), 1)
    assert_equal(v6[0].to_string(), String("2001:db8::/120"))

    var v6_single = summarize_address_range(
        IPv6Address("::"), IPv6Address("::")
    )
    assert_equal(len(v6_single), 1)
    assert_equal(v6_single[0].to_string(), String("::/128"))

    with assert_raises(contains="range: last IP address must be greater than first"):
        _ = summarize_address_range(
            IPv4Address("192.168.1.10"), IPv4Address("192.168.1.5")
        )
    with assert_raises(contains="range: last IP address must be greater than first"):
        _ = summarize_address_range(
            IPv6Address("2001:db8::ff"), IPv6Address("2001:db8::")
        )


def test_collapse_addresses() raises:
    var adjacent = List[IPv4Network]()
    adjacent.append(IPv4Network("192.0.2.0/25"))
    adjacent.append(IPv4Network("192.0.2.128/25"))
    var merged = collapse_addresses(adjacent)
    assert_equal(len(merged), 1)
    assert_equal(merged[0].to_string(), String("192.0.2.0/24"))

    var overlap = List[IPv4Network]()
    overlap.append(IPv4Network("192.0.2.0/24"))
    overlap.append(IPv4Network("192.0.2.0/25"))
    var overlap_result = collapse_addresses(overlap)
    assert_equal(len(overlap_result), 1)
    assert_equal(overlap_result[0].to_string(), String("192.0.2.0/24"))

    var duplicates = List[IPv4Network]()
    duplicates.append(IPv4Network("192.0.2.0/24"))
    duplicates.append(IPv4Network("192.0.2.0/24"))
    var duplicate_result = collapse_addresses(duplicates)
    assert_equal(len(duplicate_result), 1)
    assert_equal(duplicate_result[0].to_string(), String("192.0.2.0/24"))

    var unsorted = List[IPv4Network]()
    unsorted.append(IPv4Network("192.0.2.128/25"))
    unsorted.append(IPv4Network("192.0.2.0/25"))
    unsorted.append(IPv4Network("10.0.0.0/8"))
    var sorted_result = collapse_addresses(unsorted)
    assert_equal(len(sorted_result), 2)
    assert_equal(sorted_result[0].to_string(), String("10.0.0.0/8"))
    assert_equal(sorted_result[1].to_string(), String("192.0.2.0/24"))

    var non_contiguous = List[IPv4Network]()
    non_contiguous.append(IPv4Network("192.0.2.0/25"))
    non_contiguous.append(IPv4Network("192.0.3.0/25"))
    var preserved = collapse_addresses(non_contiguous)
    assert_equal(len(preserved), 2)
    assert_equal(preserved[0].to_string(), String("192.0.2.0/25"))
    assert_equal(preserved[1].to_string(), String("192.0.3.0/25"))

    var nested = List[IPv4Network]()
    nested.append(IPv4Network("192.0.2.0/25"))
    nested.append(IPv4Network("192.0.2.0/24"))
    var nested_result = collapse_addresses(nested)
    assert_equal(len(nested_result), 1)
    assert_equal(nested_result[0].to_string(), String("192.0.2.0/24"))

    var v6_adjacent = List[IPv6Network]()
    v6_adjacent.append(IPv6Network("2001:db8::/33"))
    v6_adjacent.append(IPv6Network("2001:db8:8000::/33"))
    var v6_merged = collapse_addresses(v6_adjacent)
    assert_equal(len(v6_merged), 1)
    assert_equal(v6_merged[0].to_string(), String("2001:db8::/32"))

    var v6_nested = List[IPv6Network]()
    v6_nested.append(IPv6Network("2001:db8::/64"))
    v6_nested.append(IPv6Network("2001:db8::/48"))
    var v6_nested_result = collapse_addresses(v6_nested)
    assert_equal(len(v6_nested_result), 1)
    assert_equal(v6_nested_result[0].to_string(), String("2001:db8::/48"))

    var empty = List[IPv4Network]()
    var empty_result = collapse_addresses(empty)
    assert_equal(len(empty_result), 0)


def test_packed_conversions() raises:
    assert_equal(hex_of(Span(v4_int_to_packed(UInt32(0)))), String("00000000"))
    assert_equal(hex_of(Span(v4_int_to_packed(UInt32(0x01020304)))), String("01020304"))
    assert_equal(hex_of(Span(v4_int_to_packed(UInt32(0xFFFFFFFF)))), String("ffffffff"))
    assert_equal(
        hex_of(Span(v6_int_to_packed(UInt128(0)))),
        String("00000000000000000000000000000000"),
    )
    assert_equal(
        hex_of(Span(v6_int_to_packed(UInt128(1)))),
        String("00000000000000000000000000000001"),
    )
    assert_equal(
        hex_of(Span(v6_int_to_packed(~UInt128(0)))),
        String("ffffffffffffffffffffffffffffffff"),
    )


def test_factories_and_tagged_wrappers() raises:
    var v4 = ip_address("1.2.3.4")
    assert_equal(v4.version(), 4)
    assert_equal(v4.to_string(), String("1.2.3.4"))
    assert_equal(v4.as_ipv4().value().to_string(), String("1.2.3.4"))
    assert_equal(v4.as_ipv6() is None, True)
    var v6 = ip_address("::1")
    assert_equal(v6.version(), 6)
    assert_equal(v6.to_string(), String("::1"))
    assert_equal(v6.as_ipv6().value().to_string(), String("::1"))
    assert_equal(v6.as_ipv4() is None, True)
    assert_equal(v4 < v6, True)
    assert_equal(v6 < v4, False)
    assert_equal(v4 == ip_address("1.2.3.4"), True)
    assert_equal(ip_address(IPv4Address("1.2.3.4")) == v4, True)
    assert_equal(ip_address(IPv6Address("::1")) == v6, True)
    with assert_raises(contains="does not appear to be an IPv4 or IPv6 address"):
        _ = ip_address("1.2.3")
    with assert_raises(contains="does not appear to be an IPv4 or IPv6 address"):
        _ = ip_address("nonsense")

    var net = ip_network("10.0.0.0/8")
    assert_equal(net.version(), 4)
    assert_equal(net.to_string(), String("10.0.0.0/8"))
    assert_equal(net.num_addresses(), UInt256(16777216))
    assert_equal(net.network_address().to_string(), String("10.0.0.0"))
    assert_equal(net.broadcast_address().to_string(), String("10.255.255.255"))
    assert_equal(net.with_netmask(), String("10.0.0.0/255.0.0.0"))
    assert_equal(net.is_private(), True)
    assert_equal(ip_network("2001:db8::/32").version(), 6)
    assert_equal(ip_network(IPv4Network("10.0.0.0/8")).to_string(), String("10.0.0.0/8"))
    assert_equal(ip_network(IPv6Network("2001:db8::/32")).to_string(), String("2001:db8::/32"))
    with assert_raises(contains="192.168.1.10/24 has host bits set"):
        _ = ip_network("192.168.1.10/24", strict=True)
    assert_equal(ip_network("192.168.1.10/24", strict=False).to_string(), String("192.168.1.0/24"))
    with assert_raises(contains="2001:db8::1/64 has host bits set"):
        _ = ip_network("2001:db8::1/64", strict=True)
    with assert_raises(contains="does not appear to be an IPv4 or IPv6 network"):
        _ = ip_network("not-a-network")

    var iface = ip_interface("192.168.1.10/24")
    assert_equal(iface.version(), 4)
    assert_equal(iface.to_string(), String("192.168.1.10/24"))
    assert_equal(iface.ip().to_string(), String("192.168.1.10"))
    assert_equal(iface.network().to_string(), String("192.168.1.0/24"))
    assert_equal(iface.with_prefixlen(), String("192.168.1.10/24"))
    assert_equal(ip_interface("2001:db8::1/64").version(), 6)
    assert_equal(ip_interface(IPv4Interface("192.168.1.10/24")).to_string(), String("192.168.1.10/24"))
    assert_equal(ip_interface(IPv6Interface("2001:db8::1/64")).to_string(), String("2001:db8::1/64"))
    with assert_raises(contains="does not appear to be an IPv4 or IPv6 interface"):
        _ = ip_interface("nonsense")
    var v6_iface = ip_interface("::1/128")
    assert_equal(v6_iface.as_ipv6().value().to_string(), String("::1/128"))
    assert_equal(v6_iface.network().to_string(), String("::1/128"))


def test_tagged_wrapper_classification_and_ordering() raises:
    var private_v4 = ip_address("10.0.0.1")
    var public_v4 = ip_address("8.8.8.8")
    var v6_private = ip_address("2001:db8::1")
    var v6_public = ip_address("2001:4860:4860::8888")
    assert_equal(private_v4.is_private(), True)
    assert_equal(private_v4.is_global(), False)
    assert_equal(public_v4.is_private(), False)
    assert_equal(public_v4.is_global(), True)
    assert_equal(v6_private.is_private(), True)
    assert_equal(v6_public.is_global(), True)
    assert_equal(ip_network("10.0.0.0/8").is_private(), True)
    assert_equal(ip_network("2001:db8::/32").is_private(), True)
    assert_equal(ip_network("2001:db8::/32").is_site_local(), False)
    assert_equal(ip_network("fec0::/10").is_site_local(), True)
    assert_equal(ip_interface("192.168.1.10/24").is_private(), True)
    assert_equal(ip_interface("fe80::1%eth0/64").is_link_local(), True)
    assert_equal(IPAddress(IPv4Address("1.2.3.4")) < IPAddress(IPv6Address("::1")), True)
    assert_equal(IPNetwork(IPv4Network("10.0.0.0/8")) < IPNetwork(IPv6Network("::/0")), True)
    assert_equal(IPInterface(IPv4Interface("10.0.0.1/8")) < IPInterface(IPv6Interface("::1/128")), True)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
