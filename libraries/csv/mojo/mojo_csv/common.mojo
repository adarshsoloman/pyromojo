"""Shared constants and checked size/Unicode helpers for mojo_csv."""

comptime QUOTE_MINIMAL: Int = 0
comptime QUOTE_ALL: Int = 1
comptime QUOTE_NONNUMERIC: Int = 2
comptime QUOTE_NONE: Int = 3
comptime QUOTE_STRINGS: Int = 4
comptime QUOTE_NOTNULL: Int = 5

comptime DEFAULT_FIELD_SIZE_LIMIT: Int = 131072
comptime MAX_OUTPUT_BYTES: Int = 1073741824

# Conservative per-field/per-row accounting used by the reader output budget.
# These are native safety estimates, not a claim about exact allocator bytes.
comptime OUTPUT_FIELD_OVERHEAD: Int = 16
comptime OUTPUT_ROW_OVERHEAD: Int = 16


def size_guard_error() raises:
    raise Error("size: output exceeds 1073741824 bytes")


def checked_output_add(a: Int, b: Int) raises -> Int:
    """Add two non-negative sizes and enforce the 1 GiB output budget."""
    if a < 0 or b < 0:
        raise Error("size: negative output size")
    if b > MAX_OUTPUT_BYTES:
        size_guard_error()
    if a > MAX_OUTPUT_BYTES - b:
        size_guard_error()
    return a + b


def checked_output_mul(a: Int, b: Int) raises -> Int:
    """Multiply two non-negative factors and enforce the 1 GiB output budget."""
    if a < 0 or b < 0:
        raise Error("size: negative output size")
    if a == 0 or b == 0:
        return 0
    if b > MAX_OUTPUT_BYTES:
        size_guard_error()
    if a > MAX_OUTPUT_BYTES // b:
        size_guard_error()
    return a * b


def _codepoint_count(text: String) raises -> Int:
    if text.byte_length() == 0:
        return 0
    var count = 0
    for _ in text.codepoints():
        if count == 9223372036854775807:
            raise Error("size: Unicode code point count overflow")
        count += 1
    return count


def _single_codepoint_value(text: String) raises -> Int:
    """Return the sole Unicode code point value of a validated control string."""
    var value = -1
    var count = 0
    for codepoint in text.codepoints():
        if count == 1:
            raise Error("value: expected exactly one Unicode code point")
        if count == 9223372036854775807:
            raise Error("size: Unicode code point count overflow")
        value = Int(codepoint)
        count += 1
    if count != 1:
        raise Error("value: expected exactly one Unicode code point")
    return value


def _utf8_byte_length(codepoint_value: Int) raises -> Int:
    if codepoint_value < 0 or codepoint_value > 1114111:
        raise Error("value: invalid Unicode code point")
    if codepoint_value <= 127:
        return 1
    if codepoint_value <= 2047:
        return 2
    if codepoint_value <= 65535:
        return 3
    return 4


def _contains_codepoint(text: String, value: Int) -> Bool:
    for codepoint in text.codepoints():
        if Int(codepoint) == value:
            return True
    return False


def _validate_supported_quoting(quoting: Int) raises:
    if (
        quoting != QUOTE_MINIMAL
        and quoting != QUOTE_ALL
        and quoting != QUOTE_NONE
    ):
        raise Error(
            "value: quoting mode "
            + String(quoting)
            + " is not supported in v0.1.0"
        )
