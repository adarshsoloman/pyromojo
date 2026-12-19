"""Native dialect configuration tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_csv import (
    QUOTE_ALL,
    QUOTE_MINIMAL,
    QUOTE_NONE,
    Dialect,
    get_dialect,
    list_dialects,
)


def test_builtin_dialects() raises:
    var excel = Dialect()
    assert_equal(excel.delimiter, ",")
    assert_equal(excel.quotechar, "\"")
    assert_equal(excel.has_quotechar, True)
    assert_equal(excel.has_escapechar, False)
    assert_equal(excel.doublequote, True)
    assert_equal(excel.skipinitialspace, False)
    assert_equal(excel.lineterminator, "\r\n")
    assert_equal(excel.quoting, QUOTE_MINIMAL)
    assert_equal(excel.strict, False)
    excel.validate()

    var factory = Dialect.excel()
    assert_equal(factory.delimiter, ",")
    assert_equal(factory.quoting, QUOTE_MINIMAL)

    var tab = Dialect.excel_tab()
    assert_equal(tab.delimiter, "\t")
    assert_equal(tab.lineterminator, "\r\n")
    tab.validate()

    var unix = Dialect.unix()
    assert_equal(unix.delimiter, ",")
    assert_equal(unix.lineterminator, "\n")
    assert_equal(unix.quoting, QUOTE_ALL)
    unix.validate()

    var named = get_dialect("excel-tab")
    assert_equal(named.delimiter, "\t")
    assert_equal(get_dialect("unix").quoting, QUOTE_ALL)
    var names = list_dialects()
    assert_equal(len(names), 3)
    assert_equal(names[0], "excel")
    assert_equal(names[1], "excel-tab")
    assert_equal(names[2], "unix")

    with assert_raises(contains="dialect:"):
        _ = get_dialect("missing")


def test_dialect_copy_independence() raises:
    var original = Dialect.excel()
    var copy = original
    copy.delimiter = ";"
    copy.strict = True
    copy.quoting = QUOTE_NONE
    assert_equal(original.delimiter, ",")
    assert_equal(original.strict, False)
    assert_equal(original.quoting, QUOTE_MINIMAL)
    var restored = get_dialect("excel")
    restored.delimiter = ":"
    assert_equal(get_dialect("excel").delimiter, ",")
    assert_equal(restored.delimiter, ":")


def test_unicode_dialect_controls() raises:
    var unicode_delim = Dialect()
    unicode_delim.delimiter = "§"
    unicode_delim.quotechar = "«"
    unicode_delim.validate()

    var astral_delim = Dialect()
    astral_delim.delimiter = "😀"
    astral_delim.validate()

    var combining = Dialect()
    combining.delimiter = "e\u0301"
    with assert_raises(contains="dialect:"):
        combining.validate()


def test_invalid_dialect_values() raises:
    var empty_delim = Dialect()
    empty_delim.delimiter = ""
    with assert_raises(contains="dialect:"):
        empty_delim.validate()

    var long_delim = Dialect()
    long_delim.delimiter = ";;"
    with assert_raises(contains="dialect:"):
        long_delim.validate()

    var empty_quote = Dialect()
    empty_quote.quotechar = ""
    with assert_raises(contains="dialect:"):
        empty_quote.validate()

    var long_quote = Dialect()
    long_quote.quotechar = "ab"
    with assert_raises(contains="dialect:"):
        long_quote.validate()

    var empty_escape = Dialect()
    empty_escape.has_escapechar = True
    empty_escape.escapechar = ""
    with assert_raises(contains="dialect:"):
        empty_escape.validate()

    var long_escape = Dialect()
    long_escape.has_escapechar = True
    long_escape.escapechar = "\\\\"
    with assert_raises(contains="dialect:"):
        long_escape.validate()

    var negative_quoting = Dialect()
    negative_quoting.quoting = -1
    with assert_raises(contains="dialect:"):
        negative_quoting.validate()

    var high_quoting = Dialect()
    high_quoting.quoting = 6
    with assert_raises(contains="dialect:"):
        high_quoting.validate()

    var no_quote_with_minimal = Dialect()
    no_quote_with_minimal.has_quotechar = False
    no_quote_with_minimal.quoting = QUOTE_MINIMAL
    with assert_raises(contains="dialect:"):
        no_quote_with_minimal.validate()

    var no_quote_none = Dialect()
    no_quote_none.has_quotechar = False
    no_quote_none.quoting = QUOTE_NONE
    no_quote_none.validate()

    var no_escape_empty = Dialect()
    no_escape_empty.has_escapechar = False
    no_escape_empty.escapechar = "anything"
    no_escape_empty.validate()

    var empty_terminator = Dialect()
    empty_terminator.lineterminator = ""
    empty_terminator.validate()


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
