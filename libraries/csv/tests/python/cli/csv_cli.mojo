"""Private framed development CLI for CSV smoke tests (not public API)."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_csv import (
    Dialect,
    ReaderOptions,
    get_dialect,
    list_dialects,
    parse_csv,
    write_csv,
)


comptime MAX_FRAME_BYTES: Int = 64 * 1024 * 1024
comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1

comptime OP_PARSE: UInt8 = 1
comptime OP_WRITE: UInt8 = 2
comptime OP_GET_DIALECT: UInt8 = 3
comptime OP_LIST_DIALECTS: UInt8 = 4

comptime DFLAG_HAS_QUOTE: UInt8 = 1
comptime DFLAG_HAS_ESCAPE: UInt8 = 2
comptime DFLAG_DOUBLEQUOTE: UInt8 = 4
comptime DFLAG_SKIPINITIALSPACE: UInt8 = 8
comptime DFLAG_STRICT: UInt8 = 16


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
    for shift in range(56, -1, -8):
        out.append(UInt8((value >> UInt64(shift)) & UInt64(0xFF)))


def append_i64(mut out: List[UInt8], value: Int):
    append_u64(out, UInt64(Int64(value)))


def append_string(mut out: List[UInt8], text: String):
    var size = text.byte_length()
    append_u32(out, UInt32(size))
    for byte in text.as_bytes():
        out.append(byte)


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


def read_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int:
    return Int(Int64(from_bits=read_u64(view, offset)))


def read_bytes_list(view: Span[UInt8, _], mut offset: Int) raises -> List[UInt8]:
    var size = Int(read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("request: truncated bytes")
    var result = List[UInt8](capacity=size)
    for _ in range(size):
        result.append(view[offset])
        offset += 1
    return result^


def read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var bytes = read_bytes_list(view, offset)
    return String(from_utf8=Span(bytes))


def read_rows(
    view: Span[UInt8, _], mut offset: Int
) raises -> List[List[String]]:
    var row_count = Int(read_u32(view, offset))
    if row_count > len(view):
        raise Error("request: row count exceeds frame")
    var rows = List[List[String]]()
    for _ in range(row_count):
        var field_count = Int(read_u32(view, offset))
        if field_count > len(view):
            raise Error("request: field count exceeds frame")
        var row = List[String]()
        for _ in range(field_count):
            row.append(read_string(view, offset))
        rows.append(row^)
    return rows^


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


def has_flag(flags: UInt8, flag: UInt8) -> Bool:
    return (flags & flag) != 0


def handle_request(mut body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    if len(body) == 0:
        raise Error("request: empty body")
    var view = Span(body)
    var cursor = 0
    var opcode = read_u8(view, cursor)
    var flags = read_u8(view, cursor)
    var delimiter = read_string(view, cursor)
    var quotechar = read_string(view, cursor)
    var escapechar = read_string(view, cursor)
    var lineterminator = read_string(view, cursor)
    var quoting = read_i64(view, cursor)
    var field_limit = read_i64(view, cursor)

    var dialect = Dialect()
    dialect.delimiter = delimiter
    dialect.quotechar = quotechar
    dialect.has_quotechar = has_flag(flags, DFLAG_HAS_QUOTE)
    dialect.escapechar = escapechar
    dialect.has_escapechar = has_flag(flags, DFLAG_HAS_ESCAPE)
    dialect.doublequote = has_flag(flags, DFLAG_DOUBLEQUOTE)
    dialect.skipinitialspace = has_flag(flags, DFLAG_SKIPINITIALSPACE)
    dialect.lineterminator = lineterminator
    dialect.quoting = quoting
    dialect.strict = has_flag(flags, DFLAG_STRICT)

    if opcode == OP_PARSE:
        var text = read_string(view, cursor)
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var options = ReaderOptions.with_field_size_limit(field_limit)
        var rows = parse_csv(text, dialect, options)
        var payload = List[UInt8]()
        append_u32(payload, UInt32(len(rows)))
        for key in range(len(rows)):
            append_u32(payload, UInt32(len(rows[key])))
            for index in range(len(rows[key])):
                append_string(payload, rows[key][index])
        send_ok(stdout, payload)
    elif opcode == OP_WRITE:
        var rows = read_rows(view, cursor)
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var output = write_csv(rows, dialect)
        var payload = List[UInt8]()
        append_string(payload, output)
        send_ok(stdout, payload)
    elif opcode == OP_GET_DIALECT:
        var name = read_string(view, cursor)
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var found = get_dialect(name)
        var payload = List[UInt8]()
        var out_flags: UInt8 = 0
        if found.has_quotechar:
            out_flags |= DFLAG_HAS_QUOTE
        if found.has_escapechar:
            out_flags |= DFLAG_HAS_ESCAPE
        if found.doublequote:
            out_flags |= DFLAG_DOUBLEQUOTE
        if found.skipinitialspace:
            out_flags |= DFLAG_SKIPINITIALSPACE
        if found.strict:
            out_flags |= DFLAG_STRICT
        payload.append(out_flags)
        append_string(payload, found.delimiter)
        append_string(payload, found.quotechar)
        append_string(payload, found.escapechar)
        append_string(payload, found.lineterminator)
        append_i64(payload, found.quoting)
        send_ok(stdout, payload)
    elif opcode == OP_LIST_DIALECTS:
        if cursor != len(view):
            raise Error("request: trailing bytes")
        var names = list_dialects()
        var payload = List[UInt8]()
        append_u32(payload, UInt32(len(names)))
        for index in range(len(names)):
            append_string(payload, names[index])
        send_ok(stdout, payload)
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
