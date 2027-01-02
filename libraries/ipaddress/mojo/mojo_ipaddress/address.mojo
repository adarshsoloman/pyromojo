"""Family-tagged IPAddress wrapper returned by the ``ip_address`` factory."""

from std.collections import List, Optional
from std.io import Writable, Writer

from mojo_ipaddress.common import FAMILY_IPV4, FAMILY_IPV6
from mojo_ipaddress.ipv4 import IPv4Address
from mojo_ipaddress.ipv6 import IPv6Address


struct IPAddress(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv4 or IPv6 address tagged with its family."""

    var _version: Int
    var _v4: IPv4Address
    var _v6: IPv6Address

    def __init__(out self, address: IPv4Address):
        self._version = FAMILY_IPV4
        self._v4 = address.copy()
        self._v6 = IPv6Address(UInt128(0))

    def __init__(out self, address: IPv6Address):
        self._version = FAMILY_IPV6
        self._v4 = IPv4Address(UInt32(0))
        self._v6 = address.copy()

    def version(self) -> Int:
        return self._version

    def to_string(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.to_string()
        return self._v6.to_string()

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

    def packed(self) -> List[UInt8]:
        if self._version == FAMILY_IPV4:
            return self._v4.packed()
        return self._v6.packed()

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

    def as_ipv4(self) -> Optional[IPv4Address]:
        if self._version == FAMILY_IPV4:
            return self._v4.copy()
        return None

    def as_ipv6(self) -> Optional[IPv6Address]:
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
            return UInt(self._version) * UInt(1000003) + UInt(self._v4.to_int())
        return UInt(self._version) * UInt(1000003) + self._v6.__hash__()

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())
