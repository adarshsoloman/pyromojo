"""Native address and network classification tests (CPython 3.12.3 tables)."""

from std.testing import TestSuite, assert_equal

from mojo_ipaddress import (
    IPv4Address,
    IPv4Network,
    IPv6Address,
    IPv6Network,
)
from test_support import assert_v4_flags, assert_v6_flags


def test_ipv4_special_cases() raises:
    # 100.64.0.0/10 is neither private nor global.
    assert_v4_flags(IPv4Address("100.64.0.1"), False, False, False, False, False, False, False)
    # 192.88.99.0/24 is global in 3.12.3.
    assert_v4_flags(IPv4Address("192.88.99.1"), False, True, False, False, False, False, False)
    # 240.0.0.0/4 is private and reserved.
    assert_v4_flags(IPv4Address("240.0.0.1"), True, False, True, False, False, False, False)
    # 224.0.0.0/4 is multicast and global.
    assert_v4_flags(IPv4Address("224.0.0.1"), False, True, False, False, False, True, False)
    # Private exceptions 192.0.0.9/32 and 192.0.0.10/32 are global.
    assert_v4_flags(IPv4Address("192.0.0.9"), False, True, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.0.0.10"), False, True, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.0.0.170"), True, False, False, False, False, False, False)


def test_ipv6_special_cases() raises:
    # fec0::/10 is site-local, not private, and global.
    assert_v6_flags(IPv6Address("fec0::1"), False, True, False, False, False, False, False, True)
    # 2001:db8::/32 is private.
    assert_v6_flags(IPv6Address("2001:db8::1"), True, False, False, False, False, False, False, False)
    # 2001::/23 exceptions are global.
    assert_v6_flags(IPv6Address("2001:1::1"), False, True, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:1::2"), False, True, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:3::1"), False, True, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:4:112::1"), False, True, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:20::1"), False, True, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:30::1"), False, True, False, False, False, False, False, False)
    # IPv4-mapped delegation: private, global, and public underlying addresses.
    assert_v6_flags(IPv6Address("::ffff:10.0.0.1"), True, False, True, False, False, False, False, False)
    assert_v6_flags(IPv6Address("::ffff:8.8.8.8"), False, True, True, False, False, False, False, False)


def test_ipv4_network_classification() raises:
    assert_equal(IPv4Network("10.0.0.0/8").is_private(), True)
    assert_equal(IPv4Network("10.0.0.0/8").is_global(), False)
    assert_equal(IPv4Network("192.168.1.0/24").is_private(), True)
    assert_equal(IPv4Network("8.8.8.0/24").is_global(), True)
    assert_equal(IPv4Network("8.8.8.0/24").is_private(), False)
    assert_equal(IPv4Network("100.64.0.0/10").is_private(), False)
    assert_equal(IPv4Network("100.64.0.0/10").is_global(), False)
    assert_equal(IPv4Network("127.0.0.0/8").is_loopback(), True)
    assert_equal(IPv4Network("169.254.0.0/16").is_link_local(), True)
    assert_equal(IPv4Network("224.0.0.0/4").is_multicast(), True)
    assert_equal(IPv4Network("224.0.0.0/4").is_global(), True)
    assert_equal(IPv4Network("240.0.0.0/4").is_reserved(), True)
    assert_equal(IPv4Network("240.0.0.0/4").is_private(), True)
    assert_equal(IPv4Network("0.0.0.0/32").is_unspecified(), True)


def test_ipv6_network_classification() raises:
    assert_equal(IPv6Network("2001:db8::/32").is_private(), True)
    assert_equal(IPv6Network("2001:db8::/32").is_global(), False)
    assert_equal(IPv6Network("fe80::/10").is_private(), True)
    assert_equal(IPv6Network("fe80::/10").is_link_local(), True)
    assert_equal(IPv6Network("fec0::/10").is_site_local(), True)
    assert_equal(IPv6Network("fec0::/10").is_private(), False)
    assert_equal(IPv6Network("fec0::/10").is_global(), True)
    assert_equal(IPv6Network("ff00::/8").is_multicast(), True)
    assert_equal(IPv6Network("::1/128").is_loopback(), True)
    assert_equal(IPv6Network("::/128").is_unspecified(), True)
    assert_equal(IPv6Network("::/128").is_private(), True)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
