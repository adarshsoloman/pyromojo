"""Native deterministic error-model tests by category prefix."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_ipaddress import (
    IPAddress,
    IPv4Address,
    IPv4Interface,
    IPv4Network,
    IPv6Address,
    IPv6Interface,
    IPv6Network,
    ip_address,
    ip_interface,
    ip_network,
    summarize_address_range,
)


def test_value_category_errors() raises:
    with assert_raises(contains="value:"):
        _ = IPv4Address("256.0.0.1")
    with assert_raises(contains="value:"):
        _ = IPv4Address("192.168.001.010")
    with assert_raises(contains="value:"):
        _ = IPv4Address("")
    with assert_raises(contains="value:"):
        _ = IPv6Address("1::2::3")
    with assert_raises(contains="value:"):
        _ = IPv6Address(":::")
    with assert_raises(contains="value:"):
        _ = IPv6Address("2001:db8::g")
    with assert_raises(contains="value: invalid IPv6 scope identifier"):
        _ = IPv6Address("fe80::1%")
    with assert_raises(contains="value: invalid IPv6 scope identifier"):
        _ = IPv6Address("fe80::1%%")
    with assert_raises(contains="value: invalid IPv6 scope identifier"):
        _ = IPv6Address("fe80::1%eth0%1")
    with assert_raises(contains="has host bits set"):
        _ = IPv4Network("192.168.1.10/24")
    with assert_raises(contains="has host bits set"):
        _ = IPv6Network("2001:db8::1/64")
    with assert_raises(contains="value: only one '/' permitted"):
        _ = IPv4Network("192.168.1.0/24/24")
    with assert_raises(contains="value:"):
        _ = IPv4Interface("")
    with assert_raises(contains="does not appear to be an IPv4 or IPv6 address"):
        _ = ip_address("nonsense")
    with assert_raises(contains="does not appear to be an IPv4 or IPv6 network"):
        _ = ip_network("nonsense")
    with assert_raises(contains="does not appear to be an IPv4 or IPv6 interface"):
        _ = ip_interface("nonsense")


def test_prefix_category_errors() raises:
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/33")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/-1")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/+24")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/255.0.255.0")
    with assert_raises(contains="prefix:"):
        _ = IPv6Network("2001:db8::/129")
    with assert_raises(contains="prefix:"):
        _ = IPv6Network("2001:db8::/ffff:ffff::")
    with assert_raises(contains="prefix:"):
        _ = IPv4Network(IPv4Address("192.168.1.0"), 33)
    with assert_raises(contains="prefix:"):
        _ = IPv4Network(IPv4Address("192.168.1.0"), -1)
    with assert_raises(contains="prefix:"):
        _ = IPv6Network(IPv6Address("::"), 129)
    with assert_raises(contains="prefix: new prefix must be longer"):
        _ = IPv4Network("192.168.1.0/24").subnets(16)
    with assert_raises(contains="prefix: prefix length diff 33 is invalid"):
        _ = IPv4Network("192.168.1.0/24").subnets(33)
    with assert_raises(contains="prefix: new prefix must be shorter"):
        _ = IPv4Network("192.168.1.0/24").supernet(25)
    with assert_raises(contains="prefix:"):
        _ = IPv4Network("192.168.1.0/24").supernet(-1)
    with assert_raises(contains="prefix:"):
        _ = IPv4Interface("192.168.1.10/33")
    with assert_raises(contains="prefix:"):
        _ = IPv6Interface("2001:db8::1/129")


def test_length_category_errors() raises:
    var short_v4 = List[UInt8](capacity=3)
    for _ in range(3):
        short_v4.append(0)
    with assert_raises(contains="length: packed IPv4 address must be 4 bytes"):
        _ = IPv4Address(Span(short_v4))
    var long_v4 = List[UInt8](capacity=5)
    for _ in range(5):
        long_v4.append(0)
    with assert_raises(contains="length: packed IPv4 address must be 4 bytes"):
        _ = IPv4Address(Span(long_v4))
    var short_v6 = List[UInt8](capacity=15)
    for _ in range(15):
        short_v6.append(0)
    with assert_raises(contains="length: packed IPv6 address must be 16 bytes"):
        _ = IPv6Address(Span(short_v6))
    var long_v6 = List[UInt8](capacity=17)
    for _ in range(17):
        long_v6.append(0)
    with assert_raises(contains="length: packed IPv6 address must be 16 bytes"):
        _ = IPv6Address(Span(long_v6))


def test_range_category_errors() raises:
    with assert_raises(contains="range: last IP address must be greater than first"):
        _ = summarize_address_range(
            IPv4Address("192.168.1.10"), IPv4Address("192.168.1.5")
        )
    with assert_raises(contains="range: 10.0.0.0/24 not contained in 192.168.1.0/24"):
        _ = IPv4Network("192.168.1.0/24").address_exclude(
            IPv4Network("10.0.0.0/24")
        )
    with assert_raises(contains="range: 192.168.2.0/24 not contained in 192.168.1.0/24"):
        _ = IPv4Network("192.168.1.0/24").address_exclude(
            IPv4Network("192.168.2.0/24")
        )
    with assert_raises(contains="range:"):
        _ = IPv6Network("2001:db8::/32").address_exclude(
            IPv6Network("2001:db9::/32")
        )


def test_documented_error_deviations() raises:
    # Family-tagged wrappers order IPv4 before IPv6 instead of raising a family error;
    # the `family:` and `size:` prefixes are reserved but unused in v0.1.0.
    var v4 = IPAddress(IPv4Address("1.2.3.4"))
    var v6 = IPAddress(IPv6Address("::1"))
    assert_equal(v4 < v6, True)
    assert_equal(v6 < v4, False)
    assert_equal(v4 == v6, False)
    var parent = IPv4Network("192.168.0.0/16")
    var child = IPv4Network("192.168.1.0/24")
    assert_equal(child.subnet_of(parent), True)
    assert_equal(parent.supernet_of(child), True)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
