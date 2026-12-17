"""Private framed CLI used only by struct's Python differential tests."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_struct import (
    SV_BOOL,
    SV_BYTES,
    SV_FLOAT,
    SV_INT,
    SV_UINT,
    StructFormat,
    StructValue,
    calcsize,
    iter_unpack,
    pack,
    pack_into,
    unpack,
    unpack_from,
)
from mojo_struct.codec import f64_bits_to_float64


comptime MAX_FRAME_BYTES: Int = 64 * 1024 * 1024
comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1

comptime OP_CALCSIZE: UInt8 = 1
comptime OP_PACK: UInt8 = 2
comptime OP_UNPACK: UInt8 = 3
comptime OP_PACK_INTO: UInt8 = 4
comptime OP_UNPACK_FROM: UInt8 = 5
comptime OP_ITER_UNPACK: UInt8 = 6
comptime OP_FORMAT_INFO: UInt8 = 7
comptime OP_FORMAT_PACK: UInt8 = 8
comptime OP_FORMAT_UNPACK: UInt8 = 9
comptime OP_FORMAT_PACK_INTO: UInt8 = 10
comptime OP_FORMAT_UNPACK_FROM: UInt8 = 11
comptime OP_FORMAT_ITER_UNPACK: UInt8 = 12

comptime TAG_INT: UInt8 = 0
comptime TAG_UINT: UInt8 = 1
comptime TAG_FLOAT: UInt8 = 2
comptime TAG_BOOL: UInt8 = 3
comptime TAG_BYTES: UInt8 = 4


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


def write_all(mut fd: RawFileDescriptor, payload: Span[UInt8, _]) raises:
    var offset = 0
    var total = len(payload)
    while offset < total:
        var end = offset + 4096
        if end > total:
            end = total
        fd.write_bytes(payload[offset:end])
        offset = end


def append_u32(mut out: List[UInt8], value: UInt32):
    out.append(UInt8((value >> 24) & 0xFF))
    out.append(UInt8((value >> 16) & 0xFF))
    out.append(UInt8((value >> 8) & 0xFF))
    out.append(UInt8(value & 0xFF))


def append_u64(mut out: List[UInt8], value: UInt64):
    for shift in range(56, -8, -8):
        out.append(UInt8((value >> UInt64(shift)) & UInt64(0xFF)))


def append_string(mut out: List[UInt8], text: String):
    var raw = text.as_bytes()
    append_u32(out, UInt32(len(raw)))
    for byte in raw:
        out.append(byte)


def append_bytes(mut out: List[UInt8], data: Span[UInt8, _]):
    append_u32(out, UInt32(len(data)))
    for byte in data:
        out.append(byte)


def append_value(mut out: List[UInt8], value: StructValue) raises:
    if value.kind == SV_INT:
        out.append(TAG_INT)
        append_u64(out, UInt64(value.int_bits))
    elif value.kind == SV_UINT:
        out.append(TAG_UINT)
        append_u64(out, value.uint_value)
    elif value.kind == SV_FLOAT:
        out.append(TAG_FLOAT)
        append_u64(out, UInt64(value.float_value.to_bits()))
    elif value.kind == SV_BOOL:
        out.append(TAG_BOOL)
        if value.bool_value:
            out.append(1)
        else:
            out.append(0)
    elif value.kind == SV_BYTES:
        out.append(TAG_BYTES)
        append_bytes(out, Span(value.bytes_value))
    else:
        raise Error("response: unknown StructValue kind")


def append_values(mut out: List[UInt8], values: List[StructValue]) raises:
    append_u32(out, UInt32(len(values)))
    for value in values:
        append_value(out, value)


def append_record_list(mut out: List[UInt8], records: List[List[StructValue]]) raises:
    append_u32(out, UInt32(len(records)))
    for record in records:
        append_values(out, record)


def read_u8(view: Span[UInt8, _], mut offset: Int) raises -> UInt8:
    if offset >= len(view):
        raise Error("request: truncated u8")
    var value = view[offset]
    offset += 1
    return value


def read_u32(view: Span[UInt8, _], mut offset: Int) raises -> UInt32:
    if offset > len(view) or len(view) - offset < 4:
        raise Error("request: truncated u32")
    var value = (UInt32(view[offset]) << 24) | (UInt32(view[offset + 1]) << 16)
    value |= (UInt32(view[offset + 2]) << 8) | UInt32(view[offset + 3])
    offset += 4
    return value


def read_u64(view: Span[UInt8, _], mut offset: Int) raises -> UInt64:
    if offset > len(view) or len(view) - offset < 8:
        raise Error("request: truncated u64")
    var value: UInt64 = 0
    for _ in range(8):
        value = (value << 8) | UInt64(view[offset])
        offset += 1
    return value


def read_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int64:
    return Int64(from_bits=read_u64(view, offset))


def read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("request: truncated string")
    var value = String(from_utf8=view[offset : offset + size])
    offset += size
    return value


def read_bytes_list(
    view: Span[UInt8, _], mut offset: Int
) raises -> List[UInt8]:
    var size = Int(read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("request: truncated bytes")
    var result = List[UInt8](capacity=size)
    for _ in range(size):
        result.append(view[offset])
        offset += 1
    return result^


def read_value(view: Span[UInt8, _], mut offset: Int) raises -> StructValue:
    var tag = read_u8(view, offset)
    if tag == TAG_INT:
        return StructValue.from_int(Int64(from_bits=read_u64(view, offset)))
    if tag == TAG_UINT:
        return StructValue.from_uint(read_u64(view, offset))
    if tag == TAG_FLOAT:
        return StructValue.from_float(f64_bits_to_float64(read_u64(view, offset)))
    if tag == TAG_BOOL:
        return StructValue.from_bool(read_u8(view, offset) != 0)
    if tag == TAG_BYTES:
        var raw = read_bytes_list(view, offset)
        return StructValue.from_bytes(Span(raw))
    raise Error("request: unknown value tag " + String(Int(tag)))


def read_values(view: Span[UInt8, _], mut offset: Int) raises -> List[StructValue]:
    var count = Int(read_u32(view, offset))
    if count > len(view) - offset:
        raise Error("request: value count exceeds payload")
    var values = List[StructValue](capacity=count)
    for _ in range(count):
        values.append(read_value(view, offset))
    return values^


def send_error(mut stdout: RawFileDescriptor, message: String) raises:
    var payload = List[UInt8](capacity=message.byte_length())
    for byte in message.as_bytes():
        payload.append(byte)
    write_frame(stdout, STATUS_ERROR, Span(payload))


def send_ok(mut stdout: RawFileDescriptor, payload: List[UInt8]) raises:
    write_frame(stdout, STATUS_OK, Span(payload))


def read_frame(mut fd: RawFileDescriptor, mut body: List[UInt8]) raises -> Bool:
    var header = List[UInt8](capacity=4)
    for _ in range(4):
        header.append(0)
    var header_read = read_exact(fd, header)
    if header_read == 0:
        return False
    if header_read != 4:
        raise Error("framing error: truncated header")
    var view = Span(header)
    var header_offset = 0
    var length = Int(read_u32(view, header_offset))
    if length > MAX_FRAME_BYTES:
        raise Error("framing error: frame length exceeds limit")
    body = List[UInt8](capacity=length)
    for _ in range(length):
        body.append(0)
    if read_exact(fd, body) != length:
        raise Error("framing error: truncated body")
    return True


def write_frame(mut fd: RawFileDescriptor, status: UInt8, payload: Span[UInt8, _]) raises:
    var frame = List[UInt8](capacity=5 + len(payload))
    append_u32(frame, UInt32(1 + len(payload)))
    frame.append(status)
    for byte in payload:
        frame.append(byte)
    write_all(fd, Span(frame))


def _pack_into_module(
    format_string: String,
    mut buffer: List[UInt8],
    offset: Int,
    values: Span[StructValue, _],
) raises:
    var view = Span[mut=True](buffer)
    pack_into(format_string, view, offset, values)


def _pack_into_format(
    compiled: StructFormat,
    mut buffer: List[UInt8],
    offset: Int,
    values: Span[StructValue, _],
) raises:
    var view = Span[mut=True](buffer)
    compiled.pack_into(view, offset, values)


def _send_pack_into_result(
    mut stdout: RawFileDescriptor, error_message: String, buffer: List[UInt8]
) raises:
    var payload = List[UInt8](capacity=4 + error_message.byte_length() + 4 + len(buffer))
    append_string(payload, error_message)
    append_bytes(payload, Span(buffer))
    send_ok(stdout, payload)


def handle_request(mut body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    if len(body) == 0:
        raise Error("request: empty body")
    var view = Span(body)
    var cursor = 0
    var opcode = read_u8(view, cursor)
    var format_string = read_string(view, cursor)

    if opcode == OP_CALCSIZE:
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var payload = List[UInt8](capacity=8)
        append_u64(payload, UInt64(calcsize(format_string)))
        send_ok(stdout, payload)
        return

    if opcode == OP_PACK or opcode == OP_FORMAT_PACK:
        var values = read_values(view, cursor)
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var encoded: List[UInt8]
        if opcode == OP_PACK:
            encoded = pack(format_string, Span(values))
        else:
            var compiled = StructFormat(format_string)
            encoded = compiled.pack(Span(values))
        var payload = List[UInt8](capacity=4 + len(encoded))
        append_bytes(payload, Span(encoded))
        send_ok(stdout, payload)
        return

    if opcode == OP_UNPACK or opcode == OP_FORMAT_UNPACK:
        var buffer = read_bytes_list(view, cursor)
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var decoded: List[StructValue]
        if opcode == OP_UNPACK:
            decoded = unpack(format_string, Span(buffer))
        else:
            var compiled = StructFormat(format_string)
            decoded = compiled.unpack(Span(buffer))
        var payload = List[UInt8]()
        append_values(payload, decoded)
        send_ok(stdout, payload)
        return

    if opcode == OP_UNPACK_FROM or opcode == OP_FORMAT_UNPACK_FROM:
        var buffer = read_bytes_list(view, cursor)
        var offset = Int(read_i64(view, cursor))
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var decoded: List[StructValue]
        if opcode == OP_UNPACK_FROM:
            decoded = unpack_from(format_string, Span(buffer), offset)
        else:
            var compiled = StructFormat(format_string)
            decoded = compiled.unpack_from(Span(buffer), offset)
        var payload = List[UInt8]()
        append_values(payload, decoded)
        send_ok(stdout, payload)
        return

    if opcode == OP_ITER_UNPACK or opcode == OP_FORMAT_ITER_UNPACK:
        var buffer = read_bytes_list(view, cursor)
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var records: List[List[StructValue]]
        if opcode == OP_ITER_UNPACK:
            records = iter_unpack(format_string, Span(buffer))
        else:
            var compiled = StructFormat(format_string)
            records = compiled.iter_unpack(Span(buffer))
        var payload = List[UInt8]()
        append_record_list(payload, records)
        send_ok(stdout, payload)
        return

    if opcode == OP_PACK_INTO or opcode == OP_FORMAT_PACK_INTO:
        var buffer = read_bytes_list(view, cursor)
        var offset = Int(read_i64(view, cursor))
        var values = read_values(view, cursor)
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var error_message = String("")
        try:
            if opcode == OP_PACK_INTO:
                _pack_into_module(format_string, buffer, offset, Span(values))
            else:
                var compiled = StructFormat(format_string)
                _pack_into_format(compiled, buffer, offset, Span(values))
        except error:
            error_message = String(error)
        _send_pack_into_result(stdout, error_message, buffer)
        return

    if opcode == OP_FORMAT_INFO:
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var compiled = StructFormat(format_string)
        var fields = compiled.fields()
        var payload = List[UInt8]()
        append_string(payload, compiled.format())
        append_u64(payload, UInt64(compiled.size()))
        append_u32(payload, UInt32(len(fields)))
        for field in fields:
            payload.append(field.symbol)
            append_u64(payload, UInt64(field.count))
            append_u64(payload, UInt64(field.offset))
            append_u64(payload, UInt64(field.size))
            append_u64(payload, UInt64(field.alignment))
        send_ok(stdout, payload)
        return

    raise Error("request: unknown opcode " + String(Int(opcode)))


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    while True:
        var body = List[UInt8]()
        try:
            if not read_frame(stdin, body):
                return
        except error:
            send_error(stdout, String(error))
            return
        try:
            handle_request(body, stdout)
        except error:
            send_error(stdout, String(error))
