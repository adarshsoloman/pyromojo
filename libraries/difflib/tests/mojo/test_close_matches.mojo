"""Native tests for get_close_matches string ranking."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_difflib import get_close_matches


def assert_names(actual: List[String], expected: List[String]) raises:
    assert_equal(len(actual), len(expected))
    for index in range(len(actual)):
        assert_equal(actual[index], expected[index])


def test_default_close_matches() raises:
    var possibilities = List[String]()
    possibilities.append("ape")
    possibilities.append("apple")
    possibilities.append("peach")
    possibilities.append("puppy")
    var expected = List[String]()
    expected.append("apple")
    expected.append("ape")
    assert_names(get_close_matches("appel", possibilities), expected)

    var accept = List[String]()
    accept.append("except")
    accept.append("expect")
    accept.append("acceptance")
    accept.append("accent")
    var accepted = List[String]()
    accepted.append("accent")
    accepted.append("acceptance")
    assert_names(get_close_matches("accept", accept, 2), accepted)


def test_ties_duplicates_and_empty_strings() raises:
    var tied = List[String]()
    tied.append("ac")
    tied.append("ad")
    var tied_expected = List[String]()
    tied_expected.append("ad")
    tied_expected.append("ac")
    assert_names(get_close_matches("ab", tied, 3, 0.0), tied_expected)

    var duplicates = List[String]()
    duplicates.append("a")
    duplicates.append("a")
    duplicates.append("b")
    var duplicate_expected = List[String]()
    duplicate_expected.append("a")
    duplicate_expected.append("a")
    assert_names(get_close_matches("a", duplicates), duplicate_expected)
    var duplicate_low_cutoff = List[String]()
    duplicate_low_cutoff.append("a")
    duplicate_low_cutoff.append("a")
    duplicate_low_cutoff.append("b")
    assert_names(get_close_matches("a", duplicates, 3, 0.0), duplicate_low_cutoff)

    var empty = List[String]()
    empty.append("")
    empty.append("x")
    var empty_expected = List[String]()
    empty_expected.append("")
    empty_expected.append("x")
    assert_names(get_close_matches("", empty, 3, 0.0), empty_expected)


def test_unicode_scalar_comparison() raises:
    var possibilities = List[String]()
    possibilities.append("cafe")
    possibilities.append("café")
    possibilities.append("caff")
    var expected = List[String]()
    expected.append("café")
    expected.append("caff")
    expected.append("cafe")
    assert_names(get_close_matches("café", possibilities, 3), expected)

    var emoji = List[String]()
    emoji.append("a🙂")
    emoji.append("b🙂")
    emoji.append("a")
    var emoji_expected = List[String]()
    emoji_expected.append("a🙂")
    emoji_expected.append("a")
    assert_names(get_close_matches("a🙂", emoji, 3), emoji_expected)


def test_invalid_arguments() raises:
    var possibilities = List[String]()
    possibilities.append("a")
    with assert_raises(contains="n must be greater"):
        _ = get_close_matches("a", possibilities, 0)
    with assert_raises(contains="cutoff"):
        _ = get_close_matches("a", possibilities, 1, -0.1)
    with assert_raises(contains="cutoff"):
        _ = get_close_matches("a", possibilities, 1, 1.1)
    var zero = Float64(0)
    with assert_raises(contains="cutoff"):
        _ = get_close_matches("a", possibilities, 1, zero / zero)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
