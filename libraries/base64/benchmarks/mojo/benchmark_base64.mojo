"""Native Mojo validation/timing driver for the base64 benchmark dataset.

Usage:

    benchmark_base64 [--validate] < dataset.bin

Timing mode prints one ``WORKLOAD`` line per workload; warm-ups and samples use
``perf_counter_ns``. Validation mode writes a deterministic binary stream of
exact output bytes for comparison against the CPython 3.12.3 driver. Dataset
I/O and parsing happen outside timed regions.
"""

from std.collections import List
from std.io import RawFileDescriptor
from std.sys import argv
from std.time import perf_counter_ns

from mojo_base64 import (
    A85DecodeOptions,
    A85EncodeOptions,
    B32DecodeOptions,
    B64DecodeOptions,
    B64EncodeOptions,
    a85decode,
    a85encode,
    b16decode,
    b16encode,
    b32decode,
    b32encode,
    b32hexdecode,
    b32hexencode,
    b64decode,
    b64encode,
    b85decode,
    b85encode,
    decodebytes,
    encodebytes,
    standard_b64decode,
    standard_b64encode,
    urlsafe_b64decode,
    urlsafe_b64encode,
)


comptime OP_B16ENCODE: Int = 1
comptime OP_B16DECODE: Int = 2
comptime OP_B32ENCODE: Int = 3
comptime OP_B32DECODE: Int = 4
comptime OP_B32HEXENCODE: Int = 5
comptime OP_B32HEXDECODE: Int = 6
comptime OP_B64ENCODE: Int = 7
comptime OP_B64DECODE: Int = 8
comptime OP_STANDARD_B64ENCODE: Int = 9
comptime OP_STANDARD_B64DECODE: Int = 10
comptime OP_URLSAFE_B64ENCODE: Int = 11
comptime OP_URLSAFE_B64DECODE: Int = 12
comptime OP_ENCODEBYTES: Int = 13
comptime OP_DECODEBYTES: Int = 14
comptime OP_B85ENCODE: Int = 15
comptime OP_B85DECODE: Int = 16
comptime OP_A85ENCODE: Int = 17
comptime OP_A85DECODE: Int = 18

comptime FLAG_VALIDATE: Int = 1
comptime FLAG_CASEFOLD: Int = 2
comptime FLAG_PAD: Int = 4
comptime FLAG_FOLDSPACES: Int = 8
comptime FLAG_ADOBE: Int = 16
comptime FLAG_IGNORECHARS: Int = 32
comptime FLAG_ALTCHARS: Int = 64
comptime FLAG_MAP01: Int = 128

comptime VALIDATION_MAGIC_0: UInt8 = 80  # P
comptime VALIDATION_MAGIC_1: UInt8 = 77  # M
comptime VALIDATION_MAGIC_2: UInt8 = 66  # B
comptime VALIDATION_MAGIC_3: UInt8 = 54  # 6
comptime VALIDATION_MAGIC_4: UInt8 = 52  # 4
comptime VALIDATION_MAGIC_5: UInt8 = 86  # V
comptime VALIDATION_MAGIC_6: UInt8 = 48  # 0
comptime VALIDATION_MAGIC_7: UInt8 = 49  # 1


@fieldwise_init
struct Workload(Movable):
    var id: String
    var codec: Int
    var op: Int
    var pattern: Int
    var flags: Int
    var reps: Int
    var warmups: Int
    var samples: Int
    var wrapcol: Int
    var size: Int
    var input_index: Int
    var altchars: List[UInt8]
    var map01: List[UInt8]
    var ignorechars: List[UInt8]


@fieldwise_init
struct Measurement(Movable):
    var samples: List[Int]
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


def _read_bytes(view: Span[UInt8, _], mut offset: Int) raises -> List[UInt8]:
    var size = Int(_read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("dataset: truncated bytes")
    var result = List[UInt8](capacity=size)
    for index in range(size):
        result.append(view[offset + index])
    offset += size
    return result^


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


def _parse_workload(view: Span[UInt8, _]) raises -> Workload:
    var offset = 0
    var identifier = _read_string(view, offset)
    var codec = Int(_read_u8(view, offset))
    var op = Int(_read_u8(view, offset))
    var pattern = Int(_read_u8(view, offset))
    var flags = Int(_read_u8(view, offset))
    var reps = Int(_read_i64(view, offset))
    var warmups = Int(_read_i64(view, offset))
    var samples = Int(_read_i64(view, offset))
    var wrapcol = Int(_read_i64(view, offset))
    var size = Int(_read_i64(view, offset))
    var input_index = Int(_read_i64(view, offset))
    var altchars = _read_bytes(view, offset)
    var map01 = _read_bytes(view, offset)
    var ignorechars = _read_bytes(view, offset)
    if offset != len(view):
        raise Error("dataset: trailing workload bytes")
    return Workload(
        id=identifier^,
        codec=codec,
        op=op,
        pattern=pattern,
        flags=flags,
        reps=reps,
        warmups=warmups,
        samples=samples,
        wrapcol=wrapcol,
        size=size,
        input_index=input_index,
        altchars=altchars^,
        map01=map01^,
        ignorechars=ignorechars^,
    )


def _compute(workload: Workload, input: Span[UInt8, _]) raises -> List[UInt8]:
    var flags = workload.flags
    if workload.op == OP_B16ENCODE:
        return b16encode(input)
    if workload.op == OP_B16DECODE:
        return b16decode(input, casefold=(flags & FLAG_CASEFOLD) != 0)
    if workload.op == OP_B32ENCODE:
        return b32encode(input)
    if workload.op == OP_B32DECODE:
        var options = B32DecodeOptions()
        if (flags & FLAG_CASEFOLD) != 0:
            options.casefold = True
        if (flags & FLAG_MAP01) != 0:
            options.has_map01 = True
            options.map01_length = len(workload.map01)
            if len(workload.map01) > 0:
                options.map01 = workload.map01[0]
        return b32decode(input, options)
    if workload.op == OP_B32HEXENCODE:
        return b32hexencode(input)
    if workload.op == OP_B32HEXDECODE:
        return b32hexdecode(input, casefold=(flags & FLAG_CASEFOLD) != 0)
    if workload.op == OP_B64ENCODE:
        if (flags & FLAG_ALTCHARS) != 0:
            var options = B64EncodeOptions.with_altchars(Span(workload.altchars))
            return b64encode(input, options)
        return b64encode(input)
    if workload.op == OP_B64DECODE:
        var options = B64DecodeOptions()
        if (flags & FLAG_VALIDATE) != 0:
            options.validate = True
        if (flags & FLAG_ALTCHARS) != 0:
            var alt = B64DecodeOptions.with_altchars(Span(workload.altchars))
            options.has_altchars = alt.has_altchars
            options.alt0 = alt.alt0
            options.alt1 = alt.alt1
        return b64decode(input, options)
    if workload.op == OP_STANDARD_B64ENCODE:
        return standard_b64encode(input)
    if workload.op == OP_STANDARD_B64DECODE:
        return standard_b64decode(input)
    if workload.op == OP_URLSAFE_B64ENCODE:
        return urlsafe_b64encode(input)
    if workload.op == OP_URLSAFE_B64DECODE:
        return urlsafe_b64decode(input)
    if workload.op == OP_ENCODEBYTES:
        return encodebytes(input)
    if workload.op == OP_DECODEBYTES:
        return decodebytes(input)
    if workload.op == OP_B85ENCODE:
        return b85encode(input, pad=(flags & FLAG_PAD) != 0)
    if workload.op == OP_B85DECODE:
        return b85decode(input)
    if workload.op == OP_A85ENCODE:
        var options = A85EncodeOptions()
        options.foldspaces = (flags & FLAG_FOLDSPACES) != 0
        options.wrapcol = workload.wrapcol
        options.pad = (flags & FLAG_PAD) != 0
        options.adobe = (flags & FLAG_ADOBE) != 0
        return a85encode(input, options)
    if workload.op == OP_A85DECODE:
        if (flags & FLAG_IGNORECHARS) != 0:
            var options = A85DecodeOptions.from_ignorechars(
                Span(workload.ignorechars)
            )
            options.foldspaces = (flags & FLAG_FOLDSPACES) != 0
            options.adobe = (flags & FLAG_ADOBE) != 0
            return a85decode(input, options)
        var options = A85DecodeOptions()
        options.foldspaces = (flags & FLAG_FOLDSPACES) != 0
        options.adobe = (flags & FLAG_ADOBE) != 0
        return a85decode(input, options)
    raise Error("dataset: unknown operation")


def _guard(result: List[UInt8]) -> Int:
    var n = len(result)
    if n == 0:
        return 0
    return n + Int(result[0]) + Int(result[n // 2]) * 17 + Int(result[n - 1]) * 97


def _measure(workload: Workload, input: Span[UInt8, _]) raises -> Measurement:
    var samples = List[Int](capacity=workload.samples)
    var checksum = 0
    var out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            var result = _compute(workload, input)
            checksum += _guard(result)
            out_len = len(result)
    for _ in range(workload.samples):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            var result = _compute(workload, input)
            acc += _guard(result)
            out_len = len(result)
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    return Measurement(samples=samples^, checksum=checksum, out_len=out_len)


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


def main() raises:
    var args = argv()
    var validate_only = len(args) == 2 and String(args[1]) == "--validate"
    if len(args) > 2 or (len(args) == 2 and not validate_only):
        raise Error("usage: benchmark_base64 [--validate] < dataset.bin")

    var data = _read_all_stdin()
    var view = Span(data)
    if len(view) < 8:
        raise Error("dataset: missing magic")
    if (
        view[0] != 80
        or view[1] != 77
        or view[2] != 66
        or view[3] != 54
        or view[4] != 52
        or view[5] != 66
        or view[6] != 48
        or view[7] != 49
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
            var result = _compute(workload, input)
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
        var measurement = _measure(workload, input)
        _emit_timing(workload, measurement)
    print("END")
