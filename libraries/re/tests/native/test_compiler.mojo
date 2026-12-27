"""Native tests for bytecode compilation and program validation."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_re.ast import (
    NK_GROUPREF,
    Node,
    ParsedPattern,
)
from mojo_re.common import (
    ASCII,
    IGNORECASE,
    MAX_REPEAT,
    UNICODE,
)
from mojo_re.compiler import (
    AT_BEGINNING,
    AT_BEGINNING_LINE,
    AT_END,
    AT_END_LINE,
    OP_ANY,
    OP_ANY_ALL,
    OP_ASSERT,
    OP_AT,
    OP_BACKREF,
    OP_BACKREF_ICASE_ASCII,
    OP_BACKREF_ICASE_UNI,
    OP_CLASS,
    OP_FAIL,
    OP_JUMP,
    OP_LITERAL,
    OP_MATCH,
    OP_REPEAT_BEGIN,
    OP_REPEAT_CHECK,
    OP_REPEAT_MARK,
    OP_SAVE_END,
    OP_SAVE_START,
    AssertInfo,
    Compiler,
    Instruction,
    Program,
    RepeatInfo,
    compile_pattern,
)
from mojo_re.parser import parse_pattern


def has_op(program: Program, op: Int) -> Bool:
    for i in range(len(program.instructions)):
        if program.instructions[i].op == op:
            return True
    return False


def at_kinds(program: Program) -> List[Int]:
    var out = List[Int]()
    for i in range(len(program.instructions)):
        if program.instructions[i].op == OP_AT:
            out.append(program.instructions[i].arg1)
    return out^


def assert_opcodes(program: Program, expected: List[Int]) raises:
    assert_equal(len(program.instructions), len(expected))
    for i in range(len(expected)):
        assert_equal(program.instructions[i].op, expected[i])


def test_program_structure_and_metadata() raises:
    var parsed = parse_pattern("(a)(?P<x>b)?", IGNORECASE)
    var prog = compile_pattern(parsed)
    assert_equal(prog.groups, 2)
    assert_equal(prog.flags, UNICODE | IGNORECASE)
    assert_equal(prog.names[2], "x")
    assert_equal(prog.last_slot, 4)
    assert_equal(len(prog.repeats), 1)
    assert_equal(prog.repeats[0].count_slot, 5)
    assert_equal(prog.repeats[0].start_slot, 6)
    assert_equal(prog.num_slots, 7)
    assert_equal(has_op(prog, OP_SAVE_START), True)
    assert_equal(has_op(prog, OP_SAVE_END), True)
    assert_equal(has_op(prog, OP_LITERAL), False)
    assert_equal(prog.instructions[len(prog.instructions) - 1].op, OP_MATCH)


def test_empty_and_anchors() raises:
    var empty = compile_pattern(parse_pattern("", 0))
    var expected = List[Int]()
    expected.append(OP_MATCH)
    assert_opcodes(empty, expected)

    var anchored = compile_pattern(parse_pattern("^a$", 0))
    var kinds = at_kinds(anchored)
    assert_equal(len(kinds), 2)
    assert_equal(kinds[0], AT_BEGINNING)
    assert_equal(kinds[1], AT_END)

    var multiline = compile_pattern(parse_pattern("(?m)^a$", 0))
    var mkinds = at_kinds(multiline)
    assert_equal(mkinds[0], AT_BEGINNING_LINE)
    assert_equal(mkinds[1], AT_END_LINE)

    var dot = compile_pattern(parse_pattern(".", 0))
    assert_equal(has_op(dot, OP_ANY), True)
    assert_equal(has_op(dot, OP_ANY_ALL), False)
    var dotall = compile_pattern(parse_pattern("(?s).", 0))
    assert_equal(has_op(dotall, OP_ANY), False)
    assert_equal(has_op(dotall, OP_ANY_ALL), True)


def test_classes_and_backrefs() raises:
    var plain = compile_pattern(parse_pattern("[a-z]+", 0))
    assert_equal(len(plain.classes), 1)
    var pdesc = plain.classes[0].copy()
    assert_equal(pdesc.ignorecase, False)
    assert_equal(pdesc.ascii_mode, False)
    assert_equal(pdesc.ranges[0], 97)
    assert_equal(pdesc.ranges[1], 122)

    var icase = compile_pattern(parse_pattern("[a-z]+", IGNORECASE))
    var idesc = icase.classes[0].copy()
    assert_equal(idesc.ignorecase, True)
    var ascii_cls = compile_pattern(parse_pattern("[a-z]+", ASCII))
    var adesc = ascii_cls.classes[0].copy()
    assert_equal(adesc.ascii_mode, True)
    assert_equal(has_op(ascii_cls, OP_CLASS), True)

    var backref = compile_pattern(parse_pattern("(?P<x>a)(?P=x)", 0))
    assert_equal(has_op(backref, OP_BACKREF), True)
    var ibackref = compile_pattern(parse_pattern("(?i)(a)\\1", 0))
    assert_equal(has_op(ibackref, OP_BACKREF_ICASE_UNI), True)
    var abackref = compile_pattern(parse_pattern("(?ai)(a)\\1", 0))
    assert_equal(has_op(abackref, OP_BACKREF_ICASE_ASCII), True)


def test_repeat_bytecode_targets() raises:
    var prog = compile_pattern(parse_pattern("a{2,3}", 0))
    assert_equal(len(prog.repeats), 1)
    var info = prog.repeats[0].copy()
    assert_equal(info.min_rep, 2)
    assert_equal(info.max_rep, 3)
    assert_equal(info.lazy, False)
    assert_equal(info.count_slot, 1)
    assert_equal(info.start_slot, 2)
    assert_equal(prog.num_slots, 3)
    var expected = List[Int]()
    expected.append(OP_REPEAT_BEGIN)
    expected.append(OP_REPEAT_CHECK)
    expected.append(OP_REPEAT_MARK)
    expected.append(OP_LITERAL)
    expected.append(OP_JUMP)
    expected.append(OP_MATCH)
    assert_opcodes(prog, expected)
    assert_equal(prog.instructions[1].arg2, 5)
    assert_equal(prog.instructions[4].arg1, 1)

    var lazy = compile_pattern(parse_pattern("a*?", 0))
    assert_equal(lazy.repeats[0].lazy, True)
    assert_equal(lazy.repeats[0].min_rep, 0)
    assert_equal(lazy.repeats[0].max_rep, MAX_REPEAT)


def test_assert_indices_and_lookbehind() raises:
    var nested = compile_pattern(parse_pattern("(?=(a(?=(b))))ab", 0))
    assert_equal(len(nested.asserts), 2)
    assert_equal(nested.asserts[0].direction, 1)
    assert_equal(nested.asserts[0].positive, True)
    assert_equal(nested.asserts[1].direction, 1)
    assert_equal(nested.asserts[1].positive, True)
    assert_equal(nested.asserts[0].sub_start < nested.asserts[1].sub_start, True)
    var indices = List[Int]()
    for i in range(len(nested.instructions)):
        if nested.instructions[i].op == OP_ASSERT:
            indices.append(nested.instructions[i].arg1)
    assert_equal(len(indices), 2)
    assert_equal(indices[0], 0)
    assert_equal(indices[1], 1)

    var behind = compile_pattern(parse_pattern("(?<=ab)c", 0))
    var binfo = behind.asserts[0].copy()
    assert_equal(binfo.direction, -1)
    assert_equal(binfo.positive, True)
    assert_equal(binfo.width, 2)

    var neg_behind = compile_pattern(parse_pattern("(?<!ab)c", 0))
    var ninfo = neg_behind.asserts[0].copy()
    assert_equal(ninfo.direction, -1)
    assert_equal(ninfo.positive, False)
    assert_equal(ninfo.width, 2)

    var zero = compile_pattern(parse_pattern("(?<=)b", 0))
    assert_equal(zero.asserts[0].width, 0)

    var variable = parse_pattern("(?<=a*)b", 0)
    with assert_raises(contains="parse: look-behind requires fixed-width pattern"):
        _ = compile_pattern(variable)
    var variable_alt = parse_pattern("(?<=a|ab)c", 0)
    with assert_raises(contains="parse: look-behind requires fixed-width pattern"):
        _ = compile_pattern(variable_alt)


def test_malformed_metadata_validation() raises:
    var parsed_repeat = parse_pattern("a", 0)
    var repeat_compiler = Compiler(parsed_repeat)
    repeat_compiler.instructions.append(Instruction(OP_MATCH, 0, 0))
    repeat_compiler.repeats.append(RepeatInfo(9, 10, 0, 1, False))
    with assert_raises(contains="compile: invalid repeat slot"):
        repeat_compiler._validate()

    var parsed_assert = parse_pattern("a", 0)
    var assert_compiler = Compiler(parsed_assert)
    assert_compiler.instructions.append(Instruction(OP_ASSERT, 0, 0))
    assert_compiler.instructions.append(Instruction(OP_FAIL, 0, 0))
    assert_compiler.instructions.append(Instruction(OP_MATCH, 0, 0))
    assert_compiler.asserts.append(AssertInfo(1, 2, 1, True, 0))
    with assert_raises(contains="compile: invalid assertion termination"):
        assert_compiler._validate()


def test_invalid_ast_handling() raises:
    var unknown = ParsedPattern()
    unknown.nodes.append(Node(999))
    unknown.root = 0
    with assert_raises(contains="compile: unsupported AST node kind"):
        _ = compile_pattern(unknown)

    var bad_ref = ParsedPattern()
    bad_ref.nodes.append(Node(NK_GROUPREF, value=2))
    bad_ref.root = 0
    bad_ref.groups = 1
    with assert_raises(contains="compile: invalid backreference index"):
        _ = compile_pattern(bad_ref)

    var zero_ref = ParsedPattern()
    zero_ref.nodes.append(Node(NK_GROUPREF, value=0))
    zero_ref.root = 0
    zero_ref.groups = 1
    with assert_raises(contains="compile: invalid backreference index"):
        _ = compile_pattern(zero_ref)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
