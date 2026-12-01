"""Stateful framed CLI used by Heapq's Python compatibility tests.

Requests encode one operation; heapify also carries an initial signed
Int64 sequence. Responses contain a status byte, an optional return value,
and the current heap. The public library functions remain the API; this
CLI is only an interoperability boundary.
"""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_heapq import heapify, heappop, heappush, heappushpop, heapreplace
from mojo_heapq.protocol import (
    STATUS_ERROR,
    STATUS_OK,
    append_i64_be,
    append_u32_be,
    decode_i64_be,
    decode_u32_be,
    read_frame,
    write_frame,
)


comptime OP_HEAPIFY: UInt8 = 0x10
comptime OP_HEAPPUSH: UInt8 = 0x11
comptime OP_HEAPPOP: UInt8 = 0x12
comptime OP_HEAPPUSHPOP: UInt8 = 0x13
comptime OP_HEAPREPLACE: UInt8 = 0x14


def _reply_error(mut stdout: RawFileDescriptor, message: String):
    var payload = List[UInt8](capacity=message.byte_length())
    for byte in message.as_bytes():
        payload.append(byte)
    write_frame(stdout, STATUS_ERROR, Span(payload))


def _write_heap_result(
    mut stdout: RawFileDescriptor,
    has_result: Bool,
    result: Int64,
    heap: List[Int64],
):
    var payload_capacity = 5 + 8 * len(heap)
    if has_result:
        payload_capacity += 8
    var payload = List[UInt8](capacity=payload_capacity)
    if has_result:
        payload.append(1)
        append_i64_be(payload, result)
    else:
        payload.append(0)
    append_u32_be(payload, UInt32(len(heap)))
    for value in heap:
        append_i64_be(payload, value)
    write_frame(stdout, STATUS_OK, Span(payload))


def _handle_request(
    mut body: List[UInt8], mut heap: List[Int64], mut stdout: RawFileDescriptor
) raises:
    if len(body) == 0:
        raise Error("malformed request: missing operation")

    var opcode = body[0]
    var has_result = False
    var result = Int64(0)

    if opcode == OP_HEAPIFY:
        if len(body) < 5:
            raise Error("malformed heapify request: missing item count")
        var view = Span(body)
        var count = Int(decode_u32_be(view[1:5]))
        if len(body) != 5 + 8 * count:
            raise Error("malformed heapify request: item count does not match payload")
        heap = List[Int64](capacity=count)
        for index in range(count):
            var start = 5 + 8 * index
            heap.append(decode_i64_be(view[start : start + 8]))
        heapify(heap)
    elif opcode == OP_HEAPPUSH:
        if len(body) != 9:
            raise Error("malformed heappush request: expected one Int64")
        var item = decode_i64_be(Span(body)[1:9])
        heappush(heap, item)
    elif opcode == OP_HEAPPOP:
        if len(body) != 1:
            raise Error("malformed heappop request: unexpected payload")
        result = heappop(heap)
        has_result = True
    elif opcode == OP_HEAPPUSHPOP:
        if len(body) != 9:
            raise Error("malformed heappushpop request: expected one Int64")
        var item = decode_i64_be(Span(body)[1:9])
        result = heappushpop(heap, item)
        has_result = True
    elif opcode == OP_HEAPREPLACE:
        if len(body) != 9:
            raise Error("malformed heapreplace request: expected one Int64")
        var item = decode_i64_be(Span(body)[1:9])
        result = heapreplace(heap, item)
        has_result = True
    else:
        raise Error("unknown heap operation")

    _write_heap_result(stdout, has_result, result, heap)


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    var heap = List[Int64]()

    while True:
        var body = List[UInt8]()
        try:
            if not read_frame(stdin, body):
                return
        except error:
            _reply_error(stdout, String(error))
            return

        try:
            _handle_request(body, heap, stdout)
        except error:
            _reply_error(stdout, String(error))
