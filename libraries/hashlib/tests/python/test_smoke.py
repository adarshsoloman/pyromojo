"""Lightweight smoke tests for the native mojo_hashlib package.

These use the private framed CLI built from the native Mojo implementation and
hardcoded expectations captured from CPython 3.12.3. They are not the Phase 3
full differential suite.
"""

from __future__ import annotations

from pathlib import Path

from smoke_support import (
    OP_HASH_INCREMENTAL,
    OP_HASH_ONESHOT,
    assert_error_contains,
    assert_ok_digest,
    encode_algorithms_request,
    encode_hash_request,
    run_cli,
)

ABC_DIGESTS = {
    "md5": "900150983cd24fb0d6963f7d28e17f72",
    "sha1": "a9993e364706816aba3e25717850c26c9cd0d89d",
    "sha224": "23097d223405d8228642a477bda255b32aadbce4bda0b3f7e36c9da7",
    "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    "sha384": (
        "cb00753f45a35e8bb5a03d699ac65007272c32ab0eded1631a8b605a43ff5bed"
        "8086072ba1e7cc2358baeca134c825a7"
    ),
    "sha512": (
        "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a"
        "2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f"
    ),
    "sha512_224": "4634270f707b6a54daae7530460842e20e37ed265ceee9a43e8924aa",
    "sha512_256": "53048e2681941ef99b2e29b76b4c7dabe4c2d0c634fc6d46e0e2f13107e7af23",
    "sha3_224": "e642824c3f8cf24ad09234ee7d3c766fc9a3a5168d0c94ad73b46fdf",
    "sha3_256": "3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532",
    "sha3_384": (
        "ec01498288516fc926459f58e2c6ad8df9b473cb0fc08c2596da7cf0e49be4b2"
        "98d88cea927ac7f539f1edf228376d25"
    ),
    "sha3_512": (
        "b751850b1a57168a5693cd924b6b096e08f621827444f70d884f5d0240d2712e"
        "10e116e9192af3c91a7ec57647e3934057340b4cf408d5a56592f8274eec53f0"
    ),
    "blake2b": (
        "ba80a53f981c4d0d6a2797b69f12f6e94c212f14685ac4b74b12bb6fdbffa2d"
        "17d87c5392aab792dc252d5de4533cc9518d38aa8dbf1925ab92386edd4009923"
    ),
    "blake2s": "508c5e8c327c14e2e1a72ba34eeb452f37458b209ed63a294d999b4c86675982",
}


def test_fixed_algorithm_smoke(hashlib_cli: Path) -> None:
    names = list(ABC_DIGESTS)
    requests = [encode_hash_request(OP_HASH_ONESHOT, name, [b"abc"]) for name in names]
    responses = run_cli(hashlib_cli, requests)
    assert_ok_digest(responses, [ABC_DIGESTS[name] for name in names])


def test_incremental_and_shake_smoke(hashlib_cli: Path) -> None:
    requests = [
        encode_hash_request(OP_HASH_INCREMENTAL, "sha256", [b"", b"a", b"bc", b""]),
        encode_hash_request(OP_HASH_INCREMENTAL, "blake2b", [b"a", b"b", b"c"]),
        encode_hash_request(OP_HASH_INCREMENTAL, "shake_128", [b"a", b"bc"], mode=1, length=32),
        encode_hash_request(OP_HASH_ONESHOT, "shake_256", [b"abc"], mode=1, length=64),
        encode_hash_request(OP_HASH_ONESHOT, "shake_128", [b"abc"], mode=1, length=0),
    ]
    responses = run_cli(hashlib_cli, requests)
    assert_ok_digest(
        responses,
        [
            ABC_DIGESTS["sha256"],
            ABC_DIGESTS["blake2b"],
            "5881092dd818bf5cf8a3ddb793fbcba74097d5c526a6d35f97b83351940f2cc8",
            "483366601360a8771c6863080cc4114d8db44530f8f1e1ee4f94ea37e78b5739"
            "d5a15bef186a5386c75744c0527e1faa9f8726e462a12a4feb06bd8801e751e4",
            "",
        ],
    )


def test_errors_smoke(hashlib_cli: Path) -> None:
    requests = [
        encode_hash_request(OP_HASH_ONESHOT, "unknown", [b""]),
        encode_hash_request(OP_HASH_ONESHOT, "sha256", [b"abc"], mode=1, length=16),
        encode_hash_request(OP_HASH_ONESHOT, "shake_128", [b"abc"]),
        encode_hash_request(OP_HASH_ONESHOT, "shake_128", [b"abc"], mode=1, length=-2),
        encode_hash_request(OP_HASH_ONESHOT, "shake_128", [b"abc"], mode=1, length=1073741825),
    ]
    responses = run_cli(hashlib_cli, requests)
    assert_error_contains(
        responses,
        [
            "algorithm: unsupported hash type unknown",
            "value: digest length is only valid for XOF algorithms",
            "length: digest length required for XOF",
            "length: negative digest length",
            "size: requested digest output exceeds 1073741824 bytes",
        ],
    )


def test_algorithms_smoke(hashlib_cli: Path) -> None:
    responses = run_cli(
        hashlib_cli,
        [encode_algorithms_request(0), encode_algorithms_request(1)],
    )
    assert responses[0][0] == 0 and responses[1][0] == 0
    guaranteed = responses[0][1].decode("ascii").splitlines()
    available = responses[1][1].decode("ascii").splitlines()
    assert guaranteed == [
        "blake2b",
        "blake2s",
        "md5",
        "sha1",
        "sha224",
        "sha256",
        "sha384",
        "sha3_224",
        "sha3_256",
        "sha3_384",
        "sha3_512",
        "sha512",
        "shake_128",
        "shake_256",
    ]
    assert available == [
        "blake2b",
        "blake2s",
        "md5",
        "sha1",
        "sha224",
        "sha256",
        "sha384",
        "sha3_224",
        "sha3_256",
        "sha3_384",
        "sha3_512",
        "sha512",
        "sha512_224",
        "sha512_256",
        "shake_128",
        "shake_256",
    ]
