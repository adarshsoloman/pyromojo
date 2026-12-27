"""Native security, resource-limit, and malformed-input tests for mojo_re."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_re.common import (
    MAX_GROUPS,
    MAX_MATCH_STEPS,
    MAX_NESTING_DEPTH,
    MAX_OUTPUT_BYTES,
    MAX_PATTERN_CODEPOINTS,
    MAX_REPEAT,
    checked_add,
    checked_mul,
    checked_output_add,
    checked_output_mul,
    validate_flags,
)
from mojo_re.compiler import (
    OP_ASSERT,
    OP_BACKREF,
    OP_CLASS,
    OP_FAIL,
    OP_JUMP,
    OP_LITERAL,
    OP_MATCH,
    OP_REPEAT_CHECK,
    OP_REPEAT_MARK,
    OP_SAVE_START,
    OP_SPLIT,
    AssertInfo,
    Instruction,
    Program,
    RepeatInfo,
    compile_pattern,
)
from mojo_re.engine import (
    DecodedText,
    MatchBudget,
    checked_working_add,
    match_at,
    search_first,
)
from mojo_re.parser import parse_pattern
from mojo_re.replacement import append_output

from test_support import repeat_ascii


def repeat_pairs(count: Int) -> String:
    var out = String("")
    var open_cp = Codepoint(UInt8(40))
    var close_cp = Codepoint(UInt8(41))
    for _ in range(count):
        out.append(open_cp)
        out.append(close_cp)
    return out^


def make_program(op: Int, arg1: Int, arg2: Int) -> Program:
    var program = Program()
    var instructions = List[Instruction]()
    instructions.append(Instruction(op, arg1, arg2))
    program.instructions = instructions^
    program.num_slots = 1
    program.last_slot = 0
    return program^


def test_limit_constants_and_checked_arithmetic() raises:
    assert_equal(MAX_PATTERN_CODEPOINTS, 1048576)
    assert_equal(MAX_GROUPS, 65535)
    assert_equal(MAX_NESTING_DEPTH, 256)
    assert_equal(MAX_MATCH_STEPS, 100000000)
    assert_equal(MAX_OUTPUT_BYTES, 1073741824)
    assert_equal(MAX_REPEAT, 4294967295)

    assert_equal(checked_add(0, 0), 0)
    assert_equal(checked_add(10, 20), 30)
    assert_equal(checked_mul(0, MAX_OUTPUT_BYTES), 0)
    assert_equal(checked_mul(1, MAX_OUTPUT_BYTES), MAX_OUTPUT_BYTES)
    assert_equal(checked_mul(3, 4), 12)
    with assert_raises(contains="value: negative integer"):
        _ = checked_add(-1, 1)
    with assert_raises(contains="value: negative integer"):
        _ = checked_mul(1, -1)
    with assert_raises(contains="size: integer addition overflow"):
        _ = checked_add(4611686018427387904, 1)
    with assert_raises(contains="size: integer multiplication overflow"):
        _ = checked_mul(4611686018427387904, 2)

    assert_equal(checked_output_add(0, 0), 0)
    assert_equal(checked_output_add(MAX_OUTPUT_BYTES - 1, 1), MAX_OUTPUT_BYTES)
    assert_equal(checked_output_mul(0, MAX_OUTPUT_BYTES), 0)
    assert_equal(checked_output_mul(MAX_OUTPUT_BYTES, 0), 0)
    assert_equal(checked_output_mul(1, MAX_OUTPUT_BYTES), MAX_OUTPUT_BYTES)
    with assert_raises(contains="size: output exceeds"):
        _ = checked_output_add(MAX_OUTPUT_BYTES, 1)
    with assert_raises(contains="size: output exceeds"):
        _ = checked_output_add(1, MAX_OUTPUT_BYTES)
    with assert_raises(contains="size: negative output size"):
        _ = checked_output_add(-1, 1)
    with assert_raises(contains="size: output exceeds"):
        _ = checked_output_mul(MAX_OUTPUT_BYTES, 2)
    with assert_raises(contains="size: output exceeds"):
        _ = checked_output_mul(2, MAX_OUTPUT_BYTES)
    with assert_raises(contains="size: negative output size"):
        _ = checked_output_mul(-1, 2)

    assert_equal(checked_working_add(MAX_OUTPUT_BYTES - 16, 16), MAX_OUTPUT_BYTES)
    with assert_raises(contains="size: decoded input working memory exceeds"):
        _ = checked_working_add(MAX_OUTPUT_BYTES - 15, 16)
    with assert_raises(contains="size: negative decoded input working memory"):
        _ = checked_working_add(-1, 1)

    var out = String("")
    var out_bytes = 0
    append_output(out, out_bytes, "ab")
    append_output(out, out_bytes, "é")
    assert_equal(out, "abé")
    assert_equal(out_bytes, 4)
    var capped = MAX_OUTPUT_BYTES
    with assert_raises(contains="size: output exceeds"):
        append_output(out, capped, "x")
    append_output(out, capped, "")
    assert_equal(capped, MAX_OUTPUT_BYTES)


def test_pattern_nesting_and_group_limits() raises:
    var ok = repeat_ascii(40, MAX_NESTING_DEPTH) + "a"
    ok += repeat_ascii(41, MAX_NESTING_DEPTH)
    var parsed = parse_pattern(ok, 0)
    assert_equal(parsed.groups, MAX_NESTING_DEPTH)
    var compiled = compile_pattern(parsed)
    assert_equal(compiled.groups, MAX_NESTING_DEPTH)

    var deep = repeat_ascii(40, MAX_NESTING_DEPTH + 1) + "a"
    deep += repeat_ascii(41, MAX_NESTING_DEPTH + 1)
    with assert_raises(contains="limit: pattern nesting depth exceeds 256"):
        _ = parse_pattern(deep, 0)

    var max_groups = parse_pattern(repeat_pairs(MAX_GROUPS), 0)
    assert_equal(max_groups.groups, MAX_GROUPS)
    with assert_raises(contains="limit: too many groups (limit 65535)"):
        _ = parse_pattern(repeat_pairs(MAX_GROUPS + 1), 0)


def test_quantifier_and_flag_boundaries() raises:
    var allowed = parse_pattern("a{4294967294}", 0)
    assert_equal(allowed.nodes[allowed.root].repeat_max, 4294967294)
    var allowed_max = parse_pattern("a{0,4294967294}", 0)
    assert_equal(allowed_max.nodes[allowed_max.root].repeat_max, 4294967294)
    with assert_raises(contains="limit: repetition number too large"):
        _ = parse_pattern("a{4294967295}", 0)
    with assert_raises(contains="limit: repetition number too large"):
        _ = parse_pattern("a{1,4294967295}", 0)
    with assert_raises(contains="limit: repetition number too large"):
        _ = parse_pattern("a{999999999999999999999}", 0)
    with assert_raises(contains="parse: min repeat greater than max repeat"):
        _ = parse_pattern("a{3,2}", 0)

    assert_equal(validate_flags(0), 32)
    assert_equal(validate_flags(256), 256)
    with assert_raises(contains="value: flags must be non-negative"):
        _ = validate_flags(-1)
    with assert_raises(contains="value: unsupported flag bits"):
        _ = validate_flags(1024)


def test_execution_budget_cannot_be_bypassed() raises:
    var program = compile_pattern(parse_pattern("(a|aa)+b", 0))
    var text = repeat_ascii(97, 28)
    var decoded = DecodedText(text)
    var budget = MatchBudget(2000)
    with assert_raises(contains="limit: match step budget exceeded"):
        _ = match_at(program, decoded, 0, decoded.length, False, budget)

    var scan = compile_pattern(parse_pattern("a", 0))
    var scan_text = DecodedText(repeat_ascii(98, 60) + "a")
    var scan_budget = MatchBudget(50)
    with assert_raises(contains="limit: match step budget exceeded"):
        _ = search_first(
            scan, scan_text, 0, scan_text.length, False, scan_budget
        )

    var assert_program = compile_pattern(parse_pattern("(?=(a+))a", 0))
    var assert_text = DecodedText(repeat_ascii(97, 100))
    var assert_budget = MatchBudget(40)
    with assert_raises(contains="limit: match step budget exceeded"):
        _ = search_first(
            assert_program,
            assert_text,
            0,
            assert_text.length,
            False,
            assert_budget,
        )

    var zero_budget = MatchBudget(0)
    var safe_program = compile_pattern(parse_pattern("a", 0))
    var safe_decoded = DecodedText("a")
    with assert_raises(contains="limit: match step budget exceeded"):
        _ = match_at(safe_program, safe_decoded, 0, 1, False, zero_budget)


def test_malformed_bytecode_protection() raises:
    var decoded = DecodedText("a")

    var bad_jump = make_program(OP_JUMP, 99, 0)
    var budget_one = MatchBudget(100)
    with assert_raises(contains="match: invalid bytecode instruction pointer"):
        _ = match_at(bad_jump, decoded, 0, 1, False, budget_one)

    var bad_split = Program()
    var split_instructions = List[Instruction]()
    split_instructions.append(Instruction(OP_SPLIT, 99, 0))
    split_instructions.append(Instruction(OP_FAIL, 0, 0))
    bad_split.instructions = split_instructions^
    bad_split.num_slots = 1
    bad_split.last_slot = 0
    var budget_split = MatchBudget(100)
    with assert_raises(contains="match: invalid bytecode instruction pointer"):
        _ = match_at(bad_split, decoded, 0, 1, False, budget_split)

    var unknown = make_program(999, 0, 0)
    var budget_unknown = MatchBudget(100)
    with assert_raises(contains="match: unknown VM opcode"):
        _ = match_at(unknown, decoded, 0, 1, False, budget_unknown)

    var bad_class = make_program(OP_CLASS, 0, 0)
    var budget_class = MatchBudget(100)
    with assert_raises(contains="match: invalid class index"):
        _ = match_at(bad_class, decoded, 0, 1, False, budget_class)

    var bad_slot = make_program(OP_SAVE_START, 9, 0)
    var budget_slot = MatchBudget(100)
    with assert_raises(contains="match: invalid VM slot index"):
        _ = match_at(bad_slot, decoded, 0, 1, False, budget_slot)

    var bad_backref = make_program(OP_BACKREF, 5, 0)
    var budget_backref = MatchBudget(100)
    with assert_raises(contains="match: invalid backreference index"):
        _ = match_at(bad_backref, decoded, 0, 1, False, budget_backref)

    var bad_repeat = make_program(OP_REPEAT_CHECK, 5, 0)
    var budget_repeat = MatchBudget(100)
    with assert_raises(contains="match: invalid repeat index"):
        _ = match_at(bad_repeat, decoded, 0, 1, False, budget_repeat)

    var bad_assert = make_program(OP_ASSERT, 5, 0)
    var budget_assert = MatchBudget(100)
    with assert_raises(contains="match: invalid assertion index"):
        _ = match_at(bad_assert, decoded, 0, 1, False, budget_assert)


def test_malformed_metadata_protection() raises:
    var decoded = DecodedText("a")

    var repeat_mark = Program()
    var mark_instructions = List[Instruction]()
    mark_instructions.append(Instruction(OP_REPEAT_MARK, 0, 0))
    mark_instructions.append(Instruction(OP_MATCH, 0, 0))
    repeat_mark.instructions = mark_instructions^
    var bad_mark_infos = List[RepeatInfo]()
    bad_mark_infos.append(RepeatInfo(9, 10, 0, 1, False))
    repeat_mark.repeats = bad_mark_infos^
    repeat_mark.num_slots = 1
    repeat_mark.last_slot = 0
    var mark_budget = MatchBudget(100)
    with assert_raises(contains="match: invalid VM slot index"):
        _ = match_at(repeat_mark, decoded, 0, 1, False, mark_budget)

    var repeat_check = Program()
    var check_instructions = List[Instruction]()
    check_instructions.append(Instruction(OP_REPEAT_CHECK, 0, 2))
    check_instructions.append(Instruction(OP_FAIL, 0, 0))
    check_instructions.append(Instruction(OP_MATCH, 0, 0))
    repeat_check.instructions = check_instructions^
    var bad_check_infos = List[RepeatInfo]()
    bad_check_infos.append(RepeatInfo(9, 10, 0, 1, False))
    repeat_check.repeats = bad_check_infos^
    repeat_check.num_slots = 1
    repeat_check.last_slot = 0
    var check_budget = MatchBudget(100)
    with assert_raises(contains="match: invalid VM slot index"):
        _ = match_at(repeat_check, decoded, 0, 1, False, check_budget)

    var backref_slots = Program()
    var backref_instructions = List[Instruction]()
    backref_instructions.append(Instruction(OP_BACKREF, 2, 0))
    backref_instructions.append(Instruction(OP_MATCH, 0, 0))
    backref_slots.instructions = backref_instructions^
    backref_slots.groups = 2
    backref_slots.num_slots = 1
    backref_slots.last_slot = 0
    var backref_budget = MatchBudget(100)
    with assert_raises(contains="match: invalid VM slot index"):
        _ = match_at(backref_slots, decoded, 0, 1, False, backref_budget)

    var bad_last = Program()
    var last_instructions = List[Instruction]()
    last_instructions.append(Instruction(OP_LITERAL, 97, 0))
    last_instructions.append(Instruction(OP_MATCH, 0, 0))
    bad_last.instructions = last_instructions^
    bad_last.num_slots = 1
    bad_last.last_slot = 5
    var last_budget = MatchBudget(100)
    with assert_raises(contains="match: invalid VM slot index"):
        _ = match_at(bad_last, decoded, 0, 1, False, last_budget)

    var bad_assert_width = Program()
    var assert_instructions = List[Instruction]()
    assert_instructions.append(Instruction(OP_ASSERT, 0, 0))
    assert_instructions.append(Instruction(OP_MATCH, 0, 0))
    assert_instructions.append(Instruction(OP_MATCH, 0, 0))
    bad_assert_width.instructions = assert_instructions^
    var assert_infos = List[AssertInfo]()
    assert_infos.append(AssertInfo(1, 2, -1, True, -5))
    bad_assert_width.asserts = assert_infos^
    bad_assert_width.num_slots = 1
    bad_assert_width.last_slot = 0
    var width_budget = MatchBudget(100)
    with assert_raises(contains="match: invalid assertion width"):
        _ = match_at(bad_assert_width, decoded, 0, 1, False, width_budget)

    var bad_assert_direction = Program()
    var direction_instructions = List[Instruction]()
    direction_instructions.append(Instruction(OP_ASSERT, 0, 0))
    direction_instructions.append(Instruction(OP_MATCH, 0, 0))
    direction_instructions.append(Instruction(OP_MATCH, 0, 0))
    bad_assert_direction.instructions = direction_instructions^
    var direction_infos = List[AssertInfo]()
    direction_infos.append(AssertInfo(1, 2, 0, True, 0))
    bad_assert_direction.asserts = direction_infos^
    bad_assert_direction.num_slots = 1
    bad_assert_direction.last_slot = 0
    var direction_budget = MatchBudget(100)
    with assert_raises(contains="match: invalid assertion direction"):
        _ = match_at(bad_assert_direction, decoded, 0, 1, False, direction_budget)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
