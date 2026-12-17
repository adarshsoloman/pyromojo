"""Native Mojo Base32 and Base32hex encoding and decoding (RFC 4648)."""

from std.collections import List
from std.utils import StaticTuple

from mojo_base64.common import allocate_output, checked_output_mul, ceil_div
from mojo_base64.tables import B32_ALPHABET, B32_DECODE, B32HEX_ALPHABET, B32HEX_DECODE


struct B32DecodeOptions(Copyable, Movable, ImplicitlyCopyable):
    """Options for Base32 decoding.

    ``with_map01`` preserves CPython's validation ordering by recording the
    supplied length; ``b32decode`` checks input length divisibility first and
    then rejects a non-one-byte mapping with a ``value:`` error.
    """

    var casefold: Bool
    var has_map01: Bool
    var map01: UInt8
    var map01_length: Int

    def __init__(out self):
        self.casefold = False
        self.has_map01 = False
        self.map01 = 0
        self.map01_length = 0

    @staticmethod
    def with_casefold(casefold: Bool) -> Self:
        var options = Self()
        options.casefold = casefold
        return options^

    @staticmethod
    def with_map01(map01: Span[UInt8, _]) -> Self:
        var options = Self()
        options.has_map01 = True
        options.map01_length = len(map01)
        if len(map01) > 0:
            options.map01 = map01[0]
        return options^


def _b32encode(
    data: Span[UInt8, _], alphabet: StaticTuple[UInt8, 32]
) raises -> List[UInt8]:
    var length = len(data)
    var groups = ceil_div(length, 5)
    var out = allocate_output(checked_output_mul(groups, 8))
    var offset = 0
    while offset < length:
        var remaining = length - offset
        var take = 5
        if remaining < 5:
            take = remaining

        var acc: UInt64 = 0
        for slot in range(5):
            acc = acc << 8
            if slot < take:
                acc = acc | UInt64(data[offset + slot])

        var data_chars = 8
        var pad_chars = 0
        if take == 4:
            data_chars = 7
            pad_chars = 1
        elif take == 3:
            data_chars = 5
            pad_chars = 3
        elif take == 2:
            data_chars = 4
            pad_chars = 4
        elif take == 1:
            data_chars = 2
            pad_chars = 6

        for index in range(data_chars):
            var shift = UInt64(35 - 5 * index)
            out.append(alphabet[Int((acc >> shift) & UInt64(31))])
        for _ in range(pad_chars):
            out.append(61)  # '='
        offset += take
    return out^


def _b32_translate(
    byte: UInt8, options: B32DecodeOptions, allow_map01: Bool
) -> UInt8:
    """Apply CPython's map01 translation followed by case folding to one byte."""
    var result = byte
    if allow_map01 and options.has_map01:
        if result == 48:  # '0' -> 'O'
            result = 79
        elif result == 49:  # '1' -> configured map01 byte
            result = options.map01
    if options.casefold and result >= 97 and result <= 122:
        result = result - 32
    return result


def _b32decode(
    data: Span[UInt8, _],
    decode_table: StaticTuple[Int8, 256],
    options: B32DecodeOptions,
    allow_map01: Bool,
) raises -> List[UInt8]:
    var length = len(data)
    if length % 8 != 0:
        raise Error("padding: incorrect padding")

    if allow_map01 and options.has_map01 and options.map01_length != 1:
        raise Error("value: map01 must have length 1")

    # CPython translates map01 and case-folds before stripping trailing '='.
    # Translation can itself produce '=' (for example map01=b"="), so pad
    # counting must inspect transformed bytes rather than raw input bytes.
    var pad_chars = 0
    while (
        pad_chars < length
        and _b32_translate(data[length - 1 - pad_chars], options, allow_map01) == 61
    ):
        pad_chars += 1
    var data_length = length - pad_chars

    var out = allocate_output(checked_output_mul(length // 8, 5))
    var offset = 0
    while offset < data_length:
        var remaining = data_length - offset
        var take = 8
        if remaining < 8:
            take = remaining

        var acc: UInt64 = 0
        for slot in range(take):
            var byte = _b32_translate(data[offset + slot], options, allow_map01)
            var value = Int(decode_table[Int(byte)])
            if value < 0:
                raise Error("alphabet: non-base32 digit found")
            acc = (acc << 5) | UInt64(value)

        if take < 8:
            acc = acc << UInt64(5 * (8 - take))

        var output_bytes = 0
        if take == 8:
            output_bytes = 5
        elif take == 7:
            output_bytes = 4
        elif take == 5:
            output_bytes = 3
        elif take == 4:
            output_bytes = 2
        elif take == 2:
            output_bytes = 1
        for index in range(output_bytes):
            var shift = UInt64(32 - 8 * index)
            out.append(UInt8((acc >> shift) & UInt64(0xFF)))
        offset += 8

    # Validate pad count only after decoding characters, matching CPython's
    # precedence where a non-alphabet digit is reported before bad padding.
    if pad_chars != 0 and pad_chars != 1 and pad_chars != 3 and pad_chars != 4 and pad_chars != 6:
        raise Error("padding: incorrect padding")
    return out^


def b32encode(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Encode bytes using RFC 4648 Base32 with '=' padding."""
    return _b32encode(data, B32_ALPHABET)


def b32decode(
    data: Span[UInt8, _], options: B32DecodeOptions = B32DecodeOptions()
) raises -> List[UInt8]:
    """Decode RFC 4648 Base32 with optional casefold and 0/1 mapping."""
    return _b32decode(data, B32_DECODE, options, True)


def b32hexencode(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Encode bytes using the RFC 4648 extended hexadecimal Base32 alphabet."""
    return _b32encode(data, B32HEX_ALPHABET)


def b32hexdecode(data: Span[UInt8, _], casefold: Bool = False) raises -> List[UInt8]:
    """Decode RFC 4648 Base32hex (no 0/1 mapping)."""
    var options = B32DecodeOptions.with_casefold(casefold)
    return _b32decode(data, B32HEX_DECODE, options, False)
