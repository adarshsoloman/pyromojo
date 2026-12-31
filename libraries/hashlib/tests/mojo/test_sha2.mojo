"""Native SHA-2 vector, incremental, and truncated-variant tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal

from mojo_hashlib import (
    Hash,
    new,
    sha224,
    sha256,
    sha384,
    sha512,
)
from test_support import (
    ascii_bytes,
    assert_hash_hex,
    repeated_byte,
    sequence_bytes,
)


def check_incremental(empty_hash: Hash, data: List[UInt8], expected: String) raises:
    var h = empty_hash.copy()
    var offset = 0
    while offset < len(data):
        var end = offset + 37
        if end > len(data):
            end = len(data)
        h.update(Span(data)[offset:end])
        offset = end
    assert_equal(h.hexdigest(), expected)
    var empty_chunk = List[UInt8]()
    h.update(Span(empty_chunk))
    assert_equal(h.hexdigest(), expected)


def test_sha224_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha224(Span(empty)),
        "d14a028c2a3a2bc9476102bb288234c415a2b01f828ea62ac5b3e42f",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha224(Span(abc)),
        "23097d223405d8228642a477bda255b32aadbce4bda0b3f7e36c9da7",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha224(Span(message)),
        "2cb21c83ae2f004de7e81c3c7019cbcb65b71ab656b22d6d0c39b8eb",
    )
    var alphabet = ascii_bytes("abcdefghijklmnopqrstuvwxyz")
    assert_hash_hex(
        sha224(Span(alphabet)),
        "45a5f72c39c5cff2522eb3429799e49e5f44b356ef926bcf390dccc2",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha224(Span(all_bytes)),
        "88702e63237824c4eb0d0fcfe41469a462493e8beb2a75bbe5981734",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha224(Span(zeros)),
        "750d81a39c18d3ce27ff3e5ece30b0088f12d8fd0450fe435326294b",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha224(Span(ff)),
        "a535de6f95669632cf04a0b00deff860473b7adf2c410617f90b6cb4",
    )


def test_sha224_large_vector() raises:
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        sha224(Span(large)),
        "aeeb6559bb80ee5d2f1443ec79c83166512a0fc90f625e93cd0ddece",
    )


def test_sha256_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha256(Span(empty)),
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha256(Span(abc)),
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha256(Span(message)),
        "f7846f55cf23e14eebeab5b4e1550cad5b509e3348fbc4efa3a1413d393cb650",
    )
    var alphabet = ascii_bytes("abcdefghijklmnopqrstuvwxyz")
    assert_hash_hex(
        sha256(Span(alphabet)),
        "71c480df93d6ae2f1efad1447c66c9525e316218cf51fc8d9ed832f2daf18b73",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha256(Span(all_bytes)),
        "40aff2e9d2d8922e47afd4648e6967497158785fbd1da870e7110266bf944880",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha256(Span(zeros)),
        "f5a5fd42d16a20302798ef6ed309979b43003d2320d9f0e8ea9831a92759fb4b",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha256(Span(ff)),
        "8667e718294e9e0df1d30600ba3eeb201f764aad2dad72748643e4a285e1d1f7",
    )


def test_sha256_large_vector() raises:
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        sha256(Span(large)),
        "06b7bbfb7824aa03382051691630eb26de85102d1b08a81e907ec0744cd8a286",
    )


def test_sha384_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha384(Span(empty)),
        "38b060a751ac96384cd9327eb1b1e36a21fdb71114be07434c0cc7bf63f6e1da274edebfe76f65fbd51ad2f14898b95b",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha384(Span(abc)),
        "cb00753f45a35e8bb5a03d699ac65007272c32ab0eded1631a8b605a43ff5bed8086072ba1e7cc2358baeca134c825a7",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha384(Span(message)),
        "473ed35167ec1f5d8e550368a3db39be54639f828868e9454c239fc8b52e3c61dbd0d8b4de1390c256dcbb5d5fd99cd5",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha384(Span(all_bytes)),
        "ffdaebff65ed05cf400f0221c4ccfb4b2104fb6a51f87e40be6c4309386bfdec2892e9179b34632331a59592737db5c5",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha384(Span(zeros)),
        "c516aa8d3b457c636c6826937099c0d23a13f2c3701a388b3c8fe4bc2073281b0c4462610369884c4ababa8e97b6debe",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha384(Span(ff)),
        "223238f0bcaaca37515d1dfdf689408a479d84ecbd67248b033aa73eed08c68a0b76d3983211a4055823d157ae251fcc",
    )


def test_sha384_large_vector() raises:
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        sha384(Span(large)),
        "eda0f8952773f73b179c6aebadc93e97ceb2b8885502933d9958727fd27f7d5cff872d33df15f3e4df986983839b712e",
    )


def test_sha512_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha512(Span(empty)),
        "cf83e1357eefb8bdf1542850d66d8007d620e4050b5715dc83f4a921d36ce9ce47d0d13c5d85f2b0ff8318d2877eec2f63b931bd47417a81a538327af927da3e",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha512(Span(abc)),
        "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha512(Span(message)),
        "107dbf389d9e9f71a3a95f6c055b9251bc5268c2be16d6c13492ea45b0199f3309e16455ab1e96118e8a905d5597b72038ddb372a89826046de66687bb420e7c",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha512(Span(all_bytes)),
        "1e7b80bc8edc552c8feeb2780e111477e5bc70465fac1a77b29b35980c3f0ce4a036a6c9462036824bd56801e62af7e9feba5c22ed8a5af877bf7de117dcac6d",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha512(Span(zeros)),
        "7be9fda48f4179e611c698a73cff09faf72869431efee6eaad14de0cb44bbf66503f752b7a8eb17083355f3ce6eb7d2806f236b25af96a24e22b887405c20081",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha512(Span(ff)),
        "c835487ff6669f49f62757e572e7d3f9561fb6e111566ea086efa37923745966d6e7ed2220adf68321f89f818fcc8947fa87138896b3ac63b0504b3cdbd4f1e6",
    )


def test_sha512_large_vector() raises:
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        sha512(Span(large)),
        "bbd88befcaa6abb0735609ac35e1dfbb5ab8064dca98effd5d493ccb0a0244cd88d5a01e86696eb17f0e7c087f89dd7f06161ecefd1776a74dfc60a27e89bc06",
    )


def test_sha512_truncated_variants() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        new("sha512_224", Span(empty)),
        "6ed0dd02806fa89e25de060c19d3ac86cabb87d6a0ddd05c333b84f4",
    )
    assert_hash_hex(
        new("sha512_256", Span(empty)),
        "c672b8d1ef56ed28ab87c3622c5114069bdd3ad7b8f9737498d0c01ecef0967a",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        new("sha512-224", Span(abc)),
        "4634270f707b6a54daae7530460842e20e37ed265ceee9a43e8924aa",
    )
    assert_hash_hex(
        new("SHA512-256", Span(abc)),
        "53048e2681941ef99b2e29b76b4c7dabe4c2d0c634fc6d46e0e2f13107e7af23",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        new("sha512_224", Span(all_bytes)),
        "f8b6e6398b49c87678a1a3235c078d8db93ff50271d6ea36647f7f00",
    )
    assert_hash_hex(
        new("sha512_256", Span(all_bytes)),
        "0837a11d994d5aa860d06917a8a0f63e3111b95633deeb15eed9949376f37d36",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        new("sha512_224", Span(ff)),
        "9aff53b9c6a7760c8cc8728cfe05ccefc13a37dcd0bb9510ee487b3a",
    )
    assert_hash_hex(
        new("sha512_256", Span(ff)),
        "fedaae9bf58f858f8082c3552ca9474d087b5e831e26b31aa4079f73846f365d",
    )


def test_sha2_incremental() raises:
    var data = sequence_bytes(257)
    var h224 = sha224()
    check_incremental(
        h224,
        data,
        sha224(Span(data)).hexdigest(),
    )
    var h256 = sha256()
    check_incremental(
        h256,
        data,
        sha256(Span(data)).hexdigest(),
    )
    var h384 = sha384()
    check_incremental(
        h384,
        data,
        sha384(Span(data)).hexdigest(),
    )
    var h512 = sha512()
    check_incremental(
        h512,
        data,
        sha512(Span(data)).hexdigest(),
    )
    var h512_224 = new("sha512_224")
    check_incremental(
        h512_224,
        data,
        new("sha512_224", Span(data)).hexdigest(),
    )
    var h512_256 = new("sha512_256")
    check_incremental(
        h512_256,
        data,
        new("sha512_256", Span(data)).hexdigest(),
    )


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
