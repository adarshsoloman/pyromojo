"""Shared constants, tags, rotation/endian helpers, and byte-count utilities."""

from std.collections import List


comptime MAX_OUTPUT_BYTES: Int = 1073741824

comptime BLAKE2B_MAX_DIGEST_SIZE: Int = 64
comptime BLAKE2B_MAX_KEY_SIZE: Int = 64
comptime BLAKE2B_SALT_SIZE: Int = 16
comptime BLAKE2B_PERSON_SIZE: Int = 16

comptime BLAKE2S_MAX_DIGEST_SIZE: Int = 32
comptime BLAKE2S_MAX_KEY_SIZE: Int = 32
comptime BLAKE2S_SALT_SIZE: Int = 8
comptime BLAKE2S_PERSON_SIZE: Int = 8

# Algorithm tags used by the unified Hash state.
comptime ALG_MD5: Int = 1
comptime ALG_SHA1: Int = 2
comptime ALG_SHA224: Int = 3
comptime ALG_SHA256: Int = 4
comptime ALG_SHA384: Int = 5
comptime ALG_SHA512: Int = 6
comptime ALG_SHA512_224: Int = 7
comptime ALG_SHA512_256: Int = 8
comptime ALG_SHA3_224: Int = 9
comptime ALG_SHA3_256: Int = 10
comptime ALG_SHA3_384: Int = 11
comptime ALG_SHA3_512: Int = 12
comptime ALG_SHAKE_128: Int = 13
comptime ALG_SHAKE_256: Int = 14
comptime ALG_BLAKE2B: Int = 15
comptime ALG_BLAKE2S: Int = 16


def rotl32(value: UInt32, count: Int) -> UInt32:
    if count == 0:
        return value
    var shift = UInt32(count)
    return (value << shift) | (value >> (UInt32(32) - shift))


def rotr32(value: UInt32, count: Int) -> UInt32:
    if count == 0:
        return value
    var shift = UInt32(count)
    return (value >> shift) | (value << (UInt32(32) - shift))


def rotl64(value: UInt64, count: Int) -> UInt64:
    if count == 0:
        return value
    var shift = UInt64(count)
    return (value << shift) | (value >> (UInt64(64) - shift))


def rotr64(value: UInt64, count: Int) -> UInt64:
    if count == 0:
        return value
    var shift = UInt64(count)
    return (value >> shift) | (value << (UInt64(64) - shift))


def add_byte_count(mut lo: UInt64, mut hi: UInt64, count: Int):
    var increment = UInt64(count)
    var new_lo = lo + increment
    if new_lo < lo:
        hi = hi + 1
    lo = new_lo


def make_u32_le(b0: UInt8, b1: UInt8, b2: UInt8, b3: UInt8) -> UInt32:
    return (
        UInt32(b0)
        | (UInt32(b1) << 8)
        | (UInt32(b2) << 16)
        | (UInt32(b3) << 24)
    )


def make_u32_be(b0: UInt8, b1: UInt8, b2: UInt8, b3: UInt8) -> UInt32:
    return (
        (UInt32(b0) << 24)
        | (UInt32(b1) << 16)
        | (UInt32(b2) << 8)
        | UInt32(b3)
    )


def make_u64_le(
    b0: UInt8,
    b1: UInt8,
    b2: UInt8,
    b3: UInt8,
    b4: UInt8,
    b5: UInt8,
    b6: UInt8,
    b7: UInt8,
) -> UInt64:
    return (
        UInt64(b0)
        | (UInt64(b1) << 8)
        | (UInt64(b2) << 16)
        | (UInt64(b3) << 24)
        | (UInt64(b4) << 32)
        | (UInt64(b5) << 40)
        | (UInt64(b6) << 48)
        | (UInt64(b7) << 56)
    )


def make_u64_be(
    b0: UInt8,
    b1: UInt8,
    b2: UInt8,
    b3: UInt8,
    b4: UInt8,
    b5: UInt8,
    b6: UInt8,
    b7: UInt8,
) -> UInt64:
    return (
        (UInt64(b0) << 56)
        | (UInt64(b1) << 48)
        | (UInt64(b2) << 40)
        | (UInt64(b3) << 32)
        | (UInt64(b4) << 24)
        | (UInt64(b5) << 16)
        | (UInt64(b6) << 8)
        | UInt64(b7)
    )


def append_u32_be(mut output: List[UInt8], value: UInt32):
    output.append(UInt8((value >> 24) & 0xFF))
    output.append(UInt8((value >> 16) & 0xFF))
    output.append(UInt8((value >> 8) & 0xFF))
    output.append(UInt8(value & 0xFF))


def append_u32_le(mut output: List[UInt8], value: UInt32):
    output.append(UInt8(value & 0xFF))
    output.append(UInt8((value >> 8) & 0xFF))
    output.append(UInt8((value >> 16) & 0xFF))
    output.append(UInt8((value >> 24) & 0xFF))


def append_u64_be(mut output: List[UInt8], value: UInt64):
    output.append(UInt8((value >> 56) & 0xFF))
    output.append(UInt8((value >> 48) & 0xFF))
    output.append(UInt8((value >> 40) & 0xFF))
    output.append(UInt8((value >> 32) & 0xFF))
    output.append(UInt8((value >> 24) & 0xFF))
    output.append(UInt8((value >> 16) & 0xFF))
    output.append(UInt8((value >> 8) & 0xFF))
    output.append(UInt8(value & 0xFF))


def append_u64_le(mut output: List[UInt8], value: UInt64):
    output.append(UInt8(value & 0xFF))
    output.append(UInt8((value >> 8) & 0xFF))
    output.append(UInt8((value >> 16) & 0xFF))
    output.append(UInt8((value >> 24) & 0xFF))
    output.append(UInt8((value >> 32) & 0xFF))
    output.append(UInt8((value >> 40) & 0xFF))
    output.append(UInt8((value >> 48) & 0xFF))
    output.append(UInt8((value >> 56) & 0xFF))
