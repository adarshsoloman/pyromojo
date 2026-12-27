"""Native tests for the pattern tokenizer."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_re.common import MAX_PATTERN_CODEPOINTS
from mojo_re.tokens import (
    TOK_CHAR,
    TOK_END,
    TOK_ESCAPE,
    Tokenizer,
)

from test_support import cps_of


def test_basic_token_flow() raises:
    var t = Tokenizer(cps_of("ab\\*"))
    assert_equal(t.is_char(97), True)
    assert_equal(t.pos(), 0)
    assert_equal(t.is_escape(), False)
    var first = t.get()
    assert_equal(first.kind, TOK_CHAR)
    assert_equal(first.cp, 97)
    assert_equal(first.pos, 0)

    assert_equal(t.match_char(98), True)
    assert_equal(t.is_escape(), True)
    assert_equal(t.pos(), 2)
    var esc = t.get()
    assert_equal(esc.kind, TOK_ESCAPE)
    assert_equal(esc.cp, 42)
    assert_equal(esc.pos, 2)
    assert_equal(t.is_end(), True)
    var end = t.get()
    assert_equal(end.kind, TOK_END)
    assert_equal(end.cp, -1)
    assert_equal(end.pos, 4)
    assert_equal(t.is_end(), True)


def test_match_seek_and_empty() raises:
    var empty = Tokenizer(cps_of(""))
    assert_equal(empty.is_end(), True)
    assert_equal(empty.pos(), 0)

    var t = Tokenizer(cps_of("abc"))
    assert_equal(t.match_char(98), False)
    var a = t.get()
    assert_equal(a.cp, 97)
    assert_equal(t.is_char(98), True)
    t.seek(2)
    assert_equal(t.is_char(99), True)
    assert_equal(t.pos(), 2)
    t.seek(0)
    assert_equal(t.is_char(97), True)
    with assert_raises(contains="parse:"):
        t.seek(-1)
    with assert_raises(contains="parse:"):
        t.seek(4)


def test_getwhile_numeric_and_getuntil() raises:
    var dec = Tokenizer(cps_of("123x"))
    var digits = dec.getwhile_dec(2)
    assert_equal(len(digits), 2)
    assert_equal(digits[0], 49)
    assert_equal(digits[1], 50)
    assert_equal(dec.is_char(51), True)
    var more = dec.getwhile_dec(5)
    assert_equal(len(more), 1)

    var oct = Tokenizer(cps_of("178"))
    var octs = oct.getwhile_oct(5)
    assert_equal(len(octs), 2)
    assert_equal(oct.is_char(56), True)

    var hex = Tokenizer(cps_of("1AfZ"))
    var hexs = hex.getwhile_hex(5)
    assert_equal(len(hexs), 3)
    assert_equal(hex.is_char(90), True)  # Z stops hex scanning

    var named = Tokenizer(cps_of("alpha>rest"))
    var name = named.getuntil(62, "group name")
    assert_equal(len(name), 5)
    assert_equal(name[0], 97)
    assert_equal(named.is_char(114), True)

    var missing = Tokenizer(cps_of("alpha"))
    with assert_raises(contains="parse: missing >, unterminated name"):
        _ = missing.getuntil(62, "group name")
    var empty_name = Tokenizer(cps_of(">"))
    with assert_raises(contains="parse: missing group name"):
        _ = empty_name.getuntil(62, "group name")


def test_trailing_escape_error() raises:
    with assert_raises(contains="parse: bad escape (end of pattern) at position 0"):
        _ = Tokenizer(cps_of("\\"))
    var t = Tokenizer(cps_of("a\\"))
    with assert_raises(contains="parse: bad escape (end of pattern) at position 1"):
        _ = t.get()


def test_pattern_length_limit() raises:
    var allowed = List[Int](length=MAX_PATTERN_CODEPOINTS, fill=97)
    var t = Tokenizer(allowed)
    assert_equal(t.is_char(97), True)

    var too_long = List[Int](length=MAX_PATTERN_CODEPOINTS + 1, fill=97)
    with assert_raises(contains="limit: pattern too long"):
        _ = Tokenizer(too_long)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
