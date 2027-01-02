"""Native IPv4/IPv6 network construction, operations, and cursor tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_ipaddress import (
    IPv4Address,
    IPv4Network,
    IPv4SubnetCursor,
    IPv6Address,
    IPv6Network,
    IPv6SubnetCursor,
)


def collect_v4_networks(mut cursor: IPv4SubnetCursor) -> List[String]:
    var result = List[String]()
    for network in cursor:
        result.append(network.to_string())
    return result^


def collect_v6_networks(mut cursor: IPv6SubnetCursor) -> List[String]:
    var result = List[String]()
    for network in cursor:
        result.append(network.to_string())
    return result^


def test_network_construction() raises:
    assert_equal(IPv4Network("192.168.1.0/24").to_string(), String("192.168.1.0/24"))
    assert_equal(
        IPv4Network("192.168.1.10/24", strict=False).to_string(),
        String("192.168.1.0/24"),
    )
    with assert_raises(contains="192.168.1.10/24 has host bits set"):
        _ = IPv4Network("192.168.1.10/24", strict=True)
    assert_equal(IPv4Network("192.168.1.1").to_string(), String("192.168.1.1/32"))
    assert_equal(
        IPv4Network(IPv4Address("192.168.1.1")).to_string(),
        String("192.168.1.1/32"),
    )
    assert_equal(
        IPv4Network(IPv4Address("192.168.1.10"), 24, False).to_string(),
        String("192.168.1.0/24"),
    )
    assert_equal(IPv4Network("192.168.1.0/255.255.255.0").to_string(), String("192.168.1.0/24"))
    assert_equal(IPv4Network("192.168.1.0/0.0.0.255").to_string(), String("192.168.1.0/24"))
    assert_equal(IPv6Network("2001:db8::/32").to_string(), String("2001:db8::/32"))
    assert_equal(
        IPv6Network("2001:db8::1/64", strict=False).to_string(),
        String("2001:db8::/64"),
    )
    with assert_raises(contains="2001:db8::1/64 has host bits set"):
        _ = IPv6Network("2001:db8::1/64", strict=True)
    with assert_raises(contains="prefix:"):
        _ = IPv4Network(IPv4Address("1.2.3.4"), 33)
    with assert_raises(contains="prefix:"):
        _ = IPv6Network(IPv6Address("::1"), 129)


def test_ipv4_network_boundaries() raises:
    var zero = IPv4Network("0.0.0.0/0")
    assert_equal(zero.prefixlen(), 0)
    assert_equal(zero.netmask().to_string(), String("0.0.0.0"))
    assert_equal(zero.hostmask().to_string(), String("255.255.255.255"))
    assert_equal(zero.broadcast_address().to_string(), String("255.255.255.255"))
    assert_equal(zero.num_addresses(), UInt64(4294967296))

    var one = IPv4Network("0.0.0.0/1")
    assert_equal(one.broadcast_address().to_string(), String("127.255.255.255"))
    assert_equal(one.netmask().to_string(), String("128.0.0.0"))
    assert_equal(one.hostmask().to_string(), String("127.255.255.255"))

    var eighth = IPv4Network("192.0.0.0/8")
    assert_equal(eighth.network_address().to_string(), String("192.0.0.0"))
    assert_equal(eighth.broadcast_address().to_string(), String("192.255.255.255"))
    assert_equal(eighth.num_addresses(), UInt64(16777216))

    var sixteenth = IPv4Network("192.168.0.0/16")
    assert_equal(sixteenth.netmask().to_string(), String("255.255.0.0"))
    assert_equal(sixteenth.num_addresses(), UInt64(65536))

    var net = IPv4Network("192.168.1.0/24")
    assert_equal(net.broadcast_address().to_string(), String("192.168.1.255"))
    assert_equal(net.netmask().to_string(), String("255.255.255.0"))
    assert_equal(net.hostmask().to_string(), String("0.0.0.255"))
    assert_equal(net.num_addresses(), UInt64(256))
    assert_equal(net.with_prefixlen(), String("192.168.1.0/24"))
    assert_equal(net.with_netmask(), String("192.168.1.0/255.255.255.0"))
    assert_equal(net.with_hostmask(), String("192.168.1.0/0.0.0.255"))
    assert_equal(net.compressed(), String("192.168.1.0/24"))
    assert_equal(net.exploded(), String("192.168.1.0/24"))
    assert_equal(net.version(), 4)
    assert_equal(net.max_prefixlen(), 32)

    var thirty = IPv4Network("192.168.1.0/30")
    assert_equal(thirty.broadcast_address().to_string(), String("192.168.1.3"))
    assert_equal(thirty.num_addresses(), UInt64(4))
    var thirty_one = IPv4Network("192.168.1.0/31")
    assert_equal(thirty_one.broadcast_address().to_string(), String("192.168.1.1"))
    var thirty_two = IPv4Network("192.168.1.0/32")
    assert_equal(thirty_two.broadcast_address().to_string(), String("192.168.1.0"))


def test_ipv6_network_boundaries() raises:
    var zero = IPv6Network("::/0")
    assert_equal(zero.network_address().to_string(), String("::"))
    assert_equal(
        zero.broadcast_address().to_string(),
        String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    )
    assert_equal(zero.netmask().to_string(), String("::"))
    assert_equal(
        zero.hostmask().to_string(),
        String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    )
    assert_equal(
        zero.num_addresses(), UInt256(1) << UInt256(128)
    )

    var net32 = IPv6Network("2001:db8::/32")
    assert_equal(net32.broadcast_address().to_string(), String("2001:db8:ffff:ffff:ffff:ffff:ffff:ffff"))
    assert_equal(net32.netmask().to_string(), String("ffff:ffff::"))
    assert_equal(net32.hostmask().to_string(), String("::ffff:ffff:ffff:ffff:ffff:ffff"))
    assert_equal(net32.num_addresses(), UInt256(79228162514264337593543950336))
    assert_equal(net32.with_netmask(), String("2001:db8::/ffff:ffff::"))
    assert_equal(net32.with_hostmask(), String("2001:db8::/::ffff:ffff:ffff:ffff:ffff:ffff"))

    var net48 = IPv6Network("2001:db8::/48")
    assert_equal(net48.num_addresses(), UInt256(1208925819614629174706176))
    var net64 = IPv6Network("2001:db8::/64")
    assert_equal(net64.broadcast_address().to_string(), String("2001:db8::ffff:ffff:ffff:ffff"))
    assert_equal(net64.num_addresses(), UInt256(18446744073709551616))
    var net96 = IPv6Network("2001:db8::/96")
    assert_equal(net96.broadcast_address().to_string(), String("2001:db8::ffff:ffff"))
    assert_equal(net96.num_addresses(), UInt256(4294967296))
    var net127 = IPv6Network("2001:db8::/127")
    assert_equal(net127.broadcast_address().to_string(), String("2001:db8::1"))
    assert_equal(net127.netmask().to_string(), String("ffff:ffff:ffff:ffff:ffff:ffff:ffff:fffe"))
    assert_equal(net127.hostmask().to_string(), String("::1"))
    assert_equal(net127.num_addresses(), UInt256(2))
    var net128 = IPv6Network("2001:db8::1/128")
    assert_equal(net128.broadcast_address().to_string(), String("2001:db8::1"))
    assert_equal(net128.num_addresses(), UInt256(1))
    assert_equal(
        IPv6Network("2001:db8::/32").exploded(),
        String("2001:0db8:0000:0000:0000:0000:0000:0000/32"),
    )


def test_host_iteration() raises:
    var names30 = List[String]()
    for host in IPv4Network("192.168.1.0/30").hosts():
        names30.append(host.to_string())
    assert_equal(len(names30), 2)
    assert_equal(names30[0], String("192.168.1.1"))
    assert_equal(names30[1], String("192.168.1.2"))

    var names31 = List[String]()
    for host in IPv4Network("192.168.1.0/31").hosts():
        names31.append(host.to_string())
    assert_equal(len(names31), 2)
    assert_equal(names31[0], String("192.168.1.0"))
    assert_equal(names31[1], String("192.168.1.1"))

    var names32 = List[String]()
    for host in IPv4Network("192.168.1.0/32").hosts():
        names32.append(host.to_string())
    assert_equal(len(names32), 1)
    assert_equal(names32[0], String("192.168.1.0"))

    var v6_126 = List[String]()
    for host in IPv6Network("2001:db8::/126").hosts():
        v6_126.append(host.to_string())
    assert_equal(len(v6_126), 3)
    assert_equal(v6_126[0], String("2001:db8::1"))
    assert_equal(v6_126[1], String("2001:db8::2"))
    assert_equal(v6_126[2], String("2001:db8::3"))

    var v6_127 = List[String]()
    for host in IPv6Network("2001:db8::/127").hosts():
        v6_127.append(host.to_string())
    assert_equal(len(v6_127), 2)
    assert_equal(v6_127[0], String("2001:db8::"))
    assert_equal(v6_127[1], String("2001:db8::1"))

    var v6_128 = List[String]()
    for host in IPv6Network("2001:db8::1/128").hosts():
        v6_128.append(host.to_string())
    assert_equal(len(v6_128), 1)
    assert_equal(v6_128[0], String("2001:db8::1"))


def test_host_cursor_exhaustion() raises:
    var cursor = IPv4Network("192.168.1.0/30").hosts()
    var first = cursor.__next__()
    assert_equal(first.to_string(), String("192.168.1.1"))
    var second = cursor.__next__()
    assert_equal(second.to_string(), String("192.168.1.2"))
    var exhausted = False
    try:
        _ = cursor.__next__()
    except:
        exhausted = True
    assert_equal(exhausted, True)
    var still_exhausted = False
    try:
        _ = cursor.__next__()
    except:
        still_exhausted = True
    assert_equal(still_exhausted, True)


def test_subnet_generation() raises:
    var net = IPv4Network("192.168.1.0/24")
    var default_cursor = net.subnets()
    var default_names = collect_v4_networks(default_cursor)
    assert_equal(len(default_names), 2)
    assert_equal(default_names[0], String("192.168.1.0/25"))
    assert_equal(default_names[1], String("192.168.1.128/25"))
    var quarter = net.subnets(26)
    var quarter_names = collect_v4_networks(quarter)
    assert_equal(len(quarter_names), 4)
    assert_equal(quarter_names[0], String("192.168.1.0/26"))
    assert_equal(quarter_names[1], String("192.168.1.64/26"))
    assert_equal(quarter_names[2], String("192.168.1.128/26"))
    assert_equal(quarter_names[3], String("192.168.1.192/26"))
    var same = net.subnets(24)
    var same_names = collect_v4_networks(same)
    assert_equal(len(same_names), 1)
    assert_equal(same_names[0], String("192.168.1.0/24"))
    var host_net = IPv4Network("192.168.1.5/32")
    var host_cursor = host_net.subnets()
    var host_subnets = collect_v4_networks(host_cursor)
    assert_equal(len(host_subnets), 1)
    assert_equal(host_subnets[0], String("192.168.1.5/32"))
    with assert_raises(contains="prefix: new prefix must be longer"):
        _ = net.subnets(16)
    with assert_raises(contains="prefix: prefix length diff 33 is invalid for netblock 192.168.1.0/24"):
        _ = net.subnets(33)

    var v6 = IPv6Network("2001:db8::/32")
    var v6_cursor = v6.subnets(34)
    var v6_names = collect_v6_networks(v6_cursor)
    assert_equal(len(v6_names), 4)
    assert_equal(v6_names[0], String("2001:db8::/34"))
    assert_equal(v6_names[1], String("2001:db8:4000::/34"))
    # Large enumeration stays lazy: sample the first two /48 subnets only.
    var big = v6.subnets(48)
    var first_big = big.__next__()
    var second_big = big.__next__()
    assert_equal(first_big.to_string(), String("2001:db8::/48"))
    assert_equal(second_big.to_string(), String("2001:db8:1::/48"))
    var v6_same_cursor = IPv6Network("2001:db8::/32").subnets(32)
    var v6_same = collect_v6_networks(v6_same_cursor)
    assert_equal(len(v6_same), 1)
    assert_equal(v6_same[0], String("2001:db8::/32"))
    with assert_raises(contains="prefix: new prefix must be longer"):
        _ = v6.subnets(16)
    with assert_raises(contains="prefix: prefix length diff 129 is invalid"):
        _ = v6.subnets(129)


def test_supernet() raises:
    var net = IPv4Network("192.168.1.0/24")
    assert_equal(net.supernet().to_string(), String("192.168.0.0/23"))
    assert_equal(net.supernet(16).to_string(), String("192.168.0.0/16"))
    assert_equal(net.supernet(0).to_string(), String("0.0.0.0/0"))
    assert_equal(IPv4Network("0.0.0.0/0").supernet().to_string(), String("0.0.0.0/0"))
    with assert_raises(contains="prefix: new prefix must be shorter"):
        _ = net.supernet(25)
    with assert_raises(contains="prefix:"):
        _ = net.supernet(-1)
    var v6 = IPv6Network("2001:db8::/32")
    assert_equal(v6.supernet().to_string(), String("2001:db8::/31"))
    assert_equal(v6.supernet(16).to_string(), String("2001::/16"))
    assert_equal(IPv6Network("::/0").supernet().to_string(), String("::/0"))


def test_address_exclusion() raises:
    var net = IPv4Network("192.168.1.0/24")
    var excluded = net.address_exclude(IPv4Network("192.168.1.5/32"))
    assert_equal(len(excluded), 8)
    assert_equal(excluded[0].to_string(), String("192.168.1.128/25"))
    assert_equal(excluded[1].to_string(), String("192.168.1.64/26"))
    assert_equal(excluded[2].to_string(), String("192.168.1.32/27"))
    assert_equal(excluded[3].to_string(), String("192.168.1.16/28"))
    assert_equal(excluded[4].to_string(), String("192.168.1.8/29"))
    assert_equal(excluded[5].to_string(), String("192.168.1.0/30"))
    assert_equal(excluded[6].to_string(), String("192.168.1.6/31"))
    assert_equal(excluded[7].to_string(), String("192.168.1.4/32"))

    var half = net.address_exclude(IPv4Network("192.168.1.128/25"))
    assert_equal(len(half), 1)
    assert_equal(half[0].to_string(), String("192.168.1.0/25"))

    var nothing = net.address_exclude(IPv4Network("192.168.1.0/24"))
    assert_equal(len(nothing), 0)

    with assert_raises(contains="range: 10.0.0.0/24 not contained in 192.168.1.0/24"):
        _ = net.address_exclude(IPv4Network("10.0.0.0/24"))
    with assert_raises(contains="range: 192.168.2.0/24 not contained in 192.168.1.0/24"):
        _ = net.address_exclude(IPv4Network("192.168.2.0/24"))

    var v6 = IPv6Network("2001:db8::/32").address_exclude(IPv6Network("2001:db8::/33"))
    assert_equal(len(v6), 1)
    assert_equal(v6[0].to_string(), String("2001:db8:8000::/33"))


def test_relations_and_containment() raises:
    var a = IPv4Network("192.168.1.0/24")
    var b = IPv4Network("192.168.0.0/16")
    var c = IPv4Network("10.0.0.0/8")
    assert_equal(a.overlaps(b), True)
    assert_equal(a.overlaps(c), False)
    assert_equal(a.subnet_of(b), True)
    assert_equal(b.subnet_of(a), False)
    assert_equal(b.supernet_of(a), True)
    assert_equal(a.supernet_of(b), False)
    assert_equal(a.contains(IPv4Address("192.168.1.5")), True)
    assert_equal(IPv4Address("192.168.1.5") in a, True)
    assert_equal(IPv4Address("192.168.2.5") in a, False)
    var v6 = IPv6Network("2001:db8::/32")
    assert_equal(v6.subnet_of(IPv6Network("2001:db8::/48")), False)
    assert_equal(v6.supernet_of(IPv6Network("2001:db8::/48")), True)
    assert_equal(IPv6Address("2001:db8::1") in v6, True)
    assert_equal(IPv6Address("2001:db9::1") in v6, False)


def test_network_ordering_equality_and_hashing() raises:
    var a = IPv4Network("192.168.1.0/24")
    var b = IPv4Network("192.168.1.0/25")
    var c = IPv4Network("192.168.2.0/24")
    assert_equal(a == IPv4Network("192.168.1.0/24"), True)
    assert_equal(a != b, True)
    assert_equal(a < b, True)
    assert_equal(b < a, False)
    assert_equal(a < c, True)
    assert_equal(a <= a, True)
    assert_equal(a >= a, True)
    assert_equal(
        a.__hash__() == IPv4Network("192.168.1.0/24").__hash__(), True
    )
    var v6a = IPv6Network("2001:db8::/32")
    var v6b = IPv6Network("2001:db8::/48")
    assert_equal(v6a < v6b, True)
    assert_equal(v6b < v6a, False)


def test_network_reverse_pointer_uses_address() raises:
    var net = IPv4Network("192.168.1.0/24")
    assert_equal(
        net.reverse_pointer(), String("0.1.168.192.in-addr.arpa")
    )
    var v6 = IPv6Network("2001:db8::/32")
    assert_equal(v6.reverse_pointer(), IPv6Address("2001:db8::").reverse_pointer())


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
