"""Native IPv4/IPv6 interface tests."""

from std.testing import TestSuite, assert_equal, assert_raises

from mojo_ipaddress import (
    IPv4Address,
    IPv4Interface,
    IPv4Network,
    IPv6Address,
    IPv6Interface,
    IPv6Network,
)
from test_support import hex_of


def test_ipv4_interface_fields() raises:
    var iface = IPv4Interface("192.168.1.10/24")
    assert_equal(iface.to_string(), String("192.168.1.10/24"))
    assert_equal(iface.ip().to_string(), String("192.168.1.10"))
    assert_equal(iface.network().to_string(), String("192.168.1.0/24"))
    assert_equal(iface.netmask().to_string(), String("255.255.255.0"))
    assert_equal(iface.hostmask().to_string(), String("0.0.0.255"))
    assert_equal(iface.prefixlen(), 24)
    assert_equal(iface.with_prefixlen(), String("192.168.1.10/24"))
    assert_equal(iface.with_netmask(), String("192.168.1.10/255.255.255.0"))
    assert_equal(iface.with_hostmask(), String("192.168.1.10/0.0.0.255"))
    assert_equal(iface.compressed(), String("192.168.1.10/24"))
    assert_equal(iface.exploded(), String("192.168.1.10/24"))
    assert_equal(iface.to_int(), UInt32(3232235786))
    assert_equal(hex_of(Span(iface.packed())), String("c0a8010a"))
    assert_equal(iface.version(), 4)
    assert_equal(iface.max_prefixlen(), 32)
    assert_equal(String(iface), String("192.168.1.10/24"))
    assert_equal(iface.is_private(), True)
    assert_equal(iface.is_global(), False)
    assert_equal(iface.is_loopback(), False)


def test_ipv4_interface_construction_forms() raises:
    var base = IPv4Interface("192.168.1.10/24")
    assert_equal(IPv4Interface("192.168.1.10/255.255.255.0") == base, True)
    assert_equal(IPv4Interface("192.168.1.10/0.0.0.255") == base, True)
    var bare = IPv4Interface("192.168.1.10")
    assert_equal(bare.prefixlen(), 32)
    assert_equal(bare.network().to_string(), String("192.168.1.10/32"))
    assert_equal(bare.netmask().to_string(), String("255.255.255.255"))
    assert_equal(bare.hostmask().to_string(), String("0.0.0.0"))
    assert_equal(IPv4Interface(IPv4Address("192.168.1.10"), 24) == base, True)
    assert_equal(IPv4Interface(IPv4Address("192.168.1.10")).prefixlen(), 32)
    with assert_raises(contains="prefix:"):
        _ = IPv4Interface("192.168.1.10/33")
    with assert_raises(contains="prefix:"):
        _ = IPv4Interface("192.168.1.10/255.0.255.0")
    with assert_raises(contains="prefix:"):
        _ = IPv4Interface(IPv4Address("192.168.1.10"), 33)
    with assert_raises(contains="value:"):
        _ = IPv4Interface("")


def test_ipv6_interface_fields() raises:
    var iface = IPv6Interface("2001:db8::1/64")
    assert_equal(iface.to_string(), String("2001:db8::1/64"))
    assert_equal(iface.ip().to_string(), String("2001:db8::1"))
    assert_equal(iface.network().to_string(), String("2001:db8::/64"))
    assert_equal(iface.netmask().to_string(), String("ffff:ffff:ffff:ffff::"))
    assert_equal(iface.hostmask().to_string(), String("::ffff:ffff:ffff:ffff"))
    assert_equal(iface.prefixlen(), 64)
    assert_equal(iface.with_prefixlen(), String("2001:db8::1/64"))
    assert_equal(iface.with_netmask(), String("2001:db8::1/ffff:ffff:ffff:ffff::"))
    assert_equal(iface.with_hostmask(), String("2001:db8::1/::ffff:ffff:ffff:ffff"))
    assert_equal(iface.compressed(), String("2001:db8::1/64"))
    assert_equal(
        iface.exploded(),
        String("2001:0db8:0000:0000:0000:0000:0000:0001/64"),
    )
    assert_equal(iface.version(), 6)
    assert_equal(iface.max_prefixlen(), 128)
    assert_equal(iface.scope_id() is None, True)
    assert_equal(iface.ipv4_mapped() is None, True)
    var bare = IPv6Interface("2001:db8::1")
    assert_equal(bare.prefixlen(), 128)
    assert_equal(bare.network().to_string(), String("2001:db8::1/128"))
    with assert_raises(contains="prefix:"):
        _ = IPv6Interface("2001:db8::1/129")
    with assert_raises(contains="prefix:"):
        _ = IPv6Interface(IPv6Address("::1"), 129)


def test_ipv6_interface_scope_rules() raises:
    var scoped = IPv6Interface("fe80::1%eth0/64")
    assert_equal(scoped.to_string(), String("fe80::1%eth0/64"))
    assert_equal(scoped.compressed(), String("fe80::1%eth0/64"))
    assert_equal(scoped.ip().to_string(), String("fe80::1%eth0"))
    assert_equal(scoped.ip().scope_id().value(), String("eth0"))
    assert_equal(scoped.scope_id().value(), String("eth0"))
    assert_equal(scoped.with_prefixlen(), String("fe80::1%eth0/64"))
    assert_equal(scoped.with_netmask(), String("fe80::1%eth0/ffff:ffff:ffff:ffff::"))
    assert_equal(scoped.network().to_string(), String("fe80::/64"))
    assert_equal(
        scoped.exploded(),
        String("fe80:0000:0000:0000:0000:0000:0000:0001/64"),
    )
    assert_equal(scoped.prefixlen(), 64)
    assert_equal(scoped == IPv6Interface("fe80::1/64"), False)
    assert_equal(scoped == IPv6Interface("fe80::1%eth0/64"), True)
    var bare_scoped = IPv6Interface("fe80::1%eth0")
    assert_equal(bare_scoped.prefixlen(), 128)


def test_interface_equality_and_ordering() raises:
    var base = IPv4Interface("192.168.1.10/24")
    var injected = IPv4Interface("192.168.1.10/32")
    assert_equal(base == injected, False)
    assert_equal(base < injected, True)
    assert_equal(base > injected, False)
    assert_equal(base <= base, True)
    assert_equal(base >= base, True)
    var first = IPv4Interface("192.168.1.1/24")
    var second = IPv4Interface("192.168.1.2/24")
    assert_equal(first < second, True)
    assert_equal(second < first, False)
    var network_a = IPv4Interface("10.0.0.5/8")
    var network_b = IPv4Interface("192.168.1.5/24")
    assert_equal(network_a < network_b, True)
    var v6a = IPv6Interface("2001:db8::1/64")
    var v6b = IPv6Interface("2001:db8::2/64")
    assert_equal(v6a < v6b, True)
    assert_equal(v6a.__hash__() == IPv6Interface("2001:db8::1/64").__hash__(), True)


def test_interface_classification() raises:
    assert_equal(IPv4Interface("127.0.0.1/8").is_loopback(), True)
    assert_equal(IPv4Interface("169.254.1.1/16").is_link_local(), True)
    assert_equal(IPv4Interface("224.0.0.1/4").is_multicast(), True)
    assert_equal(IPv4Interface("0.0.0.0/32").is_unspecified(), True)
    assert_equal(IPv6Interface("::1/128").is_loopback(), True)
    assert_equal(IPv6Interface("::1/64").is_loopback(), False)
    assert_equal(IPv6Interface("::/128").is_unspecified(), True)
    assert_equal(IPv6Interface("::/64").is_unspecified(), False)
    assert_equal(IPv6Interface("fe80::1/64").is_link_local(), True)
    assert_equal(IPv6Interface("2001:db8::1/64").is_private(), True)
    assert_equal(IPv6Interface("2001:db8::1/64").is_global(), False)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
