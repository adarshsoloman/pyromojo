"""Native Base64 tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_base64 import (
    B64DecodeOptions,
    B64EncodeOptions,
    b64decode,
    b64encode,
    standard_b64decode,
    standard_b64encode,
    urlsafe_b64decode,
    urlsafe_b64encode,
)

from test_support import assert_hex_string, ascii_bytes, assert_ascii, assert_hex, bytes_from_hex, hex_of, sequence_bytes


def _check_b64(text: StaticString, expected: StaticString) raises:
    var data = ascii_bytes(text)
    var encoded = b64encode(Span(data))
    assert_ascii(Span(encoded), expected)
    var decoded = b64decode(Span(encoded))
    assert_hex_string(Span(decoded), hex_of(Span(data)))


def test_b64encode_vectors_and_roundtrip() raises:
    var empty = List[UInt8]()
    assert_equal(len(b64encode(Span(empty))), 0)
    _check_b64("", "")
    _check_b64("f", "Zg==")
    _check_b64("fo", "Zm8=")
    _check_b64("foo", "Zm9v")
    _check_b64("foob", "Zm9vYg==")
    _check_b64("fooba", "Zm9vYmE=")
    _check_b64("foobar", "Zm9vYmFy")

    var all_bytes = sequence_bytes(256)
    var encoded_all = b64encode(Span(all_bytes))
    var decoded_all = b64decode(Span(encoded_all))
    assert_equal(len(decoded_all), 256)
    for index in range(256):
        assert_equal(decoded_all[index], UInt8(index))


def test_b64_altchars_and_urlsafe() raises:
    var raw = bytes_from_hex("d356be6ff71d")
    var alt = b64encode(
        Span(raw), B64EncodeOptions.with_altchars(ascii_bytes("*$"))
    )
    assert_ascii(Span(alt), "01a*b$cd")
    var decoded_alt = b64decode(
        Span(ascii_bytes("01a*b$cd")),
        B64DecodeOptions.with_altchars(ascii_bytes("*$")),
    )
    assert_hex(Span(decoded_alt), "d356be6ff71d")

    var url = urlsafe_b64encode(Span(raw))
    assert_ascii(Span(url), "01a-b_cd")
    var decoded_url = urlsafe_b64decode(Span(url))
    assert_hex(Span(decoded_url), "d356be6ff71d")
    var mixed = urlsafe_b64decode(Span(ascii_bytes("++--//__")))
    assert_hex(Span(mixed), "fbefbeffffff")

    var standard = standard_b64encode(Span(ascii_bytes("www.python.org")))
    assert_ascii(Span(standard), "d3d3LnB5dGhvbi5vcmc=")
    var standard_decoded = standard_b64decode(Span(standard))
    assert_hex(Span(standard_decoded), "7777772e707974686f6e2e6f7267")


def test_b64_decode_strict_and_permissive() raises:
    var permissive = b64decode(Span(ascii_bytes("YW]3=")))
    assert_hex(Span(permissive), "616d")
    var whitespace = b64decode(Span(ascii_bytes("Y W J j")))
    assert_hex(Span(whitespace), "616263")
    var leading = b64decode(Span(ascii_bytes("=YQ==")))
    assert_hex(Span(leading), "61")
    var excess = b64decode(Span(ascii_bytes("YQ==YQ==")))
    assert_hex(Span(excess), "61")
    var full_padding = b64decode(
        Span(ascii_bytes("YWJj====")), B64DecodeOptions.with_validate(True)
    )
    assert_hex(Span(full_padding), "616263")

    var strict = B64DecodeOptions.with_validate(True)
    with assert_raises(contains="alphabet:"):
        _ = b64decode(Span(ascii_bytes("YWJj\n")), strict)
    with assert_raises(contains="padding:"):
        _ = b64decode(Span(ascii_bytes("YQ===")), strict)
    with assert_raises(contains="padding:"):
        _ = b64decode(Span(ascii_bytes("=YQ==")), strict)
    with assert_raises(contains="padding:"):
        _ = b64decode(Span(ascii_bytes("Y=Q=")), strict)
    with assert_raises(contains="padding:"):
        _ = b64decode(Span(ascii_bytes("YQ====")), strict)


def test_b64_errors_and_options() raises:
    var dec = B64DecodeOptions()
    with assert_raises(contains="padding:"):
        _ = b64decode(Span(ascii_bytes("YQ")))
    with assert_raises(contains="padding:"):
        _ = b64decode(Span(ascii_bytes("YQ=")))
    with assert_raises(contains="length:"):
        _ = b64decode(Span(ascii_bytes("YWJjZ")))
    with assert_raises(contains="padding:"):
        _ = b64decode(Span(ascii_bytes("Y=Q=")))

    with assert_raises(contains="value:"):
        _ = B64EncodeOptions.with_altchars(ascii_bytes("*"))
    with assert_raises(contains="value:"):
        _ = B64DecodeOptions.with_altchars(ascii_bytes("***"))
    assert_equal(dec.validate, False)
    assert_equal(dec.has_altchars, False)

    # Documented wrapper extension: standard/urlsafe decoders accept
    # validate=False/True; strict mode mirrors b64decode(altchars=...).
    with assert_raises(contains="alphabet:"):
        _ = standard_b64decode(Span(ascii_bytes("YWJj\n")), True)
    var standard_permissive = standard_b64decode(Span(ascii_bytes("YWJj\n")))
    assert_hex(Span(standard_permissive), "616263")
    var url_edge = urlsafe_b64decode(Span(ascii_bytes("-_8=")), True)
    assert_hex(Span(url_edge), "fbff")
    var url_standard_chars = urlsafe_b64decode(Span(ascii_bytes("+/8=")), True)
    assert_hex(Span(url_standard_chars), "fbff")
    with assert_raises(contains="alphabet:"):
        _ = urlsafe_b64decode(Span(ascii_bytes("YWJj\n")), True)
    var alt_strict = B64DecodeOptions.with_altchars(ascii_bytes("-_"))
    alt_strict.validate = True
    var via_alt = b64decode(Span(ascii_bytes("-_8=")), alt_strict)
    assert_hex(Span(via_alt), "fbff")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
