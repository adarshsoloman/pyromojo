"""Native value records used by the difflib port."""

from std.io import Writer


struct Match(Copyable, Movable, ImplicitlyCopyable, Equatable, Writable):
    """A contiguous equal region: ``a[a:a+size] == b[b:b+size]``."""

    var a: Int
    var b: Int
    var size: Int

    def __init__(out self, a: Int, b: Int, size: Int) raises:
        if a < 0 or b < 0 or size < 0:
            raise Error("match positions and size must be non-negative")
        self.a = a
        self.b = b
        self.size = size

    def __eq__(self, other: Self) -> Bool:
        return self.a == other.a and self.b == other.b and self.size == other.size

    def write_to[W: Writer](self, mut writer: W) raises:
        writer.write("Match(a=")
        writer.write(String(self.a))
        writer.write(", b=")
        writer.write(String(self.b))
        writer.write(", size=")
        writer.write(String(self.size))
        writer.write(")")

    def write_repr_to[W: Writer](self, mut writer: W) raises:
        self.write_to(writer)


struct Opcode(Copyable, Movable, ImplicitlyCopyable, Equatable, Writable):
    """One edit operation over half-open ranges in two sequences."""

    var tag: String
    var i1: Int
    var i2: Int
    var j1: Int
    var j2: Int

    def __init__(out self, tag: String, i1: Int, i2: Int, j1: Int, j2: Int) raises:
        if i1 < 0 or j1 < 0 or i2 < i1 or j2 < j1:
            raise Error("opcode ranges must be non-negative and ordered")
        if tag == "equal":
            if i2 - i1 != j2 - j1:
                raise Error("equal opcode must contain equally sized ranges")
        elif tag == "replace":
            if i1 == i2 or j1 == j2:
                raise Error("replace opcode must contain two non-empty ranges")
        elif tag == "delete":
            if i1 == i2 or j1 != j2:
                raise Error("delete opcode must remove only from the first range")
        elif tag == "insert":
            if i1 != i2 or j1 == j2:
                raise Error("insert opcode must add only to the second range")
        else:
            raise Error("unknown opcode tag")
        self.tag = tag
        self.i1 = i1
        self.i2 = i2
        self.j1 = j1
        self.j2 = j2

    def __eq__(self, other: Self) -> Bool:
        return (
            self.tag == other.tag
            and self.i1 == other.i1
            and self.i2 == other.i2
            and self.j1 == other.j1
            and self.j2 == other.j2
        )

    def write_to[W: Writer](self, mut writer: W) raises:
        writer.write("Opcode(tag='")
        writer.write(self.tag)
        writer.write("', i1=")
        writer.write(String(self.i1))
        writer.write(", i2=")
        writer.write(String(self.i2))
        writer.write(", j1=")
        writer.write(String(self.j1))
        writer.write(", j2=")
        writer.write(String(self.j2))
        writer.write(")")

    def write_repr_to[W: Writer](self, mut writer: W) raises:
        self.write_to(writer)
