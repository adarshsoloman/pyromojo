"""Probe constructor overloads by argument type, properties and equality."""

from std.collections import List


struct Parseable(Copyable, Movable, Equatable):
    var value: UInt32

    def __init__(out self, text: String) raises:
        if text.byte_length() == 0:
            raise Error("value: empty")
        self.value = UInt32(Int(text))

    def __init__(out self, value: UInt32):
        self.value = value

    def __init__(out self, packed: Span[UInt8, _]) raises:
        if len(packed) != 4:
            raise Error("length: packed IPv4 address must be 4 bytes")
        self.value = (
            (UInt32(packed[0]) << 24)
            | (UInt32(packed[1]) << 16)
            | (UInt32(packed[2]) << 8)
            | UInt32(packed[3])
        )

    def __eq__(self, other: Self) -> Bool:
        return self.value == other.value

    def to_int(self) -> UInt32:
        return self.value

    def version(self) -> Int:
        return 4

    def is_unspecified(self) -> Bool:
        return self.value == 0


def main() raises:
    var from_text = Parseable("10")
    var from_int = Parseable(UInt32(10))
    var buffer = List[UInt8](capacity=4)
    buffer.append(0)
    buffer.append(0)
    buffer.append(0)
    buffer.append(10)
    var from_packed = Parseable(Span(buffer))
    print(
        "overloads_equal:",
        from_text == from_int,
        from_text == from_packed,
        from_text.to_int(),
        from_text.version(),
        "unspecified:",
        Parseable("0").is_unspecified(),
    )

    try:
        var ignored = Parseable("")
        print("empty_unexpected:", ignored.to_int())
    except e:
        print("empty_error:", String(e))

    var bad = List[UInt8](capacity=3)
    bad.append(1)
    bad.append(2)
    bad.append(3)
    try:
        var ignored2 = Parseable(Span(bad))
        print("bad_len_unexpected:", ignored2.to_int())
    except e:
        print("bad_len_error:", String(e))
