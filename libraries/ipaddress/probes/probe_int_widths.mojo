"""Probe Mojo 1.2.0 integer widths, masks, shifts and conversions for IPv4/IPv6."""


def shr128(value: UInt128, count: Int) -> UInt128:
    """Guarded right shift: shifts by >= 128 bits are undefined/unstable."""
    if count <= 0:
        return value
    if count >= 128:
        return UInt128(0)
    return value >> UInt128(count)


def main():
    var u8 = UInt8(255)
    var u16 = UInt16(65535)
    var u32 = UInt32(4294967295)
    var u64 = UInt64(18446744073709551615)
    var u128 = UInt128(340282366920938463463374607431768211455)

    # 128-bit arithmetic, shifts, masks.
    var max128 = UInt128(0)
    max128 = ~max128
    var shifted = u128 >> 120
    var mask64 = (UInt128(1) << 64) - 1
    var masked = u128 & mask64
    var high = u128 >> 64
    var low = u128 & mask64
    var rebuilt = (high << 64) | low

    # Conversions across widths.
    var from64 = UInt128(u64)
    var from128_lo = UInt64(masked)
    var from128_hi = UInt64(high)
    var to32 = UInt32(from128_lo)
    var to8 = UInt8(UInt32(UInt8(200)))

    # Comparisons and bitwise-and classification masks.
    var and_not = u128 & (~u128)
    var or_op = (UInt128(1) << 32) | (UInt128(1) << 31)

    print(
        "u8:", u8,
        "u16:", u16,
        "u32:", u32,
        "u64:", u64,
    )
    print(
        "u128_max:", u128,
        "not_u128_eq_zero:", max128 == 0,
        "shifted_120:", shifted,
    )
    print(
        "mask64:", mask64,
        "high:", high,
        "low:", low,
        "rebuilt_eq:", rebuilt == u128,
    )
    print(
        "from64:", from64,
        "from128_lo:", from128_lo,
        "from128_hi:", from128_hi,
        "to32:", to32,
        "to8:", to8,
    )
    print(
        "and_not_seq:", and_not == 0,
    )
    print(
        "or_op:", or_op,
    )
    # Shift by 127 and by 64 are well-defined; >= width must be guarded
    # because unguarded `u128 >> UInt128(128)` is not zero and was observed
    # to vary between runs.
    var sh = UInt128(127)
    print("mask_127:", u128 >> sh)
    var shift64 = UInt128(64)
    print("shift64:", u128 >> shift64)
    print(
        "guarded_shift128:",
        shr128(u128, 128),
        "guarded_shift127:",
        shr128(u128, 127),
        "guarded_shift64:",
        shr128(u128, 64),
    )
    # Wrapping multiply used for address math.
    var product = UInt128(0xFFFF) * UInt128(0xFFFF)
    print("product:", product)
    # Maximum IPv6 value formatting.
    print("u128_zero:", UInt128(0), "u128_one:", UInt128(1))
    # UInt256 covers 2**128 address counts (IPv6 /0) that UInt128 cannot.
    var count_u256 = UInt256(1) << UInt256(128)
    print("u256_two_pow_128:", count_u256)
    print("u128_two_pow_96:", UInt128(1) << UInt128(96))
    # UInt128 from string? (probe whether parse helpers exist)
    var parsed = UInt128(123456789012345678901234567890)
    print("parsed_literal:", parsed)
