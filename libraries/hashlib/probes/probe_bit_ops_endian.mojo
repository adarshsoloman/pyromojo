"""Probe 32/64-bit arithmetic, masking, casts, and big-endian load/store."""

from std.collections import List


def load_be_u32(data: Span[UInt8, _], offset: Int) -> UInt32:
    return (
        (UInt32(data[offset]) << 24)
        | (UInt32(data[offset + 1]) << 16)
        | (UInt32(data[offset + 2]) << 8)
        | UInt32(data[offset + 3])
    )


def store_be_u32(mut output: List[UInt8], value: UInt32):
    output.append(UInt8((value >> 24) & 0xFF))
    output.append(UInt8((value >> 16) & 0xFF))
    output.append(UInt8((value >> 8) & 0xFF))
    output.append(UInt8(value & 0xFF))


def rotr32(value: UInt32, count: UInt32) -> UInt32:
    return (value >> count) | (value << (UInt32(32) - count))


def rotr64(value: UInt64, count: UInt64) -> UInt64:
    return (value >> count) | (value << (UInt64(64) - count))


def main():
    var bytes = List[UInt8](capacity=4)
    bytes.append(0x12)
    bytes.append(0x34)
    bytes.append(0x56)
    bytes.append(0x78)
    var loaded = load_be_u32(Span(bytes), 0)
    var output = List[UInt8](capacity=4)
    store_be_u32(output, loaded)
    var x: UInt32 = 0x12345678
    var y: UInt64 = 0x0123456789ABCDEF
    var hi = (y >> 32).cast[DType.uint32]()
    var lo = (y & 0xFFFFFFFF).cast[DType.uint32]()
    print(
        "loaded:",
        loaded,
        "roundtrip_equal:",
        loaded == 0x12345678,
        "out0:",
        output[0],
        "rotr32:",
        rotr32(x, 8),
        "rotr64:",
        rotr64(y, 8),
        "hi:",
        hi,
        "lo:",
        lo,
        "wrap_mul:",
        x * 0x9E3779B9,
        "mask16:",
        x & 0xFFFF,
    )
