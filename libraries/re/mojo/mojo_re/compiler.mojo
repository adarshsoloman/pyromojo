"""Bytecode compiler for mojo_re flat AST arenas."""

from std.collections import List

from mojo_re.ast import (
    AK_BEGINNING,
    AK_BEGINNING_STRING,
    AK_BOUNDARY,
    AK_END,
    AK_END_STRING,
    AK_NON_BOUNDARY,
    NK_ANY,
    NK_ASSERT,
    NK_AT,
    NK_BRANCH,
    NK_CLASS,
    NK_CONCAT,
    NK_EMPTY,
    NK_GROUP,
    NK_GROUPREF,
    NK_LITERAL,
    NK_REPEAT,
    ClassDesc,
    Node,
    ParsedPattern,
    WIDTH_INFINITY,
)
from mojo_re.common import (
    ASCII,
    DOTALL,
    IGNORECASE,
    MAX_REPEAT,
    MULTILINE,
    compile_error,
    limit_error,
    parse_error,
)

# Instruction opcodes.
comptime OP_MATCH: Int = 0
comptime OP_FAIL: Int = 1
comptime OP_LITERAL: Int = 2
comptime OP_LITERAL_ICASE_UNI: Int = 3
comptime OP_LITERAL_ICASE_ASCII: Int = 4
comptime OP_ANY: Int = 5
comptime OP_ANY_ALL: Int = 6
comptime OP_CLASS: Int = 7
comptime OP_AT: Int = 8
comptime OP_JUMP: Int = 9
comptime OP_SPLIT: Int = 10
comptime OP_SAVE_START: Int = 11
comptime OP_SAVE_END: Int = 12
comptime OP_BACKREF: Int = 13
comptime OP_BACKREF_ICASE_UNI: Int = 14
comptime OP_BACKREF_ICASE_ASCII: Int = 15
comptime OP_REPEAT_BEGIN: Int = 16
comptime OP_REPEAT_CHECK: Int = 17
comptime OP_REPEAT_MARK: Int = 18
comptime OP_ASSERT: Int = 19

# Anchor kinds in compiled OP_AT instructions.
comptime AT_BEGINNING: Int = 0
comptime AT_END: Int = 1
comptime AT_BEGINNING_STRING: Int = 2
comptime AT_END_STRING: Int = 3
comptime AT_BOUNDARY: Int = 4
comptime AT_NON_BOUNDARY: Int = 5
comptime AT_BEGINNING_LINE: Int = 6
comptime AT_END_LINE: Int = 7


struct Instruction(Copyable, Movable):
    var op: Int
    var arg1: Int
    var arg2: Int

    def __init__(out self, op: Int, arg1: Int = 0, arg2: Int = 0):
        self.op = op
        self.arg1 = arg1
        self.arg2 = arg2

    def __copyinit__(out self, other: Self):
        self.op = other.op
        self.arg1 = other.arg1
        self.arg2 = other.arg2

    def __moveinit__(out self, deinit other: Self):
        self.op = other.op
        self.arg1 = other.arg1
        self.arg2 = other.arg2


struct CharClass(Copyable, Movable):
    var negated: Bool
    var ranges: List[Int]
    var categories: Int
    var ignorecase: Bool
    var ascii_mode: Bool

    def __init__(out self):
        self.negated = False
        self.ranges = List[Int]()
        self.categories = 0
        self.ignorecase = False
        self.ascii_mode = False

    def __copyinit__(out self, other: Self):
        self.negated = other.negated
        self.ranges = List[Int](copy=other.ranges)
        self.categories = other.categories
        self.ignorecase = other.ignorecase
        self.ascii_mode = other.ascii_mode

    def __moveinit__(out self, deinit other: Self):
        self.negated = other.negated
        self.ranges = other.ranges^
        self.categories = other.categories
        self.ignorecase = other.ignorecase
        self.ascii_mode = other.ascii_mode


struct RepeatInfo(Copyable, Movable):
    var count_slot: Int
    var start_slot: Int
    var min_rep: Int
    var max_rep: Int
    var lazy: Bool

    def __init__(
        out self,
        count_slot: Int,
        start_slot: Int,
        min_rep: Int,
        max_rep: Int,
        lazy: Bool,
    ):
        self.count_slot = count_slot
        self.start_slot = start_slot
        self.min_rep = min_rep
        self.max_rep = max_rep
        self.lazy = lazy

    def __copyinit__(out self, other: Self):
        self.count_slot = other.count_slot
        self.start_slot = other.start_slot
        self.min_rep = other.min_rep
        self.max_rep = other.max_rep
        self.lazy = other.lazy

    def __moveinit__(out self, deinit other: Self):
        self.count_slot = other.count_slot
        self.start_slot = other.start_slot
        self.min_rep = other.min_rep
        self.max_rep = other.max_rep
        self.lazy = other.lazy


struct AssertInfo(Copyable, Movable):
    var sub_start: Int
    var continue_pc: Int
    var direction: Int
    var positive: Bool
    var width: Int

    def __init__(
        out self,
        sub_start: Int,
        continue_pc: Int,
        direction: Int,
        positive: Bool,
        width: Int,
    ):
        self.sub_start = sub_start
        self.continue_pc = continue_pc
        self.direction = direction
        self.positive = positive
        self.width = width

    def __copyinit__(out self, other: Self):
        self.sub_start = other.sub_start
        self.continue_pc = other.continue_pc
        self.direction = other.direction
        self.positive = other.positive
        self.width = other.width

    def __moveinit__(out self, deinit other: Self):
        self.sub_start = other.sub_start
        self.continue_pc = other.continue_pc
        self.direction = other.direction
        self.positive = other.positive
        self.width = other.width


struct Program(Movable):
    var instructions: List[Instruction]
    var classes: List[CharClass]
    var repeats: List[RepeatInfo]
    var asserts: List[AssertInfo]
    var groups: Int
    var names: List[String]
    var flags: Int
    var num_slots: Int
    var last_slot: Int

    def __init__(out self):
        self.instructions = List[Instruction]()
        self.classes = List[CharClass]()
        self.repeats = List[RepeatInfo]()
        self.asserts = List[AssertInfo]()
        self.groups = 0
        self.names = List[String]()
        self.flags = 0
        self.num_slots = 0
        self.last_slot = 0


struct Compiler(Movable):
    var nodes: List[Node]
    var src_classes: List[ClassDesc]
    var instructions: List[Instruction]
    var classes: List[CharClass]
    var repeats: List[RepeatInfo]
    var asserts: List[AssertInfo]
    var groups: Int
    var names: List[String]
    var flags: Int
    var last_slot: Int
    var next_slot: Int

    def __init__(out self, parsed: ParsedPattern):
        self.nodes = parsed.nodes.copy()
        self.src_classes = parsed.classes.copy()
        self.instructions = List[Instruction]()
        self.classes = List[CharClass]()
        self.repeats = List[RepeatInfo]()
        self.asserts = List[AssertInfo]()
        self.groups = parsed.groups
        self.names = parsed.names.copy()
        self.flags = parsed.flags
        self.last_slot = 2 * parsed.groups
        self.next_slot = 2 * parsed.groups + 1
    def _emit(mut self, op: Int, arg1: Int = 0, arg2: Int = 0) -> Int:
        var idx = len(self.instructions)
        self.instructions.append(Instruction(op, arg1, arg2))
        return idx

    def _compile_node(mut self, id: Int) raises:
        var node = self.nodes[id].copy()
        var kind = node.kind
        var flags = node.flags
        if kind == NK_EMPTY:
            return
        if kind == NK_LITERAL:
            if (flags & IGNORECASE) != 0:
                if (flags & ASCII) != 0:
                    _ = self._emit(OP_LITERAL_ICASE_ASCII, node.value, 0)
                else:
                    _ = self._emit(OP_LITERAL_ICASE_UNI, node.value, 0)
            else:
                _ = self._emit(OP_LITERAL, node.value, 0)
            return
        if kind == NK_ANY:
            if (flags & DOTALL) != 0:
                _ = self._emit(OP_ANY_ALL, 0, 0)
            else:
                _ = self._emit(OP_ANY, 0, 0)
            return
        if kind == NK_CLASS:
            var desc = self.src_classes[node.value].copy()
            var cls = CharClass()
            cls.negated = desc.negated
            cls.ranges = List[Int](copy=desc.ranges)
            cls.categories = desc.categories
            cls.ignorecase = (flags & IGNORECASE) != 0
            cls.ascii_mode = (flags & ASCII) != 0
            self.classes.append(cls^)
            _ = self._emit(OP_CLASS, len(self.classes) - 1, 0)
            return
        if kind == NK_AT:
            var anchor = node.value
            var compiled = AT_NON_BOUNDARY
            if anchor == AK_BEGINNING:
                if (flags & MULTILINE) != 0:
                    compiled = AT_BEGINNING_LINE
                else:
                    compiled = AT_BEGINNING
            elif anchor == AK_END:
                if (flags & MULTILINE) != 0:
                    compiled = AT_END_LINE
                else:
                    compiled = AT_END
            elif anchor == AK_BEGINNING_STRING:
                compiled = AT_BEGINNING_STRING
            elif anchor == AK_END_STRING:
                compiled = AT_END_STRING
            elif anchor == AK_BOUNDARY:
                compiled = AT_BOUNDARY
            var ascii_mode = 0
            if (flags & ASCII) != 0:
                ascii_mode = 1
            _ = self._emit(OP_AT, compiled, ascii_mode)
            return
        if kind == NK_CONCAT:
            var child = node.first_child
            while child >= 0:
                self._compile_node(child)
                child = self.nodes[child].next_sibling
            return
        if kind == NK_BRANCH:
            var children = List[Int]()
            var child = node.first_child
            while child >= 0:
                children.append(child)
                child = self.nodes[child].next_sibling
            if len(children) == 0:
                return
            var jumps = List[Int]()
            for i in range(len(children) - 1):
                var split_pc = self._emit(OP_SPLIT, 0, 0)
                self._compile_node(children[i])
                var jmp_pc = self._emit(OP_JUMP, 0, 0)
                jumps.append(jmp_pc)
                self.instructions[split_pc].arg1 = len(self.instructions)
            self._compile_node(children[len(children) - 1])
            var end_pc = len(self.instructions)
            for j in jumps:
                self.instructions[j].arg1 = end_pc
            return
        if kind == NK_GROUP:
            var gid = node.value
            if gid > 0:
                var start_slot = 2 * (gid - 1)
                _ = self._emit(OP_SAVE_START, start_slot, gid)
                if node.first_child >= 0:
                    self._compile_node(node.first_child)
                _ = self._emit(OP_SAVE_END, start_slot + 1, gid)
            else:
                if node.first_child >= 0:
                    self._compile_node(node.first_child)
            return
        if kind == NK_REPEAT:
            var rid = len(self.repeats)
            var count_slot = self.next_slot
            var start_slot = self.next_slot + 1
            self.next_slot += 2
            self.repeats.append(
                RepeatInfo(
                    count_slot,
                    start_slot,
                    node.repeat_min,
                    node.repeat_max,
                    node.lazy,
                )
            )
            _ = self._emit(OP_REPEAT_BEGIN, rid, 0)
            var loop_pc = len(self.instructions)
            var check_pc = self._emit(OP_REPEAT_CHECK, rid, 0)
            _ = self._emit(OP_REPEAT_MARK, rid, 0)
            if node.first_child >= 0:
                self._compile_node(node.first_child)
            _ = self._emit(OP_JUMP, loop_pc, 0)
            var stop_pc = len(self.instructions)
            self.instructions[check_pc].arg2 = stop_pc
            return
        if kind == NK_GROUPREF:
            if (flags & IGNORECASE) != 0:
                if (flags & ASCII) != 0:
                    _ = self._emit(OP_BACKREF_ICASE_ASCII, node.value, 0)
                else:
                    _ = self._emit(OP_BACKREF_ICASE_UNI, node.value, 0)
            else:
                _ = self._emit(OP_BACKREF, node.value, 0)
            return
        if kind == NK_ASSERT:
            var direction = node.aux
            var positive = node.positive
            var width = 0
            if direction < 0:
                var body = node.first_child
                var lo = 0
                var hi = 0
                if body >= 0:
                    lo = self.nodes[body].min_width
                    hi = self.nodes[body].max_width
                if lo != hi or hi >= WIDTH_INFINITY:
                    parse_error("look-behind requires fixed-width pattern")
                width = lo
                if width > 100000000:
                    limit_error("look-behind too wide")
            var aidx = len(self.asserts)
            self.asserts.append(AssertInfo(0, 0, direction, positive, width))
            _ = self._emit(OP_ASSERT, aidx, 0)
            var sub_start = len(self.instructions)
            if node.first_child >= 0:
                self._compile_node(node.first_child)
            _ = self._emit(OP_MATCH, 0, 0)
            self.asserts[aidx].sub_start = sub_start
            self.asserts[aidx].continue_pc = len(self.instructions)
            return
        compile_error("unsupported AST node kind")

    def _validate(self) raises:
        if self.groups < 0:
            compile_error("invalid group count")
        if self.last_slot != 2 * self.groups:
            compile_error("invalid capture slot layout")
        if self.next_slot <= self.last_slot:
            compile_error("invalid capture slot layout")
        var count = len(self.instructions)
        for i in range(count):
            var ins = self.instructions[i].copy()
            if ins.op == OP_JUMP or ins.op == OP_SPLIT:
                if ins.arg1 < 0 or ins.arg1 >= count:
                    compile_error("invalid jump target")
            elif ins.op == OP_REPEAT_BEGIN or ins.op == OP_REPEAT_MARK:
                if ins.arg1 < 0 or ins.arg1 >= len(self.repeats):
                    compile_error("invalid repeat index")
            elif ins.op == OP_REPEAT_CHECK:
                if ins.arg1 < 0 or ins.arg1 >= len(self.repeats):
                    compile_error("invalid repeat index")
                if ins.arg2 < 0 or ins.arg2 >= count:
                    compile_error("invalid repeat stop target")
            elif ins.op == OP_ASSERT:
                if ins.arg1 < 0 or ins.arg1 >= len(self.asserts):
                    compile_error("invalid assertion index")
            elif ins.op == OP_CLASS:
                if ins.arg1 < 0 or ins.arg1 >= len(self.classes):
                    compile_error("invalid class index")
            elif ins.op == OP_SAVE_START or ins.op == OP_SAVE_END:
                if ins.arg1 < 0 or ins.arg1 >= self.next_slot:
                    compile_error("invalid capture slot")
            elif ins.op == OP_BACKREF or ins.op == OP_BACKREF_ICASE_UNI or ins.op == OP_BACKREF_ICASE_ASCII:
                if ins.arg1 < 1 or ins.arg1 > self.groups:
                    compile_error("invalid backreference index")
        for r in range(len(self.repeats)):
            var info = self.repeats[r].copy()
            if (
                info.count_slot <= self.last_slot
                or info.count_slot >= self.next_slot
                or info.start_slot <= self.last_slot
                or info.start_slot >= self.next_slot
                or info.count_slot == info.start_slot
            ):
                compile_error("invalid repeat slot")
            if (
                info.min_rep < 0
                or info.max_rep < info.min_rep
                or info.max_rep > MAX_REPEAT
            ):
                compile_error("invalid repeat bounds")
        for a in range(len(self.asserts)):
            var info = self.asserts[a].copy()
            if info.direction != 1 and info.direction != -1:
                compile_error("invalid assertion direction")
            if info.width < 0 or info.width > 100000000:
                compile_error("invalid assertion width")
            if info.direction == 1 and info.width != 0:
                compile_error("invalid assertion width")
            if info.sub_start < 0 or info.sub_start >= count:
                compile_error("invalid assertion subprogram")
            if info.continue_pc <= info.sub_start or info.continue_pc > count:
                compile_error("invalid assertion continuation")
            if self.instructions[info.continue_pc - 1].op != OP_MATCH:
                compile_error("invalid assertion termination")


def compile_pattern(parsed: ParsedPattern) raises -> Program:
    """Compile a ParsedPattern into a validated reusable Program."""
    var compiler = Compiler(parsed)
    compiler._compile_node(parsed.root)
    _ = compiler._emit(OP_MATCH, 0, 0)
    compiler._validate()
    var program = Program()
    program.instructions = compiler.instructions.copy()
    program.classes = compiler.classes.copy()
    program.repeats = compiler.repeats.copy()
    program.asserts = compiler.asserts.copy()
    program.groups = compiler.groups
    program.names = compiler.names.copy()
    program.flags = compiler.flags
    program.num_slots = compiler.next_slot
    program.last_slot = compiler.last_slot
    return program^
