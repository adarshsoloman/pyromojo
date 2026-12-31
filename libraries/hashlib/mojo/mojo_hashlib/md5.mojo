"""MD5 compression, incremental update, and finalization (RFC 1321)."""

from std.collections import List
from std.utils import StaticTuple

from mojo_hashlib.common import (
    add_byte_count,
    append_u32_le,
    make_u32_le,
    rotl32,
)
from mojo_hashlib.state import HashState


comptime MD5_T: StaticTuple[UInt32, 64] = StaticTuple[UInt32, 64](
    0xD76AA478, 0xE8C7B756, 0x242070DB, 0xC1BDCEEE,
    0xF57C0FAF, 0x4787C62A, 0xA8304613, 0xFD469501,
    0x698098D8, 0x8B44F7AF, 0xFFFF5BB1, 0x895CD7BE,
    0x6B901122, 0xFD987193, 0xA679438E, 0x49B40821,
    0xF61E2562, 0xC040B340, 0x265E5A51, 0xE9B6C7AA,
    0xD62F105D, 0x02441453, 0xD8A1E681, 0xE7D3FBC8,
    0x21E1CDE6, 0xC33707D6, 0xF4D50D87, 0x455A14ED,
    0xA9E3E905, 0xFCEFA3F8, 0x676F02D9, 0x8D2A4C8A,
    0xFFFA3942, 0x8771F681, 0x6D9D6122, 0xFDE5380C,
    0xA4BEEA44, 0x4BDECFA9, 0xF6BB4B60, 0xBEBFBC70,
    0x289B7EC6, 0xEAA127FA, 0xD4EF3085, 0x04881D05,
    0xD9D4D039, 0xE6DB99E5, 0x1FA27CF8, 0xC4AC5665,
    0xF4292244, 0x432AFF97, 0xAB9423A7, 0xFC93A039,
    0x655B59C3, 0x8F0CCC92, 0xFFEFF47D, 0x85845DD1,
    0x6FA87E4F, 0xFE2CE6E0, 0xA3014314, 0x4E0811A1,
    0xF7537E82, 0xBD3AF235, 0x2AD7D2BB, 0xEB86D391,
)

comptime MD5_SHIFTS: StaticTuple[UInt8, 64] = StaticTuple[UInt8, 64](
    7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22,
    5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20,
    4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
    6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21,
)


def md5_init(mut h: HashState):
    h.state32[0] = 0x67452301
    h.state32[1] = 0xEFCDAB89
    h.state32[2] = 0x98BADCFE
    h.state32[3] = 0x10325476
    h.buffer_len = 0
    h.total_len_lo = 0
    h.total_len_hi = 0


def md5_compress(mut h: HashState):
    var message = StaticTuple[UInt32, 16]()
    for index in range(16):
        var offset = index * 4
        message[index] = make_u32_le(
            h.buffer[offset],
            h.buffer[offset + 1],
            h.buffer[offset + 2],
            h.buffer[offset + 3],
        )

    var a = h.state32[0]
    var b = h.state32[1]
    var c = h.state32[2]
    var d = h.state32[3]

    for i in range(64):
        var f: UInt32
        var g: Int
        if i < 16:
            f = (b & c) | ((b ^ 0xFFFFFFFF) & d)
            g = i
        elif i < 32:
            f = (d & b) | ((d ^ 0xFFFFFFFF) & c)
            g = (5 * i + 1) % 16
        elif i < 48:
            f = b ^ c ^ d
            g = (3 * i + 5) % 16
        else:
            f = c ^ (b | (d ^ 0xFFFFFFFF))
            g = (7 * i) % 16
        var temp = d
        d = c
        c = b
        var sum = a + f + MD5_T[i] + message[g]
        b = b + rotl32(sum, Int(MD5_SHIFTS[i]))
        a = temp

    h.state32[0] = h.state32[0] + a
    h.state32[1] = h.state32[1] + b
    h.state32[2] = h.state32[2] + c
    h.state32[3] = h.state32[3] + d


def md5_update(mut h: HashState, data: Span[UInt8, _]):
    var offset = 0
    var size = len(data)
    add_byte_count(h.total_len_lo, h.total_len_hi, size)
    while offset < size:
        var space = 64 - h.buffer_len
        var take = size - offset
        if take > space:
            take = space
        for i in range(take):
            h.buffer[h.buffer_len + i] = data[offset + i]
        h.buffer_len += take
        offset += take
        if h.buffer_len == 64:
            md5_compress(h)
            h.buffer_len = 0


def md5_final(mut h: HashState) -> List[UInt8]:
    var bit_length = h.total_len_lo << 3
    h.buffer[h.buffer_len] = 128
    h.buffer_len += 1
    if h.buffer_len > 56:
        for i in range(h.buffer_len, 64):
            h.buffer[i] = 0
        md5_compress(h)
        h.buffer_len = 0
    for i in range(h.buffer_len, 56):
        h.buffer[i] = 0
    for i in range(8):
        h.buffer[56 + i] = UInt8((bit_length >> UInt64(8 * i)) & 0xFF)
    md5_compress(h)
    var output = List[UInt8](capacity=16)
    for i in range(4):
        append_u32_le(output, h.state32[i])
    return output^
