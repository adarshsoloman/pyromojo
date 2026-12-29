"""Native low-level Base64 tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_binascii import a2b_base64, b2a_base64

from test_support import (
    ascii_bytes,
    assert_ascii,
    assert_hex,
    hex_of,
    sequence_bytes,
)


def test_base64_encode_vectors() raises:
    var empty = List[UInt8]()
    assert_hex(Span(b2a_base64(Span(empty))), "0a")
    assert_equal(len(b2a_base64(Span(empty), newline=False)), 0)

    var f = ascii_bytes("f")
    var fo = ascii_bytes("fo")
    var foo = ascii_bytes("foo")
    assert_ascii(Span(b2a_base64(Span(f), newline=False)), "Zg==")
    assert_ascii(Span(b2a_base64(Span(fo), newline=False)), "Zm8=")
    assert_ascii(Span(b2a_base64(Span(foo), newline=False)), "Zm9v")
    assert_ascii(Span(b2a_base64(Span(foo))), "Zm9v\n")
    assert_hex(Span(b2a_base64(Span(foo))), "5a6d39760a")

    var all_bytes = sequence_bytes(256)
    var encoded = b2a_base64(Span(all_bytes), newline=False)
    assert_equal(len(encoded), 344)
    var decoded = a2b_base64(Span(encoded))
    assert_equal(len(decoded), 256)
    for index in range(256):
        assert_equal(decoded[index], all_bytes[index])


def test_base64_decode_valid_and_padding() raises:
    var yq = ascii_bytes("YQ==")
    assert_hex(Span(a2b_base64(Span(yq))), "61")
    assert_hex(Span(a2b_base64(Span(yq), strict_mode=True)), "61")

    var ywj = ascii_bytes("YWJj")
    assert_hex(Span(a2b_base64(Span(ywj))), "616263")
    assert_hex(Span(a2b_base64(Span(ywj), strict_mode=True)), "616263")

    var ywj_one_pad = ascii_bytes("YWJ=")
    assert_hex(Span(a2b_base64(Span(ywj_one_pad), strict_mode=True)), "6162")

    var ywj_many_pad = ascii_bytes("YWJj=====")
    assert_hex(Span(a2b_base64(Span(ywj_many_pad), strict_mode=True)), "616263")

    var noncanonical = ascii_bytes("YR==")
    assert_hex(Span(a2b_base64(Span(noncanonical), strict_mode=True)), "61")
    var noncanonical2 = ascii_bytes("YWK=")
    assert_hex(Span(a2b_base64(Span(noncanonical2), strict_mode=True)), "6162")

    var only_pad = ascii_bytes("====")
    assert_equal(len(a2b_base64(Span(only_pad))), 0)
    with assert_raises(contains="padding: leading padding"):
        _ = a2b_base64(Span(only_pad), strict_mode=True)

    var spaces = ascii_bytes("Y Q = =")
    assert_hex(Span(a2b_base64(Span(spaces))), "61")
    with assert_raises(contains="alphabet:"):
        _ = a2b_base64(Span(spaces), strict_mode=True)

    var bang = ascii_bytes("Y!Q==")
    assert_hex(Span(a2b_base64(Span(bang))), "61")
    with assert_raises(contains="alphabet:"):
        _ = a2b_base64(Span(bang), strict_mode=True)

    var excess = ascii_bytes("YQ==YQ==")
    assert_hex(Span(a2b_base64(Span(excess))), "61")
    with assert_raises(contains="padding: excess data after padding"):
        _ = a2b_base64(Span(excess), strict_mode=True)

    var triple = ascii_bytes("YQ===")
    assert_hex(Span(a2b_base64(Span(triple))), "61")
    with assert_raises(contains="padding: excess data after padding"):
        _ = a2b_base64(Span(triple), strict_mode=True)

    var discontinuous = ascii_bytes("YQ=YQ==")
    assert_hex(Span(a2b_base64(Span(discontinuous))), "610610")
    with assert_raises(contains="padding: discontinuous"):
        _ = a2b_base64(Span(discontinuous), strict_mode=True)

    var invalid_then_pad = ascii_bytes("YQ=! =")
    assert_hex(Span(a2b_base64(Span(invalid_then_pad))), "61")


def test_base64_errors_and_length_messages() raises:
    var yq_short = ascii_bytes("YQ")
    with assert_raises(contains="padding: incorrect padding"):
        _ = a2b_base64(Span(yq_short))

    var y_one = ascii_bytes("Y")
    with assert_raises(contains="number of data characters (1)"):
        _ = a2b_base64(Span(y_one))

    var five = ascii_bytes("AAAAA")
    with assert_raises(contains="number of data characters (5)"):
        _ = a2b_base64(Span(five))

    var a_pad3 = ascii_bytes("A===")
    with assert_raises(contains="number of data characters (1)"):
        _ = a2b_base64(Span(a_pad3), strict_mode=True)

    var bang_after_pad = ascii_bytes("YQ=!")
    with assert_raises(contains="padding: incorrect padding"):
        _ = a2b_base64(Span(bang_after_pad))
    with assert_raises(contains="alphabet:"):
        _ = a2b_base64(Span(bang_after_pad), strict_mode=True)

    var yw_eq_j = ascii_bytes("YW=J")
    with assert_raises(contains="padding: incorrect padding"):
        _ = a2b_base64(Span(yw_eq_j))
    with assert_raises(contains="padding: discontinuous"):
        _ = a2b_base64(Span(yw_eq_j), strict_mode=True)


def test_base64_all_byte_injection_maps() raises:
    var permissive_successes = 0
    for byte in range(256):
        var input = List[UInt8](capacity=5)
        input.append(89)  # Y
        input.append(81)  # Q
        input.append(UInt8(byte))
        input.append(61)
        input.append(61)
        try:
            var decoded = a2b_base64(Span(input))
            permissive_successes += 1
            if byte != 65 and byte != 43 and byte != 47 and byte != 61:
                if byte < 48 or byte > 122:
                    assert_hex(Span(decoded), "61")
        except error:
            _ = error
    assert_equal(permissive_successes, 256)

    var strict_successes = 0
    for byte in range(256):
        var input = List[UInt8](capacity=4)
        input.append(UInt8(byte))
        input.append(65)
        input.append(65)
        input.append(65)
        try:
            _ = a2b_base64(Span(input), strict_mode=True)
            strict_successes += 1
        except error:
            _ = error
    assert_equal(strict_successes, 64)


def test_base64_output_independence() raises:
    var data = ascii_bytes("hello world")
    var first = b2a_base64(Span(data), newline=False)
    var snapshot = hex_of(Span(first))
    first[0] = 33
    var second = b2a_base64(Span(data), newline=False)
    assert_equal(hex_of(Span(second)), snapshot)
    assert_hex(Span(data), "68656c6c6f20776f726c64")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
