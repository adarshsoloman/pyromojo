"""Native CSV writer tests (approved v0.1.0 behavior)."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_csv import (
    Dialect,
    QUOTE_ALL,
    QUOTE_NONE,
    QUOTE_NONNUMERIC,
    QUOTE_NOTNULL,
    QUOTE_STRINGS,
    write_csv,
)

from test_support import (
    assert_write,
    row1,
    row2,
    row3,
    rows_of,
)


def test_basic_empty_and_multiple_rows() raises:
    var no_rows = List[List[String]]()
    assert_write(no_rows, "")

    var empty_row_list = List[List[String]]()
    empty_row_list.append(List[String]())
    assert_write(empty_row_list, "\r\n")

    assert_write(rows_of(row1("")), "\"\"\r\n")
    assert_write(rows_of(row2("", "")), ",\r\n")
    assert_write(rows_of(row1("a")), "a\r\n")
    assert_write(rows_of(row2("a", "b")), "a,b\r\n")
    assert_write(rows_of(row2("a", "")), "a,\r\n")
    assert_write(rows_of(row2("", "b")), ",b\r\n")

    var multi = List[List[String]]()
    multi.append(row2("a", "b"))
    multi.append(row2("c", "d"))
    assert_write(multi, "a,b\r\nc,d\r\n")


def test_minimal_all_and_none_quoting() raises:
    var minimal = Dialect()
    assert_write(
        rows_of(row2("a,b", "c\"d")),
        "\"a,b\",\"c\"\"d\"\r\n",
        minimal,
    )
    assert_write(
        rows_of(row2("a\nb", "a\rb")),
        "\"a\nb\",\"a\rb\"\r\n",
        minimal,
    )

    var all_quoted = Dialect()
    all_quoted.quoting = QUOTE_ALL
    assert_write(
        rows_of(row2("a", "")),
        "\"a\",\"\"\r\n",
        all_quoted,
    )
    assert_write(
        rows_of(row2("a,b", "c\"d")),
        "\"a,b\",\"c\"\"d\"\r\n",
        all_quoted,
    )

    var none = Dialect()
    none.quoting = QUOTE_NONE
    none.has_escapechar = True
    none.escapechar = "\\"
    assert_write(
        rows_of(row2("a,b", "c\"d")),
        "a\\,b,c\\\"d\r\n",
        none,
    )
    assert_write(rows_of(row2("", "")), ",\r\n", none)
    assert_write(rows_of(row1("a")), "a\r\n", none)

    var none_no_quote = Dialect()
    none_no_quote.quoting = QUOTE_NONE
    none_no_quote.has_quotechar = False
    none_no_quote.has_escapechar = True
    none_no_quote.escapechar = "\\"
    assert_write(rows_of(row2("a\"b", "c")), "a\"b,c\r\n", none_no_quote)


def test_escaping_doublequote_and_errors() raises:
    var no_double = Dialect()
    no_double.doublequote = False
    no_double.has_escapechar = True
    no_double.escapechar = "\\"
    assert_write(rows_of(row1("a\"b")), "a\\\"b\r\n", no_double)

    var no_double_all = Dialect()
    no_double_all.doublequote = False
    no_double_all.has_escapechar = True
    no_double_all.escapechar = "\\"
    no_double_all.quoting = QUOTE_ALL
    assert_write(rows_of(row1("a\"b")), "\"a\\\"b\"\r\n", no_double_all)

    var no_double_no_escape = Dialect()
    no_double_no_escape.doublequote = False
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row1("a\"b")), no_double_no_escape)

    var none_no_escape = Dialect()
    none_no_escape.quoting = QUOTE_NONE
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row1("a,b")), none_no_escape)
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row1("a\"b")), none_no_escape)
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row1("")), none_no_escape)

    var escape_none = Dialect()
    escape_none.has_escapechar = True
    escape_none.escapechar = "\\"
    assert_write(
        rows_of(row2("a\\b", "c")),
        "a\\\\b,c\r\n",
        escape_none,
    )

    var custom_quote = Dialect()
    custom_quote.quotechar = "|"
    assert_write(rows_of(row1("a|b")), "|a||b|\r\n", custom_quote)


def test_space_delimiter_and_line_terminators() raises:
    var space_minimal = Dialect()
    space_minimal.delimiter = " "
    space_minimal.skipinitialspace = True
    var rows = List[List[String]]()
    rows.append(row2("", ""))
    rows.append(row2("a", ""))
    assert_write(rows, "\"\" \"\"\r\na \"\"\r\n", space_minimal)

    var space_none = Dialect()
    space_none.delimiter = " "
    space_none.skipinitialspace = True
    space_none.quoting = QUOTE_NONE
    space_none.has_escapechar = True
    space_none.escapechar = "\\"
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row2("", "")), space_none)
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row2("a", "")), space_none)

    var pipe_term = Dialect()
    pipe_term.lineterminator = "|"
    assert_write(
        rows_of(row3("a|b", "aENDb", "a\nb")),
        "\"a|b\",aENDb,\"a\nb\"|",
        pipe_term,
    )

    var end_term = Dialect()
    end_term.lineterminator = "END"
    assert_write(
        rows_of(row2("a|b", "aENDb")),
        "a|b,\"aENDb\"END",
        end_term,
    )

    var empty_term = Dialect()
    empty_term.lineterminator = ""
    assert_write(
        rows_of(row2("a|b", "aENDb")),
        "a|b,aENDb",
        empty_term,
    )

    var unix = Dialect.unix()
    assert_write(rows_of(row2("a", "b")), "\"a\",\"b\"\n", unix)

    var tab = Dialect.excel_tab()
    assert_write(rows_of(row2("a", "b")), "a\tb\r\n", tab)


def test_unicode_and_unsupported_modes() raises:
    var unicode_delim = Dialect()
    unicode_delim.delimiter = "§"
    assert_write(
        rows_of(row2("α", "β§γ")),
        "α§\"β§γ\"\r\n",
        unicode_delim,
    )
    var astral = rows_of(row2("😀", "x"))
    assert_write(astral, "😀,x\r\n")

    var nonnumeric = Dialect()
    nonnumeric.quoting = QUOTE_NONNUMERIC
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row1("a")), nonnumeric)
    var strings = Dialect()
    strings.quoting = QUOTE_STRINGS
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row1("a")), strings)
    var notnull = Dialect()
    notnull.quoting = QUOTE_NOTNULL
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row1("a")), notnull)

    var bad_dialect = Dialect()
    bad_dialect.quoting = 6
    with assert_raises(contains="dialect:"):
        _ = write_csv(rows_of(row1("a")), bad_dialect)

    assert_equal(
        write_csv(rows_of(row2("a", "b"))), "a,b\r\n"
    )


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
