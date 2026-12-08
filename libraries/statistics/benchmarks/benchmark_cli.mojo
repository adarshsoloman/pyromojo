"""Persistent timed runner for Statistics benchmark batches."""

from std.collections import List
from std.io import RawFileDescriptor
from std.memory import bitcast
from std.time import perf_counter_ns

from mojo_statistics import (
    fmean,
    geometric_mean,
    harmonic_mean,
    mean,
    median,
    median_grouped,
    median_high,
    median_low,
    multimode,
    mode,
    pstdev,
    pvariance,
    quantiles,
    stdev,
    variance,
)

comptime MAX_FRAME_BYTES: Int = 64 * 1024 * 1024
comptime MAX_ITEMS: Int = 1_000_000


def _read_exact(
    mut fd: RawFileDescriptor, mut buffer: List[UInt8]
) raises -> Int:
    var filled = 0
    while filled < len(buffer):
        var view = Span(buffer)
        var count = fd.read_bytes(view[filled:])
        if count == 0:
            return filled
        filled += count
    return filled


def _write_all(mut fd: RawFileDescriptor, payload: Span[UInt8, _]):
    var offset = 0
    while offset < len(payload):
        var end = offset + 4096
        if end > len(payload):
            end = len(payload)
        fd.write_bytes(payload[offset:end])
        offset = end


def _read_u32(view: Span[UInt8, _], mut offset: Int) raises -> UInt32:
    if offset + 4 > len(view):
        raise Error("truncated u32")
    var result = (UInt32(view[offset]) << 24) | (UInt32(view[offset + 1]) << 16)
    result |= (UInt32(view[offset + 2]) << 8) | UInt32(view[offset + 3])
    offset += 4
    return result


def _read_u64(view: Span[UInt8, _], mut offset: Int) raises -> UInt64:
    if offset + 8 > len(view):
        raise Error("truncated u64")
    var result = UInt64(0)
    for _ in range(8):
        result = (result << 8) | UInt64(view[offset])
        offset += 1
    return result


def _read_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int64:
    return bitcast[DType.int64, 1](
        SIMD[DType.uint64, 1](_read_u64(view, offset))
    )[0]


def _read_f64(view: Span[UInt8, _], mut offset: Int) raises -> Float64:
    return bitcast[DType.float64, 1](
        SIMD[DType.uint64, 1](_read_u64(view, offset))
    )[0]


def _read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(_read_u32(view, offset))
    if offset + size > len(view):
        raise Error("truncated string")
    var result = String(from_utf8=view[offset : offset + size])
    offset += size
    return result


def _append_u32(mut output: List[UInt8], value: UInt32):
    output.append(UInt8((value >> 24) & 0xFF))
    output.append(UInt8((value >> 16) & 0xFF))
    output.append(UInt8((value >> 8) & 0xFF))
    output.append(UInt8(value & 0xFF))


def _append_u64(mut output: List[UInt8], value: UInt64):
    for shift in range(56, -8, -8):
        output.append(UInt8((value >> UInt64(shift)) & 0xFF))


def _append_i64(mut output: List[UInt8], value: Int64):
    _append_u64(
        output, bitcast[DType.uint64, 1](SIMD[DType.int64, 1](value))[0]
    )


def _append_f64(mut output: List[UInt8], value: Float64):
    _append_u64(
        output, bitcast[DType.uint64, 1](SIMD[DType.float64, 1](value))[0]
    )


def _append_string(mut output: List[UInt8], value: String):
    var bytes = value.as_bytes()
    _append_u32(output, UInt32(len(bytes)))
    for byte in bytes:
        output.append(byte)


def _write_frame(mut stdout: RawFileDescriptor, payload: List[UInt8]):
    var frame = List[UInt8](capacity=4 + len(payload))
    _append_u32(frame, UInt32(len(payload)))
    for byte in payload:
        frame.append(byte)
    _write_all(stdout, Span(frame))


def _send_error(mut stdout: RawFileDescriptor, message: String):
    var payload = List[UInt8]()
    payload.append(1)
    _append_string(payload, message)
    _write_frame(stdout, payload)


def _send_f64(mut output: List[UInt8], value: Float64):
    output.append(0)
    _append_f64(output, value)


def _send_i64(mut output: List[UInt8], value: Int64):
    output.append(1)
    _append_i64(output, value)


def _send_string(mut output: List[UInt8], value: String):
    output.append(2)
    _append_string(output, value)


def _send_f64_list(mut output: List[UInt8], values: List[Float64]):
    output.append(3)
    _append_u32(output, UInt32(len(values)))
    for value in values:
        _append_f64(output, value)


def _send_i64_list(mut output: List[UInt8], values: List[Int64]):
    output.append(4)
    _append_u32(output, UInt32(len(values)))
    for value in values:
        _append_i64(output, value)


def _send_string_list(mut output: List[UInt8], values: List[String]):
    output.append(5)
    _append_u32(output, UInt32(len(values)))
    for value in values:
        _append_string(output, value)


def _probe_int(
    op: UInt8,
    data: List[Int64],
    weights: List[Int64],
    weighted: Bool,
    interval: Float64,
    n: Int,
    method: String,
    mut output: List[UInt8],
) raises:
    if op == 1:
        _send_f64(output, mean(data))
    elif op == 2:
        if weighted:
            _send_f64(output, fmean(data, weights))
        else:
            _send_f64(output, fmean(data))
    elif op == 3:
        _send_f64(output, geometric_mean(data))
    elif op == 4:
        if weighted:
            _send_f64(output, harmonic_mean(data, weights))
        else:
            _send_f64(output, harmonic_mean(data))
    elif op == 5:
        _send_f64(output, median(data))
    elif op == 6:
        _send_i64(output, median_low(data))
    elif op == 7:
        _send_i64(output, median_high(data))
    elif op == 8:
        _send_f64(output, median_grouped(data, interval))
    elif op == 9:
        _send_i64(output, mode(data))
    elif op == 10:
        _send_i64_list(output, multimode(data))
    elif op == 11:
        _send_f64(output, variance(data))
    elif op == 12:
        _send_f64(output, pvariance(data))
    elif op == 13:
        _send_f64(output, stdev(data))
    elif op == 14:
        _send_f64(output, pstdev(data))
    elif op == 15:
        _send_f64_list(output, quantiles(data, n, method))
    else:
        raise Error("unknown Int64 operation")


def _probe_f64(
    op: UInt8,
    data: List[Float64],
    weights: List[Float64],
    weighted: Bool,
    interval: Float64,
    n: Int,
    method: String,
    mut output: List[UInt8],
) raises:
    if op == 1:
        _send_f64(output, mean(data))
    elif op == 2:
        if weighted:
            _send_f64(output, fmean(data, weights))
        else:
            _send_f64(output, fmean(data))
    elif op == 3:
        _send_f64(output, geometric_mean(data))
    elif op == 4:
        if weighted:
            _send_f64(output, harmonic_mean(data, weights))
        else:
            _send_f64(output, harmonic_mean(data))
    elif op == 5:
        _send_f64(output, median(data))
    elif op == 6:
        _send_f64(output, median_low(data))
    elif op == 7:
        _send_f64(output, median_high(data))
    elif op == 8:
        _send_f64(output, median_grouped(data, interval))
    elif op == 11:
        _send_f64(output, variance(data))
    elif op == 12:
        _send_f64(output, pvariance(data))
    elif op == 13:
        _send_f64(output, stdev(data))
    elif op == 14:
        _send_f64(output, pstdev(data))
    elif op == 15:
        _send_f64_list(output, quantiles(data, n, method))
    else:
        raise Error("unsupported Float64 operation")


def _probe_string(
    op: UInt8, data: List[String], mut output: List[UInt8]
) raises:
    if op == 6:
        _send_string(output, median_low(data))
    elif op == 7:
        _send_string(output, median_high(data))
    elif op == 9:
        _send_string(output, mode(data))
    elif op == 10:
        _send_string_list(output, multimode(data))
    else:
        raise Error("unsupported String operation")


def _checksum_int(
    op: UInt8,
    data: List[Int64],
    weights: List[Int64],
    weighted: Bool,
    interval: Float64,
    n: Int,
    method: String,
) raises -> Float64:
    if op == 1:
        return mean(data)
    elif op == 2:
        if weighted:
            return fmean(data, weights)
        return fmean(data)
    elif op == 3:
        return geometric_mean(data)
    elif op == 4:
        if weighted:
            return harmonic_mean(data, weights)
        return harmonic_mean(data)
    elif op == 5:
        return median(data)
    elif op == 6:
        return Float64(median_low(data))
    elif op == 7:
        return Float64(median_high(data))
    elif op == 8:
        return median_grouped(data, interval)
    elif op == 9:
        return Float64(mode(data))
    elif op == 10:
        var result = multimode(data)
        var total = Float64(0)
        for value in result:
            total += Float64(value)
        return total
    elif op == 11:
        return variance(data)
    elif op == 12:
        return pvariance(data)
    elif op == 13:
        return stdev(data)
    elif op == 14:
        return pstdev(data)
    else:
        var result = quantiles(data, n, method)
        var total = Float64(0)
        for value in result:
            total += value
        return total


def _checksum_f64(
    op: UInt8,
    data: List[Float64],
    weights: List[Float64],
    weighted: Bool,
    interval: Float64,
    n: Int,
    method: String,
) raises -> Float64:
    if op == 1:
        return mean(data)
    elif op == 2:
        if weighted:
            return fmean(data, weights)
        return fmean(data)
    elif op == 3:
        return geometric_mean(data)
    elif op == 4:
        if weighted:
            return harmonic_mean(data, weights)
        return harmonic_mean(data)
    elif op == 5:
        return median(data)
    elif op == 6:
        return median_low(data)
    elif op == 7:
        return median_high(data)
    elif op == 8:
        return median_grouped(data, interval)
    elif op == 11:
        return variance(data)
    elif op == 12:
        return pvariance(data)
    elif op == 13:
        return stdev(data)
    elif op == 14:
        return pstdev(data)
    else:
        var result = quantiles(data, n, method)
        var total = Float64(0)
        for value in result:
            total += value
        return total


def _checksum_string(op: UInt8, data: List[String]) raises -> Float64:
    if op == 6:
        return Float64(median_low(data).byte_length())
    elif op == 7:
        return Float64(median_high(data).byte_length())
    elif op == 9:
        return Float64(mode(data).byte_length())
    else:
        var result = multimode(data)
        var total = Float64(0)
        for value in result:
            total += Float64(value.byte_length())
        return total


def _read_frame(
    mut stdin: RawFileDescriptor, mut body: List[UInt8]
) raises -> Bool:
    var header = List[UInt8](capacity=4)
    for _ in range(4):
        header.append(0)
    var header_size = _read_exact(stdin, header)
    if header_size == 0:
        return False
    if header_size != 4:
        raise Error("truncated frame header")
    var header_view = Span(header)
    var offset = 0
    var size = Int(_read_u32(header_view, offset))
    if size > MAX_FRAME_BYTES:
        raise Error("frame exceeds maximum size")
    body = List[UInt8](capacity=size)
    for _ in range(size):
        body.append(0)
    if _read_exact(stdin, body) != size:
        raise Error("truncated frame body")
    return True


def _run_timing_int(
    op: UInt8,
    data: List[Int64],
    weights: List[Int64],
    weighted: Bool,
    interval: Float64,
    n: Int,
    method: String,
    warmups: Int,
    samples: Int,
    iterations: Int,
    mut output: List[UInt8],
) raises:
    var checksum = Float64(0)
    for _ in range(warmups):
        for _ in range(iterations):
            checksum += _checksum_int(
                op, data, weights, weighted, interval, n, method
            )
    var durations = List[UInt64](capacity=samples)
    for _ in range(samples):
        var start = perf_counter_ns()
        for _ in range(iterations):
            checksum += _checksum_int(
                op, data, weights, weighted, interval, n, method
            )
        var finish = perf_counter_ns()
        durations.append(UInt64(finish - start))
    output.append(0)
    _append_u32(output, UInt32(samples))
    for elapsed in durations:
        _append_u64(output, elapsed)
    _append_f64(output, checksum)


def _run_timing_f64(
    op: UInt8,
    data: List[Float64],
    weights: List[Float64],
    weighted: Bool,
    interval: Float64,
    n: Int,
    method: String,
    warmups: Int,
    samples: Int,
    iterations: Int,
    mut output: List[UInt8],
) raises:
    var checksum = Float64(0)
    for _ in range(warmups):
        for _ in range(iterations):
            checksum += _checksum_f64(
                op, data, weights, weighted, interval, n, method
            )
    var durations = List[UInt64](capacity=samples)
    for _ in range(samples):
        var start = perf_counter_ns()
        for _ in range(iterations):
            checksum += _checksum_f64(
                op, data, weights, weighted, interval, n, method
            )
        var finish = perf_counter_ns()
        durations.append(UInt64(finish - start))
    output.append(0)
    _append_u32(output, UInt32(samples))
    for elapsed in durations:
        _append_u64(output, elapsed)
    _append_f64(output, checksum)


def _run_timing_string(
    op: UInt8,
    data: List[String],
    warmups: Int,
    samples: Int,
    iterations: Int,
    mut output: List[UInt8],
) raises:
    var checksum = Float64(0)
    for _ in range(warmups):
        for _ in range(iterations):
            checksum += _checksum_string(op, data)
    var durations = List[UInt64](capacity=samples)
    for _ in range(samples):
        var start = perf_counter_ns()
        for _ in range(iterations):
            checksum += _checksum_string(op, data)
        var finish = perf_counter_ns()
        durations.append(UInt64(finish - start))
    output.append(0)
    _append_u32(output, UInt32(samples))
    for elapsed in durations:
        _append_u64(output, elapsed)
    _append_f64(output, checksum)


def _handle(
    mut stdin: RawFileDescriptor,
    mut stdout: RawFileDescriptor,
    body: List[UInt8],
) raises:
    var view = Span(body)
    if len(view) < 26:
        raise Error("request too short")
    var offset = 0
    var op = view[offset]
    offset += 1
    var kind = view[offset]
    offset += 1
    var flags = view[offset]
    offset += 1
    var count = Int(_read_u32(view, offset))
    var warmups = Int(_read_u32(view, offset))
    var samples = Int(_read_u32(view, offset))
    var iterations = Int(_read_u32(view, offset))
    var n = Int(_read_u32(view, offset))
    var interval = _read_f64(view, offset)
    var method_code = view[offset]
    offset += 1
    if count > MAX_ITEMS:
        raise Error("benchmark item count exceeds limit")
    if samples < 1:
        raise Error("benchmark sample count must be positive")
    if iterations < 1:
        raise Error("benchmark iteration count must be positive")
    if warmups < 0:
        raise Error("benchmark warm-up count cannot be negative")
    var weighted = (flags & 1) != 0
    var method = String("exclusive")
    if method_code == 1:
        method = String("inclusive")

    if kind == 0:
        var data = List[Int64](capacity=count)
        for _ in range(count):
            data.append(_read_i64(view, offset))
        var weights = List[Int64]()
        if weighted:
            for _ in range(count):
                weights.append(_read_i64(view, offset))
        if offset != len(view):
            raise Error("trailing request data")
        var probe = List[UInt8]()
        probe.append(0)
        _probe_int(op, data, weights, weighted, interval, n, method, probe)
        _write_frame(stdout, probe)
        var ack = List[UInt8]()
        if not _read_frame(stdin, ack) or len(ack) != 1 or ack[0] != 1:
            return
        var timing = List[UInt8]()
        _run_timing_int(
            op,
            data,
            weights,
            weighted,
            interval,
            n,
            method,
            warmups,
            samples,
            iterations,
            timing,
        )
        _write_frame(stdout, timing)
    elif kind == 1:
        var data = List[Float64](capacity=count)
        for _ in range(count):
            data.append(_read_f64(view, offset))
        var weights = List[Float64]()
        if weighted:
            for _ in range(count):
                weights.append(_read_f64(view, offset))
        if offset != len(view):
            raise Error("trailing request data")
        var probe = List[UInt8]()
        probe.append(0)
        _probe_f64(op, data, weights, weighted, interval, n, method, probe)
        _write_frame(stdout, probe)
        var ack = List[UInt8]()
        if not _read_frame(stdin, ack) or len(ack) != 1 or ack[0] != 1:
            return
        var timing = List[UInt8]()
        _run_timing_f64(
            op,
            data,
            weights,
            weighted,
            interval,
            n,
            method,
            warmups,
            samples,
            iterations,
            timing,
        )
        _write_frame(stdout, timing)
    elif kind == 2:
        if weighted:
            raise Error("String input cannot be weighted")
        var data = List[String](capacity=count)
        for _ in range(count):
            data.append(_read_string(view, offset))
        if offset != len(view):
            raise Error("trailing request data")
        var probe = List[UInt8]()
        probe.append(0)
        _probe_string(op, data, probe)
        _write_frame(stdout, probe)
        var ack = List[UInt8]()
        if not _read_frame(stdin, ack) or len(ack) != 1 or ack[0] != 1:
            return
        var timing = List[UInt8]()
        _run_timing_string(op, data, warmups, samples, iterations, timing)
        _write_frame(stdout, timing)
    else:
        raise Error("unknown input type")


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    while True:
        var body = List[UInt8]()
        if not _read_frame(stdin, body):
            return
        try:
            _handle(stdin, stdout, body)
        except error:
            _send_error(stdout, String(error))
