"""Native MD5 vector and incremental tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal

from mojo_hashlib import md5
from test_support import (
    ascii_bytes,
    assert_hash_hex,
    repeated_byte,
    sequence_bytes,
)


def test_md5_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(md5(Span(empty)), "d41d8cd98f00b204e9800998ecf8427e")

    var abc = ascii_bytes("abc")
    assert_hash_hex(
        md5(Span(abc)), "900150983cd24fb0d6963f7d28e17f72"
    )

    var message = ascii_bytes("message digest")
    assert_hash_hex(
        md5(Span(message)), "f96b697d7cb7938d525a2f31aaf161d0"
    )

    var alphabet = ascii_bytes("abcdefghijklmnopqrstuvwxyz")
    assert_hash_hex(
        md5(Span(alphabet)), "c3fcd3d76192e4007dfb496cca67e13b"
    )

    var alphanum = ascii_bytes("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")
    assert_hash_hex(
        md5(Span(alphanum)), "d174ab98d277d9f5a5611c2c9f419d9f"
    )

    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        md5(Span(all_bytes)), "e2c865db4162bed963bfaa9ef6ac18f0"
    )

    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        md5(Span(zeros)), "3b5d3c7d207e37dceeedd301e35e2e58"
    )

    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        md5(Span(ff)), "aabd2b2a451504e119a243d8e775fdad"
    )


def test_md5_large_vector() raises:
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        md5(Span(large)), "3f2c8bd9cfde6550fdff4b36617c3261"
    )


def test_md5_incremental_copy_and_digest_stability() raises:
    var data = sequence_bytes(300)
    var one_shot = md5(Span(data))
    var incremental = md5()
    var offset = 0
    while offset < len(data):
        var end = offset + 17
        if end > len(data):
            end = len(data)
        incremental.update(Span(data)[offset:end])
        offset = end
    assert_equal(incremental.hexdigest(), one_shot.hexdigest())

    incremental.update(Span(List[UInt8]()))
    var first_digest = incremental.digest()
    var second_digest = incremental.digest()
    assert_equal(len(first_digest), 16)
    assert_equal(len(second_digest), 16)
    for index in range(16):
        assert_equal(first_digest[index], second_digest[index])

    var original = md5(Span(ascii_bytes("abc")))
    var cloned = original.copy()
    cloned.update(Span(ascii_bytes("x")))
    original.update(Span(ascii_bytes("y")))
    assert_equal(
        original.hexdigest(),
        md5(Span(ascii_bytes("abcy"))).hexdigest(),
    )
    assert_equal(
        cloned.hexdigest(),
        md5(Span(ascii_bytes("abcx"))).hexdigest(),
    )


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
