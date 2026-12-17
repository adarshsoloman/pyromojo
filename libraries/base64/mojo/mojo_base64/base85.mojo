"""Native Mojo Base85 (RFC 1924) and Ascii85 encoding and decoding."""

from std.collections import List
from std.utils import StaticTuple

from mojo_base64.common import (
    allocate_output,
    checked_output_add,
    checked_output_mul,
    ceil_div,
)
from mojo_base64.tables import B85_ALPHABET, B85_DECODE, UINT32_MASK


comptime B85_POWERS: StaticTuple[UInt64, 5] = StaticTuple[UInt64, 5](
    52200625, 614125, 7225, 85, 1
)


struct A85EncodeOptions(Copyable, Movable, ImplicitlyCopyable):
    """Options for Ascii85 encoding."""

    var foldspaces: Bool
    var wrapcol: Int
    var pad: Bool
    var adobe: Bool

    def __init__(out self):
        self.foldspaces = False
        self.wrapcol = 0
        self.pad = False
        self.adobe = False

    @staticmethod
    def with_pad(pad: Bool) -> Self:
        var options = Self()
        options.pad = pad
        return options^

    @staticmethod
    def with_adobe(adobe: Bool) -> Self:
        var options = Self()
        options.adobe = adobe
        return options^

    @staticmethod
    def with_foldspaces(foldspaces: Bool) -> Self:
        var options = Self()
        options.foldspaces = foldspaces
        return options^


struct A85DecodeOptions(Copyable, Movable, ImplicitlyCopyable):
    """Options for Ascii85 decoding, including a 256-bit ignore-byte mask."""

    var foldspaces: Bool
    var adobe: Bool
    var ignore_mask: StaticTuple[UInt64, 4]

    def __init__(out self):
        self.foldspaces = False
        self.adobe = False
        var m0: UInt64 = (
            (UInt64(1) << UInt64(32))
            | (UInt64(1) << UInt64(9))
            | (UInt64(1) << UInt64(10))
            | (UInt64(1) << UInt64(13))
            | (UInt64(1) << UInt64(11))
        )
        self.ignore_mask = StaticTuple[UInt64, 4](m0, 0, 0, 0)

    @staticmethod
    def with_adobe(adobe: Bool) -> Self:
        var options = Self()
        options.adobe = adobe
        return options^

    @staticmethod
    def with_foldspaces(foldspaces: Bool) -> Self:
        var options = Self()
        options.foldspaces = foldspaces
        return options^

    @staticmethod
    def from_ignorechars(chars: Span[UInt8, _]) -> Self:
        var options = Self()
        var m0: UInt64 = 0
        var m1: UInt64 = 0
        var m2: UInt64 = 0
        var m3: UInt64 = 0
        for byte in chars:
            var index = Int(byte)
            if index < 64:
                m0 = m0 | (UInt64(1) << UInt64(index))
            elif index < 128:
                m1 = m1 | (UInt64(1) << UInt64(index - 64))
            elif index < 192:
                m2 = m2 | (UInt64(1) << UInt64(index - 128))
            else:
                m3 = m3 | (UInt64(1) << UInt64(index - 192))
        options.ignore_mask = StaticTuple[UInt64, 4](m0, m1, m2, m3)
        return options^

    def ignores(self, byte: UInt8) -> Bool:
        var index = Int(byte)
        var word = self.ignore_mask[index >> 6]
        return ((word >> UInt64(index & 63)) & UInt64(1)) != 0


def _append_b85_group(mut out: List[UInt8], value: UInt32, count: Int):
    var remaining = UInt64(value)
    for index in range(count):
        var power = B85_POWERS[index]
        var digit = (remaining / power) % UInt64(85)
        out.append(B85_ALPHABET[Int(digit)])


def b85encode(data: Span[UInt8, _], pad: Bool = False) raises -> List[UInt8]:
    """Encode bytes using the RFC 1924 Base85 alphabet."""
    var length = len(data)
    var groups = ceil_div(length, 4)
    var size = checked_output_mul(length // 4, 5)
    var remainder = length % 4
    if remainder > 0:
        size = checked_output_add(size, remainder + 1)
    if pad:
        size = checked_output_mul(groups, 5)

    var out = allocate_output(size)
    var offset = 0
    while offset < length:
        var remaining = length - offset
        var take = 4
        if remaining < 4:
            take = remaining
        var acc: UInt32 = 0
        for slot in range(4):
            acc = acc << 8
            if slot < take:
                acc = acc | UInt32(data[offset + slot])
        var chars = 5
        if not pad and take < 4:
            chars = take + 1
        _append_b85_group(out, acc, chars)
        offset += take
    return out^


def b85decode(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Decode RFC 1924 Base85 bytes, rejecting invalid digits and overflow."""
    var length = len(data)
    var groups = ceil_div(length, 5)
    var out = allocate_output(checked_output_mul(groups, 4))
    for group_index in range(groups):
        var start = group_index * 5
        var take = 5
        var remaining = length - start
        if remaining < 5:
            take = remaining

        # Validate the whole hunk before overflow so a bad character wins,
        # matching CPython's precedence.
        for slot in range(5):
            var byte: UInt8 = 126  # '~' padding sentinel
            if slot < take:
                byte = data[start + slot]
            if Int(B85_DECODE[Int(byte)]) < 0:
                raise Error(
                    "alphabet: bad base85 character at position ", start + slot
                )

        var acc: UInt64 = 0
        for slot in range(5):
            var byte: UInt8 = 126
            if slot < take:
                byte = data[start + slot]
            acc = acc * 85 + UInt64(Int(B85_DECODE[Int(byte)]))
        if acc > UINT32_MASK:
            raise Error(
                "overflow: base85 overflow in hunk starting at byte ", start
            )

        var word = UInt32(acc)
        var output_bytes = 4
        if take < 5:
            output_bytes = take - 1
        for index in range(output_bytes):
            var shift = UInt32(24 - 8 * index)
            out.append(UInt8((word >> shift) & UInt32(0xFF)))
    return out^


def _append_a85_group(
    mut raw: List[UInt8],
    acc: UInt32,
    take: Int,
    pad: Bool,
    foldspaces: Bool,
):
    if acc == 0:
        if not pad and take < 4:
            # CPython expands the zero shorthand to five '!' chars and then
            # truncates the padding chars, leaving take + 1 characters.
            for _ in range(take + 1):
                raw.append(33)
        else:
            raw.append(122)  # 'z'
        return
    if foldspaces and acc == 0x20202020:
        raw.append(121)  # 'y'
        return

    var chars = 5
    if not pad and take < 4:
        chars = take + 1
    var value = UInt64(acc)
    for index in range(chars):
        var digit = (value / B85_POWERS[index]) % UInt64(85)
        raw.append(UInt8(33 + Int(digit)))


def a85encode(
    data: Span[UInt8, _], options: A85EncodeOptions = A85EncodeOptions()
) raises -> List[UInt8]:
    """Encode bytes using Ascii85 with optional framing, wrapping, and folding."""
    var length = len(data)
    var groups = ceil_div(length, 4)
    var encoded_max = checked_output_mul(groups, 5)

    var output_bound = encoded_max
    if options.wrapcol != 0:
        output_bound = checked_output_add(
            checked_output_mul(encoded_max, 2), 8
        )
    elif options.adobe:
        output_bound = checked_output_add(encoded_max, 4)

    var raw = allocate_output(encoded_max)
    var offset = 0
    while offset < length:
        var remaining = length - offset
        var take = 4
        if remaining < 4:
            take = remaining
        var acc: UInt32 = 0
        for slot in range(4):
            acc = acc << 8
            if slot < take:
                acc = acc | UInt32(data[offset + slot])
        _append_a85_group(raw, acc, take, options.pad, options.foldspaces)
        offset += take

    if options.wrapcol == 0:
        if not options.adobe:
            return raw^
        var out = allocate_output(checked_output_add(len(raw), 4))
        out.append(60)  # '<'
        out.append(126)  # '~'
        for byte in raw:
            out.append(byte)
        out.append(126)  # '~'
        out.append(62)  # '>'
        return out^

    var width = options.wrapcol
    var minimum_width = 1
    if options.adobe:
        minimum_width = 2
    if width < minimum_width:
        width = minimum_width

    var out = allocate_output(output_bound)
    var line_length = 0
    if options.adobe:
        out.append(60)
        out.append(126)
        line_length += 2
    for byte in raw:
        if line_length == width:
            out.append(10)  # '\n'
            line_length = 0
        out.append(byte)
        line_length += 1
    if options.adobe:
        if line_length + 2 > width:
            out.append(10)
        out.append(126)
        out.append(62)
    return out^


def a85decode(
    data: Span[UInt8, _], options: A85DecodeOptions = A85DecodeOptions()
) raises -> List[UInt8]:
    """Decode Ascii85 bytes with Adobe framing, folding, and ignore rules."""
    var length = len(data)
    var start = 0
    var end = length
    if options.adobe:
        if length < 2 or data[length - 2] != 126 or data[length - 1] != 62:
            raise Error("padding: ascii85 stream must end with ~>")
        if data[0] == 60 and data[1] == 126:
            start = 2
        end = length - 2
        if end < start:
            end = start

    var upper = checked_output_add(checked_output_mul(length, 4), 4)
    var out = allocate_output(upper)
    var current = List[UInt8](capacity=5)
    var payload_length = end - start
    var total = payload_length + 4

    for index in range(total):
        var byte: UInt8 = 117  # 'u' sentinel
        if index < payload_length:
            byte = data[start + index]

        if byte >= 33 and byte <= 117:
            current.append(byte)
            if len(current) == 5:
                var acc: UInt64 = 0
                for digit in current:
                    acc = acc * 85 + UInt64(Int(digit) - 33)
                if acc > UINT32_MASK:
                    raise Error("overflow: ascii85 overflow")
                var word = UInt32(acc)
                out.append(UInt8((word >> 24) & UInt32(0xFF)))
                out.append(UInt8((word >> 16) & UInt32(0xFF)))
                out.append(UInt8((word >> 8) & UInt32(0xFF)))
                out.append(UInt8(word & UInt32(0xFF)))
                current.clear()
        elif byte == 122:  # 'z'
            if len(current) != 0:
                raise Error("alphabet: z inside Ascii85 5-tuple")
            out.append(0)
            out.append(0)
            out.append(0)
            out.append(0)
        elif options.foldspaces and byte == 121:  # 'y'
            if len(current) != 0:
                raise Error("alphabet: y inside Ascii85 5-tuple")
            out.append(32)
            out.append(32)
            out.append(32)
            out.append(32)
        elif options.ignores(byte):
            continue
        else:
            raise Error("alphabet: non-ascii85 digit found")

    var padding = 4 - len(current)
    if padding > 0:
        var keep = len(out) - padding
        if keep < 0:
            keep = 0
        out.resize(keep, 0)
    return out^
