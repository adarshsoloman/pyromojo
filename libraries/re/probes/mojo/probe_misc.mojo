"""Reconnaissance probe: recursion depth, dict order, Optional of struct."""

from std.collections import List, Dict


struct Result(Movable):
    var found: Bool
    var start: Int
    var end: Int

    def __init__(out self, found: Bool, start: Int, end: Int):
        self.found = found
        self.start = start
        self.end = end


def depth(n: Int) -> Int:
    if n <= 0:
        return 0
    return 1 + depth(n - 1)


def maybe_find(ok: Bool) -> Optional[Result]:
    if ok:
        return Result(True, 1, 2)
    return None


def main() raises:
    print("depth 5000:", depth(5000))

    var d = Dict[String, Int]()
    for i in range(6):
        d["k" + String(i)] = i
    for k in d.keys():
        print("dict order:", k)

    var r = maybe_find(True)
    print("optional true:", r.__bool__(), r.value().start)
    var n = maybe_find(False)
    print("optional false:", n.__bool__())

    var results = List[Result]()
    results.append(Result(True, 0, 3))
    print("list struct:", results[0].end)
