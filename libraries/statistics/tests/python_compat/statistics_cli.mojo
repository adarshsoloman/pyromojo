"""Private framed CLI for CPython differential tests of Statistics."""

from std.collections import List
from std.io import RawFileDescriptor
from std.memory import bitcast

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


comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1
comptime MAX_FRAME_BYTES: Int = 16 * 1024 * 1024


def _read_exact(mut fd: RawFileDescriptor, mut buffer: List[UInt8]) raises -> Int:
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


def _decode_u32(view: Span[UInt8, _], mut offset: Int) raises -> UInt32:
    if offset + 4 > len(view):
        raise Error("malformed request: truncated u32")
    var value = (UInt32(view[offset]) << 24) | (UInt32(view[offset + 1]) << 16)
    value |= (UInt32(view[offset + 2]) << 8) | UInt32(view[offset + 3])
    offset += 4
    return value


def _decode_u64(view: Span[UInt8, _], mut offset: Int) raises -> UInt64:
    if offset + 8 > len(view):
        raise Error("malformed request: truncated u64")
    var value = UInt64(0)
    for _ in range(8):
        value = (value << 8) | UInt64(view[offset])
        offset += 1
    return value


def _decode_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int64:
    return bitcast[DType.int64, 1](SIMD[DType.uint64, 1](_decode_u64(view, offset)))[0]


def _decode_f64(view: Span[UInt8, _], mut offset: Int) raises -> Float64:
    return bitcast[DType.float64, 1](SIMD[DType.uint64, 1](_decode_u64(view, offset)))[0]


def _decode_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(_decode_u32(view, offset))
    if offset + size > len(view):
        raise Error("malformed request: truncated UTF-8 value")
    var value = String(from_utf8=view[offset : offset + size])
    offset += size
    return value


def _append_u32(mut output: List[UInt8], value: UInt32):
    output.append(UInt8((value >> 24) & 0xFF))
    output.append(UInt8((value >> 16) & 0xFF))
    output.append(UInt8((value >> 8) & 0xFF))
    output.append(UInt8(value & 0xFF))


def _append_u64(mut output: List[UInt8], value: UInt64):
    for shift in range(56, -8, -8):
        output.append(UInt8((value >> UInt64(shift)) & 0xFF))


def _append_i64(mut output: List[UInt8], value: Int64):
    _append_u64(output, bitcast[DType.uint64, 1](SIMD[DType.int64, 1](value))[0])


def _append_f64(mut output: List[UInt8], value: Float64):
    _append_u64(output, bitcast[DType.uint64, 1](SIMD[DType.float64, 1](value))[0])


def _append_string(mut output: List[UInt8], value: String):
    var bytes = value.as_bytes()
    _append_u32(output, UInt32(len(bytes)))
    for byte in bytes:
        output.append(byte)


def _send(mut stdout: RawFileDescriptor, status: UInt8, payload: List[UInt8]):
    var frame = List[UInt8](capacity=5 + len(payload))
    _append_u32(frame, UInt32(1 + len(payload)))
    frame.append(status)
    for byte in payload:
        frame.append(byte)
    _write_all(stdout, Span(frame))


def _send_error(mut stdout: RawFileDescriptor, message: String):
    var payload = List[UInt8]()
    for byte in message.as_bytes():
        payload.append(byte)
    _send(stdout, STATUS_ERROR, payload)


def _send_f64(mut stdout: RawFileDescriptor, value: Float64):
    var payload = List[UInt8]()
    _append_f64(payload, value)
    _send(stdout, STATUS_OK, payload)


def _send_i64(mut stdout: RawFileDescriptor, value: Int64):
    var payload = List[UInt8]()
    _append_i64(payload, value)
    _send(stdout, STATUS_OK, payload)


def _send_string(mut stdout: RawFileDescriptor, value: String):
    var payload = List[UInt8]()
    _append_string(payload, value)
    _send(stdout, STATUS_OK, payload)


def _send_f64_list(mut stdout: RawFileDescriptor, values: List[Float64]):
    var payload = List[UInt8]()
    _append_u32(payload, UInt32(len(values)))
    for value in values:
        _append_f64(payload, value)
    _send(stdout, STATUS_OK, payload)


def _send_i64_list(mut stdout: RawFileDescriptor, values: List[Int64]):
    var payload = List[UInt8]()
    _append_u32(payload, UInt32(len(values)))
    for value in values:
        _append_i64(payload, value)
    _send(stdout, STATUS_OK, payload)


def _send_string_list(mut stdout: RawFileDescriptor, values: List[String]):
    var payload = List[UInt8]()
    _append_u32(payload, UInt32(len(values)))
    for value in values:
        _append_string(payload, value)
    _send(stdout, STATUS_OK, payload)


def _run_i64(
    op: UInt8,
    values: List[Int64],
    weights: List[Int64],
    weighted: Bool,
    has_center: Bool,
    center: Float64,
    extra_f64: Float64,
    quantile_n: Int,
    method: String,
    mut stdout: RawFileDescriptor,
) raises:
    if op == 1:
        _send_f64(stdout, mean(values))
    elif op == 2:
        if weighted:
            _send_f64(stdout, fmean(values, weights))
        else:
            _send_f64(stdout, fmean(values))
    elif op == 3:
        _send_f64(stdout, geometric_mean(values))
    elif op == 4:
        if weighted:
            _send_f64(stdout, harmonic_mean(values, weights))
        else:
            _send_f64(stdout, harmonic_mean(values))
    elif op == 5:
        _send_f64(stdout, median(values))
    elif op == 6:
        _send_i64(stdout, median_low(values))
    elif op == 7:
        _send_i64(stdout, median_high(values))
    elif op == 8:
        _send_f64(stdout, median_grouped(values, extra_f64))
    elif op == 9:
        _send_i64(stdout, mode(values))
    elif op == 10:
        _send_i64_list(stdout, multimode(values))
    elif op == 11:
        if has_center:
            _send_f64(stdout, variance(values, center))
        else:
            _send_f64(stdout, variance(values))
    elif op == 12:
        if has_center:
            _send_f64(stdout, pvariance(values, center))
        else:
            _send_f64(stdout, pvariance(values))
    elif op == 13:
        if has_center:
            _send_f64(stdout, stdev(values, center))
        else:
            _send_f64(stdout, stdev(values))
    elif op == 14:
        if has_center:
            _send_f64(stdout, pstdev(values, center))
        else:
            _send_f64(stdout, pstdev(values))
    elif op == 15:
        _send_f64_list(stdout, quantiles(values, quantile_n, method))
    else:
        raise Error("unknown Statistics operation")


def _run_f64(
    op: UInt8,
    values: List[Float64],
    weights: List[Float64],
    weighted: Bool,
    has_center: Bool,
    center: Float64,
    extra_f64: Float64,
    quantile_n: Int,
    method: String,
    mut stdout: RawFileDescriptor,
) raises:
    if op == 1:
        _send_f64(stdout, mean(values))
    elif op == 2:
        if weighted:
            _send_f64(stdout, fmean(values, weights))
        else:
            _send_f64(stdout, fmean(values))
    elif op == 3:
        _send_f64(stdout, geometric_mean(values))
    elif op == 4:
        if weighted:
            _send_f64(stdout, harmonic_mean(values, weights))
        else:
            _send_f64(stdout, harmonic_mean(values))
    elif op == 5:
        _send_f64(stdout, median(values))
    elif op == 6:
        _send_f64(stdout, median_low(values))
    elif op == 7:
        _send_f64(stdout, median_high(values))
    elif op == 8:
        _send_f64(stdout, median_grouped(values, extra_f64))
    elif op == 9 or op == 10:
        raise Error("operation is not supported for Float64 data")
    elif op == 11:
        if has_center:
            _send_f64(stdout, variance(values, center))
        else:
            _send_f64(stdout, variance(values))
    elif op == 12:
        if has_center:
            _send_f64(stdout, pvariance(values, center))
        else:
            _send_f64(stdout, pvariance(values))
    elif op == 13:
        if has_center:
            _send_f64(stdout, stdev(values, center))
        else:
            _send_f64(stdout, stdev(values))
    elif op == 14:
        if has_center:
            _send_f64(stdout, pstdev(values, center))
        else:
            _send_f64(stdout, pstdev(values))
    elif op == 15:
        _send_f64_list(stdout, quantiles(values, quantile_n, method))
    else:
        raise Error("unknown Statistics operation")


def _run_string(op: UInt8, values: List[String], mut stdout: RawFileDescriptor) raises:
    if op == 6:
        _send_string(stdout, median_low(values))
    elif op == 7:
        _send_string(stdout, median_high(values))
    elif op == 9:
        _send_string(stdout, mode(values))
    elif op == 10:
        _send_string_list(stdout, multimode(values))
    else:
        raise Error("operation is not supported for String data")


def _handle(body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    var view = Span(body)
    if len(view) < 7:
        raise Error("malformed request: truncated header")
    var offset = 0
    var op = view[offset]
    offset += 1
    var kind = view[offset]
    offset += 1
    var flags = view[offset]
    offset += 1
    var count = Int(_decode_u32(view, offset))
    if count > 100000:
        raise Error("malformed request: dataset exceeds test limit")
    var weighted = (flags & 1) != 0
    var has_center = (flags & 2) != 0
    var extra_f64 = Float64(1)
    var quantile_n = 4
    var method = String("exclusive")

    if kind == 0:
        var values = List[Int64](capacity=count)
        for _ in range(count):
            values.append(_decode_i64(view, offset))
        var weights = List[Int64]()
        if weighted:
            var weight_count = Int(_decode_u32(view, offset))
            if weight_count > 100000:
                raise Error("malformed request: weights exceed test limit")
            for _ in range(weight_count):
                weights.append(_decode_i64(view, offset))
        var center = Float64(0)
        if has_center:
            center = _decode_f64(view, offset)
        if op == 8:
            extra_f64 = _decode_f64(view, offset)
        if op == 15:
            quantile_n = Int(_decode_u32(view, offset))
            var method_code = view[offset]
            offset += 1
            if method_code == 1:
                method = String("inclusive")
            elif method_code != 0:
                method = String("invalid")
        if offset != len(view):
            raise Error("malformed request: trailing bytes")
        _run_i64(op, values, weights, weighted, has_center, center, extra_f64, quantile_n, method, stdout)
    elif kind == 1:
        var values = List[Float64](capacity=count)
        for _ in range(count):
            values.append(_decode_f64(view, offset))
        var weights = List[Float64]()
        if weighted:
            var weight_count = Int(_decode_u32(view, offset))
            if weight_count > 100000:
                raise Error("malformed request: weights exceed test limit")
            for _ in range(weight_count):
                weights.append(_decode_f64(view, offset))
        var center = Float64(0)
        if has_center:
            center = _decode_f64(view, offset)
        if op == 8:
            extra_f64 = _decode_f64(view, offset)
        if op == 15:
            quantile_n = Int(_decode_u32(view, offset))
            var method_code = view[offset]
            offset += 1
            if method_code == 1:
                method = String("inclusive")
            elif method_code != 0:
                method = String("invalid")
        if offset != len(view):
            raise Error("malformed request: trailing bytes")
        _run_f64(op, values, weights, weighted, has_center, center, extra_f64, quantile_n, method, stdout)
    elif kind == 2:
        var values = List[String](capacity=count)
        for _ in range(count):
            values.append(_decode_string(view, offset))
        if offset != len(view):
            raise Error("malformed request: trailing bytes")
        _run_string(op, values, stdout)
    else:
        raise Error("malformed request: unknown element type")


def _read_frame(mut stdin: RawFileDescriptor, mut body: List[UInt8]) raises -> Bool:
    var header = List[UInt8](capacity=4)
    for _ in range(4):
        header.append(0)
    var header_size = _read_exact(stdin, header)
    if header_size == 0:
        return False
    if header_size != 4:
        raise Error("malformed frame: truncated header")
    var header_view = Span(header)
    var header_offset = 0
    var size = Int(_decode_u32(header_view, header_offset))
    if size > MAX_FRAME_BYTES:
        raise Error("malformed frame: size limit exceeded")
    body = List[UInt8](capacity=size)
    for _ in range(size):
        body.append(0)
    if _read_exact(stdin, body) != size:
        raise Error("malformed frame: truncated body")
    return True


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    while True:
        var body = List[UInt8]()
        if not _read_frame(stdin, body):
            return
        try:
            _handle(body, stdout)
        except error:
            _send_error(stdout, String(error))
