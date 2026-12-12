"""Native tests for unified and context diff formatting."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_difflib import context_diff, unified_diff


def assert_lines(actual: List[String], expected: List[String]) raises:
    assert_equal(len(actual), len(expected))
    for index in range(len(actual)):
        assert_equal(actual[index], expected[index])


def numbered_lines(count: Int) -> List[String]:
    var result = List[String]()
    for index in range(1, count + 1):
        result.append(String(index) + "\n")
    return result^


def test_empty_and_identical_inputs() raises:
    var empty = List[String]()
    assert_equal(len(unified_diff(empty, empty, "old", "new", "D1", "D2")), 0)
    assert_equal(len(context_diff(empty, empty, "old", "new", "D1", "D2")), 0)

    var identical = numbered_lines(3)
    assert_equal(len(unified_diff(identical, identical, "old", "new", "D1", "D2")), 0)
    assert_equal(len(context_diff(identical, identical, "old", "new", "D1", "D2")), 0)


def test_empty_to_content_and_back() raises:
    var empty = List[String]()
    var content = List[String]()
    content.append("x\n")

    var expected_unified = List[String]()
    expected_unified.append("--- old\tD1\n")
    expected_unified.append("+++ new\tD2\n")
    expected_unified.append("@@ -0,0 +1 @@\n")
    expected_unified.append("+x\n")
    assert_lines(unified_diff(empty, content, "old", "new", "D1", "D2"), expected_unified)

    var expected_context = List[String]()
    expected_context.append("*** old\tD1\n")
    expected_context.append("--- new\tD2\n")
    expected_context.append("***************\n")
    expected_context.append("*** 0 ****\n")
    expected_context.append("--- 1 ----\n")
    expected_context.append("+ x\n")
    assert_lines(context_diff(empty, content, "old", "new", "D1", "D2"), expected_context)

    var expected_removed = List[String]()
    expected_removed.append("--- old\tD1\n")
    expected_removed.append("+++ new\tD2\n")
    expected_removed.append("@@ -1 +0,0 @@\n")
    expected_removed.append("-x\n")
    assert_lines(unified_diff(content, empty, "old", "new", "D1", "D2"), expected_removed)

    var expected_removed_context = List[String]()
    expected_removed_context.append("*** old\tD1\n")
    expected_removed_context.append("--- new\tD2\n")
    expected_removed_context.append("***************\n")
    expected_removed_context.append("*** 1 ****\n")
    expected_removed_context.append("- x\n")
    expected_removed_context.append("--- 0 ----\n")
    assert_lines(context_diff(content, empty, "old", "new", "D1", "D2"), expected_removed_context)


def test_context_widths_and_replacements() raises:
    var a = numbered_lines(3)
    var b = List[String]()
    b.append("1\n")
    b.append("B\n")
    b.append("3\n")

    var expected_unified_zero = List[String]()
    expected_unified_zero.append("--- old\tD1\n")
    expected_unified_zero.append("+++ new\tD2\n")
    expected_unified_zero.append("@@ -2 +2 @@\n")
    expected_unified_zero.append("-2\n")
    expected_unified_zero.append("+B\n")
    assert_lines(unified_diff(a, b, "old", "new", "D1", "D2", 0), expected_unified_zero)

    var expected_unified_one = List[String]()
    expected_unified_one.append("--- old\tD1\n")
    expected_unified_one.append("+++ new\tD2\n")
    expected_unified_one.append("@@ -1,3 +1,3 @@\n")
    expected_unified_one.append(" 1\n")
    expected_unified_one.append("-2\n")
    expected_unified_one.append("+B\n")
    expected_unified_one.append(" 3\n")
    assert_lines(unified_diff(a, b, "old", "new", "D1", "D2", 1), expected_unified_one)

    var expected_context_one = List[String]()
    expected_context_one.append("*** old\tD1\n")
    expected_context_one.append("--- new\tD2\n")
    expected_context_one.append("***************\n")
    expected_context_one.append("*** 1,3 ****\n")
    expected_context_one.append("  1\n")
    expected_context_one.append("! 2\n")
    expected_context_one.append("  3\n")
    expected_context_one.append("--- 1,3 ----\n")
    expected_context_one.append("  1\n")
    expected_context_one.append("! B\n")
    expected_context_one.append("  3\n")
    assert_lines(context_diff(a, b, "old", "new", "D1", "D2", 1), expected_context_one)

    with assert_raises(contains="context size"):
        _ = context_diff(a, b, "old", "new", "D1", "D2", -1)


def test_missing_final_newlines_and_lineterm() raises:
    var a = List[String]()
    a.append("x")
    var b = List[String]()
    b.append("y")

    var expected = List[String]()
    expected.append("--- old\tD1\n")
    expected.append("+++ new\tD2\n")
    expected.append("@@ -1 +1 @@\n")
    expected.append("-x")
    expected.append("+y")
    assert_lines(unified_diff(a, b, "old", "new", "D1", "D2"), expected)

    var expected_context = List[String]()
    expected_context.append("*** old\tD1\n")
    expected_context.append("--- new\tD2\n")
    expected_context.append("***************\n")
    expected_context.append("*** 1 ****\n")
    expected_context.append("! x")
    expected_context.append("--- 1 ----\n")
    expected_context.append("! y")
    assert_lines(context_diff(a, b, "old", "new", "D1", "D2"), expected_context)

    var no_term = List[String]()
    no_term.append("x\n")
    var no_term_b = List[String]()
    no_term_b.append("y\n")
    var expected_no_term = List[String]()
    expected_no_term.append("--- o")
    expected_no_term.append("+++ t")
    expected_no_term.append("@@ -1 +1 @@")
    expected_no_term.append("-x\n")
    expected_no_term.append("+y\n")
    assert_lines(unified_diff(no_term, no_term_b, "o", "t", lineterm=""), expected_no_term)

    var expected_context_no_term = List[String]()
    expected_context_no_term.append("*** o")
    expected_context_no_term.append("--- t")
    expected_context_no_term.append("***************")
    expected_context_no_term.append("*** 1 ****")
    expected_context_no_term.append("! x\n")
    expected_context_no_term.append("--- 1 ----")
    expected_context_no_term.append("! y\n")
    assert_lines(
        context_diff(no_term, no_term_b, "o", "t", lineterm=""), expected_context_no_term
    )


def test_multiple_hunks_and_ranges() raises:
    var a = numbered_lines(12)
    var b = a.copy()
    b[1] = "two\n"
    b[9] = "ten\n"

    var expected = List[String]()
    expected.append("--- old\n")
    expected.append("+++ new\n")
    expected.append("@@ -1,3 +1,3 @@\n")
    expected.append(" 1\n")
    expected.append("-2\n")
    expected.append("+two\n")
    expected.append(" 3\n")
    expected.append("@@ -9,3 +9,3 @@\n")
    expected.append(" 9\n")
    expected.append("-10\n")
    expected.append("+ten\n")
    expected.append(" 11\n")
    assert_lines(unified_diff(a, b, "old", "new", n=1), expected)

    var expected_context = List[String]()
    expected_context.append("*** old\n")
    expected_context.append("--- new\n")
    expected_context.append("***************\n")
    expected_context.append("*** 1,3 ****\n")
    expected_context.append("  1\n")
    expected_context.append("! 2\n")
    expected_context.append("  3\n")
    expected_context.append("--- 1,3 ----\n")
    expected_context.append("  1\n")
    expected_context.append("! two\n")
    expected_context.append("  3\n")
    expected_context.append("***************\n")
    expected_context.append("*** 9,11 ****\n")
    expected_context.append("  9\n")
    expected_context.append("! 10\n")
    expected_context.append("  11\n")
    expected_context.append("--- 9,11 ----\n")
    expected_context.append("  9\n")
    expected_context.append("! ten\n")
    expected_context.append("  11\n")
    assert_lines(context_diff(a, b, "old", "new", n=1), expected_context)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
