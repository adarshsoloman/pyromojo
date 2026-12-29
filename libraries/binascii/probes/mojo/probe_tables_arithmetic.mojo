"""Phase 1 feasibility probe: lookup tables and CRC-style arithmetic."""

from std.collections import List
from std.utils import StaticTuple

comptime SMALL_TABLE: StaticTuple[UInt8, 8] = StaticTuple[UInt8, 8](
    48, 49, 50, 51, 52, 53, 54, 55
)
comptime CRC32_POLY: UInt32 = 0xEDB88320
comptime CRC32_MASK: UInt32 = 0xFFFFFFFF
comptime CRC_HQX_POLY: UInt16 = 0x1021
comptime CRC_HQX_MASK: UInt16 = 0xFFFF


def build_crc32_table() -> List[UInt32]:
    var table = List[UInt32](capacity=256)
    for index in range(256):
        var value = UInt32(index)
        for _ in range(8):
            if (value & 1) != 0:
                value = (value >> 1) ^ CRC32_POLY
            else:
                value = value >> 1
        table.append(value)
    return table^


def crc32_span(data: Span[UInt8, _], table: Span[UInt32, _]) -> UInt32:
    var crc: UInt32 = CRC32_MASK
    for byte in data:
        var index = Int((crc ^ UInt32(byte)) & UInt32(0xFF))
        crc = (crc >> 8) ^ table[index]
    return crc ^ CRC32_MASK


def crc_hqx_span(data: Span[UInt8, _], initial: UInt16) -> UInt16:
    var crc: UInt16 = initial & CRC_HQX_MASK
    for byte in data:
        crc = UInt16(crc ^ (UInt16(byte) << 8))
        for _ in range(8):
            if (crc & 0x8000) != 0:
                crc = UInt16((crc << 1) ^ CRC_HQX_POLY)
            else:
                crc = UInt16(crc << 1)
    return crc & CRC_HQX_MASK


def main() raises:
    var runtime_index = 3
    print("static_table_3:", Int(SMALL_TABLE[runtime_index]))
    var table = build_crc32_table()
    print(
        "crc32_table_0_1_255:",
        table[0],
        table[1],
        table[255],
    )
    var bytes = List[UInt8](capacity=9)
    for byte in "123456789".as_bytes():
        bytes.append(byte)
    print("crc32_123456789:", crc32_span(Span(bytes), Span(table)))
    print("crc_hqx_123456789_0:", Int(crc_hqx_span(Span(bytes), 0)))
    print("crc_hqx_123456789_ffff:", Int(crc_hqx_span(Span(bytes), 0xFFFF)))
    print("crc32_empty:", crc32_span(Span(List[UInt8]()), Span(table)))
