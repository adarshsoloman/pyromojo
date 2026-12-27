"""Reconnaissance probe: Mojo 1.2.0 String / Unicode APIs."""

from std.collections import List


def main() raises:
    var s = "héllo😀"
    print("string:", s)
    print("byte_length:", s.byte_length())

    print("len(codepoints):", len(s.codepoints()))

    var count = 0
    for cp in s.codepoints():
        count += 1
        print("cp:", cp, "value:", Int(cp))
    print("codepoint iteration count:", count)

    var bytes_count = 0
    for b in s.bytes():
        bytes_count += 1
    print("byte iteration count:", bytes_count)

    # build a String from Codepoints
    var out = String("")
    for cp in s.codepoints():
        out.append(cp)
    print("rebuilt equal:", out == s)

    # ASCII-only string
    var a = "abc"
    print("ascii len:", len(a.codepoints()), "bytes:", a.byte_length())
