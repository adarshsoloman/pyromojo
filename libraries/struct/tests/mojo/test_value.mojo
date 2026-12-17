"""Native StructValue ownership, tags, and accessor tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises, assert_true

from mojo_struct import (
    SV_BOOL,
    SV_BYTES,
    SV_FLOAT,
    SV_INT,
    SV_UINT,
    StructValue,
)

from test_support import assert_hex, bytes_from_hex


def test_defaults_and_constructors() raises:
    var empty = StructValue()
    assert_equal(empty.kind, SV_INT)
    assert_equal(empty.as_int(), 0)
    with assert_raises(contains="value:"):
        _ = empty.as_uint()
    with assert_raises(contains="value:"):
        _ = empty.as_float()
    with assert_raises(contains="value:"):
        _ = empty.as_bool()
    with assert_raises(contains="value:"):
        _ = empty.as_bytes()

    var signed = StructValue.from_int(Int64.MIN)
    assert_equal(signed.kind, SV_INT)
    assert_equal(signed.as_int(), Int64.MIN)

    var unsigned = StructValue.from_uint(UInt64.MAX)
    assert_equal(unsigned.kind, SV_UINT)
    assert_equal(unsigned.as_uint(), UInt64.MAX)
    with assert_raises(contains="value:"):
        _ = unsigned.as_int()

    var real = StructValue.from_float(-0.0)
    assert_equal(real.kind, SV_FLOAT)
    assert_equal(UInt64(real.as_float().to_bits()), UInt64(0x8000000000000000))
    with assert_raises(contains="value:"):
        _ = real.as_bool()

    var flag = StructValue.from_bool(True)
    assert_equal(flag.kind, SV_BOOL)
    assert_equal(flag.as_bool(), True)
    with assert_raises(contains="value:"):
        _ = flag.as_int()


def test_bytes_copy_independence() raises:
    var source = bytes_from_hex("010203")
    var value = StructValue.from_bytes(Span(source))
    assert_equal(value.kind, SV_BYTES)
    source.append(4)
    assert_equal(len(value.bytes_value), 3)

    var copied_bytes = value.as_bytes()
    copied_bytes[0] = 0xAA
    assert_hex(Span(value.bytes_value), "010203")

    var copied_value = value.copy()
    copied_value.bytes_value[1] = 0xBB
    assert_hex(Span(value.bytes_value), "010203")
    assert_hex(Span(copied_value.bytes_value), "01bb03")


def test_copy_and_move_preserve_fields() raises:
    var value = StructValue.from_uint(0x123456789ABCDEF0)
    var copy = value.copy()
    assert_equal(copy.kind, SV_UINT)
    assert_equal(copy.as_uint(), 0x123456789ABCDEF0)
    var moved = copy^
    assert_equal(moved.kind, SV_UINT)
    assert_equal(moved.as_uint(), 0x123456789ABCDEF0)

    var byte_value = StructValue.from_bytes(Span(bytes_from_hex("aabbcc")))
    var byte_copy = byte_value.copy()
    var byte_moved = byte_copy^
    assert_hex(Span(byte_moved.bytes_value), "aabbcc")
    assert_hex(Span(byte_value.bytes_value), "aabbcc")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
