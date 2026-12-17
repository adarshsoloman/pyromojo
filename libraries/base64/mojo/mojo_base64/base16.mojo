"""Native Mojo Base16 (hexadecimal) encoding and decoding."""

from std.collections import List

from mojo_base64.common import allocate_output, checked_output_mul
from mojo_base64.tables import B16_ALPHABET


def _b16_value(byte: UInt8, casefold: Bool) -> Int:
    var b = Int(byte)
    if b >= 48 and b <= 57:
        return b - 48
    var folded = (b & 0xDF) if casefold else b
    if folded >= 65 and folded <= 70:
        return folded - 55
    return -1


def b16encode(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Encode bytes as uppercase hexadecimal ASCII bytes."""
    var size = checked_output_mul(len(data), 2)
    var out = allocate_output(size)
    for index in range(len(data)):
        var byte = data[index]
        out.append(B16_ALPHABET[Int(byte >> 4)])
        out.append(B16_ALPHABET[Int(byte & 15)])
    return out^


def b16decode(data: Span[UInt8, _], casefold: Bool = False) raises -> List[UInt8]:
    """Decode hexadecimal ASCII bytes, optionally accepting lowercase letters."""
    var length = len(data)
    if length % 2 == 0:
        var out = allocate_output(length // 2)
        for index in range(0, length, 2):
            var high = _b16_value(data[index], casefold)
            var low = _b16_value(data[index + 1], casefold)
            if high < 0 or low < 0:
                raise Error("alphabet: non-base16 digit found")
            out.append(UInt8((high << 4) | low))
        return out^

    # CPython validates every character after optional case folding before it
    # checks for odd input length; keep that error ordering.
    for index in range(length):
        if _b16_value(data[index], casefold) < 0:
            raise Error("alphabet: non-base16 digit found")
    raise Error("length: odd-length string")
