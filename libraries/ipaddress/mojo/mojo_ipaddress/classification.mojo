"""Address classification tables and predicates from CPython 3.12.3.

The ranges below are the exact `_IPv4Constants` / `_IPv6Constants` tables
recorded from CPython 3.12.3 (see probes/cpython_api.json
`classification_tables`). They are version-specific lookup data, not a network
security policy.
"""

from std.utils import StaticTuple

from mojo_ipaddress.common import v4_mask, v6_mask


# IPv4 `_private_networks` (CPython 3.12.3).
comptime V4_PRIVATE_VALUES: StaticTuple[UInt32, 14] = StaticTuple[UInt32, 14](
    0x00000000,  # 0.0.0.0/8
    0x0A000000,  # 10.0.0.0/8
    0x7F000000,  # 127.0.0.0/8
    0xA9FE0000,  # 169.254.0.0/16
    0xAC100000,  # 172.16.0.0/12
    0xC0000000,  # 192.0.0.0/24
    0xC00000AA,  # 192.0.0.170/31
    0xC0000200,  # 192.0.2.0/24
    0xC0A80000,  # 192.168.0.0/16
    0xC6120000,  # 198.18.0.0/15
    0xC6336400,  # 198.51.100.0/24
    0xCB007100,  # 203.0.113.0/24
    0xF0000000,  # 240.0.0.0/4
    0xFFFFFFFF,  # 255.255.255.255/32
)
comptime V4_PRIVATE_PREFIXES: StaticTuple[Int, 14] = StaticTuple[Int, 14](
    8, 8, 8, 16, 12, 24, 31, 24, 16, 15, 24, 24, 4, 32
)

# IPv4 `_private_networks_exceptions`.
comptime V4_PRIVATE_EXCEPTION_VALUES: StaticTuple[UInt32, 2] = StaticTuple[UInt32, 2](
    0xC0000009,  # 192.0.0.9/32
    0xC000000A,  # 192.0.0.10/32
)
comptime V4_PRIVATE_EXCEPTION_PREFIXES: StaticTuple[Int, 2] = StaticTuple[Int, 2](
    32, 32
)

comptime V4_PUBLIC_VALUE: UInt32 = 0x64400000  # 100.64.0.0/10
comptime V4_PUBLIC_PREFIX: Int = 10
comptime V4_RESERVED_VALUE: UInt32 = 0xF0000000  # 240.0.0.0/4
comptime V4_RESERVED_PREFIX: Int = 4
comptime V4_LINK_LOCAL_VALUE: UInt32 = 0xA9FE0000  # 169.254.0.0/16
comptime V4_LINK_LOCAL_PREFIX: Int = 16
comptime V4_LOOPBACK_VALUE: UInt32 = 0x7F000000  # 127.0.0.0/8
comptime V4_LOOPBACK_PREFIX: Int = 8
comptime V4_MULTICAST_VALUE: UInt32 = 0xE0000000  # 224.0.0.0/4
comptime V4_MULTICAST_PREFIX: Int = 4

# IPv6 `_private_networks` (CPython 3.12.3).
comptime V6_PRIVATE_VALUES: StaticTuple[UInt128, 10] = StaticTuple[UInt128, 10](
    0x00000000000000000000000000000001,  # ::1/128
    0x00000000000000000000000000000000,  # ::/128
    0x00000000000000000000FFFF00000000,  # ::ffff:0:0/96
    0x0064FF9B000100000000000000000000,  # 64:ff9b:1::/48
    0x01000000000000000000000000000000,  # 100::/64
    0x20010000000000000000000000000000,  # 2001::/23
    0x20010DB8000000000000000000000000,  # 2001:db8::/32
    0x20020000000000000000000000000000,  # 2002::/16
    0xFC000000000000000000000000000000,  # fc00::/7
    0xFE800000000000000000000000000000,  # fe80::/10
)
comptime V6_PRIVATE_PREFIXES: StaticTuple[Int, 10] = StaticTuple[Int, 10](
    128, 128, 96, 48, 64, 23, 32, 16, 7, 10
)

# IPv6 `_private_networks_exceptions`.
comptime V6_PRIVATE_EXCEPTION_VALUES: StaticTuple[UInt128, 6] = StaticTuple[
    UInt128, 6
](
    0x20010001000000000000000000000001,  # 2001:1::1/128
    0x20010001000000000000000000000002,  # 2001:1::2/128
    0x20010003000000000000000000000000,  # 2001:3::/32
    0x20010004011200000000000000000000,  # 2001:4:112::/48
    0x20010020000000000000000000000000,  # 2001:20::/28
    0x20010030000000000000000000000000,  # 2001:30::/28
)
comptime V6_PRIVATE_EXCEPTION_PREFIXES: StaticTuple[Int, 6] = StaticTuple[
    Int, 6
](128, 128, 32, 48, 28, 28)

# IPv6 `_reserved_networks`.
comptime V6_RESERVED_VALUES: StaticTuple[UInt128, 15] = StaticTuple[UInt128, 15](
    0x00000000000000000000000000000000,  # ::/8
    0x01000000000000000000000000000000,  # 100::/8
    0x02000000000000000000000000000000,  # 200::/7
    0x04000000000000000000000000000000,  # 400::/6
    0x08000000000000000000000000000000,  # 800::/5
    0x10000000000000000000000000000000,  # 1000::/4
    0x40000000000000000000000000000000,  # 4000::/3
    0x60000000000000000000000000000000,  # 6000::/3
    0x80000000000000000000000000000000,  # 8000::/3
    0xA0000000000000000000000000000000,  # a000::/3
    0xC0000000000000000000000000000000,  # c000::/3
    0xE0000000000000000000000000000000,  # e000::/4
    0xF0000000000000000000000000000000,  # f000::/5
    0xF8000000000000000000000000000000,  # f800::/6
    0xFE000000000000000000000000000000,  # fe00::/9
)
comptime V6_RESERVED_PREFIXES: StaticTuple[Int, 15] = StaticTuple[Int, 15](
    8, 8, 7, 6, 5, 4, 3, 3, 3, 3, 3, 4, 5, 6, 9
)

comptime V6_LINK_LOCAL_VALUE: UInt128 = 0xFE800000000000000000000000000000
comptime V6_LINK_LOCAL_PREFIX: Int = 10
comptime V6_MULTICAST_VALUE: UInt128 = 0xFF000000000000000000000000000000
comptime V6_MULTICAST_PREFIX: Int = 8
comptime V6_SITE_LOCAL_VALUE: UInt128 = 0xFEC00000000000000000000000000000
comptime V6_SITE_LOCAL_PREFIX: Int = 10


def _v4_in(value: UInt32, network: UInt32, prefix: Int) -> Bool:
    return (value & v4_mask(prefix)) == network


def _v6_in(value: UInt128, network: UInt128, prefix: Int) -> Bool:
    return (value & v6_mask(prefix)) == network


def ipv4_is_private(value: UInt32) -> Bool:
    var in_private = False
    for index in range(14):
        if _v4_in(value, V4_PRIVATE_VALUES[index], V4_PRIVATE_PREFIXES[index]):
            in_private = True
            break
    if not in_private:
        return False
    for index in range(2):
        if _v4_in(
            value,
            V4_PRIVATE_EXCEPTION_VALUES[index],
            V4_PRIVATE_EXCEPTION_PREFIXES[index],
        ):
            return False
    return True


def ipv4_is_global(value: UInt32) -> Bool:
    if _v4_in(value, V4_PUBLIC_VALUE, V4_PUBLIC_PREFIX):
        return False
    return not ipv4_is_private(value)


def ipv4_is_reserved(value: UInt32) -> Bool:
    return _v4_in(value, V4_RESERVED_VALUE, V4_RESERVED_PREFIX)


def ipv4_is_loopback(value: UInt32) -> Bool:
    return _v4_in(value, V4_LOOPBACK_VALUE, V4_LOOPBACK_PREFIX)


def ipv4_is_link_local(value: UInt32) -> Bool:
    return _v4_in(value, V4_LINK_LOCAL_VALUE, V4_LINK_LOCAL_PREFIX)


def ipv4_is_multicast(value: UInt32) -> Bool:
    return _v4_in(value, V4_MULTICAST_VALUE, V4_MULTICAST_PREFIX)


def ipv4_is_unspecified(value: UInt32) -> Bool:
    return value == UInt32(0)


def ipv6_is_private(value: UInt128) -> Bool:
    # IPv4-mapped addresses delegate to the embedded IPv4 semantics.
    if (value >> 32) == UInt128(0xFFFF):
        return ipv4_is_private(UInt32(value & UInt128(0xFFFFFFFF)))
    var in_private = False
    for index in range(10):
        if _v6_in(value, V6_PRIVATE_VALUES[index], V6_PRIVATE_PREFIXES[index]):
            in_private = True
            break
    if not in_private:
        return False
    for index in range(6):
        if _v6_in(
            value,
            V6_PRIVATE_EXCEPTION_VALUES[index],
            V6_PRIVATE_EXCEPTION_PREFIXES[index],
        ):
            return False
    return True


def ipv6_is_global(value: UInt128) -> Bool:
    return not ipv6_is_private(value)


def ipv6_is_reserved(value: UInt128) -> Bool:
    for index in range(15):
        if _v6_in(value, V6_RESERVED_VALUES[index], V6_RESERVED_PREFIXES[index]):
            return True
    return False


def ipv6_is_loopback(value: UInt128) -> Bool:
    return value == UInt128(1)


def ipv6_is_link_local(value: UInt128) -> Bool:
    return _v6_in(value, V6_LINK_LOCAL_VALUE, V6_LINK_LOCAL_PREFIX)


def ipv6_is_multicast(value: UInt128) -> Bool:
    return _v6_in(value, V6_MULTICAST_VALUE, V6_MULTICAST_PREFIX)


def ipv6_is_unspecified(value: UInt128) -> Bool:
    return value == UInt128(0)


def ipv6_is_site_local(value: UInt128) -> Bool:
    return _v6_in(value, V6_SITE_LOCAL_VALUE, V6_SITE_LOCAL_PREFIX)


def ipv4_network_is_private(start: UInt32, end: UInt32) -> Bool:
    var in_private = False
    for index in range(14):
        var value = V4_PRIVATE_VALUES[index]
        var prefix = V4_PRIVATE_PREFIXES[index]
        if _v4_in(start, value, prefix) and _v4_in(end, value, prefix):
            in_private = True
            break
    if not in_private:
        return False
    for index in range(2):
        var value = V4_PRIVATE_EXCEPTION_VALUES[index]
        var prefix = V4_PRIVATE_EXCEPTION_PREFIXES[index]
        if _v4_in(start, value, prefix) or _v4_in(end, value, prefix):
            return False
    return True


def ipv4_network_is_global(start: UInt32, end: UInt32) -> Bool:
    if _v4_in(start, V4_PUBLIC_VALUE, V4_PUBLIC_PREFIX) and _v4_in(
        end, V4_PUBLIC_VALUE, V4_PUBLIC_PREFIX
    ):
        return False
    return not ipv4_network_is_private(start, end)


def ipv6_network_is_private(start: UInt128, end: UInt128) -> Bool:
    var in_private = False
    for index in range(10):
        var value = V6_PRIVATE_VALUES[index]
        var prefix = V6_PRIVATE_PREFIXES[index]
        if _v6_in(start, value, prefix) and _v6_in(end, value, prefix):
            in_private = True
            break
    if not in_private:
        return False
    for index in range(6):
        var value = V6_PRIVATE_EXCEPTION_VALUES[index]
        var prefix = V6_PRIVATE_EXCEPTION_PREFIXES[index]
        if _v6_in(start, value, prefix) or _v6_in(end, value, prefix):
            return False
    return True


def ipv6_network_is_global(start: UInt128, end: UInt128) -> Bool:
    return not ipv6_network_is_private(start, end)
