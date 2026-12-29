"""Phase 1 feasibility probe: text String versus arbitrary byte buffers."""

from std.collections import List


def main() raises:
    var text = "abc"
    var text_bytes = text.as_bytes()
    print(
        "string_bytes_len:",
        len(text_bytes),
        "first:",
        Int(text_bytes[0]),
    )

    var valid = List[UInt8](capacity=4)
    for byte in "héllo".as_bytes():
        valid.append(byte)
    var rebuilt = String(from_utf8=Span(valid))
    print(
        "rebuilt_byte_length:",
        rebuilt.byte_length(),
        "codepoint_count:",
        len(rebuilt.codepoints()),
    )

    var invalid = List[UInt8](capacity=1)
    invalid.append(255)
    try:
        var rejected = String(from_utf8=Span(invalid))
        print("invalid_utf8_accepted:", rejected.byte_length())
    except error:
        print("invalid_utf8_rejected:", String(error))

    var all_bytes = List[UInt8](capacity=256)
    for index in range(256):
        all_bytes.append(UInt8(index))
    print(
        "all_bytes_len:",
        len(all_bytes),
        "first:",
        Int(all_bytes[0]),
        "last:",
        Int(all_bytes[255]),
    )
