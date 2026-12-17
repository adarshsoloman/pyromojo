"""Flat tagged value model used by the format compatibility layer."""

from std.collections import List


comptime SV_INT: UInt8 = 0
comptime SV_UINT: UInt8 = 1
comptime SV_FLOAT: UInt8 = 2
comptime SV_BOOL: UInt8 = 3
comptime SV_BYTES: UInt8 = 4


struct StructValue(Deinitable, Copyable, Movable):
    """A single dynamic value: signed/unsigned integer, float, bool, or bytes."""

    var kind: UInt8
    var int_bits: UInt64
    var uint_value: UInt64
    var float_value: Float64
    var bool_value: Bool
    var bytes_value: List[UInt8]

    def __init__(out self):
        self.kind = SV_INT
        self.int_bits = 0
        self.uint_value = 0
        self.float_value = 0.0
        self.bool_value = False
        self.bytes_value = List[UInt8]()

    def __copyinit__(out self, other: Self):
        self.kind = other.kind
        self.int_bits = other.int_bits
        self.uint_value = other.uint_value
        self.float_value = other.float_value
        self.bool_value = other.bool_value
        self.bytes_value = List[UInt8](copy=other.bytes_value)

    def __moveinit__(out self, deinit other: Self):
        self.kind = other.kind
        self.int_bits = other.int_bits
        self.uint_value = other.uint_value
        self.float_value = other.float_value
        self.bool_value = other.bool_value
        self.bytes_value = other.bytes_value^

    def __deinit__(deinit self):
        pass

    @staticmethod
    def from_int(value: Int64) -> Self:
        var result = Self()
        result.kind = SV_INT
        result.int_bits = UInt64(value.to_bits())
        return result^

    @staticmethod
    def from_uint(value: UInt64) -> Self:
        var result = Self()
        result.kind = SV_UINT
        result.uint_value = value
        return result^

    @staticmethod
    def from_float(value: Float64) -> Self:
        var result = Self()
        result.kind = SV_FLOAT
        result.float_value = value
        return result^

    @staticmethod
    def from_bool(value: Bool) -> Self:
        var result = Self()
        result.kind = SV_BOOL
        result.bool_value = value
        return result^

    @staticmethod
    def from_bytes(value: Span[UInt8, _]) -> Self:
        var result = Self()
        result.kind = SV_BYTES
        result.bytes_value = List[UInt8](capacity=len(value))
        for byte in value:
            result.bytes_value.append(byte)
        return result^

    def as_int(self) raises -> Int64:
        if self.kind != SV_INT:
            raise Error(
                "value: expected signed integer value, got kind "
                + String(Int(self.kind))
            )
        return Int64(from_bits=self.int_bits)

    def as_uint(self) raises -> UInt64:
        if self.kind != SV_UINT:
            raise Error(
                "value: expected unsigned integer value, got kind "
                + String(Int(self.kind))
            )
        return self.uint_value

    def as_float(self) raises -> Float64:
        if self.kind != SV_FLOAT:
            raise Error(
                "value: expected float value, got kind "
                + String(Int(self.kind))
            )
        return self.float_value

    def as_bool(self) raises -> Bool:
        if self.kind != SV_BOOL:
            raise Error(
                "value: expected boolean value, got kind "
                + String(Int(self.kind))
            )
        return self.bool_value

    def as_bytes(self) raises -> List[UInt8]:
        if self.kind != SV_BYTES:
            raise Error(
                "value: expected bytes value, got kind "
                + String(Int(self.kind))
            )
        return List[UInt8](copy=self.bytes_value)
