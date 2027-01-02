"""Native IPv6 address tests (parsing, formatting, scope, classification)."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_ipaddress import IPv4Address, IPv6Address
from test_support import assert_v6_flags, hex_of


def test_ipv6_parsing_valid() raises:
    assert_equal(IPv6Address("::").to_int(), UInt128(0))
    assert_equal(IPv6Address("::1").to_int(), UInt128(1))
    assert_equal(
        IPv6Address("2001:db8::1").to_int(),
        IPv6Address("2001:0db8:0000:0000:0000:0000:0000:0001").to_int(),
    )
    assert_equal(
        IPv6Address("2001:DB8::1").to_string(), String("2001:db8::1")
    )
    assert_equal(
        IPv6Address("::ffff:192.0.2.1").to_string(), String("::ffff:c000:201")
    )
    assert_equal(
        IPv6Address("::192.0.2.1").to_string(), String("::c000:201")
    )
    assert_equal(
        IPv6Address("1:2:3:4:5:6:192.0.2.1").to_string(),
        String("1:2:3:4:5:6:c000:201"),
    )
    assert_equal(
        IPv6Address("1:2:3:4:5:6:7:8").to_int(),
        UInt128(0x00010002000300040005000600070008),
    )
    var scoped = IPv6Address("fe80::1%eth0")
    assert_equal(scoped.to_string(), String("fe80::1%eth0"))
    assert_equal(scoped.scope_id().value(), String("eth0"))
    assert_equal(IPv6Address("fe80::1%2").scope_id().value(), String("2"))
    assert_equal(IPv6Address("::1").version(), 6)
    assert_equal(IPv6Address("::1").max_prefixlen(), 128)
    assert_equal(IPv6Address("::1").scope_id() is None, True)


def test_ipv6_parsing_rejects_malformed() raises:
    var rejected = List[String]()
    rejected.append("1::2::3")
    rejected.append("1:2:3:4:5:6:7:8:9")
    rejected.append("1:2:3:4:5:6:7")
    rejected.append("1:2:3:4:5:6:7:8:")
    rejected.append(":1:2:3:4:5:6:7")
    rejected.append(":::")
    rejected.append(":")
    rejected.append("")
    rejected.append(" ")
    rejected.append("2001:db8::1 ")
    rejected.append("::1/128")
    rejected.append("2001:db8::g")
    rejected.append("fe80::1%")
    rejected.append("fe80::1%eth0%1")
    rejected.append("fe80::1%%")
    rejected.append("2001:db8::1%eth0/64")
    rejected.append("::ffff:999.0.0.1")
    for text in rejected:
        with assert_raises(contains="value:"):
            _ = IPv6Address(text)


def test_ipv6_compression_formatting() raises:
    var cases = List[String]()
    var expected = List[String]()
    cases.append("0:0:0:0:0:0:0:0")
    expected.append("::")
    cases.append("0:0:0:0:0:0:0:1")
    expected.append("::1")
    cases.append("1:0:0:0:0:0:0:1")
    expected.append("1::1")
    cases.append("1:0:0:1:0:0:0:1")
    expected.append("1:0:0:1::1")
    cases.append("1:0:0:0:1:0:0:1")
    expected.append("1::1:0:0:1")
    cases.append("1:0:1:0:1:0:1:0")
    expected.append("1:0:1:0:1:0:1:0")
    cases.append("1:0:0:1:0:0:1:0")
    expected.append("1::1:0:0:1:0")
    cases.append("1:0:0:0:0:0:2:3")
    expected.append("1::2:3")
    cases.append("0:0:1:0:0:0:0:1")
    expected.append("0:0:1::1")
    cases.append("1:0:0:0:2:0:0:0")
    expected.append("1::2:0:0:0")
    cases.append("2001:db8:0:0:1:0:0:1")
    expected.append("2001:db8::1:0:0:1")
    cases.append("2001:0:0:1:0:0:0:1")
    expected.append("2001:0:0:1::1")
    cases.append("fe80:0:0:0:0:0:0:1")
    expected.append("fe80::1")
    cases.append("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff")
    expected.append("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff")
    cases.append("1:0:0:0:0:0:0:0")
    expected.append("1::")
    cases.append("0:0:0:0:0:0:0:2")
    expected.append("::2")
    for index in range(len(cases)):
        var address = IPv6Address(cases[index])
        assert_equal(address.compressed(), expected[index])
        assert_equal(address.to_string(), expected[index])


def test_ipv6_exploded_and_packed() raises:
    var a = IPv6Address("2001:db8::1")
    assert_equal(
        a.exploded(), String("2001:0db8:0000:0000:0000:0000:0000:0001")
    )
    assert_equal(hex_of(Span(a.packed())), String("20010db8000000000000000000000001"))
    assert_equal(
        IPv6Address("::1").exploded(),
        String("0000:0000:0000:0000:0000:0000:0000:0001"),
    )
    assert_equal(
        IPv6Address("2001:db8::1").reverse_pointer(),
        String("1.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.8.b.d.0.1.0.0.2.ip6.arpa"),
    )
    assert_equal(
        IPv6Address("::1").reverse_pointer(),
        String("1.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.ip6.arpa"),
    )
    var packed = List[UInt8](capacity=16)
    for byte in a.packed():
        packed.append(byte)
    assert_equal(IPv6Address(Span(packed)), a)
    assert_equal(hex_of(Span(IPv6Address("::").packed())), String("00000000000000000000000000000000"))
    assert_equal(
        hex_of(Span(IPv6Address("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff").packed())),
        String("ffffffffffffffffffffffffffffffff"),
    )


def test_ipv6_integer_and_packed_inputs() raises:
    assert_equal(IPv6Address(UInt128(0)).to_string(), String("::"))
    assert_equal(IPv6Address(UInt128(1)).to_string(), String("::1"))
    var max_value = ~UInt128(0)
    assert_equal(
        IPv6Address(max_value).to_string(),
        String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    )
    assert_equal(IPv6Address(UInt128(0x20010DB8000000000000000000000001)).to_string(), String("2001:db8::1"))

    var short = List[UInt8](capacity=15)
    for _ in range(15):
        short.append(0)
    with assert_raises(contains="length: packed IPv6 address must be 16 bytes"):
        _ = IPv6Address(Span(short))
    var long = List[UInt8](capacity=17)
    for _ in range(17):
        long.append(0)
    with assert_raises(contains="length: packed IPv6 address must be 16 bytes"):
        _ = IPv6Address(Span(long))


def test_ipv6_scope_semantics() raises:
    var named = IPv6Address("fe80::1%eth0")
    var numeric = IPv6Address("fe80::1%2")
    var unscoped = IPv6Address("fe80::1")
    assert_equal(named == unscoped, False)
    assert_equal(named == numeric, False)
    assert_equal(named == IPv6Address("fe80::1%eth0"), True)
    assert_equal(unscoped == IPv6Address(UInt128(0xFE800000000000000000000000000001)), True)
    # Documented PyroMojo total order: value, then unscoped < scoped, then scope text.
    assert_equal(unscoped < named, True)
    assert_equal(named < unscoped, False)
    assert_equal(named > unscoped, True)
    assert_equal(numeric < named, True)
    assert_equal(named > numeric, True)
    # Scope is retained by to_string/compressed, ignored by exploded/reverse/bytes.
    assert_equal(named.compressed(), String("fe80::1%eth0"))
    assert_equal(named.exploded(), String("fe80:0000:0000:0000:0000:0000:0000:0001"))
    assert_equal(
        named.reverse_pointer(),
        String("1.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.8.e.f.ip6.arpa"),
    )
    assert_equal(hex_of(Span(named.packed())), String("fe800000000000000000000000000001"))
    assert_equal(named.to_int(), unscoped.to_int())


def test_ipv6_classification() raises:
    assert_v6_flags(IPv6Address("::"), True, False, True, False, False, False, True, False)
    assert_v6_flags(IPv6Address("::1"), True, False, True, True, False, False, False, False)
    assert_v6_flags(IPv6Address("fe80::1"), True, False, False, False, True, False, False, False)
    assert_v6_flags(IPv6Address("fc00::1"), True, False, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("fec0::1"), False, True, False, False, False, False, False, True)
    assert_v6_flags(IPv6Address("ff02::1"), False, True, False, False, False, True, False, False)
    assert_v6_flags(IPv6Address("2001:db8::1"), True, False, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:4860:4860::8888"), False, True, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("::ffff:192.0.2.1"), True, False, True, False, False, False, False, False)
    assert_v6_flags(IPv6Address("::ffff:10.0.0.1"), True, False, True, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2002::1"), True, False, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("100::1"), True, False, True, False, False, False, False, False)
    assert_v6_flags(IPv6Address("64:ff9b::1"), False, True, True, False, False, False, False, False)
    assert_v6_flags(IPv6Address("64:ff9b:1::1"), True, False, True, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:1::1"), False, True, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:3::1"), False, True, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001::1"), True, False, False, False, False, False, False, False)
    assert_v6_flags(IPv6Address("2001:20::1"), False, True, False, False, False, False, False, False)


def test_ipv6_embedded_accessors() raises:
    var mapped = IPv6Address("::ffff:192.0.2.1")
    assert_equal(mapped.ipv4_mapped().value().to_string(), String("192.0.2.1"))
    assert_equal(IPv6Address("::1").ipv4_mapped() is None, True)
    var six = IPv6Address("2002:c000:0201::")
    assert_equal(six.sixtofour().value().to_string(), String("192.0.2.1"))
    assert_equal(IPv6Address("::1").sixtofour() is None, True)
    var teredo = IPv6Address("2001::1").teredo().value().copy()
    assert_equal(teredo.server.to_string(), String("0.0.0.0"))
    assert_equal(teredo.client.to_string(), String("255.255.255.254"))
    assert_equal(IPv6Address("::1").teredo() is None, True)


def test_ipv6_comparison_and_equality() raises:
    var a = IPv6Address("2001:db8::1")
    var b = IPv6Address("2001:db8::2")
    assert_equal(a < b, True)
    assert_equal(b < a, False)
    assert_equal(a == IPv6Address("2001:0db8:0000:0000:0000:0000:0000:0001"), True)
    assert_equal(a != b, True)
    assert_equal(IPv6Address("::") < IPv6Address("::1"), True)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
