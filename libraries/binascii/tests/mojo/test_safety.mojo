"""Native checked-size, resource-guard, and larger-input tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_binascii import (
    MAX_OUTPUT_BYTES,
    MAX_UU_BYTES,
    a2b_base64,
    a2b_hex,
    a2b_qp,
    a2b_uu,
    b2a_qp,
    b2a_uu,
    crc32,
    crc_hqx,
)
from mojo_binascii.common import (
    allocate_output,
    ceil_div,
    checked_output_add,
    checked_output_mul,
    require_range,
)

from test_support import ascii_bytes, hex_of, repeated_byte


def test_checked_size_helpers() raises:
    assert_equal(checked_output_mul(0, 1000000), 0)
    assert_equal(checked_output_mul(3, 4), 12)
    assert_equal(checked_output_mul(1, MAX_OUTPUT_BYTES), MAX_OUTPUT_BYTES)
    assert_equal(checked_output_mul(MAX_OUTPUT_BYTES, 1), MAX_OUTPUT_BYTES)
    assert_equal(checked_output_add(10, 20), 30)
    assert_equal(checked_output_add(MAX_OUTPUT_BYTES - 1, 1), MAX_OUTPUT_BYTES)
    assert_equal(ceil_div(0, 5), 0)
    assert_equal(ceil_div(5, 5), 1)
    assert_equal(ceil_div(6, 5), 2)

    with assert_raises(contains="size:"):
        _ = checked_output_mul(MAX_OUTPUT_BYTES, 2)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(MAX_OUTPUT_BYTES + 1, 1)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(9223372036854775807, 2)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(-1, 2)
    with assert_raises(contains="size:"):
        _ = checked_output_mul(2, -1)
    with assert_raises(contains="size:"):
        _ = checked_output_add(MAX_OUTPUT_BYTES, 1)
    with assert_raises(contains="size:"):
        _ = checked_output_add(1, MAX_OUTPUT_BYTES)
    with assert_raises(contains="size:"):
        _ = checked_output_add(9223372036854775807, 1)
    with assert_raises(contains="size:"):
        _ = checked_output_add(MAX_OUTPUT_BYTES, 9223372036854775807)
    with assert_raises(contains="size:"):
        _ = checked_output_add(-1, 1)
    with assert_raises(contains="size:"):
        _ = ceil_div(1, 0)
    with assert_raises(contains="size:"):
        _ = ceil_div(-1, 1)
    with assert_raises(contains="size:"):
        _ = ceil_div(1, -1)
    with assert_raises(contains="size:"):
        _ = allocate_output(MAX_OUTPUT_BYTES + 1)
    with assert_raises(contains="size:"):
        _ = allocate_output(-1)


def test_allocation_range_and_uu_limit() raises:
    var out = allocate_output(4)
    assert_equal(len(out), 0)
    out.append(1)
    out.append(2)
    assert_equal(len(out), 2)

    require_range(4, 0, 4)
    require_range(4, 4, 0)
    with assert_raises(contains="buffer:"):
        require_range(4, 4, 1)
    with assert_raises(contains="buffer:"):
        require_range(4, -1, 1)
    with assert_raises(contains="buffer:"):
        require_range(4, 2, -1)

    assert_equal(MAX_UU_BYTES, 45)
    var max_input = repeated_byte(65, MAX_UU_BYTES)
    var encoded = b2a_uu(Span(max_input))
    assert_equal(len(encoded), 62)
    with assert_raises(contains="length: at most 45 bytes"):
        _ = b2a_uu(Span(repeated_byte(65, MAX_UU_BYTES + 1)))


def test_qp_large_roundtrip_and_bounds() raises:
    var count = 4096
    var data = repeated_byte(97, count)
    var encoded = b2a_qp(Span(data))
    assert_equal(len(encoded) <= 4 * count + 8, True)
    var decoded = a2b_qp(Span(encoded))
    assert_equal(len(decoded), count)
    for byte in decoded:
        assert_equal(byte, 97)

    var mixed = List[UInt8](capacity=512)
    for index in range(512):
        mixed.append(UInt8((index * 37) % 256))
    for quantized in range(4):
        var v = b2a_qp(Span(mixed), istext=(quantized & 1) == 0)
        assert_equal(len(v) <= 4 * len(mixed) + 8, True)
        _ = a2b_qp(Span(v))


def test_output_bounds_and_determinism() raises:
    var data = repeated_byte(0xFF, 1000)
    var first = b2a_qp(Span(data), istext=False, header=True)
    var snapshot = hex_of(Span(first))
    var second = b2a_qp(Span(data), istext=False, header=True)
    assert_equal(hex_of(Span(second)), snapshot)
    assert_equal(len(first) <= 4 * len(data) + 8, True)


def test_decode_output_independence_and_input_immutability() raises:
    var hex_input = ascii_bytes("0011223344556677")
    var hex_input_snapshot = hex_of(Span(hex_input))
    var hex_first = a2b_hex(Span(hex_input))
    var hex_output_snapshot = hex_of(Span(hex_first))
    hex_first[0] = 255
    var hex_second = a2b_hex(Span(hex_input))
    assert_equal(hex_of(Span(hex_second)), hex_output_snapshot)
    assert_equal(hex_of(Span(hex_input)), hex_input_snapshot)

    var b64_input = ascii_bytes("aGVsbG8gd29ybGQ=")
    var b64_input_snapshot = hex_of(Span(b64_input))
    var b64_first = a2b_base64(Span(b64_input))
    var b64_output_snapshot = hex_of(Span(b64_first))
    b64_first[0] = 33
    var b64_second = a2b_base64(Span(b64_input))
    assert_equal(hex_of(Span(b64_second)), b64_output_snapshot)
    var b64_strict = a2b_base64(Span(b64_input), strict_mode=True)
    assert_equal(hex_of(Span(b64_strict)), b64_output_snapshot)
    assert_equal(hex_of(Span(b64_input)), b64_input_snapshot)

    var uu_input = ascii_bytes("#86)C\n")
    var uu_input_snapshot = hex_of(Span(uu_input))
    var uu_first = a2b_uu(Span(uu_input))
    var uu_output_snapshot = hex_of(Span(uu_first))
    uu_first[0] = 33
    var uu_second = a2b_uu(Span(uu_input))
    assert_equal(hex_of(Span(uu_second)), uu_output_snapshot)
    assert_equal(hex_of(Span(uu_input)), uu_input_snapshot)

    var qp_input = ascii_bytes("a=62c=20d")
    var qp_input_snapshot = hex_of(Span(qp_input))
    var qp_first = a2b_qp(Span(qp_input))
    var qp_output_snapshot = hex_of(Span(qp_first))
    qp_first[0] = 33
    var qp_second = a2b_qp(Span(qp_input))
    assert_equal(hex_of(Span(qp_second)), qp_output_snapshot)
    assert_equal(hex_of(Span(qp_input)), qp_input_snapshot)

    var crc_input = ascii_bytes("123456789")
    var crc_input_snapshot = hex_of(Span(crc_input))
    assert_equal(crc32(Span(crc_input)), 3421780262)
    assert_equal(Int(crc_hqx(Span(crc_input), 0)), 12739)
    assert_equal(hex_of(Span(crc_input)), crc_input_snapshot)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
