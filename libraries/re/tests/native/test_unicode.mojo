"""Native tests for Unicode tables, predicates, case handling, and UTF-8 output."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_re.unicode import (
    append_codepoint,
    ascii_lower,
    ascii_upper,
    class_ranges_match,
    codepoint_to_string,
    copy_string,
    is_decimal,
    is_identifier_continue,
    is_identifier_start,
    is_linebreak,
    is_space,
    is_valid_identifier,
    is_word,
    literal_matches,
    simple_lower,
)


def test_ascii_and_unicode_classes() raises:
    assert_equal(is_decimal(48, False), True)
    assert_equal(is_decimal(57, False), True)
    assert_equal(is_decimal(178, False), False)  # superscript two is not decimal
    assert_equal(is_decimal(49, True), True)
    assert_equal(is_decimal(1633, False), True)  # Arabic-Indic digit one

    assert_equal(is_word(95, False), True)
    assert_equal(is_word(0x03B1, False), True)  # alpha
    assert_equal(is_word(178, False), True)  # superscript two is alnum
    assert_equal(is_word(0x0301, False), False)  # combining acute is not word
    assert_equal(is_word(45, False), False)
    assert_equal(is_word(0x00E9, True), False)
    assert_equal(is_word(0x00E9, False), True)

    assert_equal(is_space(32, False), True)
    assert_equal(is_space(0x1C, False), True)
    assert_equal(is_space(0x2003, False), True)
    assert_equal(is_space(0x1C, True), False)
    assert_equal(is_space(0x0B, True), True)

    assert_equal(is_linebreak(10), True)
    assert_equal(is_linebreak(13), True)
    assert_equal(is_linebreak(0x2028), True)
    assert_equal(is_linebreak(32), False)


def test_case_mapping_helpers() raises:
    assert_equal(simple_lower(65), 97)
    assert_equal(simple_lower(304), 105)  # dotted capital I
    assert_equal(simple_lower(0x212A), 107)  # Kelvin sign
    assert_equal(simple_lower(0x1E9E), 223)  # capital sharp s
    assert_equal(simple_lower(0x03C2), 0x03C2)  # final sigma unchanged
    assert_equal(ascii_lower(65), 97)
    assert_equal(ascii_lower(0x00C9), 0x00C9)
    assert_equal(ascii_upper(97), 65)
    assert_equal(ascii_upper(0x00E9), 0x00E9)

    assert_equal(literal_matches(115, 115, True, False), True)
    assert_equal(literal_matches(83, 115, True, False), True)
    assert_equal(literal_matches(0x017F, 115, True, False), True)  # long s
    assert_equal(literal_matches(0x017F, 115, True, True), False)
    assert_equal(literal_matches(0x212A, 107, True, False), True)
    assert_equal(literal_matches(0x0130, 105, True, False), True)
    assert_equal(literal_matches(0x0131, 105, True, False), True)
    assert_equal(literal_matches(0x03C2, 0x03C3, True, False), True)


def test_case_insensitive_ranges() raises:
    var lower = List[Int]()
    lower.append(97)
    lower.append(122)
    var upper = List[Int]()
    upper.append(65)
    upper.append(90)
    var single_s = List[Int]()
    single_s.append(115)
    single_s.append(115)

    assert_equal(class_ranges_match(73, lower, True, False), True)  # I in [a-z]
    assert_equal(class_ranges_match(0x0130, lower, True, False), True)
    assert_equal(class_ranges_match(0x0131, lower, True, False), True)
    assert_equal(class_ranges_match(0x017F, lower, True, False), True)
    assert_equal(class_ranges_match(0x212A, lower, True, False), True)
    assert_equal(class_ranges_match(0x1E9E, lower, True, False), False)
    assert_equal(class_ranges_match(0x017F, upper, True, False), True)
    assert_equal(class_ranges_match(0x0131, upper, True, False), True)
    assert_equal(class_ranges_match(0x017F, single_s, True, False), True)
    assert_equal(class_ranges_match(73, single_s, True, False), False)
    assert_equal(class_ranges_match(0x017F, single_s, True, True), False)
    assert_equal(class_ranges_match(83, single_s, True, True), True)
    assert_equal(class_ranges_match(0x00E9, lower, True, False), False)


def test_identifier_ranges() raises:
    assert_equal(is_identifier_start(97), True)
    assert_equal(is_identifier_start(95), True)
    assert_equal(is_identifier_start(0x03B1), True)  # alpha
    assert_equal(is_identifier_start(48), False)
    assert_equal(is_identifier_start(0x1F600), False)
    assert_equal(is_identifier_continue(48), True)
    assert_equal(is_identifier_continue(0x0301), True)
    assert_equal(is_identifier_continue(45), False)

    var valid = List[Int]()
    valid.append(0x03B1)
    valid.append(49)
    assert_equal(is_valid_identifier(valid), True)
    var starts_digit = List[Int]()
    starts_digit.append(49)
    starts_digit.append(97)
    assert_equal(is_valid_identifier(starts_digit), False)
    var empty = List[Int]()
    assert_equal(is_valid_identifier(empty), False)


def test_utf8_append_and_copy() raises:
    var out = String("")
    append_codepoint(out, 65)
    append_codepoint(out, 0x00E9)
    append_codepoint(out, 0x03B1)
    append_codepoint(out, 0x1F600)
    append_codepoint(out, 0x0301)
    assert_equal(out.byte_length(), 1 + 2 + 2 + 4 + 2)
    var count = 0
    for _ in out.codepoints():
        count += 1
    assert_equal(count, 5)
    var expected = String("")
    append_codepoint(expected, 65)
    append_codepoint(expected, 0x00E9)
    append_codepoint(expected, 0x03B1)
    append_codepoint(expected, 0x1F600)
    append_codepoint(expected, 0x0301)
    assert_equal(out, expected)
    assert_equal(codepoint_to_string(0x1F600), "😀")
    assert_equal(copy_string(out), out)

    with assert_raises(contains="parse:"):
        append_codepoint(out, -1)
    with assert_raises(contains="parse:"):
        append_codepoint(out, 0xD800)
    with assert_raises(contains="parse:"):
        _ = codepoint_to_string(0x110000)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
