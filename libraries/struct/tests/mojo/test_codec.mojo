"""Native scalar codec tests: widths, endian, floats, bounds, overflow."""

from std.collections import List
from std.sys.info import Endian
from std.testing import TestSuite, assert_equal, assert_raises, assert_true

from mojo_struct import (
    read_bool_at,
    read_bytes_at,
    read_f16_at,
    read_f32_at,
    read_f64_at,
    read_i8_at,
    read_i16_at,
    read_i32_at,
    read_i64_at,
    read_u8_at,
    read_u16_at,
    read_u32_at,
    read_u64_at,
    write_bool_at,
    write_bytes_at,
    write_f16_at,
    write_f32_at,
    write_f64_at,
    write_i8_at,
    write_i16_at,
    write_i32_at,
    write_i64_at,
    write_u8_at,
    write_u16_at,
    write_u32_at,
    write_u64_at,
)
from mojo_struct.codec import (
    float64_to_f16_bits,
    float64_to_f32_bits,
)

from test_support import assert_hex, bytes_from_hex


def _zeroed(size: Int) -> List[UInt8]:
    var buffer = List[UInt8](capacity=size)
    buffer.resize(size, 0)
    return buffer^


def test_integer_at_endian_and_values() raises:
    var buffer = _zeroed(64)
    var span = Span[mut=True](buffer)
    write_u8_at(span, 0, 0xAB)
    write_i8_at(span, 1, -1)
    write_u16_at(span, 2, 0x1234, Endian.little)
    write_u16_at(span, 4, 0x1234, Endian.big)
    write_i16_at(span, 6, -2, Endian.little)
    write_i16_at(span, 8, -2, Endian.big)
    write_u32_at(span, 10, 0x11223344, Endian.little)
    write_u32_at(span, 14, 0x11223344, Endian.big)
    write_i32_at(span, 18, -1, Endian.big)
    write_u64_at(span, 22, 0x0123456789ABCDEF, Endian.little)
    write_u64_at(span, 30, 0x0123456789ABCDEF, Endian.big)
    write_i64_at(span, 38, Int64.MIN, Endian.big)

    var view = Span(buffer)
    assert_equal(read_u8_at(view, 0), 0xAB)
    assert_equal(read_i8_at(view, 1), -1)
    assert_equal(read_u16_at(view, 2, Endian.little), 0x1234)
    assert_equal(read_u16_at(view, 4, Endian.big), 0x1234)
    assert_equal(read_i16_at(view, 6, Endian.little), -2)
    assert_equal(read_i16_at(view, 8, Endian.big), -2)
    assert_equal(read_u32_at(view, 10, Endian.little), 0x11223344)
    assert_equal(read_u32_at(view, 14, Endian.big), 0x11223344)
    assert_equal(read_i32_at(view, 18, Endian.big), -1)
    assert_equal(read_u64_at(view, 22, Endian.little), 0x0123456789ABCDEF)
    assert_equal(read_u64_at(view, 30, Endian.big), 0x0123456789ABCDEF)
    assert_equal(read_i64_at(view, 38, Endian.big), Int64.MIN)

    var expected = _zeroed(46)
    var espan = Span[mut=True](expected)
    write_u8_at(espan, 0, 0xAB)
    write_i8_at(espan, 1, -1)
    write_u16_at(espan, 2, 0x1234, Endian.little)
    write_u16_at(espan, 4, 0x1234, Endian.big)
    write_i16_at(espan, 6, -2, Endian.little)
    write_i16_at(espan, 8, -2, Endian.big)
    write_u32_at(espan, 10, 0x11223344, Endian.little)
    write_u32_at(espan, 14, 0x11223344, Endian.big)
    write_i32_at(espan, 18, -1, Endian.big)
    write_u64_at(espan, 22, 0x0123456789ABCDEF, Endian.little)
    write_u64_at(espan, 30, 0x0123456789ABCDEF, Endian.big)
    write_i64_at(espan, 38, Int64.MIN, Endian.big)
    assert_hex(
        view[0:46],
        "abff34121234fefffffe4433221111223344ffffffffefcdab8967452301"
        "0123456789abcdef8000000000000000",
    )


def test_float_at_endian_and_bits() raises:
    var buffer = _zeroed(32)
    var span = Span[mut=True](buffer)
    write_f16_at(span, 0, Float16(1.5), Endian.little)
    write_f16_at(span, 2, Float16(1.5), Endian.big)
    write_f32_at(span, 4, Float32(1.5), Endian.little)
    write_f32_at(span, 8, Float32(1.5), Endian.big)
    write_f64_at(span, 12, Float64(1.5), Endian.little)
    write_f64_at(span, 20, Float64(-0.0), Endian.big)

    var view = Span(buffer)
    assert_equal(UInt16(read_f16_at(view, 0, Endian.little).to_bits()), 0x3E00)
    assert_equal(UInt16(read_f16_at(view, 2, Endian.big).to_bits()), 0x3E00)
    assert_equal(UInt32(read_f32_at(view, 4, Endian.little).to_bits()), 0x3FC00000)
    assert_equal(UInt32(read_f32_at(view, 8, Endian.big).to_bits()), 0x3FC00000)
    assert_equal(read_f64_at(view, 12, Endian.little), 1.5)
    assert_equal(
        UInt64(read_f64_at(view, 20, Endian.big).to_bits()),
        UInt64(0x8000000000000000),
    )
    assert_hex(view[0:20], "003e3e000000c03f3fc00000000000000000f83f")
    assert_hex(view[20:28], "8000000000000000")


def test_bool_bytes_and_zeros() raises:
    var buffer = _zeroed(12)
    var span = Span[mut=True](buffer)
    write_bool_at(span, 0, True)
    write_bool_at(span, 1, False)
    var source = bytes_from_hex("deadbeef")
    write_bytes_at(span, 2, Span(source))
    write_u8_at(span, 6, 0xFF)
    # zero the tail that write_bytes_at previously covered
    var slash = _zeroed(4)
    write_bytes_at(span, 2, Span(slash))

    var view = Span(buffer)
    assert_equal(read_bool_at(view, 0), True)
    assert_equal(read_bool_at(view, 1), False)
    assert_hex(view[2:6], "00000000")

    var source2 = bytes_from_hex("01020304")
    write_bytes_at(span, 4, Span(source2))
    assert_hex(view[4:8], "01020304")
    var copied = read_bytes_at(view, 4, 4)
    assert_hex(Span(copied), "01020304")
    copied[0] = 0xAA
    assert_equal(buffer[4], 1)
    assert_equal(len(read_bytes_at(view, 4, 0)), 0)


def test_bounds_and_offset_errors() raises:
    var small = _zeroed(2)
    var ms = Span[mut=True](small)
    with assert_raises(contains="offset:"):
        write_u16_at(ms, -1, 1, Endian.little)
    with assert_raises(contains="offset:"):
        _ = read_u16_at(Span(small), -1, Endian.little)
    with assert_raises(contains="buffer:"):
        write_u32_at(ms, 0, 1, Endian.little)
    with assert_raises(contains="buffer:"):
        _ = read_u32_at(Span(small), 0, Endian.little)
    with assert_raises(contains="buffer:"):
        _ = read_bytes_at(Span(small), 0, -1)
    var separate_source = bytes_from_hex("00")
    with assert_raises(contains="offset:"):
        write_bytes_at(ms, -1, Span(separate_source))

    var empty = List[UInt8]()
    with assert_raises(contains="buffer:"):
        _ = read_u8_at(Span(empty), 0)
    assert_equal(len(read_bytes_at(Span(empty), 0, 0)), 0)


def test_float_conversion_boundaries_and_specials() raises:
    assert_equal(float64_to_f16_bits(0.0), 0x0000)
    assert_equal(float64_to_f16_bits(-0.0), 0x8000)
    assert_equal(float64_to_f16_bits(1.0), 0x3C00)
    assert_equal(float64_to_f16_bits(0.1), 0x2E66)
    assert_equal(float64_to_f16_bits(Float64(1.0) / Float64(3.0)), 0x3555)
    assert_equal(float64_to_f16_bits(5.960464477539063e-08), 0x0001)
    assert_equal(float64_to_f16_bits(2.9802322387695312e-08), 0x0000)
    assert_equal(float64_to_f16_bits(65504.0), 0x7BFF)
    assert_equal(float64_to_f16_bits(65519.0), 0x7BFF)
    assert_equal(float64_to_f16_bits(65519.99609375), 0x7BFF)
    with assert_raises(contains="e format"):
        _ = float64_to_f16_bits(65520.0)
    with assert_raises(contains="e format"):
        _ = float64_to_f16_bits(-65520.0)
    with assert_raises(contains="e format"):
        _ = float64_to_f16_bits(1e39)

    assert_equal(float64_to_f32_bits(0.0), 0x00000000)
    assert_equal(float64_to_f32_bits(-0.0), 0x80000000)
    assert_equal(float64_to_f32_bits(1.0), 0x3F800000)
    assert_equal(float64_to_f32_bits(0.1), 0x3DCCCCCD)
    assert_equal(float64_to_f32_bits(Float64(1.0) / Float64(3.0)), 0x3EAAAAAB)
    assert_equal(float64_to_f32_bits(3.4028235e38), 0x7F7FFFFF)
    with assert_raises(contains="f format"):
        _ = float64_to_f32_bits(3.4028235677973366e38)
    with assert_raises(contains="f format"):
        _ = float64_to_f32_bits(-3.4028236e38)

    var pos_inf = Float64(1.0) / Float64(0.0)
    var neg_inf = Float64(-1.0) / Float64(0.0)
    var nan_value = Float64(0.0) / Float64(0.0)
    assert_equal(float64_to_f16_bits(pos_inf), 0x7C00)
    assert_equal(float64_to_f16_bits(neg_inf), 0xFC00)
    assert_equal(float64_to_f16_bits(nan_value), 0x7E00)
    assert_equal(float64_to_f32_bits(pos_inf), 0x7F800000)
    assert_equal(float64_to_f32_bits(neg_inf), 0xFF800000)
    assert_equal(float64_to_f32_bits(nan_value), 0x7FC00000)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
