"""Native integer-safety, shift-guard, boundary, and ownership tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_ipaddress import (
    IPv4Address,
    IPv4Network,
    IPv6Address,
    IPv6Network,
)
from mojo_ipaddress.common import (
    IPV4LENGTH,
    IPV6LENGTH,
    shl32,
    shl128,
    shr32,
    shr128,
    v4_host_mask,
    v4_mask,
    v4_mask_to_prefix,
    v6_host_mask,
    v6_mask,
)


def test_prefix_masks_boundaries() raises:
    assert_equal(v4_mask(0), UInt32(0))
    assert_equal(v4_mask(1), UInt32(0x80000000))
    assert_equal(v4_mask(8), UInt32(0xFF000000))
    assert_equal(v4_mask(24), UInt32(0xFFFFFF00))
    assert_equal(v4_mask(31), UInt32(0xFFFFFFFE))
    assert_equal(v4_mask(32), UInt32(0xFFFFFFFF))
    assert_equal(v4_mask(33), UInt32(0xFFFFFFFF))
    assert_equal(v4_host_mask(0), UInt32(0xFFFFFFFF))
    assert_equal(v4_host_mask(32), UInt32(0))

    assert_equal(v6_mask(0), UInt128(0))
    assert_equal(v6_mask(1), UInt128(0x80000000000000000000000000000000))
    assert_equal(v6_mask(64), UInt128(0xFFFFFFFFFFFFFFFF0000000000000000))
    assert_equal(v6_mask(128), ~UInt128(0))
    assert_equal(v6_mask(129), ~UInt128(0))
    assert_equal(v6_host_mask(0), ~UInt128(0))
    assert_equal(v6_host_mask(128), UInt128(0))


def test_mask_to_prefix() raises:
    assert_equal(v4_mask_to_prefix(UInt32(0)), 0)
    assert_equal(v4_mask_to_prefix(UInt32(0x80000000)), 1)
    assert_equal(v4_mask_to_prefix(UInt32(0xFF000000)), 8)
    assert_equal(v4_mask_to_prefix(UInt32(0xFFFFFF00)), 24)
    assert_equal(v4_mask_to_prefix(UInt32(0xFFFFFFFF)), 32)
    assert_equal(v4_mask_to_prefix(UInt32(0xFFFFFFFE)), 31)
    assert_equal(v4_mask_to_prefix(UInt32(0x7FFFFFFF)), -1)
    assert_equal(v4_mask_to_prefix(UInt32(0xFF00FF00)), -1)
    assert_equal(v4_mask_to_prefix(UInt32(0x00FFFFFF)), -1)


def test_guard_shifts() raises:
    var value32 = UInt32(0xFFFFFFFF)
    assert_equal(shr32(value32, 0), value32)
    assert_equal(shr32(value32, 31), UInt32(1))
    assert_equal(shr32(value32, 32), UInt32(0))
    assert_equal(shr32(value32, 64), UInt32(0))
    assert_equal(shr32(value32, -1), value32)
    assert_equal(shl32(UInt32(1), 31), UInt32(0x80000000))
    assert_equal(shl32(UInt32(1), 32), UInt32(0))
    assert_equal(shl32(UInt32(1), 64), UInt32(0))

    var maximum = ~UInt128(0)
    assert_equal(shr128(maximum, 0), maximum)
    assert_equal(shr128(maximum, 127), UInt128(1))
    assert_equal(shr128(maximum, 128), UInt128(0))
    assert_equal(shr128(maximum, 256), UInt128(0))
    assert_equal(shr128(maximum, -5), maximum)
    assert_equal(shl128(UInt128(1), 127), UInt128(0x80000000000000000000000000000000))
    assert_equal(shl128(UInt128(1), 128), UInt128(0))
    assert_equal(shl128(maximum, 64), UInt128(0xFFFFFFFFFFFFFFFF0000000000000000))


def test_max_uint128_address() raises:
    var maximum = IPv6Address(~UInt128(0))
    assert_equal(
        maximum.to_string(),
        String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    )
    assert_equal(
        maximum.exploded(),
        String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    )
    assert_equal(
        maximum.reverse_pointer(),
        String("f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.f.ip6.arpa"),
    )
    var packed = maximum.packed()
    assert_equal(len(packed), 16)
    for byte in packed:
        assert_equal(byte, UInt8(0xFF))
    assert_equal(IPv6Address(Span(packed)) == maximum, True)
    assert_equal(maximum.to_int(), ~UInt128(0))


def test_address_count_boundaries() raises:
    assert_equal(IPv4Network("0.0.0.0/0").num_addresses(), UInt64(4294967296))
    assert_equal(IPv4Network("255.255.255.255/32").num_addresses(), UInt64(1))
    assert_equal(IPv6Network("::/0").num_addresses(), UInt256(1) << UInt256(128))
    assert_equal(
        IPv6Network("2001:db8::/32").num_addresses(),
        UInt256(79228162514264337593543950336),
    )
    assert_equal(IPv6Network("::1/128").num_addresses(), UInt256(1))


def test_zero_prefix_networks() raises:
    var v4 = IPv4Network("0.0.0.0/0")
    assert_equal(v4.network_address().to_string(), String("0.0.0.0"))
    assert_equal(v4.broadcast_address().to_string(), String("255.255.255.255"))
    assert_equal(v4.netmask().to_string(), String("0.0.0.0"))
    assert_equal(v4.hostmask().to_string(), String("255.255.255.255"))
    assert_equal(v4.contains(IPv4Address("0.0.0.0")), True)
    assert_equal(v4.contains(IPv4Address("255.255.255.255")), True)

    var v6 = IPv6Network("::/0")
    assert_equal(v6.network_address().to_string(), String("::"))
    assert_equal(
        v6.broadcast_address().to_string(),
        String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    )
    assert_equal(v6.netmask().to_string(), String("::"))
    assert_equal(v6.contains(IPv6Address("::1")), True)
    assert_equal(v6.contains(IPv6Address("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff")), True)


def test_lazy_cursor_boundaries() raises:
    var v4_hosts = IPv4Network("0.0.0.0/0").hosts()
    assert_equal(v4_hosts.__next__().to_string(), String("0.0.0.1"))
    assert_equal(v4_hosts.__next__().to_string(), String("0.0.0.2"))

    var v6_hosts = IPv6Network("::/0").hosts()
    assert_equal(v6_hosts.__next__().to_string(), String("::1"))
    assert_equal(v6_hosts.__next__().to_string(), String("::2"))
    var v6_last_hosts = IPv6Network("ffff:ffff:ffff:ffff:ffff:ffff:ffff:fffe/127").hosts()
    assert_equal(
        v6_last_hosts.__next__().to_string(),
        String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:fffe"),
    )
    assert_equal(
        v6_last_hosts.__next__().to_string(),
        String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    )

    var v4_subnets = IPv4Network("0.0.0.0/0").subnets()
    assert_equal(v4_subnets.__next__().to_string(), String("0.0.0.0/1"))
    assert_equal(v4_subnets.__next__().to_string(), String("128.0.0.0/1"))

    var v6_subnets = IPv6Network("::/0").subnets(1)
    assert_equal(v6_subnets.__next__().to_string(), String("::/1"))
    assert_equal(v6_subnets.__next__().to_string(), String("8000::/1"))
    var v6_single = IPv6Network("::/0").subnets(128)
    assert_equal(v6_single.__next__().to_string(), String("::/128"))
    assert_equal(v6_single.__next__().to_string(), String("::1/128"))


def test_prefix_validation_boundaries() raises:
    with assert_raises(contains="prefix:"):
        _ = IPv4Network(IPv4Address("1.2.3.4"), -1)
    with assert_raises(contains="prefix:"):
        _ = IPv4Network(IPv4Address("1.2.3.4"), 33)
    with assert_raises(contains="prefix:"):
        _ = IPv6Network(IPv6Address("::"), -1)
    with assert_raises(contains="prefix:"):
        _ = IPv6Network(IPv6Address("::"), 129)
    assert_equal(IPV4LENGTH, 32)
    assert_equal(IPV6LENGTH, 128)


def test_packed_input_not_retained() raises:
    var buffer = List[UInt8](capacity=4)
    buffer.append(192)
    buffer.append(168)
    buffer.append(1)
    buffer.append(10)
    var address = IPv4Address(Span(buffer))
    buffer[0] = 0
    buffer[3] = 0
    assert_equal(address.to_string(), String("192.168.1.10"))
    assert_equal(address.to_int(), UInt32(3232235786))

    var wide = List[UInt8](capacity=16)
    for index in range(16):
        wide.append(UInt8(index))
    var wide_address = IPv6Address(Span(wide))
    wide[15] = 255
    assert_equal(wide_address.to_string(), String("1:203:405:607:809:a0b:c0d:e0f"))


def test_scope_hash_and_equality_coherence() raises:
    var a = IPv6Address("fe80::1%eth0")
    var b = IPv6Address("fe80::1%eth0")
    var c = IPv6Address("fe80::1")
    assert_equal(a == b, True)
    assert_equal(a.__hash__() == b.__hash__(), True)
    assert_equal(a == c, False)
    assert_equal(a.to_string(), String("fe80::1%eth0"))
    assert_equal(c.to_string(), String("fe80::1"))


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
