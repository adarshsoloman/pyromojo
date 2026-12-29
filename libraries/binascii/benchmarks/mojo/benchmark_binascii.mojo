"""Native Mojo validation/timing driver for the binascii benchmark dataset.

Usage:

    benchmark_binascii [--validate] < dataset.bin

Timing mode prints one ``WORKLOAD`` line per workload with batch samples and
single-call latency samples using ``perf_counter_ns``. Validation mode writes a
deterministic binary stream of exact output bytes for comparison against the
CPython 3.12.3 driver. Dataset I/O and parsing happen outside timed regions.
"""

from std.collections import List
from std.io import RawFileDescriptor
from std.sys import argv
from std.time import perf_counter_ns

from mojo_binascii import (
    a2b_base64,
    a2b_hex,
    a2b_qp,
    a2b_uu,
    b2a_base64,
    b2a_hex,
    b2a_qp,
    b2a_uu,
    crc32,
    crc_hqx,
    hexlify,
    unhexlify,
)


comptime DATASET_MAGIC_0: UInt8 = 80  # P
comptime DATASET_MAGIC_1: UInt8 = 77  # M
comptime DATASET_MAGIC_2: UInt8 = 66  # B
comptime DATASET_MAGIC_3: UInt8 = 73  # I
comptime DATASET_MAGIC_4: UInt8 = 78  # N
comptime DATASET_MAGIC_5: UInt8 = 48  # 0
comptime DATASET_MAGIC_6: UInt8 = 48  # 0
comptime DATASET_MAGIC_7: UInt8 = 49  # 1

comptime VALIDATION_MAGIC_0: UInt8 = 80  # P
comptime VALIDATION_MAGIC_1: UInt8 = 77  # M
comptime VALIDATION_MAGIC_2: UInt8 = 66  # B
comptime VALIDATION_MAGIC_3: UInt8 = 73  # I
comptime VALIDATION_MAGIC_4: UInt8 = 78  # N
comptime VALIDATION_MAGIC_5: UInt8 = 86  # V
comptime VALIDATION_MAGIC_6: UInt8 = 48  # 0
comptime VALIDATION_MAGIC_7: UInt8 = 49  # 1

comptime OP_B2A_HEX: Int = 1
comptime OP_HEXLIFY: Int = 2
comptime OP_B2A_HEX_SEP: Int = 3
comptime OP_A2B_HEX: Int = 4
comptime OP_UNHEXLIFY: Int = 5
comptime OP_B2A_BASE64: Int = 6
comptime OP_A2B_BASE64: Int = 7
comptime OP_B2A_UU: Int = 8
comptime OP_A2B_UU: Int = 9
comptime OP_B2A_QP: Int = 10
comptime OP_A2B_QP: Int = 11
comptime OP_CRC32: Int = 12
comptime OP_CRC_HQX: Int = 13

comptime FLAG_NEWLINE: Int = 1
comptime FLAG_STRICT: Int = 2
comptime FLAG_QUOTETABS: Int = 4
comptime FLAG_ISTEXT: Int = 8
comptime FLAG_HEADER: Int = 16
comptime FLAG_BACKTICK: Int = 32
comptime FLAG_SEP_PRESENT: Int = 64


@fieldwise_init
struct Workload(Movable):
    var id: String
    var op: Int
    var pattern: Int
    var flags: Int
    var reps: Int
    var warmups: Int
    var samples: Int
    var latency_samples: Int
    var size: Int
    var payload_bytes: Int
    var option1: Int
    var option2: Int
    var input_index: Int


@fieldwise_init
struct Measurement(Movable):
    var samples: List[Int]
    var latencies: List[Int]
    var checksum: Int
    var out_len: Int


def _read_u8(view: Span[UInt8, _], mut offset: Int) raises -> UInt8:
    if offset >= len(view):
        raise Error("dataset: truncated u8")
    var value = view[offset]
    offset += 1
    return value


def _read_u32(view: Span[UInt8, _], mut offset: Int) raises -> UInt32:
    if offset > len(view) or len(view) - offset < 4:
        raise Error("dataset: truncated u32")
    var value = (UInt32(view[offset]) << 24) | (UInt32(view[offset + 1]) << 16)
    value |= (UInt32(view[offset + 2]) << 8) | UInt32(view[offset + 3])
    offset += 4
    return value


def _read_u64(view: Span[UInt8, _], mut offset: Int) raises -> UInt64:
    if offset > len(view) or len(view) - offset < 8:
        raise Error("dataset: truncated u64")
    var value: UInt64 = 0
    for _ in range(8):
        value = (value << 8) | UInt64(view[offset])
        offset += 1
    return value


def _read_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int64:
    return Int64(from_bits=_read_u64(view, offset))


def _read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(_read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("dataset: truncated string")
    var text = String(from_utf8=view[offset : offset + size])
    offset += size
    return text^


def _parse_workload(view: Span[UInt8, _]) raises -> Workload:
    var offset = 0
    var identifier = _read_string(view, offset)
    var op = Int(_read_u8(view, offset))
    var pattern = Int(_read_u8(view, offset))
    var flags = Int(_read_u8(view, offset))
    var reserved = Int(_read_u8(view, offset))
    if reserved != 0:
        raise Error("dataset: reserved workload byte is not zero")
    var reps = Int(_read_i64(view, offset))
    var warmups = Int(_read_i64(view, offset))
    var samples = Int(_read_i64(view, offset))
    var latency_samples = Int(_read_i64(view, offset))
    var size = Int(_read_i64(view, offset))
    var payload_bytes = Int(_read_i64(view, offset))
    var option1 = Int(_read_i64(view, offset))
    var option2 = Int(_read_i64(view, offset))
    var input_index = Int(_read_i64(view, offset))
    if offset != len(view):
        raise Error("dataset: trailing workload bytes")
    return Workload(
        id=identifier^,
        op=op,
        pattern=pattern,
        flags=flags,
        reps=reps,
        warmups=warmups,
        samples=samples,
        latency_samples=latency_samples,
        size=size,
        payload_bytes=payload_bytes,
        option1=option1,
        option2=option2,
        input_index=input_index,
    )


def _is_crc(op: Int) -> Bool:
    return op == OP_CRC32 or op == OP_CRC_HQX


def _compute_list(
    workload: Workload, input: Span[UInt8, _]
) raises -> List[UInt8]:
    var flags = workload.flags
    var op = workload.op
    if op == OP_B2A_HEX:
        return b2a_hex(input)
    if op == OP_HEXLIFY:
        return hexlify(input)
    if op == OP_B2A_HEX_SEP:
        return b2a_hex(
            input,
            UInt8(workload.option2),
            workload.option1,
        )
    if op == OP_A2B_HEX:
        return a2b_hex(input)
    if op == OP_UNHEXLIFY:
        return unhexlify(input)
    if op == OP_B2A_BASE64:
        return b2a_base64(input, (flags & FLAG_NEWLINE) != 0)
    if op == OP_A2B_BASE64:
        return a2b_base64(input, (flags & FLAG_STRICT) != 0)
    if op == OP_B2A_UU:
        return b2a_uu(input, (flags & FLAG_BACKTICK) != 0)
    if op == OP_A2B_UU:
        return a2b_uu(input)
    if op == OP_B2A_QP:
        return b2a_qp(
            input,
            (flags & FLAG_QUOTETABS) != 0,
            (flags & FLAG_ISTEXT) != 0,
            (flags & FLAG_HEADER) != 0,
        )
    if op == OP_A2B_QP:
        return a2b_qp(input, (flags & FLAG_HEADER) != 0)
    raise Error("dataset: unknown byte operation")


def _compute_crc(workload: Workload, input: Span[UInt8, _]) -> UInt32:
    if workload.op == OP_CRC32:
        return UInt32(crc32(input, UInt32(workload.option1)))
    if workload.op == OP_CRC_HQX:
        return UInt32(crc_hqx(input, UInt16(workload.option1)))
    return 0


def _crc_out_len(op: Int) -> Int:
    if op == OP_CRC32:
        return 4
    return 2


def _measure_bytes(
    workload: Workload, input: Span[UInt8, _]
) raises -> Measurement:
    var samples = List[Int](capacity=workload.samples)
    var latencies = List[Int](capacity=workload.latency_samples)
    var checksum = 0
    var out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            var result = _compute_list(workload, input)
            out_len = len(result)
            checksum += out_len
    for _ in range(workload.samples):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            var result = _compute_list(workload, input)
            out_len = len(result)
            acc += out_len
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        var start = perf_counter_ns()
        var result = _compute_list(workload, input)
        var stop = perf_counter_ns()
        out_len = len(result)
        checksum += out_len
        latencies.append(stop - start)
    return Measurement(
        samples=samples^,
        latencies=latencies^,
        checksum=checksum,
        out_len=out_len,
    )


def _measure_crc(workload: Workload, input: Span[UInt8, _]) -> Measurement:
    var samples = List[Int](capacity=workload.samples)
    var latencies = List[Int](capacity=workload.latency_samples)
    var checksum = 0
    var out_len = _crc_out_len(workload.op)
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            checksum += Int(_compute_crc(workload, input))
    for _ in range(workload.samples):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            acc += Int(_compute_crc(workload, input))
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        var start = perf_counter_ns()
        var value = Int(_compute_crc(workload, input))
        var stop = perf_counter_ns()
        checksum += value
        latencies.append(stop - start)
    return Measurement(
        samples=samples^,
        latencies=latencies^,
        checksum=checksum,
        out_len=out_len,
    )


def _emit_timing(workload: Workload, measurement: Measurement):
    var line = (
        "WORKLOAD "
        + workload.id
        + " "
        + String(measurement.checksum)
        + " "
        + String(measurement.out_len)
        + " "
        + String(len(measurement.samples))
    )
    for sample in measurement.samples:
        line = line + " " + String(sample)
    line = line + " " + String(len(measurement.latencies))
    for latency in measurement.latencies:
        line = line + " " + String(latency)
    print(line)


def _append_u32(mut out: List[UInt8], value: UInt32):
    out.append(UInt8((value >> 24) & 0xFF))
    out.append(UInt8((value >> 16) & 0xFF))
    out.append(UInt8((value >> 8) & 0xFF))
    out.append(UInt8(value & 0xFF))


def _write_all(mut fd: RawFileDescriptor, payload: Span[UInt8, _]) raises:
    var offset = 0
    var total = len(payload)
    while offset < total:
        var end = offset + 65536
        if end > total:
            end = total
        fd.write_bytes(payload[offset:end])
        offset = end


def _write_validation_frame(
    mut fd: RawFileDescriptor,
    id: String,
    result: List[UInt8],
) raises:
    var header = List[UInt8](capacity=8 + id.byte_length())
    _append_u32(header, UInt32(id.byte_length()))
    for byte in id.as_bytes():
        header.append(byte)
    _append_u32(header, UInt32(len(result)))
    _write_all(fd, Span(header))
    _write_all(fd, Span(result))


def _pack_u32_be(value: UInt32) -> List[UInt8]:
    var out = List[UInt8](capacity=4)
    _append_u32(out, value)
    return out^


def _pack_u16_be(value: UInt16) -> List[UInt8]:
    var out = List[UInt8](capacity=2)
    out.append(UInt8((value >> 8) & 0xFF))
    out.append(UInt8(value & 0xFF))
    return out^


def _read_all_stdin() raises -> List[UInt8]:
    var fd = RawFileDescriptor(0)
    var result = List[UInt8]()
    var chunk = List[UInt8](capacity=65536)
    chunk.resize(65536, 0)
    while True:
        var view = Span(chunk)
        var count = fd.read_bytes(view)
        if count == 0:
            break
        result.extend(view[:count])
    return result^


def main() raises:
    var args = argv()
    var validate_only = len(args) == 2 and String(args[1]) == "--validate"
    if len(args) > 2 or (len(args) == 2 and not validate_only):
        raise Error("usage: benchmark_binascii [--validate] < dataset.bin")

    var data = _read_all_stdin()
    var view = Span(data)
    if len(view) < 8:
        raise Error("dataset: missing magic")
    if (
        view[0] != DATASET_MAGIC_0
        or view[1] != DATASET_MAGIC_1
        or view[2] != DATASET_MAGIC_2
        or view[3] != DATASET_MAGIC_3
        or view[4] != DATASET_MAGIC_4
        or view[5] != DATASET_MAGIC_5
        or view[6] != DATASET_MAGIC_6
        or view[7] != DATASET_MAGIC_7
    ):
        raise Error("dataset: bad magic")

    var offset = 8
    var payload_count = Int(_read_u32(view, offset))
    var payload_offsets = List[Int](capacity=payload_count)
    var payload_lengths = List[Int](capacity=payload_count)
    for _ in range(payload_count):
        var size = Int(_read_u32(view, offset))
        if offset > len(view) or size > len(view) - offset:
            raise Error("dataset: truncated payload")
        payload_offsets.append(offset)
        payload_lengths.append(size)
        offset += size

    var workloads_offset = offset
    var workload_count = 0
    var scan = offset
    while scan < len(view):
        if scan > len(view) or len(view) - scan < 4:
            raise Error("dataset: truncated frame")
        var length = Int(_read_u32(view, scan))
        if length > len(view) - scan:
            raise Error("dataset: truncated frame")
        scan += length
        workload_count += 1

    if validate_only:
        var fd = RawFileDescriptor(1)
        var header = List[UInt8](capacity=12)
        header.append(VALIDATION_MAGIC_0)
        header.append(VALIDATION_MAGIC_1)
        header.append(VALIDATION_MAGIC_2)
        header.append(VALIDATION_MAGIC_3)
        header.append(VALIDATION_MAGIC_4)
        header.append(VALIDATION_MAGIC_5)
        header.append(VALIDATION_MAGIC_6)
        header.append(VALIDATION_MAGIC_7)
        _append_u32(header, UInt32(workload_count))
        _write_all(fd, Span(header))
        offset = workloads_offset
        while offset < len(view):
            var length = Int(_read_u32(view, offset))
            var body = view[offset : offset + length]
            offset += length
            var workload = _parse_workload(body)
            var start = payload_offsets[workload.input_index]
            var input_len = payload_lengths[workload.input_index]
            var input = view[start : start + input_len]
            if _is_crc(workload.op):
                var value = _compute_crc(workload, input)
                if workload.op == OP_CRC32:
                    var packed = _pack_u32_be(value)
                    _write_validation_frame(fd, workload.id, packed)
                else:
                    var packed = _pack_u16_be(UInt16(value))
                    _write_validation_frame(fd, workload.id, packed)
            else:
                var result = _compute_list(workload, input)
                _write_validation_frame(fd, workload.id, result)
        return

    print("IMPL mojo")
    print("VERSION 1.2.0")
    offset = workloads_offset
    while offset < len(view):
        var length = Int(_read_u32(view, offset))
        var body = view[offset : offset + length]
        offset += length
        var workload = _parse_workload(body)
        var start = payload_offsets[workload.input_index]
        var input_len = payload_lengths[workload.input_index]
        var input = view[start : start + input_len]
        var measurement: Measurement
        if _is_crc(workload.op):
            measurement = _measure_crc(workload, input)
        else:
            measurement = _measure_bytes(workload, input)
        _emit_timing(workload, measurement)
    print("END")
