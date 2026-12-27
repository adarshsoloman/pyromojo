"""Reconnaissance probe: building String from UTF-8 bytes and Optional dict values."""

from std.collections import List, Dict


def main() raises:
    # UTF-8 bytes for U+1F600 (F0 9F 98 80) built without unsafe pointers.
    var bytes = List[UInt8]()
    bytes.append(UInt8(0xF0))
    bytes.append(UInt8(0x9F))
    bytes.append(UInt8(0x98))
    bytes.append(UInt8(0x80))
    var s = String(from_utf8=Span(bytes))
    print("from_utf8:", s, "bytes:", s.byte_length(), "cps:", len(s.codepoints()))

    var d = Dict[String, Optional[String]]()
    d["x"] = "value"
    d["y"] = None
    for k in d.keys():
        var v = d[k]
        print("optional dict:", k, v.__bool__())
    if d["x"]:
        print("x value:", d["x"].value())

    var pairs = List[Tuple[Int, Int]]()
    pairs.append((1, 2))
    print("tuple list:", pairs[0][0], pairs[0][1])
