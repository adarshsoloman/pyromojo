"""Native CSV parser tests (approved v0.1.0 behavior)."""

from std.testing import TestSuite, assert_equal, assert_raises

from mojo_csv import (
    Dialect,
    QUOTE_NONE,
    QUOTE_NONNUMERIC,
    QUOTE_NOTNULL,
    QUOTE_STRINGS,
    ReaderOptions,
    parse_csv,
)

from test_support import assert_parse, rows_debug


def test_basic_rows_and_newlines() raises:
    assert_parse("", "")
    assert_parse("\n", "[]")
    assert_parse("\r", "[]")
    assert_parse("\r\n", "[]")
    assert_parse("\n\r", "[];[]")
    assert_parse("\r\r", "[];[]")
    assert_parse("\n\n", "[];[]")
    assert_parse("a,b\n", "[{a},{b}]")
    assert_parse("a,b", "[{a},{b}]")
    assert_parse("a,b\r\nc,d\r\n", "[{a},{b}];[{c},{d}]")
    assert_parse("a,b\rc,d\r", "[{a},{b}];[{c},{d}]")
    assert_parse("a,b\r\n\r\nc,d", "[{a},{b}];[];[{c},{d}]")
    assert_parse("a,b\r\rc,d", "[{a},{b}];[];[{c},{d}]")
    assert_parse("a,b\n\r", "[{a},{b}];[]")
    assert_parse(",,\n", "[{},{},{}]")
    assert_parse(",\n", "[{},{}]")
    assert_parse("a,b,\n", "[{a},{b},{}]")
    assert_parse("a\n", "[{a}]")
    assert_parse("a,b\nc,d\n", "[{a},{b}];[{c},{d}]")
    assert_parse("a,b\n\n", "[{a},{b}];[]")
    assert_parse("a,b\nc,d\n\n", "[{a},{b}];[{c},{d}];[]")


def test_quoting_and_strict_modes() raises:
    assert_parse("\"a,b\",\"c\"\"d\"\n", "[{a,b},{c\"d}]")
    assert_parse("\"a\nb\",c\n", "[{a\nb},{c}]")
    assert_parse("\"a\r\nb\",c\n", "[{a\r\nb},{c}]")
    assert_parse("\"a\rb\",c\n", "[{a\rb},{c}]")
    assert_parse("\"\",\n", "[{},{}]")
    assert_parse("a\"b,c\n", "[{a\"b},{c}]")
    assert_parse("\"a\"b,c\n", "[{ab},{c}]")
    assert_parse("\"a\" ,b\n", "[{a },{b}]")
    assert_parse("\"a\",b\n", "[{a},{b}]")
    assert_parse("\"abc", "[{abc}]")
    assert_parse("\"abc\n", "[{abc\n}]")
    assert_parse("\"", "[{}]")
    assert_parse("\"\"", "[{}]")

    var strict = Dialect()
    strict.strict = True
    assert_parse("\"a\",b\n", "[{a},{b}]", strict)
    assert_parse("\"a\"\r\n", "[{a}]", strict)
    with assert_raises(contains="parse:"):
        _ = parse_csv("\"a\"b,c\n", strict)
    with assert_raises(contains="parse:"):
        _ = parse_csv("\"a\" ,b\n", strict)
    with assert_raises(contains="parse:"):
        _ = parse_csv("\"abc", strict)
    with assert_raises(contains="parse:"):
        _ = parse_csv("\"a\n", strict)
    # Quote in an unquoted field is tolerated even in strict mode.
    assert_parse("a\"b,c\n", "[{a\"b},{c}]", strict)

    var no_double = Dialect()
    no_double.doublequote = False
    assert_parse("\"a\"\"b\",c\n", "[{a\"b\"},{c}]", no_double)
    assert_parse("\"a\"x,c\n", "[{ax},{c}]", no_double)
    var no_double_strict = Dialect()
    no_double_strict.doublequote = False
    no_double_strict.strict = True
    assert_parse("\"a\"x,c\n", "[{ax},{c}]", no_double_strict)
    assert_parse("\"a\"\"b\",c\n", "[{a\"b\"},{c}]", no_double_strict)


def test_escaping_and_eof_rules() raises:
    var esc = Dialect()
    esc.has_escapechar = True
    esc.escapechar = "\\"

    assert_parse("a\\,b,c\n", "[{a,b},{c}]", esc)
    assert_parse("a\\\nb", "[{a\nb}]", esc)
    assert_parse("a\\\r\nb", "[{a\r}];[{b}]", esc)
    assert_parse("a\\\rb", "[{a\rb}]", esc)
    assert_parse("a\\", "[{a\n}]", esc)
    assert_parse("\"a\\\"b\"", "[{a\"b}]", esc)

    var esc_no_double = Dialect()
    esc_no_double.has_escapechar = True
    esc_no_double.escapechar = "\\"
    esc_no_double.doublequote = False
    assert_parse("\"a\\\"b\",c\n", "[{a\"b},{c}]", esc_no_double)

    var quote_none = Dialect()
    quote_none.quoting = QUOTE_NONE
    assert_parse("a\"b,c\n", "[{a\"b},{c}]", quote_none)
    var quote_none_esc = Dialect()
    quote_none_esc.quoting = QUOTE_NONE
    quote_none_esc.has_escapechar = True
    quote_none_esc.escapechar = "\\"
    assert_parse("a\\,b,c\n", "[{a,b},{c}]", quote_none_esc)

    # Strict EOF after an escaped newline continuation still errors.
    var strict_esc = Dialect()
    strict_esc.has_escapechar = True
    strict_esc.escapechar = "\\"
    strict_esc.strict = True
    with assert_raises(contains="parse:"):
        _ = parse_csv("b\\\na", strict_esc)
    assert_parse("b\\\na\n", "[{b\na}]", strict_esc)


def test_skipinitialspace_and_custom_controls() raises:
    var skip = Dialect()
    skip.skipinitialspace = True
    assert_parse(" a , b \n", "[{a },{b }]", skip)
    assert_parse("a,  b,   c\n", "[{a},{b},{c}]", skip)
    assert_parse("a, \" b\"\n", "[{a},{ b}]", skip)
    assert_parse("a,\t b\n", "[{a},{\t b}]", skip)

    var semi = Dialect()
    semi.delimiter = ";"
    assert_parse("a;b\n", "[{a},{b}]", semi)
    assert_parse("\"a;b\";c\n", "[{a;b},{c}]", semi)

    var unicode_delim = Dialect()
    unicode_delim.delimiter = "§"
    unicode_delim.quotechar = "«"
    assert_parse("a§b\n", "[{a},{b}]", unicode_delim)
    assert_parse("«a§b«§c\n", "[{a§b},{c}]", unicode_delim)

    var astral_delim = Dialect()
    astral_delim.delimiter = "😀"
    assert_parse("a😀b😀c\n", "[{a},{b},{c}]", astral_delim)

    var custom_term = Dialect()
    custom_term.lineterminator = "|"
    # Reader ignores lineterminator and still splits on CR/LF.
    assert_parse("a,b|c,d\n", "[{a},{b|c},{d}]", custom_term)


def test_field_limits_and_errors() raises:
    assert_parse("ab\n", "[{ab}]", Dialect(), 2)
    with assert_raises(contains="limit:"):
        _ = parse_csv("abc\n", Dialect(), ReaderOptions.with_field_size_limit(2))
    with assert_raises(contains="limit:"):
        _ = parse_csv("a\n", Dialect(), ReaderOptions.with_field_size_limit(0))
    with assert_raises(contains="limit:"):
        _ = parse_csv("a\n", Dialect(), ReaderOptions.with_field_size_limit(-1))
    assert_parse(",\n", "[{},{}]", Dialect(), 0)
    assert_parse("éé\n", "[{éé}]", Dialect(), 2)
    with assert_raises(contains="limit:"):
        _ = parse_csv("éé\n", Dialect(), ReaderOptions.with_field_size_limit(1))
    assert_parse("😀\n", "[{😀}]", Dialect(), 1)
    assert_parse("", "", Dialect(), 0)

    var nonnumeric = Dialect()
    nonnumeric.quoting = QUOTE_NONNUMERIC
    with assert_raises(contains="value:"):
        _ = parse_csv("1,2\n", nonnumeric)
    var strings = Dialect()
    strings.quoting = QUOTE_STRINGS
    with assert_raises(contains="value:"):
        _ = parse_csv("a\n", strings)
    var notnull = Dialect()
    notnull.quoting = QUOTE_NOTNULL
    with assert_raises(contains="value:"):
        _ = parse_csv("a\n", notnull)

    var bad_dialect = Dialect()
    bad_dialect.delimiter = ";;"
    with assert_raises(contains="dialect:"):
        _ = parse_csv("a\n", bad_dialect)

    var rows = parse_csv("a,b\n")
    assert_equal(rows_debug(rows), "[{a},{b}]")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
