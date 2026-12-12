"""Shared framed transport helpers for the Difflib differential CLIs."""

from std.collections import List
from std.io import RawFileDescriptor
from std.memory import bitcast

from mojo_difflib import Match, Opcode


comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1
comptime MAX_FRAME_BYTES: Int = 32 * 1024 * 1024


def read_exact(mut fd: RawFileDescriptor, mut buffer: List[UInt8]) raises -> Int:
    var filled = 0
    while filled < len(buffer):
        var view = Span(buffer)
        var count = fd.read_bytes(view[filled:])
        if count == 0:
            return filled
        filled += count
    return filled


def write_all(mut fd: RawFileDescriptor, payload: Span[UInt8, _]):
    var offset = 0
    while offset < len(payload):
        var end = offset + 4096
        if end > len(payload):
            end = len(payload)
        fd.write_bytes(payload[offset:end])
        offset = end


def decode_u32(view: Span[UInt8, _], mut offset: Int) raises -> UInt32:
    if offset + 4 > len(view):
        raise Error("malformed request: truncated u32")
    var value = (UInt32(view[offset]) << 24) | (UInt32(view[offset + 1]) << 16)
    value |= (UInt32(view[offset + 2]) << 8) | UInt32(view[offset + 3])
    offset += 4
    return value


def decode_u64(view: Span[UInt8, _], mut offset: Int) raises -> UInt64:
    if offset + 8 > len(view):
        raise Error("malformed request: truncated u64")
    var value = UInt64(0)
    for _ in range(8):
        value = (value << 8) | UInt64(view[offset])
        offset += 1
    return value


def decode_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int64:
    return bitcast[DType.int64, 1](SIMD[DType.uint64, 1](decode_u64(view, offset)))[0]


def decode_f64(view: Span[UInt8, _], mut offset: Int) raises -> Float64:
    return bitcast[DType.float64, 1](SIMD[DType.uint64, 1](decode_u64(view, offset)))[0]


def decode_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(decode_u32(view, offset))
    if offset + size > len(view):
        raise Error("malformed request: truncated UTF-8 value")
    var value = String(from_utf8=view[offset : offset + size])
    offset += size
    return value


def decode_int_list(view: Span[UInt8, _], mut offset: Int, count: Int) raises -> List[Int]:
    var result = List[Int](capacity=count)
    for _ in range(count):
        result.append(Int(decode_i64(view, offset)))
    return result^


def decode_string_list(
    view: Span[UInt8, _], mut offset: Int, count: Int
) raises -> List[String]:
    var result = List[String](capacity=count)
    for _ in range(count):
        result.append(decode_string(view, offset))
    return result^


def append_u32(mut output: List[UInt8], value: UInt32):
    output.append(UInt8((value >> 24) & 0xFF))
    output.append(UInt8((value >> 16) & 0xFF))
    output.append(UInt8((value >> 8) & 0xFF))
    output.append(UInt8(value & 0xFF))


def append_u64(mut output: List[UInt8], value: UInt64):
    for shift in range(56, -8, -8):
        output.append(UInt8((value >> UInt64(shift)) & 0xFF))


def append_i64(mut output: List[UInt8], value: Int):
    var wide = Int64(value)
    append_u64(output, bitcast[DType.uint64, 1](SIMD[DType.int64, 1](wide))[0])


def append_f64(mut output: List[UInt8], value: Float64):
    append_u64(output, bitcast[DType.uint64, 1](SIMD[DType.float64, 1](value))[0])


def append_string(mut output: List[UInt8], value: String):
    var bytes = value.as_bytes()
    append_u32(output, UInt32(len(bytes)))
    for byte in bytes:
        output.append(byte)


def send(mut stdout: RawFileDescriptor, status: UInt8, payload: List[UInt8]):
    var frame = List[UInt8](capacity=5 + len(payload))
    append_u32(frame, UInt32(1 + len(payload)))
    frame.append(status)
    for byte in payload:
        frame.append(byte)
    write_all(stdout, Span(frame))


def send_error(mut stdout: RawFileDescriptor, message: String):
    var payload = List[UInt8]()
    for byte in message.as_bytes():
        payload.append(byte)
    send(stdout, STATUS_ERROR, payload)


def send_blocks(mut stdout: RawFileDescriptor, blocks: List[Match]):
    var payload = List[UInt8]()
    append_u32(payload, UInt32(len(blocks)))
    for block in blocks:
        append_i64(payload, block.a)
        append_i64(payload, block.b)
        append_i64(payload, block.size)
    send(stdout, STATUS_OK, payload)


def append_opcode(mut payload: List[UInt8], code: Opcode):
    var tag: UInt8 = 255
    if code.tag == "equal":
        tag = 0
    elif code.tag == "replace":
        tag = 1
    elif code.tag == "delete":
        tag = 2
    elif code.tag == "insert":
        tag = 3
    payload.append(tag)
    append_i64(payload, code.i1)
    append_i64(payload, code.i2)
    append_i64(payload, code.j1)
    append_i64(payload, code.j2)


def send_opcodes(mut stdout: RawFileDescriptor, codes: List[Opcode]):
    var payload = List[UInt8]()
    append_u32(payload, UInt32(len(codes)))
    for code in codes:
        append_opcode(payload, code)
    send(stdout, STATUS_OK, payload)


def send_groups(mut stdout: RawFileDescriptor, groups: List[List[Opcode]]):
    var payload = List[UInt8]()
    append_u32(payload, UInt32(len(groups)))
    for group in groups:
        append_u32(payload, UInt32(len(group)))
        for code in group:
            append_opcode(payload, code)
    send(stdout, STATUS_OK, payload)


def send_match(mut stdout: RawFileDescriptor, block: Match):
    var payload = List[UInt8]()
    append_i64(payload, block.a)
    append_i64(payload, block.b)
    append_i64(payload, block.size)
    send(stdout, STATUS_OK, payload)


def send_strings(mut stdout: RawFileDescriptor, values: List[String]):
    var payload = List[UInt8]()
    append_u32(payload, UInt32(len(values)))
    for value in values:
        append_string(payload, value)
    send(stdout, STATUS_OK, payload)


def read_frame(mut stdin: RawFileDescriptor, mut body: List[UInt8]) raises -> Bool:
    var header = List[UInt8](capacity=4)
    for _ in range(4):
        header.append(0)
    var header_size = read_exact(stdin, header)
    if header_size == 0:
        return False
    if header_size != 4:
        raise Error("malformed frame: truncated header")
    var header_view = Span(header)
    var header_offset = 0
    var size = Int(decode_u32(header_view, header_offset))
    if size > MAX_FRAME_BYTES:
        raise Error("malformed frame: size limit exceeded")
    body = List[UInt8](capacity=size)
    for _ in range(size):
        body.append(0)
    if read_exact(stdin, body) != size:
        raise Error("malformed frame: truncated body")
    return True
