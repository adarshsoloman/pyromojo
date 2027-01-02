"""Probe Mojo 1.2.0 ordering operators, Hashable/Set/Dict, and ImplicitlyCopyable."""

from std.collections import Dict, Optional, Set
from std.hash import Hashable


struct Key(Copyable, Movable, Equatable, Comparable, Hashable):
    var value: UInt32

    def __init__(out self, value: UInt32):
        self.value = value

    def __eq__(self, other: Self) -> Bool:
        return self.value == other.value

    def __lt__(self, other: Self) -> Bool:
        return self.value < other.value

    def __hash__(self) -> UInt:
        return UInt(self.value)


struct ScopedKey(Copyable, Movable, Equatable, Hashable):
    var value: UInt128
    var scope: Optional[String]

    def __init__(out self, value: UInt128, scope: Optional[String] = None):
        self.value = value
        self.scope = scope

    def __eq__(self, other: Self) -> Bool:
        return self.value == other.value and self.scope == other.scope

    def __hash__(self) -> UInt:
        return UInt(self.value & 0xFFFFFFFFFFFFFFFF)


struct ImplicitKey(ImplicitlyCopyable, Movable, Equatable, Hashable):
    var value: UInt32

    def __init__(out self, value: UInt32):
        self.value = value

    def __eq__(self, other: Self) -> Bool:
        return self.value == other.value

    def __hash__(self) -> UInt:
        return UInt(self.value)


def main() raises:
    var a = Key(1)
    var b = Key(2)
    print("ops:", a < b, a <= b, a > b, a >= b, a == b, a != b)
    var seen = Set[Key]()
    _ = seen.insert(a.copy())
    _ = seen.insert(b.copy())
    print("set_size:", len(seen))
    var table = Dict[Key, Int]()
    table[Key(5)] = 42
    print("dict_lookup:", table[Key(5)])

    var scoped = ScopedKey(UInt128(1), String("eth0"))
    var unscoped = ScopedKey(UInt128(1), None)
    print("scoped_eq:", scoped == unscoped, "scoped_neq_self:", ScopedKey(UInt128(1), String("eth0")) == scoped)
    var scoped_set = Set[ScopedKey]()
    _ = scoped_set.insert(scoped.copy())
    _ = scoped_set.insert(unscoped.copy())
    print("scoped_set_size:", len(scoped_set))

    var original = ImplicitKey(9)
    var implicit_copy = original
    implicit_copy.value = 10
    print("implicit_copy_independent:", original.value, implicit_copy.value)
