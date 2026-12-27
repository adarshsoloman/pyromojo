"""Native tests for the bounded backtracking bytecode VM."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_re.common import DOTALL, IGNORECASE
from mojo_re.compiler import compile_pattern
from mojo_re.engine import (
    DecodedText,
    MatchBudget,
    RawMatch,
    match_at,
    search_first,
)
from mojo_re.parser import parse_pattern

from test_support import repeat_ascii


def first_raw(
    pattern: String, text: String, flags: Int = 0, start: Int = 0
) raises -> Optional[RawMatch]:
    var program = compile_pattern(parse_pattern(pattern, flags))
    var decoded = DecodedText(text)
    var budget = MatchBudget()
    return search_first(program, decoded, start, decoded.length, False, budget)


def caps_debug(raw: RawMatch) -> String:
    var out = String("")
    var count = len(raw.capture_spans) // 2
    for g in range(count):
        if g > 0:
            out += "|"
        out += "(" + String(raw.capture_spans[2 * g])
        out += "," + String(raw.capture_spans[2 * g + 1]) + ")"
    return out^


def assert_raw(
    found: Optional[RawMatch], start: Int, end: Int, caps: String
) raises:
    assert_equal(found.__bool__(), True)
    assert_equal(found.value().start, start)
    assert_equal(found.value().end, end)
    assert_equal(caps_debug(found.value()), caps)


def test_literal_class_dot_and_anchors() raises:
    assert_raw(first_raw("abc", "xabc"), 1, 4, "")
    var no_match = first_raw("abc", "ab")
    assert_equal(no_match.__bool__(), False)

    var program = compile_pattern(parse_pattern("abc", 0))
    var decoded = DecodedText("abc")
    var budget = MatchBudget()
    var at_zero = match_at(program, decoded, 0, 3, True, budget)
    assert_equal(at_zero.__bool__(), True)
    assert_equal(at_zero.value().end, 3)
    var at_one = match_at(program, decoded, 1, 3, False, budget)
    assert_equal(at_one.__bool__(), False)

    assert_raw(first_raw("[a-c]+", "xxabbc"), 2, 6, "")
    assert_raw(first_raw("[^a-c]+", "aaxyzb"), 2, 5, "")

    var newline_only = first_raw(".", "\n")
    assert_equal(newline_only.__bool__(), False)
    assert_raw(first_raw(".", "\n", DOTALL), 0, 1, "")

    var missing_anchor = first_raw("^a", "ba")
    assert_equal(missing_anchor.__bool__(), False)
    assert_raw(first_raw("(?m)^b", "a\nb"), 2, 3, "")
    assert_raw(first_raw("a$", "a\n"), 0, 1, "")
    assert_raw(first_raw("$", "a\n"), 1, 1, "")
    var end_string = first_raw("a\\Z", "a\n")
    assert_equal(end_string.__bool__(), False)
    assert_raw(first_raw("a\\Z", "a"), 0, 1, "")
    assert_raw(first_raw("\\Z", "a\n"), 2, 2, "")
    assert_raw(first_raw("\\bword\\b", "word word"), 0, 4, "")
    assert_raw(first_raw("\\B", "abc"), 1, 1, "")
    assert_raw(first_raw("(?a)\\B", "é"), 0, 0, "")
    assert_raw(first_raw("\\b", "é"), 0, 0, "")


def test_greedy_lazy_and_backtracking() raises:
    assert_raw(first_raw("a+ab", "aaab"), 0, 4, "")
    assert_raw(first_raw("(a+)(a+)", "aaa"), 0, 3, "(0,2)|(2,3)")
    assert_raw(first_raw("(a+?)(a+)", "aaa"), 0, 3, "(0,1)|(1,3)")
    assert_raw(first_raw("(a|ab)+", "abab"), 0, 1, "(0,1)")
    assert_raw(first_raw("(?:ab|a)+", "abab"), 0, 4, "")
    assert_raw(first_raw("(a*)*", "aaa"), 0, 3, "(3,3)")
    assert_raw(first_raw("(a?)+", "a"), 0, 1, "(1,1)")
    assert_raw(first_raw("(a|b)*", "abba"), 0, 4, "(3,4)")
    assert_raw(first_raw("((a)?b)+", "abb"), 0, 3, "(2,3)|(0,1)")
    assert_raw(first_raw("(a(b)?)+", "aba"), 0, 3, "(2,3)|(1,2)")
    assert_raw(first_raw("((a)|(b))+", "ab"), 0, 2, "(1,2)|(0,1)|(1,2)")

    var found = first_raw("((a)?b)+", "abb")
    assert_equal(found.__bool__(), True)
    assert_equal(found.value().lastindex, 1)


def test_backrefs_and_case_modes() raises:
    assert_raw(first_raw("(a)\\1", "aa"), 0, 2, "(0,1)")
    var mismatch = first_raw("(a)\\1", "ab")
    assert_equal(mismatch.__bool__(), False)
    assert_raw(first_raw("(?P<x>a)(?P=x)", "aa"), 0, 2, "(0,1)")
    assert_raw(first_raw("(?i)(k)\\1", "kK"), 0, 2, "(0,1)")
    assert_raw(first_raw("(?i)(σ)\\1", "σΣ"), 0, 2, "(0,1)")
    var long_s = first_raw("(?i)(s)\\1", "sſ")
    assert_equal(long_s.__bool__(), False)
    var final_sigma = first_raw("(?i)(σ)\\1", "σς")
    assert_equal(final_sigma.__bool__(), False)


def test_lookaround_and_nested_assertions() raises:
    assert_raw(first_raw("(?=(a+))a", "aaa"), 0, 1, "(0,3)")
    assert_raw(first_raw("(?!(a))b", "b"), 0, 1, "(-1,-1)")
    assert_raw(first_raw("(?<=(a)(b))c", "abc"), 2, 3, "(0,1)|(1,2)")
    assert_raw(first_raw("(?=(a(?=(b))))ab", "ab"), 0, 2, "(0,1)|(1,2)")
    assert_raw(first_raw("(?<=a(?=b))b", "ab"), 1, 2, "")
    assert_raw(first_raw("(?<!x(?=a))b", "ab"), 1, 2, "")
    assert_raw(first_raw("(?<=(?=a)a)b", "ab"), 1, 2, "")
    assert_raw(first_raw("(?<=ab)c", "abc"), 2, 3, "")
    assert_raw(first_raw("(?<!ab)c", "xbc"), 2, 3, "")
    var should_fail = first_raw("(?<!ab)c", "abc")
    assert_equal(should_fail.__bool__(), False)

    var found = first_raw("(?<=(a)(b))c", "abc")
    assert_equal(found.__bool__(), True)
    assert_equal(found.value().lastindex, 2)


def test_unicode_spans_and_regions() raises:
    var text = String("aé😀é")
    var decoded = DecodedText(text)
    assert_equal(decoded.length, 4)
    assert_equal(decoded.byte_length, 9)
    assert_equal(decoded.byte_offsets[0], 0)
    assert_equal(decoded.byte_offsets[1], 1)
    assert_equal(decoded.byte_offsets[2], 3)
    assert_equal(decoded.byte_offsets[3], 7)
    assert_equal(decoded.byte_offsets[4], 9)
    assert_equal(decoded.slice_codepoints(text, 2, 3), "😀")
    assert_equal(decoded.slice_codepoints(text, 1, 2), "é")

    assert_raw(first_raw("é+", "aé😀é"), 1, 2, "")
    assert_raw(first_raw("😀", "aé😀é"), 2, 3, "")
    assert_raw(first_raw("\\w+", "αβ-é"), 0, 2, "")
    assert_raw(first_raw("\\d", "٢"), 0, 1, "")
    assert_raw(first_raw("\\s", "\x1c"), 0, 1, "")
    assert_raw(first_raw("(?i)[a-z]+", "İıſKk"), 0, 5, "")
    assert_raw(first_raw("(?i)ß", "ẞ"), 0, 1, "")
    var ascii_word = first_raw("(?a)\\w", "é")
    assert_equal(ascii_word.__bool__(), False)
    var ascii_digit = first_raw("(?a)\\d", "٢")
    assert_equal(ascii_digit.__bool__(), False)

    var program = compile_pattern(parse_pattern("a+", 0))
    var long = DecodedText("aaaa")
    var budget = MatchBudget()
    var limited = search_first(program, long, 0, 2, False, budget)
    assert_equal(limited.__bool__(), True)
    assert_equal(limited.value().end, 2)
    var later = search_first(program, long, 2, 4, False, budget)
    assert_equal(later.__bool__(), True)
    assert_equal(later.value().start, 2)
    assert_equal(later.value().end, 4)

    var dollars = compile_pattern(parse_pattern("$", 0))
    var region_end = search_first(dollars, long, 0, 2, False, budget)
    assert_equal(region_end.__bool__(), True)
    assert_equal(region_end.value().start, 2)
    assert_equal(region_end.value().end, 2)
    var caret = compile_pattern(parse_pattern("^", 0))
    var shifted = search_first(caret, long, 1, 4, False, budget)
    assert_equal(shifted.__bool__(), False)

    var empty = compile_pattern(parse_pattern("", 0))
    var advanced = search_first(empty, long, 0, 4, True, budget)
    assert_equal(advanced.__bool__(), True)
    assert_equal(advanced.value().start, 1)
    assert_equal(advanced.value().end, 1)
    var alternative = compile_pattern(parse_pattern("|a", 0))
    var nonempty = search_first(alternative, long, 0, 4, True, budget)
    assert_equal(nonempty.__bool__(), True)
    assert_equal(nonempty.value().start, 0)
    assert_equal(nonempty.value().end, 1)


def test_budget_and_malformed_inputs() raises:
    var program = compile_pattern(parse_pattern("a+", 0))
    var text = repeat_ascii(97, 200)
    var decoded = DecodedText(text)
    var enough = MatchBudget(5000)
    var ok = search_first(program, decoded, 0, decoded.length, False, enough)
    assert_equal(ok.__bool__(), True)
    assert_equal(ok.value().end, 200)

    var small = MatchBudget(25)
    with assert_raises(contains="limit: match step budget exceeded"):
        _ = search_first(program, decoded, 0, decoded.length, False, small)
    var zero = MatchBudget(0)
    with assert_raises(contains="limit: match step budget exceeded"):
        _ = match_at(program, decoded, 0, decoded.length, False, zero)

    var safe = MatchBudget()
    var invalid_pos = match_at(program, decoded, -1, 10, False, safe)
    assert_equal(invalid_pos.__bool__(), False)
    var inverted = match_at(program, decoded, 5, 3, False, safe)
    assert_equal(inverted.__bool__(), False)
    var beyond = search_first(program, decoded, 300, 10, False, safe)
    assert_equal(beyond.__bool__(), False)

    with assert_raises(contains="match: invalid match span"):
        _ = decoded.slice_codepoints(text, 2, 1)
    with assert_raises(contains="match: invalid match span"):
        _ = decoded.slice_codepoints(text, -1, 4)
    with assert_raises(contains="match: invalid match span"):
        _ = decoded.slice_codepoints(text, 0, 201)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
