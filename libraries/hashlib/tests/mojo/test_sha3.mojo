"""Native SHA-3 and SHAKE vector, incremental, and squeeze tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal

from mojo_hashlib import (
    Hash,
    sha3_224,
    sha3_256,
    sha3_384,
    sha3_512,
    shake_128,
    shake_256,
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
        var end = offset + 19
        if end > len(data):
            end = len(data)
        h.update(Span(data)[offset:end])
        offset = end
    assert_equal(h.hexdigest(), expected)


def test_sha3_224_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha3_224(Span(empty)),
        "6b4e03423667dbb73b6e15454f0eb1abd4597f9a1b078e3f5b5a6bc7",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha3_224(Span(abc)),
        "e642824c3f8cf24ad09234ee7d3c766fc9a3a5168d0c94ad73b46fdf",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha3_224(Span(message)),
        "18768bb4c48eb7fc88e5ddb17efcf2964abd7798a39d86a4b4a1e4c8",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha3_224(Span(all_bytes)),
        "bd34c1faa03a01db5e0c3a3d5e0440d6e5e361060f3dc9d149a26812",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha3_224(Span(zeros)),
        "bdabe2038a669797dd493511b31c9a1985862dc629695d7da6ec8e0a",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha3_224(Span(ff)),
        "db159a64e83e8327be759010e71f70a0ff48a68b61716d8a9b8645f9",
    )


def test_sha3_256_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha3_256(Span(empty)),
        "a7ffc6f8bf1ed76651c14756a061d662f580ff4de43b49fa82d80a4b80f8434a",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha3_256(Span(abc)),
        "3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha3_256(Span(message)),
        "edcdb2069366e75243860c18c3a11465eca34bce6143d30c8665cefcfd32bffd",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha3_256(Span(all_bytes)),
        "9b04c091da96b997afb8f2585d608aebe9c4a904f7d52c8f28c7e4d2dd9fba5f",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha3_256(Span(zeros)),
        "070fa1ab6fcc557ed14d42941f1967693048551eb9042a8d0a057afbd75e81e0",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha3_256(Span(ff)),
        "7fd8db918bee5379b22f583ce6479f784d232816beaa5642243a734a8165a15a",
    )


def test_sha3_384_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha3_384(Span(empty)),
        "0c63a75b845e4f7d01107d852e4c2485c51a50aaaa94fc61995e71bbee983a2ac3713831264adb47fb6bd1e058d5f004",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha3_384(Span(abc)),
        "ec01498288516fc926459f58e2c6ad8df9b473cb0fc08c2596da7cf0e49be4b298d88cea927ac7f539f1edf228376d25",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha3_384(Span(message)),
        "d9519709f44af73e2c8e291109a979de3d61dc02bf69def7fbffdfffe662751513f19ad57e17d4b93ba1e484fc1980d5",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha3_384(Span(all_bytes)),
        "e834031d7bab82ac00905187335595e020c5bd3220924f4f551d7485931d2cb9efe90b6574fc46b63265314781de017a",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha3_384(Span(zeros)),
        "826116f829185744020fe4534bd18eeff7aa680781357991a0be12b1d3862b8397ea6c040bef4e8905e43993456cf2e2",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha3_384(Span(ff)),
        "af3af6152c68f2a566e23e2485cd874dbc5d536e43e16754c0da509364739565575ece1568f8b61e7ca485ddba37c110",
    )


def test_sha3_512_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        sha3_512(Span(empty)),
        "a69f73cca23a9ac5c8b567dc185a756e97c982164fe25859e0d1dcc1475c80a615b2123af1f5f94c11e3e9402c3ac558f500199d95b6d3e301758586281dcd26",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        sha3_512(Span(abc)),
        "b751850b1a57168a5693cd924b6b096e08f621827444f70d884f5d0240d2712e10e116e9192af3c91a7ec57647e3934057340b4cf408d5a56592f8274eec53f0",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        sha3_512(Span(message)),
        "3444e155881fa15511f57726c7d7cfe80302a7433067b29d59a71415ca9dd141ac892d310bc4d78128c98fda839d18d7f0556f2fe7acb3c0cda4bff3a25f5f59",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        sha3_512(Span(all_bytes)),
        "3a843af1f872928f0bbbb513207a1a8e14e3d911269fff521292d07dbd5e2e520d6c2634292801184ffa54fd5f1e992ccfdaff8162f5c5f6d1ea79dbcae97e1d",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        sha3_512(Span(zeros)),
        "243d92f5a1328a4cc9f4cb6da60ee6f7b362472f7ad4fc117e3646c85061574c12e110bdfcd98d90f0d19b6bff5b44a7c69da1975c3a8522095eb9217e553c28",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        sha3_512(Span(ff)),
        "23ea84a3cd672f0b93bd8f61f7418d793bedbfa2f486be5d873c9205ab6d6bd69c25d7845d12b13de3372ae6355be49bd026d995bfd2a7ddb9dea0c99e282a1c",
    )


def test_sha3_large_vectors() raises:
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        sha3_224(Span(large)),
        "202fd9482f824cd9476aca582f67e9af9b4a0aa3fce95fa6c7184f9d",
    )
    assert_hash_hex(
        sha3_256(Span(large)),
        "3dbadf7c02f2ceb29a8db91d16a363680ed9b7efefab60994b9dd1ca297d74f3",
    )
    assert_hash_hex(
        sha3_384(Span(large)),
        "a68891d0f0ed793516c56955574da4b5b4b8c69b9e01c4faa602c81bd005434d7379b1a24ed787eefe1a03095ac5ebfe",
    )
    assert_hash_hex(
        sha3_512(Span(large)),
        "47d0e125b9587370101c06c66758c7982514f6ed2e5436b3d0da9896aa88c666579a05b7cc2f13ced91679ed86304fb664b05d5305243a56e1d08c22cafe7a87",
    )


def test_sha3_incremental() raises:
    var data = sequence_bytes(333)
    check_incremental(
        sha3_224(),
        data,
        sha3_224(Span(data)).hexdigest(),
    )
    check_incremental(
        sha3_256(),
        data,
        sha3_256(Span(data)).hexdigest(),
    )
    check_incremental(
        sha3_384(),
        data,
        sha3_384(Span(data)).hexdigest(),
    )
    check_incremental(
        sha3_512(),
        data,
        sha3_512(Span(data)).hexdigest(),
    )


def test_shake_128_lengths_and_state() raises:
    var abc = ascii_bytes("abc")
    var h = shake_128(Span(abc))
    assert_equal(
        h.hexdigest(32),
        "5881092dd818bf5cf8a3ddb793fbcba74097d5c526a6d35f97b83351940f2cc8",
    )
    var d0 = h.digest(0)
    assert_equal(len(d0), 0)
    var d1 = h.digest(1)
    var d2 = h.digest(2)
    var d4 = h.digest(4)
    assert_equal(len(d1), 1)
    assert_equal(len(d2), 2)
    assert_equal(len(d4), 4)
    assert_equal(h.hexdigest(1), "58")
    assert_equal(h.hexdigest(2), "5881")
    assert_equal(h.hexdigest(4), "5881092d")
    assert_equal(
        h.hexdigest(32),
        "5881092dd818bf5cf8a3ddb793fbcba74097d5c526a6d35f97b83351940f2cc8",
    )
    assert_equal(
        h.hexdigest(136),
        "5881092dd818bf5cf8a3ddb793fbcba74097d5c526a6d35f97b83351940f2cc844c50af32acd3f2cdd066568706f509bc1bdde58295dae3f891a9a0fca5783789a41f8611214ce612394df286a62d1a2252aa94db9c538956c717dc2bed4f232a0294c857c730aa16067ac1062f1201fb0d377cfb9cde4c63599b27f3462bba4a0ed296c801f9ff7",
    )
    assert_equal(
        h.hexdigest(168),
        "5881092dd818bf5cf8a3ddb793fbcba74097d5c526a6d35f97b83351940f2cc844c50af32acd3f2cdd066568706f509bc1bdde58295dae3f891a9a0fca5783789a41f8611214ce612394df286a62d1a2252aa94db9c538956c717dc2bed4f232a0294c857c730aa16067ac1062f1201fb0d377cfb9cde4c63599b27f3462bba4a0ed296c801f9ff7f57302bb3076ee145f97a32ae68e76ab66c48d51675bd49acc29082f5647584e",
    )
    assert_equal(
        h.hexdigest(200),
        "5881092dd818bf5cf8a3ddb793fbcba74097d5c526a6d35f97b83351940f2cc844c50af32acd3f2cdd066568706f509bc1bdde58295dae3f891a9a0fca5783789a41f8611214ce612394df286a62d1a2252aa94db9c538956c717dc2bed4f232a0294c857c730aa16067ac1062f1201fb0d377cfb9cde4c63599b27f3462bba4a0ed296c801f9ff7f57302bb3076ee145f97a32ae68e76ab66c48d51675bd49acc29082f5647584e6aa01b3f5af057805f973ff8ecb8b226ac32ada6f01c1fcd4818cb006aa5b4cd",
    )
    assert_equal(
        h.hexdigest(32),
        "5881092dd818bf5cf8a3ddb793fbcba74097d5c526a6d35f97b83351940f2cc8",
    )


def test_shake_256_lengths() raises:
    var abc = ascii_bytes("abc")
    var h = shake_256(Span(abc))
    assert_equal(
        h.hexdigest(32),
        "483366601360a8771c6863080cc4114d8db44530f8f1e1ee4f94ea37e78b5739",
    )
    assert_equal(h.hexdigest(1), "48")
    assert_equal(h.hexdigest(2), "4833")
    assert_equal(h.hexdigest(4), "48336660")
    assert_equal(
        h.hexdigest(136),
        "483366601360a8771c6863080cc4114d8db44530f8f1e1ee4f94ea37e78b5739d5a15bef186a5386c75744c0527e1faa9f8726e462a12a4feb06bd8801e751e41385141204f329979fd3047a13c5657724ada64d2470157b3cdc288620944d78dbcddbd912993f0913f164fb2ce95131a2d09a3e6d51cbfc622720d7a75c6334e8a2d7ec71a7cc29",
    )
    assert_equal(
        h.hexdigest(200),
        "483366601360a8771c6863080cc4114d8db44530f8f1e1ee4f94ea37e78b5739d5a15bef186a5386c75744c0527e1faa9f8726e462a12a4feb06bd8801e751e41385141204f329979fd3047a13c5657724ada64d2470157b3cdc288620944d78dbcddbd912993f0913f164fb2ce95131a2d09a3e6d51cbfc622720d7a75c6334e8a2d7ec71a7cc29cf0ea610eeff1a588290a53000faa79932becec0bd3cd0b33a7e5d397fed1ada9442b99903f4dcfd8559ed3950faf40fe6f3b5d710ed3b677513771af6bfe119",
    )


def test_shake_incremental_and_copy() raises:
    var data = sequence_bytes(400)
    var h = shake_128()
    var offset = 0
    while offset < len(data):
        var end = offset + 23
        if end > len(data):
            end = len(data)
        h.update(Span(data)[offset:end])
        offset = end
    assert_equal(h.hexdigest(64), shake_128(Span(data)).hexdigest(64))

    var abc = ascii_bytes("abc")
    var original = shake_256(Span(abc))
    var copy = original.copy()
    var x = ascii_bytes("x")
    var y = ascii_bytes("y")
    original.update(Span(x))
    copy.update(Span(y))
    assert_equal(
        original.hexdigest(32),
        shake_256(Span(ascii_bytes("abcx"))).hexdigest(32),
    )
    assert_equal(
        copy.hexdigest(32),
        shake_256(Span(ascii_bytes("abcy"))).hexdigest(32),
    )


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
