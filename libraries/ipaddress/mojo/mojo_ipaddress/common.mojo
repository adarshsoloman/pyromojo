"""Shared constants, safe shift/mask helpers, and ASCII formatting primitives."""

from std.collections import List
from std.utils import StaticTuple


comptime IPV4LENGTH: Int = 32
comptime IPV6LENGTH: Int = 128

comptime FAMILY_IPV4: Int = 4
comptime FAMILY_IPV6: Int = 6

comptime ASCII_ZERO: UInt8 = 48
comptime ASCII_DOT: UInt8 = 46
comptime ASCII_COLON: UInt8 = 58
comptime ASCII_PERCENT: UInt8 = 37
comptime ASCII_SLASH: UInt8 = 47

comptime HEX_LOWER: StaticTuple[UInt8, 16] = StaticTuple[UInt8, 16](
    48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 97, 98, 99, 100, 101, 102
)


# Guarded shifts: Mojo 1.2.0 shifts by >= the integer width are undefined and
# were observed to return run-dependent garbage for UInt128. Every variable
# shift in this library goes through these helpers or is bounded by
# construction.
def shr32(value: UInt32, count: Int) -> UInt32:
    if count <= 0:
        return value
    if count >= 32:
        return UInt32(0)
    return value >> UInt32(count)


def shl32(value: UInt32, count: Int) -> UInt32:
    if count <= 0:
        return value
    if count >= 32:
        return UInt32(0)
    return value << UInt32(count)


def shr128(value: UInt128, count: Int) -> UInt128:
    if count <= 0:
        return value
    if count >= 128:
        return UInt128(0)
    return value >> UInt128(count)


def shl128(value: UInt128, count: Int) -> UInt128:
    if count <= 0:
        return value
    if count >= 128:
        return UInt128(0)
    return value << UInt128(count)


def shl256(value: UInt256, count: Int) -> UInt256:
    if count <= 0:
        return value
    if count >= 256:
        return UInt256(0)
    return value << UInt256(count)


def v4_mask(prefix: Int) -> UInt32:
    """Prefix mask for a validated IPv4 prefix length (0..32)."""
    if prefix <= 0:
        return UInt32(0)
    if prefix >= IPV4LENGTH:
        return ~UInt32(0)
    return ~UInt32(0) << UInt32(IPV4LENGTH - prefix)


def v4_host_mask(prefix: Int) -> UInt32:
    return ~v4_mask(prefix)


def v6_mask(prefix: Int) -> UInt128:
    """Prefix mask for a validated IPv6 prefix length (0..128)."""
    if prefix <= 0:
        return UInt128(0)
    if prefix >= IPV6LENGTH:
        return ~UInt128(0)
    return ~UInt128(0) << UInt128(IPV6LENGTH - prefix)


def v6_host_mask(prefix: Int) -> UInt128:
    return ~v6_mask(prefix)


def v4_mask_to_prefix(mask: UInt32) -> Int:
    """Return the prefix length for a contiguous IPv4 mask, or -1 if invalid."""
    var inverse = ~mask
    if (inverse & (inverse + UInt32(1))) != UInt32(0):
        return -1
    var prefix = 0
    var bit = 31
    while bit >= 0:
        if ((mask >> UInt32(bit)) & UInt32(1)) == 0:
            break
        prefix += 1
        bit -= 1
    return prefix


def check_v4_prefix(prefix: Int) raises:
    if prefix < 0 or prefix > IPV4LENGTH:
        raise Error("prefix: prefix length must be between 0 and 32")


def check_v6_prefix(prefix: Int) raises:
    if prefix < 0 or prefix > IPV6LENGTH:
        raise Error("prefix: prefix length must be between 0 and 128")


def v4_packed(value: UInt32) -> List[UInt8]:
    var out = List[UInt8](capacity=4)
    out.append(UInt8(value >> 24))
    out.append(UInt8(value >> 16))
    out.append(UInt8(value >> 8))
    out.append(UInt8(value))
    return out^


def v6_packed(value: UInt128) -> List[UInt8]:
    var out = List[UInt8](capacity=16)
    for index in range(16):
        var shift = UInt128(120 - 8 * index)
        out.append(UInt8((value >> shift) & UInt128(0xFF)))
    return out^


def v4_unpack(data: Span[UInt8, _]) raises -> UInt32:
    if len(data) != 4:
        raise Error("length: packed IPv4 address must be 4 bytes")
    return (
        (UInt32(data[0]) << 24)
        | (UInt32(data[1]) << 16)
        | (UInt32(data[2]) << 8)
        | UInt32(data[3])
    )


def v6_unpack(data: Span[UInt8, _]) raises -> UInt128:
    if len(data) != 16:
        raise Error("length: packed IPv6 address must be 16 bytes")
    var value = UInt128(0)
    for index in range(16):
        value = (value << 8) | UInt128(data[index])
    return value


def copy_slice(text: String, start: Int, end: Int) -> String:
    """Copy a byte range of a String into a new owned String."""
    var buffer = List[UInt8](capacity=end - start)
    var bytes_view = text.as_bytes()
    for index in range(start, end):
        buffer.append(bytes_view[index])
    return String(unsafe_from_utf8=Span(buffer))


def ascii_from_buffer(buffer: List[UInt8]) -> String:
    """Build an owned String from an ASCII byte buffer."""
    return String(unsafe_from_utf8=Span(buffer))


def append_text(mut out: List[UInt8], text: String):
    for byte in text.as_bytes():
        out.append(byte)


def append_uint_decimal(mut out: List[UInt8], value: UInt64):
    if value == 0:
        out.append(ASCII_ZERO)
        return
    var digits = StaticTuple[UInt8, 20]()
    var count = 0
    var remaining = value
    while remaining > 0:
        digits[count] = UInt8(Int(remaining % UInt64(10)))
        remaining //= UInt64(10)
        count += 1
    while count > 0:
        count -= 1
        out.append(UInt8(Int(ASCII_ZERO) + Int(digits[count])))


def append_int_decimal(mut out: List[UInt8], value: Int):
    if value < 0:
        out.append(UInt8(45))
        append_uint_decimal(out, UInt64(-value))
        return
    append_uint_decimal(out, UInt64(value))


def append_hex_group(mut out: List[UInt8], group: UInt16):
    """Append a 16-bit group as lowercase hex without leading zeros."""
    var started = False
    var shift = 12
    while shift >= 0:
        var nibble = Int((group >> UInt16(shift)) & UInt16(0xF))
        if nibble != 0 or started or shift == 0:
            out.append(HEX_LOWER[nibble])
            started = True
        shift -= 4


def append_hex_group_padded(mut out: List[UInt8], group: UInt16):
    """Append a 16-bit group as exactly four lowercase hex digits."""
    var shift = 12
    while shift >= 0:
        var nibble = Int((group >> UInt16(shift)) & UInt16(0xF))
        out.append(HEX_LOWER[nibble])
        shift -= 4
