"""Private framed CLI used by base64's Python differential tests."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_base64 import (
    A85DecodeOptions,
    A85EncodeOptions,
    B32DecodeOptions,
    B64DecodeOptions,
    B64EncodeOptions,
    a85decode,
    a85encode,
    b16decode,
    b16encode,
    b32decode,
    b32encode,
    b32hexdecode,
    b32hexencode,
    b64decode,
    b64encode,
    b85decode,
    b85encode,
    decodebytes,
    encodebytes,
    standard_b64decode,
    standard_b64encode,
    urlsafe_b64decode,
    urlsafe_b64encode,
)


comptime MAX_FRAME_BYTES: Int = 64 * 1024 * 1024
comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1

comptime OP_B16ENCODE: UInt8 = 1
comptime OP_B16DECODE: UInt8 = 2
comptime OP_B32ENCODE: UInt8 = 3
comptime OP_B32DECODE: UInt8 = 4
comptime OP_B32HEXENCODE: UInt8 = 5
comptime OP_B32HEXDECODE: UInt8 = 6
comptime OP_B64ENCODE: UInt8 = 7
comptime OP_B64DECODE: UInt8 = 8
comptime OP_STANDARD_B64ENCODE: UInt8 = 9
comptime OP_STANDARD_B64DECODE: UInt8 = 10
comptime OP_URLSAFE_B64ENCODE: UInt8 = 11
comptime OP_URLSAFE_B64DECODE: UInt8 = 12
comptime OP_ENCODEBYTES: UInt8 = 13
comptime OP_DECODEBYTES: UInt8 = 14
comptime OP_B85ENCODE: UInt8 = 15
comptime OP_B85DECODE: UInt8 = 16
comptime OP_A85ENCODE: UInt8 = 17
comptime OP_A85DECODE: UInt8 = 18

comptime FLAG_VALIDATE: UInt8 = 1
comptime FLAG_CASEFOLD: UInt8 = 2
comptime FLAG_PAD: UInt8 = 4
comptime FLAG_FOLDSPACES: UInt8 = 8
comptime FLAG_ADOBE: UInt8 = 16
comptime FLAG_IGNORECHARS_PRESENT: UInt8 = 32
comptime FLAG_ALTCHARS_PRESENT: UInt8 = 64
comptime FLAG_MAP01_PRESENT: UInt8 = 128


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


def read_bytes_list(view: Span[UInt8, _], mut offset: Int) raises -> List[UInt8]:
    var size = Int(read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("request: truncated bytes")
    var result = List[UInt8](capacity=size)
    for _ in range(size):
        result.append(view[offset])
        offset += 1
    return result^


def send_error(mut stdout: RawFileDescriptor, message: String) raises:
    var payload = List[UInt8](capacity=message.byte_length())
    for byte in message.as_bytes():
        payload.append(byte)
    write_frame(stdout, STATUS_ERROR, Span(payload))


def send_ok(mut stdout: RawFileDescriptor, payload: List[UInt8]) raises:
    write_frame(stdout, STATUS_OK, Span(payload))


def write_frame(
    mut fd: RawFileDescriptor, status: UInt8, payload: Span[UInt8, _]
) raises:
    var frame = List[UInt8](capacity=9 + len(payload))
    append_u32(frame, UInt32(5 + len(payload)))
    frame.append(status)
    append_u32(frame, UInt32(len(payload)))
    for byte in payload:
        frame.append(byte)
    write_all(fd, Span(frame))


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


def has_flag(flags: UInt8, flag: UInt8) -> Bool:
    return (flags & flag) != 0


def handle_request(mut body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    if len(body) == 0:
        raise Error("request: empty body")
    var view = Span(body)
    var cursor = 0
    var opcode = read_u8(view, cursor)
    var flags = read_u8(view, cursor)
    var wrapcol = Int(read_i64(view, cursor))
    var altchars = read_bytes_list(view, cursor)
    var map01 = read_bytes_list(view, cursor)
    var ignorechars = read_bytes_list(view, cursor)
    var data = read_bytes_list(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")

    var validation = has_flag(flags, FLAG_VALIDATE)
    var casefold = has_flag(flags, FLAG_CASEFOLD)
    var pad = has_flag(flags, FLAG_PAD)
    var foldspaces = has_flag(flags, FLAG_FOLDSPACES)
    var adobe = has_flag(flags, FLAG_ADOBE)
    var ignorechars_present = has_flag(flags, FLAG_IGNORECHARS_PRESENT)
    var altchars_present = has_flag(flags, FLAG_ALTCHARS_PRESENT)
    var map01_present = has_flag(flags, FLAG_MAP01_PRESENT)

    var result: List[UInt8]
    if opcode == OP_B16ENCODE:
        result = b16encode(Span(data))
    elif opcode == OP_B16DECODE:
        result = b16decode(Span(data), casefold)
    elif opcode == OP_B32ENCODE:
        result = b32encode(Span(data))
    elif opcode == OP_B32DECODE:
        var options = B32DecodeOptions()
        options.casefold = casefold
        if map01_present:
            options = B32DecodeOptions.with_map01(Span(map01))
            options.casefold = casefold
        result = b32decode(Span(data), options)
    elif opcode == OP_B32HEXENCODE:
        result = b32hexencode(Span(data))
    elif opcode == OP_B32HEXDECODE:
        result = b32hexdecode(Span(data), casefold)
    elif opcode == OP_B64ENCODE:
        var options = B64EncodeOptions()
        if altchars_present:
            options = B64EncodeOptions.with_altchars(Span(altchars))
        result = b64encode(Span(data), options)
    elif opcode == OP_B64DECODE:
        var options = B64DecodeOptions()
        if altchars_present:
            options = B64DecodeOptions.with_altchars(Span(altchars))
        options.validate = validation
        result = b64decode(Span(data), options)
    elif opcode == OP_STANDARD_B64ENCODE:
        result = standard_b64encode(Span(data))
    elif opcode == OP_STANDARD_B64DECODE:
        result = standard_b64decode(Span(data), validation)
    elif opcode == OP_URLSAFE_B64ENCODE:
        result = urlsafe_b64encode(Span(data))
    elif opcode == OP_URLSAFE_B64DECODE:
        result = urlsafe_b64decode(Span(data), validation)
    elif opcode == OP_ENCODEBYTES:
        result = encodebytes(Span(data))
    elif opcode == OP_DECODEBYTES:
        result = decodebytes(Span(data))
    elif opcode == OP_B85ENCODE:
        result = b85encode(Span(data), pad)
    elif opcode == OP_B85DECODE:
        result = b85decode(Span(data))
    elif opcode == OP_A85ENCODE:
        var options = A85EncodeOptions()
        options.foldspaces = foldspaces
        options.wrapcol = wrapcol
        options.pad = pad
        options.adobe = adobe
        result = a85encode(Span(data), options)
    elif opcode == OP_A85DECODE:
        var options = A85DecodeOptions()
        if ignorechars_present:
            options = A85DecodeOptions.from_ignorechars(Span(ignorechars))
        options.foldspaces = foldspaces
        options.adobe = adobe
        result = a85decode(Span(data), options)
    else:
        raise Error("request: unknown opcode " + String(Int(opcode)))

    send_ok(stdout, result)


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
