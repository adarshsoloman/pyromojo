"""Reconnaissance probe: Mojo 1.2.0 containers, structs, flat arenas."""

from std.collections import List, Dict, Set


struct Node(Movable):
    var kind: Int
    var value: Int
    var first_child: Int
    var next_sibling: Int

    def __init__(out self, kind: Int, value: Int):
        self.kind = kind
        self.value = value
        self.first_child = -1
        self.next_sibling = -1


struct Box(Movable):
    var present: Bool
    var value: Int

    def __init__(out self, present: Bool, value: Int):
        self.present = present
        self.value = value


def main() raises:
    var lst = List[Int]()
    lst.append(1)
    lst.append(2)
    print("list:", lst[0], lst[1], "len:", len(lst))

    var d = Dict[String, Int]()
    d["a"] = 1
    print("dict a:", d["a"], "contains:", "a" in d)

    var s = Set[Int]()
    s.add(3)
    print("set contains 3:", 3 in s)

    # flat arena: parent/child via indices (recursive types are not Deinitable)
    var arena = List[Node]()
    arena.append(Node(1, 10))
    arena.append(Node(2, 20))
    arena[0].first_child = 1
    print("arena parent child:", arena[arena[0].first_child].value)

    var b = Box(True, 7)
    print("box:", b.present, b.value)
