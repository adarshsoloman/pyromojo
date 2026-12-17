"""Native Mojo validation/timing driver for the struct benchmark dataset.

Usage:

    benchmark_struct [--validate] < dataset.bin

The orchestrator runs ``--validate`` first for both implementations to compare
full per-workload checksums, then runs timing mode. Dataset I/O and setup happen
outside timed regions. Both drivers self-time with ``perf_counter_ns``.
"""

from std.collections import List
from std.io import RawFileDescriptor
from std.sys import argv
from std.sys.info import Endian
from std.time import perf_counter_ns

from mojo_struct import (
    SV_BOOL,
    SV_BYTES,
    SV_FLOAT,
    SV_INT,
    SV_UINT,
    BinaryReader,
    BinaryWriter,
    StructFormat,
    StructValue,
    calcsize,
    iter_unpack,
    pack,
    pack_into,
    read_bool_at,
    read_f16_at,
    read_f32_at,
    read_f64_at,
    read_i16_at,
    read_i32_at,
    read_i64_at,
    read_i8_at,
    read_u16_at,
    read_u32_at,
    read_u64_at,
    read_u8_at,
    unpack,
    unpack_from,
    write_bool_at,
    write_bytes_at,
    write_f16_at,
    write_f32_at,
    write_f64_at,
    write_i16_at,
    write_i32_at,
    write_i64_at,
    write_i8_at,
    write_u16_at,
    write_u32_at,
    write_u64_at,
    write_u8_at,
)
from mojo_struct.codec import f64_bits_to_float64


comptime WARMUPS: Int = 5
comptime SAMPLES: Int = 7

comptime KIND_INT: UInt8 = 0
comptime KIND_UINT: UInt8 = 1
comptime KIND_FLOAT: UInt8 = 2
comptime KIND_BOOL: UInt8 = 3
comptime KIND_BYTES: UInt8 = 4

comptime TE_U8: Int = 1
comptime TE_U16: Int = 2
comptime TE_U32: Int = 3
comptime TE_U64: Int = 4
comptime TE_I8: Int = 5
comptime TE_I16: Int = 6
comptime TE_I32: Int = 7
comptime TE_I64: Int = 8
comptime TE_F16: Int = 9
comptime TE_F32: Int = 10
comptime TE_F64: Int = 11
comptime TE_BOOL: Int = 12

comptime CAT_SCALAR_WRITE: Int = 1
comptime CAT_SCALAR_READ: Int = 2
comptime CAT_WRITER: Int = 3
comptime CAT_READER: Int = 4
comptime CAT_CALCSIZE: Int = 5
comptime CAT_FORMAT_CONSTRUCT: Int = 6
comptime CAT_MODULE_PACK: Int = 7
comptime CAT_MODULE_UNPACK: Int = 8
comptime CAT_FORMAT_PACK: Int = 9
comptime CAT_FORMAT_UNPACK: Int = 10
comptime CAT_MODULE_PACK_INTO: Int = 11
comptime CAT_FORMAT_PACK_INTO: Int = 12
comptime CAT_MODULE_UNPACK_FROM: Int = 13
comptime CAT_FORMAT_UNPACK_FROM: Int = 14
comptime CAT_MODULE_ITER_UNPACK: Int = 15
comptime CAT_FORMAT_ITER_UNPACK: Int = 16

comptime W_SCALAR: Int = 1
comptime W_MIXED: Int = 2
comptime W_BULK: Int = 3
comptime W_ZEROS: Int = 4
comptime W_CONSTRUCT_DEFAULT: Int = 5
comptime W_CONSTRUCT_CAP: Int = 6

comptime R_SCALAR: Int = 1
comptime R_MIXED: Int = 2
comptime R_CURSOR: Int = 3
comptime R_REMAINING: Int = 4


struct Checksum(Movable):
    var h1: UInt64
    var h2: UInt64

    def __init__(out self):
        self.h1 = UInt64(0xCBF29CE484222325)
        self.h2 = UInt64(0x84222325CBF29CE4)

    def mix_u8(mut self, value: UInt8):
        var v = UInt64(value) & UInt64(0xFF)
        self.h1 = (self.h1 ^ v) * UInt64(0x100000001B3)
        self.h2 = (self.h2 + v + 1) * UInt64(0x9E3779B97F4A7C15)

    def mix_u64(mut self, value: UInt64):
        for shift in range(56, -8, -8):
            self.mix_u8(UInt8((value >> UInt64(shift)) & UInt64(0xFF)))

    def mix_bytes(mut self, data: Span[UInt8, _]):
        for byte in data:
            self.mix_u8(byte)


@fieldwise_init
struct Measurement(Movable):
    var samples: List[Int]
    var guard: UInt64


@fieldwise_init
struct Workload(Movable):
    var id: String
    var category: Int
    var op: Int
    var type_code: Int
    var endian: Int
    var group: String
    var size_label: String
    var format_string: String
    var count: Int
    var reps: Int
    var offset: Int
    var param: Int
    var buffer: List[UInt8]
    var payload: List[UInt8]
    var field_types: List[UInt8]
    var values: List[StructValue]


def _kind_for_type(code: Int) -> UInt8:
    if code >= TE_U8 and code <= TE_U64:
        return KIND_UINT
    if code >= TE_I8 and code <= TE_I64:
        return KIND_INT
    if code >= TE_F16 and code <= TE_F64:
        return KIND_FLOAT
    return KIND_BOOL


def _hash_typed(mut h: Checksum, kind: UInt8, bits: UInt64):
    if kind == KIND_BOOL:
        h.mix_u8(kind)
        h.mix_u8(UInt8(1 if bits != 0 else 0))
    else:
        h.mix_u8(kind)
        h.mix_u64(bits)


def _hash_value(mut h: Checksum, value: StructValue):
    if value.kind == SV_INT:
        h.mix_u8(KIND_INT)
        h.mix_u64(value.int_bits)
    elif value.kind == SV_UINT:
        h.mix_u8(KIND_UINT)
        h.mix_u64(value.uint_value)
    elif value.kind == SV_FLOAT:
        h.mix_u8(KIND_FLOAT)
        h.mix_u64(UInt64(value.float_value.to_bits()))
    elif value.kind == SV_BOOL:
        h.mix_u8(KIND_BOOL)
        h.mix_u8(UInt8(1 if value.bool_value else 0))
    else:
        var data = Span(value.bytes_value)
        h.mix_u8(KIND_BYTES)
        h.mix_u64(UInt64(len(data)))
        h.mix_bytes(data)


# ---------------------------------------------------------------------------
# Dataset decoding
# ---------------------------------------------------------------------------


def _read_u8(view: Span[UInt8, _], offset: Int) raises -> UInt8:
    if offset >= len(view):
        raise Error("dataset: truncated u8")
    return view[offset]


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
    var raw = _read_u64(view, offset)
    return Int(Int64(from_bits=raw))


def _read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(_read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("dataset: truncated string")
    var text = String(from_utf8=view[offset : offset + size])
    offset += size
    return text^


def _read_raw_bytes(view: Span[UInt8, _], mut offset: Int) raises -> List[UInt8]:
    var size = Int(_read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("dataset: truncated bytes")
    var data = List[UInt8](capacity=size)
    for index in range(size):
        data.append(view[offset + index])
    offset += size
    return data^


def _read_value(view: Span[UInt8, _], mut offset: Int) raises -> StructValue:
    var tag = Int(_read_u8(view, offset))
    offset += 1
    if tag == Int(KIND_INT):
        var bits = _read_u64(view, offset)
        return StructValue.from_int(Int64(from_bits=bits))
    if tag == Int(KIND_UINT):
        return StructValue.from_uint(_read_u64(view, offset))
    if tag == Int(KIND_FLOAT):
        return StructValue.from_float(f64_bits_to_float64(_read_u64(view, offset)))
    if tag == Int(KIND_BOOL):
        var flag = _read_u8(view, offset) != 0
        offset += 1
        return StructValue.from_bool(flag)
    if tag == Int(KIND_BYTES):
        var raw = _read_raw_bytes(view, offset)
        return StructValue.from_bytes(Span(raw))
    raise Error("dataset: unknown value tag")


def _read_values(view: Span[UInt8, _], mut offset: Int) raises -> List[StructValue]:
    var count = Int(_read_u32(view, offset))
    if count > len(view) - offset:
        raise Error("dataset: value count exceeds payload")
    var values = List[StructValue](capacity=count)
    for _ in range(count):
        values.append(_read_value(view, offset))
    return values^


def _parse_workload(body: Span[UInt8, _]) raises -> Workload:
    if len(body) < 4:
        raise Error("dataset: truncated workload header")
    var offset = 0
    var identifier = _read_string(body, offset)
    var category = Int(body[offset])
    var op = Int(body[offset + 1])
    var type_code = Int(body[offset + 2])
    var endian = Int(body[offset + 3])
    offset += 4
    var group = _read_string(body, offset)
    var size_label = _read_string(body, offset)
    var format_string = _read_string(body, offset)
    var count = _read_i64(body, offset)
    var reps = _read_i64(body, offset)
    var explicit_offset = _read_i64(body, offset)
    var param = _read_i64(body, offset)
    var buffer = _read_raw_bytes(body, offset)
    var payload = _read_raw_bytes(body, offset)
    var field_types = _read_raw_bytes(body, offset)
    var values = _read_values(body, offset)
    if offset != len(body):
        raise Error("dataset: trailing bytes in workload")
    var workload = Workload(
        id=identifier^,
        category=category,
        op=op,
        type_code=type_code,
        endian=endian,
        group=group^,
        size_label=size_label^,
        format_string=format_string^,
        count=count,
        reps=reps,
        offset=explicit_offset,
        param=param,
        buffer=buffer^,
        payload=payload^,
        field_types=field_types^,
        values=values^,
    )
    return workload^


def _read_all_stdin() raises -> List[UInt8]:
    var fd = RawFileDescriptor(0)
    var result = List[UInt8]()
    var chunk = List[UInt8](capacity=4096)
    chunk.resize(4096, 0)
    while True:
        var view = Span(chunk)
        var count = fd.read_bytes(view)
        if count == 0:
            break
        for index in range(count):
            result.append(chunk[index])
    return result^


# ---------------------------------------------------------------------------
# Shared runtime helpers
# ---------------------------------------------------------------------------


def _endian_of(workload: Workload) -> Endian:
    return Endian.little if workload.endian == 0 else Endian.big


def _repeat_bytes(base: List[UInt8], count: Int) -> List[UInt8]:
    var out = List[UInt8](capacity=len(base) * count)
    for _ in range(count):
        for byte in base:
            out.append(byte)
    return out^


def _filled_bytes(length: Int, fill: UInt8) -> List[UInt8]:
    var out = List[UInt8](capacity=length)
    out.resize(length, fill)
    return out^


def _prefix_repeat(base: List[UInt8], count: Int, prefix: Int) -> List[UInt8]:
    var out = List[UInt8](capacity=prefix + len(base) * count)
    for _ in range(prefix):
        out.append(0)
    for _ in range(count):
        for byte in base:
            out.append(byte)
    return out^


def _observe_bytes(data: Span[UInt8, _]) -> Int:
    var length = len(data)
    if length == 0:
        return 0
    return length + Int(data[0]) + Int(data[length - 1])


def _type_width(code: Int) -> Int:
    if code == TE_U8 or code == TE_I8 or code == TE_BOOL:
        return 1
    if code == TE_U16 or code == TE_I16 or code == TE_F16:
        return 2
    if code == TE_U32 or code == TE_I32 or code == TE_F32:
        return 4
    return 8


def _record_size(field_types: List[UInt8]) -> Int:
    var total = 0
    for code in field_types:
        total += _type_width(Int(code))
    return total


def _scalar_write_at[
    code: Int
](
    mut span: Span[mut=True, UInt8, _],
    offset: Int,
    value: StructValue,
    endian: Endian,
) raises:
    if code == TE_U8:
        write_u8_at(span, offset, UInt8(value.uint_value))
    elif code == TE_U16:
        write_u16_at(span, offset, UInt16(value.uint_value), endian)
    elif code == TE_U32:
        write_u32_at(span, offset, UInt32(value.uint_value), endian)
    elif code == TE_U64:
        write_u64_at(span, offset, value.uint_value, endian)
    elif code == TE_I8:
        write_i8_at(span, offset, Int8(Int64(from_bits=value.int_bits)))
    elif code == TE_I16:
        write_i16_at(span, offset, Int16(Int64(from_bits=value.int_bits)), endian)
    elif code == TE_I32:
        write_i32_at(span, offset, Int32(Int64(from_bits=value.int_bits)), endian)
    elif code == TE_I64:
        write_i64_at(span, offset, Int64(from_bits=value.int_bits), endian)
    elif code == TE_F16:
        write_f16_at(span, offset, Float16(value.float_value), endian)
    elif code == TE_F32:
        write_f32_at(span, offset, Float32(value.float_value), endian)
    elif code == TE_F64:
        write_f64_at(span, offset, value.float_value, endian)
    else:
        write_bool_at(span, offset, value.bool_value)


def _scalar_write_at_rt(
    mut span: Span[mut=True, UInt8, _],
    offset: Int,
    code: Int,
    value: StructValue,
    endian: Endian,
) raises:
    if code == TE_U8:
        _scalar_write_at[TE_U8](span, offset, value, endian)
    elif code == TE_U16:
        _scalar_write_at[TE_U16](span, offset, value, endian)
    elif code == TE_U32:
        _scalar_write_at[TE_U32](span, offset, value, endian)
    elif code == TE_U64:
        _scalar_write_at[TE_U64](span, offset, value, endian)
    elif code == TE_I8:
        _scalar_write_at[TE_I8](span, offset, value, endian)
    elif code == TE_I16:
        _scalar_write_at[TE_I16](span, offset, value, endian)
    elif code == TE_I32:
        _scalar_write_at[TE_I32](span, offset, value, endian)
    elif code == TE_I64:
        _scalar_write_at[TE_I64](span, offset, value, endian)
    elif code == TE_F16:
        _scalar_write_at[TE_F16](span, offset, value, endian)
    elif code == TE_F32:
        _scalar_write_at[TE_F32](span, offset, value, endian)
    elif code == TE_F64:
        _scalar_write_at[TE_F64](span, offset, value, endian)
    else:
        _scalar_write_at[TE_BOOL](span, offset, value, endian)


def _scalar_read_bits_at[
    code: Int
](
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> UInt64:
    if code == TE_U8:
        return UInt64(read_u8_at(buffer, offset))
    if code == TE_U16:
        return UInt64(read_u16_at(buffer, offset, endian))
    if code == TE_U32:
        return UInt64(read_u32_at(buffer, offset, endian))
    if code == TE_U64:
        return read_u64_at(buffer, offset, endian)
    if code == TE_I8:
        return UInt64(Int64(read_i8_at(buffer, offset)).to_bits())
    if code == TE_I16:
        return UInt64(Int64(read_i16_at(buffer, offset, endian)).to_bits())
    if code == TE_I32:
        return UInt64(Int64(read_i32_at(buffer, offset, endian)).to_bits())
    if code == TE_I64:
        return UInt64(read_i64_at(buffer, offset, endian).to_bits())
    if code == TE_F16:
        return UInt64(Float64(read_f16_at(buffer, offset, endian)).to_bits())
    if code == TE_F32:
        return UInt64(Float64(read_f32_at(buffer, offset, endian)).to_bits())
    if code == TE_F64:
        return UInt64(read_f64_at(buffer, offset, endian).to_bits())
    if read_bool_at(buffer, offset):
        return 1
    return 0


def _scalar_read_bits_at_rt(
    buffer: Span[UInt8, _], offset: Int, code: Int, endian: Endian
) raises -> UInt64:
    if code == TE_U8:
        return _scalar_read_bits_at[TE_U8](buffer, offset, endian)
    if code == TE_U16:
        return _scalar_read_bits_at[TE_U16](buffer, offset, endian)
    if code == TE_U32:
        return _scalar_read_bits_at[TE_U32](buffer, offset, endian)
    if code == TE_U64:
        return _scalar_read_bits_at[TE_U64](buffer, offset, endian)
    if code == TE_I8:
        return _scalar_read_bits_at[TE_I8](buffer, offset, endian)
    if code == TE_I16:
        return _scalar_read_bits_at[TE_I16](buffer, offset, endian)
    if code == TE_I32:
        return _scalar_read_bits_at[TE_I32](buffer, offset, endian)
    if code == TE_I64:
        return _scalar_read_bits_at[TE_I64](buffer, offset, endian)
    if code == TE_F16:
        return _scalar_read_bits_at[TE_F16](buffer, offset, endian)
    if code == TE_F32:
        return _scalar_read_bits_at[TE_F32](buffer, offset, endian)
    if code == TE_F64:
        return _scalar_read_bits_at[TE_F64](buffer, offset, endian)
    return _scalar_read_bits_at[TE_BOOL](buffer, offset, endian)


def _writer_write_scalar[code: Int](mut writer: BinaryWriter, value: StructValue):
    if code == TE_U8:
        writer.write_u8(UInt8(value.uint_value))
    elif code == TE_U16:
        writer.write_u16(UInt16(value.uint_value))
    elif code == TE_U32:
        writer.write_u32(UInt32(value.uint_value))
    elif code == TE_U64:
        writer.write_u64(value.uint_value)
    elif code == TE_I8:
        writer.write_i8(Int8(Int64(from_bits=value.int_bits)))
    elif code == TE_I16:
        writer.write_i16(Int16(Int64(from_bits=value.int_bits)))
    elif code == TE_I32:
        writer.write_i32(Int32(Int64(from_bits=value.int_bits)))
    elif code == TE_I64:
        writer.write_i64(Int64(from_bits=value.int_bits))
    elif code == TE_F16:
        writer.write_f16(Float16(value.float_value))
    elif code == TE_F32:
        writer.write_f32(Float32(value.float_value))
    elif code == TE_F64:
        writer.write_f64(value.float_value)
    else:
        writer.write_bool(value.bool_value)


def _writer_write_rt(mut writer: BinaryWriter, code: Int, value: StructValue):
    if code == TE_U8:
        _writer_write_scalar[TE_U8](writer, value)
    elif code == TE_U16:
        _writer_write_scalar[TE_U16](writer, value)
    elif code == TE_U32:
        _writer_write_scalar[TE_U32](writer, value)
    elif code == TE_U64:
        _writer_write_scalar[TE_U64](writer, value)
    elif code == TE_I8:
        _writer_write_scalar[TE_I8](writer, value)
    elif code == TE_I16:
        _writer_write_scalar[TE_I16](writer, value)
    elif code == TE_I32:
        _writer_write_scalar[TE_I32](writer, value)
    elif code == TE_I64:
        _writer_write_scalar[TE_I64](writer, value)
    elif code == TE_F16:
        _writer_write_scalar[TE_F16](writer, value)
    elif code == TE_F32:
        _writer_write_scalar[TE_F32](writer, value)
    elif code == TE_F64:
        _writer_write_scalar[TE_F64](writer, value)
    else:
        _writer_write_scalar[TE_BOOL](writer, value)


def _reader_read_bits_scalar[code: Int](mut reader: BinaryReader) raises -> UInt64:
    if code == TE_U8:
        return UInt64(reader.read_u8())
    if code == TE_U16:
        return UInt64(reader.read_u16())
    if code == TE_U32:
        return UInt64(reader.read_u32())
    if code == TE_U64:
        return reader.read_u64()
    if code == TE_I8:
        return UInt64(Int64(reader.read_i8()).to_bits())
    if code == TE_I16:
        return UInt64(Int64(reader.read_i16()).to_bits())
    if code == TE_I32:
        return UInt64(Int64(reader.read_i32()).to_bits())
    if code == TE_I64:
        return UInt64(reader.read_i64().to_bits())
    if code == TE_F16:
        return UInt64(Float64(reader.read_f16()).to_bits())
    if code == TE_F32:
        return UInt64(Float64(reader.read_f32()).to_bits())
    if code == TE_F64:
        return UInt64(reader.read_f64().to_bits())
    if reader.read_bool():
        return 1
    return 0


def _reader_read_bits_rt(mut reader: BinaryReader, code: Int) raises -> UInt64:
    if code == TE_U8:
        return _reader_read_bits_scalar[TE_U8](reader)
    if code == TE_U16:
        return _reader_read_bits_scalar[TE_U16](reader)
    if code == TE_U32:
        return _reader_read_bits_scalar[TE_U32](reader)
    if code == TE_U64:
        return _reader_read_bits_scalar[TE_U64](reader)
    if code == TE_I8:
        return _reader_read_bits_scalar[TE_I8](reader)
    if code == TE_I16:
        return _reader_read_bits_scalar[TE_I16](reader)
    if code == TE_I32:
        return _reader_read_bits_scalar[TE_I32](reader)
    if code == TE_I64:
        return _reader_read_bits_scalar[TE_I64](reader)
    if code == TE_F16:
        return _reader_read_bits_scalar[TE_F16](reader)
    if code == TE_F32:
        return _reader_read_bits_scalar[TE_F32](reader)
    if code == TE_F64:
        return _reader_read_bits_scalar[TE_F64](reader)
    return _reader_read_bits_scalar[TE_BOOL](reader)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _validate_writer(workload: Workload) raises -> Checksum:
    var h = Checksum()
    var count = Int(workload.count)
    var values_span = Span(workload.values)
    if workload.op == W_SCALAR:
        if workload.type_code == TE_U8:
            _validate_writer_scalar[TE_U8](workload, h)
        elif workload.type_code == TE_U16:
            _validate_writer_scalar[TE_U16](workload, h)
        elif workload.type_code == TE_U32:
            _validate_writer_scalar[TE_U32](workload, h)
        elif workload.type_code == TE_U64:
            _validate_writer_scalar[TE_U64](workload, h)
        elif workload.type_code == TE_I8:
            _validate_writer_scalar[TE_I8](workload, h)
        elif workload.type_code == TE_I16:
            _validate_writer_scalar[TE_I16](workload, h)
        elif workload.type_code == TE_I32:
            _validate_writer_scalar[TE_I32](workload, h)
        elif workload.type_code == TE_I64:
            _validate_writer_scalar[TE_I64](workload, h)
        elif workload.type_code == TE_F16:
            _validate_writer_scalar[TE_F16](workload, h)
        elif workload.type_code == TE_F32:
            _validate_writer_scalar[TE_F32](workload, h)
        elif workload.type_code == TE_F64:
            _validate_writer_scalar[TE_F64](workload, h)
        else:
            _validate_writer_scalar[TE_BOOL](workload, h)
        return h^
    if workload.op == W_MIXED:
        var writer = BinaryWriter(_record_size(workload.field_types) * count, _endian_of(workload))
        for _ in range(count):
            for index in range(len(workload.field_types)):
                _writer_write_rt(
                    writer,
                    Int(workload.field_types[index]),
                    values_span[index],
                )
        h.mix_bytes(Span(writer.data))
    elif workload.op == W_BULK:
        var writer = BinaryWriter(len(workload.payload) * count, _endian_of(workload))
        for _ in range(count):
            writer.write_bytes(Span(workload.payload))
        h.mix_bytes(Span(writer.data))
    elif workload.op == W_ZEROS:
        var writer = BinaryWriter(Int(workload.param) * count, _endian_of(workload))
        for _ in range(count):
            writer.write_zeros(Int(workload.param))
        h.mix_bytes(Span(writer.data))
    elif workload.op == W_CONSTRUCT_DEFAULT:
        var fresh = BinaryWriter(_endian_of(workload))
        for index in range(len(workload.field_types)):
            _writer_write_rt(
                fresh,
                Int(workload.field_types[index]),
                values_span[index],
            )
        h.mix_bytes(Span(fresh.data))
    else:
        var fresh = BinaryWriter(_record_size(workload.field_types), _endian_of(workload))
        for index in range(len(workload.field_types)):
            _writer_write_rt(
                fresh,
                Int(workload.field_types[index]),
                values_span[index],
            )
        h.mix_bytes(Span(fresh.data))
    return h^


def _validate_writer_scalar[code: Int](
    workload: Workload, mut h: Checksum
) raises:
    var writer = BinaryWriter(_type_width(code) * Int(workload.count), _endian_of(workload))
    var value = workload.values[0].copy()
    for _ in range(Int(workload.count)):
        _writer_write_scalar[code](writer, value)
    h.mix_bytes(Span(writer.data))


def _validate_reader(workload: Workload) raises -> Checksum:
    var h = Checksum()
    var count = Int(workload.count)
    if workload.op == R_SCALAR:
        if workload.type_code == TE_U8:
            _validate_reader_scalar[TE_U8](workload, h)
        elif workload.type_code == TE_U16:
            _validate_reader_scalar[TE_U16](workload, h)
        elif workload.type_code == TE_U32:
            _validate_reader_scalar[TE_U32](workload, h)
        elif workload.type_code == TE_U64:
            _validate_reader_scalar[TE_U64](workload, h)
        elif workload.type_code == TE_I8:
            _validate_reader_scalar[TE_I8](workload, h)
        elif workload.type_code == TE_I16:
            _validate_reader_scalar[TE_I16](workload, h)
        elif workload.type_code == TE_I32:
            _validate_reader_scalar[TE_I32](workload, h)
        elif workload.type_code == TE_I64:
            _validate_reader_scalar[TE_I64](workload, h)
        elif workload.type_code == TE_F16:
            _validate_reader_scalar[TE_F16](workload, h)
        elif workload.type_code == TE_F32:
            _validate_reader_scalar[TE_F32](workload, h)
        elif workload.type_code == TE_F64:
            _validate_reader_scalar[TE_F64](workload, h)
        else:
            _validate_reader_scalar[TE_BOOL](workload, h)
        return h^
    if workload.op == R_MIXED:
        var full = _repeat_bytes(workload.buffer, count)
        var reader = BinaryReader(full.copy(), _endian_of(workload))
        for _ in range(count):
            for index in range(len(workload.field_types)):
                var code = Int(workload.field_types[index])
                var bits = _reader_read_bits_rt(reader, code)
                _hash_typed(h, _kind_for_type(code), bits)
        return h^
    var reader = BinaryReader(workload.buffer.copy(), _endian_of(workload))
    var length = len(workload.buffer)
    var mid = length // 2
    var acc: UInt64 = 0
    if workload.op == R_CURSOR:
        for _ in range(count):
            if mid < 0 or mid > length:
                raise Error("offset: seek position outside buffer")
            reader.seek(mid)
            acc += UInt64(reader.remaining())
            reader.seek(length)
            if reader.is_at_end():
                acc += 1
            reader.reset()
            acc += UInt64(reader.remaining())
    else:
        for _ in range(count):
            acc += UInt64(reader.remaining())
            if reader.is_at_end():
                acc += 1
    h.mix_u64(acc)
    return h^


def _validate_reader_scalar[code: Int](
    workload: Workload, mut h: Checksum
) raises:
    var full = _repeat_bytes(workload.buffer, Int(workload.count))
    var reader = BinaryReader(full.copy(), _endian_of(workload))
    var kind = _kind_for_type(code)
    for _ in range(Int(workload.count)):
        var bits = _reader_read_bits_scalar[code](reader)
        _hash_typed(h, kind, bits)


def _validate_scalar_write(workload: Workload) raises -> Checksum:
    var h = Checksum()
    if workload.type_code == 0:
        var record_size = _record_size(workload.field_types)
        var buffer = _filled_bytes(record_size, 0)
        var span = Span[mut=True](buffer)
        var offset = 0
        for index in range(len(workload.field_types)):
            var code = Int(workload.field_types[index])
            _scalar_write_at_rt(
                span,
                offset,
                code,
                workload.values[index],
                _endian_of(workload),
            )
            offset += _type_width(code)
        h.mix_bytes(Span(buffer))
        return h^
    if workload.type_code == TE_U8:
        _validate_scalar_write_one[TE_U8](workload, h)
    elif workload.type_code == TE_U16:
        _validate_scalar_write_one[TE_U16](workload, h)
    elif workload.type_code == TE_U32:
        _validate_scalar_write_one[TE_U32](workload, h)
    elif workload.type_code == TE_U64:
        _validate_scalar_write_one[TE_U64](workload, h)
    elif workload.type_code == TE_I8:
        _validate_scalar_write_one[TE_I8](workload, h)
    elif workload.type_code == TE_I16:
        _validate_scalar_write_one[TE_I16](workload, h)
    elif workload.type_code == TE_I32:
        _validate_scalar_write_one[TE_I32](workload, h)
    elif workload.type_code == TE_I64:
        _validate_scalar_write_one[TE_I64](workload, h)
    elif workload.type_code == TE_F16:
        _validate_scalar_write_one[TE_F16](workload, h)
    elif workload.type_code == TE_F32:
        _validate_scalar_write_one[TE_F32](workload, h)
    elif workload.type_code == TE_F64:
        _validate_scalar_write_one[TE_F64](workload, h)
    else:
        _validate_scalar_write_one[TE_BOOL](workload, h)
    return h^


def _validate_scalar_write_one[code: Int](
    workload: Workload, mut h: Checksum
) raises:
    var width = _type_width(code)
    var buffer = _filled_bytes(width, 0)
    var span = Span[mut=True](buffer)
    _scalar_write_at[code](span, 0, workload.values[0], _endian_of(workload))
    h.mix_bytes(Span(buffer))


def _validate_scalar_read(workload: Workload) raises -> Checksum:
    var h = Checksum()
    var buffer = Span(workload.buffer)
    if workload.type_code == 0:
        var offset = 0
        for index in range(len(workload.field_types)):
            var code = Int(workload.field_types[index])
            var bits = _scalar_read_bits_at_rt(
                buffer, offset, code, _endian_of(workload)
            )
            _hash_typed(h, _kind_for_type(code), bits)
            offset += _type_width(code)
        return h^
    if workload.type_code == TE_U8:
        _validate_scalar_read_one[TE_U8](workload, h)
    elif workload.type_code == TE_U16:
        _validate_scalar_read_one[TE_U16](workload, h)
    elif workload.type_code == TE_U32:
        _validate_scalar_read_one[TE_U32](workload, h)
    elif workload.type_code == TE_U64:
        _validate_scalar_read_one[TE_U64](workload, h)
    elif workload.type_code == TE_I8:
        _validate_scalar_read_one[TE_I8](workload, h)
    elif workload.type_code == TE_I16:
        _validate_scalar_read_one[TE_I16](workload, h)
    elif workload.type_code == TE_I32:
        _validate_scalar_read_one[TE_I32](workload, h)
    elif workload.type_code == TE_I64:
        _validate_scalar_read_one[TE_I64](workload, h)
    elif workload.type_code == TE_F16:
        _validate_scalar_read_one[TE_F16](workload, h)
    elif workload.type_code == TE_F32:
        _validate_scalar_read_one[TE_F32](workload, h)
    elif workload.type_code == TE_F64:
        _validate_scalar_read_one[TE_F64](workload, h)
    else:
        _validate_scalar_read_one[TE_BOOL](workload, h)
    return h^


def _validate_scalar_read_one[code: Int](
    workload: Workload, mut h: Checksum
) raises:
    var buffer = Span(workload.buffer)
    var bits = _scalar_read_bits_at[code](buffer, 0, _endian_of(workload))
    _hash_typed(h, _kind_for_type(code), bits)


def _hash_decoded(mut h: Checksum, decoded: List[StructValue]):
    for index in range(len(decoded)):
        _hash_value(h, decoded[index])


def _validate_format(workload: Workload) raises -> Checksum:
    var h = Checksum()
    var category = workload.category
    var count = Int(workload.count)
    var fmt = workload.format_string
    var values_span = Span(workload.values)
    if category == CAT_CALCSIZE:
        h.mix_bytes(fmt.as_bytes())
        h.mix_u64(UInt64(calcsize(fmt)))
        return h^
    if category == CAT_FORMAT_CONSTRUCT:
        var compiled = StructFormat(fmt)
        var packed = compiled.pack(values_span)
        h.mix_bytes(fmt.as_bytes())
        h.mix_u64(UInt64(compiled.size()))
        h.mix_bytes(Span(packed))
        return h^
    if category == CAT_MODULE_PACK or category == CAT_FORMAT_PACK:
        var compiled = StructFormat(fmt)
        for _ in range(count):
            var encoded: List[UInt8]
            if category == CAT_MODULE_PACK:
                encoded = pack(fmt, values_span)
            else:
                encoded = compiled.pack(values_span)
            h.mix_u64(UInt64(len(encoded)))
            h.mix_bytes(Span(encoded))
        return h^
    if category == CAT_MODULE_UNPACK or category == CAT_FORMAT_UNPACK:
        var compiled = StructFormat(fmt)
        var buffer = Span(workload.buffer)
        for _ in range(count):
            var decoded: List[StructValue]
            if category == CAT_MODULE_UNPACK:
                decoded = unpack(fmt, buffer)
            else:
                decoded = compiled.unpack(buffer)
            _hash_decoded(h, decoded)
        return h^
    if category == CAT_MODULE_PACK_INTO or category == CAT_FORMAT_PACK_INTO:
        var record_size = calcsize(fmt)
        var buffer = _filled_bytes(
            Int(workload.offset) + count * record_size, UInt8(0xAA)
        )
        var span = Span[mut=True](buffer)
        var compiled = StructFormat(fmt)
        for index in range(count):
            var position = Int(workload.offset) + index * record_size
            if category == CAT_MODULE_PACK_INTO:
                pack_into(fmt, span, position, values_span)
            else:
                compiled.pack_into(span, position, values_span)
        var start = Int(workload.offset)
        var end = start + count * record_size
        h.mix_bytes(Span(buffer)[start:end])
        return h^
    if category == CAT_MODULE_UNPACK_FROM or category == CAT_FORMAT_UNPACK_FROM:
        var record_size = calcsize(fmt)
        var buffer = _prefix_repeat(workload.buffer, count, Int(workload.offset))
        var compiled = StructFormat(fmt)
        for index in range(count):
            var position = Int(workload.offset) + index * record_size
            var decoded: List[StructValue]
            if category == CAT_MODULE_UNPACK_FROM:
                decoded = unpack_from(fmt, Span(buffer), position)
            else:
                decoded = compiled.unpack_from(Span(buffer), position)
            _hash_decoded(h, decoded)
        return h^
    # iter_unpack categories
    var buffer = _repeat_bytes(workload.buffer, count)
    var records: List[List[StructValue]]
    if category == CAT_MODULE_ITER_UNPACK:
        records = iter_unpack(fmt, Span(buffer))
    else:
        var compiled = StructFormat(fmt)
        records = compiled.iter_unpack(Span(buffer))
    h.mix_u64(UInt64(len(records)))
    for record in records:
        _hash_decoded(h, record)
    return h^


def _validate_workload(workload: Workload) raises -> Checksum:
    var category = workload.category
    if category == CAT_CALCSIZE or category == CAT_FORMAT_CONSTRUCT:
        return _validate_format(workload)
    if category == CAT_SCALAR_WRITE:
        return _validate_scalar_write(workload)
    if category == CAT_SCALAR_READ:
        return _validate_scalar_read(workload)
    if category == CAT_WRITER:
        return _validate_writer(workload)
    if category == CAT_READER:
        return _validate_reader(workload)
    return _validate_format(workload)


# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------


def _time_scalar_write[code: Int](
    workload: Workload
) raises -> Measurement:
    var reps = Int(workload.reps)
    var width = _type_width(code)
    # Write each repetition to its own slot so the store is not loop-invariant.
    var buffer = _filled_bytes(width * reps, 0)
    var span = Span[mut=True](buffer)
    var endian = _endian_of(workload)
    var value = workload.values[0].copy()
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    for _ in range(WARMUPS):
        var position = 0
        for _ in range(reps):
            _scalar_write_at[code](span, position, value, endian)
            position += width
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        var position = 0
        for _ in range(reps):
            _scalar_write_at[code](span, position, value, endian)
            acc += UInt64(
                Int(buffer[position]) + Int(buffer[position + width - 1])
            )
            position += width
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_scalar_read[code: Int](
    workload: Workload
) raises -> Measurement:
    var reps = Int(workload.reps)
    var width = _type_width(code)
    # Read each repetition from its own slot so the load is not loop-invariant.
    var full = _repeat_bytes(workload.buffer, reps)
    var buffer = Span(full)
    var endian = _endian_of(workload)
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    for _ in range(WARMUPS):
        var position = 0
        for _ in range(reps):
            _ = _scalar_read_bits_at[code](buffer, position, endian)
            position += width
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        var position = 0
        for _ in range(reps):
            var bits = _scalar_read_bits_at[code](buffer, position, endian)
            acc += bits & UInt64(0xFF)
            position += width
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_scalar_write_mixed(workload: Workload) raises -> Measurement:
    var reps = Int(workload.reps)
    var record_size = _record_size(workload.field_types)
    var buffer = _filled_bytes(record_size * reps, 0)
    var span = Span[mut=True](buffer)
    var endian = _endian_of(workload)
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    for _ in range(WARMUPS):
        var position = 0
        for _ in range(reps):
            var offset = position
            for index in range(len(workload.field_types)):
                var code = Int(workload.field_types[index])
                _scalar_write_at_rt(
                    span, offset, code, workload.values[index], endian
                )
                offset += _type_width(code)
            position += record_size
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        var position = 0
        for _ in range(reps):
            var offset = position
            for index in range(len(workload.field_types)):
                var code = Int(workload.field_types[index])
                _scalar_write_at_rt(
                    span, offset, code, workload.values[index], endian
                )
                offset += _type_width(code)
            acc += UInt64(
                Int(buffer[position]) + Int(buffer[position + record_size - 1])
            )
            position += record_size
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_scalar_read_mixed(workload: Workload) raises -> Measurement:
    var reps = Int(workload.reps)
    var record_size = _record_size(workload.field_types)
    var full = _repeat_bytes(workload.buffer, reps)
    var buffer = Span(full)
    var endian = _endian_of(workload)
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    for _ in range(WARMUPS):
        var position = 0
        for _ in range(reps):
            var offset = position
            for index in range(len(workload.field_types)):
                var code = Int(workload.field_types[index])
                _ = _scalar_read_bits_at_rt(buffer, offset, code, endian)
                offset += _type_width(code)
            position += record_size
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        var position = 0
        for _ in range(reps):
            var offset = position
            for index in range(len(workload.field_types)):
                var code = Int(workload.field_types[index])
                var bits = _scalar_read_bits_at_rt(buffer, offset, code, endian)
                acc += bits & UInt64(0xFF)
                offset += _type_width(code)
            position += record_size
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_scalar_write_dispatch(workload: Workload) raises -> Measurement:
    var code = Int(workload.type_code)
    if code == 0:
        return _time_scalar_write_mixed(workload)
    if code == TE_U8:
        return _time_scalar_write[TE_U8](workload)
    if code == TE_U16:
        return _time_scalar_write[TE_U16](workload)
    if code == TE_U32:
        return _time_scalar_write[TE_U32](workload)
    if code == TE_U64:
        return _time_scalar_write[TE_U64](workload)
    if code == TE_I8:
        return _time_scalar_write[TE_I8](workload)
    if code == TE_I16:
        return _time_scalar_write[TE_I16](workload)
    if code == TE_I32:
        return _time_scalar_write[TE_I32](workload)
    if code == TE_I64:
        return _time_scalar_write[TE_I64](workload)
    if code == TE_F16:
        return _time_scalar_write[TE_F16](workload)
    if code == TE_F32:
        return _time_scalar_write[TE_F32](workload)
    if code == TE_F64:
        return _time_scalar_write[TE_F64](workload)
    return _time_scalar_write[TE_BOOL](workload)


def _time_scalar_read_dispatch(workload: Workload) raises -> Measurement:
    var code = Int(workload.type_code)
    if code == 0:
        return _time_scalar_read_mixed(workload)
    if code == TE_U8:
        return _time_scalar_read[TE_U8](workload)
    if code == TE_U16:
        return _time_scalar_read[TE_U16](workload)
    if code == TE_U32:
        return _time_scalar_read[TE_U32](workload)
    if code == TE_U64:
        return _time_scalar_read[TE_U64](workload)
    if code == TE_I8:
        return _time_scalar_read[TE_I8](workload)
    if code == TE_I16:
        return _time_scalar_read[TE_I16](workload)
    if code == TE_I32:
        return _time_scalar_read[TE_I32](workload)
    if code == TE_I64:
        return _time_scalar_read[TE_I64](workload)
    if code == TE_F16:
        return _time_scalar_read[TE_F16](workload)
    if code == TE_F32:
        return _time_scalar_read[TE_F32](workload)
    if code == TE_F64:
        return _time_scalar_read[TE_F64](workload)
    return _time_scalar_read[TE_BOOL](workload)


def _time_writer_scalar[code: Int](workload: Workload) raises -> Measurement:
    var reps = Int(workload.reps)
    var count = Int(workload.count)
    var width = _type_width(code)
    var writer = BinaryWriter(width * count, _endian_of(workload))
    var value = workload.values[0].copy()
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    for _ in range(WARMUPS):
        for _ in range(reps):
            writer.reset()
            for _ in range(count):
                _writer_write_scalar[code](writer, value)
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        for _ in range(reps):
            writer.reset()
            for _ in range(count):
                _writer_write_scalar[code](writer, value)
            acc += UInt64(_observe_bytes(Span(writer.data)))
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_writer_dispatch(workload: Workload) raises -> Measurement:
    var reps = Int(workload.reps)
    var count = Int(workload.count)
    if workload.op == W_SCALAR:
        var code = Int(workload.type_code)
        if code == TE_U8:
            return _time_writer_scalar[TE_U8](workload)
        if code == TE_U16:
            return _time_writer_scalar[TE_U16](workload)
        if code == TE_U32:
            return _time_writer_scalar[TE_U32](workload)
        if code == TE_U64:
            return _time_writer_scalar[TE_U64](workload)
        if code == TE_I8:
            return _time_writer_scalar[TE_I8](workload)
        if code == TE_I16:
            return _time_writer_scalar[TE_I16](workload)
        if code == TE_I32:
            return _time_writer_scalar[TE_I32](workload)
        if code == TE_I64:
            return _time_writer_scalar[TE_I64](workload)
        if code == TE_F16:
            return _time_writer_scalar[TE_F16](workload)
        if code == TE_F32:
            return _time_writer_scalar[TE_F32](workload)
        if code == TE_F64:
            return _time_writer_scalar[TE_F64](workload)
        return _time_writer_scalar[TE_BOOL](workload)
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    if workload.op == W_MIXED:
        var record_size = _record_size(workload.field_types)
        var writer = BinaryWriter(record_size * count, _endian_of(workload))
        for _ in range(WARMUPS):
            for _ in range(reps):
                writer.reset()
                for _ in range(count):
                    for index in range(len(workload.field_types)):
                        _writer_write_rt(
                            writer,
                            Int(workload.field_types[index]),
                            workload.values[index],
                        )
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                writer.reset()
                for _ in range(count):
                    for index in range(len(workload.field_types)):
                        _writer_write_rt(
                            writer,
                            Int(workload.field_types[index]),
                            workload.values[index],
                        )
                acc += UInt64(_observe_bytes(Span(writer.data)))
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    if workload.op == W_BULK:
        var writer = BinaryWriter(len(workload.payload) * count, _endian_of(workload))
        for _ in range(WARMUPS):
            for _ in range(reps):
                writer.reset()
                for _ in range(count):
                    writer.write_bytes(Span(workload.payload))
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                writer.reset()
                for _ in range(count):
                    writer.write_bytes(Span(workload.payload))
                acc += UInt64(_observe_bytes(Span(writer.data)))
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    if workload.op == W_ZEROS:
        var param = Int(workload.param)
        var writer = BinaryWriter(param * count, _endian_of(workload))
        for _ in range(WARMUPS):
            for _ in range(reps):
                writer.reset()
                for _ in range(count):
                    writer.write_zeros(param)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                writer.reset()
                for _ in range(count):
                    writer.write_zeros(param)
                acc += UInt64(_observe_bytes(Span(writer.data)))
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    # Construct default/capacity: build a fresh writer for each call.
    var capacity = _record_size(workload.field_types)
    for _ in range(WARMUPS):
        for _ in range(reps):
            if workload.op == W_CONSTRUCT_DEFAULT:
                var fresh = BinaryWriter(_endian_of(workload))
                for index in range(len(workload.field_types)):
                    _writer_write_rt(
                        fresh,
                        Int(workload.field_types[index]),
                        workload.values[index],
                    )
            else:
                var fresh = BinaryWriter(capacity, _endian_of(workload))
                for index in range(len(workload.field_types)):
                    _writer_write_rt(
                        fresh,
                        Int(workload.field_types[index]),
                        workload.values[index],
                    )
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        for _ in range(reps):
            if workload.op == W_CONSTRUCT_DEFAULT:
                var fresh = BinaryWriter(_endian_of(workload))
                for index in range(len(workload.field_types)):
                    _writer_write_rt(
                        fresh,
                        Int(workload.field_types[index]),
                        workload.values[index],
                    )
                acc += UInt64(_observe_bytes(Span(fresh.data)))
            else:
                var fresh = BinaryWriter(capacity, _endian_of(workload))
                for index in range(len(workload.field_types)):
                    _writer_write_rt(
                        fresh,
                        Int(workload.field_types[index]),
                        workload.values[index],
                    )
                acc += UInt64(_observe_bytes(Span(fresh.data)))
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_reader_scalar[code: Int](
    workload: Workload
) raises -> Measurement:
    var reps = Int(workload.reps)
    var count = Int(workload.count)
    var full = _repeat_bytes(workload.buffer, count)
    var reader = BinaryReader(full.copy(), _endian_of(workload))
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    for _ in range(WARMUPS):
        for _ in range(reps):
            reader.reset()
            for _ in range(count):
                _ = _reader_read_bits_scalar[code](reader)
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        for _ in range(reps):
            reader.reset()
            for _ in range(count):
                var bits = _reader_read_bits_scalar[code](reader)
                acc += bits & UInt64(0xFF)
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_reader_dispatch(workload: Workload) raises -> Measurement:
    var reps = Int(workload.reps)
    var count = Int(workload.count)
    if workload.op == R_SCALAR:
        var code = Int(workload.type_code)
        if code == TE_U8:
            return _time_reader_scalar[TE_U8](workload)
        if code == TE_U16:
            return _time_reader_scalar[TE_U16](workload)
        if code == TE_U32:
            return _time_reader_scalar[TE_U32](workload)
        if code == TE_U64:
            return _time_reader_scalar[TE_U64](workload)
        if code == TE_I8:
            return _time_reader_scalar[TE_I8](workload)
        if code == TE_I16:
            return _time_reader_scalar[TE_I16](workload)
        if code == TE_I32:
            return _time_reader_scalar[TE_I32](workload)
        if code == TE_I64:
            return _time_reader_scalar[TE_I64](workload)
        if code == TE_F16:
            return _time_reader_scalar[TE_F16](workload)
        if code == TE_F32:
            return _time_reader_scalar[TE_F32](workload)
        if code == TE_F64:
            return _time_reader_scalar[TE_F64](workload)
        return _time_reader_scalar[TE_BOOL](workload)
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    if workload.op == R_MIXED:
        var full = _repeat_bytes(workload.buffer, count)
        var reader = BinaryReader(full.copy(), _endian_of(workload))
        for _ in range(WARMUPS):
            for _ in range(reps):
                reader.reset()
                for _ in range(count):
                    for index in range(len(workload.field_types)):
                        _ = _reader_read_bits_rt(
                            reader, Int(workload.field_types[index])
                        )
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                reader.reset()
                for _ in range(count):
                    for index in range(len(workload.field_types)):
                        var bits = _reader_read_bits_rt(
                            reader, Int(workload.field_types[index])
                        )
                        acc += bits & UInt64(0xFF)
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    var reader = BinaryReader(workload.buffer.copy(), _endian_of(workload))
    var length = len(workload.buffer)
    var mid = length // 2
    if workload.op == R_CURSOR:
        for _ in range(WARMUPS):
            for _ in range(reps):
                for _ in range(count):
                    reader.seek(mid)
                    _ = reader.remaining()
                    reader.seek(length)
                    _ = reader.is_at_end()
                    reader.reset()
                    _ = reader.remaining()
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                for _ in range(count):
                    reader.seek(mid)
                    acc += UInt64(reader.remaining())
                    reader.seek(length)
                    if reader.is_at_end():
                        acc += 1
                    reader.reset()
                    acc += UInt64(reader.remaining())
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    for _ in range(WARMUPS):
        var position = 0
        for _ in range(reps):
            for _ in range(count):
                reader.seek(position)
                _ = reader.remaining()
                _ = reader.is_at_end()
                position += 1
                if position > length:
                    position = 0
    for _ in range(SAMPLES):
        reader.reset()
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        var position = 0
        for _ in range(reps):
            for _ in range(count):
                reader.seek(position)
                acc += UInt64(reader.remaining())
                if reader.is_at_end():
                    acc += 1
                position += 1
                if position > length:
                    position = 0
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_format(workload: Workload) raises -> Measurement:
    var category = workload.category
    var reps = Int(workload.reps)
    var count = Int(workload.count)
    var fmt = workload.format_string
    var values_span = Span(workload.values)
    var samples = List[Int](capacity=SAMPLES)
    var guard: UInt64 = 0
    if category == CAT_CALCSIZE:
        for _ in range(WARMUPS):
            for _ in range(reps):
                _ = calcsize(fmt)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                acc += UInt64(calcsize(fmt) & 0xFFFF)
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    if category == CAT_FORMAT_CONSTRUCT:
        for _ in range(WARMUPS):
            for _ in range(reps):
                _ = StructFormat(fmt)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                var compiled = StructFormat(fmt)
                acc += UInt64(compiled.size() & 0xFFFF)
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    var compiled = StructFormat(fmt)
    if category == CAT_MODULE_PACK or category == CAT_FORMAT_PACK:
        for _ in range(WARMUPS):
            for _ in range(reps):
                for _ in range(count):
                    if category == CAT_MODULE_PACK:
                        _ = pack(fmt, values_span)
                    else:
                        _ = compiled.pack(values_span)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                for _ in range(count):
                    var out: List[UInt8]
                    if category == CAT_MODULE_PACK:
                        out = pack(fmt, values_span)
                    else:
                        out = compiled.pack(values_span)
                    acc += UInt64(_observe_bytes(Span(out)))
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    if category == CAT_MODULE_UNPACK or category == CAT_FORMAT_UNPACK:
        var buffer = Span(workload.buffer)
        for _ in range(WARMUPS):
            for _ in range(reps):
                for _ in range(count):
                    if category == CAT_MODULE_UNPACK:
                        _ = unpack(fmt, buffer)
                    else:
                        _ = compiled.unpack(buffer)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                for _ in range(count):
                    var decoded: List[StructValue]
                    if category == CAT_MODULE_UNPACK:
                        decoded = unpack(fmt, buffer)
                    else:
                        decoded = compiled.unpack(buffer)
                    acc += UInt64(len(decoded))
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    if category == CAT_MODULE_PACK_INTO or category == CAT_FORMAT_PACK_INTO:
        var record_size = calcsize(fmt)
        var buffer = _filled_bytes(
            Int(workload.offset) + count * record_size, UInt8(0xAA)
        )
        var span = Span[mut=True](buffer)
        for _ in range(WARMUPS):
            for _ in range(reps):
                for index in range(count):
                    var position = Int(workload.offset) + index * record_size
                    if category == CAT_MODULE_PACK_INTO:
                        pack_into(fmt, span, position, values_span)
                    else:
                        compiled.pack_into(span, position, values_span)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                for index in range(count):
                    var position = Int(workload.offset) + index * record_size
                    if category == CAT_MODULE_PACK_INTO:
                        pack_into(fmt, span, position, values_span)
                    else:
                        compiled.pack_into(span, position, values_span)
                var last = Int(workload.offset) + count * record_size - 1
                acc += UInt64(Int(buffer[workload.offset]) + Int(buffer[last]))
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    if category == CAT_MODULE_UNPACK_FROM or category == CAT_FORMAT_UNPACK_FROM:
        var record_size = calcsize(fmt)
        var buffer = _prefix_repeat(workload.buffer, count, Int(workload.offset))
        for _ in range(WARMUPS):
            for _ in range(reps):
                for index in range(count):
                    var position = Int(workload.offset) + index * record_size
                    if category == CAT_MODULE_UNPACK_FROM:
                        _ = unpack_from(fmt, Span(buffer), position)
                    else:
                        _ = compiled.unpack_from(Span(buffer), position)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc: UInt64 = 0
            for _ in range(reps):
                for index in range(count):
                    var position = Int(workload.offset) + index * record_size
                    var decoded: List[StructValue]
                    if category == CAT_MODULE_UNPACK_FROM:
                        decoded = unpack_from(fmt, Span(buffer), position)
                    else:
                        decoded = compiled.unpack_from(Span(buffer), position)
                    acc += UInt64(len(decoded))
            samples.append(perf_counter_ns() - start)
            guard += acc
        return Measurement(samples=samples^, guard=guard)
    # iter_unpack categories.
    var buffer = _repeat_bytes(workload.buffer, count)
    for _ in range(WARMUPS):
        for _ in range(reps):
            if category == CAT_MODULE_ITER_UNPACK:
                _ = iter_unpack(fmt, Span(buffer))
            else:
                _ = compiled.iter_unpack(Span(buffer))
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc: UInt64 = 0
        for _ in range(reps):
            var records: List[List[StructValue]]
            if category == CAT_MODULE_ITER_UNPACK:
                records = iter_unpack(fmt, Span(buffer))
            else:
                records = compiled.iter_unpack(Span(buffer))
            acc += UInt64(len(records))
        samples.append(perf_counter_ns() - start)
        guard += acc
    return Measurement(samples=samples^, guard=guard)


def _time_workload(workload: Workload) raises -> Measurement:
    var category = workload.category
    if category == CAT_SCALAR_WRITE:
        return _time_scalar_write_dispatch(workload)
    if category == CAT_SCALAR_READ:
        return _time_scalar_read_dispatch(workload)
    if category == CAT_WRITER:
        return _time_writer_dispatch(workload)
    if category == CAT_READER:
        return _time_reader_dispatch(workload)
    return _time_format(workload)


def _emit_validate(workload: Workload, checksum: Checksum):
    print(
        "VALIDATE "
        + workload.id
        + " "
        + String(checksum.h1)
        + " "
        + String(checksum.h2)
    )


def _emit_timing(workload: Workload, measurement: Measurement):
    var line = (
        "WORKLOAD "
        + workload.id
        + " "
        + String(measurement.guard)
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
        raise Error("usage: benchmark_struct [--validate] < dataset.bin")
    var data = _read_all_stdin()
    var view = Span(data)
    if len(view) < 8:
        raise Error("dataset: missing magic")
    if (
        view[0] != 80
        or view[1] != 77
        or view[2] != 83
        or view[3] != 66
        or view[4] != 69
        or view[5] != 78
        or view[6] != 48
        or view[7] != 49
    ):
        raise Error("dataset: bad magic")
    print("IMPL mojo")
    print("VERSION 1.2.0")
    var offset = 8
    while offset < len(view):
        var length = Int(_read_u32(view, offset))
        if offset > len(view) or length > len(view) - offset:
            raise Error("dataset: truncated frame")
        var body = view[offset : offset + length]
        offset += length
        var workload = _parse_workload(body)
        if validate_only:
            var checksum = _validate_workload(workload)
            _emit_validate(workload, checksum)
        else:
            var measurement = _time_workload(workload)
            _emit_timing(workload, measurement)
    print("END")
