"""Private framed development CLI for mojo_re differential tests (not public API)."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_re import (
    Match,
    Pattern,
    compile,
    escape,
    findall,
    finditer,
    fullmatch,
    match_prefix,
    search,
    split,
    sub,
    subn,
)
from mojo_re.compiler import compile_pattern
from mojo_re.engine import DecodedText, MatchBudget, search_first
from mojo_re.parser import parse_pattern
from mojo_re.replacement import append_output
from mojo_re.unicode import append_codepoint

comptime MAX_FRAME_BYTES: Int = 64 * 1024 * 1024
comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1

comptime OP_SEARCH: UInt8 = 1
comptime OP_MATCH: UInt8 = 2
comptime OP_FULLMATCH: UInt8 = 3
comptime OP_FINDALL: UInt8 = 4
comptime OP_FINDITER: UInt8 = 5
comptime OP_SPLIT: UInt8 = 6
comptime OP_SUB: UInt8 = 7
comptime OP_SUBN: UInt8 = 8
comptime OP_ESCAPE: UInt8 = 9
comptime OP_COMPILE: UInt8 = 10
comptime OP_EXPAND: UInt8 = 11
comptime OP_GROUP_NAMED: UInt8 = 12
comptime OP_GROUP_INDEX: UInt8 = 13
comptime OP_SEARCH_TOP: UInt8 = 14
comptime OP_MATCH_PREFIX_TOP: UInt8 = 15
comptime OP_FULLMATCH_TOP: UInt8 = 16
comptime OP_FINDALL_TOP: UInt8 = 17
comptime OP_FINDITER_TOP: UInt8 = 18
comptime OP_SPLIT_TOP: UInt8 = 19
comptime OP_SUB_TOP: UInt8 = 20
comptime OP_SUBN_TOP: UInt8 = 21
comptime OP_BUDGET_SEARCH: UInt8 = 22
comptime OP_OUTPUT_GUARD: UInt8 = 23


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


def read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("request: truncated string")
    var bytes = List[UInt8](capacity=size)
    for _ in range(size):
        bytes.append(view[offset])
        offset += 1
    return String(from_utf8=Span(bytes))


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


def payload_of(text: String) -> List[UInt8]:
    var payload = List[UInt8](capacity=text.byte_length())
    for byte in text.as_bytes():
        payload.append(byte)
    return payload^


def send_text(mut stdout: RawFileDescriptor, text: String) raises:
    var payload = payload_of(text)
    write_frame(stdout, STATUS_OK, Span(payload))


def send_error(mut stdout: RawFileDescriptor, message: String) raises:
    var payload = payload_of(message)
    write_frame(stdout, STATUS_ERROR, Span(payload))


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


def hex_digit(value: Int) raises -> String:
    var out = String("")
    if value < 10:
        append_codepoint(out, 48 + value)
    else:
        append_codepoint(out, 87 + value)
    return out^


def quote_json(text: String) raises -> String:
    var out = String("\"")
    for cp in text.codepoints():
        var c = Int(cp)
        if c == 92:
            out += "\\\\"
        elif c == 34:
            out += "\\\""
        elif c == 10:
            out += "\\n"
        elif c == 13:
            out += "\\r"
        elif c == 9:
            out += "\\t"
        elif c == 8:
            out += "\\b"
        elif c == 12:
            out += "\\f"
        elif c < 32 or c == 127:
            out += "\\u00"
            out += hex_digit((c >> 4) & 0xF)
            out += hex_digit(c & 0xF)
        else:
            out.append(cp)
    out += "\""
    return out^


def format_string_optional(value: Optional[String]) raises -> String:
    if value.__bool__():
        return quote_json(value.value())
    return String("null")


def format_match(m: Match) raises -> String:
    var out = String("{\"span\":[")
    var sp = m.span(0)
    out += String(sp[0]) + "," + String(sp[1]) + "],\"group\":"
    if m.group(0).__bool__():
        out += quote_json(m.group(0).value())
    else:
        out += "null"
    out += ",\"groups\":["
    var groups = m.groups()
    for i in range(len(groups)):
        if i > 0:
            out += ","
        if groups[i].__bool__():
            out += quote_json(groups[i].value())
        else:
            out += "null"
    out += "],\"groupdict\":{"
    var d = m.groupdict()
    var first = True
    for i in range(1, len(m.names)):
        var name = m.names[i]
        if name.byte_length() == 0:
            continue
        if not first:
            out += ","
        first = False
        out += quote_json(name) + ":"
        if d[name].__bool__():
            out += quote_json(d[name].value())
        else:
            out += "null"
    out += "},\"lastindex\":" + String(m.lastindex)
    out += ",\"lastgroup\":"
    if m.lastgroup.__bool__():
        out += quote_json(m.lastgroup.value())
    else:
        out += "null"
    out += ",\"pos\":" + String(m.pos)
    out += ",\"endpos\":" + String(m.endpos)
    out += ",\"regs\":["
    var regs = m.regs()
    for i in range(len(regs)):
        if i > 0:
            out += ","
        out += "[" + String(regs[i][0]) + "," + String(regs[i][1]) + "]"
    out += "]}"
    return out^


def format_match_optional(value: Optional[Match]) raises -> String:
    if value.__bool__():
        return format_match(value.value())
    return String("null")


def format_string_rows(rows: List[List[String]]) raises -> String:
    var out = String("[")
    for i in range(len(rows)):
        if i > 0:
            out += ","
        out += "["
        for j in range(len(rows[i])):
            if j > 0:
                out += ","
            out += quote_json(rows[i][j])
        out += "]"
    out += "]"
    return out^


def format_match_list(matches: List[Match]) raises -> String:
    var out = String("[")
    for i in range(len(matches)):
        if i > 0:
            out += ","
        out += format_match(matches[i])
    out += "]"
    return out^


def format_optional_list(values: List[Optional[String]]) raises -> String:
    var out = String("[")
    for i in range(len(values)):
        if i > 0:
            out += ","
        if values[i].__bool__():
            out += quote_json(values[i].value())
        else:
            out += "null"
    out += "]"
    return out^


def format_pattern_info(p: Pattern) raises -> String:
    var out = String("{\"pattern\":")
    out += quote_json(p.pattern)
    out += ",\"flags\":" + String(p.flags)
    out += ",\"groups\":" + String(p.groups)
    out += ",\"groupindex\":{"
    var first = True
    for i in range(1, len(p._names)):
        var name = p._names[i]
        if name.byte_length() == 0:
            continue
        if not first:
            out += ","
        first = False
        out += quote_json(name) + ":" + String(p.groupindex[name])
    out += "}}"
    return out^


def handle_request(mut body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    if len(body) == 0:
        raise Error("request: empty body")
    var view = Span(body)
    var cursor = 0
    var opcode = read_u8(view, cursor)
    var pattern_text = read_string(view, cursor)
    var flags = read_i64(view, cursor)
    var string_text = read_string(view, cursor)
    var arg1 = read_i64(view, cursor)
    var arg2 = read_i64(view, cursor)
    var repl = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")

    if opcode == OP_SEARCH:
        var compiled = compile(pattern_text, flags)
        send_text(stdout, format_match_optional(compiled.search(string_text, arg1, arg2)))
    elif opcode == OP_MATCH:
        var compiled = compile(pattern_text, flags)
        send_text(stdout, format_match_optional(compiled.match(string_text, arg1, arg2)))
    elif opcode == OP_FULLMATCH:
        var compiled = compile(pattern_text, flags)
        send_text(
            stdout, format_match_optional(compiled.fullmatch(string_text, arg1, arg2))
        )
    elif opcode == OP_FINDALL:
        var compiled = compile(pattern_text, flags)
        var rows = compiled.findall(string_text, arg1, arg2)
        send_text(stdout, format_string_rows(rows))
    elif opcode == OP_FINDITER:
        var compiled = compile(pattern_text, flags)
        var matches = compiled.finditer(string_text, arg1, arg2)
        send_text(stdout, format_match_list(matches))
    elif opcode == OP_SPLIT:
        var compiled = compile(pattern_text, flags)
        var parts = compiled.split(string_text, arg1)
        send_text(stdout, format_optional_list(parts))
    elif opcode == OP_SUB:
        var compiled = compile(pattern_text, flags)
        send_text(stdout, quote_json(compiled.sub(repl, string_text, arg1)))
    elif opcode == OP_SUBN:
        var compiled = compile(pattern_text, flags)
        var result = compiled.subn(repl, string_text, arg1)
        send_text(
            stdout,
            "[" + quote_json(result[0]) + "," + String(result[1]) + "]",
        )
    elif opcode == OP_ESCAPE:
        send_text(stdout, quote_json(escape(pattern_text)))
    elif opcode == OP_COMPILE:
        var compiled = compile(pattern_text, flags)
        send_text(stdout, format_pattern_info(compiled))
    elif opcode == OP_EXPAND:
        var compiled = compile(pattern_text, flags)
        var found = compiled.search(string_text, arg1, arg2)
        if found.__bool__():
            send_text(stdout, quote_json(found.value().expand(repl)))
        else:
            send_text(stdout, "null")
    elif opcode == OP_GROUP_NAMED:
        var compiled = compile(pattern_text, flags)
        var found = compiled.search(string_text, arg1, arg2)
        if found.__bool__():
            send_text(stdout, format_string_optional(found.value().group_named(repl)))
        else:
            send_text(stdout, "null")
    elif opcode == OP_GROUP_INDEX:
        var compiled = compile(pattern_text, flags)
        var found = compiled.search(string_text)
        if found.__bool__():
            send_text(stdout, format_string_optional(found.value().group(arg1)))
        else:
            send_text(stdout, "null")
    elif opcode == OP_SEARCH_TOP:
        send_text(
            stdout,
            format_match_optional(search(pattern_text, string_text, flags)),
        )
    elif opcode == OP_MATCH_PREFIX_TOP:
        send_text(
            stdout,
            format_match_optional(match_prefix(pattern_text, string_text, flags)),
        )
    elif opcode == OP_FULLMATCH_TOP:
        send_text(
            stdout,
            format_match_optional(fullmatch(pattern_text, string_text, flags)),
        )
    elif opcode == OP_FINDALL_TOP:
        send_text(stdout, format_string_rows(findall(pattern_text, string_text, flags)))
    elif opcode == OP_FINDITER_TOP:
        send_text(stdout, format_match_list(finditer(pattern_text, string_text, flags)))
    elif opcode == OP_SPLIT_TOP:
        send_text(
            stdout,
            format_optional_list(split(pattern_text, string_text, arg1, flags)),
        )
    elif opcode == OP_SUB_TOP:
        send_text(
            stdout,
            quote_json(sub(pattern_text, repl, string_text, arg1, flags)),
        )
    elif opcode == OP_SUBN_TOP:
        var result = subn(pattern_text, repl, string_text, arg1, flags)
        send_text(
            stdout,
            "[" + quote_json(result[0]) + "," + String(result[1]) + "]",
        )
    elif opcode == OP_BUDGET_SEARCH:
        var program = compile_pattern(parse_pattern(pattern_text, flags))
        var decoded = DecodedText(string_text)
        var end = decoded.length
        if arg2 >= 0 and arg2 < end:
            end = arg2
        var budget = MatchBudget(arg1)
        var found = search_first(program, decoded, 0, end, False, budget)
        if found.__bool__():
            send_text(
                stdout,
                "{\"matched\":true,\"span\":["
                + String(found.value().start)
                + ","
                + String(found.value().end)
                + "]}",
            )
        else:
            send_text(stdout, "{\"matched\":false}")
    elif opcode == OP_OUTPUT_GUARD:
        var out = String("")
        var out_bytes = arg1
        append_output(out, out_bytes, repl)
        send_text(
            stdout,
            "{\"bytes\":"
            + String(out_bytes)
            + ",\"text\":"
            + quote_json(out)
            + "}",
        )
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
