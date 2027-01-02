"""Probe packed big-endian conversion and minimal dotted-quad/hex parsing feasibility."""

from std.collections import List
from std.utils import StaticTuple


comptime HEX_LOWER: StaticTuple[UInt8, 16] = StaticTuple[UInt8, 16](
    48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 97, 98, 99, 100, 101, 102
)

comptime DOT: UInt8 = 46
comptime ASCII_ZERO: UInt8 = 48
comptime ASCII_NINE: UInt8 = 57
comptime ASCII_A: UInt8 = 97
comptime ASCII_F: UInt8 = 102
comptime ASCII_UPPER_A: UInt8 = 65
comptime ASCII_UPPER_F: UInt8 = 70


def pack_u32_be(value: UInt32) -> List[UInt8]:
    var out = List[UInt8](capacity=4)
    out.append(UInt8(value >> 24))
    out.append(UInt8(value >> 16))
    out.append(UInt8(value >> 8))
    out.append(UInt8(value))
    return out^


def unpack_u32_be(data: Span[UInt8, _]) -> UInt32:
    return (
        (UInt32(data[0]) << 24)
        | (UInt32(data[1]) << 16)
        | (UInt32(data[2]) << 8)
        | UInt32(data[3])
    )


def pack_u128_be(value: UInt128) -> List[UInt8]:
    var out = List[UInt8](capacity=16)
    for i in range(16):
        var shift = UInt128(120 - 8 * i)
        out.append(UInt8((value >> shift) & 0xFF))
    return out^


def unpack_u128_be(data: Span[UInt8, _]) -> UInt128:
    var value = UInt128(0)
    for i in range(16):
        value = (value << 8) | UInt128(data[i])
    return value


def parse_dotted_quad(text: String) raises -> UInt32:
    """Feasibility probe: strict 4-component decimal parser (no leading-zero rule yet)."""
    var value = UInt32(0)
    var octet = 0
    var digits = 0
    var components = 0
    var index = 0
    var length = text.byte_length()
    var bytes_view = text.as_bytes()
    while index < length:
        var byte = bytes_view[index]
        if byte == DOT:
            if digits == 0 or octet > 255:
                raise Error("value: invalid IPv4 address")
            value = (value << 8) | UInt32(octet)
            components += 1
            octet = 0
            digits = 0
        elif byte >= ASCII_ZERO and byte <= ASCII_NINE:
            octet = octet * 10 + Int(byte - ASCII_ZERO)
            digits += 1
            if digits > 3 or octet > 255:
                raise Error("value: invalid IPv4 address")
        else:
            raise Error("value: invalid IPv4 address")
        index += 1
    if digits == 0 or components != 3 or octet > 255:
        raise Error("value: invalid IPv4 address")
    value = (value << 8) | UInt32(octet)
    return value


def format_ipv4(value: UInt32) raises -> String:
    var out = List[UInt8](capacity=15)
    for i in range(4):
        var shift = UInt32(24 - 8 * i)
        var octet = Int((value >> shift) & 0xFF)
        if octet >= 100:
            out.append(UInt8(Int(ASCII_ZERO) + octet // 100))
        if octet >= 10:
            out.append(UInt8(Int(ASCII_ZERO) + (octet // 10) % 10))
        out.append(UInt8(Int(ASCII_ZERO) + octet % 10))
        if i != 3:
            out.append(DOT)
    return String(from_utf8=Span(out))


def format_hex16(group: UInt16) raises -> String:
    var out = List[UInt8](capacity=4)
    var started = False
    for i in range(4):
        var shift = UInt16(12 - 4 * i)
        var nibble = Int((group >> shift) & 0xF)
        if nibble != 0 or started or i == 3:
            out.append(HEX_LOWER[nibble])
            started = True
    return String(from_utf8=Span(out))


def parse_hex_group(text: String) raises -> UInt16:
    var length = text.byte_length()
    if length == 0 or length > 4:
        raise Error("value: invalid hex group")
    var value = UInt16(0)
    var bytes_view = text.as_bytes()
    for i in range(length):
        var byte = bytes_view[i]
        if byte >= ASCII_ZERO and byte <= ASCII_NINE:
            value = (value << 4) | UInt16(byte - ASCII_ZERO)
        elif byte >= ASCII_A and byte <= ASCII_F:
            value = (value << 4) | UInt16(Int(byte - ASCII_A) + 10)
        elif byte >= ASCII_UPPER_A and byte <= ASCII_UPPER_F:
            value = (value << 4) | UInt16(Int(byte - ASCII_UPPER_A) + 10)
        else:
            raise Error("value: invalid hex group")
    return value


def main() raises:
    var address = UInt32(0xC0A8010A)
    var packed = pack_u32_be(address)
    var first = packed[0]
    var second = packed[1]
    var third = packed[2]
    var fourth = packed[3]
    var roundtrip = unpack_u32_be(Span(packed))
    print(
        "pack_u32:",
        first,
        second,
        third,
        fourth,
        "roundtrip:",
        roundtrip == address,
    )

    var wide = UInt128(0x20010DB8_00000000_00000000_00000001)
    var packed_wide = pack_u128_be(wide)
    var wide_first = packed_wide[0]
    var wide_last = packed_wide[15]
    var wide_roundtrip = unpack_u128_be(Span(packed_wide))
    print(
        "pack_u128_first:",
        wide_first,
        wide_last,
        "roundtrip:",
        wide_roundtrip == wide,
    )

    var parsed = parse_dotted_quad("192.168.1.10")
    print(
        "parse_v4:",
        parsed,
        "format:",
        format_ipv4(parsed),
        "roundtrip:",
        format_ipv4(parsed) == String("192.168.1.10"),
    )
    print(
        "parse_255:",
        parse_dotted_quad("255.255.255.255"),
        "format_zero:",
        format_ipv4(0),
    )

    var rejected = 0
    try:
        var ignored = parse_dotted_quad("192.168.1")
        print("bad_unexpected:", ignored)
    except e:
        rejected += 1
    try:
        var ignored2 = parse_dotted_quad("256.0.0.1")
        print("bad2_unexpected:", ignored2)
    except e:
        rejected += 1
    print("rejected:", rejected)

    print(
        "hex_format:",
        format_hex16(0),
        format_hex16(1),
        format_hex16(0x20),
        format_hex16(0xFFFF),
    )
    print("hex_parse:", parse_hex_group("db8"), parse_hex_group("FFFF"))

    # Nibble and group masks for classification/prefix logic.
    var prefix_mask = (~UInt128(0)) << UInt128(64)
    print("prefix_mask_high64:", prefix_mask >> UInt128(64))
    var grouped = UInt128(0x20010DB8000000000000000000000001)
    print(
        "groups:",
        UInt16(grouped >> UInt128(112)),
        UInt16(grouped >> UInt128(96)),
        UInt16(grouped >> UInt128(0)),
    )
    print("decimal_group:", String(UInt16(0x0DB8)))
