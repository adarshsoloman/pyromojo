"""Native parser, CIDR split, and prefix/mask validation tests."""

from std.testing import TestSuite, assert_equal, assert_raises

from mojo_ipaddress import IPv4Address, IPv4Network, IPv6Network


def test_ipv4_prefix_and_mask_forms() raises:
    assert_equal(IPv4Network("192.168.1.0/24").prefixlen(), 24)
    assert_equal(IPv4Network("192.168.1.0/024").prefixlen(), 24)
    assert_equal(IPv4Network("0.0.0.0/0").prefixlen(), 0)
    assert_equal(IPv4Network("0.0.0.0/0.0.0.0").prefixlen(), 0)
    assert_equal(IPv4Network("192.168.1.0/32").prefixlen(), 32)
    assert_equal(IPv4Network("192.168.1.0/255.255.255.0").prefixlen(), 24)
    assert_equal(IPv4Network("192.168.1.0/0.0.0.255").prefixlen(), 24)
    assert_equal(IPv4Network("192.168.1.0/255.255.255.255").prefixlen(), 32)
    assert_equal(IPv4Network("192.0.0.0/255.0.0.0").prefixlen(), 8)
    assert_equal(IPv4Network("192.0.0.0/0.255.255.255").prefixlen(), 8)


def test_ipv4_invalid_prefix_forms() raises:
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/+24")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/-1")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/33")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/ 24")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/255.0.255.0")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/255.255.255.256")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/0.255.0.255")


def test_ipv6_prefix_forms() raises:
    assert_equal(IPv6Network("2001:db8::/32").prefixlen(), 32)
    assert_equal(IPv6Network("2001:db8::/128").prefixlen(), 128)
    assert_equal(IPv6Network("::/0").prefixlen(), 0)
    with assert_raises(contains="prefix:"):
        _ = IPv6Network("2001:db8::/129")
    with assert_raises(contains="prefix:"):
        _ = IPv6Network("2001:db8::/+32")
    with assert_raises(contains="prefix:"):
        _ = IPv6Network("2001:db8::/")
    with assert_raises(contains="prefix:"):
        _ = IPv6Network("2001:db8::/ffff:ffff::")


def test_cidr_multiple_slashes_rejected() raises:
    with assert_raises(contains="value: only one '/' permitted"):
        _ = IPv4Network("192.168.1.0/24/24")
    with assert_raises(contains="value: only one '/' permitted"):
        _ = IPv6Network("2001:db8::/32/32")


def test_address_parse_public_paths_still_strict() raises:
    with assert_raises(contains="value:"):
        _ = IPv4Address("192.168.1.0/24")
    with assert_raises(contains="value:"):
        _ = IPv6Network("2001:db8::1%eth0/64", strict=True)
    var non_strict = IPv6Network("fe80::1%eth0/64", strict=False)
    assert_equal(non_strict.to_string(), String("fe80::/64"))


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
