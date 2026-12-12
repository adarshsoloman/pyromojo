"""Callback-focused framed CLI for CPython differential tests of Difflib.

Matcher construction and invocation stay in ``main`` because Mojo 1.2.0's
ownership checker rejects moving a captured-closure matcher across a helper
function boundary before a mutating method call.
"""

from std.collections import List
from std.io import RawFileDescriptor

from difflib_cli_common import (
    append_f64,
    append_i64,
    append_opcode,
    append_u32,
    decode_f64,
    decode_i64,
    decode_int_list,
    decode_string,
    decode_string_list,
    decode_u32,
    read_frame,
    send,
    send_error,
)
from mojo_difflib import Match, SequenceMatcher


def _append_blocks(mut payload: List[UInt8], blocks: List[Match]):
    append_u32(payload, UInt32(len(blocks)))
    for block in blocks:
        append_i64(payload, block.a)
        append_i64(payload, block.b)
        append_i64(payload, block.size)


def main() raises:
    var stdout = RawFileDescriptor(1)
    var stdin = RawFileDescriptor(0)
    while True:
        var body = List[UInt8]()
        if not read_frame(stdin, body):
            return
        var view = Span(body)
        if len(view) < 3:
            raise Error("malformed request: truncated header")
        var offset = 0
        offset += 1
        var kind = view[offset]
        offset += 1
        var flags = view[offset]
        offset += 1
        var autojunk = (flags & 2) != 0
        var a_count = Int(decode_u32(view, offset))
        var b_count = Int(decode_u32(view, offset))
        var a2_count = Int(decode_u32(view, offset))
        var b2_count = Int(decode_u32(view, offset))
        if (
            a_count > 100000
            or b_count > 100000
            or a2_count > 100000
            or b2_count > 100000
        ):
            raise Error("malformed request: sequence exceeds test limit")
        if kind == 1:
            var n = Int(decode_i64(view, offset))
            var cutoff = decode_f64(view, offset)
            _ = Int(decode_i64(view, offset))
            _ = Int(decode_i64(view, offset))
            _ = Int(decode_i64(view, offset))
            _ = Int(decode_i64(view, offset))
            var a = decode_string_list(view, offset, a_count)
            var b = decode_string_list(view, offset, b_count)
            _ = decode_string_list(view, offset, a2_count)
            _ = decode_string_list(view, offset, b2_count)
            var junk = decode_string(view, offset)
            _ = decode_string(view, offset)
            _ = decode_string(view, offset)
            _ = decode_string(view, offset)
            _ = decode_string(view, offset)
            _ = decode_string(view, offset)
            var pos_count = Int(decode_u32(view, offset))
            _ = decode_string_list(view, offset, pos_count)
            if offset != len(view):
                raise Error("malformed request: trailing bytes")

            var junk_value = junk.copy()
            var matcher = SequenceMatcher(
                lambda (value: String) -> Bool: value == junk_value, a, b, autojunk
            )
            var blocks = matcher.get_matching_blocks()
            var codes = matcher.get_opcodes()
            var groups = matcher.get_grouped_opcodes(n)
            var payload = List[UInt8]()
            _append_blocks(payload, blocks)
            append_u32(payload, UInt32(len(codes)))
            for code in codes:
                append_opcode(payload, code)
            append_u32(payload, UInt32(len(groups)))
            for group in groups:
                append_u32(payload, UInt32(len(group)))
                for code in group:
                    append_opcode(payload, code)
            append_f64(payload, matcher.ratio())
            append_f64(payload, matcher.quick_ratio())
            append_f64(payload, matcher.real_quick_ratio())
            send(stdout, 0, payload)
        else:
            raise Error("malformed request: unknown element type")
