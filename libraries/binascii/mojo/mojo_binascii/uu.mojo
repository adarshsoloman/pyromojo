"""Native Mojo UU encoding and decoding."""

from std.collections import List

from mojo_binascii.common import (
    MAX_UU_BYTES,
    allocate_output,
    ceil_div,
    checked_output_add,
    checked_output_mul,
)


def _append_uu_value(
    mut out: List[UInt8], value: Int, backtick: Bool
):
    if backtick and value == 0:
        out.append(96)
    else:
        out.append(UInt8(32 + value))


def b2a_uu(
    data: Span[UInt8, _],
    backtick: Bool = False,
) raises -> List[UInt8]:
    """Uuencode up to 45 bytes as one line ending in a newline."""
    var length = len(data)
    if length > MAX_UU_BYTES:
        raise Error("length: at most 45 bytes at once")

    var groups = ceil_div(length, 3)
    var size = checked_output_mul(groups, 4)
    size = checked_output_add(size, 2)
    var out = allocate_output(size)

    if backtick and length == 0:
        out.append(96)
    else:
        out.append(UInt8(32 + length))

    var offset = 0
    while offset < length:
        var b0 = UInt32(data[offset])
        var b1: UInt32 = 0
        var b2: UInt32 = 0
        if offset + 1 < length:
            b1 = UInt32(data[offset + 1])
        if offset + 2 < length:
            b2 = UInt32(data[offset + 2])
        var v0 = Int(b0 >> 2)
        var v1 = Int(((b0 & 3) << 4) | (b1 >> 4))
        var v2 = Int(((b1 & 15) << 2) | (b2 >> 6))
        var v3 = Int(b2 & 63)
        _append_uu_value(out, v0, backtick)
        _append_uu_value(out, v1, backtick)
        _append_uu_value(out, v2, backtick)
        _append_uu_value(out, v3, backtick)
        offset += 3

    out.append(10)
    return out^


def a2b_uu(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Decode one CPython-compatible uuencoded line."""
    var length = len(data)
    var bin_len = 32
    if length > 0:
        bin_len = (Int(data[0]) + 224) & 63

    var out = allocate_output(bin_len)
    var pos = 1
    var leftbits = 0
    var leftchar: UInt32 = 0
    var remaining = bin_len

    while remaining > 0:
        var this_ch = 0
        if pos < length:
            var c = data[pos]
            if c == 10 or c == 13:
                this_ch = 0
            else:
                if c < 32 or c > 96:
                    raise Error("alphabet: illegal char")
                this_ch = (Int(c) - 32) & 63
        pos += 1
        leftchar = (leftchar << 6) | UInt32(this_ch)
        leftbits += 6
        if leftbits >= 8:
            leftbits -= 8
            var shift = UInt32(leftbits)
            out.append(UInt8((leftchar >> shift) & 0xFF))
            leftchar &= (UInt32(1) << shift) - 1
            remaining -= 1

    while pos < length:
        var c = data[pos]
        if c != 32 and c != 96 and c != 10 and c != 13:
            raise Error("length: trailing garbage")
        pos += 1
    return out^
