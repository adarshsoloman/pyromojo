"""Reconnaissance probe: String byte/codepoint indexing semantics.

Note: ``s[byte=i]`` requires ``i`` to lie on a UTF-8 codepoint boundary
(otherwise the runtime asserts). Raw bytes are accessed via ``s.bytes()``.
"""

from std.collections import List


def main() raises:
    var s = "aé😀z"
    print("s:", s, "bytes:", s.byte_length(), "codepoints:", len(s.codepoints()))

    var offsets = List[Int]()
    var i = 0
    for b in s.bytes():
        var v = Int(b)
        if i == 0 or v < 0x80 or v >= 0xC0:
            offsets.append(i)
        i += 1
    print("codepoint byte offsets:", offsets)

    for k in range(len(offsets)):
        var off = offsets[k]
        var elem = s[byte=off]
        print(
            "byte offset:", off,
            "codepoint-view elem:", elem,
            "elem byte_len:", elem.byte_length(),
            "ord:", ord(elem),
        )

    print("s[byte=1]:", s[byte=1], "s[byte=1:3]:", s[byte=1:3])
