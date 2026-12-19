"""Native Mojo validation/timing driver for the CSV benchmark dataset.

Usage:

    benchmark_csv [--validate] < dataset.bin

Timing mode prints one ``WORKLOAD`` line per workload; each operation is
self-timed with ``perf_counter_ns`` after input preparation. Validation mode
writes a deterministic binary stream of exact canonical outputs for
byte-for-byte comparison against the CPython 3.12.3 driver. Dataset I/O,
input decoding, and validation serialization are outside timed regions.
"""

from std.collections import List
from std.io import RawFileDescriptor
from std.sys import argv
from std.time import perf_counter_ns

from mojo_csv import (
    Dialect,
    ReaderOptions,
    parse_csv,
    write_csv,
)


comptime OP_PARSE: Int = 1
comptime OP_WRITE: Int = 2

comptime FLAG_HAS_QUOTE: Int = 1
comptime FLAG_HAS_ESCAPE: Int = 2
comptime FLAG_DOUBLEQUOTE: Int = 4
comptime FLAG_SKIPINITIALSPACE: Int = 8
comptime FLAG_STRICT: Int = 16

comptime VALIDATION_MAGIC_0: UInt8 = 80  # P
comptime VALIDATION_MAGIC_1: UInt8 = 77  # M
comptime VALIDATION_MAGIC_2: UInt8 = 67  # C
comptime VALIDATION_MAGIC_3: UInt8 = 53  # 5
comptime VALIDATION_MAGIC_4: UInt8 = 86  # V
comptime VALIDATION_MAGIC_5: UInt8 = 65  # A
comptime VALIDATION_MAGIC_6: UInt8 = 76  # L
comptime VALIDATION_MAGIC_7: UInt8 = 49  # 1


@fieldwise_init
struct Workload(Movable):
    var id: String
    var op: Int
    var dialect: Dialect
    var field_size_limit: Int
    var reps: Int
    var warmups: Int
    var samples: Int
    var payload_index: Int


@fieldwise_init
struct Measurement(Movable):
    var samples: List[Int]
    var checksum: Int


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


def _read_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int:
    return Int(Int64(from_bits=_read_u64(view, offset)))


def _read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(_read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("dataset: truncated string")
    var text = String(from_utf8=view[offset : offset + size])
    offset += size
    return text^


def _skip_string(view: Span[UInt8, _], mut offset: Int) raises:
    var size = Int(_read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("dataset: truncated string")
    offset += size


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


def _read_workload(view: Span[UInt8, _], mut offset: Int) raises -> Workload:
    var identifier = _read_string(view, offset)
    _skip_string(view, offset)  # profile name (metadata only)
    var op = Int(_read_u8(view, offset))
    var flags = Int(_read_u8(view, offset))
    var delimiter = _read_string(view, offset)
    var quotechar = _read_string(view, offset)
    var escapechar = _read_string(view, offset)
    var lineterminator = _read_string(view, offset)
    var quoting = _read_i64(view, offset)
    var field_limit = _read_i64(view, offset)
    var reps = _read_i64(view, offset)
    var warmups = _read_i64(view, offset)
    var samples = _read_i64(view, offset)
    var payload_index = _read_i64(view, offset)
    _ = _read_i64(view, offset)  # row_count metadata
    _ = _read_i64(view, offset)  # seed metadata
    _ = _read_i64(view, offset)  # input_bytes metadata

    var dialect = Dialect()
    dialect.delimiter = delimiter^
    dialect.quotechar = quotechar^
    dialect.has_quotechar = (flags & FLAG_HAS_QUOTE) != 0
    dialect.escapechar = escapechar^
    dialect.has_escapechar = (flags & FLAG_HAS_ESCAPE) != 0
    dialect.doublequote = (flags & FLAG_DOUBLEQUOTE) != 0
    dialect.skipinitialspace = (flags & FLAG_SKIPINITIALSPACE) != 0
    dialect.lineterminator = lineterminator^
    dialect.quoting = quoting
    dialect.strict = (flags & FLAG_STRICT) != 0

    return Workload(
        id=identifier^,
        op=op,
        dialect=dialect^,
        field_size_limit=field_limit,
        reps=reps,
        warmups=warmups,
        samples=samples,
        payload_index=payload_index,
    )


def _decode_rows(payload: Span[UInt8, _]) raises -> List[List[String]]:
    var offset = 0
    var row_count = Int(_read_u32(payload, offset))
    if row_count > len(payload):
        raise Error("dataset: row count exceeds payload")
    var rows = List[List[String]]()
    for _ in range(row_count):
        var field_count = Int(_read_u32(payload, offset))
        if field_count > len(payload):
            raise Error("dataset: field count exceeds payload")
        var row = List[String]()
        for _ in range(field_count):
            row.append(_read_string(payload, offset))
        rows.append(row^)
    if offset != len(payload):
        raise Error("dataset: trailing row payload bytes")
    return rows^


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
    identifier: String,
    result: List[UInt8],
) raises:
    var header = List[UInt8](capacity=8 + identifier.byte_length())
    _append_u32(header, UInt32(identifier.byte_length()))
    for byte in identifier.as_bytes():
        header.append(byte)
    _append_u32(header, UInt32(len(result)))
    _write_all(fd, Span(header))
    _write_all(fd, Span(result))


def _serialize_rows(rows: List[List[String]]) raises -> List[UInt8]:
    var out = List[UInt8]()
    _append_u32(out, UInt32(len(rows)))
    for row_index in range(len(rows)):
        var row_len = len(rows[row_index])
        _append_u32(out, UInt32(row_len))
        for field_index in range(row_len):
            var field_len = rows[row_index][field_index].byte_length()
            _append_u32(out, UInt32(field_len))
            for byte in rows[row_index][field_index].as_bytes():
                out.append(byte)
    return out^


def _string_bytes(text: String) -> List[UInt8]:
    var out = List[UInt8](capacity=text.byte_length())
    for byte in text.as_bytes():
        out.append(byte)
    return out^


def _parse_guard(rows: List[List[String]]) -> Int:
    var count = len(rows)
    if count == 0:
        return 0
    var value = count * 1000003 + len(rows[0])
    value = value * 1000003 + len(rows[count - 1])
    return value


def _write_guard(text: String) -> Int:
    return text.byte_length()


def _measure(workload: Workload, payload: Span[UInt8, _]) raises -> Measurement:
    var samples = List[Int](capacity=workload.samples)
    var checksum = 0
    if workload.op == OP_PARSE:
        var text = String(from_utf8=payload)
        var dialect = workload.dialect
        var options = ReaderOptions.with_field_size_limit(
            workload.field_size_limit
        )
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                var result = parse_csv(text, dialect, options)
                checksum += _parse_guard(result)
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                var result = parse_csv(text, dialect, options)
                acc += _parse_guard(result)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
    else:
        var rows = _decode_rows(payload)
        var dialect = workload.dialect
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                var result = write_csv(rows, dialect)
                checksum += _write_guard(result)
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                var result = write_csv(rows, dialect)
                acc += _write_guard(result)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
    return Measurement(samples=samples^, checksum=checksum)


def _emit_timing(workload: Workload, measurement: Measurement):
    var line = (
        "WORKLOAD "
        + workload.id
        + " "
        + String(measurement.checksum)
        + " "
        + String(len(measurement.samples))
    )
    for sample in measurement.samples:
        line = line + " " + String(sample)
    print(line)


def main() raises:
    var args = argv()
    var validate_only = len(args) == 2 and String(args[1]) == "--validate"
    if len(args) > 2 or (len(args) == 2 and not validate_only):
        raise Error("usage: benchmark_csv [--validate] < dataset.bin")

    var data = _read_all_stdin()
    var view = Span(data)
    if len(view) < 12:
        raise Error("dataset: missing header")
    if (
        view[0] != 80
        or view[1] != 77
        or view[2] != 67
        or view[3] != 53
        or view[4] != 83
        or view[5] != 86
        or view[6] != 48
        or view[7] != 49
    ):
        raise Error("dataset: bad magic")

    var offset = 8
    var payload_count = Int(_read_u32(view, offset))
    if payload_count > len(view):
        raise Error("dataset: payload count exceeds dataset")
    var payload_offsets = List[Int](capacity=payload_count)
    var payload_lengths = List[Int](capacity=payload_count)
    for _ in range(payload_count):
        var size = Int(_read_u32(view, offset))
        if offset > len(view) or size > len(view) - offset:
            raise Error("dataset: truncated payload")
        payload_offsets.append(offset)
        payload_lengths.append(size)
        offset += size

    var workload_count = Int(_read_u32(view, offset))
    if workload_count > len(view):
        raise Error("dataset: workload count exceeds dataset")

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
        for _ in range(workload_count):
            var workload = _read_workload(view, offset)
            var index = workload.payload_index
            if index < 0 or index >= payload_count:
                raise Error("dataset: bad payload index")
            var payload = view[
                payload_offsets[index] : payload_offsets[index]
                + payload_lengths[index]
            ]
            var result: List[UInt8]
            if workload.op == OP_PARSE:
                var text = String(from_utf8=payload)
                var options = ReaderOptions.with_field_size_limit(
                    workload.field_size_limit
                )
                var rows = parse_csv(text, workload.dialect, options)
                result = _serialize_rows(rows)
            else:
                var rows = _decode_rows(payload)
                var output = write_csv(rows, workload.dialect)
                result = _string_bytes(output)
            _write_validation_frame(fd, workload.id, result)
        if offset != len(view):
            raise Error("dataset: trailing bytes")
        return

    print("IMPL mojo")
    print("VERSION 1.2.0")
    for _ in range(workload_count):
        var workload = _read_workload(view, offset)
        var index = workload.payload_index
        if index < 0 or index >= payload_count:
            raise Error("dataset: bad payload index")
        var payload = view[
            payload_offsets[index] : payload_offsets[index] + payload_lengths[index]
        ]
        var measurement = _measure(workload, payload)
        _emit_timing(workload, measurement)
    if offset != len(view):
        raise Error("dataset: trailing bytes")
    print("END")
