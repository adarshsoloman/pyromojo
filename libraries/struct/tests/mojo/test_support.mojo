"""Shared deterministic helpers for native struct tests."""

from std.collections import List
from std.testing import assert_equal


def hex_of(data: Span[UInt8, _]) raises -> String:
    var digits = List[UInt8](capacity=16)
    for index in range(16):
        if index < 10:
            digits.append(UInt8(48 + index))
        else:
            digits.append(UInt8(87 + index))
    var chars = List[UInt8](capacity=2 * len(data))
    for byte in data:
        chars.append(digits[Int(byte) >> 4])
        chars.append(digits[Int(byte) & 15])
    return String(from_utf8=Span(chars))


def bytes_from_hex(hex: StaticString) raises -> List[UInt8]:
    var text = String(hex)
    var raw = text.as_bytes()
    if len(raw) % 2 != 0:
        raise Error("hex literal must have an even number of digits")
    var out = List[UInt8](capacity=len(raw) // 2)
    for index in range(0, len(raw), 2):
        var hi = Int(raw[index]) - 48
        if hi > 9:
            hi = hi - 39
        var lo = Int(raw[index + 1]) - 48
        if lo > 9:
            lo = lo - 39
        out.append(UInt8((hi << 4) | lo))
    return out^


def assert_hex(data: Span[UInt8, _], expected: StaticString) raises:
    assert_equal(hex_of(data), String(expected))
