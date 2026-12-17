"""Owned binary writer and stateless mutable-buffer write helpers."""

from std.collections import List
from std.sys.info import Endian

from mojo_struct.codec import (
    INT_MAX,
    append_uint_bits,
    check_buffer_range,
    write_uint_bits_at,
)


def write_u8_at(
    mut buffer: Span[mut=True, UInt8, _], offset: Int, value: UInt8
) raises:
    write_uint_bits_at(
        buffer, offset, UInt64(value), 1, Endian.little, "write_u8_at"
    )


def write_u16_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: UInt16,
    endian: Endian,
) raises:
    write_uint_bits_at(
        buffer, offset, UInt64(value), 2, endian, "write_u16_at"
    )


def write_u32_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: UInt32,
    endian: Endian,
) raises:
    write_uint_bits_at(
        buffer, offset, UInt64(value), 4, endian, "write_u32_at"
    )


def write_u64_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: UInt64,
    endian: Endian,
) raises:
    write_uint_bits_at(buffer, offset, value, 8, endian, "write_u64_at")


def write_i8_at(
    mut buffer: Span[mut=True, UInt8, _], offset: Int, value: Int8
) raises:
    write_uint_bits_at(
        buffer,
        offset,
        UInt64(value.to_bits()) & UInt64(0xFF),
        1,
        Endian.little,
        "write_i8_at",
    )


def write_i16_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: Int16,
    endian: Endian,
) raises:
    write_uint_bits_at(
        buffer,
        offset,
        UInt64(value.to_bits()) & UInt64(0xFFFF),
        2,
        endian,
        "write_i16_at",
    )


def write_i32_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: Int32,
    endian: Endian,
) raises:
    write_uint_bits_at(
        buffer,
        offset,
        UInt64(value.to_bits()) & UInt64(0xFFFFFFFF),
        4,
        endian,
        "write_i32_at",
    )


def write_i64_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: Int64,
    endian: Endian,
) raises:
    write_uint_bits_at(
        buffer, offset, UInt64(value.to_bits()), 8, endian, "write_i64_at"
    )


def write_f16_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: Float16,
    endian: Endian,
) raises:
    write_uint_bits_at(
        buffer, offset, UInt64(value.to_bits()), 2, endian, "write_f16_at"
    )


def write_f32_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: Float32,
    endian: Endian,
) raises:
    write_uint_bits_at(
        buffer, offset, UInt64(value.to_bits()), 4, endian, "write_f32_at"
    )


def write_f64_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    value: Float64,
    endian: Endian,
) raises:
    write_uint_bits_at(
        buffer, offset, UInt64(value.to_bits()), 8, endian, "write_f64_at"
    )


def write_bool_at(
    mut buffer: Span[mut=True, UInt8, _], offset: Int, value: Bool
) raises:
    var encoded: UInt64 = 1 if value else 0
    write_uint_bits_at(
        buffer, offset, encoded, 1, Endian.little, "write_bool_at"
    )


def write_bytes_at(
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    bytes: Span[UInt8, _],
) raises:
    var count = len(bytes)
    check_buffer_range(len(buffer), offset, count, "write_bytes_at")
    for index in range(count):
        buffer[offset + index] = bytes[index]


def write_zeros_at(
    mut buffer: Span[mut=True, UInt8, _], offset: Int, count: Int
) raises:
    check_buffer_range(len(buffer), offset, count, "write_zeros_at")
    for index in range(count):
        buffer[offset + index] = 0


struct BinaryWriter(Movable):
    """Append-oriented writer owning one ``List[UInt8]``."""

    var data: List[UInt8]
    var endian: Endian

    def __init__(out self, endian: Endian = Endian.little):
        self.data = List[UInt8]()
        self.endian = endian

    def __init__(
        out self, capacity: Int, endian: Endian = Endian.little
    ) raises:
        if capacity < 0:
            raise Error(
                "value: capacity must be non-negative, got "
                + String(capacity)
            )
        self.data = List[UInt8](capacity=capacity)
        self.endian = endian

    def write_u8(mut self, value: UInt8):
        append_uint_bits(self.data, UInt64(value), 1, self.endian)

    def write_u16(mut self, value: UInt16):
        append_uint_bits(self.data, UInt64(value), 2, self.endian)

    def write_u32(mut self, value: UInt32):
        append_uint_bits(self.data, UInt64(value), 4, self.endian)

    def write_u64(mut self, value: UInt64):
        append_uint_bits(self.data, value, 8, self.endian)

    def write_i8(mut self, value: Int8):
        append_uint_bits(
            self.data, UInt64(value.to_bits()) & UInt64(0xFF), 1, self.endian
        )

    def write_i16(mut self, value: Int16):
        append_uint_bits(
            self.data,
            UInt64(value.to_bits()) & UInt64(0xFFFF),
            2,
            self.endian,
        )

    def write_i32(mut self, value: Int32):
        append_uint_bits(
            self.data,
            UInt64(value.to_bits()) & UInt64(0xFFFFFFFF),
            4,
            self.endian,
        )

    def write_i64(mut self, value: Int64):
        append_uint_bits(
            self.data, UInt64(value.to_bits()), 8, self.endian
        )

    def write_f16(mut self, value: Float16):
        append_uint_bits(
            self.data, UInt64(value.to_bits()), 2, self.endian
        )

    def write_f32(mut self, value: Float32):
        append_uint_bits(
            self.data, UInt64(value.to_bits()), 4, self.endian
        )

    def write_f64(mut self, value: Float64):
        append_uint_bits(
            self.data, UInt64(value.to_bits()), 8, self.endian
        )

    def write_bool(mut self, value: Bool):
        if value:
            self.data.append(1)
        else:
            self.data.append(0)

    def write_bytes(mut self, bytes: Span[UInt8, _]):
        for byte in bytes:
            self.data.append(byte)

    def write_zeros(mut self, count: Int) raises:
        if count < 0:
            raise Error(
                "value: zero-padding count must be non-negative, got "
                + String(count)
            )
        if count > INT_MAX - len(self.data):
            raise Error("size: write would overflow list length")
        var start = len(self.data)
        self.data.resize(start + count, 0)

    def reset(mut self):
        self.data.clear()
