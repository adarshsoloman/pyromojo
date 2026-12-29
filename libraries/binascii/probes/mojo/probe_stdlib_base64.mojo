"""Phase 1 ecosystem probe: verify Mojo stdlib surface relevant to binascii."""

from std.base64 import b16decode, b16encode, b64decode, b64encode
from std.bit import byte_swap
from std.collections import List
from std.sys.info import size_of


def main() raises:
    var data = List[UInt8](capacity=3)
    data.append(102)
    data.append(111)
    data.append(111)
    var encoded = b64encode(Span(data))
    print("std_b64encode:", encoded)
    var decoded = b64decode(encoded)
    print("std_b64decode_len:", len(decoded), "first:", Int(decoded[0]))
    print("std_b16encode:", b16encode("AbC"))
    var raw = b16decode("414243")
    print("std_b16decode_len:", len(raw), "first:", Int(raw[0]))
    print("std_byte_swap:", byte_swap(UInt16(0x1234)))
    print("std_size_of_int:", size_of[Int]())
