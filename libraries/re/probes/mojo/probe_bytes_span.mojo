"""Reconnaissance probe: byte access and Span views over byte lists."""

from std.collections import List


def first_byte(data: Span[UInt8, _]) -> Int:
    return Int(data[0])


def main() raises:
    var s = "aé😀z"
    print("byte_length:", s.byte_length())
    var b0 = s[byte=0]
    print("s[byte=0] as Int:", Int(ord(b0)))
    var b1 = s[byte=1]
    print("s[byte=1] as Int:", Int(ord(b1)))
    var c1 = s[codepoint=1]
    print("s[codepoint=1] equals 'é':", c1 == "é")

    var collected = List[UInt8]()
    for b in s.bytes():
        collected.append(b)
    print("collected len:", len(collected), "first:", Int(collected[0]))

    print("first_byte(spans):", first_byte(Span(collected)))
