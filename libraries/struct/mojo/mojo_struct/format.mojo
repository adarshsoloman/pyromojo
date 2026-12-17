"""CPython-compatible format parsing, layout, and pack/unpack operations.

Supported prefix modes are explicit standard modes only: ``=``, ``<``, ``>``,
and ``!``. Native ``@`` alignment, unprefixed formats, and native-only
``n``/``N``/``P`` fields are rejected in this version.
"""

from std.collections import List
from std.sys.info import Endian

from mojo_struct.codec import (
    INT_MAX,
    check_buffer_range,
    f16_bits_to_float64,
    f32_bits_to_float64,
    f64_bits_to_float64,
    float64_to_f16_bits,
    float64_to_f32_bits,
    read_uint_bits_at,
    write_uint_bits_at,
)
from mojo_struct.reader import (
    read_bool_at,
    read_bytes_at,
    read_u8_at,
)
from mojo_struct.value import (
    SV_BOOL,
    SV_BYTES,
    SV_FLOAT,
    SV_INT,
    SV_UINT,
    StructValue,
)
from mojo_struct.writer import write_zeros_at


comptime MAX_PACK_BYTES: Int = 1073741824

comptime SYM_X: UInt8 = 120
comptime SYM_C: UInt8 = 99
comptime SYM_B: UInt8 = 98
comptime SYM_CAP_B: UInt8 = 66
comptime SYM_QMARK: UInt8 = 63
comptime SYM_H: UInt8 = 104
comptime SYM_CAP_H: UInt8 = 72
comptime SYM_I: UInt8 = 105
comptime SYM_CAP_I: UInt8 = 73
comptime SYM_L: UInt8 = 108
comptime SYM_CAP_L: UInt8 = 76
comptime SYM_Q: UInt8 = 113
comptime SYM_CAP_Q: UInt8 = 81
comptime SYM_E: UInt8 = 101
comptime SYM_F: UInt8 = 102
comptime SYM_D: UInt8 = 100
comptime SYM_S: UInt8 = 115
comptime SYM_P: UInt8 = 112
comptime SYM_N: UInt8 = 110
comptime SYM_CAP_N: UInt8 = 78
comptime SYM_CAP_P: UInt8 = 80
comptime SYM_AT: UInt8 = 64

comptime FK_PAD: UInt8 = 0
comptime FK_CHAR: UInt8 = 1
comptime FK_SIGNED: UInt8 = 2
comptime FK_UNSIGNED: UInt8 = 3
comptime FK_BOOL: UInt8 = 4
comptime FK_F16: UInt8 = 5
comptime FK_F32: UInt8 = 6
comptime FK_F64: UInt8 = 7
comptime FK_STRING: UInt8 = 8
comptime FK_PASCAL: UInt8 = 9


def _native_deferred_error() -> Error:
    return Error(
        "format: native '@' alignment is deferred; use <, >, =, or !"
    )


def _is_space(byte: UInt8) -> Bool:
    return (
        byte == UInt8(32)
        or byte == UInt8(9)
        or byte == UInt8(10)
        or byte == UInt8(11)
        or byte == UInt8(12)
        or byte == UInt8(13)
    )


def _is_digit(byte: UInt8) -> Bool:
    return byte >= UInt8(48) and byte <= UInt8(57)


def _symbol_text(symbol: UInt8) -> String:
    if symbol == SYM_X:
        return "x"
    if symbol == SYM_C:
        return "c"
    if symbol == SYM_B:
        return "b"
    if symbol == SYM_CAP_B:
        return "B"
    if symbol == SYM_QMARK:
        return "?"
    if symbol == SYM_H:
        return "h"
    if symbol == SYM_CAP_H:
        return "H"
    if symbol == SYM_I:
        return "i"
    if symbol == SYM_CAP_I:
        return "I"
    if symbol == SYM_L:
        return "l"
    if symbol == SYM_CAP_L:
        return "L"
    if symbol == SYM_Q:
        return "q"
    if symbol == SYM_CAP_Q:
        return "Q"
    if symbol == SYM_E:
        return "e"
    if symbol == SYM_F:
        return "f"
    if symbol == SYM_D:
        return "d"
    if symbol == SYM_S:
        return "s"
    if symbol == SYM_P:
        return "p"
    if symbol == SYM_N:
        return "n"
    if symbol == SYM_CAP_N:
        return "N"
    if symbol == SYM_CAP_P:
        return "P"
    if symbol == SYM_AT:
        return "@"
    return "byte " + String(Int(symbol))


def _is_supported_symbol(symbol: UInt8) -> Bool:
    return (
        symbol == SYM_X
        or symbol == SYM_C
        or symbol == SYM_B
        or symbol == SYM_CAP_B
        or symbol == SYM_QMARK
        or symbol == SYM_H
        or symbol == SYM_CAP_H
        or symbol == SYM_I
        or symbol == SYM_CAP_I
        or symbol == SYM_L
        or symbol == SYM_CAP_L
        or symbol == SYM_Q
        or symbol == SYM_CAP_Q
        or symbol == SYM_E
        or symbol == SYM_F
        or symbol == SYM_D
        or symbol == SYM_S
        or symbol == SYM_P
    )


def _kind_for_symbol(symbol: UInt8) -> UInt8:
    if symbol == SYM_X:
        return FK_PAD
    if symbol == SYM_C:
        return FK_CHAR
    if symbol == SYM_S:
        return FK_STRING
    if symbol == SYM_P:
        return FK_PASCAL
    if symbol == SYM_QMARK:
        return FK_BOOL
    if (
        symbol == SYM_B
        or symbol == SYM_H
        or symbol == SYM_I
        or symbol == SYM_L
        or symbol == SYM_Q
    ):
        return FK_SIGNED
    if (
        symbol == SYM_CAP_B
        or symbol == SYM_CAP_H
        or symbol == SYM_CAP_I
        or symbol == SYM_CAP_L
        or symbol == SYM_CAP_Q
    ):
        return FK_UNSIGNED
    if symbol == SYM_E:
        return FK_F16
    if symbol == SYM_F:
        return FK_F32
    if symbol == SYM_D:
        return FK_F64
    return FK_SIGNED


def _width_for_symbol(symbol: UInt8) -> Int:
    if symbol == SYM_B or symbol == SYM_CAP_B:
        return 1
    if symbol == SYM_H or symbol == SYM_CAP_H:
        return 2
    if (
        symbol == SYM_I
        or symbol == SYM_CAP_I
        or symbol == SYM_L
        or symbol == SYM_CAP_L
    ):
        return 4
    if symbol == SYM_Q or symbol == SYM_CAP_Q:
        return 8
    if symbol == SYM_E:
        return 2
    if symbol == SYM_F:
        return 4
    if symbol == SYM_D:
        return 8
    return 1


def _is_signed_symbol(symbol: UInt8) -> Bool:
    return (
        symbol == SYM_B
        or symbol == SYM_H
        or symbol == SYM_I
        or symbol == SYM_L
        or symbol == SYM_Q
    )


def _signed_min(symbol: UInt8) -> Int64:
    var width = _width_for_symbol(symbol)
    if width == 1:
        return -128
    if width == 2:
        return -32768
    if width == 4:
        return -2147483648
    return Int64.MIN


def _signed_max(symbol: UInt8) -> Int64:
    var width = _width_for_symbol(symbol)
    if width == 1:
        return 127
    if width == 2:
        return 32767
    if width == 4:
        return 2147483647
    return Int64.MAX


def _unsigned_max(symbol: UInt8) -> UInt64:
    var width = _width_for_symbol(symbol)
    if width == 1:
        return 255
    if width == 2:
        return 65535
    if width == 4:
        return 4294967295
    return UInt64.MAX


def _value_count_for_field(field: FieldSpec) -> Int:
    if field.symbol == SYM_X:
        return 0
    if field.symbol == SYM_S or field.symbol == SYM_P:
        return 1
    return field.count


def _bytes_value(var bytes: List[UInt8]) -> StructValue:
    var value = StructValue()
    value.kind = SV_BYTES
    value.bytes_value = bytes^
    return value^


def _parse_digit(digit_value: UInt64, byte: UInt8) raises -> UInt64:
    var digit = UInt64(Int(byte) - 48)
    var limit = UInt64(INT_MAX)
    if digit_value > (limit - digit) // UInt64(10):
        raise Error("size: total struct size too long")
    return digit_value * UInt64(10) + digit


struct FieldSpec(Copyable, Movable, ImplicitlyCopyable, Equatable):
    """One parsed field entry; ``x`` fields are recorded with their pad size."""

    var symbol: UInt8
    var kind: UInt8
    var count: Int
    var offset: Int
    var size: Int
    var alignment: Int

    def __init__(
        out self,
        symbol: UInt8,
        kind: UInt8,
        count: Int,
        offset: Int,
        size: Int,
        alignment: Int,
    ):
        self.symbol = symbol
        self.kind = kind
        self.count = count
        self.offset = offset
        self.size = size
        self.alignment = alignment

    def __eq__(self, other: Self) -> Bool:
        return (
            self.symbol == other.symbol
            and self.kind == other.kind
            and self.count == other.count
            and self.offset == other.offset
            and self.size == other.size
            and self.alignment == other.alignment
        )


def _expected_value_count(fields: List[FieldSpec]) raises -> Int:
    var expected = 0
    for index in range(len(fields)):
        var add = _value_count_for_field(fields[index])
        if add > INT_MAX - expected:
            raise Error("size: total value count too large")
        expected += add
    return expected


def _validate_field_value(
    field: FieldSpec,
    values: Span[StructValue, _],
    value_index: Int,
) raises -> Int:
    var symbol = field.symbol
    var symbol_text = _symbol_text(symbol)
    if symbol == SYM_X:
        return value_index
    if symbol == SYM_S or symbol == SYM_P:
        if values[value_index].kind != SV_BYTES:
            raise Error(
                "value: expected bytes value for format '" + symbol_text + "'"
            )
        return value_index + 1
    if symbol == SYM_C:
        for repeat in range(field.count):
            if values[value_index + repeat].kind != SV_BYTES:
                raise Error("value: expected bytes value for format 'c'")
            if len(values[value_index + repeat].bytes_value) != 1:
                raise Error("value: 'c' format requires a 1-byte value")
        return value_index + field.count
    if symbol == SYM_QMARK:
        for repeat in range(field.count):
            if values[value_index + repeat].kind != SV_BOOL:
                raise Error("value: expected boolean value for format '?'")
        return value_index + field.count
    if symbol == SYM_E or symbol == SYM_F or symbol == SYM_D:
        for repeat in range(field.count):
            if values[value_index + repeat].kind != SV_FLOAT:
                raise Error(
                    "value: expected float value for format '"
                    + symbol_text
                    + "'"
                )
            if symbol == SYM_E:
                _ = float64_to_f16_bits(
                    values[value_index + repeat].float_value
                )
            elif symbol == SYM_F:
                _ = float64_to_f32_bits(
                    values[value_index + repeat].float_value
                )
        return value_index + field.count
    if _is_signed_symbol(symbol):
        var minimum = _signed_min(symbol)
        var maximum = _signed_max(symbol)
        for repeat in range(field.count):
            if values[value_index + repeat].kind != SV_INT:
                raise Error(
                    "value: expected signed integer value for format '"
                    + symbol_text
                    + "'"
                )
            var number = Int64(
                from_bits=values[value_index + repeat].int_bits
            )
            if number < minimum or number > maximum:
                raise Error(
                    "value: '"
                    + symbol_text
                    + "' format requires "
                    + String(minimum)
                    + " <= value <= "
                    + String(maximum)
                )
        return value_index + field.count
    var maximum_unsigned = _unsigned_max(symbol)
    for repeat in range(field.count):
        if values[value_index + repeat].kind != SV_UINT:
            raise Error(
                "value: expected unsigned integer value for format '"
                + symbol_text
                + "'"
            )
        if values[value_index + repeat].uint_value > maximum_unsigned:
            raise Error(
                "value: '"
                + symbol_text
                + "' format requires 0 <= value <= "
                + String(maximum_unsigned)
            )
    return value_index + field.count


def _validate_values(
    fields: List[FieldSpec], values: Span[StructValue, _]
) raises:
    var expected = _expected_value_count(fields)
    if len(values) != expected:
        raise Error(
            "value: pack expected "
            + String(expected)
            + " values, got "
            + String(len(values))
        )
    var value_index = 0
    for index in range(len(fields)):
        value_index = _validate_field_value(
            fields[index], values, value_index
        )


def _pack_field(
    field: FieldSpec,
    byte_order: Endian,
    mut buffer: Span[mut=True, UInt8, _],
    values: Span[StructValue, _],
    value_index: Int,
    start_offset: Int,
) raises -> Int:
    var symbol = field.symbol
    var offset = start_offset + field.offset
    if symbol == SYM_X:
        write_zeros_at(buffer, offset, field.size)
        return value_index
    if symbol == SYM_S:
        var source_len = len(values[value_index].bytes_value)
        var count = field.count
        for index in range(count):
            if index < source_len:
                buffer[offset + index] = values[value_index].bytes_value[index]
            else:
                buffer[offset + index] = 0
        return value_index + 1
    if symbol == SYM_P:
        var count = field.count
        if count > 0:
            var content_capacity = count - 1
            var source_len = len(values[value_index].bytes_value)
            var content_length = source_len
            if content_length > content_capacity:
                content_length = content_capacity
            var length_byte = content_length
            if length_byte > 255:
                length_byte = 255
            buffer[offset] = UInt8(length_byte)
            for index in range(count - 1):
                if index < content_length:
                    buffer[offset + 1 + index] = values[value_index].bytes_value[index]
                else:
                    buffer[offset + 1 + index] = 0
        return value_index + 1
    if symbol == SYM_C:
        for repeat in range(field.count):
            buffer[offset + repeat] = values[value_index + repeat].bytes_value[0]
        return value_index + field.count
    if symbol == SYM_QMARK:
        for repeat in range(field.count):
            if values[value_index + repeat].bool_value:
                buffer[offset + repeat] = 1
            else:
                buffer[offset + repeat] = 0
        return value_index + field.count
    if symbol == SYM_E or symbol == SYM_F or symbol == SYM_D:
        for repeat in range(field.count):
            var number = values[value_index + repeat].float_value
            if symbol == SYM_E:
                var bits = float64_to_f16_bits(number)
                write_uint_bits_at(
                    buffer,
                    offset + repeat * 2,
                    UInt64(bits),
                    2,
                    byte_order,
                    "pack",
                )
            elif symbol == SYM_F:
                var bits = float64_to_f32_bits(number)
                write_uint_bits_at(
                    buffer,
                    offset + repeat * 4,
                    UInt64(bits),
                    4,
                    byte_order,
                    "pack",
                )
            else:
                write_uint_bits_at(
                    buffer,
                    offset + repeat * 8,
                    UInt64(number.to_bits()),
                    8,
                    byte_order,
                    "pack",
                )
        return value_index + field.count
    var width = _width_for_symbol(symbol)
    var mask: UInt64 = UInt64(0xFFFFFFFFFFFFFFFF)
    if width < 8:
        mask = (UInt64(1) << UInt64(width * 8)) - UInt64(1)
    var is_signed = _is_signed_symbol(symbol)
    for repeat in range(field.count):
        var bits: UInt64 = values[value_index + repeat].uint_value & mask
        if is_signed:
            bits = values[value_index + repeat].int_bits & mask
        write_uint_bits_at(
            buffer,
            offset + repeat * width,
            bits,
            width,
            byte_order,
            "pack",
        )
    return value_index + field.count


def _pack_into_buffer(
    fields: List[FieldSpec],
    byte_order: Endian,
    mut buffer: Span[mut=True, UInt8, _],
    values: Span[StructValue, _],
    start_offset: Int,
) raises:
    var value_index = 0
    for index in range(len(fields)):
        var field = fields[index]
        check_buffer_range(
            len(buffer),
            start_offset + field.offset,
            field.size,
            "pack",
        )
        value_index = _pack_field(
            field,
            byte_order,
            buffer,
            values,
            value_index,
            start_offset,
        )


def _signed_from_bits(bits: UInt64, width: Int) -> Int64:
    if width == 8:
        return Int64(from_bits=bits)
    var sign_bit = UInt64(1) << UInt64(width * 8 - 1)
    var value = Int64(from_bits=bits)
    if (bits & sign_bit) != 0:
        value = value - (Int64(1) << Int64(width * 8))
    return value


def _unpack_field(
    field: FieldSpec,
    byte_order: Endian,
    buffer: Span[UInt8, _],
    start_offset: Int,
    mut result: List[StructValue],
) raises:
    var symbol = field.symbol
    var offset = start_offset + field.offset
    if symbol == SYM_X:
        return
    if symbol == SYM_S:
        var bytes = read_bytes_at(buffer, offset, field.count)
        result.append(_bytes_value(bytes^))
        return
    if symbol == SYM_P:
        if field.count == 0:
            var empty = List[UInt8]()
            result.append(_bytes_value(empty^))
            return
        var length = Int(read_u8_at(buffer, offset))
        var capacity = field.count - 1
        if length > capacity:
            length = capacity
        var bytes = read_bytes_at(buffer, offset + 1, length)
        result.append(_bytes_value(bytes^))
        return
    if symbol == SYM_C:
        for repeat in range(field.count):
            var bytes = List[UInt8](capacity=1)
            bytes.append(read_u8_at(buffer, offset + repeat))
            result.append(_bytes_value(bytes^))
        return
    if symbol == SYM_QMARK:
        for repeat in range(field.count):
            result.append(
                StructValue.from_bool(read_bool_at(buffer, offset + repeat))
            )
        return
    if symbol == SYM_E:
        for repeat in range(field.count):
            var bits = UInt64(
                read_uint_bits_at(
                    buffer, offset + repeat * 2, 2, byte_order, "unpack"
                )
            )
            result.append(
                StructValue.from_float(
                    f16_bits_to_float64(UInt16(bits))
                )
            )
        return
    if symbol == SYM_F:
        for repeat in range(field.count):
            var bits = UInt64(
                read_uint_bits_at(
                    buffer, offset + repeat * 4, 4, byte_order, "unpack"
                )
            )
            result.append(
                StructValue.from_float(
                    f32_bits_to_float64(UInt32(bits))
                )
            )
        return
    if symbol == SYM_D:
        for repeat in range(field.count):
            var bits = read_uint_bits_at(
                buffer, offset + repeat * 8, 8, byte_order, "unpack"
            )
            result.append(
                StructValue.from_float(f64_bits_to_float64(bits))
            )
        return
    var width = _width_for_symbol(symbol)
    var is_signed = _is_signed_symbol(symbol)
    for repeat in range(field.count):
        var bits = read_uint_bits_at(
            buffer,
            offset + repeat * width,
            width,
            byte_order,
            "unpack",
        )
        if is_signed:
            result.append(
                StructValue.from_int(_signed_from_bits(bits, width))
            )
        else:
            result.append(StructValue.from_uint(bits))


def _unpack_from_buffer(
    fields: List[FieldSpec],
    byte_order: Endian,
    buffer: Span[UInt8, _],
    start_offset: Int,
    total_size: Int,
) raises -> List[StructValue]:
    check_buffer_range(len(buffer), start_offset, total_size, "unpack")
    var result = List[StructValue]()
    for index in range(len(fields)):
        var field = fields[index]
        check_buffer_range(
            len(buffer),
            start_offset + field.offset,
            field.size,
            "unpack",
        )
        _unpack_field(
            field,
            byte_order,
            buffer,
            start_offset,
            result,
        )
    return result^


struct StructFormat(Deinitable, Copyable, Movable):
    """A parsed, reusable binary layout for one supported format string."""

    var original_format: String
    var byte_order: Endian
    var parsed_fields: List[FieldSpec]
    var total_size: Int

    def __init__(out self, format: String) raises:
        self.original_format = format
        self.byte_order = Endian.little
        self.parsed_fields = List[FieldSpec]()
        self.total_size = 0

        var bytes = format.as_bytes()
        var length = len(bytes)
        if length == 0:
            return

        var first = bytes[0]
        if _is_space(first):
            var all_space = True
            for index in range(length):
                if not _is_space(bytes[index]):
                    all_space = False
            if all_space:
                return
            raise _native_deferred_error()

        if first == UInt8(61):
            self.byte_order = Endian.native()
        elif first == UInt8(60):
            self.byte_order = Endian.little
        elif first == UInt8(62) or first == UInt8(33):
            self.byte_order = Endian.big
        else:
            raise _native_deferred_error()

        var position = 1
        var total = 0
        while position < length:
            while position < length and _is_space(bytes[position]):
                position += 1
            if position >= length:
                break

            var count: Int = 1
            var saw_digits = False
            var digits: UInt64 = 0
            while position < length and _is_digit(bytes[position]):
                saw_digits = True
                digits = _parse_digit(digits, bytes[position])
                position += 1
            if saw_digits:
                count = Int(digits)
                if position >= length:
                    raise Error(
                        "format: repeat count given without format specifier"
                    )
                if _is_space(bytes[position]):
                    raise Error(
                        "format: bad char in struct format at index "
                        + String(position)
                    )

            var symbol = bytes[position]
            if not _is_supported_symbol(symbol):
                if (
                    symbol == SYM_N
                    or symbol == SYM_CAP_N
                    or symbol == SYM_CAP_P
                ):
                    raise Error(
                        "format: native format code '"
                        + _symbol_text(symbol)
                        + "' is deferred"
                    )
                raise Error(
                    "format: bad char in struct format at index "
                    + String(position)
                    + " ("
                    + _symbol_text(symbol)
                    + ")"
                )
            position += 1

            var kind = _kind_for_symbol(symbol)
            var field_size: Int = count
            if not (
                symbol == SYM_X
                or symbol == SYM_C
                or symbol == SYM_S
                or symbol == SYM_P
            ):
                var width = _width_for_symbol(symbol)
                if count > INT_MAX // width:
                    raise Error("size: total struct size too long")
                field_size = count * width
            if field_size > INT_MAX - total:
                raise Error("size: total struct size too long")
            var field = FieldSpec(
                symbol, kind, count, total, field_size, 1
            )
            self.parsed_fields.append(field^)
            total += field_size

        self.total_size = total

    def __copyinit__(out self, other: Self):
        self.original_format = other.original_format
        self.byte_order = other.byte_order
        self.parsed_fields = List[FieldSpec](copy=other.parsed_fields)
        self.total_size = other.total_size

    def __moveinit__(out self, deinit other: Self):
        self.original_format = other.original_format^
        self.byte_order = other.byte_order
        self.parsed_fields = other.parsed_fields^
        self.total_size = other.total_size

    def __deinit__(deinit self):
        pass

    def format(self) -> String:
        return self.original_format

    def size(self) -> Int:
        return self.total_size

    def fields(self) -> List[FieldSpec]:
        return List[FieldSpec](copy=self.parsed_fields)

    def pack(self, values: Span[StructValue, _]) raises -> List[UInt8]:
        _validate_values(self.parsed_fields, values)
        if self.total_size > MAX_PACK_BYTES:
            raise Error(
                "size: pack output of "
                + String(self.total_size)
                + " bytes exceeds the supported allocation limit of "
                + String(MAX_PACK_BYTES)
            )
        var out = List[UInt8](capacity=self.total_size)
        if self.total_size > 0:
            out.resize(self.total_size, 0)
            var span = Span[mut=True](out)
            _pack_into_buffer(
                self.parsed_fields,
                self.byte_order,
                span,
                values,
                0,
            )
        return out^

    def pack_into(
        self,
        mut buffer: Span[mut=True, UInt8, _],
        offset: Int,
        values: Span[StructValue, _],
    ) raises:
        if offset < 0:
            raise Error(
                "offset: negative offset is not supported: " + String(offset)
            )
        if (
            offset > len(buffer)
            or self.total_size > len(buffer) - offset
        ):
            raise Error(
                "buffer: pack_into requires "
                + String(self.total_size)
                + " bytes at offset "
                + String(offset)
                + ", buffer has "
                + String(len(buffer))
                + " bytes"
            )
        _validate_values(self.parsed_fields, values)
        if self.total_size > 0:
            _pack_into_buffer(
                self.parsed_fields,
                self.byte_order,
                buffer,
                values,
                offset,
            )

    def unpack(
        self, buffer: Span[UInt8, _]
    ) raises -> List[StructValue]:
        if len(buffer) != self.total_size:
            raise Error(
                "buffer: unpack requires "
                + String(self.total_size)
                + " bytes, got "
                + String(len(buffer))
            )
        return _unpack_from_buffer(
            self.parsed_fields,
            self.byte_order,
            buffer,
            0,
            self.total_size,
        )

    def unpack_from(
        self, buffer: Span[UInt8, _], offset: Int = 0
    ) raises -> List[StructValue]:
        if offset < 0:
            raise Error(
                "offset: negative offset is not supported: " + String(offset)
            )
        if (
            offset > len(buffer)
            or self.total_size > len(buffer) - offset
        ):
            raise Error(
                "buffer: unpack_from requires "
                + String(self.total_size)
                + " bytes at offset "
                + String(offset)
                + ", buffer has "
                + String(len(buffer))
                + " bytes"
            )
        return _unpack_from_buffer(
            self.parsed_fields,
            self.byte_order,
            buffer,
            offset,
            self.total_size,
        )

    def iter_unpack(
        self, buffer: Span[UInt8, _]
    ) raises -> List[List[StructValue]]:
        if self.total_size == 0:
            raise Error(
                "buffer: cannot iteratively unpack with a struct of length 0"
            )
        if len(buffer) % self.total_size != 0:
            raise Error(
                "buffer: iterative unpacking requires a buffer of a multiple of "
                + String(self.total_size)
                + " bytes"
            )
        var count = len(buffer) // self.total_size
        var records = List[List[StructValue]](capacity=count)
        for index in range(count):
            var record = _unpack_from_buffer(
                self.parsed_fields,
                self.byte_order,
                buffer,
                index * self.total_size,
                self.total_size,
            )
            records.append(record^)
        return records^


def calcsize(format: String) raises -> Int:
    var parsed = StructFormat(format)
    return parsed.size()


def pack(format: String, values: Span[StructValue, _]) raises -> List[UInt8]:
    var parsed = StructFormat(format)
    var result = parsed.pack(values)
    return result^


def pack_into(
    format: String,
    mut buffer: Span[mut=True, UInt8, _],
    offset: Int,
    values: Span[StructValue, _],
) raises:
    var parsed = StructFormat(format)
    parsed.pack_into(buffer, offset, values)


def unpack(
    format: String, buffer: Span[UInt8, _]
) raises -> List[StructValue]:
    var parsed = StructFormat(format)
    var result = parsed.unpack(buffer)
    return result^


def unpack_from(
    format: String, buffer: Span[UInt8, _], offset: Int = 0
) raises -> List[StructValue]:
    var parsed = StructFormat(format)
    var result = parsed.unpack_from(buffer, offset)
    return result^


def iter_unpack(
    format: String, buffer: Span[UInt8, _]
) raises -> List[List[StructValue]]:
    var parsed = StructFormat(format)
    var result = parsed.iter_unpack(buffer)
    return result^
