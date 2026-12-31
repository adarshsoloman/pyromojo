"""Native BLAKE2b/BLAKE2s vector, option, keyed, and validation tests."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_hashlib import (
    Blake2bOptions,
    Blake2sOptions,
    blake2b,
    blake2s,
)
from test_support import (
    ascii_bytes,
    assert_hash_hex,
    repeated_byte,
    sequence_bytes,
)


def blake2b_combined_options() -> Blake2bOptions:
    var options = Blake2bOptions()
    options.digest_size = 32
    var key = ascii_bytes("k")
    var salt = ascii_bytes("s")
    var person = ascii_bytes("p")
    options.set_key(Span(key))
    options.set_salt(Span(salt))
    options.set_person(Span(person))
    return options^


def blake2s_combined_options() -> Blake2sOptions:
    var options = Blake2sOptions()
    options.digest_size = 32
    var key = ascii_bytes("k")
    var salt = ascii_bytes("s")
    var person = ascii_bytes("p")
    options.set_key(Span(key))
    options.set_salt(Span(salt))
    options.set_person(Span(person))
    return options^


def blake2b_tree_options() -> Blake2bOptions:
    var options = Blake2bOptions()
    options.fanout = 2
    options.depth = 3
    options.leaf_size = 100
    options.node_offset = 5
    options.node_depth = 1
    options.inner_size = 16
    options.last_node = True
    return options^


def blake2s_tree_options() -> Blake2sOptions:
    var options = Blake2sOptions()
    options.fanout = 2
    options.depth = 3
    options.leaf_size = 100
    options.node_offset = 5
    options.node_depth = 1
    options.inner_size = 16
    options.last_node = True
    return options^


def test_blake2b_default_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        blake2b(Span(empty)),
        "786a02f742015903c6c6fd852552d272912f4740e15847618a86e217f71f5419d25e1031afee585313896444934eb04b903a685b1448b755d56f701afe9be2ce",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        blake2b(Span(abc)),
        "ba80a53f981c4d0d6a2797b69f12f6e94c212f14685ac4b74b12bb6fdbffa2d17d87c5392aab792dc252d5de4533cc9518d38aa8dbf1925ab92386edd4009923",
    )
    var message = ascii_bytes("message digest")
    assert_hash_hex(
        blake2b(Span(message)),
        "3c26ce487b1c0f062363afa3c675ebdbf5f4ef9bdc022cfbef91e3111cdc283840d8331fc30a8a0906cff4bcdbcd230c61aaec60fdfad457ed96b709a382359a",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        blake2b(Span(all_bytes)),
        "1ecc896f34d3f9cac484c73f75f6a5fb58ee6784be41b35f46067b9c65c63a6794d3d744112c653f73dd7deb6666204c5a9bfa5b46081fc10fdbe7884fa5cbf8",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        blake2b(Span(zeros)),
        "8715b7b58c747a49e371ba0b02b7de8f35da26ff2c8a60b80715d0272021266283af3eedb537683dd74cb1708601a80c9970376f1226d16afc242765eccd592a",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        blake2b(Span(ff)),
        "6b6c0636f1fb940abfab60ab0f6c9656b1ab133fdf8fef4316e82fea774a2f2d077c6f748d8bf8bcba70b09144842d9fe25b20f7b18a325db6291ff1e1d482a3",
    )


def test_blake2b_large_vector() raises:
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        blake2b(Span(large)),
        "285c0b8fcbf598be3409fe78df91c2824dd9a297e00a24e9bc62ee0f93a85e4ad2cfc671f324db6b15d4b033149979417aa0954b4b6dd0c1bfb4a88f842bd972",
    )


def test_blake2b_configurations() raises:
    var empty = List[UInt8]()
    var abc = ascii_bytes("abc")

    var digest_size_options = Blake2bOptions()
    digest_size_options.digest_size = 32
    assert_hash_hex(
        blake2b(digest_size_options),
        "0e5751c026e543b2e8ab2eb06099daa1d1e5df47778f7787faab45cdf12fe3a8",
    )
    assert_hash_hex(
        blake2b(Span(abc), digest_size_options),
        "bddd813c634239723171ef3fee98579b94964e3bb1cb3e427262c8c068d52319",
    )

    var key_options = Blake2bOptions()
    var key = ascii_bytes("secret")
    key_options.set_key(Span(key))
    assert_hash_hex(
        blake2b(key_options),
        "865aca2ba0b9b941352e4680e14f543d1af37f7a3479304262a5da8c97468d9fe22636bae941d9c7b83b93efc36e82177606c72a1c00af48bb182c69d1f1abc3",
    )
    assert_hash_hex(
        blake2b(Span(abc), key_options),
        "204c828c56fbe6dfe80f110efd16649b9baaad573a6fe4a9a3f492857ec46f8f01eb46d3d6b777f014802967b258fdf631947e68e70cbf9054edf69fa3bbb4a8",
    )

    var salt_options = Blake2bOptions()
    var salt = ascii_bytes("salt")
    salt_options.set_salt(Span(salt))
    assert_hash_hex(
        blake2b(salt_options),
        "e13acc0cbc033165279da570723a79e4f35d37141b094225b4d26d18e9a6fa7ad1a74ae3ed749b7aa9beb70a25e73d35b2e4a94477a8d54f00330331481c013a",
    )
    assert_hash_hex(
        blake2b(Span(abc), salt_options),
        "e6844fcf0fbb2ef59cf0297642f11b32179f05c960ec5c14ad73910e6de2fdacff2134c8cf75a5083bf29167996ba043ae7d5ee599beb3d72c12e3f92ef24596",
    )

    var person_options = Blake2bOptions()
    var person = ascii_bytes("person")
    person_options.set_person(Span(person))
    assert_hash_hex(
        blake2b(person_options),
        "27bc717363d2733a06ab9f4bba598cf96d2aad24ae951c492cd4e73d392fde6091c4ffc79bf1ff3e30bdadfe05c41b59909ca078d2bcced0064412cf1609f0d8",
    )
    assert_hash_hex(
        blake2b(Span(abc), person_options),
        "f3a1c94b1262626d09a36dbcf606da2cccb7eebeedba2e50c85aa247027e7ce7107753ac6e0ca394204762ca6355b14ad0bfe96a4775d90a2f3ef77a62e536f4",
    )

    var combined = blake2b_combined_options()
    assert_hash_hex(
        blake2b(combined),
        "e7f5d907d9fad7e43249ec25226152cf40b30f12b36a648543c43d6babfce7f1",
    )
    assert_hash_hex(
        blake2b(Span(abc), combined),
        "a3d328f0d02884e41b5038c4f5cb25d3ed2cecc295d08b66fc0bc8a8e60de0f1",
    )

    var tree = blake2b_tree_options()
    assert_hash_hex(
        blake2b(tree),
        "e4dbd44f1e54271ff73cfeb08a76bf2f22b6f205d1bf9ab54a02b0f63710e7c4fe22d40b570f389569f94793296b9829356878b8d1bc426c19d562562e00ba39",
    )
    assert_hash_hex(
        blake2b(Span(abc), tree),
        "7c2b35d917f607debaf23a24d0960e4904293928d658632c2c61c9075e061cbdff69325493adcbb61aa8b2a51ec5e710ff5545707bc19a5b265202025cac5a2e",
    )
    _ = empty


def test_blake2s_default_and_large_vectors() raises:
    var empty = List[UInt8]()
    assert_hash_hex(
        blake2s(Span(empty)),
        "69217a3079908094e11121d042354a7c1f55b6482ca1a51e1b250dfd1ed0eef9",
    )
    var abc = ascii_bytes("abc")
    assert_hash_hex(
        blake2s(Span(abc)),
        "508c5e8c327c14e2e1a72ba34eeb452f37458b209ed63a294d999b4c86675982",
    )
    var all_bytes = sequence_bytes(256)
    assert_hash_hex(
        blake2s(Span(all_bytes)),
        "5fdeb59f681d975f52c8e69c5502e02a12a3afcc5836ba58f42784c439228781",
    )
    var zeros = repeated_byte(0, 64)
    assert_hash_hex(
        blake2s(Span(zeros)),
        "ae09db7cd54f42b490ef09b6bc541af688e4959bb8c53f359a6f56e38ab454a3",
    )
    var ff = repeated_byte(255, 64)
    assert_hash_hex(
        blake2s(Span(ff)),
        "ee92d9d765aac654bc062ea8e24456bb1a73c86643bdac7ec4ff2efd81721063",
    )
    var large = List[UInt8](capacity=1 << 20)
    for index in range(1 << 20):
        large.append(UInt8((index * 31 + 7) & 255))
    assert_hash_hex(
        blake2s(Span(large)),
        "65d6ee5210034ff3fb34c164819144cc11a16b85a8626ea87b97a4543f5e9125",
    )


def test_blake2s_configurations() raises:
    var empty = List[UInt8]()
    var abc = ascii_bytes("abc")

    var key_options = Blake2sOptions()
    var key = ascii_bytes("secret")
    key_options.set_key(Span(key))
    assert_hash_hex(
        blake2s(key_options),
        "864f60ce88fc1c80c7b3b4f0bb920255fb464484a9dc7346f1d0e4e190d358cd",
    )
    assert_hash_hex(
        blake2s(Span(abc), key_options),
        "d7d0d1441d31d042d6c1ef68ce5162e56f3b2a208de82b727b7c30c709b7bff2",
    )

    var salt_options = Blake2sOptions()
    var salt = ascii_bytes("salt")
    salt_options.set_salt(Span(salt))
    assert_hash_hex(
        blake2s(salt_options),
        "57a3dca94c3e8c943d2007ad780932ff95f585ddc7c9dca3a0d9f2481b9ab4cc",
    )
    assert_hash_hex(
        blake2s(Span(abc), salt_options),
        "ecb80331dbd0a6df3d6fb1b22183ad4079559805b191c1435aa32a05c683f17c",
    )

    var person_options = Blake2sOptions()
    var person = ascii_bytes("person")
    person_options.set_person(Span(person))
    assert_hash_hex(
        blake2s(person_options),
        "71e4f65576ae3f985d2aac77ce4483b2fc507cb2ed1c0435288d366a18e1192e",
    )
    assert_hash_hex(
        blake2s(Span(abc), person_options),
        "5d73e1f0ac761f0ac12e04a6667c1543ac7635f4e3f571e050dfb0d71135f263",
    )

    var combined = blake2s_combined_options()
    assert_hash_hex(
        blake2s(combined),
        "378c4cdd38b0201a08eeda61b889686cb60827c490737c64a8a10d7d84cec6f1",
    )
    assert_hash_hex(
        blake2s(Span(abc), combined),
        "9b5fa9351929130a41d4620577ae8ad75605457fd3889ad038e124fbeae80ee2",
    )

    var tree = blake2s_tree_options()
    assert_hash_hex(
        blake2s(tree),
        "d48570f8c722123cb7468baaff4a8ce97135f4edef5dc1c6c5164d679e4d89ea",
    )
    assert_hash_hex(
        blake2s(Span(abc), tree),
        "9091c4c812340fb0570a6406d602d7261f4239103cc324c1d77b5dc5400c3366",
    )
    _ = empty


def test_blake2_keyed_incremental_and_copy() raises:
    var key = ascii_bytes("key")
    var data = ascii_bytes("abc")
    var suffix = ascii_bytes("x")

    var options_b = Blake2bOptions()
    options_b.digest_size = 32
    options_b.set_key(Span(key))
    var h_b = blake2b(options_b)
    h_b.update(Span(data))
    var copy_b = h_b.copy()
    copy_b.update(Span(suffix))
    assert_equal(
        h_b.hexdigest(),
        "0330531d097355a3f72e80d55c1245ccf79f1704431c6e3887938320442c23c0",
    )
    assert_equal(
        copy_b.hexdigest(),
        "19a091ec52bc26be49a4ddd7f26f81a974373f586ec67f0b4374ef7ada0eab7d",
    )

    var options_s = Blake2sOptions()
    options_s.digest_size = 32
    options_s.set_key(Span(key))
    var h_s = blake2s(options_s)
    h_s.update(Span(data))
    var copy_s = h_s.copy()
    copy_s.update(Span(suffix))
    assert_equal(
        h_s.hexdigest(),
        "3f9723437b033bf0c1f4df43cafd0776068cb0a95912de13f3b2952a3aba764d",
    )
    assert_equal(
        copy_s.hexdigest(),
        "ed33c4e78577ff70933a241bc376a0c83112ac4a2c32c6223b6d4790fe7f70d8",
    )


def keyed_b_expected(length: Int) -> String:
    if length == 128:
        return String("b2ef80e5a89757c3938c08e507aa8798d1637c66a778d999d2da1e94231a7053")
    if length == 129:
        return String("8575c9ef317bd7e0bda994f4a6eb6748a7f863e5b1926abb716e78e6f6c7cc3b")
    if length == 256:
        return String("aaa9066583d2db23342e1e36b975e927c18ea87f6033171e08430e19a8856aa3")
    return String("081f2093ac750907516261844502d02fa311e8246c2ef40b5aeff2c4d06ec7c3")


def keyed_s_expected(length: Int) -> String:
    if length == 64:
        return String("5ba90dbaa2dbf2cf18457aa6d4a42955acc4f49d6411e067204679f92ac9ba03")
    if length == 65:
        return String("f40f57a0c6583efe648760e9aa5761c88ff56510a3cbb85baac124cb83fb178b")
    if length == 128:
        return String("252963569cb8d1f274bff36b8a14439b8f03987be4fec3f651b2751b40b32c38")
    return String("f11d09f03e1107dd6b7ae88af43f24b4a462c4827991247c38484a7e16bb42fd")


def test_blake2_keyed_block_boundaries_and_key_copy() raises:
    var key = ascii_bytes("key")
    var options_b = Blake2bOptions()
    options_b.digest_size = 32
    options_b.set_key(Span(key))
    for index in range(len(key)):
        key[index] = 0
    var lengths_b = List[Int](capacity=4)
    lengths_b.append(128)
    lengths_b.append(129)
    lengths_b.append(256)
    lengths_b.append(300)
    for length in lengths_b:
        var data = List[UInt8](capacity=length)
        for index in range(length):
            data.append(UInt8((index * 31 + 7) & 255))
        assert_equal(
            blake2b(Span(data), options_b).hexdigest(), keyed_b_expected(length)
        )

    var key_s = ascii_bytes("key")
    var options_s = Blake2sOptions()
    options_s.digest_size = 32
    options_s.set_key(Span(key_s))
    for index in range(len(key_s)):
        key_s[index] = 0
    var lengths_s = List[Int](capacity=4)
    lengths_s.append(64)
    lengths_s.append(65)
    lengths_s.append(128)
    lengths_s.append(300)
    for length in lengths_s:
        var data = List[UInt8](capacity=length)
        for index in range(length):
            data.append(UInt8((index * 31 + 7) & 255))
        assert_equal(
            blake2s(Span(data), options_s).hexdigest(), keyed_s_expected(length)
        )


def test_blake2_parameter_validation() raises:
    var b = Blake2bOptions()
    b.digest_size = 0
    with assert_raises(contains="value: digest_size must be between 1 and 64 bytes"):
        _ = blake2b(b)
    b.digest_size = 65
    with assert_raises(contains="value: digest_size must be between 1 and 64 bytes"):
        _ = blake2b(b)
    b.digest_size = 2147483648
    with assert_raises(contains="overflow: digest_size is too large"):
        _ = blake2b(b)

    var s = Blake2sOptions()
    s.digest_size = 0
    with assert_raises(contains="value: digest_size must be between 1 and 32 bytes"):
        _ = blake2s(s)

    var b_key = Blake2bOptions()
    var too_long_b_key = repeated_byte(107, 65)
    b_key.set_key(Span(too_long_b_key))
    with assert_raises(contains="value: maximum key length is 64 bytes"):
        _ = blake2b(b_key)

    var s_key = Blake2sOptions()
    var too_long_s_key = repeated_byte(107, 33)
    s_key.set_key(Span(too_long_s_key))
    with assert_raises(contains="value: maximum key length is 32 bytes"):
        _ = blake2s(s_key)

    var b_salt = Blake2bOptions()
    var too_long_b_salt = repeated_byte(115, 17)
    b_salt.set_salt(Span(too_long_b_salt))
    with assert_raises(contains="value: maximum salt length is 16 bytes"):
        _ = blake2b(b_salt)

    var s_salt = Blake2sOptions()
    var too_long_s_salt = repeated_byte(115, 9)
    s_salt.set_salt(Span(too_long_s_salt))
    with assert_raises(contains="value: maximum salt length is 8 bytes"):
        _ = blake2s(s_salt)

    var b_person = Blake2bOptions()
    var too_long_b_person = repeated_byte(112, 17)
    b_person.set_person(Span(too_long_b_person))
    with assert_raises(contains="value: maximum person length is 16 bytes"):
        _ = blake2b(b_person)

    var fanout_bad = Blake2bOptions()
    fanout_bad.fanout = 256
    with assert_raises(contains="value: fanout must be between 0 and 255"):
        _ = blake2b(fanout_bad)

    var depth_bad = Blake2bOptions()
    depth_bad.depth = 0
    with assert_raises(contains="value: depth must be between 1 and 255"):
        _ = blake2b(depth_bad)

    var leaf_negative = Blake2bOptions()
    leaf_negative.leaf_size = -1
    with assert_raises(contains="value: leaf_size must be non-negative"):
        _ = blake2b(leaf_negative)

    var leaf_large = Blake2sOptions()
    leaf_large.leaf_size = 4294967296
    with assert_raises(contains="overflow: leaf_size is too large"):
        _ = blake2s(leaf_large)

    var node_offset_large = Blake2sOptions()
    node_offset_large.node_offset = 281474976710656
    with assert_raises(contains="overflow: node_offset is too large"):
        _ = blake2s(node_offset_large)

    var node_depth_bad = Blake2bOptions()
    node_depth_bad.node_depth = 256
    with assert_raises(contains="value: node_depth must be between 0 and 255"):
        _ = blake2b(node_depth_bad)

    var inner_bad = Blake2bOptions()
    inner_bad.inner_size = 65
    with assert_raises(contains="value: inner_size must be between 0 and 64"):
        _ = blake2b(inner_bad)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
