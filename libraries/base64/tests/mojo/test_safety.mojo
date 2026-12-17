"""Native shared safety and size-limit tests."""

from std.testing import TestSuite, assert_equal, assert_raises

from mojo_base64 import MAX_OUTPUT_BYTES
from mojo_base64.common import (
    allocate_output,
    ceil_div,
    checked_output_add,
    checked_output_mul,
    require_range,
)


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
        _ = checked_output_mul(2, MAX_OUTPUT_BYTES)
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


def test_allocation_and_range_validation() raises:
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


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
