"""Probe Mojo 1.2.0 string/byte parsing and formatting for dotted-quad/hex parsing."""

from std.collections import List


def main() raises:
    var text = String("192.168.001.10")
    print("byte_length:", text.byte_length())
    var bytes_view = text.as_bytes()
    print("first_byte:", bytes_view[0], "len_bytes:", len(bytes_view))

    # Iterate bytes and build a hex string.
    var out = List[UInt8](capacity=8)
    for b in bytes_view:
        out.append(b)
    print("copied_len:", len(out))

    # String concatenation / construction from bytes.
    var joined = String("a=") + String("123")
    print("concat:", joined, "len:", joined.byte_length())

    # Character literal and ord.
    var ch: Int = ord("A")
    print("ord_A:", ch, "chr_65:", chr(65))

    # Formatting integers.
    var value = 255
    var formatted = String(value)
    print("str_int:", formatted, "byte_len:", formatted.byte_length())

    var big = UInt128(340282366920938463463374607431768211455)
    print("str_u128:", String(big))

    # Substring slicing by byte index.
    var part = text[byte=4:7]
    print("slice_4_7:", part)

    # Parsing helpers.
    var simple = String("42")
    var value_int = Int(simple)
    print("parsed_42:", value_int)

    # Parse with base 16 from bytes slice.
    var hex_text = String("ff")
    print("hex_len:", hex_text.byte_length())

    # String formatting with digits and zero-padding helpers.
    var padded = String(0)
    print("zero_string_len:", padded.byte_length())

    # Does String expose split/startswith/find?
    print("starts_methods:", text.startswith("192"))
    print("find_dot:", text.find("."))
