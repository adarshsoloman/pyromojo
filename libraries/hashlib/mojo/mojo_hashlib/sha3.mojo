"""Keccak-f[1600], SHA3-224/256/384/512, and SHAKE-128/256 (FIPS 202)."""

from std.collections import List
from std.utils import StaticTuple

from mojo_hashlib.common import rotl64
from mojo_hashlib.state import HashState


comptime KECCAK_RC: StaticTuple[UInt64, 24] = StaticTuple[UInt64, 24](
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
)

# Rotation offsets indexed by lane = x + 5*y.
comptime KECCAK_RHO: StaticTuple[UInt8, 25] = StaticTuple[UInt8, 25](
    0, 1, 62, 28, 27,
    36, 44, 6, 55, 20,
    3, 10, 43, 25, 39,
    41, 45, 15, 21, 8,
    18, 2, 61, 56, 14,
)

comptime ALL_ONES_64: UInt64 = 0xFFFFFFFFFFFFFFFF


def sha3_init(mut h: HashState):
    for i in range(25):
        h.state64[i] = 0
    h.buffer_len = 0
    h.total_len_lo = 0
    h.total_len_hi = 0


def _keccak_f(mut h: HashState):
    for round_index in range(24):
        var c = StaticTuple[UInt64, 5]()
        for x in range(5):
            c[x] = (
                h.state64[x]
                ^ h.state64[x + 5]
                ^ h.state64[x + 10]
                ^ h.state64[x + 15]
                ^ h.state64[x + 20]
            )
        for x in range(5):
            var d = c[(x + 4) % 5] ^ rotl64(c[(x + 1) % 5], 1)
            for y in range(5):
                var index = x + 5 * y
                h.state64[index] = h.state64[index] ^ d

        var b = StaticTuple[UInt64, 25]()
        for x in range(5):
            for y in range(5):
                var source = x + 5 * y
                var dest_x = y
                var dest_y = (2 * x + 3 * y) % 5
                b[dest_x + 5 * dest_y] = rotl64(
                    h.state64[source], Int(KECCAK_RHO[source])
                )

        for x in range(5):
            for y in range(5):
                var index = x + 5 * y
                var b1 = b[((x + 1) % 5) + 5 * y]
                var b2 = b[((x + 2) % 5) + 5 * y]
                h.state64[index] = b[index] ^ ((b1 ^ ALL_ONES_64) & b2)

        h.state64[0] = h.state64[0] ^ KECCAK_RC[round_index]


def _sha3_absorb_block(mut h: HashState):
    var rate = h.block_size
    for index in range(rate):
        var lane = index // 8
        var shift = UInt64((index % 8) * 8)
        h.state64[lane] = h.state64[lane] ^ (UInt64(h.buffer[index]) << shift)
    _keccak_f(h)


def sha3_update(mut h: HashState, data: Span[UInt8, _]):
    var offset = 0
    var size = len(data)
    var rate = h.block_size
    while offset < size:
        var space = rate - h.buffer_len
        var take = size - offset
        if take > space:
            take = space
        for i in range(take):
            h.buffer[h.buffer_len + i] = data[offset + i]
        h.buffer_len += take
        offset += take
        if h.buffer_len == rate:
            _sha3_absorb_block(h)
            h.buffer_len = 0


def sha3_final(mut h: HashState, output_length: Int) -> List[UInt8]:
    var rate = h.block_size
    var suffix: UInt8 = 31 if h.is_xof else 6
    for i in range(h.buffer_len, rate):
        h.buffer[i] = 0
    h.buffer[h.buffer_len] = h.buffer[h.buffer_len] ^ suffix
    h.buffer[rate - 1] = h.buffer[rate - 1] ^ 128
    _sha3_absorb_block(h)

    var output = List[UInt8](capacity=output_length)
    var produced = 0
    while produced < output_length:
        var remaining = output_length - produced
        var take = rate
        if remaining < take:
            take = remaining
        for i in range(take):
            var lane = h.state64[i // 8]
            var shift = UInt64((i % 8) * 8)
            output.append(UInt8((lane >> shift) & 0xFF))
        produced += take
        if produced < output_length:
            _keccak_f(h)
    return output^
