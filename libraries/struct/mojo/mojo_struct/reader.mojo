"""Owned cursor reader and stateless borrowed-buffer read helpers."""

from std.collections import List
from std.memory import bitcast
from std.sys.info import Endian

from mojo_struct.codec import (
    check_buffer_range,
    read_uint_bits_at,
)


def read_u8_at(buffer: Span[UInt8, _], offset: Int) raises -> UInt8:
    check_buffer_range(len(buffer), offset, 1, "read_u8_at")
    return buffer[offset]


def read_u16_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> UInt16:
    var bits = read_uint_bits_at(
        buffer, offset, 2, endian, "read_u16_at"
    )
    return UInt16(bits)


def read_u32_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> UInt32:
    var bits = read_uint_bits_at(
        buffer, offset, 4, endian, "read_u32_at"
    )
    return UInt32(bits)


def read_u64_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> UInt64:
    return read_uint_bits_at(buffer, offset, 8, endian, "read_u64_at")


def read_i8_at(buffer: Span[UInt8, _], offset: Int) raises -> Int8:
    return Int8(from_bits=read_u8_at(buffer, offset))


def read_i16_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> Int16:
    return Int16(from_bits=UInt16(read_u16_at(buffer, offset, endian)))


def read_i32_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> Int32:
    return Int32(from_bits=UInt32(read_u32_at(buffer, offset, endian)))


def read_i64_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> Int64:
    return Int64(from_bits=read_u64_at(buffer, offset, endian))


def read_f16_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> Float16:
    return Float16(from_bits=read_u16_at(buffer, offset, endian))


def read_f32_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> Float32:
    return Float32(from_bits=read_u32_at(buffer, offset, endian))


def read_f64_at(
    buffer: Span[UInt8, _], offset: Int, endian: Endian
) raises -> Float64:
    return bitcast[DType.float64, 1](read_u64_at(buffer, offset, endian))


def read_bool_at(buffer: Span[UInt8, _], offset: Int) raises -> Bool:
    return read_u8_at(buffer, offset) != 0


def read_bytes_at(
    buffer: Span[UInt8, _], offset: Int, count: Int
) raises -> List[UInt8]:
    if count < 0:
        raise Error(
            "buffer: read_bytes_at requires a non-negative count, got "
            + String(count)
        )
    check_buffer_range(len(buffer), offset, count, "read_bytes_at")
    var out = List[UInt8](capacity=count)
    for index in range(count):
        out.append(buffer[offset + index])
    return out^


struct BinaryReader(Movable):
    """Cursor reader owning one moved-in ``List[UInt8]``."""

    var data: List[UInt8]
    var position: Int
    var endian: Endian

    def __init__(
        out self, var data: List[UInt8], endian: Endian = Endian.little
    ):
        self.data = data^
        self.position = 0
        self.endian = endian

    def remaining(self) -> Int:
        return len(self.data) - self.position

    def is_at_end(self) -> Bool:
        return self.position == len(self.data)

    def seek(mut self, position: Int) raises:
        if position < 0 or position > len(self.data):
            raise Error(
                "offset: seek position "
                + String(position)
                + " is outside 0.."
                + String(len(self.data))
            )
        self.position = position

    def reset(mut self):
        self.position = 0

    def read_u8(mut self) raises -> UInt8:
        var value = read_u8_at(Span(self.data), self.position)
        self.position += 1
        return value

    def read_u16(mut self) raises -> UInt16:
        var value = read_u16_at(Span(self.data), self.position, self.endian)
        self.position += 2
        return value

    def read_u32(mut self) raises -> UInt32:
        var value = read_u32_at(Span(self.data), self.position, self.endian)
        self.position += 4
        return value

    def read_u64(mut self) raises -> UInt64:
        var value = read_u64_at(Span(self.data), self.position, self.endian)
        self.position += 8
        return value

    def read_i8(mut self) raises -> Int8:
        var value = read_i8_at(Span(self.data), self.position)
        self.position += 1
        return value

    def read_i16(mut self) raises -> Int16:
        var value = read_i16_at(Span(self.data), self.position, self.endian)
        self.position += 2
        return value

    def read_i32(mut self) raises -> Int32:
        var value = read_i32_at(Span(self.data), self.position, self.endian)
        self.position += 4
        return value

    def read_i64(mut self) raises -> Int64:
        var value = read_i64_at(Span(self.data), self.position, self.endian)
        self.position += 8
        return value

    def read_f16(mut self) raises -> Float16:
        var value = read_f16_at(Span(self.data), self.position, self.endian)
        self.position += 2
        return value

    def read_f32(mut self) raises -> Float32:
        var value = read_f32_at(Span(self.data), self.position, self.endian)
        self.position += 4
        return value

    def read_f64(mut self) raises -> Float64:
        var value = read_f64_at(Span(self.data), self.position, self.endian)
        self.position += 8
        return value

    def read_bool(mut self) raises -> Bool:
        var value = read_bool_at(Span(self.data), self.position)
        self.position += 1
        return value

    def read_bytes(mut self, count: Int) raises -> List[UInt8]:
        var value = read_bytes_at(Span(self.data), self.position, count)
        self.position += count
        return value^
