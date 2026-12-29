"""Native quoted-printable codec tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal

from mojo_binascii import a2b_qp, b2a_qp

from test_support import (
    ascii_bytes,
    assert_ascii,
    hex_of,
)


def _append_text(mut out: List[UInt8], text: StaticString):
    var value = String(text)
    for byte in value.as_bytes():
        out.append(byte)


def _append_repeated(mut out: List[UInt8], byte: UInt8, count: Int):
    for _ in range(count):
        out.append(byte)


def test_qp_encode_vectors() raises:
    var empty = List[UInt8]()
    assert_equal(len(b2a_qp(Span(empty))), 0)

    var abc = ascii_bytes("abc")
    assert_ascii(Span(b2a_qp(Span(abc))), "abc")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("abc def")))), "abc def")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("abc def")), header=True)), "abc_def")
    assert_ascii(
        Span(b2a_qp(Span(ascii_bytes("abc def")), quotetabs=True)),
        "abc=20def",
    )
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("abc ")))), "abc=20")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("abc  ")))), "abc =20")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("abc\t")))), "abc=09")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("a=b")))), "a=3Db")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("a_b")))), "a_b")
    assert_ascii(
        Span(b2a_qp(Span(ascii_bytes("a_b")), header=True)), "a=5Fb"
    )
    var high_bytes = List[UInt8](capacity=2)
    high_bytes.append(128)
    high_bytes.append(255)
    assert_ascii(Span(b2a_qp(Span(high_bytes))), "=80=FF")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("abc \n")))), "abc=20\n")
    assert_ascii(
        Span(b2a_qp(Span(ascii_bytes("abc \n")), header=True)), "abc_\n"
    )
    assert_ascii(
        Span(b2a_qp(Span(ascii_bytes("abc \n")), istext=False)),
        "abc =0A",
    )
    assert_ascii(
        Span(b2a_qp(Span(ascii_bytes("abc \r\n")), istext=False)),
        "abc =0D=0A",
    )
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("abc \r")))), "abc \r")
    assert_ascii(
        Span(b2a_qp(Span(ascii_bytes("abc \r")), header=True)), "abc_\r"
    )

    var nul = List[UInt8](capacity=1)
    nul.append(0)
    assert_ascii(Span(b2a_qp(Span(nul))), "=00")
    var equals = ascii_bytes("=")
    assert_ascii(Span(b2a_qp(Span(equals))), "=3D")
    var newline = ascii_bytes("\n")
    assert_ascii(Span(b2a_qp(Span(newline))), "\n")
    assert_ascii(Span(b2a_qp(Span(newline), istext=False)), "=0A")


def test_qp_encode_dot_rules() raises:
    assert_ascii(Span(b2a_qp(Span(ascii_bytes(".")))), "=2E")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes(".\n")))), "=2E\n")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("..")))), "..")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes(".a")))), ".a")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes(".\t")))), ".=09")
    assert_ascii(Span(b2a_qp(Span(ascii_bytes("\n.")))), "\n=2E")
    var dot_nul = ascii_bytes(".")
    dot_nul.append(0)
    assert_ascii(Span(b2a_qp(Span(dot_nul))), "=2E=00")


def test_qp_encode_wrapping() raises:
    var n75 = List[UInt8](capacity=75)
    _append_repeated(n75, 97, 75)
    var encoded75 = b2a_qp(Span(n75))
    assert_equal(len(encoded75), 75)

    var n76 = List[UInt8](capacity=76)
    _append_repeated(n76, 97, 76)
    assert_equal(len(b2a_qp(Span(n76))), 76)

    var n77 = List[UInt8](capacity=77)
    _append_repeated(n77, 97, 77)
    var expected77 = List[UInt8](capacity=79)
    _append_repeated(expected77, 97, 75)
    _append_text(expected77, "=\n")
    _append_repeated(expected77, 97, 2)
    assert_equal(hex_of(Span(b2a_qp(Span(n77)))), hex_of(Span(expected77)))

    var n74_space = List[UInt8](capacity=75)
    _append_repeated(n74_space, 97, 74)
    n74_space.append(32)
    var expected74_space = List[UInt8](capacity=79)
    _append_repeated(expected74_space, 97, 74)
    _append_text(expected74_space, "=\n=20")
    assert_equal(
        hex_of(Span(b2a_qp(Span(n74_space)))),
        hex_of(Span(expected74_space)),
    )

    var n74_two_space = List[UInt8](capacity=76)
    _append_repeated(n74_two_space, 97, 74)
    n74_two_space.append(32)
    n74_two_space.append(32)
    var expected74_two = List[UInt8](capacity=80)
    _append_repeated(expected74_two, 97, 74)
    _append_text(expected74_two, " =\n=20")
    assert_equal(
        hex_of(Span(b2a_qp(Span(n74_two_space)))),
        hex_of(Span(expected74_two)),
    )

    var n76_crlf = List[UInt8](capacity=78)
    _append_repeated(n76_crlf, 97, 76)
    _append_text(n76_crlf, "\r\n")
    var expected76_crlf = List[UInt8](capacity=81)
    _append_repeated(expected76_crlf, 97, 75)
    _append_text(expected76_crlf, "=\r\n")
    _append_repeated(expected76_crlf, 97, 1)
    _append_text(expected76_crlf, "\r\n")
    assert_equal(
        hex_of(Span(b2a_qp(Span(n76_crlf)))),
        hex_of(Span(expected76_crlf)),
    )

    var n75_lf = List[UInt8](capacity=76)
    _append_repeated(n75_lf, 97, 75)
    n75_lf.append(10)
    assert_equal(len(b2a_qp(Span(n75_lf))), 76)
    var n76_lf = List[UInt8](capacity=77)
    _append_repeated(n76_lf, 97, 76)
    n76_lf.append(10)
    assert_equal(len(b2a_qp(Span(n76_lf))), 77)


def test_qp_decode_vectors_and_leniency() raises:
    var empty = List[UInt8]()
    assert_equal(len(a2b_qp(Span(empty))), 0)
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a=62c")))), "abc")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a=3Db")))), "a=b")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a=3db")))), "a=b")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a=ZZb")))), "a=ZZb")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a=2")))), "a=2")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a=")))), "a")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a=\n")))), "a")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("abc=\r\ndef")))), "abcdef")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("abc=\rX")))), "abc")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("abc=\rX\nY")))), "abcY")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("abc=\rXYZ\nQ")))), "abcQ")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("==")))), "=")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("===")))), "=")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("====")))), "==")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("==41")))), "=41")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("=41=41")))), "AA")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("=4=41")))), "=4A")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("=G=41")))), "=GA")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a_b")))), "a_b")
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a_b")), header=True)), "a b")
    assert_ascii(
        Span(a2b_qp(Span(ascii_bytes("=5F")), header=True)), "_"
    )
    assert_ascii(
        Span(a2b_qp(Span(ascii_bytes("=_")), header=True)), "= "
    )
    assert_ascii(Span(a2b_qp(Span(ascii_bytes("a=00b")))), "a\x00b")


def test_qp_all_single_bytes_and_roundtrip() raises:
    var decode_successes = 0
    for byte in range(256):
        var one = List[UInt8](capacity=1)
        one.append(UInt8(byte))
        _ = a2b_qp(Span(one))
        decode_successes += 1
    assert_equal(decode_successes, 256)

    for byte in range(256):
        var one = List[UInt8](capacity=1)
        one.append(UInt8(byte))
        var encoded_text = b2a_qp(Span(one))
        var decoded_text = a2b_qp(Span(encoded_text))
        assert_equal(len(decoded_text), 1)
        assert_equal(decoded_text[0], UInt8(byte))

        var encoded_bin = b2a_qp(Span(one), istext=False)
        var decoded_bin = a2b_qp(Span(encoded_bin))
        assert_equal(len(decoded_bin), 1)
        assert_equal(decoded_bin[0], UInt8(byte))

        var encoded_header = b2a_qp(Span(one), header=True)
        var decoded_header = a2b_qp(Span(encoded_header), header=True)
        assert_equal(len(decoded_header), 1)
        assert_equal(decoded_header[0], UInt8(byte))


def test_qp_output_independence() raises:
    var data = ascii_bytes("hello world")
    var first = b2a_qp(Span(data))
    var snapshot = hex_of(Span(first))
    first[0] = 33
    var second = b2a_qp(Span(data))
    assert_equal(hex_of(Span(second)), snapshot)
    assert_ascii(Span(data), "hello world")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
