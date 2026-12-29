"""Phase 1 feasibility probe: arbitrary byte buffers and span views.

Verifies that List[UInt8]/Span[UInt8] can carry all 256 byte values without
Unicode conversion, support slicing/copying/mutable views, and support the
nibble arithmetic needed by hexadecimal/base64 codecs.
"""

from std.collections import List


def byte_sum(data: Span[UInt8, _]) -> Int:
    var total = 0
    for byte in data:
        total += Int(byte)
    return total


def first_byte(data: Span[UInt8, _]) -> Int:
    return Int(data[0])


def main() raises:
    var buffer = List[UInt8](capacity=256)
    for index in range(256):
        buffer.append(UInt8(index))
    print("len:", len(buffer), "first:", Int(buffer[0]), "last:", Int(buffer[255]))
    print("sum:", byte_sum(Span(buffer)), "first_fn:", first_byte(Span(buffer)))

    var slice = buffer[10:14]
    print(
        "slice_len:",
        len(slice),
        "slice_values:",
        Int(slice[0]),
        Int(slice[1]),
        Int(slice[2]),
        Int(slice[3]),
    )

    var copied = buffer.copy()
    var mutable = Span[mut=True](buffer)
    mutable[0] = 255
    print(
        "mutated_first:",
        Int(buffer[0]),
        "copy_first:",
        Int(copied[0]),
        "view_first:",
        Int(Span(buffer)[0]),
    )

    var high: UInt8 = 0xAB
    var high_nibble = (high >> 4) & 0x0F
    var low_nibble = high & 0x0F
    var rejoined = UInt8((Int(high_nibble) << 4) | Int(low_nibble))
    print(
        "nibbles:",
        Int(high_nibble),
        Int(low_nibble),
        "rejoined:",
        Int(rejoined),
    )

    var empty = List[UInt8]()
    print("empty_len:", len(empty), "empty_sum:", byte_sum(Span(empty)))
