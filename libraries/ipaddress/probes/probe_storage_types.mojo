"""Probe Mojo 1.2.0 storage, value semantics, comparisons and collection sorting."""

from std.collections import List
from std.utils import StaticTuple


struct SmallAddr(Copyable, Movable, Equatable, Comparable):
    var value: UInt32

    def __init__(out self, value: UInt32):
        self.value = value

    def __eq__(self, other: Self) -> Bool:
        return self.value == other.value

    def __lt__(self, other: Self) -> Bool:
        return self.value < other.value


struct FamilyStruct(Copyable, Movable):
    var version: Int
    var addr: UInt128
    var prefix: Int

    def __init__(out self, version: Int, addr: UInt128, prefix: Int):
        self.version = version
        self.addr = addr
        self.prefix = prefix


def main():
    # StaticTuple fixed storage.
    var st = StaticTuple[UInt8, 4](192, 168, 1, 10)
    print("static_tuple:", st[0], st[1], st[2], st[3], "len:", len(st))

    var copied = st
    copied[0] = 10
    print("tuple_copy_independent:", st[0], copied[0])

    # Fixed 16-byte buffer in a StaticTuple.
    var buf = StaticTuple[UInt8, 16]()
    buf[0] = 0xAB
    buf[15] = 0xCD
    print("static_buffer:", buf[0], buf[15], "len:", len(buf))

    # List of structs; comparison-based manual ordering probe.
    var items = List[SmallAddr](capacity=4)
    items.append(SmallAddr(30))
    items.append(SmallAddr(10))
    items.append(SmallAddr(20))
    print("equal:", SmallAddr(10) == SmallAddr(10), "less:", SmallAddr(10) < SmallAddr(20))

    # Manual insertion sort over a List[SmallAddr].
    var index = 1
    while index < len(items):
        var current = items[index].copy()
        var position = index - 1
        while position >= 0 and items[position] > current:
            items[position + 1] = items[position].copy()
            position -= 1
        items[position + 1] = current.copy()
        index += 1
    print("sorted:", items[0].value, items[1].value, items[2].value)

    # Struct copy semantics and nested struct.
    var family = FamilyStruct(6, UInt128(1), 64)
    var family_copy = family.copy()
    family_copy.prefix = 48
    print(
        "struct_copy:",
        family.prefix,
        family_copy.prefix,
        "addr_eq:",
        family.addr == family_copy.addr,
    )

    # List of UInt8 from owned bytes.
    var bytes_list = List[UInt8](capacity=16)
    for i in range(16):
        bytes_list.append(UInt8(i))
    print("bytes_len:", len(bytes_list), "last:", bytes_list[15])

    # Iteration over a range and while loops.
    var total = 0
    var i = 0
    while i < 4:
        total += i
        i += 1
    print("while_total:", total)

    # Empty StaticTuple and default initialization.
    var zeros = StaticTuple[UInt64, 2](0, 0)
    print("zeros:", zeros[0], zeros[1])

    # Conditional copy vs move semantics.
    var moved = family_copy^
    print("moved_prefix:", moved.prefix)
