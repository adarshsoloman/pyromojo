"""Native BinaryWriter and BinaryReader tests."""

from std.collections import List
from std.sys.info import Endian
from std.testing import TestSuite, assert_equal, assert_raises, assert_true

from mojo_struct import BinaryReader, BinaryWriter

from test_support import assert_hex, bytes_from_hex


def test_writer_all_types_big_endian() raises:
    var writer = BinaryWriter(Endian.big)
    writer.write_u8(0x12)
    writer.write_i8(-1)
    writer.write_u16(0x1234)
    writer.write_i16(-2)
    writer.write_u32(0x11223344)
    writer.write_i32(-1)
    writer.write_u64(0x0123456789ABCDEF)
    writer.write_i64(Int64.MIN)
    writer.write_f16(Float16(1.5))
    writer.write_f32(Float32(1.5))
    writer.write_f64(Float64(1.5))
    writer.write_bool(True)
    writer.write_bool(False)
    var payload = bytes_from_hex("cafe")
    writer.write_bytes(Span(payload))
    writer.write_zeros(3)
    assert_equal(len(writer.data), 51)
    assert_hex(
        Span(writer.data),
        "12ff1234fffe11223344ffffffff0123456789abcdef8000000000000000"
        "3e003fc000003ff80000000000000100cafe000000",
    )


def test_writer_little_endian_and_capacity_constructor() raises:
    var writer = BinaryWriter(8, Endian.little)
    writer.write_u16(0x1234)
    writer.write_u32(0x11223344)
    assert_hex(Span(writer.data), "341244332211")
    writer.reset()
    assert_equal(len(writer.data), 0)
    writer.endian = Endian.big
    writer.write_u16(0x1234)
    assert_hex(Span(writer.data), "1234")
    writer.write_zeros(0)
    writer.write_zeros(2)
    assert_hex(Span(writer.data), "12340000")

    with assert_raises(contains="value:"):
        _ = BinaryWriter(-1)
    with assert_raises(contains="value:"):
        writer.write_zeros(-1)


def test_reader_cursor_and_all_types() raises:
    var writer = BinaryWriter(Endian.big)
    writer.write_u8(0x12)
    writer.write_i8(-1)
    writer.write_u16(0x1234)
    writer.write_i16(-2)
    writer.write_u32(0x11223344)
    writer.write_i32(-1)
    writer.write_u64(0x0123456789ABCDEF)
    writer.write_i64(Int64.MIN)
    writer.write_f16(Float16(1.5))
    writer.write_f32(Float32(1.5))
    writer.write_f64(Float64(1.5))
    writer.write_bool(True)
    writer.write_bool(False)
    var payload = bytes_from_hex("cafe")
    writer.write_bytes(Span(payload))

    var reader = BinaryReader(writer.data.copy(), Endian.big)
    assert_equal(reader.remaining(), 48)
    assert_equal(reader.read_u8(), 0x12)
    assert_equal(reader.read_i8(), -1)
    assert_equal(reader.read_u16(), 0x1234)
    assert_equal(reader.read_i16(), -2)
    assert_equal(reader.read_u32(), 0x11223344)
    assert_equal(reader.read_i32(), -1)
    assert_equal(reader.read_u64(), 0x0123456789ABCDEF)
    assert_equal(reader.read_i64(), Int64.MIN)
    assert_equal(UInt16(reader.read_f16().to_bits()), 0x3E00)
    assert_equal(UInt32(reader.read_f32().to_bits()), 0x3FC00000)
    assert_equal(reader.read_f64(), 1.5)
    assert_equal(reader.read_bool(), True)
    assert_equal(reader.read_bool(), False)
    var tail = reader.read_bytes(2)
    assert_hex(Span(tail), "cafe")
    assert_equal(reader.remaining(), 0)
    assert_true(reader.is_at_end())

    reader.reset()
    assert_equal(reader.position, 0)
    assert_equal(reader.remaining(), 48)
    reader.seek(1)
    assert_equal(reader.read_i8(), -1)
    reader.seek(48)
    assert_true(reader.is_at_end())
    with assert_raises(contains="offset:"):
        reader.seek(-1)
    with assert_raises(contains="offset:"):
        reader.seek(49)


def test_reader_failures_do_not_advance_cursor() raises:
    var payload = bytes_from_hex("0102")
    var reader = BinaryReader(payload.copy(), Endian.little)
    assert_equal(reader.read_u8(), 1)
    assert_equal(reader.position, 1)
    with assert_raises(contains="buffer:"):
        _ = reader.read_u16()
    assert_equal(reader.position, 1)
    assert_equal(reader.remaining(), 1)
    with assert_raises(contains="buffer:"):
        _ = reader.read_bytes(-1)
    assert_equal(reader.position, 1)
    with assert_raises(contains="buffer:"):
        _ = reader.read_f64()
    assert_equal(reader.position, 1)
    var last = reader.read_bytes(1)
    assert_hex(Span(last), "02")
    assert_equal(reader.position, 2)


def test_reader_default_endian_and_ownership() raises:
    var raw = bytes_from_hex("3412")
    var reader = BinaryReader(raw^)
    assert_equal(reader.read_u16(), 0x1234)
    var source = bytes_from_hex("01020304")
    var other = BinaryReader(source.copy())
    var read = other.read_bytes(4)
    read[0] = 0xAA
    assert_equal(other.data[0], 1)
    assert_equal(len(source), 4)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
