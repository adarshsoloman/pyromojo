"""Native options struct tests."""

from std.testing import TestSuite, assert_equal, assert_raises

from mojo_base64 import (
    A85DecodeOptions,
    A85EncodeOptions,
    B32DecodeOptions,
    B64DecodeOptions,
    B64EncodeOptions,
    a85decode,
    b32decode,
    b64decode,
)

from test_support import ascii_bytes, assert_hex


def test_default_construction_and_copies() raises:
    var encode = B64EncodeOptions()
    assert_equal(encode.has_altchars, False)
    assert_equal(encode.alt0, UInt8(0))
    assert_equal(encode.alt1, UInt8(0))

    var decode = B64DecodeOptions()
    assert_equal(decode.validate, False)
    assert_equal(decode.has_altchars, False)

    var b32 = B32DecodeOptions()
    assert_equal(b32.casefold, False)
    assert_equal(b32.has_map01, False)
    assert_equal(b32.map01_length, 0)

    var a85 = A85EncodeOptions()
    assert_equal(a85.foldspaces, False)
    assert_equal(a85.wrapcol, 0)
    assert_equal(a85.pad, False)
    assert_equal(a85.adobe, False)
    assert_equal(A85EncodeOptions.with_foldspaces(True).foldspaces, True)
    assert_equal(A85EncodeOptions.with_pad(True).pad, True)
    assert_equal(A85EncodeOptions.with_adobe(True).adobe, True)

    var decode_a85 = A85DecodeOptions()
    var copy = decode_a85
    copy.foldspaces = True
    assert_equal(decode_a85.foldspaces, False)
    assert_equal(copy.foldspaces, True)


def test_validating_builders() raises:
    var alt = B64EncodeOptions.with_altchars(ascii_bytes("*$"))
    assert_equal(alt.has_altchars, True)
    assert_equal(alt.alt0, UInt8(42))
    assert_equal(alt.alt1, UInt8(36))

    with assert_raises(contains="value:"):
        _ = B64EncodeOptions.with_altchars(ascii_bytes("*"))
    with assert_raises(contains="value:"):
        _ = B64DecodeOptions.with_altchars(ascii_bytes("***"))

    var validated = B64DecodeOptions.with_validate(True)
    assert_equal(validated.validate, True)

    var mapped = B32DecodeOptions.with_map01(ascii_bytes("I"))
    assert_equal(mapped.has_map01, True)
    assert_equal(mapped.map01_length, 1)
    assert_equal(mapped.map01, UInt8(73))

    var bad_map = B32DecodeOptions.with_map01(ascii_bytes("LL"))
    assert_equal(bad_map.map01_length, 2)


def test_map01_validation_order_preserved() raises:
    var bad_map = B32DecodeOptions.with_map01(ascii_bytes("LL"))
    with assert_raises(contains="padding:"):
        _ = b32decode(Span(ascii_bytes("abc")), bad_map)
    with assert_raises(contains="value:"):
        _ = b32decode(Span(ascii_bytes("M1023456")), bad_map)


def test_a85_ignorechars_options() raises:
    var default = A85DecodeOptions()
    assert_equal(default.ignores(UInt8(32)), True)
    assert_equal(default.ignores(UInt8(12)), False)

    var custom = A85DecodeOptions.from_ignorechars(ascii_bytes(" \n"))
    assert_equal(custom.ignores(UInt8(32)), True)
    assert_equal(custom.ignores(UInt8(10)), True)
    assert_equal(custom.ignores(UInt8(9)), False)
    var decoded = a85decode(Span(ascii_bytes("r r\n")), custom)
    assert_hex(Span(decoded), "ff")

    var none = A85DecodeOptions.from_ignorechars(ascii_bytes(""))
    assert_equal(none.ignores(UInt8(32)), False)
    var adobe = A85DecodeOptions.with_adobe(True)
    assert_equal(adobe.adobe, True)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
