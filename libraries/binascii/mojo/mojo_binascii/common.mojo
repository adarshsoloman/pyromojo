"""Shared limits, checked size arithmetic, and allocation helpers."""

from std.collections import List


comptime MAX_OUTPUT_BYTES: Int = 1073741824
comptime MAX_UU_BYTES: Int = 45
comptime MIN_BYTES_PER_SEP: Int = -2147483648
comptime MAX_BYTES_PER_SEP: Int = 2147483647


def size_error() raises:
    raise Error("size: encoded output exceeds 1073741824 bytes")


def checked_output_mul(a: Int, b: Int) raises -> Int:
    """Multiply non-negative size factors and enforce the output limit."""
    if a < 0 or b < 0:
        raise Error("size: negative output size")
    if a == 0 or b == 0:
        return 0
    if a > MAX_OUTPUT_BYTES // b:
        size_error()
    return a * b


def checked_output_add(a: Int, b: Int) raises -> Int:
    """Add non-negative sizes and enforce the output limit."""
    if a < 0 or b < 0:
        raise Error("size: negative output size")
    if a > MAX_OUTPUT_BYTES - b:
        size_error()
    return a + b


def ceil_div(n: Int, d: Int) raises -> Int:
    """Ceiling division for non-negative n and positive d."""
    if n < 0 or d <= 0:
        raise Error("size: invalid size division")
    var quotient = n // d
    if n % d != 0:
        quotient += 1
    return quotient


def allocate_output(size: Int) raises -> List[UInt8]:
    """Create an empty output list with validated capacity."""
    if size < 0:
        raise Error("size: negative output size")
    if size > MAX_OUTPUT_BYTES:
        size_error()
    return List[UInt8](capacity=size)


def require_range(length: Int, start: Int, count: Int) raises:
    """Explicitly validate a contiguous byte range before indexing."""
    if start < 0 or count < 0:
        raise Error("buffer: negative byte range")
    if start > length or count > length - start:
        raise Error("buffer: byte range exceeds input")
