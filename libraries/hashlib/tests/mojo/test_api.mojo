"""Native public API, alias, metadata, and error-model tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_hashlib import (
    BLAKE2B_MAX_DIGEST_SIZE,
    BLAKE2B_MAX_KEY_SIZE,
    BLAKE2B_PERSON_SIZE,
    BLAKE2B_SALT_SIZE,
    BLAKE2S_MAX_DIGEST_SIZE,
    BLAKE2S_MAX_KEY_SIZE,
    BLAKE2S_PERSON_SIZE,
    BLAKE2S_SALT_SIZE,
    MAX_OUTPUT_BYTES,
    algorithms_available,
    algorithms_guaranteed,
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
from test_support import ascii_bytes, assert_hash_hex_string


def test_constants_and_metadata() raises:
    assert_equal(MAX_OUTPUT_BYTES, 1073741824)
    assert_equal(BLAKE2B_MAX_DIGEST_SIZE, 64)
    assert_equal(BLAKE2B_MAX_KEY_SIZE, 64)
    assert_equal(BLAKE2B_SALT_SIZE, 16)
    assert_equal(BLAKE2B_PERSON_SIZE, 16)
    assert_equal(BLAKE2S_MAX_DIGEST_SIZE, 32)
    assert_equal(BLAKE2S_MAX_KEY_SIZE, 32)
    assert_equal(BLAKE2S_SALT_SIZE, 8)
    assert_equal(BLAKE2S_PERSON_SIZE, 8)

    assert_equal(md5().name, "md5")
    assert_equal(md5().digest_size, 16)
    assert_equal(md5().block_size, 64)
    assert_equal(sha1().digest_size, 20)
    assert_equal(sha224().digest_size, 28)
    assert_equal(sha256().digest_size, 32)
    assert_equal(sha256().block_size, 64)
    assert_equal(sha384().digest_size, 48)
    assert_equal(sha384().block_size, 128)
    assert_equal(sha512().digest_size, 64)
    assert_equal(sha512().block_size, 128)
    assert_equal(sha3_224().digest_size, 28)
    assert_equal(sha3_224().block_size, 144)
    assert_equal(sha3_256().digest_size, 32)
    assert_equal(sha3_256().block_size, 136)
    assert_equal(sha3_384().digest_size, 48)
    assert_equal(sha3_384().block_size, 104)
    assert_equal(sha3_512().digest_size, 64)
    assert_equal(sha3_512().block_size, 72)
    assert_equal(shake_128().name, "shake_128")
    assert_equal(shake_128().digest_size, 0)
    assert_equal(shake_128().block_size, 168)
    assert_equal(shake_256().digest_size, 0)
    assert_equal(shake_256().block_size, 136)
    assert_equal(blake2b().name, "blake2b")
    assert_equal(blake2b().digest_size, 64)
    assert_equal(blake2b().block_size, 128)
    assert_equal(blake2s().name, "blake2s")
    assert_equal(blake2s().digest_size, 32)
    assert_equal(blake2s().block_size, 64)

    var empty = List[UInt8]()
    assert_equal(new("sha512_224", Span(empty)).name, "sha512_224")
    assert_equal(new("sha512_224", Span(empty)).digest_size, 28)
    assert_equal(new("sha512_224", Span(empty)).block_size, 128)
    assert_equal(new("sha512_256", Span(empty)).name, "sha512_256")
    assert_equal(new("sha512_256", Span(empty)).digest_size, 32)
    assert_equal(new("sha512_256", Span(empty)).block_size, 128)


def test_algorithm_lists() raises:
    var guaranteed = algorithms_guaranteed()
    assert_equal(len(guaranteed), 14)
    assert_equal(guaranteed[0], "blake2b")
    assert_equal(guaranteed[1], "blake2s")
    assert_equal(guaranteed[2], "md5")
    assert_equal(guaranteed[3], "sha1")
    assert_equal(guaranteed[4], "sha224")
    assert_equal(guaranteed[5], "sha256")
    assert_equal(guaranteed[6], "sha384")
    assert_equal(guaranteed[7], "sha3_224")
    assert_equal(guaranteed[8], "sha3_256")
    assert_equal(guaranteed[9], "sha3_384")
    assert_equal(guaranteed[10], "sha3_512")
    assert_equal(guaranteed[11], "sha512")
    assert_equal(guaranteed[12], "shake_128")
    assert_equal(guaranteed[13], "shake_256")

    var available = algorithms_available()
    assert_equal(len(available), 16)
    assert_equal(available[11], "sha512")
    assert_equal(available[12], "sha512_224")
    assert_equal(available[13], "sha512_256")
    assert_equal(available[14], "shake_128")
    assert_equal(available[15], "shake_256")


def test_new_aliases_and_data() raises:
    var data = ascii_bytes("abc")
    var expected_md5 = "900150983cd24fb0d6963f7d28e17f72"
    assert_hash_hex_string(new("md5", Span(data)), expected_md5)
    assert_hash_hex_string(new("MD5", Span(data)), expected_md5)
    assert_hash_hex_string(new("Md5", Span(data)), expected_md5)

    var expected_sha1 = "a9993e364706816aba3e25717850c26c9cd0d89d"
    assert_hash_hex_string(new("sha1", Span(data)), expected_sha1)
    assert_hash_hex_string(new("SHA1", Span(data)), expected_sha1)
    assert_hash_hex_string(new("Sha1", Span(data)), expected_sha1)
    assert_hash_hex_string(new("sha-1", Span(data)), expected_sha1)
    assert_hash_hex_string(new("SHA-1", Span(data)), expected_sha1)
    assert_hash_hex_string(new("Sha-1", Span(data)), expected_sha1)

    var sha256_abc = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert_hash_hex_string(new("sha256", Span(data)), sha256_abc)
    assert_hash_hex_string(new("SHA256", Span(data)), sha256_abc)
    assert_hash_hex_string(new("Sha256", Span(data)), sha256_abc)
    assert_hash_hex_string(new("sha-256", Span(data)), sha256_abc)
    assert_hash_hex_string(new("SHA-256", Span(data)), sha256_abc)
    assert_hash_hex_string(new("Sha-256", Span(data)), sha256_abc)

    var sha512_224_abc = "4634270f707b6a54daae7530460842e20e37ed265ceee9a43e8924aa"
    assert_hash_hex_string(new("sha512_224", Span(data)), sha512_224_abc)
    assert_hash_hex_string(new("SHA512_224", Span(data)), sha512_224_abc)
    assert_hash_hex_string(new("sha512-224", Span(data)), sha512_224_abc)
    assert_hash_hex_string(new("SHA512-224", Span(data)), sha512_224_abc)
    assert_hash_hex_string(new("Sha512-224", Span(data)), sha512_224_abc)

    var shake128_abc = "5881092dd818bf5cf8a3ddb793fbcba74097d5c526a6d35f97b83351940f2cc8"
    assert_equal(new("shake_128", Span(data)).hexdigest(32), shake128_abc)
    assert_equal(new("shake-128", Span(data)).hexdigest(32), shake128_abc)
    assert_equal(new("SHAKE-128", Span(data)).hexdigest(32), shake128_abc)
    assert_equal(new("SHAKE128", Span(data)).hexdigest(32), shake128_abc)
    assert_equal(new("shake128", Span(data)).hexdigest(32), shake128_abc)

    assert_hash_hex_string(
        new("blake2b", Span(data)),
        "ba80a53f981c4d0d6a2797b69f12f6e94c212f14685ac4b74b12bb6fdbffa2d17d87c5392aab792dc252d5de4533cc9518d38aa8dbf1925ab92386edd4009923",
    )
    assert_hash_hex_string(
        new("blake2s", Span(data)),
        "508c5e8c327c14e2e1a72ba34eeb452f37458b209ed63a294d999b4c86675982",
    )


def test_new_rejections() raises:
    var rejected = List[String](capacity=10)
    rejected.append(String(""))
    rejected.append(String("unknown"))
    rejected.append(String("sha_256"))
    rejected.append(String("sha 256"))
    rejected.append(String("sha512/224"))
    rejected.append(String("SHA3_512"))
    rejected.append(String("SHAKE_128"))
    rejected.append(String("BLAKE2B"))
    rejected.append(String("BLAKE2s"))
    rejected.append(String("remove_me"))
    for name in rejected:
        if name == "remove_me":
            continue
        with assert_raises(contains="algorithm: unsupported hash type"):
            _ = new(name)
    with assert_raises(contains="algorithm: unsupported hash type"):
        _ = new("")

    for name in rejected:
        if name == "":
            with assert_raises(contains="algorithm: unsupported hash type"):
                _ = new(name)
        elif name != "remove_me":
            with assert_raises(contains="algorithm: unsupported hash type "):
                _ = new(name)


def test_usedforsecurity_noop() raises:
    var data = ascii_bytes("abc")
    assert_equal(
        sha256(Span(data), usedforsecurity=True).hexdigest(),
        sha256(Span(data), usedforsecurity=False).hexdigest(),
    )
    assert_equal(md5(usedforsecurity=False).hexdigest(), md5().hexdigest())
    assert_equal(
        new("sha256", Span(data), usedforsecurity=False).hexdigest(),
        new("sha256", Span(data), usedforsecurity=True).hexdigest(),
    )


def test_fixed_digest_rejects_length() raises:
    with assert_raises(contains="value: digest length is only valid for XOF algorithms"):
        _ = sha256().digest(16)
    with assert_raises(contains="value: digest length is only valid for XOF algorithms"):
        _ = sha256().hexdigest(16)
    with assert_raises(contains="value: digest length is only valid for XOF algorithms"):
        _ = sha256().digest(-2)
    with assert_raises(contains="value: digest length is only valid for XOF algorithms"):
        _ = sha256().hexdigest(-2)


def test_shake_length_errors_and_guard() raises:
    var h = shake_128()
    with assert_raises(contains="length: digest length required for XOF"):
        _ = h.digest()
    with assert_raises(contains="length: digest length required for XOF"):
        _ = h.hexdigest()
    with assert_raises(contains="length: negative digest length"):
        _ = h.digest(-2)
    with assert_raises(contains="length: negative digest length"):
        _ = h.hexdigest(-2)
    with assert_raises(contains="size: requested digest output exceeds 1073741824 bytes"):
        _ = h.digest(1073741825)
    with assert_raises(contains="size: requested digest output exceeds 1073741824 bytes"):
        _ = h.hexdigest(536870913)
    assert_equal(len(h.digest(0)), 0)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
