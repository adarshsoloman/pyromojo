"""Public Hash type, algorithm dispatch, constructors, and metadata."""

from std.collections import List
from std.utils import StaticTuple

from mojo_hashlib.blake2 import (
    Blake2bOptions,
    Blake2sOptions,
    blake2_final,
    blake2_update,
    blake2b_init,
    blake2b_init_default,
    blake2s_init,
    blake2s_init_default,
)
from mojo_hashlib.common import (
    ALG_BLAKE2B,
    ALG_BLAKE2S,
    ALG_MD5,
    ALG_SHA1,
    ALG_SHA224,
    ALG_SHA256,
    ALG_SHA384,
    ALG_SHA3_224,
    ALG_SHA3_256,
    ALG_SHA3_384,
    ALG_SHA3_512,
    ALG_SHA512,
    ALG_SHA512_224,
    ALG_SHA512_256,
    ALG_SHAKE_128,
    ALG_SHAKE_256,
    MAX_OUTPUT_BYTES,
)
from mojo_hashlib.md5 import md5_final, md5_init, md5_update
from mojo_hashlib.sha1 import sha1_final, sha1_init, sha1_update
from mojo_hashlib.sha2 import (
    sha224_init,
    sha256_final,
    sha256_init,
    sha256_update,
    sha384_init,
    sha512_224_init,
    sha512_256_init,
    sha512_final,
    sha512_init,
    sha512_update,
)
from mojo_hashlib.sha3 import sha3_final, sha3_init, sha3_update
from mojo_hashlib.state import HashState


comptime HEX_LOWER: StaticTuple[UInt8, 16] = StaticTuple[UInt8, 16](
    48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 97, 98, 99, 100, 101, 102
)


struct Hash:
    """Incremental hash object with value semantics and owned metadata."""

    var name: String
    var digest_size: Int
    var block_size: Int
    var _state: HashState  # internal state; not part of the public API

    def __init__(out self):
        self.name = String("")
        self.digest_size = 0
        self.block_size = 0
        self._state = HashState()

    def update(mut self, data: Span[UInt8, _]):
        """Append bytes to the hash state without retaining the input span."""
        var algorithm = self._state.algorithm
        if algorithm == ALG_MD5:
            md5_update(self._state, data)
        elif algorithm == ALG_SHA1:
            sha1_update(self._state, data)
        elif algorithm == ALG_SHA224 or algorithm == ALG_SHA256:
            sha256_update(self._state, data)
        elif (
            algorithm == ALG_SHA384
            or algorithm == ALG_SHA512
            or algorithm == ALG_SHA512_224
            or algorithm == ALG_SHA512_256
        ):
            sha512_update(self._state, data)
        elif (
            algorithm == ALG_SHA3_224
            or algorithm == ALG_SHA3_256
            or algorithm == ALG_SHA3_384
            or algorithm == ALG_SHA3_512
            or algorithm == ALG_SHAKE_128
            or algorithm == ALG_SHAKE_256
        ):
            sha3_update(self._state, data)
        elif algorithm == ALG_BLAKE2B or algorithm == ALG_BLAKE2S:
            blake2_update(self._state, data)

    def copy(self) -> Self:
        """Return an independent copy of this hash object."""
        var result = Self()
        result.name = self.name
        result.digest_size = self.digest_size
        result.block_size = self.block_size
        result._state = self._state.copy()
        return result^

    def digest(self, length: Int = -1) raises -> List[UInt8]:
        """Return the digest without mutating this hash object."""
        var clone = self._state.copy()
        if clone.is_xof:
            if length < 0:
                if length == -1:
                    raise Error("length: digest length required for XOF")
                raise Error("length: negative digest length")
            if length > MAX_OUTPUT_BYTES:
                raise Error("size: requested digest output exceeds 1073741824 bytes")
            return sha3_final(clone, length)
        if length != -1:
            raise Error("value: digest length is only valid for XOF algorithms")
        var algorithm = clone.algorithm
        if algorithm == ALG_MD5:
            return md5_final(clone)
        if algorithm == ALG_SHA1:
            return sha1_final(clone)
        if algorithm == ALG_SHA224 or algorithm == ALG_SHA256:
            return sha256_final(clone)
        if (
            algorithm == ALG_SHA384
            or algorithm == ALG_SHA512
            or algorithm == ALG_SHA512_224
            or algorithm == ALG_SHA512_256
        ):
            return sha512_final(clone)
        if (
            algorithm == ALG_SHA3_224
            or algorithm == ALG_SHA3_256
            or algorithm == ALG_SHA3_384
            or algorithm == ALG_SHA3_512
        ):
            return sha3_final(clone, clone.digest_size)
        if algorithm == ALG_BLAKE2B or algorithm == ALG_BLAKE2S:
            return blake2_final(clone)
        raise Error("buffer: invalid internal hash algorithm")

    def hexdigest(self, length: Int = -1) raises -> String:
        """Return the digest as lowercase hexadecimal ASCII."""
        if self._state.is_xof and length > MAX_OUTPUT_BYTES // 2:
            raise Error("size: requested digest output exceeds 1073741824 bytes")
        var raw = self.digest(length)
        if len(raw) > MAX_OUTPUT_BYTES // 2:
            raise Error("size: requested digest output exceeds 1073741824 bytes")
        var text = List[UInt8](capacity=len(raw) * 2)
        for value in raw:
            text.append(HEX_LOWER[Int(value >> 4)])
            text.append(HEX_LOWER[Int(value & 15)])
        return String(from_utf8=Span(text))


def _init_state(mut state: HashState, algorithm: Int):
    if algorithm == ALG_MD5:
        md5_init(state)
    elif algorithm == ALG_SHA1:
        sha1_init(state)
    elif algorithm == ALG_SHA224:
        sha224_init(state)
    elif algorithm == ALG_SHA256:
        sha256_init(state)
    elif algorithm == ALG_SHA384:
        sha384_init(state)
    elif algorithm == ALG_SHA512:
        sha512_init(state)
    elif algorithm == ALG_SHA512_224:
        sha512_224_init(state)
    elif algorithm == ALG_SHA512_256:
        sha512_256_init(state)
    elif (
        algorithm == ALG_SHA3_224
        or algorithm == ALG_SHA3_256
        or algorithm == ALG_SHA3_384
        or algorithm == ALG_SHA3_512
        or algorithm == ALG_SHAKE_128
        or algorithm == ALG_SHAKE_256
    ):
        sha3_init(state)


def _make_hash(
    algorithm: Int, name: String, digest_size: Int, block_size: Int
) -> Hash:
    var result = Hash()
    result.name = name
    result.digest_size = digest_size
    result.block_size = block_size
    result._state.algorithm = algorithm
    result._state.is_xof = algorithm == ALG_SHAKE_128 or algorithm == ALG_SHAKE_256
    result._state.digest_size = digest_size
    result._state.block_size = block_size
    if algorithm == ALG_BLAKE2B:
        blake2b_init_default(result._state)
    elif algorithm == ALG_BLAKE2S:
        blake2s_init_default(result._state)
    else:
        _init_state(result._state, algorithm)
    return result^


def _make_blake2b(options: Blake2bOptions) raises -> Hash:
    var result = Hash()
    result.name = String("blake2b")
    result.digest_size = options.digest_size
    result.block_size = 128
    result._state.algorithm = ALG_BLAKE2B
    result._state.is_xof = False
    result._state.digest_size = options.digest_size
    result._state.block_size = 128
    blake2b_init(result._state, options)
    return result^


def _make_blake2s(options: Blake2sOptions) raises -> Hash:
    var result = Hash()
    result.name = String("blake2s")
    result.digest_size = options.digest_size
    result.block_size = 64
    result._state.algorithm = ALG_BLAKE2S
    result._state.is_xof = False
    result._state.digest_size = options.digest_size
    result._state.block_size = 64
    blake2s_init(result._state, options)
    return result^


def md5(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_MD5)


def md5(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_MD5)
    result.update(data)
    return result^


def sha1(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA1)


def sha1(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA1)
    result.update(data)
    return result^


def sha224(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA224)


def sha224(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA224)
    result.update(data)
    return result^


def sha256(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA256)


def sha256(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA256)
    result.update(data)
    return result^


def sha384(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA384)


def sha384(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA384)
    result.update(data)
    return result^


def sha512(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA512)


def sha512(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA512)
    result.update(data)
    return result^


def sha3_224(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA3_224)


def sha3_224(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA3_224)
    result.update(data)
    return result^


def sha3_256(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA3_256)


def sha3_256(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA3_256)
    result.update(data)
    return result^


def sha3_384(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA3_384)


def sha3_384(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA3_384)
    result.update(data)
    return result^


def sha3_512(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHA3_512)


def sha3_512(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHA3_512)
    result.update(data)
    return result^


def shake_128(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHAKE_128)


def shake_128(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHAKE_128)
    result.update(data)
    return result^


def shake_256(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_SHAKE_256)


def shake_256(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_SHAKE_256)
    result.update(data)
    return result^


def blake2b(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_BLAKE2B)


def blake2b(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_BLAKE2B)
    result.update(data)
    return result^


def blake2b(options: Blake2bOptions, *, usedforsecurity: Bool = True) raises -> Hash:
    return _make_blake2b(options)


def blake2b(
    data: Span[UInt8, _],
    options: Blake2bOptions,
    *,
    usedforsecurity: Bool = True,
) raises -> Hash:
    var result = _make_blake2b(options)
    result.update(data)
    return result^


def blake2s(*, usedforsecurity: Bool = True) -> Hash:
    return _make_default_hash(ALG_BLAKE2S)


def blake2s(data: Span[UInt8, _], *, usedforsecurity: Bool = True) -> Hash:
    var result = _make_default_hash(ALG_BLAKE2S)
    result.update(data)
    return result^


def blake2s(options: Blake2sOptions, *, usedforsecurity: Bool = True) raises -> Hash:
    return _make_blake2s(options)


def blake2s(
    data: Span[UInt8, _],
    options: Blake2sOptions,
    *,
    usedforsecurity: Bool = True,
) raises -> Hash:
    var result = _make_blake2s(options)
    result.update(data)
    return result^


def _canonical_tag(name: String) raises -> Int:
    if name == "md5" or name == "MD5" or name == "Md5":
        return ALG_MD5
    if (
        name == "sha1"
        or name == "SHA1"
        or name == "Sha1"
        or name == "sha-1"
        or name == "SHA-1"
        or name == "Sha-1"
    ):
        return ALG_SHA1
    if (
        name == "sha224"
        or name == "SHA224"
        or name == "Sha224"
        or name == "sha-224"
        or name == "SHA-224"
        or name == "Sha-224"
    ):
        return ALG_SHA224
    if (
        name == "sha256"
        or name == "SHA256"
        or name == "Sha256"
        or name == "sha-256"
        or name == "SHA-256"
        or name == "Sha-256"
    ):
        return ALG_SHA256
    if (
        name == "sha384"
        or name == "SHA384"
        or name == "Sha384"
        or name == "sha-384"
        or name == "SHA-384"
        or name == "Sha-384"
    ):
        return ALG_SHA384
    if (
        name == "sha512"
        or name == "SHA512"
        or name == "Sha512"
        or name == "sha-512"
        or name == "SHA-512"
        or name == "Sha-512"
    ):
        return ALG_SHA512
    if (
        name == "sha512_224"
        or name == "SHA512_224"
        or name == "sha512-224"
        or name == "SHA512-224"
        or name == "Sha512-224"
    ):
        return ALG_SHA512_224
    if (
        name == "sha512_256"
        or name == "SHA512_256"
        or name == "sha512-256"
        or name == "SHA512-256"
        or name == "Sha512-256"
    ):
        return ALG_SHA512_256
    if (
        name == "sha3_224"
        or name == "sha3-224"
        or name == "SHA3-224"
        or name == "Sha3-224"
    ):
        return ALG_SHA3_224
    if (
        name == "sha3_256"
        or name == "sha3-256"
        or name == "SHA3-256"
        or name == "Sha3-256"
    ):
        return ALG_SHA3_256
    if (
        name == "sha3_384"
        or name == "sha3-384"
        or name == "SHA3-384"
        or name == "Sha3-384"
    ):
        return ALG_SHA3_384
    if (
        name == "sha3_512"
        or name == "sha3-512"
        or name == "SHA3-512"
        or name == "Sha3-512"
    ):
        return ALG_SHA3_512
    if (
        name == "shake_128"
        or name == "shake-128"
        or name == "SHAKE-128"
        or name == "SHAKE128"
        or name == "shake128"
        or name == "Shake128"
        or name == "Shake-128"
    ):
        return ALG_SHAKE_128
    if (
        name == "shake_256"
        or name == "shake-256"
        or name == "SHAKE-256"
        or name == "SHAKE256"
        or name == "shake256"
        or name == "Shake256"
        or name == "Shake-256"
    ):
        return ALG_SHAKE_256
    if name == "blake2b":
        return ALG_BLAKE2B
    if name == "blake2s":
        return ALG_BLAKE2S
    if name == "":
        raise Error("algorithm: unsupported hash type")
    raise Error("algorithm: unsupported hash type " + name)


def _make_default_hash(algorithm: Int) -> Hash:
    # Internal callers pass tags validated by _canonical_tag; constructors remain non-raising.
    if algorithm == ALG_MD5:
        return _make_hash(ALG_MD5, String("md5"), 16, 64)
    if algorithm == ALG_SHA1:
        return _make_hash(ALG_SHA1, String("sha1"), 20, 64)
    if algorithm == ALG_SHA224:
        return _make_hash(ALG_SHA224, String("sha224"), 28, 64)
    if algorithm == ALG_SHA256:
        return _make_hash(ALG_SHA256, String("sha256"), 32, 64)
    if algorithm == ALG_SHA384:
        return _make_hash(ALG_SHA384, String("sha384"), 48, 128)
    if algorithm == ALG_SHA512:
        return _make_hash(ALG_SHA512, String("sha512"), 64, 128)
    if algorithm == ALG_SHA512_224:
        return _make_hash(ALG_SHA512_224, String("sha512_224"), 28, 128)
    if algorithm == ALG_SHA512_256:
        return _make_hash(ALG_SHA512_256, String("sha512_256"), 32, 128)
    if algorithm == ALG_SHA3_224:
        return _make_hash(ALG_SHA3_224, String("sha3_224"), 28, 144)
    if algorithm == ALG_SHA3_256:
        return _make_hash(ALG_SHA3_256, String("sha3_256"), 32, 136)
    if algorithm == ALG_SHA3_384:
        return _make_hash(ALG_SHA3_384, String("sha3_384"), 48, 104)
    if algorithm == ALG_SHA3_512:
        return _make_hash(ALG_SHA3_512, String("sha3_512"), 64, 72)
    if algorithm == ALG_SHAKE_128:
        return _make_hash(ALG_SHAKE_128, String("shake_128"), 0, 168)
    if algorithm == ALG_SHAKE_256:
        return _make_hash(ALG_SHAKE_256, String("shake_256"), 0, 136)
    if algorithm == ALG_BLAKE2B:
        return _make_hash(ALG_BLAKE2B, String("blake2b"), 64, 128)
    return _make_hash(ALG_BLAKE2S, String("blake2s"), 32, 64)


def new(name: String, *, usedforsecurity: Bool = True) raises -> Hash:
    var algorithm = _canonical_tag(name)
    return _make_default_hash(algorithm)


def new(
    name: String, data: Span[UInt8, _], *, usedforsecurity: Bool = True
) raises -> Hash:
    var result = _make_default_hash(_canonical_tag(name))
    result.update(data)
    return result^


def algorithms_guaranteed() -> List[String]:
    var names = List[String](capacity=14)
    names.append(String("blake2b"))
    names.append(String("blake2s"))
    names.append(String("md5"))
    names.append(String("sha1"))
    names.append(String("sha224"))
    names.append(String("sha256"))
    names.append(String("sha384"))
    names.append(String("sha3_224"))
    names.append(String("sha3_256"))
    names.append(String("sha3_384"))
    names.append(String("sha3_512"))
    names.append(String("sha512"))
    names.append(String("shake_128"))
    names.append(String("shake_256"))
    return names^


def algorithms_available() -> List[String]:
    var names = List[String](capacity=16)
    names.append(String("blake2b"))
    names.append(String("blake2s"))
    names.append(String("md5"))
    names.append(String("sha1"))
    names.append(String("sha224"))
    names.append(String("sha256"))
    names.append(String("sha384"))
    names.append(String("sha3_224"))
    names.append(String("sha3_256"))
    names.append(String("sha3_384"))
    names.append(String("sha3_512"))
    names.append(String("sha512"))
    names.append(String("sha512_224"))
    names.append(String("sha512_256"))
    names.append(String("shake_128"))
    names.append(String("shake_256"))
    return names^
