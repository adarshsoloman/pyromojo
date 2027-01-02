"""Native IPv6 address type with scope (zone) identifier support."""

from std.collections import List, Optional
from std.io import Writable, Writer
from std.utils import StaticTuple

from mojo_ipaddress.classification import (
    ipv6_is_global,
    ipv6_is_link_local,
    ipv6_is_loopback,
    ipv6_is_multicast,
    ipv6_is_private,
    ipv6_is_reserved,
    ipv6_is_site_local,
    ipv6_is_unspecified,
)
from mojo_ipaddress.common import (
    ASCII_COLON,
    ASCII_DOT,
    ASCII_PERCENT,
    HEX_LOWER,
    IPV6LENGTH,
    append_hex_group,
    append_hex_group_padded,
    append_text,
    ascii_from_buffer,
    v6_packed,
    v6_unpack,
)
from mojo_ipaddress.ipv4 import IPv4Address
from mojo_ipaddress.parsing import parse_ipv6


struct TeredoInfo(Copyable, Movable, Equatable):
    """The (server, client) IPv4 addresses embedded in a Teredo address."""

    var server: IPv4Address
    var client: IPv4Address

    def __init__(out self, server: IPv4Address, client: IPv4Address):
        self.server = server.copy()
        self.client = client.copy()

    def __eq__(self, other: Self) -> Bool:
        return self.server == other.server and self.client == other.client


def _groups(value: UInt128) -> StaticTuple[UInt16, 8]:
    var groups = StaticTuple[UInt16, 8]()
    for index in range(8):
        var shift = UInt128(112 - 16 * index)
        groups[index] = UInt16((value >> shift) & UInt128(0xFFFF))
    return groups


def _append_compressed_address(mut out: List[UInt8], value: UInt128):
    var groups = _groups(value)
    var best_start = -1
    var best_len = 0
    var run_start = -1
    var run_len = 0
    for index in range(8):
        if groups[index] == 0:
            if run_start == -1:
                run_start = index
            run_len += 1
            if run_len > best_len:
                best_len = run_len
                best_start = run_start
        else:
            run_start = -1
            run_len = 0

    var index = 0
    var first = True
    var after_compression = False
    while index < 8:
        if best_len >= 2 and index == best_start:
            out.append(ASCII_COLON)
            out.append(ASCII_COLON)
            index += best_len
            first = False
            after_compression = True
        else:
            if not first and not after_compression:
                out.append(ASCII_COLON)
            append_hex_group(out, groups[index])
            first = False
            after_compression = False
            index += 1


def _append_exploded_address(mut out: List[UInt8], value: UInt128):
    var groups = _groups(value)
    for index in range(8):
        if index != 0:
            out.append(ASCII_COLON)
        append_hex_group_padded(out, groups[index])


def compressed_address_string(value: UInt128) -> String:
    """Canonical compressed IPv6 address text without a scope suffix."""
    var out = List[UInt8](capacity=39)
    _append_compressed_address(out, value)
    return ascii_from_buffer(out)


def exploded_address_string(value: UInt128) -> String:
    """Expanded eight-group IPv6 address text without a scope suffix."""
    var out = List[UInt8](capacity=39)
    _append_exploded_address(out, value)
    return ascii_from_buffer(out)


def reverse_pointer_string(value: UInt128) -> String:
    """RFC 3596 reverse pointer for an IPv6 value (no scope)."""
    var out = List[UInt8](capacity=72)
    var index = 0
    while index < 32:
        var shift = UInt128(4 * index)
        var nibble = Int((value >> shift) & UInt128(0xF))
        out.append(HEX_LOWER[nibble])
        if index != 31:
            out.append(ASCII_DOT)
        index += 1
    out.append(ASCII_DOT)
    append_text(out, String("ip6.arpa"))
    return ascii_from_buffer(out)


struct IPv6Address(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv6 address stored as a 128-bit integer plus an optional scope."""

    var _value: UInt128
    var _scope_id: Optional[String]

    def __init__(out self, text: String) raises:
        var parsed = parse_ipv6(text)
        self._value = parsed.value
        self._scope_id = parsed.scope.copy()

    def __init__(out self, value: UInt128):
        self._value = value
        self._scope_id = None

    def __init__(out self, packed: Span[UInt8, _]) raises:
        self._value = v6_unpack(packed)
        self._scope_id = None

    def to_int(self) -> UInt128:
        return self._value

    def packed(self) -> List[UInt8]:
        return v6_packed(self._value)

    def to_string(self) -> String:
        var out = List[UInt8](capacity=45)
        _append_compressed_address(out, self._value)
        if self._scope_id is not None:
            out.append(ASCII_PERCENT)
            append_text(out, self._scope_id.value())
        return ascii_from_buffer(out)

    def compressed(self) -> String:
        return self.to_string()

    def exploded(self) -> String:
        var out = List[UInt8](capacity=39)
        _append_exploded_address(out, self._value)
        return ascii_from_buffer(out)

    def reverse_pointer(self) -> String:
        return reverse_pointer_string(self._value)

    def version(self) -> Int:
        return 6

    def max_prefixlen(self) -> Int:
        return IPV6LENGTH

    def scope_id(self) -> Optional[String]:
        return self._scope_id.copy()

    def ipv4_mapped(self) -> Optional[IPv4Address]:
        if (self._value >> 32) == UInt128(0xFFFF):
            return IPv4Address(UInt32(self._value & UInt128(0xFFFFFFFF)))
        return None

    def sixtofour(self) -> Optional[IPv4Address]:
        if (self._value >> 112) == UInt128(0x2002):
            return IPv4Address(
                UInt32((self._value >> 80) & UInt128(0xFFFFFFFF))
            )
        return None

    def teredo(self) -> Optional[TeredoInfo]:
        if (self._value >> 96) == UInt128(0x20010000):
            var server = IPv4Address(
                UInt32((self._value >> 64) & UInt128(0xFFFFFFFF))
            )
            var client = IPv4Address(
                UInt32((~self._value) & UInt128(0xFFFFFFFF))
            )
            return TeredoInfo(server, client)
        return None

    def is_private(self) -> Bool:
        return ipv6_is_private(self._value)

    def is_global(self) -> Bool:
        return ipv6_is_global(self._value)

    def is_reserved(self) -> Bool:
        return ipv6_is_reserved(self._value)

    def is_loopback(self) -> Bool:
        return ipv6_is_loopback(self._value)

    def is_link_local(self) -> Bool:
        return ipv6_is_link_local(self._value)

    def is_multicast(self) -> Bool:
        return ipv6_is_multicast(self._value)

    def is_unspecified(self) -> Bool:
        return ipv6_is_unspecified(self._value)

    def is_site_local(self) -> Bool:
        return ipv6_is_site_local(self._value)

    def __eq__(self, other: Self) -> Bool:
        return self._value == other._value and self._scope_id == other._scope_id

    def __lt__(self, other: Self) -> Bool:
        if self._value != other._value:
            return self._value < other._value
        if self._scope_id is None:
            return other._scope_id is not None
        if other._scope_id is None:
            return False
        return self._scope_id.value() < other._scope_id.value()

    def __hash__(self) -> UInt:
        var hash_value = UInt(1469598103934665603)
        var prime = UInt(1099511628211)
        var index = 0
        while index < 16:
            var shift = UInt128(120 - 8 * index)
            var byte = (self._value >> shift) & UInt128(0xFF)
            hash_value = (hash_value ^ UInt(byte)) * prime
            index += 1
        if self._scope_id is not None:
            hash_value = (hash_value ^ UInt(255)) * prime
            for byte in self._scope_id.value().as_bytes():
                hash_value = (hash_value ^ UInt(byte)) * prime
        return hash_value

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())
