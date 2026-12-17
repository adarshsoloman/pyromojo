"""Native Base85 and Ascii85 tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_base64 import (
    A85DecodeOptions,
    A85EncodeOptions,
    a85decode,
    a85encode,
    b85decode,
    b85encode,
)

from test_support import (
    ascii_bytes,
    assert_ascii,
    assert_hex,
    bytes_from_hex,
    sequence_bytes,
)


def test_b85_vectors_and_roundtrip() raises:
    var empty = List[UInt8]()
    assert_equal(len(b85encode(Span(empty))), 0)
    var www = ascii_bytes("www.python.org")
    assert_ascii(Span(b85encode(Span(www))), "cXxL#aCvlSZ*DGca%T")
    var decoded = b85decode(Span(ascii_bytes("cXxL#aCvlSZ*DGca%T")))
    assert_hex(Span(decoded), "7777772e707974686f6e2e6f7267")

    var valid_short = b85decode(Span(ascii_bytes("bad!")))
    assert_hex(Span(valid_short), "7474e8")
    var curly = b85decode(Span(ascii_bytes("{{")))
    assert_hex(Span(curly), "ff")

    for length in range(0, 9):
        var data = sequence_bytes(length)
        var encoded = b85encode(Span(data))
        var roundtrip = b85decode(Span(encoded))
        assert_equal(hex_of_equal(Span(data), Span(roundtrip)), True)
        var padded = b85encode(Span(data), True)
        var padded_roundtrip = b85decode(Span(padded))
        if length > 0:
            assert_equal(len(padded_roundtrip) >= 4, True)

    var padded_x = b85encode(Span(ascii_bytes("x")), True)
    assert_ascii(Span(padded_x), "cmMzZ")
    var decoded_padded = b85decode(Span(ascii_bytes("cmMzZ")))
    assert_hex(Span(decoded_padded), "78000000")


def hex_of_equal(left: Span[UInt8, _], right: Span[UInt8, _]) -> Bool:
    if len(left) != len(right):
        return False
    for index in range(len(left)):
        if left[index] != right[index]:
            return False
    return True


def test_b85_errors() raises:
    var bad_char = ascii_bytes("0000")
    bad_char.append(0)
    with assert_raises(contains="alphabet:"):
        _ = b85decode(Span(bad_char))
    with assert_raises(contains="overflow:"):
        _ = b85decode(Span(ascii_bytes("|NsC1")))
    with assert_raises(contains="overflow:"):
        _ = b85decode(Span(ascii_bytes("|")))


def test_a85_vectors_and_options() raises:
    var empty = List[UInt8]()
    assert_equal(len(a85encode(Span(empty))), 0)
    var www = ascii_bytes("www.python.org")
    var expected_www = bytes_from_hex("47425c3660452d5a503d44662e314745623e")
    assert_hex(Span(a85encode(Span(www))), "47425c3660452d5a503d44662e314745623e")
    var decoded = a85decode(Span(expected_www))
    assert_hex(Span(decoded), "7777772e707974686f6e2e6f7267")

    var zero = ascii_bytes("\x00")
    assert_ascii(Span(a85encode(Span(zero))), "!!")
    assert_ascii(Span(a85encode(Span(zero), A85EncodeOptions.with_pad(True))), "z")

    var spaces4 = ascii_bytes("    ")
    var fold = A85EncodeOptions()
    fold.foldspaces = True
    assert_ascii(Span(a85encode(Span(spaces4), fold)), "y")
    var spaces7 = ascii_bytes("       ")
    assert_ascii(Span(a85encode(Span(spaces7), fold)), "y+<Vd")
    var decoded_fold = a85decode(
        Span(ascii_bytes("y+<Vd")), A85DecodeOptions.with_foldspaces(True)
    )
    assert_ascii(Span(decoded_fold), "       ")

    var adobe = A85EncodeOptions.with_adobe(True)
    assert_hex(
        Span(a85encode(Span(www), adobe)),
        "3c7e47425c3660452d5a503d44662e314745623e7e3e",
    )
    var decoded_adobe = a85decode(
        Span(ascii_bytes("<~!!!!~>")), A85DecodeOptions.with_adobe(True)
    )
    assert_hex(Span(decoded_adobe), "000000")

    var wrap = A85EncodeOptions()
    wrap.wrapcol = 7
    assert_hex(
        Span(a85encode(Span(www), wrap)),
        "47425c3660452d0a5a503d44662e310a4745623e",
    )
    wrap.adobe = True
    assert_hex(
        Span(a85encode(Span(www), wrap)),
        "3c7e47425c36600a452d5a503d44660a2e314745623e0a7e3e",
    )

    var wrap_neg = A85EncodeOptions()
    wrap_neg.wrapcol = -1
    var wrap_one = A85EncodeOptions()
    wrap_one.wrapcol = 1
    var abc = ascii_bytes("abc")
    var neg_encoded = a85encode(Span(abc), wrap_neg)
    var one_encoded = a85encode(Span(abc), wrap_one)
    assert_equal(hex_of_equal(Span(neg_encoded), Span(one_encoded)), True)
    assert_ascii(Span(neg_encoded), "@\n:\nE\n^")


def test_a85_decode_special_cases_and_errors() raises:
    var z_short = a85decode(Span(ascii_bytes("z")))
    assert_hex(Span(z_short), "00000000")
    var z_long = a85decode(Span(ascii_bytes("z!!!!")))
    assert_hex(Span(z_long), "00000000000000")

    var options = A85DecodeOptions()
    assert_equal(options.ignores(UInt8(32)), True)  # space
    assert_equal(options.ignores(UInt8(9)), True)  # tab
    assert_equal(options.ignores(UInt8(10)), True)  # newline
    assert_equal(options.ignores(UInt8(13)), True)  # carriage return
    assert_equal(options.ignores(UInt8(11)), True)  # vertical tab
    assert_equal(options.ignores(UInt8(12)), False)  # form feed not default

    var ignored = a85decode(Span(ascii_bytes("r r")))
    assert_hex(Span(ignored), "ff")
    var empty_ignore = A85DecodeOptions.from_ignorechars(ascii_bytes(""))
    with assert_raises(contains="alphabet:"):
        _ = a85decode(Span(ascii_bytes("r r")), empty_ignore)

    with assert_raises(contains="alphabet:"):
        _ = a85decode(Span(ascii_bytes("abcx")))
    with assert_raises(contains="alphabet:"):
        _ = a85decode(Span(ascii_bytes("a z bc")))
    var fold = A85DecodeOptions.with_foldspaces(True)
    with assert_raises(contains="alphabet:"):
        _ = a85decode(Span(ascii_bytes("aaaay")), fold)
    with assert_raises(contains="overflow:"):
        _ = a85decode(Span(ascii_bytes("s")))
    var adobe = A85DecodeOptions.with_adobe(True)
    with assert_raises(contains="padding:"):
        _ = a85decode(Span(ascii_bytes("rr")), adobe)
    var empty_markers = a85decode(Span(ascii_bytes("<~~>")), adobe)
    assert_equal(len(empty_markers), 0)
    var overlapping_markers = a85decode(Span(ascii_bytes("<~>")), adobe)
    assert_equal(len(overlapping_markers), 0)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
