"""Native Base32 and Base32hex tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_base64 import (
    B32DecodeOptions,
    b32decode,
    b32encode,
    b32hexdecode,
    b32hexencode,
)

from test_support import assert_hex_string, ascii_bytes, assert_ascii, assert_hex, hex_of, sequence_bytes


def _check_b32(text: StaticString, expected: StaticString) raises:
    var data = ascii_bytes(text)
    var encoded = b32encode(Span(data))
    assert_ascii(Span(encoded), expected)
    var decoded = b32decode(Span(encoded))
    assert_hex_string(Span(decoded), hex_of(Span(data)))


def _check_b32hex(text: StaticString, expected: StaticString) raises:
    var data = ascii_bytes(text)
    var encoded = b32hexencode(Span(data))
    assert_ascii(Span(encoded), expected)
    var decoded = b32hexdecode(Span(encoded))
    assert_hex_string(Span(decoded), hex_of(Span(data)))


def test_b32encode_vectors() raises:
    var empty = List[UInt8]()
    assert_equal(len(b32encode(Span(empty))), 0)
    _check_b32("", "")
    _check_b32("f", "MY======")
    _check_b32("fo", "MZXQ====")
    _check_b32("foo", "MZXW6===")
    _check_b32("foob", "MZXW6YQ=")
    _check_b32("fooba", "MZXW6YTB")
    _check_b32("foobar", "MZXW6YTBOI======")


def test_b32_roundtrip_all_lengths() raises:
    var all_bytes = sequence_bytes(256)
    var encoded_all = b32encode(Span(all_bytes))
    var decoded_all = b32decode(Span(encoded_all))
    assert_equal(len(decoded_all), 256)
    for index in range(256):
        assert_equal(decoded_all[index], UInt8(index))


def test_b32_casefold_and_map01() raises:
    var lower = ascii_bytes("me======")
    with assert_raises(contains="alphabet:"):
        _ = b32decode(Span(lower))
    var folded = b32decode(Span(lower), B32DecodeOptions.with_casefold(True))
    assert_hex(Span(folded), "61")

    var mapped = ascii_bytes("M1023456")
    with assert_raises(contains="alphabet:"):
        _ = b32decode(Span(mapped))
    var with_l = b32decode(
        Span(mapped), B32DecodeOptions.with_map01(ascii_bytes("L"))
    )
    assert_hex(Span(with_l), "62ddadf3be")
    var with_i = b32decode(
        Span(mapped), B32DecodeOptions.with_map01(ascii_bytes("I"))
    )
    assert_hex(Span(with_i), "621dadf3be")

    var options = B32DecodeOptions.with_map01(ascii_bytes("I"))
    options.casefold = True
    var folded_mapped = b32decode(Span(ascii_bytes("m1023456")), options)
    assert_hex(Span(folded_mapped), "621dadf3be")

    # map01 translation happens before trailing '=' stripping, matching
    # CPython's translate-then-rstrip order (regression for Stage 3).
    var eq_map = B32DecodeOptions.with_map01(ascii_bytes("="))
    var eq_trailing = b32decode(Span(ascii_bytes("ME=====1")), eq_map)
    assert_hex(Span(eq_trailing), "61")
    var eq_folded = B32DecodeOptions.with_map01(ascii_bytes("="))
    eq_folded.casefold = True
    var eq_folded_trailing = b32decode(
        Span(ascii_bytes("abcdefg1")), eq_folded
    )
    assert_hex(Span(eq_folded_trailing), "00443214")
    with assert_raises(contains="padding:"):
        _ = b32decode(Span(ascii_bytes("11111111")), eq_map)


def _expect_b32_padding(text: StaticString) raises:
    with assert_raises(contains="padding:"):
        _ = b32decode(Span(ascii_bytes(text)))


def test_b32_padding_validation_and_ordering() raises:
    _expect_b32_padding("ME")
    _expect_b32_padding("MFRGG")
    _expect_b32_padding("ME=======")
    _expect_b32_padding("========")
    _expect_b32_padding("abc")

    # Input length is checked before map01 length.
    var bad_map01 = B32DecodeOptions.with_map01(ascii_bytes("LL"))
    with assert_raises(contains="padding:"):
        _ = b32decode(Span(ascii_bytes("abc")), bad_map01)
    with assert_raises(contains="value:"):
        _ = b32decode(Span(ascii_bytes("M1023456")), bad_map01)


def test_b32hex_vectors_and_casefold() raises:
    _check_b32hex("", "")
    _check_b32hex("f", "CO======")
    _check_b32hex("fo", "CPNG====")
    _check_b32hex("foo", "CPNMU===")
    _check_b32hex("foob", "CPNMUOG=")
    _check_b32hex("fooba", "CPNMUOJ1")
    _check_b32hex("foobar", "CPNMUOJ1E8======")

    var lower = ascii_bytes("c5h66p35")
    with assert_raises(contains="alphabet:"):
        _ = b32hexdecode(Span(lower))
    var folded = b32hexdecode(Span(lower), True)
    assert_hex(Span(folded), "6162636465")
    with assert_raises(contains="padding:"):
        _ = b32hexdecode(Span(ascii_bytes("abc")))


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
