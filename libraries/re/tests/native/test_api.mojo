"""Native tests for the mojo_re public API (Pattern, Match, functions)."""

from std.collections import List, Dict
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_re import (
    A,
    ASCII,
    DEBUG,
    DOTALL,
    I,
    IGNORECASE,
    L,
    LOCALE,
    M,
    MAX_GROUPS,
    MAX_MATCH_STEPS,
    MAX_NESTING_DEPTH,
    MAX_OUTPUT_BYTES,
    MAX_PATTERN_CODEPOINTS,
    MULTILINE,
    NOFLAG,
    S,
    T,
    TEMPLATE,
    U,
    UNICODE,
    VERBOSE,
    X,
    Match,
    Pattern,
    compile,
    escape,
    findall,
    finditer,
    fullmatch,
    match_prefix,
    search,
    split,
    sub,
    subn,
)
from mojo_re.unicode import append_codepoint

from test_support import (
    assert_span,
    findall_text,
    group_text,
    groups_text,
    optional_list_text,
    optional_text,
    spans_text,
)


def test_constants_and_compile_metadata() raises:
    assert_equal(NOFLAG, 0)
    assert_equal(TEMPLATE, 1)
    assert_equal(IGNORECASE, 2)
    assert_equal(LOCALE, 4)
    assert_equal(MULTILINE, 8)
    assert_equal(DOTALL, 16)
    assert_equal(UNICODE, 32)
    assert_equal(VERBOSE, 64)
    assert_equal(DEBUG, 128)
    assert_equal(ASCII, 256)
    assert_equal(T, 1)
    assert_equal(I, 2)
    assert_equal(L, 4)
    assert_equal(M, 8)
    assert_equal(S, 16)
    assert_equal(U, 32)
    assert_equal(X, 64)
    assert_equal(A, 256)
    assert_equal(MAX_PATTERN_CODEPOINTS, 1048576)
    assert_equal(MAX_GROUPS, 65535)
    assert_equal(MAX_NESTING_DEPTH, 256)
    assert_equal(MAX_MATCH_STEPS, 100000000)
    assert_equal(MAX_OUTPUT_BYTES, 1073741824)

    var p = compile("(?P<x>a+)(b)?")
    assert_equal(p.pattern, "(?P<x>a+)(b)?")
    assert_equal(p.flags, UNICODE)
    assert_equal(p.groups, 2)
    assert_equal(p.groupindex["x"], 1)
    var first = p.search("baa")
    assert_equal(first.__bool__(), True)
    assert_span(first.value(), 1, 3)
    assert_equal(group_text(first.value(), 0), "aa")
    assert_equal(group_text(first.value(), 1), "aa")
    assert_equal(group_text(first.value(), 2), "<none>")
    var second = p.fullmatch("aab")
    assert_equal(second.__bool__(), True)
    assert_span(second.value(), 0, 3)
    assert_equal(group_text(second.value(), 2), "b")

    var p_icase = compile("a", IGNORECASE)
    assert_equal(p_icase.flags, UNICODE | IGNORECASE)
    var p_ascii = compile("a", ASCII)
    assert_equal(p_ascii.flags, ASCII)
    var p_scoped = compile("(?i:a)b")
    assert_equal(p_scoped.flags, UNICODE)
    var p_verbose = compile("a b", VERBOSE)
    assert_equal(p_verbose.search("ab").__bool__(), True)
    var p_unicode_name = compile("(?P<α>a)")
    assert_equal(p_unicode_name.groupindex["α"], 1)

    with assert_raises(contains="value: LOCALE flag"):
        _ = compile("a", LOCALE)
    with assert_raises(contains="value: ASCII and UNICODE"):
        _ = compile("a", ASCII | UNICODE)
    with assert_raises(contains="value: unsupported flag bits"):
        _ = compile("a", 512)


def test_search_match_fullmatch_positions() raises:
    var found = search("abc", "xabc")
    assert_equal(found.__bool__(), True)
    assert_span(found.value(), 1, 4)
    assert_equal(group_text(found.value(), 0), "abc")
    assert_equal(found.value().pos, 0)
    assert_equal(found.value().endpos, 4)

    var missing = search("abc", "ab")
    assert_equal(missing.__bool__(), False)
    assert_equal(match_prefix("abc", "xabc").__bool__(), False)
    var prefix = match_prefix("abc", "abcx")
    assert_equal(prefix.__bool__(), True)
    assert_span(prefix.value(), 0, 3)

    var p = compile("b")
    assert_equal(p.match("ab").__bool__(), False)
    var at_one = p.match("ab", 1)
    assert_equal(at_one.__bool__(), True)
    assert_span(at_one.value(), 1, 2)
    assert_equal(at_one.value().pos, 1)
    assert_equal(at_one.value().endpos, 2)
    assert_equal(p.match("ab", 2).__bool__(), False)
    assert_equal(p.search("abc", 1, 2).__bool__(), True)
    assert_equal(p.search("abc", 2, 3).__bool__(), False)
    assert_equal(p.search("abc", 2, 1).__bool__(), False)

    assert_equal(fullmatch("a+", "aaa").__bool__(), True)
    assert_equal(fullmatch("a+", "aaab").__bool__(), False)

    var empty = compile("")
    var at_two = empty.search("abc", 2, 2)
    assert_equal(at_two.__bool__(), True)
    assert_span(at_two.value(), 2, 2)
    assert_equal(empty.search("abc", 2, 1).__bool__(), False)
    var clamped = empty.search("abc", 5, -1)
    assert_equal(clamped.__bool__(), True)
    assert_span(clamped.value(), 3, 3)
    assert_equal(clamped.value().pos, 3)
    assert_equal(clamped.value().endpos, 3)
    var clamped_low = empty.search("abc", -1, 10)
    assert_equal(clamped_low.__bool__(), True)
    assert_span(clamped_low.value(), 0, 0)
    assert_equal(clamped_low.value().pos, 0)
    assert_equal(clamped_low.value().endpos, 3)

    var caret = compile("^")
    assert_equal(caret.match("abc", 1).__bool__(), False)
    var start_only = caret.match("abc")
    assert_equal(start_only.__bool__(), True)
    assert_span(start_only.value(), 0, 0)


def test_findall_finditer_shapes() raises:
    var empty_rows = findall("", "ab")
    assert_equal(len(empty_rows), 3)
    assert_equal(findall_text(empty_rows), "[];[];[]")
    assert_equal(findall_text(findall("x*", "abxd")), "[];[];[x];[];[]")
    assert_equal(
        findall_text(findall("(a)(b)?", "a ab")), "[a,];[a,b]"
    )
    var rows = findall("a+", "aa b aaa")
    assert_equal(len(rows), 2)
    assert_equal(findall_text(rows), "[aa];[aaa]")

    var matches = finditer("|a", "a")
    assert_equal(len(matches), 3)
    assert_span(matches[0], 0, 0)
    assert_span(matches[1], 0, 1)
    assert_span(matches[2], 1, 1)

    var empties = finditer("", "ab")
    assert_equal(len(empties), 3)
    assert_span(empties[0], 0, 0)
    assert_span(empties[1], 1, 1)
    assert_span(empties[2], 2, 2)

    var p = compile("a*")
    var region = p.finditer("ba", 1, 2)
    assert_equal(len(region), 2)
    assert_span(region[0], 1, 2)
    assert_span(region[1], 2, 2)
    var restricted = p.findall("bab", 1, 2)
    assert_equal(findall_text(restricted), "[a];[]")


def test_split_sub_subn_and_templates() raises:
    assert_equal(optional_list_text(split(",", "a,b,c")), "a|b|c")
    assert_equal(optional_list_text(split(",", "a,b,c", 1)), "a|b,c")
    assert_equal(optional_list_text(split(",", "a,b,c", 2)), "a|b|c")
    assert_equal(optional_list_text(split(",", "a,b,c", -1)), "a,b,c")
    assert_equal(optional_list_text(split("", "ab")), "|a|b|")
    assert_equal(optional_list_text(split("(a)(b)?", "a")), "|a|<none>|")
    assert_equal(optional_list_text(split("x*", "ab")), "|a|b|")
    assert_equal(optional_list_text(split(",", "")), "")

    assert_equal(sub("a", "X", "banana", 2), "bXnXna")
    assert_equal(sub("a", "X", "banana", 0), "bXnXnX")
    assert_equal(sub("a", "X", "banana", -1), "banana")
    assert_equal(sub("a", "X", "banana"), "bXnXnX")
    assert_equal(sub("(a)(b)?", "<\\1|\\2>", "ab a"), "<a|b> <a|>")
    var counted = subn("a", "X", "banana", 2)
    assert_equal(counted[0], "bXnXna")
    assert_equal(counted[1], 2)
    var unlimited = subn("a", "X", "banana")
    assert_equal(unlimited[0], "bXnXnX")
    assert_equal(unlimited[1], 3)
    assert_equal(sub("x*", "-", "ab"), "-a-b-")
    assert_equal(sub("", "-", "ab"), "-a-b-")
    assert_equal(sub("(?P<α>a)", "\\g<α>😀", "a"), "a😀")
    assert_equal(sub("a", "\\&", "a"), "\\&")
    assert_equal(sub("a", "\\n", "a"), "\n")
    assert_equal(sub("a", "\\07", "a"), "\a")

    with assert_raises(contains="replacement: bad escape \\q"):
        _ = sub("a", "\\q", "a")
    with assert_raises(contains="replacement: invalid group reference 2"):
        _ = sub("(a)", "\\2", "a")
    with assert_raises(contains="replacement: unknown group name nope"):
        _ = sub("a", "\\g<nope>", "a")
    with assert_raises(contains="replacement: missing >, unterminated name"):
        _ = sub("a", "\\g<1", "a")
    with assert_raises(contains="replacement: invalid group reference 1"):
        _ = sub("a", "\\g<1>", "a")

    var expanded = search("(?P<x>a+)(b)?", "aab")
    assert_equal(expanded.__bool__(), True)
    assert_equal(expanded.value().expand("[\\g<x>|\\g<0>]"), "[aa|aab]")
    var unmatched = search("(a)(b)?", "a")
    assert_equal(unmatched.__bool__(), True)
    assert_equal(unmatched.value().expand("<\\1|\\2>"), "<a|>")
    with assert_raises(contains="replacement: bad escape"):
        _ = expanded.value().expand("\\x")


def test_match_accessors() raises:
    var found = search("(?P<x>a+)(b)?", "aab")
    assert_equal(found.__bool__(), True)
    assert_equal(group_text(found.value(), 0), "aab")
    assert_equal(group_text(found.value(), 1), "aa")
    assert_equal(group_text(found.value(), 2), "b")
    assert_equal(groups_text(found.value()), "aa|b")
    assert_equal(spans_text(found.value()), "(0,3)|(0,2)|(2,3)")
    assert_equal(found.value().start(1), 0)
    assert_equal(found.value().end(1), 2)
    var sp = found.value().span(2)
    assert_equal(sp[0], 2)
    assert_equal(sp[1], 3)
    assert_equal(found.value().regs()[2][0], 2)
    assert_equal(found.value().regs()[2][1], 3)
    assert_equal(found.value().lastindex, 2)
    assert_equal(optional_text(found.value().lastgroup), "<none>")
    assert_equal(found.value().pos, 0)
    assert_equal(found.value().endpos, 3)

    var d = found.value().groupdict()
    assert_equal(optional_text(d["x"]), "aa")
    assert_equal(optional_text(found.value().group_named("x")), "aa")
    with assert_raises(contains="value: no such group"):
        _ = found.value().group_named("nope")
    with assert_raises(contains="value: no such group"):
        _ = found.value().group(99)
    with assert_raises(contains="value: no such group"):
        _ = found.value().start(-1)
    with assert_raises(contains="value: no such group"):
        _ = found.value().end(9)
    with assert_raises(contains="value: no such group"):
        _ = found.value().span(9)

    var partial = search("(?P<x>a+)(b)?", "aa")
    assert_equal(partial.__bool__(), True)
    assert_equal(groups_text(partial.value()), "aa|<none>")
    assert_equal(spans_text(partial.value()), "(0,2)|(0,2)|(-1,-1)")
    assert_equal(partial.value().lastindex, 1)
    assert_equal(optional_text(partial.value().lastgroup), "x")
    assert_equal(partial.value().start(2), -1)
    assert_equal(partial.value().end(2), -1)
    var pspan = partial.value().span(2)
    assert_equal(pspan[0], -1)
    assert_equal(pspan[1], -1)

    var alt = search("(a)|(b)", "b")
    assert_equal(alt.__bool__(), True)
    assert_equal(groups_text(alt.value()), "<none>|b")
    assert_equal(alt.value().lastindex, 2)
    assert_equal(optional_text(alt.value().lastgroup), "<none>")

    var plain = search("a", "a")
    assert_equal(plain.__bool__(), True)
    assert_equal(plain.value().lastindex, -1)
    assert_equal(optional_text(plain.value().lastgroup), "<none>")
    assert_equal(len(plain.value().groups()), 0)
    assert_equal(len(plain.value().regs()), 1)


def test_group_named_empty_name_regression() raises:
    var unnamed = search("(a)", "a")
    assert_equal(unnamed.__bool__(), True)
    with assert_raises(contains="value: no such group"):
        _ = unnamed.value().group_named("")
    var mixed = search("(?P<x>a)(b)", "ab")
    assert_equal(mixed.__bool__(), True)
    assert_equal(optional_text(mixed.value().group_named("x")), "a")
    with assert_raises(contains="value: no such group"):
        _ = mixed.value().group_named("")


def test_escape_and_unicode() raises:
    var specials = "()[]{}?*+-|^$\\.&~# \t\n\r\v\f"
    var escaped = escape(specials)
    assert_equal(escaped.byte_length(), 48)
    var backslashes = 0
    for cp in escaped.codepoints():
        if Int(cp) == 92:
            backslashes += 1
    assert_equal(backslashes, 25)
    assert_equal(escape("abc"), "abc")
    assert_equal(escape("é😀"), "é😀")
    assert_equal(escape("a.b"), "a\\.b")
    assert_equal(escape("a b"), "a\\ b")
    assert_equal(escape("a\nb"), "a\\\nb")
    assert_equal(escape(""), "")

    var span_match = search("é+", "aé😀é")
    assert_equal(span_match.__bool__(), True)
    assert_span(span_match.value(), 1, 2)
    assert_equal(group_text(span_match.value(), 0), "é")
    var astral = search("😀", "aé😀é")
    assert_equal(astral.__bool__(), True)
    assert_span(astral.value(), 2, 3)
    assert_equal(group_text(astral.value(), 0), "😀")

    assert_equal(fullmatch("(?i)[a-z]+", "İıſKk").__bool__(), True)
    assert_equal(fullmatch("(?i)ß", "ẞ").__bool__(), True)
    assert_equal(fullmatch("(?a)\\w+", "abc_").__bool__(), True)
    assert_equal(fullmatch("(?a)\\w+", "é").__bool__(), False)
    assert_equal(fullmatch("\\w+", "αβ_").__bool__(), True)
    assert_equal(fullmatch("\\d+", "٢").__bool__(), True)
    assert_equal(fullmatch("\\s+", "\x1c").__bool__(), True)

    var named = search("(?P<α>a)(?P=α)", "aa")
    assert_equal(named.__bool__(), True)
    assert_span(named.value(), 0, 2)
    assert_equal(optional_text(named.value().group_named("α")), "a")


def test_flags_and_verbose() raises:
    assert_equal(search("(?x) a b # comment\n c", "abc").__bool__(), True)
    assert_equal(search("(?x)[ a]", " ").__bool__(), True)
    assert_equal(search("(?x)[ a]", "a").__bool__(), True)
    assert_equal(search("a(?#comment)b", "ab").__bool__(), True)

    var scoped = search("(?i:ab)c", "ABc")
    assert_equal(scoped.__bool__(), True)
    assert_equal(search("(?i:ab)c", "ABC").__bool__(), False)
    var negative_scoped = search("(?-i:a)b", "aB")
    assert_equal(negative_scoped.__bool__(), False)
    assert_equal(search("(?-i:a)b", "Ab").__bool__(), False)
    assert_equal(search("(?-i:a)b", "ab").__bool__(), True)

    assert_equal(search("(?m)^b", "a\nb").__bool__(), True)
    var multiline_span = search("(?m)^b", "a\nb")
    assert_equal(multiline_span.__bool__(), True)
    assert_span(multiline_span.value(), 2, 3)
    assert_equal(search("(?s).", "\n").__bool__(), True)
    assert_equal(fullmatch("(?a)\\d+", "٢").__bool__(), False)
    assert_equal(search("(?x)a\\ b", "a b").__bool__(), True)
    assert_equal(compile("a b", VERBOSE).search("ab").__bool__(), True)
    assert_equal(compile("\\w+", ASCII).search("é").__bool__(), False)

    var deferred = "(?>a)"
    with assert_raises(contains="value: unsupported atomic group"):
        _ = compile(deferred)
    with assert_raises(contains="value: unsupported possessive quantifier"):
        _ = compile("a++")
    with assert_raises(contains="value: unsupported \\N escape"):
        _ = compile("\\N{EM DASH}")


def test_nested_assertion_and_replacement_regressions() raises:
    var behind = search("(?<=a(?=b))b", "ab")
    assert_equal(behind.__bool__(), True)
    assert_span(behind.value(), 1, 2)
    var nested = search("(?=(a(?=(b))))ab", "ab")
    assert_equal(nested.__bool__(), True)
    assert_span(nested.value(), 0, 2)
    assert_equal(groups_text(nested.value()), "a|b")
    var complex_behind = search("(?<=(?=a)a)b", "ab")
    assert_equal(complex_behind.__bool__(), True)
    assert_span(complex_behind.value(), 1, 2)
    var negative = search("(?<!x(?=a))b", "ab")
    assert_equal(negative.__bool__(), True)
    assert_span(negative.value(), 1, 2)
    assert_equal(sub("a", "\\&", "a"), "\\&")
    assert_equal(sub("a", "\\é", "a"), "\\é")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
