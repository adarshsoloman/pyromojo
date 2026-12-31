"""Native Mojo implementations of CPython 3.12.3 hashlib digests."""

from mojo_hashlib.blake2 import Blake2bOptions, Blake2sOptions
from mojo_hashlib.common import (
    BLAKE2B_MAX_DIGEST_SIZE,
    BLAKE2B_MAX_KEY_SIZE,
    BLAKE2B_PERSON_SIZE,
    BLAKE2B_SALT_SIZE,
    BLAKE2S_MAX_DIGEST_SIZE,
    BLAKE2S_MAX_KEY_SIZE,
    BLAKE2S_PERSON_SIZE,
    BLAKE2S_SALT_SIZE,
    MAX_OUTPUT_BYTES,
)
from mojo_hashlib.hash import (
    Hash,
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
