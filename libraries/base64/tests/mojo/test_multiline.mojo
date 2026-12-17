"""Native multiline encodebytes/decodebytes tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_base64 import (
    MAXBINSIZE,
    MAXLINESIZE,
    decodebytes,
    encodebytes,
)

from test_support import ascii_bytes, assert_ascii, assert_hex, sequence_bytes


def test_multiline_constants_and_small_vectors() raises:
    assert_equal(MAXLINESIZE, 76)
    assert_equal(MAXBINSIZE, 57)

    var empty = List[UInt8]()
    assert_equal(len(encodebytes(Span(empty))), 0)
    assert_equal(len(decodebytes(Span(empty))), 0)

    var www = ascii_bytes("www.python.org")
    assert_ascii(Span(encodebytes(Span(www))), "d3d3LnB5dGhvbi5vcmc=\n")
    var decoded = decodebytes(Span(ascii_bytes("d3d3LnB5dGhvbi5vcmc=\n")))
    assert_hex(Span(decoded), "7777772e707974686f6e2e6f7267")

    var a = ascii_bytes("a")
    assert_ascii(Span(encodebytes(Span(a))), "YQ==\n")

    var lines = decodebytes(Span(ascii_bytes("YQ==\nYWI=\n")))
    assert_hex(Span(lines), "61")
    var more_lines = decodebytes(Span(ascii_bytes("YWJj\nYWJj\n")))
    assert_hex(Span(more_lines), "616263616263")


def test_multiline_lengths_and_boundaries() raises:
    for length in range(0, 130):
        var data = sequence_bytes(length)
        var encoded = encodebytes(Span(data))
        var decoded = decodebytes(Span(encoded))
        assert_equal(len(decoded), length)
        for index in range(length):
            assert_equal(decoded[index], data[index])

    var boundary_57 = sequence_bytes(57)
    var encoded_57 = encodebytes(Span(boundary_57))
    assert_equal(len(encoded_57), 77)
    assert_equal(encoded_57[len(encoded_57) - 1], 10)

    var boundary_58 = sequence_bytes(58)
    var encoded_58 = encodebytes(Span(boundary_58))
    assert_equal(len(encoded_58), 82)
    assert_equal(encoded_58[len(encoded_58) - 1], 10)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
