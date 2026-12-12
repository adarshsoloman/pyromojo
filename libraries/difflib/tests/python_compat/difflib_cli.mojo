"""Private framed CLI for CPython differential tests of Difflib."""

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
    send_blocks,
    send_error,
    send_groups,
    send_match,
    send_opcodes,
    send_strings,
)
from mojo_difflib import (
    SequenceMatcher,
    context_diff,
    get_close_matches,
    no_junk,
    unified_diff,
)


comptime OP_BLOCKS: UInt8 = 1
comptime OP_OPCODES: UInt8 = 2
comptime OP_GROUPED: UInt8 = 3
comptime OP_RATIOS: UInt8 = 4
comptime OP_FIND: UInt8 = 5
comptime OP_CLOSE: UInt8 = 6
comptime OP_UNIFIED: UInt8 = 7
comptime OP_CONTEXT: UInt8 = 8
comptime OP_SET_SEQ1: UInt8 = 9
comptime OP_SET_SEQ2: UInt8 = 10
comptime OP_SET_SEQS: UInt8 = 11


def _run_int(
    op: UInt8,
    a: List[Int],
    b: List[Int],
    a2: List[Int],
    b2: List[Int],
    autojunk: Bool,
    n: Int,
    alo: Int,
    ahi: Int,
    blo: Int,
    bhi: Int,
    mut stdout: RawFileDescriptor,
) raises:
    if op == OP_CLOSE or op == OP_UNIFIED or op == OP_CONTEXT:
        raise Error("operation requires String values")

    if op == OP_SET_SEQ1 or op == OP_SET_SEQ2 or op == OP_SET_SEQS:
        var matcher = SequenceMatcher(no_junk[Int], a, b, autojunk)
        if op == OP_SET_SEQ1:
            matcher.set_seq1(a2)
        elif op == OP_SET_SEQ2:
            matcher.set_seq2(b2)
        else:
            matcher.set_seqs(a2, b2)
        var blocks = matcher.get_matching_blocks()
        var codes = matcher.get_opcodes()
        var payload = List[UInt8]()
        append_u32(payload, UInt32(len(blocks)))
        for block in blocks:
            append_i64(payload, block.a)
            append_i64(payload, block.b)
            append_i64(payload, block.size)
        append_u32(payload, UInt32(len(codes)))
        for code in codes:
            append_opcode(payload, code)
        append_f64(payload, matcher.ratio())
        send(stdout, 0, payload)
        return

    var matcher = SequenceMatcher(no_junk[Int], a, b, autojunk)
    if op == OP_BLOCKS:
        var blocks = matcher.get_matching_blocks()
        send_blocks(stdout, blocks)
    elif op == OP_OPCODES:
        var codes = matcher.get_opcodes()
        send_opcodes(stdout, codes)
    elif op == OP_GROUPED:
        var groups = matcher.get_grouped_opcodes(n)
        send_groups(stdout, groups)
    elif op == OP_RATIOS:
        var payload = List[UInt8]()
        append_f64(payload, matcher.ratio())
        append_f64(payload, matcher.quick_ratio())
        append_f64(payload, matcher.real_quick_ratio())
        send(stdout, 0, payload)
    elif op == OP_FIND:
        var block = matcher.find_longest_match(alo, ahi, blo, bhi)
        send_match(stdout, block)
    else:
        raise Error("unknown Difflib operation")


def _run_string(
    op: UInt8,
    a: List[String],
    b: List[String],
    a2: List[String],
    b2: List[String],
    autojunk: Bool,
    n: Int,
    cutoff: Float64,
    alo: Int,
    ahi: Int,
    blo: Int,
    bhi: Int,
    fromfile: String,
    tofile: String,
    fromfiledate: String,
    tofiledate: String,
    lineterm: String,
    possibilities: List[String],
    mut stdout: RawFileDescriptor,
) raises:
    if op == OP_CLOSE:
        if len(a) != 1:
            raise Error("close_matches requires exactly one word")
        send_strings(stdout, get_close_matches(a[0], possibilities, n, cutoff))
        return
    if op == OP_UNIFIED:
        send_strings(
            stdout, unified_diff(a, b, fromfile, tofile, fromfiledate, tofiledate, n, lineterm)
        )
        return
    if op == OP_CONTEXT:
        send_strings(
            stdout, context_diff(a, b, fromfile, tofile, fromfiledate, tofiledate, n, lineterm)
        )
        return

    if op == OP_SET_SEQ1 or op == OP_SET_SEQ2 or op == OP_SET_SEQS:
        var matcher = SequenceMatcher(no_junk[String], a, b, autojunk)
        if op == OP_SET_SEQ1:
            matcher.set_seq1(a2)
        elif op == OP_SET_SEQ2:
            matcher.set_seq2(b2)
        else:
            matcher.set_seqs(a2, b2)
        var blocks = matcher.get_matching_blocks()
        var codes = matcher.get_opcodes()
        var payload = List[UInt8]()
        append_u32(payload, UInt32(len(blocks)))
        for block in blocks:
            append_i64(payload, block.a)
            append_i64(payload, block.b)
            append_i64(payload, block.size)
        append_u32(payload, UInt32(len(codes)))
        for code in codes:
            append_opcode(payload, code)
        append_f64(payload, matcher.ratio())
        send(stdout, 0, payload)
        return

    var matcher = SequenceMatcher(no_junk[String], a, b, autojunk)
    if op == OP_BLOCKS:
        var blocks = matcher.get_matching_blocks()
        send_blocks(stdout, blocks)
    elif op == OP_OPCODES:
        var codes = matcher.get_opcodes()
        send_opcodes(stdout, codes)
    elif op == OP_GROUPED:
        var groups = matcher.get_grouped_opcodes(n)
        send_groups(stdout, groups)
    elif op == OP_RATIOS:
        var payload = List[UInt8]()
        append_f64(payload, matcher.ratio())
        append_f64(payload, matcher.quick_ratio())
        append_f64(payload, matcher.real_quick_ratio())
        send(stdout, 0, payload)
    elif op == OP_FIND:
        var block = matcher.find_longest_match(alo, ahi, blo, bhi)
        send_match(stdout, block)
    else:
        raise Error("unknown Difflib operation")


def _handle(body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    var view = Span(body)
    if len(view) < 3:
        raise Error("malformed request: truncated header")
    var offset = 0
    var op = view[offset]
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
    if a_count > 100000 or b_count > 100000 or a2_count > 100000 or b2_count > 100000:
        raise Error("malformed request: sequence exceeds test limit")
    var n = Int(decode_i64(view, offset))
    var cutoff = decode_f64(view, offset)
    var alo = Int(decode_i64(view, offset))
    var ahi = Int(decode_i64(view, offset))
    var blo = Int(decode_i64(view, offset))
    var bhi = Int(decode_i64(view, offset))

    if kind == 0:
        var a = decode_int_list(view, offset, a_count)
        var b = decode_int_list(view, offset, b_count)
        var a2 = decode_int_list(view, offset, a2_count)
        var b2 = decode_int_list(view, offset, b2_count)
        var ignored_junk = decode_i64(view, offset)
        var fromfile = decode_string(view, offset)
        var tofile = decode_string(view, offset)
        var fromfiledate = decode_string(view, offset)
        var tofiledate = decode_string(view, offset)
        var lineterm = decode_string(view, offset)
        var pos_count = Int(decode_u32(view, offset))
        var possibilities = decode_string_list(view, offset, pos_count)
        if offset != len(view):
            raise Error("malformed request: trailing bytes")
        _run_int(op, a, b, a2, b2, autojunk, n, alo, ahi, blo, bhi, stdout)
    elif kind == 1:
        var a = decode_string_list(view, offset, a_count)
        var b = decode_string_list(view, offset, b_count)
        var a2 = decode_string_list(view, offset, a2_count)
        var b2 = decode_string_list(view, offset, b2_count)
        var ignored_junk = decode_string(view, offset)
        var fromfile = decode_string(view, offset)
        var tofile = decode_string(view, offset)
        var fromfiledate = decode_string(view, offset)
        var tofiledate = decode_string(view, offset)
        var lineterm = decode_string(view, offset)
        var pos_count = Int(decode_u32(view, offset))
        var possibilities = decode_string_list(view, offset, pos_count)
        if offset != len(view):
            raise Error("malformed request: trailing bytes")
        _run_string(
            op,
            a,
            b,
            a2,
            b2,
            autojunk,
            n,
            cutoff,
            alo,
            ahi,
            blo,
            bhi,
            fromfile,
            tofile,
            fromfiledate,
            tofiledate,
            lineterm,
            possibilities,
            stdout,
        )
    else:
        raise Error("malformed request: unknown element type")


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    while True:
        var body = List[UInt8]()
        if not read_frame(stdin, body):
            return
        try:
            _handle(body, stdout)
        except error:
            send_error(stdout, String(error))
