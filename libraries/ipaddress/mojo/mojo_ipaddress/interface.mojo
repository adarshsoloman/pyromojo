"""Native IPv4/IPv6 interface types and the tagged IPInterface wrapper."""

from std.collections import List, Optional
from std.io import Writable, Writer

from mojo_ipaddress.address import IPAddress
from mojo_ipaddress.common import (
    ASCII_SLASH,
    FAMILY_IPV4,
    FAMILY_IPV6,
    IPV4LENGTH,
    IPV6LENGTH,
    append_int_decimal,
    append_text,
    ascii_from_buffer,
    check_v4_prefix,
    check_v6_prefix,
    v4_host_mask,
    v4_mask,
    v6_host_mask,
    v6_mask,
)
from mojo_ipaddress.ipv4 import IPv4Address
from mojo_ipaddress.ipv6 import (
    IPv6Address,
    exploded_address_string,
    reverse_pointer_string,
)
from mojo_ipaddress.network import (
    IPNetwork,
    IPv4Network,
    IPv6Network,
    _make_v4_network,
    _make_v6_network,
)
from mojo_ipaddress.parsing import (
    parse_ipv4_mask_prefix,
    parse_ipv6_mask_prefix,
    split_cidr,
)


# ---------------------------------------------------------------------------
# IPv4Interface
# ---------------------------------------------------------------------------


struct IPv4Interface(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv4 address paired with a prefix length and derived network."""

    var _address: IPv4Address
    var _prefixlen: Int

    def __init__(out self, *, _raw_address: IPv4Address, _raw_prefix: Int):
        self._address = _raw_address.copy()
        self._prefixlen = _raw_prefix

    def __init__(out self, text: String) raises:
        var parts = split_cidr(text)
        var address = IPv4Address(parts.address)
        var prefix = IPV4LENGTH
        if parts.mask is not None:
            prefix = parse_ipv4_mask_prefix(parts.mask.value())
        check_v4_prefix(prefix)
        self._address = address.copy()
        self._prefixlen = prefix

    def __init__(out self, address: IPv4Address, prefix: Int = IPV4LENGTH) raises:
        check_v4_prefix(prefix)
        self._address = address.copy()
        self._prefixlen = prefix

    def ip(self) -> IPv4Address:
        return self._address.copy()

    def network(self) -> IPv4Network:
        return _make_v4_network(
            self._address.to_int() & v4_mask(self._prefixlen), self._prefixlen
        )

    def netmask(self) -> IPv4Address:
        return IPv4Address(v4_mask(self._prefixlen))

    def hostmask(self) -> IPv4Address:
        return IPv4Address(v4_host_mask(self._prefixlen))

    def prefixlen(self) -> Int:
        return self._prefixlen

    def version(self) -> Int:
        return 4

    def max_prefixlen(self) -> Int:
        return IPV4LENGTH

    def to_int(self) -> UInt32:
        return self._address.to_int()

    def packed(self) -> List[UInt8]:
        return self._address.packed()

    def to_string(self) -> String:
        var out = List[UInt8](capacity=18)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_int_decimal(out, self._prefixlen)
        return ascii_from_buffer(out)

    def with_prefixlen(self) -> String:
        return self.to_string()

    def with_netmask(self) -> String:
        var out = List[UInt8](capacity=34)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_text(out, self.netmask().to_string())
        return ascii_from_buffer(out)

    def with_hostmask(self) -> String:
        var out = List[UInt8](capacity=34)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_text(out, self.hostmask().to_string())
        return ascii_from_buffer(out)

    def compressed(self) -> String:
        return self.to_string()

    def exploded(self) -> String:
        return self.to_string()

    def reverse_pointer(self) -> String:
        return self._address.reverse_pointer()

    def is_private(self) -> Bool:
        return self._address.is_private()

    def is_global(self) -> Bool:
        return self._address.is_global()

    def is_reserved(self) -> Bool:
        return self._address.is_reserved()

    def is_loopback(self) -> Bool:
        return self._address.is_loopback()

    def is_link_local(self) -> Bool:
        return self._address.is_link_local()

    def is_multicast(self) -> Bool:
        return self._address.is_multicast()

    def is_unspecified(self) -> Bool:
        return self._address.is_unspecified()

    def __eq__(self, other: Self) -> Bool:
        return self._address == other._address and self._prefixlen == other._prefixlen

    def __lt__(self, other: Self) -> Bool:
        var self_net = self.network()
        var other_net = other.network()
        if self_net != other_net:
            return self_net < other_net
        return self._address < other._address

    def __hash__(self) -> UInt:
        return (
            UInt(self._address.to_int()) * UInt(16777619)
            + UInt(self._prefixlen) * UInt(257)
            + UInt(self.network().network_address().to_int())
        )

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())


# ---------------------------------------------------------------------------
# IPv6Interface
# ---------------------------------------------------------------------------


struct IPv6Interface(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv6 address paired with a prefix length and derived network."""

    var _address: IPv6Address
    var _prefixlen: Int

    def __init__(out self, *, _raw_address: IPv6Address, _raw_prefix: Int):
        self._address = _raw_address.copy()
        self._prefixlen = _raw_prefix

    def __init__(out self, text: String) raises:
        var parts = split_cidr(text)
        var address = IPv6Address(parts.address)
        var prefix = IPV6LENGTH
        if parts.mask is not None:
            prefix = parse_ipv6_mask_prefix(parts.mask.value())
        check_v6_prefix(prefix)
        self._address = address.copy()
        self._prefixlen = prefix

    def __init__(out self, address: IPv6Address, prefix: Int = IPV6LENGTH) raises:
        check_v6_prefix(prefix)
        self._address = address.copy()
        self._prefixlen = prefix

    def ip(self) -> IPv6Address:
        return self._address.copy()

    def network(self) -> IPv6Network:
        return _make_v6_network(
            self._address.to_int() & v6_mask(self._prefixlen), self._prefixlen
        )

    def netmask(self) -> IPv6Address:
        return IPv6Address(v6_mask(self._prefixlen))

    def hostmask(self) -> IPv6Address:
        return IPv6Address(v6_host_mask(self._prefixlen))

    def prefixlen(self) -> Int:
        return self._prefixlen

    def version(self) -> Int:
        return 6

    def max_prefixlen(self) -> Int:
        return IPV6LENGTH

    def to_int(self) -> UInt128:
        return self._address.to_int()

    def packed(self) -> List[UInt8]:
        return self._address.packed()

    def scope_id(self) -> Optional[String]:
        return self._address.scope_id()

    def ipv4_mapped(self) -> Optional[IPv4Address]:
        return self._address.ipv4_mapped()

    def sixtofour(self) -> Optional[IPv4Address]:
        return self._address.sixtofour()

    def to_string(self) -> String:
        var out = List[UInt8](capacity=48)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_int_decimal(out, self._prefixlen)
        return ascii_from_buffer(out)

    def with_prefixlen(self) -> String:
        return self.to_string()

    def with_netmask(self) -> String:
        var out = List[UInt8](capacity=80)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_text(out, self.netmask().to_string())
        return ascii_from_buffer(out)

    def with_hostmask(self) -> String:
        var out = List[UInt8](capacity=80)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_text(out, self.hostmask().to_string())
        return ascii_from_buffer(out)

    def compressed(self) -> String:
        return self.to_string()

    def exploded(self) -> String:
        var out = List[UInt8](capacity=48)
        append_text(out, exploded_address_string(self._address.to_int()))
        out.append(ASCII_SLASH)
        append_int_decimal(out, self._prefixlen)
        return ascii_from_buffer(out)

    def reverse_pointer(self) -> String:
        return reverse_pointer_string(self._address.to_int())

    def is_private(self) -> Bool:
        return self._address.is_private()

    def is_global(self) -> Bool:
        return self._address.is_global()

    def is_reserved(self) -> Bool:
        return self._address.is_reserved()

    def is_loopback(self) -> Bool:
        if self._address.to_int() != UInt128(1):
            return False
        return self.network().is_loopback()

    def is_link_local(self) -> Bool:
        return self._address.is_link_local()

    def is_multicast(self) -> Bool:
        return self._address.is_multicast()

    def is_unspecified(self) -> Bool:
        if self._address.to_int() != UInt128(0):
            return False
        return self.network().is_unspecified()

    def is_site_local(self) -> Bool:
        return self._address.is_site_local()

    def __eq__(self, other: Self) -> Bool:
        return self._address == other._address and self._prefixlen == other._prefixlen

    def __lt__(self, other: Self) -> Bool:
        var self_net = self.network()
        var other_net = other.network()
        if self_net != other_net:
            return self_net < other_net
        return self._address < other._address

    def __hash__(self) -> UInt:
        return (
            self._address.__hash__()
            + UInt(self._prefixlen) * UInt(257)
            + UInt(self.network().network_address().to_int() & UInt128(0xFFFFFFFFFFFFFFFF))
        )

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())


# ---------------------------------------------------------------------------
# IPInterface (family-tagged wrapper)
# ---------------------------------------------------------------------------


def _make_v4_interface(value: UInt32, prefix: Int) -> IPv4Interface:
    return IPv4Interface(_raw_address=IPv4Address(value), _raw_prefix=prefix)


def _make_v6_interface(value: UInt128, prefix: Int) -> IPv6Interface:
    return IPv6Interface(_raw_address=IPv6Address(value), _raw_prefix=prefix)


struct IPInterface(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv4 or IPv6 interface tagged with its family."""

    var _version: Int
    var _v4: IPv4Interface
    var _v6: IPv6Interface

    def __init__(out self, interface: IPv4Interface):
        self._version = FAMILY_IPV4
        self._v4 = interface.copy()
        self._v6 = _make_v6_interface(UInt128(0), 0)

    def __init__(out self, interface: IPv6Interface):
        self._version = FAMILY_IPV6
        self._v4 = _make_v4_interface(UInt32(0), 0)
        self._v6 = interface.copy()

    def version(self) -> Int:
        return self._version

    def to_string(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.to_string()
        return self._v6.to_string()

    def ip(self) -> IPAddress:
        if self._version == FAMILY_IPV4:
            return IPAddress(self._v4.ip())
        return IPAddress(self._v6.ip())

    def network(self) -> IPNetwork:
        if self._version == FAMILY_IPV4:
            return IPNetwork(self._v4.network())
        return IPNetwork(self._v6.network())

    def netmask(self) -> IPAddress:
        if self._version == FAMILY_IPV4:
            return IPAddress(self._v4.netmask())
        return IPAddress(self._v6.netmask())

    def hostmask(self) -> IPAddress:
        if self._version == FAMILY_IPV4:
            return IPAddress(self._v4.hostmask())
        return IPAddress(self._v6.hostmask())

    def prefixlen(self) -> Int:
        if self._version == FAMILY_IPV4:
            return self._v4.prefixlen()
        return self._v6.prefixlen()

    def with_prefixlen(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.with_prefixlen()
        return self._v6.with_prefixlen()

    def with_netmask(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.with_netmask()
        return self._v6.with_netmask()

    def with_hostmask(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.with_hostmask()
        return self._v6.with_hostmask()

    def compressed(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.compressed()
        return self._v6.compressed()

    def exploded(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.exploded()
        return self._v6.exploded()

    def reverse_pointer(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.reverse_pointer()
        return self._v6.reverse_pointer()

    def is_private(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_private()
        return self._v6.is_private()

    def is_global(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_global()
        return self._v6.is_global()

    def is_reserved(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_reserved()
        return self._v6.is_reserved()

    def is_loopback(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_loopback()
        return self._v6.is_loopback()

    def is_link_local(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_link_local()
        return self._v6.is_link_local()

    def is_multicast(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_multicast()
        return self._v6.is_multicast()

    def is_unspecified(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_unspecified()
        return self._v6.is_unspecified()

    def is_site_local(self) -> Bool:
        if self._version == FAMILY_IPV6:
            return self._v6.is_site_local()
        return False

    def as_ipv4(self) -> Optional[IPv4Interface]:
        if self._version == FAMILY_IPV4:
            return self._v4.copy()
        return None

    def as_ipv6(self) -> Optional[IPv6Interface]:
        if self._version == FAMILY_IPV6:
            return self._v6.copy()
        return None

    def __eq__(self, other: Self) -> Bool:
        if self._version != other._version:
            return False
        if self._version == FAMILY_IPV4:
            return self._v4 == other._v4
        return self._v6 == other._v6

    def __lt__(self, other: Self) -> Bool:
        if self._version != other._version:
            return self._version < other._version
        if self._version == FAMILY_IPV4:
            return self._v4 < other._v4
        return self._v6 < other._v6

    def __hash__(self) -> UInt:
        if self._version == FAMILY_IPV4:
            return UInt(self._version) * UInt(1000003) + self._v4.__hash__()
        return UInt(self._version) * UInt(1000003) + self._v6.__hash__()

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())
