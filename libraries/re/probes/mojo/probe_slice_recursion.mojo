"""Reconnaissance probe: String indexing/slicing, recursion, errors."""

from std.collections import List


def depth(n: Int) -> Int:
    if n <= 0:
        return 0
    return 1 + depth(n - 1)


def fail() raises -> Int:
    raise Error("parse: synthetic failure")


def main() raises:
    var s = "aé😀z"
    print("byte_length:", s.byte_length())
    print("codepoints:", len(s.codepoints()))
    print("s[byte=0]:", s[byte=0])
    print("s[codepoint=0]:", s[codepoint=0])
    print("s[codepoint=0:1]:", s[codepoint=0:1])
    print("s[byte=0:3]:", s[byte=0:3])

    print("recursion depth 1000:", depth(1000))

    try:
        var _ = fail()
    except e:
        print("caught error:", e)

    # List of Strings and nested List
    var rows = List[List[String]]()
    var row = List[String]()
    row.append("a")
    rows.append(row^)
    print("nested:", rows[0][0])
