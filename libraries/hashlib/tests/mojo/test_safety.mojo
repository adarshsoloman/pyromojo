"""Native memory-ownership, input-immutability, and state-isolation tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal

from mojo_hashlib import (
    Hash,
    blake2b,
    blake2s,
    md5,
    new,
    sha1,
    sha224,
    sha256,
    sha384,
    sha3_224,
    sha3_256,
    sha3_384,
    sha3_512,
    sha512,
    shake_128,
    shake_256,
)
from test_support import ascii_bytes, sequence_bytes


def check_input_mutation(empty_hash: Hash, data: List[UInt8], expected: String) raises:
    var buffer = List[UInt8](capacity=len(data))
    for index in range(len(data)):
        buffer.append(data[index])
    var h = empty_hash.copy()
    h.update(Span(buffer))
    for index in range(len(buffer)):
        buffer[index] = 0
    assert_equal(h.hexdigest(), expected)


def check_input_mutation_shake(
    empty_hash: Hash, data: List[UInt8], expected: String
) raises:
    var buffer = List[UInt8](capacity=len(data))
    for index in range(len(data)):
        buffer.append(data[index])
    var h = empty_hash.copy()
    h.update(Span(buffer))
    for index in range(len(buffer)):
        buffer[index] = 255
    assert_equal(h.hexdigest(32), expected)


def check_output_independence(h: Hash, length: Int = -1) raises:
    var first = h.digest(length)
    var snapshot = List[UInt8](capacity=len(first))
    for index in range(len(first)):
        snapshot.append(first[index])
    if len(first) > 0:
        first[0] = first[0] ^ 255
    var second = h.digest(length)
    assert_equal(len(second), len(snapshot))
    for index in range(len(snapshot)):
        assert_equal(second[index], snapshot[index])


def check_copy_fixed(
    empty_hash: Hash,
    base_data: List[UInt8],
    suffix: List[UInt8],
    expected_base: String,
    expected_suffix: String,
) raises:
    var original = empty_hash.copy()
    original.update(Span(base_data))
    var cloned = original.copy()
    cloned.update(Span(suffix))
    assert_equal(original.hexdigest(), expected_base)
    assert_equal(cloned.hexdigest(), expected_suffix)


def check_copy_shake(
    empty_hash: Hash,
    base_data: List[UInt8],
    suffix: List[UInt8],
    expected_base: String,
    expected_suffix: String,
) raises:
    var original = empty_hash.copy()
    original.update(Span(base_data))
    var cloned = original.copy()
    cloned.update(Span(suffix))
    assert_equal(original.hexdigest(32), expected_base)
    assert_equal(cloned.hexdigest(32), expected_suffix)


def test_input_mutation_and_output_independence() raises:
    var data = sequence_bytes(97)
    var empty_chunk = List[UInt8]()
    _ = empty_chunk

    var expected = md5(Span(data)).hexdigest()
    check_input_mutation(md5(), data, expected)
    check_output_independence(md5(Span(data)))

    expected = sha1(Span(data)).hexdigest()
    check_input_mutation(sha1(), data, expected)

    expected = sha224(Span(data)).hexdigest()
    check_input_mutation(sha224(), data, expected)

    expected = sha256(Span(data)).hexdigest()
    check_input_mutation(sha256(), data, expected)
    check_output_independence(sha256(Span(data)))

    expected = sha384(Span(data)).hexdigest()
    check_input_mutation(sha384(), data, expected)

    expected = sha512(Span(data)).hexdigest()
    check_input_mutation(sha512(), data, expected)

    expected = new("sha512_224", Span(data)).hexdigest()
    check_input_mutation(new("sha512_224"), data, expected)

    expected = new("sha512_256", Span(data)).hexdigest()
    check_input_mutation(new("sha512_256"), data, expected)

    expected = sha3_224(Span(data)).hexdigest()
    check_input_mutation(sha3_224(), data, expected)

    expected = sha3_256(Span(data)).hexdigest()
    check_input_mutation(sha3_256(), data, expected)

    expected = sha3_384(Span(data)).hexdigest()
    check_input_mutation(sha3_384(), data, expected)

    expected = sha3_512(Span(data)).hexdigest()
    check_input_mutation(sha3_512(), data, expected)

    expected = blake2b(Span(data)).hexdigest()
    check_input_mutation(blake2b(), data, expected)

    expected = blake2s(Span(data)).hexdigest()
    check_input_mutation(blake2s(), data, expected)

    var shake128_expected = shake_128(Span(data)).hexdigest(32)
    check_input_mutation_shake(shake_128(), data, shake128_expected)
    check_output_independence(shake_128(Span(data)), 32)

    var shake256_expected = shake_256(Span(data)).hexdigest(32)
    check_input_mutation_shake(shake_256(), data, shake256_expected)
    check_output_independence(shake_256(Span(data)), 32)


def test_copy_independence_all_families() raises:
    var base_data = sequence_bytes(200)
    var suffix = ascii_bytes("suffix")
    var combined = List[UInt8](capacity=len(base_data) + len(suffix))
    for byte in base_data:
        combined.append(byte)
    for byte in suffix:
        combined.append(byte)

    var expected_base = md5(Span(base_data)).hexdigest()
    var expected_suffix = md5(Span(combined)).hexdigest()
    check_copy_fixed(md5(), base_data, suffix, expected_base, expected_suffix)

    expected_base = sha1(Span(base_data)).hexdigest()
    expected_suffix = sha1(Span(combined)).hexdigest()
    check_copy_fixed(sha1(), base_data, suffix, expected_base, expected_suffix)

    expected_base = sha512(Span(base_data)).hexdigest()
    expected_suffix = sha512(Span(combined)).hexdigest()
    check_copy_fixed(sha512(), base_data, suffix, expected_base, expected_suffix)

    expected_base = sha3_256(Span(base_data)).hexdigest()
    expected_suffix = sha3_256(Span(combined)).hexdigest()
    check_copy_fixed(sha3_256(), base_data, suffix, expected_base, expected_suffix)

    expected_base = blake2s(Span(base_data)).hexdigest()
    expected_suffix = blake2s(Span(combined)).hexdigest()
    check_copy_fixed(blake2s(), base_data, suffix, expected_base, expected_suffix)

    expected_base = shake_128(Span(base_data)).hexdigest(32)
    expected_suffix = shake_128(Span(combined)).hexdigest(32)
    check_copy_shake(shake_128(), base_data, suffix, expected_base, expected_suffix)

    expected_base = shake_256(Span(base_data)).hexdigest(32)
    expected_suffix = shake_256(Span(combined)).hexdigest(32)
    check_copy_shake(shake_256(), base_data, suffix, expected_base, expected_suffix)


def append_ascii(mut target: List[UInt8], text: String):
    for byte in text.as_bytes():
        target.append(byte)


def single_byte_aggregate(empty_hash: Hash, is_xof: Bool) raises -> String:
    var source = List[UInt8]()
    for value in range(256):
        var one = List[UInt8]()
        one.append(UInt8(value))
        var h = empty_hash.copy()
        h.update(Span(one))
        if is_xof:
            append_ascii(source, h.hexdigest(32))
        else:
            append_ascii(source, h.hexdigest())
    return sha256(Span(source)).hexdigest()


def test_single_byte_all_values() raises:
    assert_equal(
        single_byte_aggregate(md5(), False),
        "b75b26f4668e124dae61e61d3fc3a70fef657cc5884c9ed8db697e0cd52d8a0c",
    )
    assert_equal(
        single_byte_aggregate(sha1(), False),
        "c5bf018961606b3cfaa9d9850d8410f5f220b37f1e453dbb35bcdc8fb360fd19",
    )
    assert_equal(
        single_byte_aggregate(sha224(), False),
        "a9ac8a120fa7c0b872bb165eeef8347c98a7c71c0f6b842abda67081f180c3b0",
    )
    assert_equal(
        single_byte_aggregate(sha256(), False),
        "683b18f0ddcd9fb14315a1b406fd815b40cdc14a7686f095de5bdd96c5163bd6",
    )
    assert_equal(
        single_byte_aggregate(sha384(), False),
        "5976fa9ffef79e00a536bce99683352d0711461eee4d54b934adc7f9ae3d1c3a",
    )
    assert_equal(
        single_byte_aggregate(sha512(), False),
        "f0cd7273d7d7035f21dc51403d8525b91c77d00baaf458c725b014e5ab2569a4",
    )
    assert_equal(
        single_byte_aggregate(new("sha512_224"), False),
        "a5b0790a96e324644ab41b3ff09f737e260129df73025ecac8044ea6cbffb381",
    )
    assert_equal(
        single_byte_aggregate(new("sha512_256"), False),
        "c4c3ac40579259153a5329f2b528753bfef1eec48850df60b52ee222e2e03a7d",
    )
    assert_equal(
        single_byte_aggregate(sha3_224(), False),
        "78c396abb7f1906557dc3bd2565c49c0ab98cd4a218d9baf7e934ba9faca7c79",
    )
    assert_equal(
        single_byte_aggregate(sha3_256(), False),
        "eca61e5f8118388eb33930bfb808dee876c8423f45817573c2509f794076f9e9",
    )
    assert_equal(
        single_byte_aggregate(sha3_384(), False),
        "e692ddb35699c19558d17ec8ace3937c3077cd71b66ec6c54b70c3123113bab5",
    )
    assert_equal(
        single_byte_aggregate(sha3_512(), False),
        "b8c5e0c1cda24ab92bb33f0ab475d79ecb5348d469811d634ac53aa1c6487f1a",
    )
    assert_equal(
        single_byte_aggregate(shake_128(), True),
        "c88a7db5bc283f38b42dd3f423eb56578fb4a3d138d1f7be2788e3a49c1e2556",
    )
    assert_equal(
        single_byte_aggregate(shake_256(), True),
        "75c05de88502f5fbaf6467f770769549253d9387ff15099024f27d13a2966a6e",
    )
    assert_equal(
        single_byte_aggregate(blake2b(), False),
        "5221bc1b4640d992156f1ead6892151ea0d15ac5bf7319b63904a0d2661c6a62",
    )
    assert_equal(
        single_byte_aggregate(blake2s(), False),
        "36e0fc3b8648c83d24cef3fe10cfc5a3d0cc24e6c6afc10523ffa90d924a061f",
    )


def test_update_after_digest_and_repeated_updates() raises:
    var base_data = ascii_bytes("abc")
    var suffix = ascii_bytes("suffix")
    var combined = ascii_bytes("abcsuffix")

    var h = sha256(Span(base_data))
    var first = h.digest()
    var second = h.digest()
    assert_equal(len(first), len(second))
    for index in range(len(first)):
        assert_equal(first[index], second[index])
    h.update(Span(suffix))
    assert_equal(h.hexdigest(), sha256(Span(combined)).hexdigest())
    assert_equal(h.hexdigest(), sha256(Span(combined)).hexdigest())

    var nothing = List[UInt8]()
    h.update(Span(nothing))
    h.update(Span(nothing))
    assert_equal(h.hexdigest(), sha256(Span(combined)).hexdigest())

    var x = shake_256(Span(base_data))
    assert_equal(x.hexdigest(48), x.hexdigest(48))
    x.update(Span(suffix))
    assert_equal(x.hexdigest(48), shake_256(Span(combined)).hexdigest(48))


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
