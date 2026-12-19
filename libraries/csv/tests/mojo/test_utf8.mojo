"""UTF-8 field-builder, code-point accounting, and Unicode tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_csv import (
    Dialect,
    ReaderOptions,
    parse_csv,
    write_csv,
)

from test_support import assert_parse, assert_write, rows_debug, rows_of, row1, row2


def test_utf8_field_content() raises:
    assert_parse("α,β\n", "[{α},{β}]")
    assert_parse("😀,x\n", "[{😀},{x}]")
    assert_parse("é,x\n", "[{é},{x}]")
    assert_parse("α\nβ\n", "[{α}];[{β}]")

    assert_write(rows_of(row2("α", "β")), "α,β\r\n")
    assert_write(rows_of(row2("😀", "x")), "😀,x\r\n")
    assert_write(
        rows_of(row2("é", "x")),
        "é,x\r\n",
    )

    var roundtrip = parse_csv("α,β\n😀,x\n")
    assert_equal(
        rows_debug(roundtrip), "[{α},{β}];[{😀},{x}]"
    )
    assert_equal(write_csv(roundtrip), "α,β\r\n😀,x\r\n")


def test_utf8_codepoint_limits() raises:
    # "é" is two UTF-8 bytes but one code point.
    assert_parse("éé\n", "[{éé}]", Dialect(), 2)
    with assert_raises(contains="limit:"):
        _ = parse_csv("éé\n", Dialect(), ReaderOptions.with_field_size_limit(1))

    # Astral code point is four UTF-8 bytes but one code point.
    assert_parse("😀😀\n", "[{😀😀}]", Dialect(), 2)
    with assert_raises(contains="limit:"):
        _ = parse_csv("😀😀\n", Dialect(), ReaderOptions.with_field_size_limit(1))

    # "e" + combining acute is two code points (three UTF-8 bytes).
    assert_parse("éé\n", "[{éé}]", Dialect(), 4)
    with assert_raises(contains="limit:"):
        _ = parse_csv(
            "éé\n",
            Dialect(),
            ReaderOptions.with_field_size_limit(3),
        )

    # Empty fields remain allowed even with a zero limit.
    assert_parse(",,\n", "[{},{},{}]", Dialect(), 0)


def test_repeated_field_append() raises:
    var field = String("")
    for _ in range(512):
        field += "ab"
    var text = field + "\n"
    var options = ReaderOptions.with_field_size_limit(1024)
    var rows = parse_csv(text, Dialect(), options)
    assert_equal(len(rows), 1)
    assert_equal(rows[0][0].byte_length(), 1024)
    assert_equal(len(rows[0][0].codepoints()), 1024)
    assert_equal(write_csv(rows), field + "\r\n")

    var unicode_text = String("")
    for _ in range(100):
        unicode_text += "α😀"
    unicode_text += "\n"
    var urows = parse_csv(
        unicode_text,
        Dialect(),
        ReaderOptions.with_field_size_limit(200),
    )
    assert_equal(len(urows[0][0].codepoints()), 200)
    assert_equal(urows[0][0], String(unicode_text[byte=0 : unicode_text.byte_length() - 1]))


def test_unicode_dialect_roundtrip() raises:
    var d = Dialect()
    d.delimiter = "😀"
    d.quotechar = "«"
    var rows = parse_csv("a😀«b😀c«😀α\n", d)
    assert_equal(rows_debug(rows), "[{a},{b😀c},{α}]")
    assert_equal(write_csv(rows, d), "a😀«b😀c«😀α\r\n")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
