"""Probe Mojo 1.2.0 iterator protocol (__iter__/__next__/StopIteration) and __contains__."""


struct Counter(Copyable, Movable):
    var current: Int
    var limit: Int

    def __init__(out self, limit: Int):
        self.current = 0
        self.limit = limit

    def __iter__(self) -> Self:
        return self.copy()

    def __next__(mut self) raises -> Int:
        if self.current >= self.limit:
            raise StopIteration()
        var value = self.current
        self.current += 1
        return value


struct Membership(Copyable, Movable):
    var limit: Int

    def __init__(out self, limit: Int):
        self.limit = limit

    def __contains__(self, value: Int) -> Bool:
        return value >= 0 and value < self.limit


def main():
    var total = 0
    for item in Counter(4):
        total += item
    print("for_total:", total)

    var empty_total = 0
    for item in Counter(0):
        empty_total += item
    print("empty_for_total:", empty_total)

    var membership = Membership(10)
    print("contains_in:", 5 in membership, "contains_out:", 15 in membership)
