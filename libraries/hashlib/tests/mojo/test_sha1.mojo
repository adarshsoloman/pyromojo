"""Native SHA-1 vector and incremental tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal

from mojo_hashlib import sha1
from test_support import (
    ascii_bytes,
    assert_hash_hex,
    repeated_byte,
    sequence_bytes,
)


def test_sha1_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha1(Span(empty)), "da39a3ee5e6b4b0d3255bfef95601890afd80709"
    )

    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha1(Span(abc)), "a9993e364706816aba3e25717850c26c9cd0d89d"
    )

    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha1(Span(message)), "c12252ceda8be8994d5fa0290a47231c1d16aae3"
    )

    var alphabet = ascii_bytes("abcdefghijklmnopqrstuvwxyz")
    assert_hash_hex(
        sha1(Span(alphabet)), "32d10c7b8cf96570ca04ce37f2a19d84240d3a89"
    )

    var alphanum = ascii_bytes("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")
    assert_hash_hex(
        sha1(Span(alphanum)), "761c457bf73b14d27e9e9265c46f4b4dda11f940"
    )

    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha1(Span(all_bytes)), "4916d6bdb7f78e6803698cab32d1586ea457dfc8"
    )

    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha1(Span(zeros)), "c8d7d0ef0eedfa82d2ea1aa592845b9a6d4b02b7"
    )

    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha1(Span(ff)), "ffc6261e487efa8c7442069f71acfc4aa826993d"
    )


def test_sha1_large_vector() raises:
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        sha1(Span(large)), "95421610b8ddd86c86e3269bfd24d2a79199245f"
    )


def test_sha1_incremental_copy_and_digest_stability() raises:
    var data = sequence_bytes(300)
    var one_shot = sha1(Span(data))
    var incremental = sha1()
    var offset = 0
    while offset < len(data):
        var end = offset + 13
        if end > len(data):
            end = len(data)
        incremental.update(Span(data)[offset:end])
        offset = end
    assert_equal(incremental.hexdigest(), one_shot.hexdigest())

    incremental.update(Span(List[UInt8]()))
    assert_equal(incremental.hexdigest(), one_shot.hexdigest())
    var first_digest = incremental.digest()
    var second_digest = incremental.digest()
    for index in range(len(first_digest)):
        assert_equal(first_digest[index], second_digest[index])

    var abc = ascii_bytes("abc")
    var x = ascii_bytes("x")
    var y = ascii_bytes("y")
    var original = sha1(Span(abc))
    var cloned = original.copy()
    cloned.update(Span(x))
    original.update(Span(y))
    var expected_original_data = ascii_bytes("abcy")
    var expected_clone_data = ascii_bytes("abcx")
    assert_equal(
        original.hexdigest(),
        sha1(Span(expected_original_data)).hexdigest(),
    )
    assert_equal(
        cloned.hexdigest(),
        sha1(Span(expected_clone_data)).hexdigest(),
    )


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
