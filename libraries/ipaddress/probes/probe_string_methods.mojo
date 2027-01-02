"""Probe Mojo 1.2.0 String helper methods and comparison semantics."""

from std.collections import List


def main() raises:
    var text = String("Fe80::1")
    print("lower:", text.lower())
    print("upper:", text.upper())
    print("starts_fe:", text.startswith("Fe"))
    print("ends_1:", text.endswith("1"))
    print("find_colon:", text.find(":"))
    print("find_all_colon:", text.count(":"))
    print("stripped:", text.strip())

    # Slice views without allocation.
    var slice = text[byte=0:4]
    print("slice0_4:", slice, "len:", slice.byte_length())

    # String equality and ordering with mixed cases.
    print(
        "eq:",
        String("abc") == String("abc"),
        "neq:",
        String("abc") != String("ABC"),
        "ordered:",
        String("ABC") < String("abc"),
    )

    # StringSplitIterator availability probe.
    var parts = text.split(":")
    var count = 0
    for _part in parts:
        count += 1
    print("split_count:", count)

    # Building a string via List[UInt8] roundtrip.
    var bytes = List[UInt8](capacity=3)
    bytes.append(97)
    bytes.append(98)
    bytes.append(99)
    print("from_utf8:", String(from_utf8=Span(bytes)))
