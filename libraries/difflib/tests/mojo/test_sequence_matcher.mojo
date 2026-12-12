"""Native tests for the difflib value records and SequenceMatcher core."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises, assert_true

from mojo_difflib import Match, Opcode, SequenceMatcher, no_junk


def assert_match(actual: Match, a: Int, b: Int, size: Int) raises:
    assert_equal(actual.a, a)
    assert_equal(actual.b, b)
    assert_equal(actual.size, size)


def assert_opcode(actual: Opcode, tag: String, i1: Int, i2: Int, j1: Int, j2: Int) raises:
    assert_equal(actual.tag, tag)
    assert_equal(actual.i1, i1)
    assert_equal(actual.i2, i2)
    assert_equal(actual.j1, j1)
    assert_equal(actual.j2, j2)


def assert_ratio(actual: Float64, expected: Float64, label: String = "") raises:
    assert_true(abs(actual - expected) < 1e-12, label)


def test_data_model() raises:
    var matching_block = Match(2, 4, 3)
    assert_equal(matching_block.a, 2)
    assert_equal(matching_block.b, 4)
    assert_equal(matching_block.size, 3)
    assert_true(matching_block == Match(2, 4, 3))
    with assert_raises(contains="non-negative"):
        _ = Match(-1, 0, 0)

    assert_opcode(Opcode("insert", 2, 2, 2, 3), "insert", 2, 2, 2, 3)
    assert_true(Opcode("equal", 1, 1, 1, 1) == Opcode("equal", 1, 1, 1, 1))
    with assert_raises(contains="ordered"):
        _ = Opcode("delete", 2, 1, 0, 0)
    with assert_raises(contains="remove only"):
        _ = Opcode("delete", 0, 1, 0, 1)
    with assert_raises(contains="add only"):
        _ = Opcode("insert", 0, 1, 0, 0)
    with assert_raises(contains="unknown"):
        _ = Opcode("move", 0, 1, 0, 1)


def test_empty_and_identical() raises:
    var empty = List[Int]()
    var matcher = SequenceMatcher(no_junk[Int], empty, empty)
    assert_equal(len(matcher.get_matching_blocks()), 1)
    assert_match(matcher.get_matching_blocks()[0], 0, 0, 0)
    assert_equal(len(matcher.get_opcodes()), 0)
    assert_equal(len(matcher.get_grouped_opcodes()), 0)
    assert_ratio(matcher.ratio(), 1.0)
    assert_ratio(matcher.quick_ratio(), 1.0)
    assert_ratio(matcher.real_quick_ratio(), 1.0)

    var a = List[Int]()
    a.append(1)
    a.append(2)
    a.append(3)
    var identical = SequenceMatcher(no_junk[Int], a, a)
    var blocks = identical.get_matching_blocks()
    assert_equal(len(blocks), 2)
    assert_match(blocks[0], 0, 0, 3)
    assert_match(blocks[1], 3, 3, 0)
    assert_equal(len(identical.get_grouped_opcodes()), 0)
    assert_ratio(identical.ratio(), 1.0)


def test_completely_different_and_prefix_replacement() raises:
    var a = List[Int]()
    a.append(1)
    a.append(2)
    var b = List[Int]()
    b.append(3)
    b.append(4)
    var matcher = SequenceMatcher(no_junk[Int], a, b)
    var blocks = matcher.get_matching_blocks()
    assert_equal(len(blocks), 1)
    assert_match(blocks[0], 2, 2, 0)
    var codes = matcher.get_opcodes()
    assert_equal(len(codes), 1)
    assert_opcode(codes[0], "replace", 0, 2, 0, 2)
    assert_ratio(matcher.ratio(), 0.0)
    assert_ratio(matcher.real_quick_ratio(), 1.0)

    var prefix_a = List[Int]()
    prefix_a.append(1)
    prefix_a.append(2)
    prefix_a.append(3)
    prefix_a.append(4)
    var prefix_b = List[Int]()
    prefix_b.append(1)
    prefix_b.append(2)
    prefix_b.append(9)
    prefix_b.append(4)
    var prefix = SequenceMatcher(no_junk[Int], prefix_a, prefix_b)
    var prefix_blocks = prefix.get_matching_blocks()
    assert_equal(len(prefix_blocks), 3)
    assert_match(prefix_blocks[0], 0, 0, 2)
    assert_match(prefix_blocks[1], 3, 3, 1)
    assert_match(prefix_blocks[2], 4, 4, 0)
    var prefix_codes = prefix.get_opcodes()
    assert_equal(len(prefix_codes), 3)
    assert_opcode(prefix_codes[0], "equal", 0, 2, 0, 2)
    assert_opcode(prefix_codes[1], "replace", 2, 3, 2, 3)
    assert_opcode(prefix_codes[2], "equal", 3, 4, 3, 4)
    assert_ratio(prefix.ratio(), 0.75)


def test_repeated_values_tie_breaking_and_junk() raises:
    var a = List[Int]()
    a.append(1)
    a.append(2)
    a.append(1)
    a.append(2)
    a.append(1)
    var b = List[Int]()
    b.append(1)
    b.append(1)
    b.append(2)
    b.append(1)
    var matcher = SequenceMatcher(no_junk[Int], a, b)
    var longest = matcher.find_longest_match()
    assert_match(longest, 0, 1, 3)
    var codes = matcher.get_opcodes()
    assert_equal(len(codes), 3)
    assert_opcode(codes[0], "insert", 0, 0, 0, 1)
    assert_opcode(codes[1], "equal", 0, 3, 1, 4)
    assert_opcode(codes[2], "delete", 3, 5, 4, 4)

    var spaced_a = List[String]()
    spaced_a.append(" ")
    spaced_a.append("a")
    spaced_a.append("b")
    spaced_a.append("c")
    spaced_a.append("d")
    var spaced_b = List[String]()
    spaced_b.append("a")
    spaced_b.append("b")
    spaced_b.append("c")
    spaced_b.append("d")
    spaced_b.append(" ")
    spaced_b.append("a")
    spaced_b.append("b")
    spaced_b.append("c")
    spaced_b.append("d")
    var plain = SequenceMatcher(no_junk[String], spaced_a, spaced_b)
    assert_match(plain.find_longest_match(), 0, 4, 5)

    var junk = String(" ")
    var with_junk = SequenceMatcher(
        lambda (value: String) -> Bool: value == junk, spaced_a, spaced_b
    )
    assert_match(with_junk.find_longest_match(), 1, 0, 4)
    var junk_blocks = with_junk.get_matching_blocks()
    assert_equal(len(junk_blocks), 2)
    assert_match(junk_blocks[0], 1, 0, 4)


def test_autojunk_thresholds_and_popular_extension() raises:
    var a = List[String]()
    a.append("x")
    var b199 = List[String]()
    b199.append("x")
    for index in range(198):
        b199.append("u" + String(index))
    var at_199 = SequenceMatcher(no_junk[String], a, b199)
    assert_equal(len(at_199.bpopular), 0)

    var b200_at_limit = List[String]()
    b200_at_limit.append("x")
    b200_at_limit.append("x")
    b200_at_limit.append("x")
    for index in range(197):
        b200_at_limit.append("v" + String(index))
    var at_limit = SequenceMatcher(no_junk[String], a, b200_at_limit)
    assert_equal(len(at_limit.bpopular), 0)

    var b200_over = List[String]()
    for _ in range(4):
        b200_over.append("x")
    for index in range(196):
        b200_over.append("w" + String(index))
    var over = SequenceMatcher(no_junk[String], a, b200_over)
    assert_equal(len(over.bpopular), 1)
    assert_equal(over.bpopular[0], String("x"))

    var disabled = SequenceMatcher(no_junk[String], a, b200_over, False)
    assert_equal(len(disabled.bpopular), 0)

    var junk_x = String("x")
    var junk_and_popular = SequenceMatcher(
        lambda (value: String) -> Bool: value == junk_x, a, b200_over
    )
    assert_equal(len(junk_and_popular.bjunk), 1)
    assert_equal(len(junk_and_popular.bpopular), 0)

    var extension_b = List[String]()
    for _ in range(4):
        extension_b.append("x")
    extension_b.append("anchor")
    for index in range(195):
        extension_b.append("z" + String(index))
    var extension_a = List[String]()
    extension_a.append("x")
    extension_a.append("anchor")
    var extension = SequenceMatcher(no_junk[String], extension_a, extension_b)
    assert_equal(len(extension.bpopular), 1)
    assert_match(extension.find_longest_match(), 0, 3, 2)


def test_callback_state_and_sequence_replacement() raises:
    var a = List[String]()
    a.append("x")
    a.append("q")
    a.append("a")
    var b = List[String]()
    b.append("x")
    b.append("r")
    b.append("a")
    var junk = String("q")
    var matcher = SequenceMatcher(
        lambda (value: String) -> Bool: value == junk, a, b, False
    )
    assert_equal(len(matcher.bjunk), 0)

    junk = "x"
    matcher.set_seq2(b)
    assert_equal(len(matcher.bjunk), 1)
    assert_equal(matcher.bjunk[0], String("x"))
    var blocks = matcher.get_matching_blocks()
    assert_match(blocks[0], 0, 0, 1)
    assert_match(blocks[1], 2, 2, 1)
    assert_match(blocks[2], 3, 3, 0)


def test_grouped_opcodes_and_zero_context() raises:
    var a = List[String]()
    a.append("a")
    a.append("b")
    a.append("c")
    a.append("d")
    var b = List[String]()
    b.append("a")
    b.append("x")
    b.append("c")
    b.append("d")
    var matcher = SequenceMatcher(no_junk[String], a, b)
    var groups = matcher.get_grouped_opcodes(1)
    assert_equal(len(groups), 1)
    assert_equal(len(groups[0]), 3)
    assert_opcode(groups[0][0], "equal", 0, 1, 0, 1)
    assert_opcode(groups[0][1], "replace", 1, 2, 1, 2)
    assert_opcode(groups[0][2], "equal", 2, 3, 2, 3)

    var zero_groups = matcher.get_grouped_opcodes(0)
    assert_equal(len(zero_groups), 1)
    assert_equal(len(zero_groups[0]), 3)
    assert_opcode(zero_groups[0][0], "equal", 1, 1, 1, 1)
    assert_opcode(zero_groups[0][1], "replace", 1, 2, 1, 2)
    assert_opcode(zero_groups[0][2], "equal", 2, 2, 2, 2)

    # A very large context is "unlimited"; it must not overflow n + n and
    # split equal spans or produce out-of-range opcodes.
    var huge_groups = matcher.get_grouped_opcodes(4611686018427387904)
    assert_equal(len(huge_groups), 1)
    assert_equal(len(huge_groups[0]), 3)
    assert_opcode(huge_groups[0][0], "equal", 0, 1, 0, 1)
    assert_opcode(huge_groups[0][1], "replace", 1, 2, 1, 2)
    assert_opcode(huge_groups[0][2], "equal", 2, 4, 2, 4)

    with assert_raises(contains="context size"):
        _ = matcher.get_grouped_opcodes(-1)


def test_ratio_bounds_and_duplicates() raises:
    var a = List[String]()
    a.append("t")
    a.append("i")
    a.append("d")
    a.append("e")
    var b = List[String]()
    b.append("d")
    b.append("i")
    b.append("e")
    b.append("t")
    var forward = SequenceMatcher(no_junk[String], a, b)
    assert_ratio(forward.ratio(), 0.25)
    var backward = SequenceMatcher(no_junk[String], b, a)
    assert_ratio(backward.ratio(), 0.5)

    var repeated_a = List[Int]()
    repeated_a.append(1)
    repeated_a.append(1)
    repeated_a.append(1)
    var repeated_b = List[Int]()
    repeated_b.append(1)
    repeated_b.append(1)
    var repeated = SequenceMatcher(no_junk[Int], repeated_a, repeated_b)
    assert_ratio(repeated.ratio(), 0.8)
    assert_ratio(repeated.quick_ratio(), 0.8)
    assert_ratio(repeated.real_quick_ratio(), 0.8)
    assert_true(repeated.real_quick_ratio() >= repeated.quick_ratio())
    assert_true(repeated.quick_ratio() >= repeated.ratio())


def test_setters_and_cache_invalidation() raises:
    var a = List[String]()
    a.append("a")
    a.append("b")
    var b = List[String]()
    b.append("a")
    b.append("x")
    var matcher = SequenceMatcher(no_junk[String], a, b)
    assert_ratio(matcher.ratio(), 0.5, "initial ratio")
    assert_equal(len(matcher.get_opcodes()), 2)

    var replacement = List[String]()
    replacement.append("a")
    replacement.append("x")
    matcher.set_seq1(replacement)
    assert_ratio(matcher.ratio(), 1.0, "after set_seq1")
    assert_equal(len(matcher.get_opcodes()), 1)

    var new_b = List[String]()
    new_b.append("a")
    new_b.append("x")
    matcher.set_seq2(new_b)
    assert_ratio(matcher.ratio(), 1.0, "after set_seq2")
    assert_equal(len(matcher.get_matching_blocks()), 2)

    var third_a = List[String]()
    third_a.append("z")
    var third_b = List[String]()
    third_b.append("q")
    matcher.set_seqs(third_a, third_b)
    assert_ratio(matcher.ratio(), 0.0, "after set_seqs")
    assert_equal(len(matcher.get_opcodes()), 1)

    # quick_ratio() reads the cached b frequencies, so set_seq2 must rebuild
    # them; these assertions fail if the frequency cache goes stale.
    var ones = List[Int]()
    ones.append(1)
    ones.append(1)
    var twos = List[Int]()
    twos.append(2)
    twos.append(2)
    var quick = SequenceMatcher(no_junk[Int], ones, twos)
    assert_ratio(quick.quick_ratio(), 0.0, "initial quick ratio")
    quick.set_seq2(ones)
    assert_ratio(quick.quick_ratio(), 1.0, "quick ratio after set_seq2")
    quick.set_seq1(twos)
    assert_ratio(quick.quick_ratio(), 0.0, "quick ratio after set_seq1")


def test_find_longest_match_bounds() raises:
    var a = List[Int]()
    a.append(1)
    a.append(2)
    a.append(3)
    var b = List[Int]()
    b.append(0)
    b.append(2)
    b.append(3)
    var matcher = SequenceMatcher(no_junk[Int], a, b)
    assert_match(matcher.find_longest_match(0, 3, 0, 3), 1, 1, 2)
    assert_match(matcher.find_longest_match(0, 1, 0, 3), 0, 0, 0)
    with assert_raises(contains="ordered"):
        _ = matcher.find_longest_match(2, 1, 0, 3)
    with assert_raises(contains="exceed"):
        _ = matcher.find_longest_match(0, 4, 0, 3)
    with assert_raises(contains="non-negative"):
        _ = matcher.find_longest_match(-1, 3, 0, 3)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
