"""Native Mojo hexadecimal encoding and decoding."""

from std.collections import List
from std.utils import StaticTuple

from mojo_binascii.common import (
    MAX_BYTES_PER_SEP,
    MIN_BYTES_PER_SEP,
    allocate_output,
    checked_output_add,
    checked_output_mul,
)


comptime HEX_LOWER: StaticTuple[UInt8, 16] = StaticTuple[UInt8, 16](
    48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 97, 98, 99, 100, 101, 102
)


def _hex_digit_value(byte: UInt8) -> Int:
    var b = Int(byte)
    if b >= 48 and b <= 57:
        return b - 48
    if b >= 65 and b <= 70:
        return b - 55
    if b >= 97 and b <= 102:
        return b - 87
    return -1


def b2a_hex(
    data: Span[UInt8, _],
    sep: Optional[UInt8] = None,
    bytes_per_sep: Int = 1,
) raises -> List[UInt8]:
    """Encode bytes as lowercase hexadecimal ASCII with optional separators."""
    if bytes_per_sep < MIN_BYTES_PER_SEP or bytes_per_sep > MAX_BYTES_PER_SEP:
        raise Error("overflow: bytes_per_sep out of C int range")

    var length = len(data)
    var has_sep = sep.__bool__()
    var sep_byte: UInt8 = 0
    if has_sep:
        sep_byte = sep.value()

    var sep_count = 0
    if has_sep and length > 1 and bytes_per_sep != 0:
        var step = bytes_per_sep
        if step < 0:
            step = -step
        sep_count = (length - 1) // step

    var size = checked_output_mul(length, 2)
    size = checked_output_add(size, sep_count)
    var out = allocate_output(size)

    for index in range(length):
        var byte = data[index]
        out.append(HEX_LOWER[Int(byte >> 4)])
        out.append(HEX_LOWER[Int(byte & 15)])
        if has_sep and index + 1 < length:
            var emit_sep = False
            if bytes_per_sep > 0:
                if (length - 1 - index) % bytes_per_sep == 0:
                    emit_sep = True
            elif bytes_per_sep < 0:
                var step = -bytes_per_sep
                if (index + 1) % step == 0:
                    emit_sep = True
            if emit_sep:
                out.append(sep_byte)
    return out^


def hexlify(
    data: Span[UInt8, _],
    sep: Optional[UInt8] = None,
    bytes_per_sep: Int = 1,
) raises -> List[UInt8]:
    """Alias for b2a_hex matching CPython's hexlify."""
    return b2a_hex(data, sep, bytes_per_sep)


def a2b_hex(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Decode ASCII hexadecimal bytes, rejecting odd lengths and bad digits."""
    var length = len(data)
    if length % 2 != 0:
        raise Error("length: odd-length string")
    var out = allocate_output(length // 2)
    for index in range(0, length, 2):
        var high = _hex_digit_value(data[index])
        var low = _hex_digit_value(data[index + 1])
        if high < 0 or low < 0:
            raise Error("alphabet: non-hexadecimal digit found")
        out.append(UInt8((high << 4) | low))
    return out^


def unhexlify(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Alias for a2b_hex matching CPython's unhexlify."""
    return a2b_hex(data)
