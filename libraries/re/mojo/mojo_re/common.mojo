"""Shared flags, limits, error helpers, and checked arithmetic for mojo_re."""

comptime NOFLAG: Int = 0
comptime TEMPLATE: Int = 1
comptime IGNORECASE: Int = 2
comptime LOCALE: Int = 4
comptime MULTILINE: Int = 8
comptime DOTALL: Int = 16
comptime UNICODE: Int = 32
comptime VERBOSE: Int = 64
comptime DEBUG: Int = 128
comptime ASCII: Int = 256

comptime T: Int = TEMPLATE
comptime I: Int = IGNORECASE
comptime L: Int = LOCALE
comptime M: Int = MULTILINE
comptime S: Int = DOTALL
comptime U: Int = UNICODE
comptime X: Int = VERBOSE
comptime A: Int = ASCII

comptime MAX_PATTERN_CODEPOINTS: Int = 1048576
comptime MAX_GROUPS: Int = 65535
comptime MAX_NESTING_DEPTH: Int = 256
comptime MAX_MATCH_STEPS: Int = 100000000
comptime MAX_OUTPUT_BYTES: Int = 1073741824

comptime MAX_REPEAT: Int = 4294967295
comptime MAX_REPEAT_VALID: Int = 4294967294

# Supported compile-time flags mask.
comptime SUPPORTED_FLAGS: Int = (
    IGNORECASE | MULTILINE | DOTALL | UNICODE | VERBOSE | ASCII
)
comptime TYPE_FLAGS: Int = ASCII | LOCALE | UNICODE

# Character-class category bits.
comptime CAT_DIGIT: Int = 1
comptime CAT_NOT_DIGIT: Int = 2
comptime CAT_SPACE: Int = 4
comptime CAT_NOT_SPACE: Int = 8
comptime CAT_WORD: Int = 16
comptime CAT_NOT_WORD: Int = 32
comptime CAT_LINEBREAK: Int = 64
comptime CAT_NOT_LINEBREAK: Int = 128

comptime _SAFE_INT_MAX: Int = 4611686018427387904


def pattern_error(message: String) raises:
    raise Error("pattern: " + message)


def parse_error(message: String) raises:
    raise Error("parse: " + message)


def compile_error(message: String) raises:
    raise Error("compile: " + message)


def match_error(message: String) raises:
    raise Error("match: " + message)


def limit_error(message: String) raises:
    raise Error("limit: " + message)


def replacement_error(message: String) raises:
    raise Error("replacement: " + message)


def value_error(message: String) raises:
    raise Error("value: " + message)


def size_error(message: String) raises:
    raise Error("size: " + message)


def checked_add(a: Int, b: Int) raises -> Int:
    """Checked non-negative integer addition."""
    if a < 0 or b < 0:
        value_error("negative integer in checked addition")
    if a > _SAFE_INT_MAX - b:
        size_error("integer addition overflow")
    return a + b


def checked_mul(a: Int, b: Int) raises -> Int:
    """Checked non-negative integer multiplication."""
    if a < 0 or b < 0:
        value_error("negative integer in checked multiplication")
    if a == 0 or b == 0:
        return 0
    if a > _SAFE_INT_MAX // b:
        size_error("integer multiplication overflow")
    return a * b


def checked_output_add(a: Int, b: Int) raises -> Int:
    """Checked output-size addition bounded by MAX_OUTPUT_BYTES."""
    if a < 0 or b < 0:
        size_error("negative output size")
    if b > MAX_OUTPUT_BYTES:
        size_error("output exceeds 1073741824 bytes")
    if a > MAX_OUTPUT_BYTES - b:
        size_error("output exceeds 1073741824 bytes")
    return a + b


def checked_output_mul(a: Int, b: Int) raises -> Int:
    """Checked output-size multiplication bounded by MAX_OUTPUT_BYTES."""
    if a < 0 or b < 0:
        size_error("negative output size")
    if a == 0 or b == 0:
        return 0
    if b > MAX_OUTPUT_BYTES:
        size_error("output exceeds 1073741824 bytes")
    if a > MAX_OUTPUT_BYTES // b:
        size_error("output exceeds 1073741824 bytes")
    return a * b


def validate_raw_flags(flags: Int) raises -> Int:
    """Validate caller-supplied flag bits without adding implicit UNICODE."""
    if flags < 0:
        value_error("flags must be non-negative")
    if (flags & LOCALE) != 0:
        value_error("LOCALE flag is not supported with String patterns")
    if (flags & TEMPLATE) != 0:
        value_error("unsupported TEMPLATE flag")
    if (flags & DEBUG) != 0:
        value_error("unsupported DEBUG flag")
    if (flags & ~SUPPORTED_FLAGS) != 0:
        value_error("unsupported flag bits")
    if (flags & ASCII) != 0 and (flags & UNICODE) != 0:
        value_error("ASCII and UNICODE flags are incompatible")
    return flags


def finalize_flags(flags: Int) raises -> Int:
    """Apply CPython str-pattern fix_flags: implicit UNICODE, reject LOCALE."""
    if (flags & LOCALE) != 0:
        value_error("LOCALE flag is not supported with String patterns")
    if (flags & ASCII) != 0 and (flags & UNICODE) != 0:
        value_error("ASCII and UNICODE flags are incompatible")
    var effective = flags
    if (effective & ASCII) == 0:
        effective |= UNICODE
    return effective


def validate_flags(flags: Int) raises -> Int:
    """Validate and normalize compile-time flags (implicit UNICODE for str)."""
    return finalize_flags(validate_raw_flags(flags))


def unicode_byte_length(cp: Int) -> Int:
    """UTF-8 byte length of a validated Unicode scalar."""
    if cp < 0x80:
        return 1
    if cp < 0x800:
        return 2
    if cp < 0x10000:
        return 3
    return 4


def is_valid_scalar(cp: Int) -> Bool:
    """True for a valid Unicode scalar value (not surrogate, <= 0x10FFFF)."""
    if cp < 0 or cp > 0x10FFFF:
        return False
    if cp >= 0xD800 and cp <= 0xDFFF:
        return False
    return True
