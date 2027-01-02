"""Native IPv4 address type."""

from std.collections import List
from std.io import Writable, Writer

from mojo_ipaddress.classification import (
    ipv4_is_global,
    ipv4_is_link_local,
    ipv4_is_loopback,
    ipv4_is_multicast,
    ipv4_is_private,
    ipv4_is_reserved,
    ipv4_is_unspecified,
)
from mojo_ipaddress.common import (
    ASCII_DOT,
    ASCII_ZERO,
    IPV4LENGTH,
    append_text,
    append_uint_decimal,
    ascii_from_buffer,
    v4_packed,
    v4_unpack,
)
from mojo_ipaddress.parsing import parse_ipv4


struct IPv4Address(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv4 address stored as a 32-bit network-order integer."""

    var _value: UInt32

    def __init__(out self, text: String) raises:
        self._value = parse_ipv4(text)

    def __init__(out self, value: UInt32):
        self._value = value

    def __init__(out self, packed: Span[UInt8, _]) raises:
        self._value = v4_unpack(packed)

    def to_int(self) -> UInt32:
        return self._value

    def packed(self) -> List[UInt8]:
        return v4_packed(self._value)

    def to_string(self) -> String:
        var out = List[UInt8](capacity=15)
        var shift = 24
        var index = 0
        while index < 4:
            var octet = UInt64(
                Int((self._value >> UInt32(shift)) & UInt32(0xFF))
            )
            append_uint_decimal(out, octet)
            if index != 3:
                out.append(ASCII_DOT)
            shift -= 8
            index += 1
        return ascii_from_buffer(out)

    def compressed(self) -> String:
        return self.to_string()

    def exploded(self) -> String:
        return self.to_string()

    def reverse_pointer(self) -> String:
        var out = List[UInt8](capacity=30)
        var index = 0
        while index < 4:
            var shift = 8 * index
            var octet = UInt64(
                Int((self._value >> UInt32(shift)) & UInt32(0xFF))
            )
            append_uint_decimal(out, octet)
            out.append(ASCII_DOT)
            index += 1
        append_text(out, String("in-addr.arpa"))
        return ascii_from_buffer(out)

    def version(self) -> Int:
        return 4

    def max_prefixlen(self) -> Int:
        return IPV4LENGTH

    def is_private(self) -> Bool:
        return ipv4_is_private(self._value)

    def is_global(self) -> Bool:
        return ipv4_is_global(self._value)

    def is_reserved(self) -> Bool:
        return ipv4_is_reserved(self._value)

    def is_loopback(self) -> Bool:
        return ipv4_is_loopback(self._value)

    def is_link_local(self) -> Bool:
        return ipv4_is_link_local(self._value)

    def is_multicast(self) -> Bool:
        return ipv4_is_multicast(self._value)

    def is_unspecified(self) -> Bool:
        return ipv4_is_unspecified(self._value)

    def __eq__(self, other: Self) -> Bool:
        return self._value == other._value

    def __lt__(self, other: Self) -> Bool:
        return self._value < other._value

    def __hash__(self) -> UInt:
        return UInt(self._value)

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())
