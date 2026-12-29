"""Private framed CLI for mojo_binascii tests (not public API)."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_binascii import (
    a2b_base64,
    a2b_hex,
    a2b_qp,
    a2b_uu,
    b2a_base64,
    b2a_hex,
    b2a_qp,
    b2a_uu,
    crc32,
    crc_hqx,
    hexlify,
    unhexlify,
)


comptime MAX_FRAME_BYTES: Int = 64 * 1024 * 1024
comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1

comptime OP_A2B_UU: UInt8 = 1
comptime OP_B2A_UU: UInt8 = 2
comptime OP_A2B_BASE64: UInt8 = 3
comptime OP_B2A_BASE64: UInt8 = 4
comptime OP_A2B_QP: UInt8 = 5
comptime OP_B2A_QP: UInt8 = 6
comptime OP_A2B_HEX: UInt8 = 7
comptime OP_B2A_HEX: UInt8 = 8
comptime OP_HEXLIFY: UInt8 = 9
comptime OP_UNHEXLIFY: UInt8 = 10
comptime OP_CRC32: UInt8 = 11
comptime OP_CRC_HQX: UInt8 = 12

comptime FLAG_NEWLINE: UInt8 = 1
comptime FLAG_STRICT: UInt8 = 2
comptime FLAG_QUOTETABS: UInt8 = 4
comptime FLAG_ISTEXT: UInt8 = 8
comptime FLAG_HEADER: UInt8 = 16
comptime FLAG_SEP_PRESENT: UInt8 = 32
comptime FLAG_BACKTICK: UInt8 = 64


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


def read_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int:
    if offset > len(view) or len(view) - offset < 8:
        raise Error("request: truncated i64")
    var bits: UInt64 = 0
    for _ in range(8):
        bits = (bits << 8) | UInt64(view[offset])
        offset += 1
    return Int(Int64(from_bits=bits))


def read_bytes(view: Span[UInt8, _], mut offset: Int) raises -> List[UInt8]:
    var size = Int(read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("request: truncated bytes")
    var result = List[UInt8](capacity=size)
    for _ in range(size):
        result.append(view[offset])
        offset += 1
    return result^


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


def send_ok(mut stdout: RawFileDescriptor, payload: List[UInt8]) raises:
    write_frame(stdout, STATUS_OK, Span(payload))


def send_text(mut stdout: RawFileDescriptor, text: String) raises:
    var payload = List[UInt8](capacity=text.byte_length())
    for byte in text.as_bytes():
        payload.append(byte)
    write_frame(stdout, STATUS_OK, Span(payload))


def send_error(mut stdout: RawFileDescriptor, message: String) raises:
    var payload = List[UInt8](capacity=message.byte_length())
    for byte in message.as_bytes():
        payload.append(byte)
    write_frame(stdout, STATUS_ERROR, Span(payload))


def send_u32_value(mut stdout: RawFileDescriptor, value: UInt32) raises:
    var payload = List[UInt8](capacity=4)
    append_u32(payload, value)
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


def has_flag(flags: UInt8, flag: UInt8) -> Bool:
    return (flags & flag) != 0


def handle_request(mut body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    if len(body) == 0:
        raise Error("request: empty body")
    var view = Span(body)
    var cursor = 0
    var opcode = read_u8(view, cursor)
    var flags = read_u8(view, cursor)
    var option1 = read_i64(view, cursor)
    var option2 = read_i64(view, cursor)
    var data = read_bytes(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")

    if opcode == OP_A2B_UU:
        send_ok(stdout, a2b_uu(Span(data)))
    elif opcode == OP_B2A_UU:
        send_ok(stdout, b2a_uu(Span(data), has_flag(flags, FLAG_BACKTICK)))
    elif opcode == OP_A2B_BASE64:
        send_ok(
            stdout,
            a2b_base64(Span(data), has_flag(flags, FLAG_STRICT)),
        )
    elif opcode == OP_B2A_BASE64:
        send_ok(
            stdout,
            b2a_base64(Span(data), has_flag(flags, FLAG_NEWLINE)),
        )
    elif opcode == OP_A2B_QP:
        send_ok(stdout, a2b_qp(Span(data), has_flag(flags, FLAG_HEADER)))
    elif opcode == OP_B2A_QP:
        send_ok(
            stdout,
            b2a_qp(
                Span(data),
                has_flag(flags, FLAG_QUOTETABS),
                has_flag(flags, FLAG_ISTEXT),
                has_flag(flags, FLAG_HEADER),
            ),
        )
    elif opcode == OP_A2B_HEX:
        send_ok(stdout, a2b_hex(Span(data)))
    elif opcode == OP_B2A_HEX or opcode == OP_HEXLIFY:
        var sep: Optional[UInt8] = None
        if has_flag(flags, FLAG_SEP_PRESENT):
            if option2 < 0 or option2 > 255:
                raise Error("request: separator byte out of range")
            sep = UInt8(option2)
        if opcode == OP_B2A_HEX:
            send_ok(stdout, b2a_hex(Span(data), sep, option1))
        else:
            send_ok(stdout, hexlify(Span(data), sep, option1))
    elif opcode == OP_UNHEXLIFY:
        send_ok(stdout, unhexlify(Span(data)))
    elif opcode == OP_CRC32:
        if option1 < 0 or option1 > 0xFFFFFFFF:
            raise Error("request: crc32 initial value out of range")
        send_u32_value(stdout, crc32(Span(data), UInt32(option1)))
    elif opcode == OP_CRC_HQX:
        if option1 < 0 or option1 > 0xFFFF:
            raise Error("request: crc_hqx initial value out of range")
        send_u32_value(stdout, UInt32(crc_hqx(Span(data), UInt16(option1))))
    else:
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
