"""Shared helpers for native mojo_ipaddress tests."""

from std.collections import List
from std.testing import assert_equal

from mojo_ipaddress import IPv4Address, IPv6Address


def hex_of(data: Span[UInt8, _]) -> String:
    var chars = List[UInt8](capacity=2 * len(data))
    for byte in data:
        var high = Int(byte >> 4)
        var low = Int(byte & 15)
        chars.append(
            UInt8(48 + high) if high < 10 else UInt8(87 + high)
        )
        chars.append(UInt8(48 + low) if low < 10 else UInt8(87 + low))
    return String(unsafe_from_utf8=Span(chars))


def assert_v4_flags(
    address: IPv4Address,
    private: Bool,
    global_: Bool,
    reserved: Bool,
    loopback: Bool,
    link_local: Bool,
    multicast: Bool,
    unspecified: Bool,
) raises:
    assert_equal(address.is_private(), private)
    assert_equal(address.is_global(), global_)
    assert_equal(address.is_reserved(), reserved)
    assert_equal(address.is_loopback(), loopback)
    assert_equal(address.is_link_local(), link_local)
    assert_equal(address.is_multicast(), multicast)
    assert_equal(address.is_unspecified(), unspecified)


def assert_v6_flags(
    address: IPv6Address,
    private: Bool,
    global_: Bool,
    reserved: Bool,
    loopback: Bool,
    link_local: Bool,
    multicast: Bool,
    unspecified: Bool,
    site_local: Bool,
) raises:
    assert_equal(address.is_private(), private)
    assert_equal(address.is_global(), global_)
    assert_equal(address.is_reserved(), reserved)
    assert_equal(address.is_loopback(), loopback)
    assert_equal(address.is_link_local(), link_local)
    assert_equal(address.is_multicast(), multicast)
    assert_equal(address.is_unspecified(), unspecified)
    assert_equal(address.is_site_local(), site_local)
