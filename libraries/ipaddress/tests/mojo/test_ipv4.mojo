"""Native IPv4 address tests (parsing, formatting, conversion, classification)."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_ipaddress import IPv4Address
from test_support import assert_v4_flags, hex_of


def test_ipv4_parsing_valid() raises:
    var a = IPv4Address("192.168.1.10")
    assert_equal(a.to_string(), String("192.168.1.10"))
    assert_equal(a.to_int(), UInt32(3232235786))
    assert_equal(IPv4Address("0.0.0.0").to_int(), UInt32(0))
    assert_equal(IPv4Address("255.255.255.255").to_int(), UInt32(4294967295))
    assert_equal(IPv4Address("1.2.3.4").to_int(), UInt32(16909060))
    assert_equal(a.version(), 4)
    assert_equal(a.max_prefixlen(), 32)
    assert_equal(String(a), String("192.168.1.10"))


def test_ipv4_parsing_rejects_malformed() raises:
    with assert_raises(contains="value:"):
        _ = IPv4Address("192.168.001.010")
    with assert_raises(contains="value:"):
        _ = IPv4Address("192.168.1")
    with assert_raises(contains="value:"):
        _ = IPv4Address("1.2.3.4.5")
    with assert_raises(contains="value:"):
        _ = IPv4Address("1..2.3")
    with assert_raises(contains="value:"):
        _ = IPv4Address("1.2.3.")
    with assert_raises(contains="value:"):
        _ = IPv4Address(".1.2.3")
    with assert_raises(contains="value:"):
        _ = IPv4Address("0")
    with assert_raises(contains="value:"):
        _ = IPv4Address("16909060")
    with assert_raises(contains="value:"):
        _ = IPv4Address("256.0.0.1")
    with assert_raises(contains="value:"):
        _ = IPv4Address("1.2.3.256")
    with assert_raises(contains="value:"):
        _ = IPv4Address("-1.2.3.4")
    with assert_raises(contains="value:"):
        _ = IPv4Address("+1.2.3.4")
    with assert_raises(contains="value:"):
        _ = IPv4Address(" 1.2.3.4")
    with assert_raises(contains="value:"):
        _ = IPv4Address("1.2.3.4 ")
    with assert_raises(contains="value:"):
        _ = IPv4Address("1.2.3.04")
    with assert_raises(contains="value:"):
        _ = IPv4Address("1.2.3.0x10")
    with assert_raises(contains="value:"):
        _ = IPv4Address("0x01020304")
    with assert_raises(contains="value:"):
        _ = IPv4Address("1e2.2.3.4")
    with assert_raises(contains="value:"):
        _ = IPv4Address("192.168.1.1/24")
    with assert_raises(contains="value:"):
        _ = IPv4Address("")
    with assert_raises(contains="value:"):
        _ = IPv4Address("abc")


def test_ipv4_integer_packed_and_formatting() raises:
    var a = IPv4Address(UInt32(0xC0A8010A))
    assert_equal(a.to_string(), String("192.168.1.10"))
    assert_equal(a.compressed(), String("192.168.1.10"))
    assert_equal(a.exploded(), String("192.168.1.10"))
    assert_equal(a.reverse_pointer(), String("10.1.168.192.in-addr.arpa"))
    assert_equal(hex_of(Span(a.packed())), String("c0a8010a"))

    var packed = List[UInt8](capacity=4)
    packed.append(192)
    packed.append(168)
    packed.append(1)
    packed.append(10)
    var rebuilt = IPv4Address(Span(packed))
    assert_equal(rebuilt, a)
    assert_equal(IPv4Address("1.2.3.4").reverse_pointer(), String("4.3.2.1.in-addr.arpa"))
    assert_equal(IPv4Address("0.0.0.0").reverse_pointer(), String("0.0.0.0.in-addr.arpa"))
    assert_equal(
        IPv4Address("255.255.255.255").reverse_pointer(),
        String("255.255.255.255.in-addr.arpa"),
    )


def test_ipv4_packed_length_rejected() raises:
    var short = List[UInt8](capacity=3)
    short.append(1)
    short.append(2)
    short.append(3)
    with assert_raises(contains="length: packed IPv4 address must be 4 bytes"):
        _ = IPv4Address(Span(short))
    var long = List[UInt8](capacity=5)
    for _ in range(5):
        long.append(0)
    with assert_raises(contains="length: packed IPv4 address must be 4 bytes"):
        _ = IPv4Address(Span(long))


def test_ipv4_classification() raises:
    assert_v4_flags(IPv4Address("0.0.0.0"), True, False, False, False, False, False, True)
    assert_v4_flags(IPv4Address("0.0.0.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("8.8.8.8"), False, True, False, False, False, False, False)
    assert_v4_flags(IPv4Address("10.0.0.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("100.64.0.1"), False, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("100.127.255.255"), False, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("100.128.0.0"), False, True, False, False, False, False, False)
    assert_v4_flags(IPv4Address("127.0.0.1"), True, False, False, True, False, False, False)
    assert_v4_flags(IPv4Address("169.254.0.1"), True, False, False, False, True, False, False)
    assert_v4_flags(IPv4Address("172.16.0.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("172.31.255.255"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("172.32.0.0"), False, True, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.0.0.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.0.0.9"), False, True, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.0.0.10"), False, True, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.0.0.170"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.0.2.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.88.99.1"), False, True, False, False, False, False, False)
    assert_v4_flags(IPv4Address("192.168.1.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("198.18.0.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("198.51.100.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("203.0.113.1"), True, False, False, False, False, False, False)
    assert_v4_flags(IPv4Address("224.0.0.1"), False, True, False, False, False, True, False)
    assert_v4_flags(IPv4Address("239.255.255.255"), False, True, False, False, False, True, False)
    assert_v4_flags(IPv4Address("240.0.0.1"), True, False, True, False, False, False, False)
    assert_v4_flags(IPv4Address("255.255.255.255"), True, False, True, False, False, False, False)


def test_ipv4_comparison_and_hashing() raises:
    var a = IPv4Address("1.2.3.4")
    var b = IPv4Address("1.2.3.5")
    var c = IPv4Address("1.2.3.4")
    assert_equal(a == c, True)
    assert_equal(a != b, True)
    assert_equal(a < b, True)
    assert_equal(b < a, False)
    assert_equal(b > a, True)
    assert_equal(a <= c, True)
    assert_equal(a >= c, True)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
