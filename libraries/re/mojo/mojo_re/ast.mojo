"""Flat AST arena and metadata for mojo_re."""

from std.collections import List, Dict


# Node kinds.
comptime NK_EMPTY: Int = 0
comptime NK_LITERAL: Int = 1
comptime NK_ANY: Int = 2
comptime NK_CLASS: Int = 3
comptime NK_BRANCH: Int = 4
comptime NK_CONCAT: Int = 5
comptime NK_GROUP: Int = 6
comptime NK_REPEAT: Int = 7
comptime NK_ASSERT: Int = 8
comptime NK_AT: Int = 9
comptime NK_GROUPREF: Int = 10

# Anchor kinds stored in Node.value for NK_AT.
comptime AK_BEGINNING: Int = 0
comptime AK_END: Int = 1
comptime AK_BEGINNING_STRING: Int = 2
comptime AK_END_STRING: Int = 3
comptime AK_BOUNDARY: Int = 4
comptime AK_NON_BOUNDARY: Int = 5

comptime WIDTH_INFINITY: Int = 1000000000


def capped_add(a: Int, b: Int) -> Int:
    if a >= WIDTH_INFINITY or b >= WIDTH_INFINITY:
        return WIDTH_INFINITY
    var total = a + b
    if total >= WIDTH_INFINITY:
        return WIDTH_INFINITY
    return total


def capped_mul(a: Int, b: Int) -> Int:
    if a == 0 or b == 0:
        return 0
    if a >= WIDTH_INFINITY or b >= WIDTH_INFINITY:
        return WIDTH_INFINITY
    if a > WIDTH_INFINITY // b:
        return WIDTH_INFINITY
    var total = a * b
    if total >= WIDTH_INFINITY:
        return WIDTH_INFINITY
    return total


struct Node(Copyable, Movable):
    var kind: Int
    var value: Int
    var flags: Int
    var first_child: Int
    var next_sibling: Int
    var repeat_min: Int
    var repeat_max: Int
    var lazy: Bool
    var aux: Int
    var positive: Bool
    var min_width: Int
    var max_width: Int

    def __init__(
        out self,
        kind: Int,
        value: Int = 0,
        flags: Int = 0,
        aux: Int = 0,
        positive: Bool = False,
        repeat_min: Int = 0,
        repeat_max: Int = 0,
        lazy: Bool = False,
        min_width: Int = 0,
        max_width: Int = 0,
        first_child: Int = -1,
        next_sibling: Int = -1,
    ):
        self.kind = kind
        self.value = value
        self.flags = flags
        self.first_child = first_child
        self.next_sibling = next_sibling
        self.repeat_min = repeat_min
        self.repeat_max = repeat_max
        self.lazy = lazy
        self.aux = aux
        self.positive = positive
        self.min_width = min_width
        self.max_width = max_width

    def __copyinit__(out self, other: Self):
        self.kind = other.kind
        self.value = other.value
        self.flags = other.flags
        self.first_child = other.first_child
        self.next_sibling = other.next_sibling
        self.repeat_min = other.repeat_min
        self.repeat_max = other.repeat_max
        self.lazy = other.lazy
        self.aux = other.aux
        self.positive = other.positive
        self.min_width = other.min_width
        self.max_width = other.max_width

    def __moveinit__(out self, deinit other: Self):
        self.kind = other.kind
        self.value = other.value
        self.flags = other.flags
        self.first_child = other.first_child
        self.next_sibling = other.next_sibling
        self.repeat_min = other.repeat_min
        self.repeat_max = other.repeat_max
        self.lazy = other.lazy
        self.aux = other.aux
        self.positive = other.positive
        self.min_width = other.min_width
        self.max_width = other.max_width


struct ClassDesc(Copyable, Movable):
    var negated: Bool
    var ranges: List[Int]
    var categories: Int

    def __init__(out self):
        self.negated = False
        self.ranges = List[Int]()
        self.categories = 0

    def __copyinit__(out self, other: Self):
        self.negated = other.negated
        self.ranges = List[Int](copy=other.ranges)
        self.categories = other.categories

    def __moveinit__(out self, deinit other: Self):
        self.negated = other.negated
        self.ranges = other.ranges^
        self.categories = other.categories


struct ParsedPattern(Movable):
    var nodes: List[Node]
    var root: Int
    var classes: List[ClassDesc]
    var groups: Int
    var names: List[String]
    var groupindex: Dict[String, Int]
    var flags: Int

    def __init__(out self):
        self.nodes = List[Node]()
        self.root = -1
        self.classes = List[ClassDesc]()
        self.groups = 0
        self.names = List[String]()
        self.groupindex = Dict[String, Int]()
        self.flags = 0
