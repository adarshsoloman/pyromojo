"""Shared helpers for native mojo_hashlib tests."""

from std.collections import List
from std.testing import assert_equal

from mojo_hashlib import Hash


def hex_of(data: Span[UInt8, _]) -> String:
    var chars = List[UInt8](capacity=2 * len(data))
    for byte in data:
        var high = Int(byte >> 4)
        var low = Int(byte & 15)
        if high < 10:
            chars.append(UInt8(48 + high))
        else:
            chars.append(UInt8(87 + high))
        if low < 10:
            chars.append(UInt8(48 + low))
        else:
            chars.append(UInt8(87 + low))
    return String(from_utf8=Span(chars))


def ascii_bytes(text: StaticString) -> List[UInt8]:
    var value = String(text)
    var out = List[UInt8](capacity=value.byte_length())
    for byte in value.as_bytes():
        out.append(byte)
    return out^


def bytes_from_hex(hex_text: StaticString) raises -> List[UInt8]:
    var text = String(hex_text)
    var raw = text.as_bytes()
    if len(raw) % 2 != 0:
        raise Error("test helper: odd hex literal")
    var out = List[UInt8](capacity=len(raw) // 2)
    for index in range(0, len(raw), 2):
        var high_byte = raw[index]
        var high = Int(high_byte) - 48
        if high > 9:
            if high_byte >= 97:
                high -= 39
            else:
                high -= 7
        var low_byte = raw[index + 1]
        var low = Int(low_byte) - 48
        if low > 9:
            if low_byte >= 97:
                low -= 39
            else:
                low -= 7
        out.append(UInt8((high << 4) | low))
    return out^


def sequence_bytes(count: Int) -> List[UInt8]:
    var out = List[UInt8](capacity=count)
    for index in range(count):
        out.append(UInt8(index % 256))
    return out^


def repeated_byte(byte: UInt8, count: Int) -> List[UInt8]:
    var out = List[UInt8](capacity=count)
    for _ in range(count):
        out.append(byte)
    return out^


def large_pattern_bytes() -> List[UInt8]:
    var count = 1 << 20
    var out = List[UInt8](capacity=count)
    for index in range(count):
        out.append(UInt8((index * 31 + 7) & 255))
    return out^


def assert_hash_hex(h: Hash, expected: StaticString) raises:
    assert_equal(h.hexdigest(), String(expected))


def assert_hash_hex_string(h: Hash, expected: String) raises:
    assert_equal(h.hexdigest(), expected)


def assert_digest_hex(h: Hash, expected: StaticString) raises:
    var digest = h.digest()
    assert_equal(hex_of(Span(digest)), String(expected))


def assert_len(data: Span[UInt8, _], expected: Int):
    assert_equal(len(data), expected)
