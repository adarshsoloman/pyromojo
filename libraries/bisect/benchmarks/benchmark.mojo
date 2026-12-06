"""In-process benchmark harness for the Int64 Bisect operations."""

from std.collections import List
from std.io import RawFileDescriptor
from std.time import perf_counter_ns

from mojo_bisect import bisect_left, bisect_right, insort_left, insort_right
from mojo_bisect.protocol import (
    STATUS_OK,
    append_i64_be,
    append_u32_be,
    decode_i64_be,
    decode_u32_be,
    read_frame,
    write_frame,
)


comptime OP_SEARCH_LEFT: UInt8 = 0x31
comptime OP_SEARCH_RIGHT: UInt8 = 0x32
comptime OP_SINGLE_INSORT_LEFT: UInt8 = 0x33
comptime OP_SINGLE_INSORT_RIGHT: UInt8 = 0x34
comptime OP_REPEATED_INSORT_LEFT: UInt8 = 0x35
comptime OP_REPEATED_INSORT_RIGHT: UInt8 = 0x36


def _copy_values(values: List[Int64]) -> List[Int64]:
    var result = List[Int64](capacity=len(values))
    for value in values:
        result.append(value)
    return result^


def _append_results(
    mut payload: List[UInt8],
    samples: List[Int64],
    checksums: List[Int64],
    indices: List[Int64],
    final_values: List[Int64],
):
    append_u32_be(payload, UInt32(len(samples)))
    for index in range(len(samples)):
        append_i64_be(payload, samples[index])
        append_i64_be(payload, checksums[index])
    append_u32_be(payload, UInt32(len(indices)))
    for index in indices:
        append_i64_be(payload, index)
    append_u32_be(payload, UInt32(len(final_values)))
    for value in final_values:
        append_i64_be(payload, value)


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    var body = List[UInt8]()
    if not read_frame(stdin, body):
        raise Error("missing benchmark workload")
    if len(body) < 17:
        raise Error("benchmark workload header is truncated")

    var view = Span(body)
    var opcode = view[0]
    var warmups = Int(decode_u32_be(view[1:5]))
    var sample_count = Int(decode_u32_be(view[5:9]))
    var initial_count = Int(decode_u32_be(view[9:13]))
    var query_count = Int(decode_u32_be(view[13:17]))
    var offset = 17
    if len(body) != offset + 8 * (initial_count + query_count):
        raise Error("benchmark value counts do not match payload")
    if warmups < 1 or sample_count < 1 or query_count < 1:
        raise Error("warmups, samples, and query count must be positive")

    var initial = List[Int64](capacity=initial_count)
    for _ in range(initial_count):
        initial.append(decode_i64_be(view[offset : offset + 8]))
        offset += 8
    var queries = List[Int64](capacity=query_count)
    for _ in range(query_count):
        queries.append(decode_i64_be(view[offset : offset + 8]))
        offset += 8

    var samples = List[Int64](capacity=sample_count)
    var checksums = List[Int64](capacity=sample_count)
    for iteration in range(warmups + sample_count):
        var started = Int(0)
        var elapsed = Int(0)
        var checksum = Int64(0)

        if opcode == OP_SEARCH_LEFT or opcode == OP_SEARCH_RIGHT:
            started = Int(perf_counter_ns())
            for query in queries:
                if opcode == OP_SEARCH_LEFT:
                    checksum += Int64(bisect_left(initial, query))
                else:
                    checksum += Int64(bisect_right(initial, query))
            elapsed = Int(perf_counter_ns()) - started
        elif opcode == OP_SINGLE_INSORT_LEFT or opcode == OP_SINGLE_INSORT_RIGHT:
            var values = _copy_values(initial)
            var query = queries[iteration % query_count]
            started = Int(perf_counter_ns())
            if opcode == OP_SINGLE_INSORT_LEFT:
                insort_left(values, query)
            else:
                insort_right(values, query)
            elapsed = Int(perf_counter_ns()) - started
            checksum = Int64(len(values))
        elif opcode == OP_REPEATED_INSORT_LEFT or opcode == OP_REPEATED_INSORT_RIGHT:
            var values = _copy_values(initial)
            started = Int(perf_counter_ns())
            for query in queries:
                if opcode == OP_REPEATED_INSORT_LEFT:
                    insort_left(values, query)
                else:
                    insort_right(values, query)
            elapsed = Int(perf_counter_ns()) - started
            checksum = Int64(len(values))
        else:
            raise Error("unknown benchmark operation")

        if iteration >= warmups:
            samples.append(Int64(elapsed))
            checksums.append(checksum)

    var indices = List[Int64](capacity=query_count)
    var final_values = _copy_values(initial)
    if opcode == OP_SEARCH_LEFT:
        for query in queries:
            indices.append(Int64(bisect_left(final_values, query)))
    elif opcode == OP_SEARCH_RIGHT:
        for query in queries:
            indices.append(Int64(bisect_right(final_values, query)))
    elif opcode == OP_SINGLE_INSORT_LEFT or opcode == OP_SINGLE_INSORT_RIGHT:
        var query = queries[(warmups + sample_count - 1) % query_count]
        if opcode == OP_SINGLE_INSORT_LEFT:
            indices.append(Int64(bisect_left(final_values, query)))
            insort_left(final_values, query)
        else:
            indices.append(Int64(bisect_right(final_values, query)))
            insort_right(final_values, query)
    else:
        for query in queries:
            if opcode == OP_REPEATED_INSORT_LEFT:
                indices.append(Int64(bisect_left(final_values, query)))
                insort_left(final_values, query)
            else:
                indices.append(Int64(bisect_right(final_values, query)))
                insort_right(final_values, query)

    var payload = List[UInt8]()
    _append_results(payload, samples, checksums, indices, final_values)
    write_frame(stdout, STATUS_OK, Span(payload))
