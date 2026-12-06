"""Private framed CLI used only by Bisect's Python compatibility tests."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_bisect import bisect_left, bisect_right, insort_left, insort_right
from mojo_bisect.protocol import (
    STATUS_ERROR,
    STATUS_OK,
    append_i64_be,
    append_u32_be,
    decode_i64_be,
    decode_u32_be,
    read_frame,
    write_frame,
)


comptime OP_BISECT_LEFT: UInt8 = 0x21
comptime OP_BISECT_RIGHT: UInt8 = 0x22
comptime OP_INSORT_LEFT: UInt8 = 0x23
comptime OP_INSORT_RIGHT: UInt8 = 0x24


def _reply_error(mut stdout: RawFileDescriptor, message: String):
    var payload = List[UInt8](capacity=message.byte_length())
    for byte in message.as_bytes():
        payload.append(byte)
    write_frame(stdout, STATUS_ERROR, Span(payload))


def _write_result(
    mut stdout: RawFileDescriptor,
    has_index: Bool,
    index: Int,
    values: List[Int64],
):
    var payload_capacity = 5 + 8 * len(values)
    if has_index:
        payload_capacity += 8
    var payload = List[UInt8](capacity=payload_capacity)
    payload.append(UInt8(1) if has_index else UInt8(0))
    if has_index:
        append_i64_be(payload, Int64(index))
    append_u32_be(payload, UInt32(len(values)))
    for value in values:
        append_i64_be(payload, value)
    write_frame(stdout, STATUS_OK, Span(payload))


def _handle_request(mut body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    if len(body) < 29:
        raise Error("malformed request: header is truncated")

    var view = Span(body)
    var opcode = view[0]
    var lo = Int(decode_i64_be(view[1:9]))
    var hi = Int(decode_i64_be(view[9:17]))
    var x = decode_i64_be(view[17:25])
    var count = Int(decode_u32_be(view[25:29]))
    if len(body) != 29 + 8 * count:
        raise Error("malformed request: item count does not match payload")

    var values = List[Int64](capacity=count)
    for item_index in range(count):
        var offset = 29 + 8 * item_index
        values.append(decode_i64_be(view[offset : offset + 8]))

    var has_index = False
    var index = 0
    if opcode == OP_BISECT_LEFT:
        index = bisect_left(values, x, lo, hi)
        has_index = True
    elif opcode == OP_BISECT_RIGHT:
        index = bisect_right(values, x, lo, hi)
        has_index = True
    elif opcode == OP_INSORT_LEFT:
        insort_left(values, x, lo, hi)
    elif opcode == OP_INSORT_RIGHT:
        insort_right(values, x, lo, hi)
    else:
        raise Error("unknown bisect operation")

    _write_result(stdout, has_index, index, values)


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    while True:
        var body = List[UInt8]()
        try:
            if not read_frame(stdin, body):
                return
        except error:
            _reply_error(stdout, String(error))
            return

        try:
            _handle_request(body, stdout)
        except error:
            _reply_error(stdout, String(error))
