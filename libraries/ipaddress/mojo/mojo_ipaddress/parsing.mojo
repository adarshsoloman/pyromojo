"""IPv4/IPv6 text parsers, CIDR splitting, and prefix/mask validation."""

from std.collections import Optional
from std.utils import StaticTuple

from mojo_ipaddress.common import (
    ASCII_COLON,
    ASCII_DOT,
    ASCII_PERCENT,
    ASCII_SLASH,
    IPV4LENGTH,
    IPV6LENGTH,
    copy_slice,
    shl128,
    v4_mask_to_prefix,
)


comptime EMPTY_PART: UInt32 = 0xFFFFFFFF


struct ParsedIPv6(Copyable, Movable):
    """Result of parsing an IPv6 address text (value plus optional scope)."""

    var value: UInt128
    var scope: Optional[String]

    def __init__(out self, value: UInt128, scope: Optional[String] = None):
        self.value = value
        self.scope = scope


struct CidrParts(Copyable, Movable):
    """An address text split from an optional '/mask' suffix."""

    var address: String
    var mask: Optional[String]

    def __init__(out self, address: String, mask: Optional[String] = None):
        self.address = address
        self.mask = mask


def _is_digit(byte: UInt8) -> Bool:
    return byte >= UInt8(48) and byte <= UInt8(57)


def _hex_value(byte: UInt8) -> Int:
    if byte >= UInt8(48) and byte <= UInt8(57):
        return Int(byte - UInt8(48))
    if byte >= UInt8(97) and byte <= UInt8(102):
        return Int(byte - UInt8(97)) + 10
    if byte >= UInt8(65) and byte <= UInt8(70):
        return Int(byte - UInt8(65)) + 10
    return -1


def split_cidr(text: String) raises -> CidrParts:
    """Split 'address/mask' text on the single permitted slash."""
    var length = text.byte_length()
    var bytes_view = text.as_bytes()
    var slash = -1
    var index = 0
    while index < length:
        if bytes_view[index] == ASCII_SLASH:
            if slash != -1:
                raise Error("value: only one '/' permitted in '" + text + "'")
            slash = index
        index += 1
    if slash == -1:
        return CidrParts(text.copy(), None)
    return CidrParts(
        copy_slice(text, 0, slash), copy_slice(text, slash + 1, length)
    )


def parse_ipv4(text: String) raises -> UInt32:
    """Parse strict dotted-decimal IPv4 text into a 32-bit value."""
    var length = text.byte_length()
    var bytes_view = text.as_bytes()
    var index = 0
    while index < length:
        if bytes_view[index] == ASCII_SLASH:
            raise Error("value: unexpected '/' in address")
        index += 1
    if length == 0:
        raise Error("value: address cannot be empty")

    var component_count = 1
    index = 0
    while index < length:
        if bytes_view[index] == ASCII_DOT:
            component_count += 1
        index += 1
    if component_count != 4:
        raise Error("value: expected 4 octets")

    var value = UInt32(0)
    var octet = 0
    var digits = 0
    var started_with_zero = False
    index = 0
    while index <= length:
        var at_end = index == length
        var is_dot = (not at_end) and bytes_view[index] == ASCII_DOT
        if at_end or is_dot:
            if digits == 0:
                raise Error("value: empty octet not permitted")
            if digits > 1 and started_with_zero:
                raise Error("value: leading zeros are not permitted")
            if octet > 255:
                raise Error("value: octet out of range (0-255)")
            value = (value << 8) | UInt32(octet)
            octet = 0
            digits = 0
            started_with_zero = False
        else:
            var byte = bytes_view[index]
            if not _is_digit(byte):
                raise Error("value: only decimal digits permitted")
            if digits == 0:
                started_with_zero = byte == UInt8(48)
            octet = octet * 10 + Int(byte - UInt8(48))
            digits += 1
            if octet > 255:
                raise Error("value: octet out of range (0-255)")
            if digits > 3:
                raise Error("value: octet out of range (0-255)")
        index += 1
    return value


def _contains_dot(bytes_view: Span[UInt8, _], start: Int, end: Int) -> Bool:
    var index = start
    while index < end:
        if bytes_view[index] == ASCII_DOT:
            return True
        index += 1
    return False


def _parse_hextet(
    bytes_view: Span[UInt8, _], start: Int, end: Int
) raises -> UInt32:
    var value = UInt32(0)
    var index = start
    while index < end:
        var digit = _hex_value(bytes_view[index])
        if digit < 0:
            raise Error("value: only hex digits permitted")
        value = (value << 4) | UInt32(digit)
        index += 1
    if end - start > 4:
        raise Error("value: at most 4 characters permitted in group")
    return value


def parse_ipv6(text: String) raises -> ParsedIPv6:
    """Parse IPv6 text with optional '::' compression, embedded IPv4 and scope."""
    var length = text.byte_length()
    var bytes_view = text.as_bytes()
    var index = 0
    while index < length:
        if bytes_view[index] == ASCII_SLASH:
            raise Error("value: unexpected '/' in address")
        index += 1
    if length == 0:
        raise Error("value: address cannot be empty")

    var address_end = length
    var scope: Optional[String] = None
    index = 0
    while index < length:
        if bytes_view[index] == ASCII_PERCENT:
            if index + 1 >= length:
                raise Error("value: invalid IPv6 scope identifier")
            var probe = index + 1
            while probe < length:
                if bytes_view[probe] == ASCII_PERCENT:
                    raise Error("value: invalid IPv6 scope identifier")
                probe += 1
            scope = copy_slice(text, index + 1, length)
            address_end = index
            break
        index += 1
    if address_end == 0:
        raise Error("value: address cannot be empty")

    var part_start = StaticTuple[Int, 9]()
    var part_len = StaticTuple[Int, 9]()
    var part_count = 0
    var segment_start = 0
    index = 0
    while index <= address_end:
        if index == address_end or bytes_view[index] == ASCII_COLON:
            if part_count >= 9:
                raise Error("value: at most 8 colons permitted")
            part_start[part_count] = segment_start
            part_len[part_count] = index - segment_start
            part_count += 1
            segment_start = index + 1
        index += 1
    if part_count < 3:
        raise Error("value: at least 3 parts expected")

    var values = StaticTuple[UInt32, 9]()
    var value_count = 0
    var part = 0
    while part < part_count:
        var start = part_start[part]
        var count = part_len[part]
        var is_last = part == part_count - 1
        if is_last and count > 0 and _contains_dot(bytes_view, start, start + count):
            var v4 = parse_ipv4(copy_slice(text, start, start + count))
            if value_count + 2 > 9:
                raise Error("value: at most 8 colons permitted")
            values[value_count] = UInt32(v4 >> 16)
            values[value_count + 1] = UInt32(v4 & UInt32(0xFFFF))
            value_count += 2
        elif count == 0:
            values[value_count] = EMPTY_PART
            value_count += 1
        else:
            values[value_count] = _parse_hextet(bytes_view, start, start + count)
            value_count += 1
        part += 1

    var skip_index = -1
    part = 1
    while part < value_count - 1:
        if values[part] == EMPTY_PART:
            if skip_index != -1:
                raise Error("value: at most one '::' permitted")
            skip_index = part
        part += 1

    var parts_hi: Int
    var parts_lo: Int
    var parts_skipped: Int
    if skip_index != -1:
        parts_hi = skip_index
        parts_lo = value_count - skip_index - 1
        if values[0] == EMPTY_PART:
            parts_hi -= 1
            if parts_hi != 0:
                raise Error("value: leading ':' only permitted as part of '::'")
        if values[value_count - 1] == EMPTY_PART:
            parts_lo -= 1
            if parts_lo != 0:
                raise Error("value: trailing ':' only permitted as part of '::'")
        parts_skipped = 8 - (parts_hi + parts_lo)
        if parts_skipped < 1:
            raise Error("value: expected at most 7 other parts with '::'")
    else:
        if value_count != 8:
            raise Error("value: exactly 8 parts expected without '::'")
        if values[0] == EMPTY_PART:
            raise Error("value: leading ':' only permitted as part of '::'")
        if values[value_count - 1] == EMPTY_PART:
            raise Error("value: trailing ':' only permitted as part of '::'")
        parts_hi = value_count
        parts_lo = 0
        parts_skipped = 0

    var result = UInt128(0)
    part = 0
    while part < parts_hi:
        result = (result << 16) | UInt128(values[part])
        part += 1
    result = shl128(result, 16 * parts_skipped)
    part = value_count - parts_lo
    while part < value_count:
        result = (result << 16) | UInt128(values[part])
        part += 1
    return ParsedIPv6(result, scope)


def parse_prefix_length(text: String, max_prefix: Int) raises -> Int:
    """Parse a decimal prefix-length string in 0..max_prefix."""
    var length = text.byte_length()
    if length == 0:
        raise Error("prefix: '' is not a valid netmask")
    var value = 0
    var bytes_view = text.as_bytes()
    var index = 0
    while index < length:
        var byte = bytes_view[index]
        if not _is_digit(byte):
            raise Error("prefix: '" + text + "' is not a valid netmask")
        value = value * 10 + Int(byte - UInt8(48))
        if value > max_prefix:
            raise Error("prefix: '" + text + "' is not a valid netmask")
        index += 1
    return value


def parse_ipv4_mask_prefix(text: String) raises -> Int:
    """Parse an IPv4 prefix length, dotted netmask, or dotted hostmask."""
    try:
        return parse_prefix_length(text, IPV4LENGTH)
    except:
        pass
    try:
        var mask = parse_ipv4(text)
        var prefix = v4_mask_to_prefix(mask)
        if prefix >= 0:
            return prefix
        var host_prefix = v4_mask_to_prefix(~mask)
        if host_prefix >= 0:
            return host_prefix
    except:
        pass
    raise Error("prefix: '" + text + "' is not a valid netmask")


def parse_ipv6_mask_prefix(text: String) raises -> Int:
    """Parse an IPv6 prefix length (mask strings are not accepted)."""
    return parse_prefix_length(text, IPV6LENGTH)
