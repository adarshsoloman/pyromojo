"""SHA-1 compression, incremental update, and finalization (FIPS 180-4)."""

from std.collections import List
from std.utils import StaticTuple

from mojo_hashlib.common import (
    add_byte_count,
    append_u32_be,
    make_u32_be,
    rotl32,
)
from mojo_hashlib.state import HashState


def sha1_init(mut h: HashState):
    h.state32[0] = 0x67452301
    h.state32[1] = 0xEFCDAB89
    h.state32[2] = 0x98BADCFE
    h.state32[3] = 0x10325476
    h.state32[4] = 0xC3D2E1F0
    h.buffer_len = 0
    h.total_len_lo = 0
    h.total_len_hi = 0


def sha1_compress(mut h: HashState):
    var schedule = StaticTuple[UInt32, 80]()
    for index in range(16):
        var offset = index * 4
        schedule[index] = make_u32_be(
            h.buffer[offset],
            h.buffer[offset + 1],
            h.buffer[offset + 2],
            h.buffer[offset + 3],
        )
    for index in range(16, 80):
        schedule[index] = rotl32(
            schedule[index - 3]
            ^ schedule[index - 8]
            ^ schedule[index - 14]
            ^ schedule[index - 16],
            1,
        )

    var a = h.state32[0]
    var b = h.state32[1]
    var c = h.state32[2]
    var d = h.state32[3]
    var e = h.state32[4]

    for index in range(80):
        var f: UInt32
        var k: UInt32
        if index < 20:
            f = (b & c) | ((b ^ 0xFFFFFFFF) & d)
            k = 0x5A827999
        elif index < 40:
            f = b ^ c ^ d
            k = 0x6ED9EBA1
        elif index < 60:
            f = (b & c) | (b & d) | (c & d)
            k = 0x8F1BBCDC
        else:
            f = b ^ c ^ d
            k = 0xCA62C1D6
        var temp = rotl32(a, 5) + f + e + k + schedule[index]
        e = d
        d = c
        c = rotl32(b, 30)
        b = a
        a = temp

    h.state32[0] = h.state32[0] + a
    h.state32[1] = h.state32[1] + b
    h.state32[2] = h.state32[2] + c
    h.state32[3] = h.state32[3] + d
    h.state32[4] = h.state32[4] + e


def sha1_update(mut h: HashState, data: Span[UInt8, _]):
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
            sha1_compress(h)
            h.buffer_len = 0


def sha1_final(mut h: HashState) -> List[UInt8]:
    var bit_length = h.total_len_lo << 3
    h.buffer[h.buffer_len] = 128
    h.buffer_len += 1
    if h.buffer_len > 56:
        for i in range(h.buffer_len, 64):
            h.buffer[i] = 0
        sha1_compress(h)
        h.buffer_len = 0
    for i in range(h.buffer_len, 56):
        h.buffer[i] = 0
    for i in range(8):
        h.buffer[56 + i] = UInt8((bit_length >> UInt64(56 - 8 * i)) & 0xFF)
    sha1_compress(h)
    var output = List[UInt8](capacity=20)
    for i in range(5):
        append_u32_be(output, h.state32[i])
    return output^
