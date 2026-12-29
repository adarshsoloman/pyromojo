"""Phase 1 feasibility probe: checked size arithmetic and error categories."""

from std.sys.info import size_of

comptime MAX_OUTPUT_BYTES: Int = 1073741824


def checked_mul(a: Int, b: Int) raises -> Int:
    if a < 0 or b < 0:
        raise Error("size: negative output size")
    if a == 0 or b == 0:
        return 0
    if a > MAX_OUTPUT_BYTES // b:
        raise Error("size: encoded output exceeds 1073741824 bytes")
    return a * b


def checked_add(a: Int, b: Int) raises -> Int:
    if a < 0 or b < 0:
        raise Error("size: negative output size")
    if a > MAX_OUTPUT_BYTES - b:
        raise Error("size: encoded output exceeds 1073741824 bytes")
    return a + b


def checked_range(length: Int, start: Int, count: Int) raises:
    if start < 0 or count < 0:
        raise Error("buffer: negative byte range")
    if start > length or count > length - start:
        raise Error("buffer: byte range exceeds input")


def main() raises:
    print(
        "size_of_int:",
        size_of[Int](),
        "size_of_uint64:",
        size_of[UInt64](),
        "size_of_uint8:",
        size_of[UInt8](),
    )
    print("mul_ok:", checked_mul(3, 4), "add_ok:", checked_add(3, 4))
    try:
        print("mul_overflow:", checked_mul(MAX_OUTPUT_BYTES, 2))
    except error:
        print("mul_overflow_error:", String(error))
    try:
        print("add_overflow:", checked_add(MAX_OUTPUT_BYTES, 1))
    except error:
        print("add_overflow_error:", String(error))
    try:
        print("negative:", checked_mul(-1, 2))
    except error:
        print("negative_error:", String(error))
    checked_range(10, 2, 4)
    print("range_ok: 10 2 4")
    try:
        checked_range(10, 8, 4)
    except error:
        print("range_error:", String(error))
