"""Reconnaissance probe: Codepoint construction and byte offsets."""

from std.collections import List


def main() raises:
    var s = "aé😀z"
    print("byte_length:", s.byte_length())
    var byte_offsets = List[Int]()
    var i = 0
    for b in s.bytes():
        if i == 0 or Int(b) < 0x80 or Int(b) >= 0xC0:
            byte_offsets.append(i)
        i += 1
    print("byte offset starts:", byte_offsets)

    for cp in s.codepoints():
        print("value:", Int(cp))

    # Codepoint from integer (validated range)
    var c = Codepoint(unsafe_unchecked_codepoint=UInt32(0x1F600))
    var out = String("")
    out.append(c)
    print("constructed emoji:", out, "bytes:", out.byte_length())

    # combining sequence
    var comb = "e\u0301"
    print(
        "combining bytes:", comb.byte_length(),
        "codepoints:", len(comb.codepoints()),
        "graphemes:", len(comb.graphemes()),
    )
