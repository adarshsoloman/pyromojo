"""Native safety, checked arithmetic, and deterministic error tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_csv import (
    DEFAULT_FIELD_SIZE_LIMIT,
    Dialect,
    MAX_OUTPUT_BYTES,
    QUOTE_ALL,
    QUOTE_MINIMAL,
    QUOTE_NONE,
    QUOTE_NONNUMERIC,
    QUOTE_NOTNULL,
    QUOTE_STRINGS,
    ReaderOptions,
    parse_csv,
    write_csv,
)
from mojo_csv.common import (
    checked_output_add,
    checked_output_mul,
    _contains_codepoint,
    _single_codepoint_value,
    _utf8_byte_length,
)

from test_support import row1, rows_of


def test_public_constants() raises:
    assert_equal(QUOTE_MINIMAL, 0)
    assert_equal(QUOTE_ALL, 1)
    assert_equal(QUOTE_NONNUMERIC, 2)
    assert_equal(QUOTE_NONE, 3)
    assert_equal(QUOTE_STRINGS, 4)
    assert_equal(QUOTE_NOTNULL, 5)
    assert_equal(DEFAULT_FIELD_SIZE_LIMIT, 131072)
    assert_equal(MAX_OUTPUT_BYTES, 1073741824)


def test_checked_output_arithmetic() raises:
    assert_equal(checked_output_add(0, 0), 0)
    assert_equal(checked_output_add(10, 20), 30)
    assert_equal(checked_output_add(MAX_OUTPUT_BYTES - 1, 1), MAX_OUTPUT_BYTES)
    assert_equal(checked_output_mul(0, MAX_OUTPUT_BYTES), 0)
    assert_equal(checked_output_mul(MAX_OUTPUT_BYTES, 0), 0)
    assert_equal(checked_output_mul(1, MAX_OUTPUT_BYTES), MAX_OUTPUT_BYTES)
    assert_equal(checked_output_mul(MAX_OUTPUT_BYTES, 1), MAX_OUTPUT_BYTES)
    assert_equal(checked_output_mul(3, 4), 12)

    with assert_raises(contains="size:"):
        _ = checked_output_add(MAX_OUTPUT_BYTES, 1)
    with assert_raises(contains="size:"):
        _ = checked_output_add(1, MAX_OUTPUT_BYTES)
    with assert_raises(contains="size:"):
        _ = checked_output_add(MAX_OUTPUT_BYTES, MAX_OUTPUT_BYTES)
    with assert_raises(contains="size:"):
        _ = checked_output_add(-1, 1)
    with assert_raises(contains="size:"):
        _ = checked_output_add(1, -1)
    with assert_raises(contains="size:"):
        _ = checked_output_add(9223372036854775807, 1)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(MAX_OUTPUT_BYTES, 2)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(2, MAX_OUTPUT_BYTES)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(MAX_OUTPUT_BYTES + 1, 1)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(1, MAX_OUTPUT_BYTES + 1)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(9223372036854775807, 2)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(-1, 2)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(2, -1)


def test_utf8_length_and_control_helpers() raises:
    assert_equal(_utf8_byte_length(0), 1)
    assert_equal(_utf8_byte_length(127), 1)
    assert_equal(_utf8_byte_length(128), 2)
    assert_equal(_utf8_byte_length(2047), 2)
    assert_equal(_utf8_byte_length(2048), 3)
    assert_equal(_utf8_byte_length(65535), 3)
    assert_equal(_utf8_byte_length(65536), 4)
    assert_equal(_utf8_byte_length(1114111), 4)
    with assert_raises(contains="value:"):
        _ = _utf8_byte_length(-1)
    with assert_raises(contains="value:"):
        _ = _utf8_byte_length(1114112)

    assert_equal(_contains_codepoint("a§b", 167), True)
    assert_equal(_contains_codepoint("", 44), False)
    assert_equal(_single_codepoint_value("§"), 167)

    with assert_raises(contains="value:"):
        _ = _single_codepoint_value("")
    with assert_raises(contains="value:"):
        _ = _single_codepoint_value("ab")


def test_validation_order_and_unsupported_modes() raises:
    var bad_delimiter_and_mode = Dialect()
    bad_delimiter_and_mode.delimiter = ""
    bad_delimiter_and_mode.quoting = QUOTE_NONNUMERIC
    with assert_raises(contains="dialect:"):
        _ = parse_csv("a\n", bad_delimiter_and_mode)
    with assert_raises(contains="dialect:"):
        _ = write_csv(rows_of(row1("a")), bad_delimiter_and_mode)

    var modes = List[Int]()
    modes.append(QUOTE_NONNUMERIC)
    modes.append(QUOTE_STRINGS)
    modes.append(QUOTE_NOTNULL)
    for index in range(len(modes)):
        var d = Dialect()
        d.quoting = modes[index]
        with assert_raises(contains="value:"):
            _ = parse_csv("a\n", d)
        with assert_raises(contains="value:"):
            _ = write_csv(rows_of(row1("a")), d)

    var invalid_quoting = Dialect()
    invalid_quoting.quoting = -1
    with assert_raises(contains="dialect:"):
        _ = parse_csv("a\n", invalid_quoting)
    with assert_raises(contains="dialect:"):
        _ = write_csv(rows_of(row1("a")), invalid_quoting)

    var no_quote = Dialect()
    no_quote.has_quotechar = False
    no_quote.quoting = QUOTE_MINIMAL
    with assert_raises(contains="dialect:"):
        _ = parse_csv("a\n", no_quote)


def test_failure_isolation_and_malformed_inputs() raises:
    var strict = Dialect()
    strict.strict = True
    with assert_raises(contains="parse:"):
        _ = parse_csv("\"a\"x\n", strict)
    with assert_raises(contains="limit:"):
        _ = parse_csv("abcd\n", Dialect(), ReaderOptions.with_field_size_limit(3))
    # Subsequent valid calls are unaffected by previous failures.
    var rows = parse_csv("a,b\n")
    assert_equal(len(rows), 1)
    assert_equal(rows[0][1], "b")

    var malformed_inputs = List[String]()
    malformed_inputs.append("\"")
    malformed_inputs.append("\"\"\"\"")
    malformed_inputs.append("\\")
    malformed_inputs.append(",,,")
    malformed_inputs.append("\"\"\"\n")
    malformed_inputs.append("\"a\"\"b\"\n")
    malformed_inputs.append("\r\n\r")
    for index in range(len(malformed_inputs)):
        _ = parse_csv(malformed_inputs[index])

    var esc = Dialect()
    esc.has_escapechar = True
    esc.escapechar = "\\"
    var escaped = parse_csv("a\\\\\\\\\\\\,b\n", esc)
    assert_equal(len(escaped), 1)

    var none = Dialect()
    none.quoting = QUOTE_NONE
    with assert_raises(contains="value:"):
        _ = write_csv(rows_of(row1("a,b")), none)
    # Writer error did not corrupt subsequent writes.
    assert_equal(write_csv(rows_of(row1("a,b"))), "\"a,b\"\r\n")


def test_field_limit_boundaries() raises:
    assert_equal(
        len(parse_csv("abc\n", Dialect(), ReaderOptions.with_field_size_limit(3))),
        1,
    )
    with assert_raises(contains="limit:"):
        _ = parse_csv("abcd\n", Dialect(), ReaderOptions.with_field_size_limit(3))
    with assert_raises(contains="limit:"):
        _ = parse_csv("a\n", Dialect(), ReaderOptions.with_field_size_limit(0))
    with assert_raises(contains="limit:"):
        _ = parse_csv("a\n", Dialect(), ReaderOptions.with_field_size_limit(-5))
    assert_equal(
        len(parse_csv(",,,\n", Dialect(), ReaderOptions.with_field_size_limit(0))),
        1,
    )


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
