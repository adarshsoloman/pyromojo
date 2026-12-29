"""Native CRC-32 and CRC-HQX checksum tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal

from mojo_binascii import crc32, crc_hqx

from test_support import ascii_bytes, sequence_bytes


def test_crc32_vectors_and_ranges() raises:
    var empty = List[UInt8]()
    assert_equal(crc32(Span(empty)), 0)
    assert_equal(crc32(Span(empty), UInt32(1)), 1)
    assert_equal(crc32(Span(empty), UInt32(0xFFFFFFFF)), 0xFFFFFFFF)

    var abc = ascii_bytes("abc")
    assert_equal(crc32(Span(abc)), 891568578)
    assert_equal(crc32(Span(abc), UInt32(1)), 887499765)

    var check = ascii_bytes("123456789")
    assert_equal(crc32(Span(check)), 3421780262)
    assert_equal(crc32(Span(check), UInt32(1)), 3700370789)
    assert_equal(crc32(Span(check), UInt32(0xFFFFFFFF)), 3523400311)

    var all_bytes = sequence_bytes(256)
    assert_equal(crc32(Span(all_bytes)), 688229491)


def test_crc32_incremental_and_determinism() raises:
    var first_part = ascii_bytes("hello ")
    var second_part = ascii_bytes("world")
    var whole = ascii_bytes("hello world")
    var part = crc32(Span(first_part))
    var incremental = crc32(Span(second_part), part)
    assert_equal(incremental, crc32(Span(whole)))
    assert_equal(crc32(Span(whole)), crc32(Span(whole)))
    assert_equal(crc32(Span(whole), UInt32(12345)), crc32(Span(whole), UInt32(12345)))

    var all_bytes = sequence_bytes(256)
    var full = crc32(Span(all_bytes))
    var split = 127
    var head = List[UInt8](capacity=split)
    var tail = List[UInt8](capacity=256 - split)
    for index in range(split):
        head.append(all_bytes[index])
    for index in range(split, 256):
        tail.append(all_bytes[index])
    assert_equal(crc32(Span(tail), crc32(Span(head))), full)


def test_crc_hqx_vectors_and_ranges() raises:
    var empty = List[UInt8]()
    assert_equal(Int(crc_hqx(Span(empty), 0)), 0)
    assert_equal(Int(crc_hqx(Span(empty), 1)), 1)
    assert_equal(Int(crc_hqx(Span(empty), 65535)), 65535)
    assert_equal(Int(crc_hqx(Span(empty), 0x8000)), 0x8000)

    var check = ascii_bytes("123456789")
    assert_equal(Int(crc_hqx(Span(check), 0)), 12739)
    assert_equal(Int(crc_hqx(Span(check), 0xFFFF)), 10673)

    var abc = ascii_bytes("abc")
    assert_equal(Int(crc_hqx(Span(abc), 0)), 40406)

    var all_bytes = sequence_bytes(256)
    assert_equal(Int(crc_hqx(Span(all_bytes), 0)), 32341)
    assert_equal(Int(crc_hqx(Span(all_bytes), 0xFFFF)), 16317)


def test_crc_hqx_incremental_and_high_bit_boundaries() raises:
    var first_part = ascii_bytes("hello ")
    var second_part = ascii_bytes("world")
    var whole = ascii_bytes("hello world")
    var part = crc_hqx(Span(first_part), 0)
    var incremental = crc_hqx(Span(second_part), part)
    assert_equal(Int(incremental), Int(crc_hqx(Span(whole), 0)))

    var ff1 = List[UInt8](capacity=1)
    ff1.append(0xFF)
    var ff2 = List[UInt8](capacity=2)
    ff2.append(0xFF)
    ff2.append(0xFF)
    var r1 = crc_hqx(Span(ff1), 0xFFFF)
    var r2 = crc_hqx(Span(ff2), 0x8000)
    assert_equal(Int(r1), 65280)
    assert_equal(Int(r2), 1687)
    assert_equal(Int(r2), Int(crc_hqx(Span(ff2), 0x8000)))


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
