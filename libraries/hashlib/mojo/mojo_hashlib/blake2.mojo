"""BLAKE2b and BLAKE2s parameters, compression, update, and finalization."""

from std.collections import List
from std.utils import StaticTuple

from mojo_hashlib.common import (
    ALG_BLAKE2B,
    ALG_BLAKE2S,
    BLAKE2B_MAX_DIGEST_SIZE,
    BLAKE2B_MAX_KEY_SIZE,
    BLAKE2B_PERSON_SIZE,
    BLAKE2B_SALT_SIZE,
    BLAKE2S_MAX_DIGEST_SIZE,
    BLAKE2S_MAX_KEY_SIZE,
    BLAKE2S_PERSON_SIZE,
    BLAKE2S_SALT_SIZE,
    add_byte_count,
    append_u32_le,
    append_u64_le,
    make_u32_le,
    make_u64_le,
    rotr32,
    rotr64,
)
from mojo_hashlib.state import HashState


struct Blake2bOptions:
    """Typed BLAKE2b constructor options mirroring CPython parameter ranges."""

    var digest_size: Int
    var key: List[UInt8]
    var salt: List[UInt8]
    var person: List[UInt8]
    var fanout: Int
    var depth: Int
    var leaf_size: Int
    var node_offset: UInt64
    var node_depth: Int
    var inner_size: Int
    var last_node: Bool

    def __init__(out self):
        self.digest_size = 64
        self.key = List[UInt8]()
        self.salt = List[UInt8]()
        self.person = List[UInt8]()
        self.fanout = 1
        self.depth = 1
        self.leaf_size = 0
        self.node_offset = 0
        self.node_depth = 0
        self.inner_size = 0
        self.last_node = False

    def set_key(mut self, value: Span[UInt8, _]):
        self.key = List[UInt8](capacity=len(value))
        for byte in value:
            self.key.append(byte)

    def set_salt(mut self, value: Span[UInt8, _]):
        self.salt = List[UInt8](capacity=len(value))
        for byte in value:
            self.salt.append(byte)

    def set_person(mut self, value: Span[UInt8, _]):
        self.person = List[UInt8](capacity=len(value))
        for byte in value:
            self.person.append(byte)


struct Blake2sOptions:
    """Typed BLAKE2s constructor options mirroring CPython parameter ranges."""

    var digest_size: Int
    var key: List[UInt8]
    var salt: List[UInt8]
    var person: List[UInt8]
    var fanout: Int
    var depth: Int
    var leaf_size: Int
    var node_offset: UInt64
    var node_depth: Int
    var inner_size: Int
    var last_node: Bool

    def __init__(out self):
        self.digest_size = 32
        self.key = List[UInt8]()
        self.salt = List[UInt8]()
        self.person = List[UInt8]()
        self.fanout = 1
        self.depth = 1
        self.leaf_size = 0
        self.node_offset = 0
        self.node_depth = 0
        self.inner_size = 0
        self.last_node = False

    def set_key(mut self, value: Span[UInt8, _]):
        self.key = List[UInt8](capacity=len(value))
        for byte in value:
            self.key.append(byte)

    def set_salt(mut self, value: Span[UInt8, _]):
        self.salt = List[UInt8](capacity=len(value))
        for byte in value:
            self.salt.append(byte)

    def set_person(mut self, value: Span[UInt8, _]):
        self.person = List[UInt8](capacity=len(value))
        for byte in value:
            self.person.append(byte)


comptime BLAKE2B_IV: StaticTuple[UInt64, 8] = StaticTuple[UInt64, 8](
    0x6A09E667F3BCC908, 0xBB67AE8584CAA73B, 0x3C6EF372FE94F82B, 0xA54FF53A5F1D36F1,
    0x510E527FADE682D1, 0x9B05688C2B3E6C1F, 0x1F83D9ABFB41BD6B, 0x5BE0CD19137E2179,
)

comptime BLAKE2S_IV: StaticTuple[UInt32, 8] = StaticTuple[UInt32, 8](
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
)

comptime BLAKE2_SIGMA: StaticTuple[UInt8, 192] = StaticTuple[UInt8, 192](
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
    14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3,
    11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4,
    7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8,
    9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13,
    2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9,
    12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11,
    13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10,
    6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5,
    10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0,
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
    14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3,
)

comptime ALL_ONES_64: UInt64 = 0xFFFFFFFFFFFFFFFF
comptime ALL_ONES_32: UInt32 = 0xFFFFFFFF


def validate_blake2b(options: Blake2bOptions) raises:
    if options.digest_size > 2147483647:
        raise Error("overflow: digest_size is too large")
    if options.digest_size < 1 or options.digest_size > BLAKE2B_MAX_DIGEST_SIZE:
        raise Error("value: digest_size must be between 1 and 64 bytes")
    if len(options.key) > BLAKE2B_MAX_KEY_SIZE:
        raise Error("value: maximum key length is 64 bytes")
    if len(options.salt) > BLAKE2B_SALT_SIZE:
        raise Error("value: maximum salt length is 16 bytes")
    if len(options.person) > BLAKE2B_PERSON_SIZE:
        raise Error("value: maximum person length is 16 bytes")
    if options.fanout < 0 or options.fanout > 255:
        raise Error("value: fanout must be between 0 and 255")
    if options.depth < 1 or options.depth > 255:
        raise Error("value: depth must be between 1 and 255")
    if options.leaf_size < 0:
        raise Error("value: leaf_size must be non-negative")
    if options.leaf_size > 4294967295:
        raise Error("overflow: leaf_size is too large")
    if options.node_depth < 0 or options.node_depth > 255:
        raise Error("value: node_depth must be between 0 and 255")
    if options.inner_size < 0 or options.inner_size > BLAKE2B_MAX_DIGEST_SIZE:
        raise Error("value: inner_size must be between 0 and 64")


def validate_blake2s(options: Blake2sOptions) raises:
    if options.digest_size > 2147483647:
        raise Error("overflow: digest_size is too large")
    if options.digest_size < 1 or options.digest_size > BLAKE2S_MAX_DIGEST_SIZE:
        raise Error("value: digest_size must be between 1 and 32 bytes")
    if len(options.key) > BLAKE2S_MAX_KEY_SIZE:
        raise Error("value: maximum key length is 32 bytes")
    if len(options.salt) > BLAKE2S_SALT_SIZE:
        raise Error("value: maximum salt length is 8 bytes")
    if len(options.person) > BLAKE2S_PERSON_SIZE:
        raise Error("value: maximum person length is 8 bytes")
    if options.fanout < 0 or options.fanout > 255:
        raise Error("value: fanout must be between 0 and 255")
    if options.depth < 1 or options.depth > 255:
        raise Error("value: depth must be between 1 and 255")
    if options.leaf_size < 0:
        raise Error("value: leaf_size must be non-negative")
    if options.leaf_size > 4294967295:
        raise Error("overflow: leaf_size is too large")
    if options.node_offset > 281474976710655:
        raise Error("overflow: node_offset is too large")
    if options.node_depth < 0 or options.node_depth > 255:
        raise Error("value: node_depth must be between 0 and 255")
    if options.inner_size < 0 or options.inner_size > BLAKE2S_MAX_DIGEST_SIZE:
        raise Error("value: inner_size must be between 0 and 32")


def _bytes_word_le(data: List[UInt8], offset: Int, width: Int) -> UInt64:
    var value: UInt64 = 0
    for index in range(width):
        var position = offset + index
        if position < len(data):
            value = value | (UInt64(data[position]) << UInt64(8 * index))
    return value


def _blake2b_init_unchecked(mut h: HashState, options: Blake2bOptions):
    h.digest_size = options.digest_size
    h.blake2_last_node = options.last_node
    h.buffer_len = 0
    h.total_len_lo = 0
    h.total_len_hi = 0
    h.state64[0] = BLAKE2B_IV[0] ^ (
        UInt64(options.digest_size & 0xFF)
        | (UInt64(len(options.key) & 0xFF) << 8)
        | (UInt64(options.fanout & 0xFF) << 16)
        | (UInt64(options.depth & 0xFF) << 24)
        | (UInt64(options.leaf_size & 0xFFFFFFFF) << 32)
    )
    h.state64[1] = BLAKE2B_IV[1] ^ options.node_offset
    h.state64[2] = BLAKE2B_IV[2] ^ (
        UInt64(options.node_depth & 0xFF)
        | (UInt64(options.inner_size & 0xFF) << 8)
    )
    h.state64[3] = BLAKE2B_IV[3]
    h.state64[4] = BLAKE2B_IV[4] ^ _bytes_word_le(options.salt, 0, 8)
    h.state64[5] = BLAKE2B_IV[5] ^ _bytes_word_le(options.salt, 8, 8)
    h.state64[6] = BLAKE2B_IV[6] ^ _bytes_word_le(options.person, 0, 8)
    h.state64[7] = BLAKE2B_IV[7] ^ _bytes_word_le(options.person, 8, 8)
    for i in range(128):
        h.buffer[i] = 0
    h.buffer_len = 0
    if len(options.key) > 0:
        for i in range(len(options.key)):
            h.buffer[i] = options.key[i]
        h.buffer_len = 128


def blake2b_init(mut h: HashState, options: Blake2bOptions) raises:
    validate_blake2b(options)
    _blake2b_init_unchecked(h, options)


def blake2b_init_default(mut h: HashState):
    var options = Blake2bOptions()
    _blake2b_init_unchecked(h, options)


def _blake2s_init_unchecked(mut h: HashState, options: Blake2sOptions):
    h.digest_size = options.digest_size
    h.blake2_last_node = options.last_node
    h.buffer_len = 0
    h.total_len_lo = 0
    h.total_len_hi = 0
    h.state32[0] = BLAKE2S_IV[0] ^ (
        UInt32(options.digest_size & 0xFF)
        | (UInt32(len(options.key) & 0xFF) << 8)
        | (UInt32(options.fanout & 0xFF) << 16)
        | (UInt32(options.depth & 0xFF) << 24)
    )
    h.state32[1] = BLAKE2S_IV[1] ^ UInt32(options.leaf_size & 0xFFFFFFFF)
    h.state32[2] = BLAKE2S_IV[2] ^ UInt32(options.node_offset & 0xFFFFFFFF)
    h.state32[3] = BLAKE2S_IV[3] ^ (
        UInt32((options.node_offset >> 32) & 0xFFFF)
        | (UInt32(options.node_depth & 0xFF) << 16)
        | (UInt32(options.inner_size & 0xFF) << 24)
    )
    h.state32[4] = BLAKE2S_IV[4] ^ UInt32(_bytes_word_le(options.salt, 0, 4))
    h.state32[5] = BLAKE2S_IV[5] ^ UInt32(_bytes_word_le(options.salt, 4, 4))
    h.state32[6] = BLAKE2S_IV[6] ^ UInt32(_bytes_word_le(options.person, 0, 4))
    h.state32[7] = BLAKE2S_IV[7] ^ UInt32(_bytes_word_le(options.person, 4, 4))
    for i in range(64):
        h.buffer[i] = 0
    h.buffer_len = 0
    if len(options.key) > 0:
        for i in range(len(options.key)):
            h.buffer[i] = options.key[i]
        h.buffer_len = 64


def blake2s_init(mut h: HashState, options: Blake2sOptions) raises:
    validate_blake2s(options)
    _blake2s_init_unchecked(h, options)


def blake2s_init_default(mut h: HashState):
    var options = Blake2sOptions()
    _blake2s_init_unchecked(h, options)


def _blake2b_g(
    mut v: StaticTuple[UInt64, 16],
    ai: Int,
    bi: Int,
    ci: Int,
    di: Int,
    x: UInt64,
    y: UInt64,
):
    v[ai] = v[ai] + v[bi] + x
    v[di] = rotr64(v[di] ^ v[ai], 32)
    v[ci] = v[ci] + v[di]
    v[bi] = rotr64(v[bi] ^ v[ci], 24)
    v[ai] = v[ai] + v[bi] + y
    v[di] = rotr64(v[di] ^ v[ai], 16)
    v[ci] = v[ci] + v[di]
    v[bi] = rotr64(v[bi] ^ v[ci], 63)


def _blake2s_g(
    mut v: StaticTuple[UInt32, 16],
    ai: Int,
    bi: Int,
    ci: Int,
    di: Int,
    x: UInt32,
    y: UInt32,
):
    v[ai] = v[ai] + v[bi] + x
    v[di] = rotr32(v[di] ^ v[ai], 16)
    v[ci] = v[ci] + v[di]
    v[bi] = rotr32(v[bi] ^ v[ci], 12)
    v[ai] = v[ai] + v[bi] + y
    v[di] = rotr32(v[di] ^ v[ai], 8)
    v[ci] = v[ci] + v[di]
    v[bi] = rotr32(v[bi] ^ v[ci], 7)


def _blake2b_compress(mut h: HashState, final: Bool):
    var message = StaticTuple[UInt64, 16]()
    for index in range(16):
        var offset = index * 8
        message[index] = make_u64_le(
            h.buffer[offset],
            h.buffer[offset + 1],
            h.buffer[offset + 2],
            h.buffer[offset + 3],
            h.buffer[offset + 4],
            h.buffer[offset + 5],
            h.buffer[offset + 6],
            h.buffer[offset + 7],
        )
    var v = StaticTuple[UInt64, 16]()
    for index in range(8):
        v[index] = h.state64[index]
        v[index + 8] = BLAKE2B_IV[index]
    v[12] = v[12] ^ h.total_len_lo
    v[13] = v[13] ^ h.total_len_hi
    if final:
        v[14] = v[14] ^ ALL_ONES_64
        if h.blake2_last_node:
            v[15] = v[15] ^ ALL_ONES_64
    for round_index in range(12):
        var base = round_index * 16
        for i in range(4):
            var x = message[Int(BLAKE2_SIGMA[base + 2 * i])]
            var y = message[Int(BLAKE2_SIGMA[base + 2 * i + 1])]
            _blake2b_g(v, i, i + 4, i + 8, i + 12, x, y)
        for i in range(4):
            var x = message[Int(BLAKE2_SIGMA[base + 8 + 2 * i])]
            var y = message[Int(BLAKE2_SIGMA[base + 9 + 2 * i])]
            _blake2b_g(
                v,
                i,
                4 + (i + 1) % 4,
                8 + (i + 2) % 4,
                12 + (i + 3) % 4,
                x,
                y,
            )
    for index in range(8):
        h.state64[index] = h.state64[index] ^ v[index] ^ v[index + 8]


def _blake2s_compress(mut h: HashState, final: Bool):
    var message = StaticTuple[UInt32, 16]()
    for index in range(16):
        var offset = index * 4
        message[index] = make_u32_le(
            h.buffer[offset],
            h.buffer[offset + 1],
            h.buffer[offset + 2],
            h.buffer[offset + 3],
        )
    var v = StaticTuple[UInt32, 16]()
    for index in range(8):
        v[index] = h.state32[index]
        v[index + 8] = BLAKE2S_IV[index]
    v[12] = v[12] ^ UInt32(h.total_len_lo & 0xFFFFFFFF)
    v[13] = v[13] ^ UInt32((h.total_len_lo >> 32) & 0xFFFFFFFF)
    if final:
        v[14] = v[14] ^ ALL_ONES_32
        if h.blake2_last_node:
            v[15] = v[15] ^ ALL_ONES_32
    for round_index in range(10):
        var base = round_index * 16
        for i in range(4):
            var x = message[Int(BLAKE2_SIGMA[base + 2 * i])]
            var y = message[Int(BLAKE2_SIGMA[base + 2 * i + 1])]
            _blake2s_g(v, i, i + 4, i + 8, i + 12, x, y)
        for i in range(4):
            var x = message[Int(BLAKE2_SIGMA[base + 8 + 2 * i])]
            var y = message[Int(BLAKE2_SIGMA[base + 9 + 2 * i])]
            _blake2s_g(
                v,
                i,
                4 + (i + 1) % 4,
                8 + (i + 2) % 4,
                12 + (i + 3) % 4,
                x,
                y,
            )
    for index in range(8):
        h.state32[index] = h.state32[index] ^ v[index] ^ v[index + 8]


def _blake2_compress(mut h: HashState, final: Bool):
    if h.algorithm == ALG_BLAKE2B:
        _blake2b_compress(h, final)
    else:
        _blake2s_compress(h, final)


def blake2_update(mut h: HashState, data: Span[UInt8, _]):
    var size = len(data)
    if size == 0:
        return
    var offset = 0
    var block = h.block_size
    var key_block_pending = h.buffer_len == block
    if h.buffer_len + size > block:
        var left = h.buffer_len
        var fill = block - left
        for i in range(fill):
            h.buffer[left + i] = data[i]
        offset = fill
        add_byte_count(h.total_len_lo, h.total_len_hi, block)
        _blake2_compress(h, False)
        if key_block_pending:
            for i in range(block):
                h.buffer[i] = 0
        h.buffer_len = 0
        while size - offset > block:
            for i in range(block):
                h.buffer[i] = data[offset + i]
            offset += block
            add_byte_count(h.total_len_lo, h.total_len_hi, block)
            _blake2_compress(h, False)
    var remaining = size - offset
    for i in range(remaining):
        h.buffer[h.buffer_len + i] = data[offset + i]
    h.buffer_len += remaining


def blake2_final(mut h: HashState) -> List[UInt8]:
    add_byte_count(h.total_len_lo, h.total_len_hi, h.buffer_len)
    for i in range(h.buffer_len, h.block_size):
        h.buffer[i] = 0
    _blake2_compress(h, True)
    for i in range(h.block_size):
        h.buffer[i] = 0
    var output = List[UInt8](capacity=h.digest_size)
    if h.algorithm == ALG_BLAKE2B:
        var full_words = h.digest_size // 8
        for i in range(full_words):
            append_u64_le(output, h.state64[i])
        var tail = h.digest_size % 8
        if tail > 0:
            var word = h.state64[full_words]
            for i in range(tail):
                output.append(UInt8((word >> UInt64(8 * i)) & 0xFF))
    else:
        var full_words = h.digest_size // 4
        for i in range(full_words):
            append_u32_le(output, h.state32[i])
        var tail = h.digest_size % 4
        if tail > 0:
            var word = h.state32[full_words]
            for i in range(tail):
                output.append(UInt8((word >> UInt32(8 * i)) & 0xFF))
    return output^
