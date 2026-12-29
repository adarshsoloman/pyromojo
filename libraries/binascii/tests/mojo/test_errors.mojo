"""Native error-category, API export, and constant tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_binascii import (
    MAX_OUTPUT_BYTES,
    MAX_UU_BYTES,
    a2b_base64,
    a2b_hex,
    a2b_qp,
    a2b_uu,
    b2a_base64,
    b2a_hex,
    b2a_qp,
    b2a_uu,
    crc32,
    crc_hqx,
    hexlify,
    unhexlify,
)

from test_support import ascii_bytes, sequence_bytes


def test_public_exports_and_constants() raises:
    assert_equal(MAX_OUTPUT_BYTES, 1073741824)
    assert_equal(MAX_UU_BYTES, 45)

    var empty = List[UInt8]()
    assert_equal(len(a2b_hex(Span(empty))), 0)
    assert_equal(len(unhexlify(Span(empty))), 0)
    assert_equal(len(b2a_hex(Span(empty))), 0)
    assert_equal(len(hexlify(Span(empty))), 0)
    assert_equal(len(b2a_base64(Span(empty), newline=False)), 0)
    assert_equal(len(a2b_base64(Span(empty))), 0)
    assert_equal(len(b2a_uu(Span(empty), backtick=False)), 2)
    assert_equal(len(a2b_uu(Span(empty))), 32)
    assert_equal(len(b2a_qp(Span(empty))), 0)
    assert_equal(len(a2b_qp(Span(empty))), 0)
    assert_equal(crc32(Span(empty)), 0)
    assert_equal(Int(crc_hqx(Span(empty), 0)), 0)


def test_hex_error_categories() raises:
    var odd = ascii_bytes("f")
    with assert_raises(contains="length: odd-length string"):
        _ = a2b_hex(Span(odd))
    var bad = ascii_bytes("0g")
    with assert_raises(contains="alphabet: non-hexadecimal digit found"):
        _ = a2b_hex(Span(bad))
    var sample = ascii_bytes("ab")
    with assert_raises(contains="overflow: bytes_per_sep out of C int range"):
        _ = b2a_hex(Span(sample), UInt8(58), 2147483648)
    with assert_raises(contains="overflow: bytes_per_sep out of C int range"):
        _ = b2a_hex(Span(sample), UInt8(58), -2147483649)


def test_base64_error_categories() raises:
    var leading = ascii_bytes("=YQ==")
    with assert_raises(contains="padding: leading padding not allowed"):
        _ = a2b_base64(Span(leading), strict_mode=True)

    var onset = ascii_bytes("YQ=YQ==")
    with assert_raises(contains="padding: discontinuous padding not allowed"):
        _ = a2b_base64(Span(onset), strict_mode=True)

    var excess = ascii_bytes("YQ==YQ==")
    with assert_raises(contains="padding: excess data after padding"):
        _ = a2b_base64(Span(excess), strict_mode=True)

    var incorrect = ascii_bytes("YQ")
    with assert_raises(contains="padding: incorrect padding"):
        _ = a2b_base64(Span(incorrect))

    var bad_char = ascii_bytes("Y!Q")
    with assert_raises(contains="alphabet: only base64 data is allowed"):
        _ = a2b_base64(Span(bad_char), strict_mode=True)

    var bad_length = ascii_bytes("AAAAA")
    with assert_raises(
        contains=(
            "length: invalid base64-encoded string: number of data "
            "characters (5) cannot be 1 more than a multiple of 4"
        )
    ):
        _ = a2b_base64(Span(bad_length))


def test_uu_error_categories() raises:
    var illegal = ascii_bytes("#\t")
    with assert_raises(contains="alphabet: illegal char"):
        _ = a2b_uu(Span(illegal))

    var trailing = ascii_bytes("#86)C\t")
    with assert_raises(contains="length: trailing garbage"):
        _ = a2b_uu(Span(trailing))

    var long_input = sequence_bytes(46)
    with assert_raises(contains="length: at most 45 bytes at once"):
        _ = b2a_uu(Span(long_input))


def test_qp_is_lenient_and_checksums_are_total() raises:
    var malformed = ascii_bytes("=ZZ=4=G=\rX\n=")
    var decoded = a2b_qp(Span(malformed))
    var decoded_again = a2b_qp(Span(malformed))
    assert_equal(len(decoded), len(decoded_again))
    for index in range(len(decoded)):
        assert_equal(decoded[index], decoded_again[index])

    var encoded = b2a_qp(Span(ascii_bytes(" =_.")), header=True)
    assert_equal(len(encoded), len(b2a_qp(Span(ascii_bytes(" =_.")), header=True)))

    var data = sequence_bytes(128)
    assert_equal(crc32(Span(data)), crc32(Span(data)))
    assert_equal(Int(crc_hqx(Span(data), 0)), Int(crc_hqx(Span(data), 0)))


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
