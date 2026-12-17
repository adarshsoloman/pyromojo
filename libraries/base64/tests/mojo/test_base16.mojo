"""Native Base16 tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_base64 import b16decode, b16encode

from test_support import (
    ascii_bytes,
    assert_ascii,
    assert_hex,
    bytes_from_hex,
    hex_of,
    sequence_bytes,
    assert_hex_string,
)


def test_b16encode_vectors() raises:
    var empty = List[UInt8]()
    assert_equal(len(b16encode(Span(empty))), 0)

    var foo = ascii_bytes("foo")
    var encoded = b16encode(Span(foo))
    assert_ascii(Span(encoded), "666F6F")

    var raw = bytes_from_hex("0102abcdef")
    var upper_raw = bytes_from_hex("0102ABCDEF")
    assert_hex(Span(upper_raw), "0102abcdef")
    var result = b16encode(Span(raw))
    assert_ascii(Span(result), "0102ABCDEF")

    var all_bytes = sequence_bytes(256)
    var all_encoded = b16encode(Span(all_bytes))
    assert_equal(len(all_encoded), 512)
    assert_ascii(Span(all_encoded)[:8], "00010203")
    var decoded = b16decode(Span(all_encoded))
    assert_hex_string(Span(decoded), hex_of(Span(all_bytes)))


def test_b16decode_casefold_and_empty() raises:
    var empty = List[UInt8]()
    assert_equal(len(b16decode(Span(empty))), 0)
    var raw = bytes_from_hex("0102abcdef")
    var upper = b16encode(Span(raw))
    assert_ascii(Span(upper), "0102ABCDEF")

    var lower_text = ascii_bytes("0102abcdef")
    with assert_raises(contains="alphabet:"):
        _ = b16decode(Span(lower_text))
    var folded = b16decode(Span(lower_text), True)
    assert_hex(Span(folded), "0102abcdef")

    var uppercase = ascii_bytes("0102ABCDEF")
    var decoded = b16decode(Span(uppercase), True)
    assert_hex(Span(decoded), "0102abcdef")


def test_b16decode_errors_and_ordering() raises:
    var odd = ascii_bytes("010")
    with assert_raises(contains="length:"):
        _ = b16decode(Span(odd))

    var invalid = ascii_bytes("01G")
    with assert_raises(contains="alphabet:"):
        _ = b16decode(Span(invalid))

    # With casefold, lowercase letters become valid hex before odd-length check.
    var lower_odd = ascii_bytes("abc")
    with assert_raises(contains="length:"):
        _ = b16decode(Span(lower_odd), True)

    var empty = List[UInt8]()
    assert_equal(len(b16decode(Span(empty), True)), 0)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
