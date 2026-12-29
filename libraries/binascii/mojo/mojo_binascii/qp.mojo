"""Native Mojo quoted-printable encoding and decoding."""

from std.collections import List

from mojo_binascii.common import (
    allocate_output,
    checked_output_add,
    checked_output_mul,
)



def _qp_hex_value(byte: UInt8) -> Int:
    var b = Int(byte)
    if b >= 48 and b <= 57:
        return b - 48
    if b >= 65 and b <= 70:
        return b - 55
    if b >= 97 and b <= 102:
        return b - 87
    return -1


def _append_hex_upper(mut out: List[UInt8], byte: UInt8):
    var high = Int(byte >> 4)
    var low = Int(byte & 15)
    if high < 10:
        out.append(UInt8(48 + high))
    else:
        out.append(UInt8(55 + high))
    if low < 10:
        out.append(UInt8(48 + low))
    else:
        out.append(UInt8(55 + low))


def _qp_uses_crlf(data: Span[UInt8, _]) -> Bool:
    var length = len(data)
    for index in range(length):
        if data[index] == 10:
            return index > 0 and data[index - 1] == 13
    return False


def _qp_should_encode(
    data: Span[UInt8, _],
    index: Int,
    linelen: Int,
    quotetabs: Bool,
    istext: Bool,
    header: Bool,
) -> Bool:
    var byte = data[index]
    var is_last = index + 1 == len(data)

    if byte > 126:
        return True
    if byte == 61:  # '='
        return True
    if header and byte == 95:  # '_'
        return True
    if byte == 46 and linelen == 0:  # '.'
        if is_last:
            return True
        var nxt = data[index + 1]
        if nxt == 10 or nxt == 13 or nxt == 0:
            return True
    if (not istext) and (byte == 13 or byte == 10):
        return True
    if (byte == 9 or byte == 32) and is_last:
        return True
    if (
        byte < 33
        and byte != 13
        and byte != 10
        and (quotetabs or (byte != 9 and byte != 32))
    ):
        return True
    return False


def b2a_qp(
    data: Span[UInt8, _],
    quotetabs: Bool = False,
    istext: Bool = True,
    header: Bool = False,
) raises -> List[UInt8]:
    """Encode bytes as CPython-compatible quoted-printable output."""
    var length = len(data)
    var bound = checked_output_mul(length, 4)
    bound = checked_output_add(bound, 8)
    var out = allocate_output(bound)
    if length == 0:
        return out^

    var crlf = _qp_uses_crlf(data)
    var linelen = 0
    var index = 0

    while index < length:
        var byte = data[index]
        if _qp_should_encode(
            data, index, linelen, quotetabs, istext, header
        ):
            if linelen + 3 >= 76:
                out.append(61)
                if crlf:
                    out.append(13)
                out.append(10)
                linelen = 0
            out.append(61)
            _append_hex_upper(out, byte)
            linelen += 3
            index += 1
            continue

        var is_break = False
        if istext:
            if byte == 10:
                is_break = True
            elif byte == 13 and index + 1 < length:
                if data[index + 1] == 10:
                    is_break = True

        if is_break:
            linelen = 0
            if len(out) > 0:
                var last = out[len(out) - 1]
                if last == 32 or last == 9:
                    out[len(out) - 1] = 61
                    _append_hex_upper(out, last)
            if crlf:
                out.append(13)
            out.append(10)
            if byte == 13:
                index += 2
            else:
                index += 1
            continue

        if (
            index + 1 != length
            and data[index + 1] != 10
            and linelen + 1 >= 76
        ):
            out.append(61)
            if crlf:
                out.append(13)
            out.append(10)
            linelen = 0
        linelen += 1
        if header and byte == 32:
            out.append(95)
        else:
            out.append(byte)
        index += 1

    return out^


def a2b_qp(
    data: Span[UInt8, _],
    header: Bool = False,
) raises -> List[UInt8]:
    """Decode quoted-printable bytes with CPython's lenient fallback rules."""
    var length = len(data)
    var out = allocate_output(length)
    var index = 0

    while index < length:
        var byte = data[index]
        if byte == 61:
            index += 1
            if index >= length:
                break
            var next = data[index]
            if next == 10 or next == 13:
                if next != 10:
                    while index < length and data[index] != 10:
                        index += 1
                if index < length:
                    index += 1
            elif next == 61:
                out.append(61)
                index += 1
            elif (
                index + 1 < length
                and _qp_hex_value(next) >= 0
                and _qp_hex_value(data[index + 1]) >= 0
            ):
                var high = _qp_hex_value(next)
                var low = _qp_hex_value(data[index + 1])
                out.append(UInt8((high << 4) | low))
                index += 2
            else:
                out.append(61)
        elif header and byte == 95:
            out.append(32)
            index += 1
        else:
            out.append(byte)
            index += 1

    return out^
