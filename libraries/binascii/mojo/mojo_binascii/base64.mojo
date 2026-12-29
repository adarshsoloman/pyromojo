"""Native Mojo low-level Base64 encoding and decoding."""

from std.collections import List

from mojo_binascii.common import (
    allocate_output,
    checked_output_add,
    checked_output_mul,
    ceil_div,
)


def _b64_value(byte: UInt8) -> Int:
    var b = Int(byte)
    if b >= 65 and b <= 90:
        return b - 65
    if b >= 97 and b <= 122:
        return b - 97 + 26
    if b >= 48 and b <= 57:
        return b - 48 + 52
    if b == 43:
        return 62
    if b == 47:
        return 63
    return -1


def _b64_char(value: Int) -> UInt8:
    if value < 26:
        return UInt8(value + 65)
    if value < 52:
        return UInt8(value + 71)
    if value < 62:
        return UInt8(value - 4)
    if value == 62:
        return 43
    return 47


def b2a_base64(
    data: Span[UInt8, _],
    newline: Bool = True,
) raises -> List[UInt8]:
    """Encode bytes as standard Base64, optionally appending a newline."""
    var length = len(data)
    var groups = ceil_div(length, 3)
    var size = checked_output_mul(groups, 4)
    if newline:
        size = checked_output_add(size, 1)
    var out = allocate_output(size)

    var offset = 0
    while offset + 3 <= length:
        var b0 = UInt32(data[offset])
        var b1 = UInt32(data[offset + 1])
        var b2 = UInt32(data[offset + 2])
        out.append(_b64_char(Int(b0 >> 2)))
        out.append(_b64_char(Int(((b0 & 3) << 4) | (b1 >> 4))))
        out.append(_b64_char(Int(((b1 & 15) << 2) | (b2 >> 6))))
        out.append(_b64_char(Int(b2 & 63)))
        offset += 3

    var remaining = length - offset
    if remaining == 1:
        var b0 = UInt32(data[offset])
        out.append(_b64_char(Int(b0 >> 2)))
        out.append(_b64_char(Int((b0 & 3) << 4)))
        out.append(61)
        out.append(61)
    elif remaining == 2:
        var b0 = UInt32(data[offset])
        var b1 = UInt32(data[offset + 1])
        out.append(_b64_char(Int(b0 >> 2)))
        out.append(_b64_char(Int(((b0 & 3) << 4) | (b1 >> 4))))
        out.append(_b64_char(Int((b1 & 15) << 2)))
        out.append(61)

    if newline:
        out.append(10)
    return out^


def a2b_base64(
    data: Span[UInt8, _],
    strict_mode: Bool = False,
) raises -> List[UInt8]:
    """Decode low-level Base64 with CPython 3.12.3 strict/permissive rules."""
    var length = len(data)
    var capacity = checked_output_mul(ceil_div(length, 4), 3)
    var out = allocate_output(capacity)

    if strict_mode and length > 0 and data[0] == 61:
        raise Error("padding: leading padding not allowed")

    var quad_pos = 0
    var leftchar: UInt8 = 0
    var pads = 0
    var padding_started = False
    var data_count = 0
    var index = 0

    while index < length:
        var byte = data[index]

        if byte == 61:
            padding_started = True
            if quad_pos >= 2:
                pads += 1
                if quad_pos + pads >= 4:
                    if strict_mode and index + 1 < length:
                        raise Error("padding: excess data after padding")
                    return out^
            index += 1
            continue

        var value = _b64_value(byte)
        if value < 0:
            if strict_mode:
                raise Error("alphabet: only base64 data is allowed")
            index += 1
            continue

        if strict_mode and padding_started:
            raise Error("padding: discontinuous padding not allowed")
        pads = 0
        data_count += 1

        if quad_pos == 0:
            quad_pos = 1
            leftchar = UInt8(value)
        elif quad_pos == 1:
            quad_pos = 2
            out.append(
                UInt8((UInt32(leftchar) << 2) | (UInt32(value) >> 4))
            )
            leftchar = UInt8(value & 15)
        elif quad_pos == 2:
            quad_pos = 3
            out.append(UInt8((UInt32(leftchar) << 4) | (UInt32(value) >> 2)))
            leftchar = UInt8(value & 3)
        else:
            quad_pos = 0
            out.append(UInt8((UInt32(leftchar) << 6) | UInt32(value)))
            leftchar = 0
        index += 1

    if quad_pos != 0:
        if quad_pos == 1:
            raise Error(
                "length: invalid base64-encoded string: number of data "
                "characters ("
                + String(data_count)
                + ") cannot be 1 more than a multiple of 4"
            )
        raise Error("padding: incorrect padding")
    return out^
