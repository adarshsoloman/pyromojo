"""Native hexadecimal codec tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_binascii import a2b_hex, b2a_hex, hexlify, unhexlify

from test_support import (
    ascii_bytes,
    assert_ascii,
    assert_hex,
    assert_hex_string,
    bytes_from_hex,
    hex_of,
    sequence_bytes,
)


def test_hex_encode_vectors() raises:
    var empty = List[UInt8]()
    assert_equal(len(b2a_hex(Span(empty))), 0)
    assert_equal(len(hexlify(Span(empty))), 0)

    var abc = ascii_bytes("abc")
    assert_ascii(Span(b2a_hex(Span(abc))), "616263")
    assert_ascii(Span(hexlify(Span(abc))), "616263")

    var all_bytes = sequence_bytes(256)
    var encoded = b2a_hex(Span(all_bytes))
    assert_equal(len(encoded), 512)
    assert_ascii(Span(encoded)[:8], "00010203")
    assert_ascii(Span(encoded)[504:512], "fcfdfeff")


def test_hex_decode_vectors_and_aliases() raises:
    var empty = List[UInt8]()
    assert_equal(len(a2b_hex(Span(empty))), 0)
    assert_equal(len(unhexlify(Span(empty))), 0)

    var lower = ascii_bytes("00ffab")
    var upper = ascii_bytes("00FFAB")
    assert_hex(Span(a2b_hex(Span(lower))), "00ffab")
    assert_hex(Span(a2b_hex(Span(upper))), "00ffab")
    assert_hex(Span(unhexlify(Span(lower))), "00ffab")

    var all_bytes = sequence_bytes(256)
    var encoded = b2a_hex(Span(all_bytes))
    var decoded = a2b_hex(Span(encoded))
    assert_equal(len(decoded), 256)
    for index in range(256):
        assert_equal(decoded[index], all_bytes[index])


def test_hex_separators() raises:
    var abcdef = ascii_bytes("abcdef")
    assert_ascii(Span(b2a_hex(Span(abcdef), UInt8(58), 2)), "6162:6364:6566")
    assert_ascii(Span(b2a_hex(Span(abcdef), UInt8(58), -2)), "6162:6364:6566")
    assert_ascii(Span(b2a_hex(Span(abcdef), UInt8(58), 4)), "6162:63646566")
    assert_ascii(Span(b2a_hex(Span(abcdef), UInt8(58), -4)), "61626364:6566")
    assert_ascii(Span(b2a_hex(Span(abcdef), UInt8(58), 0)), "616263646566")
    assert_ascii(Span(b2a_hex(Span(abcdef), UInt8(58), 100)), "616263646566")
    assert_ascii(Span(b2a_hex(Span(abcdef), UInt8(58), -100)), "616263646566")
    assert_ascii(Span(b2a_hex(Span(abcdef), UInt8(58), 1)), "61:62:63:64:65:66")

    var one = ascii_bytes("a")
    assert_ascii(Span(b2a_hex(Span(one), UInt8(58), 1)), "61")
    assert_ascii(Span(b2a_hex(Span(one), UInt8(58), -1)), "61")

    var null_sep = b2a_hex(Span(abcdef), UInt8(0), 2)
    assert_hex_string(Span(null_sep), "3631363200363336340036353636")
    var high_sep = b2a_hex(Span(abcdef), UInt8(255), 3)
    assert_hex_string(Span(high_sep), "363136323633ff363436353636")

    var via_hexlify = hexlify(Span(abcdef), UInt8(95), 3)
    assert_ascii(Span(via_hexlify), "616263_646566")


def test_hex_errors_and_ordering() raises:
    var odd = ascii_bytes("f")
    with assert_raises(contains="length:"):
        _ = a2b_hex(Span(odd))
    var odd3 = ascii_bytes("000")
    with assert_raises(contains="length:"):
        _ = a2b_hex(Span(odd3))
    var odd_invalid = ascii_bytes("0g0")
    with assert_raises(contains="length:"):
        _ = a2b_hex(Span(odd_invalid))
    var odd_space = ascii_bytes(" 00")
    with assert_raises(contains="length:"):
        _ = a2b_hex(Span(odd_space))

    var bad_g = ascii_bytes("0g")
    with assert_raises(contains="alphabet:"):
        _ = a2b_hex(Span(bad_g))
    var bad_prefix = ascii_bytes("0x00")
    with assert_raises(contains="alphabet:"):
        _ = a2b_hex(Span(bad_prefix))
    var bad_nul = bytes_from_hex("0000")
    with assert_raises(contains="alphabet:"):
        _ = a2b_hex(Span(bad_nul))

    var abc = ascii_bytes("abc")
    with assert_raises(contains="overflow:"):
        _ = b2a_hex(Span(abc), UInt8(58), 2147483648)
    with assert_raises(contains="overflow:"):
        _ = b2a_hex(Span(abc), UInt8(58), -2147483649)
    with assert_raises(contains="overflow:"):
        _ = hexlify(Span(abc), UInt8(58), 2147483648)


def test_hex_output_independence() raises:
    var data = ascii_bytes("Hello")
    var first = b2a_hex(Span(data))
    var snapshot = hex_of(Span(first))
    first[0] = 90
    var second = b2a_hex(Span(data))
    assert_equal(hex_of(Span(second)), snapshot)
    assert_equal(hex_of(Span(data)), "48656c6c6f")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
