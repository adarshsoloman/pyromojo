"""Native tests for the regex parser and flat AST construction."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_re.ast import (
    NK_BRANCH,
    NK_CLASS,
    NK_CONCAT,
    NK_GROUP,
    NK_LITERAL,
    NK_REPEAT,
    ParsedPattern,
)
from mojo_re.common import (
    ASCII,
    CAT_DIGIT,
    CAT_SPACE,
    IGNORECASE,
    MAX_REPEAT,
    UNICODE,
    VERBOSE,
)
from mojo_re.parser import parse_pattern


def literal_values(parsed: ParsedPattern) -> List[Int]:
    var out = List[Int]()
    for i in range(len(parsed.nodes)):
        if parsed.nodes[i].kind == NK_LITERAL:
            out.append(parsed.nodes[i].value)
    return out^


def test_basic_metadata() raises:
    var p = parse_pattern("(a)(?P<x>b)?", 0)
    assert_equal(p.groups, 2)
    assert_equal(p.names[0], "")
    assert_equal(p.names[1], "")
    assert_equal(p.names[2], "x")
    assert_equal(p.groupindex["x"], 2)
    assert_equal(p.flags, UNICODE)

    var p_ascii = parse_pattern("(?a)(a)", 0)
    assert_equal(p_ascii.flags, ASCII)
    assert_equal(p_ascii.groups, 1)

    var p_inline = parse_pattern("(?i)a", 0)
    assert_equal(p_inline.flags, UNICODE | IGNORECASE)
    assert_equal(p_inline.nodes[p_inline.root].flags, IGNORECASE)

    var p_scoped = parse_pattern("(?i:a)b", 0)
    assert_equal(p_scoped.flags, UNICODE)
    assert_equal(p_scoped.nodes[p_scoped.root].kind, NK_CONCAT)
    var group_id = p_scoped.nodes[p_scoped.root].first_child
    assert_equal(p_scoped.nodes[group_id].kind, NK_GROUP)
    assert_equal(p_scoped.nodes[group_id].value, 0)
    var inner_id = p_scoped.nodes[group_id].first_child
    assert_equal(p_scoped.nodes[inner_id].flags & IGNORECASE, IGNORECASE)
    var outer_id = p_scoped.nodes[group_id].next_sibling
    assert_equal(p_scoped.nodes[outer_id].flags & IGNORECASE, 0)


def test_precedence_and_shapes() raises:
    var concat = parse_pattern("ab", 0)
    assert_equal(concat.nodes[concat.root].kind, NK_CONCAT)
    var a_id = concat.nodes[concat.root].first_child
    var b_id = concat.nodes[a_id].next_sibling
    assert_equal(concat.nodes[a_id].kind, NK_LITERAL)
    assert_equal(concat.nodes[a_id].value, 97)
    assert_equal(concat.nodes[b_id].value, 98)

    var branch = parse_pattern("a|bc", 0)
    assert_equal(branch.nodes[branch.root].kind, NK_BRANCH)
    var left = branch.nodes[branch.root].first_child
    var right = branch.nodes[left].next_sibling
    assert_equal(branch.nodes[left].kind, NK_LITERAL)
    assert_equal(branch.nodes[right].kind, NK_CONCAT)
    var rb = branch.nodes[right].first_child
    assert_equal(branch.nodes[rb].value, 98)
    assert_equal(branch.nodes[branch.nodes[rb].next_sibling].value, 99)

    var noncap = parse_pattern("(?:a)", 0)
    assert_equal(noncap.nodes[noncap.root].kind, NK_GROUP)
    assert_equal(noncap.nodes[noncap.root].value, 0)
    var cap = parse_pattern("(a)", 0)
    assert_equal(cap.nodes[cap.root].kind, NK_GROUP)
    assert_equal(cap.nodes[cap.root].value, 1)

    var lazy = parse_pattern("a+?", 0)
    assert_equal(lazy.nodes[lazy.root].kind, NK_REPEAT)
    assert_equal(lazy.nodes[lazy.root].repeat_min, 1)
    assert_equal(lazy.nodes[lazy.root].repeat_max, MAX_REPEAT)
    assert_equal(lazy.nodes[lazy.root].lazy, True)

    var braces = parse_pattern("a{,2}", 0)
    assert_equal(braces.nodes[braces.root].kind, NK_REPEAT)
    assert_equal(braces.nodes[braces.root].repeat_min, 0)
    assert_equal(braces.nodes[braces.root].repeat_max, 2)
    assert_equal(braces.nodes[braces.root].lazy, False)

    var literal_braces = parse_pattern("a{}", 0)
    var vals = literal_values(literal_braces)
    assert_equal(len(vals), 3)
    assert_equal(vals[0], 97)
    assert_equal(vals[1], 123)
    assert_equal(vals[2], 125)

    var open_brace = parse_pattern("a{2", 0)
    var open_vals = literal_values(open_brace)
    assert_equal(len(open_vals), 3)
    assert_equal(open_vals[1], 123)
    assert_equal(open_vals[2], 50)

    var empty_repeat = parse_pattern("a{,}", 0)
    assert_equal(empty_repeat.nodes[empty_repeat.root].kind, NK_REPEAT)
    assert_equal(empty_repeat.nodes[empty_repeat.root].repeat_min, 0)
    assert_equal(empty_repeat.nodes[empty_repeat.root].repeat_max, MAX_REPEAT)


def test_escapes_and_classes() raises:
    var esc = parse_pattern("\\x41\\u00e9\\U0001F600\\101\\0", 0)
    var vals = literal_values(esc)
    assert_equal(len(vals), 5)
    assert_equal(vals[0], 65)
    assert_equal(vals[1], 233)
    assert_equal(vals[2], 128512)
    assert_equal(vals[3], 65)
    assert_equal(vals[4], 0)

    var cls = parse_pattern("[^\\dA-Z\\s]", 0)
    assert_equal(cls.nodes[cls.root].kind, NK_CLASS)
    var desc = cls.classes[cls.nodes[cls.root].value].copy()
    assert_equal(desc.negated, True)
    assert_equal(desc.categories, CAT_DIGIT | CAT_SPACE)
    assert_equal(len(desc.ranges), 2)
    assert_equal(desc.ranges[0], 65)
    assert_equal(desc.ranges[1], 90)

    var backspace = parse_pattern("[\\b]", 0)
    var bdesc = backspace.classes[backspace.nodes[backspace.root].value].copy()
    assert_equal(bdesc.categories, 0)
    assert_equal(bdesc.ranges[0], 8)
    assert_equal(bdesc.ranges[1], 8)

    var dash = parse_pattern("[a-]+", 0)
    assert_equal(dash.nodes[dash.root].kind, NK_REPEAT)
    var class_id = dash.nodes[dash.root].first_child
    var ddesc = dash.classes[dash.nodes[class_id].value].copy()
    assert_equal(len(ddesc.ranges), 4)
    assert_equal(ddesc.ranges[0], 97)
    assert_equal(ddesc.ranges[1], 97)
    assert_equal(ddesc.ranges[2], 45)
    assert_equal(ddesc.ranges[3], 45)

    var literal_close = parse_pattern("[]]", 0)
    var ldesc = literal_close.classes[
        literal_close.nodes[literal_close.root].value
    ].copy()
    assert_equal(ldesc.ranges[0], 93)


def test_verbose_and_inline_flags() raises:
    var p = parse_pattern("(?x) a b # comment\n c", 0)
    var vals = literal_values(p)
    assert_equal(len(vals), 3)
    assert_equal(vals[0], 97)
    assert_equal(vals[1], 98)
    assert_equal(vals[2], 99)
    assert_equal(p.flags, UNICODE | VERBOSE)

    var scoped = parse_pattern("(?x:a b)(?-x: c)", 0)
    var inner = scoped.nodes[scoped.root].first_child
    assert_equal(scoped.nodes[inner].flags & VERBOSE, VERBOSE)
    var second = scoped.nodes[inner].next_sibling
    assert_equal(scoped.nodes[second].flags & VERBOSE, 0)

    var neg = parse_pattern("(?-i:a)b", IGNORECASE)
    var group_node = neg.nodes[neg.root].first_child
    var inner_lit = neg.nodes[group_node].first_child
    var outer_lit = neg.nodes[group_node].next_sibling
    assert_equal(neg.nodes[inner_lit].flags & IGNORECASE, 0)
    assert_equal(neg.nodes[outer_lit].flags & IGNORECASE, IGNORECASE)


def test_syntax_errors() raises:
    with assert_raises(contains="parse: bad escape \\q"):
        _ = parse_pattern("\\q", 0)
    with assert_raises(contains="parse: bad escape (end of pattern)"):
        _ = parse_pattern("\\", 0)
    with assert_raises(contains="parse: invalid group reference 1"):
        _ = parse_pattern("\\1", 0)
    with assert_raises(contains="parse: invalid group reference 2"):
        _ = parse_pattern("(a)\\2", 0)
    with assert_raises(contains="parse: cannot refer to an open group"):
        _ = parse_pattern("(a\\1)", 0)
    with assert_raises(contains="parse: unknown group name y"):
        _ = parse_pattern("(?P=y)", 0)
    with assert_raises(contains="parse: redefinition of group name x"):
        _ = parse_pattern("(?P<x>a)(?P<x>b)", 0)
    with assert_raises(contains="parse: bad character in group name"):
        _ = parse_pattern("(?P<1>a)", 0)
    with assert_raises(contains="parse: bad character in group name"):
        _ = parse_pattern("(?P<😀>a)", 0)
    with assert_raises(contains="parse: unterminated character set"):
        _ = parse_pattern("[", 0)
    with assert_raises(contains="parse: bad character range"):
        _ = parse_pattern("[z-a]", 0)
    with assert_raises(contains="parse: bad character range"):
        _ = parse_pattern("[a-\\d]", 0)
    with assert_raises(contains="parse: bad escape \\B"):
        _ = parse_pattern("[\\B]", 0)
    with assert_raises(contains="parse: octal escape value outside of range"):
        _ = parse_pattern("[\\400]", 0)
    with assert_raises(contains="parse: multiple repeat"):
        _ = parse_pattern("a**", 0)
    with assert_raises(contains="parse: nothing to repeat"):
        _ = parse_pattern("*a", 0)
    with assert_raises(contains="parse: missing -, : or )"):
        _ = parse_pattern("(?i", 0)
    with assert_raises(contains="parse: unknown extension"):
        _ = parse_pattern("(?z)", 0)
    with assert_raises(contains="parse: global flags not at the start"):
        _ = parse_pattern("a(?i)b", 0)
    with assert_raises(contains="parse: bad inline flags"):
        _ = parse_pattern("(?i-i:a)", 0)
    with assert_raises(contains="parse: missing ), unterminated comment"):
        _ = parse_pattern("(?#abc", 0)
    with assert_raises(contains="parse: missing group name"):
        _ = parse_pattern("(?P<>a)", 0)
    with assert_raises(contains="parse: missing >, unterminated name"):
        _ = parse_pattern("(?P<x", 0)
    with assert_raises(contains="parse: min repeat greater than max repeat"):
        _ = parse_pattern("a{2,1}", 0)
    with assert_raises(contains="limit: repetition number too large"):
        _ = parse_pattern("a{4294967295}", 0)
    with assert_raises(contains="limit: repetition number too large"):
        _ = parse_pattern("a{999999999999}", 0)


def test_deferred_syntax_and_flag_validation() raises:
    with assert_raises(contains="value: unsupported \\N escape"):
        _ = parse_pattern("\\N{LATIN SMALL LETTER A}", 0)
    with assert_raises(contains="value: unsupported atomic group"):
        _ = parse_pattern("(?>a)", 0)
    with assert_raises(contains="value: unsupported possessive quantifier"):
        _ = parse_pattern("a++", 0)
    with assert_raises(contains="value: unsupported possessive quantifier"):
        _ = parse_pattern("a*+", 0)
    with assert_raises(contains="value: unsupported possessive quantifier"):
        _ = parse_pattern("a?+", 0)
    with assert_raises(contains="value: unsupported conditional group"):
        _ = parse_pattern("(?(1)a|b)", 0)
    with assert_raises(contains="value: LOCALE inline flag"):
        _ = parse_pattern("(?L)", 0)
    with assert_raises(contains="value: unsupported TEMPLATE inline flag"):
        _ = parse_pattern("(?t)", 0)

    with assert_raises(contains="value: LOCALE flag"):
        _ = parse_pattern("a", 4)
    with assert_raises(contains="value: unsupported TEMPLATE flag"):
        _ = parse_pattern("a", 1)
    with assert_raises(contains="value: unsupported DEBUG flag"):
        _ = parse_pattern("a", 128)
    with assert_raises(contains="value: unsupported flag bits"):
        _ = parse_pattern("a", 512)
    with assert_raises(contains="value: ASCII and UNICODE flags are incompatible"):
        _ = parse_pattern("a", ASCII | UNICODE)
    with assert_raises(contains="value: flags must be non-negative"):
        _ = parse_pattern("a", -1)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
