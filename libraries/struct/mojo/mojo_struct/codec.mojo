"""Low-level scalar encoding, decoding, endian and range helpers.

The codec owns the fixed-width byte representation and all bounds checks.
It knows nothing about Python format strings; the writer, reader, and format
layers compose these helpers.

All buffer accesses are guarded before indexing because Mojo 1.2.0 aborts the
process on an out-of-bounds List/Span index.
"""

from std.collections import List
from std.memory import bitcast
from std.sys.info import Endian


comptime INT_MAX: Int = 9223372036854775807


def check_buffer_range(
    buffer_len: Int, offset: Int, width: Int, context: StaticString
) raises:
    """Require ``offset..offset+width`` to lie inside a buffer of ``buffer_len``."""
    if offset < 0:
        raise Error("offset: negative offset is not supported: " + String(offset))
    if width < 0:
        raise Error(
            "buffer: "
            + String(context)
            + " requires a non-negative width, got "
            + String(width)
        )
    if offset > buffer_len or width > buffer_len - offset:
        raise Error(
            "buffer: "
            + String(context)
            + " requires "
            + String(width)
            + " bytes at offset "
            + String(offset)
            + ", buffer has "
            + String(buffer_len)
            + " bytes"
        )


def append_uint_bits(
    mut out: List[UInt8], bits: UInt64, width: Int, endian: Endian
):
    """Append ``width`` bytes of ``bits`` in ``endian`` order to ``out``."""
    var little = endian == Endian.little
    for index in range(width):
        var shift_index = index if little else width - 1 - index
        var shift = UInt64(shift_index * 8)
        out.append(UInt8((bits >> shift) & UInt64(0xFF)))


def write_uint_bits_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    bits: UInt64,
    width: Int,
    endian: Endian,
    context: StaticString,
) raises:
    """Write ``width`` bytes of ``bits`` at ``offset`` after a bounds check."""
    check_buffer_range(len(buffer), offset, width, context)
    var little = endian == Endian.little
    for index in range(width):
        var shift_index = index if little else width - 1 - index
        var shift = UInt64(shift_index * 8)
        buffer[offset + index] = UInt8((bits >> shift) & UInt64(0xFF))


def read_uint_bits_at(
    buffer: Span[UInt8, _],
    offset: Int,
    width: Int,
    endian: Endian,
    context: StaticString,
) raises -> UInt64:
    """Read ``width`` bytes at ``offset`` into integer bits after a bounds check."""
    check_buffer_range(len(buffer), offset, width, context)
    var little = endian == Endian.little
    var bits: UInt64 = 0
    for index in range(width):
        var shift_index = index if little else width - 1 - index
        var shift = UInt64(shift_index * 8)
        bits |= UInt64(buffer[offset + index]) << shift
    return bits


def float64_to_f16_bits(value: Float64) raises -> UInt16:
    """Convert a Float64 to binary16, rejecting finite overflow like CPython."""
    var bits: UInt64 = UInt64(value.to_bits())
    var exponent = (bits >> UInt64(52)) & UInt64(0x7FF)
    if exponent == UInt64(0x7FF):
        # Infinities and NaNs are representable in binary16.
        var special = Float16(value)
        return UInt16(special.to_bits())
    if value >= 65520.0 or value <= -65520.0:
        raise Error("value: float too large to pack with e format")
    var half = Float16(value)
    var hbits: UInt16 = UInt16(half.to_bits())
    if (hbits & UInt16(0x7C00)) == UInt16(0x7C00):
        raise Error("value: float too large to pack with e format")
    return hbits


def float64_to_f32_bits(value: Float64) raises -> UInt32:
    """Convert a Float64 to binary32, rejecting finite overflow like CPython."""
    var bits: UInt64 = UInt64(value.to_bits())
    var exponent = (bits >> UInt64(52)) & UInt64(0x7FF)
    if exponent == UInt64(0x7FF):
        var special = Float32(value)
        return UInt32(special.to_bits())
    if value >= 3.4028235677973366e38 or value <= -3.4028235677973366e38:
        raise Error("value: float too large to pack with f format")
    var single = Float32(value)
    var fbits: UInt32 = UInt32(single.to_bits())
    if (fbits & UInt32(0x7F800000)) == UInt32(0x7F800000):
        raise Error("value: float too large to pack with f format")
    return fbits


def f16_bits_to_float64(bits: UInt16) -> Float64:
    """Widen binary16 bits to Float64."""
    return Float64(Float16(from_bits=bits))


def f32_bits_to_float64(bits: UInt32) -> Float64:
    """Widen binary32 bits to Float64."""
    return Float64(Float32(from_bits=bits))


def f64_bits_to_float64(bits: UInt64) -> Float64:
    """Reinterpret binary64 bits as Float64."""
    return bitcast[DType.float64, 1](bits)
