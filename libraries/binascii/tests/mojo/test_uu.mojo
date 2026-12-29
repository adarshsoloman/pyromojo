"""Native UU codec tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_binascii import a2b_uu, b2a_uu

from test_support import (
    ascii_bytes,
    assert_ascii,
    assert_hex,
    hex_of,
    sequence_bytes,
)


def test_uu_encode_vectors() raises:
    var empty = List[UInt8]()
    assert_ascii(Span(b2a_uu(Span(empty))), " \n")
    assert_hex(Span(b2a_uu(Span(empty))), "200a")
    assert_hex(Span(b2a_uu(Span(empty), backtick=True)), "600a")

    var abc = ascii_bytes("abc")
    assert_ascii(Span(b2a_uu(Span(abc))), "#86)C\n")
    assert_hex(Span(b2a_uu(Span(abc))), "23383629430a")

    var space = ascii_bytes(" ")
    assert_ascii(Span(b2a_uu(Span(space))), "!(   \n")
    assert_ascii(Span(b2a_uu(Span(space), backtick=True)), "!(```\n")

    var zeros = List[UInt8](capacity=3)
    zeros.append(0)
    zeros.append(0)
    zeros.append(0)
    assert_ascii(Span(b2a_uu(Span(zeros))), "#    \n")
    assert_ascii(Span(b2a_uu(Span(zeros), backtick=True)), "#````\n")


def test_uu_encode_lengths_and_roundtrip() raises:
    for length in range(0, 46):
        var data = sequence_bytes(length)
        for index in range(length):
            data[index] = UInt8((index * 13 + 7) % 256)
        var encoded = b2a_uu(Span(data))
        var decoded = a2b_uu(Span(encoded))
        assert_equal(len(decoded), length)
        assert_equal(hex_of(Span(decoded)), hex_of(Span(data)))

        var encoded_bt = b2a_uu(Span(data), backtick=True)
        var decoded_bt = a2b_uu(Span(encoded_bt))
        assert_equal(len(decoded_bt), length)
        assert_equal(hex_of(Span(decoded_bt)), hex_of(Span(data)))

    var too_long = sequence_bytes(46)
    with assert_raises(contains="length: at most 45 bytes"):
        _ = b2a_uu(Span(too_long))
    with assert_raises(contains="length: at most 45 bytes"):
        _ = b2a_uu(Span(too_long), backtick=True)


def test_uu_decode_vectors_and_quirks() raises:
    var empty = List[UInt8]()
    var empty_decoded = a2b_uu(Span(empty))
    assert_equal(len(empty_decoded), 32)
    for byte in empty_decoded:
        assert_equal(byte, 0)

    var space = ascii_bytes(" ")
    assert_equal(len(a2b_uu(Span(space))), 0)
    var backtick = ascii_bytes("`")
    assert_equal(len(a2b_uu(Span(backtick))), 0)

    var line = ascii_bytes("#86)C\n")
    assert_ascii(Span(a2b_uu(Span(line))), "abc")
    var bare = ascii_bytes("#86)C")
    assert_ascii(Span(a2b_uu(Span(bare))), "abc")
    var crlf = ascii_bytes("#86)C\r\n")
    assert_ascii(Span(a2b_uu(Span(crlf))), "abc")

    var trunc2 = ascii_bytes("#86")
    assert_hex(Span(a2b_uu(Span(trunc2))), "616000")
    var trunc1 = ascii_bytes("#8")
    assert_hex(Span(a2b_uu(Span(trunc1))), "600000")
    var trunc0 = ascii_bytes("#")
    assert_hex(Span(a2b_uu(Span(trunc0))), "000000")
    var newline_data = ascii_bytes("#86\nC")
    assert_hex(Span(a2b_uu(Span(newline_data))), "616023")
    var backtick_data = ascii_bytes("#````")
    assert_hex(Span(a2b_uu(Span(backtick_data))), "000000")


def test_uu_first_byte_length_formula_and_data_map() raises:
    for byte in range(256):
        var one = List[UInt8](capacity=1)
        one.append(UInt8(byte))
        var decoded = a2b_uu(Span(one))
        assert_equal(len(decoded), (byte + 224) & 63)
        for out_byte in decoded:
            assert_equal(out_byte, 0)

    var accepted = 0
    var rejected = 0
    for byte in range(256):
        var line = List[UInt8](capacity=5)
        line.append(33)  # '!', bin_len 1
        line.append(UInt8(byte))
        line.append(UInt8(byte))
        line.append(32)
        line.append(32)
        try:
            _ = a2b_uu(Span(line))
            accepted += 1
        except error:
            rejected += 1
            if not "alphabet:" in String(error):
                raise Error("unexpected uu error category")
    assert_equal(accepted, 67)
    assert_equal(rejected, 189)

    var trailing_allowed = 0
    for byte in range(256):
        var line = List[UInt8](capacity=6)
        for c in ascii_bytes("#86)C"):
            line.append(c)
        line.append(UInt8(byte))
        try:
            assert_ascii(Span(a2b_uu(Span(line))), "abc")
            trailing_allowed += 1
        except error:
            if not "length: trailing garbage" in String(error):
                raise Error("unexpected uu trailing error category")
    assert_equal(trailing_allowed, 4)


def test_uu_errors_and_output_independence() raises:
    var illegal = ascii_bytes("#\t")
    with assert_raises(contains="alphabet: illegal char"):
        _ = a2b_uu(Span(illegal))
    var trailing = ascii_bytes("#86)C\t")
    with assert_raises(contains="length: trailing garbage"):
        _ = a2b_uu(Span(trailing))
    var extra = ascii_bytes("#86)Cextra")
    with assert_raises(contains="length: trailing garbage"):
        _ = a2b_uu(Span(extra))

    var data = ascii_bytes("abc")
    var first = b2a_uu(Span(data))
    var snapshot = hex_of(Span(first))
    first[0] = 33
    var second = b2a_uu(Span(data))
    assert_equal(hex_of(Span(second)), snapshot)
    assert_ascii(Span(data), "abc")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
