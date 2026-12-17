"""Shared deterministic helpers for native base64 tests."""

from std.collections import List
from std.testing import assert_equal


def hex_of(data: Span[UInt8, _]) raises -> String:
    var chars = List[UInt8](capacity=2 * len(data))
    for byte in data:
        var high = Int(byte >> 4)
        var low = Int(byte & 15)
        var high_char: UInt8
        var low_char: UInt8
        if high < 10:
            high_char = UInt8(48 + high)
        else:
            high_char = UInt8(87 + high)
        if low < 10:
            low_char = UInt8(48 + low)
        else:
            low_char = UInt8(87 + low)
        chars.append(high_char)
        chars.append(low_char)
    return String(from_utf8=Span(chars))


def bytes_from_hex(hex_text: StaticString) raises -> List[UInt8]:
    var text = String(hex_text)
    var raw = text.as_bytes()
    if len(raw) % 2 != 0:
        raise Error("hex literal must have an even number of digits")
    var out = List[UInt8](capacity=len(raw) // 2)
    for index in range(0, len(raw), 2):
        var high_byte = raw[index]
        var high = Int(high_byte) - 48
        if high > 9:
            if high_byte >= 97:
                high = high - 39
            else:
                high = high - 7
        var low_byte = raw[index + 1]
        var low = Int(low_byte) - 48
        if low > 9:
            if low_byte >= 97:
                low = low - 39
            else:
                low = low - 7
        out.append(UInt8((high << 4) | low))
    return out^


def ascii_bytes(text: StaticString) -> List[UInt8]:
    var value = String(text)
    var out = List[UInt8](capacity=value.byte_length())
    for byte in value.as_bytes():
        out.append(byte)
    return out^


def sequence_bytes(count: Int) -> List[UInt8]:
    var out = List[UInt8](capacity=count)
    for index in range(count):
        out.append(UInt8(index % 256))
    return out^


def assert_hex(data: Span[UInt8, _], expected: StaticString) raises:
    assert_equal(hex_of(data), String(expected))


def assert_hex_string(data: Span[UInt8, _], expected: String) raises:
    assert_equal(hex_of(data), expected)


def assert_ascii(data: Span[UInt8, _], expected: StaticString) raises:
    var expected_bytes = ascii_bytes(expected)
    assert_equal(hex_of(data), hex_of(Span(expected_bytes)))
