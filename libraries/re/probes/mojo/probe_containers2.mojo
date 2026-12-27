"""Reconnaissance probe: Dict iteration, List ops, integer conversions."""

from std.collections import List, Dict


def main() raises:
    var d = Dict[String, Int]()
    d["a"] = 1
    d["b"] = 2
    for k in d.keys():
        print("key:", k, "val:", d[k])
    print("keys len:", len(d))

    var lst = List[Int]()
    lst.append(10)
    lst.append(20)
    lst.append(30)
    lst.insert(1, 15)
    print("after insert:", lst[0], lst[1], lst[2], lst[3])
    var popped = lst.pop()
    print("popped:", popped, "len:", len(lst))
    var popped_idx = lst.pop(0)
    print("popped index 0:", popped_idx, "len:", len(lst))

    # checked integer narrowing via explicit range validation
    var n = Int(4294967295)
    print("large int:", n)
    var small = UInt8(200)
    print("small:", Int(small))
    var maybe = Int(300)
    if maybe <= 255:
        var narrowed = UInt8(maybe)
        print("narrowed:", Int(narrowed))
