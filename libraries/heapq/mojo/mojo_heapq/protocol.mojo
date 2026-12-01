"""Private framed transport helpers for the Heapq test/compatibility CLI."""

from std.collections import List
from std.io import RawFileDescriptor
from std.memory import bitcast


comptime MAX_FRAME_BYTES: Int = 64 * 1024 * 1024
comptime HEADER_BYTES: Int = 4

comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1


def read_exact(mut fd: RawFileDescriptor, mut buffer: List[UInt8]) raises -> Int:
    var filled = 0
    var total = len(buffer)
    while filled < total:
        var view = Span(buffer)
        var count = fd.read_bytes(view[filled:])
        if count == 0:
            return filled
        filled += count
    return filled


def write_all(mut fd: RawFileDescriptor, payload: Span[UInt8, _]):
    var offset = 0
    var total = len(payload)
    while offset < total:
        var end = offset + 4096
        if end > total:
            end = total
        fd.write_bytes(payload[offset:end])
        offset = end


def decode_u32_be(bytes: Span[UInt8, _]) raises -> UInt32:
    if len(bytes) < 4:
        raise Error("malformed frame: expected a 4-byte integer")
    return (
        (UInt32(bytes[0]) << 24)
        | (UInt32(bytes[1]) << 16)
        | (UInt32(bytes[2]) << 8)
        | UInt32(bytes[3])
    )


def decode_i64_be(bytes: Span[UInt8, _]) raises -> Int64:
    if len(bytes) < 8:
        raise Error("malformed frame: expected an 8-byte integer")
    var bits = UInt64(0)
    for index in range(8):
        bits = (bits << 8) | UInt64(bytes[index])
    return bitcast[DType.int64, 1](SIMD[DType.uint64, 1](bits))[0]


def append_u32_be(mut out: List[UInt8], value: UInt32):
    out.append(UInt8((value >> 24) & 0xFF))
    out.append(UInt8((value >> 16) & 0xFF))
    out.append(UInt8((value >> 8) & 0xFF))
    out.append(UInt8(value & 0xFF))


def append_i64_be(mut out: List[UInt8], value: Int64):
    var bits = bitcast[DType.uint64, 1](SIMD[DType.int64, 1](value))[0]
    for shift in range(56, -8, -8):
        out.append(UInt8((bits >> UInt64(shift)) & 0xFF))


def read_frame(mut fd: RawFileDescriptor, mut body: List[UInt8]) raises -> Bool:
    var header = List[UInt8](capacity=HEADER_BYTES)
    for _ in range(HEADER_BYTES):
        header.append(0)
    var header_read = read_exact(fd, header)
    if header_read == 0:
        return False
    if header_read != HEADER_BYTES:
        raise Error("malformed frame: truncated length prefix")

    var length = Int(decode_u32_be(Span(header)))
    if length > MAX_FRAME_BYTES:
        raise Error("malformed frame: frame exceeds size limit")

    body = List[UInt8](capacity=length)
    for _ in range(length):
        body.append(0)
    if read_exact(fd, body) != length:
        raise Error("malformed frame: truncated body")
    return True


def write_frame(mut fd: RawFileDescriptor, status: UInt8, payload: Span[UInt8, _]):
    var frame = List[UInt8](capacity=HEADER_BYTES + 1 + len(payload))
    append_u32_be(frame, UInt32(1 + len(payload)))
    frame.append(status)
    for byte in payload:
        frame.append(byte)
    write_all(fd, Span(frame))
