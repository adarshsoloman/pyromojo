"""In-process native benchmark runner for the Heapq public API.

Input is one framed binary workload; decoding, list setup, and output encoding
are outside the timed regions. Each sample starts from a fresh heap. The final
sample's return values and heap are returned for correctness checks.
"""

from std.collections import List
from std.io import RawFileDescriptor
from std.time import perf_counter_ns

from mojo_heapq import heapify, heappop, heappush, heappushpop, heapreplace
from mojo_heapq.protocol import (
    STATUS_OK,
    append_i64_be,
    append_u32_be,
    decode_i64_be,
    decode_u32_be,
    read_frame,
    write_frame,
)

comptime OP_HEAPIFY: UInt8 = 1
comptime OP_HEAPPUSH: UInt8 = 2
comptime OP_HEAPPOP: UInt8 = 3
comptime OP_HEAPPUSHPOP: UInt8 = 4
comptime OP_HEAPREPLACE: UInt8 = 5
comptime OP_PUSH_POP_PAIR: UInt8 = 6
comptime OP_HEAPPUSH_ONCE: UInt8 = 7
comptime OP_HEAPPOP_ONCE: UInt8 = 8
comptime OP_HEAPPUSHPOP_ONCE: UInt8 = 9
comptime OP_HEAPREPLACE_ONCE: UInt8 = 10


def _copy_values(values: List[Int64], extra_capacity: Int = 0) -> List[Int64]:
    var result = List[Int64](capacity=len(values) + extra_capacity)
    for value in values:
        result.append(value)
    return result^


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    var body = List[UInt8]()
    if not read_frame(stdin, body):
        raise Error("missing benchmark workload")
    if len(body) < 13:
        raise Error("benchmark workload header is truncated")

    var view = Span(body)
    var opcode = view[0]
    var warmups = Int(decode_u32_be(view[1:5]))
    var sample_count = Int(decode_u32_be(view[5:9]))
    var initial_count = Int(decode_u32_be(view[9:13]))
    var offset = 13
    if len(body) < offset + initial_count * 8 + 4:
        raise Error("benchmark initial values are truncated")

    var initial = List[Int64](capacity=initial_count)
    for _ in range(initial_count):
        initial.append(decode_i64_be(view[offset : offset + 8]))
        offset += 8

    var item_count = Int(decode_u32_be(view[offset : offset + 4]))
    offset += 4
    if len(body) != offset + item_count * 8:
        raise Error("benchmark operation values do not match payload length")
    var items = List[Int64](capacity=item_count)
    for _ in range(item_count):
        items.append(decode_i64_be(view[offset : offset + 8]))
        offset += 8

    if warmups < 1 or sample_count < 1:
        raise Error("warmups and samples must be positive")

    var samples = List[Int64](capacity=sample_count)
    var final_heap = List[Int64]()
    var final_results = List[Int64]()
    for iteration in range(warmups + sample_count):
        var extra_capacity = 1 if opcode == OP_HEAPPUSH_ONCE else 0
        var heap = _copy_values(initial, extra_capacity)
        if opcode != OP_HEAPIFY:
            heapify(heap)
        var started = Int(perf_counter_ns())
        if opcode == OP_HEAPIFY:
            heapify(heap)
        elif opcode == OP_HEAPPUSH or opcode == OP_HEAPPUSH_ONCE:
            for item in items:
                heappush(heap, item)
        elif opcode == OP_HEAPPOP or opcode == OP_HEAPPOP_ONCE:
            for _ in range(item_count):
                _ = heappop(heap)
        elif opcode == OP_HEAPPUSHPOP or opcode == OP_HEAPPUSHPOP_ONCE:
            for item in items:
                _ = heappushpop(heap, item)
        elif opcode == OP_HEAPREPLACE or opcode == OP_HEAPREPLACE_ONCE:
            for item in items:
                _ = heapreplace(heap, item)
        elif opcode == OP_PUSH_POP_PAIR:
            for item in items:
                heappush(heap, item)
                _ = heappop(heap)
        else:
            raise Error("unknown benchmark operation")
        var elapsed = Int(perf_counter_ns()) - started

        if iteration >= warmups:
            samples.append(Int64(elapsed))

    var verification_heap = _copy_values(initial)
    if opcode != OP_HEAPIFY:
        heapify(verification_heap)
    var verification_results = List[Int64](capacity=item_count)
    if opcode == OP_HEAPIFY:
        heapify(verification_heap)
    elif opcode == OP_HEAPPUSH or opcode == OP_HEAPPUSH_ONCE:
        for item in items:
            heappush(verification_heap, item)
    elif opcode == OP_HEAPPOP or opcode == OP_HEAPPOP_ONCE:
        for _ in range(item_count):
            verification_results.append(heappop(verification_heap))
    elif opcode == OP_HEAPPUSHPOP or opcode == OP_HEAPPUSHPOP_ONCE:
        for item in items:
            verification_results.append(heappushpop(verification_heap, item))
    elif opcode == OP_HEAPREPLACE or opcode == OP_HEAPREPLACE_ONCE:
        for item in items:
            verification_results.append(heapreplace(verification_heap, item))
    elif opcode == OP_PUSH_POP_PAIR:
        for item in items:
            heappush(verification_heap, item)
            verification_results.append(heappop(verification_heap))

    for value in verification_heap:
        final_heap.append(value)
    for value in verification_results:
        final_results.append(value)

    var payload = List[UInt8](capacity=12 + sample_count * 8 + (len(final_heap) + len(final_results)) * 8)
    append_u32_be(payload, UInt32(sample_count))
    for sample in samples:
        append_i64_be(payload, sample)
    append_u32_be(payload, UInt32(len(final_results)))
    for value in final_results:
        append_i64_be(payload, value)
    append_u32_be(payload, UInt32(len(final_heap)))
    for value in final_heap:
        append_i64_be(payload, value)
    write_frame(stdout, STATUS_OK, Span(payload))
